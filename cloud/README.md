# ForestQA Cloud Edition

Miten havaitset virheen, kun vanha ja uusi ERP antavat saman väärän tuloksen? ForestQA vertaa molempia laskentoja erikseen ennalta määritettyihin viitearvoihin. Kokeile ensin paikallisesti. Kaikki tiedot ovat synteettisiä.

## 1. Käynnistä ilman AWS-tiliä

Tarvitset Gitin ja Python 3.12:n. Käytä Windows PowerShelliä. Jos olet jo kloonannut tämän haaran, aloita projektin juuresta kolmannella komennolla.

```powershell
git clone --branch feature/forestqa-cloud-edition https://github.com/Oivavarjonimi/ForestQA.git ForestQA-Cloud
cd ForestQA-Cloud
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r cloud/requirements-dev.txt
.\.venv\Scripts\python.exe -m cloud.serve --offline
```

Avaa [http://127.0.0.1:8010](http://127.0.0.1:8010). Käytä täsmälleen tätä osoitetta, koska palvelin tarkistaa pyynnön alkuperän. Ctrl+C pysäyttää sovelluksen. Moto simuloi DynamoDB:tä muistissa ja tapahtumat katoavat sammutuksessa. Alkuperäinen paikallinen SQLite-versio toimii edelleen komennolla `python app.py`.

## 2. Näytä virhe ja korjaus

Avaa Kehittäjätila, valitse skenaario ja paina **Kokeile palvelinhyväksyntää**. Tarkista päätös ja sen tapahtumatunnus audit-lokista.

| Tapaus | Havainto | Päätös |
|---|---|---|
| seeded | Suojeltu ala jää vähentämättä, erot 200 ja 400 m³ | 409 REJECTED |
| both-wrong | ERP-vertailu PASS, riippumaton tarkistus FAIL | 409 REJECTED |
| fixed | Viitearvot 1000, 960 ja 0 m³ täsmäävät | 200 APPROVED |
| missing-id, duplicate-id, nan | Virheellinen lähtötieto | 409 REJECTED |
| decimal | Desimaalilaskenta vastaa viitearvoa | 200 APPROVED |

## 3. Arkkitehtuuri

```mermaid
flowchart TD
  UI[Selain] -->|HTTP 127.0.0.1| Bridge[Python-sovitin]
  Bridge -->|AWS SDK ja IAM| Lambda[Lambda Python 3.12]
  Bridge -->|offline| Mock[Paikallinen simulaatio]
  Lambda --> Rules[ForestQA ja viitearvot]
  Mock --> Rules
  Lambda -->|PutItem ja Query| DB[(DynamoDB)]
  Lambda --> Logs[CloudWatch Logs]
```

Selain käyttää paikallisia HTML-, CSS- ja JavaScript-tiedostoja. Sovitin lähettää Lambdalle vain metodin ja reitin. AWS-tunnukset pysyvät paikallisessa SDK:ssa. Julkista HTTP-rajapintaa ei luoda. Pilvikäytössä tarvitset sovittimen ja AWS-istunnon.

Sama app.evaluate_and_store tarkistaa aineiston ja odottaa lokikirjoituksen onnistumista molemmissa versioissa. Tallennusvirhe tuottaa 503. Yhteyskatkon jälkeen tarkista historia ennen uutta yritystä, sillä päätös on saattanut jo tallentua. Erilliset kutsut luovat erilliset tapahtumat.

Tämä on yhden käyttäjän harjoitusympäristö. Kaikki saman funktion kutsujat näkevät saman historian ja voivat ajaa kaikkia skenaarioita. Actor on demotunniste. Taulussa on yksi osio ja aikaleiman sekä UUID:n yhdistävä lajitteluavain. Näkyvissä on 100 uusinta voimassa olevaa tapahtumaa. Sovellus suodattaa yli 30 päivää vanhat tapahtumat, joiden fyysinen TTL-poisto voi viivästyä. Lokiryhmän säilytysaika on 7 päivää.

## 4. Testaa ennen julkaisua

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -B -m unittest discover -s tests -v
& $py -B -m unittest cloud.test_cloud -v
& $py -m pip install playwright
& $py -m playwright install chromium
& $py -B -m cloud.browser_test
& $py -B -m cloud.package_code
.\.venv\Scripts\cfn-lint.exe cloud/template.yaml
```

GitHub Actions ajaa testit ilman AWS-tunnuksia. Pilveen julkaisu tehdään erikseen. Paketointi kopioi vain nimetyt Python-moduulit. Lambda käyttää ajoympäristön boto3-kirjastoa.

## 5. Ota käyttöön AWS:ssä halutessasi

Asenna [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) ja [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html). Käytä omaa harjoitustiliä ja lyhytaikaista istuntoa. Valitse tarvittaessa profiili muuttujalla `$env:AWS_PROFILE`. Tarkista tilinumero ennen julkaisua. Älä tallenna avaimia projektiin.

Lambda, DynamoDB, lokit ja SAM:n S3-paketit voivat kuluttaa krediittejä tai maksaa. Tarkista ensin Billing-näkymä ja aseta budjettihälytys. Hälytys ei rajoita käyttöä. SAM voi luoda erillisen hallitun S3-säilön jo paketoinnin aikana.

```powershell
aws sts get-caller-identity
.\.venv\Scripts\python.exe -B -m cloud.package_code
if ($LASTEXITCODE -ne 0) { throw "Paketointi epäonnistui" }
sam deploy --template-file cloud/template.yaml --stack-name forestqa-lab --region eu-north-1 --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset --parameter-overrides Mode=seeded
```

Tarkista muutokset ennen hyväksyntää. Julkaisurooli tarvitsee oikeudet SAM-paketointiin, CloudFormationiin ja mallin resurssien sekä suoritusroolin luontiin. Tavalliseen käyttöön riittää lambda:InvokeFunction kyseiseen FunctionArn-arvoon, kun funktion nimi on tiedossa. Seuraava nimihaku tarvitsee lisäksi cloudformation:DescribeStacks-oikeuden.

```powershell
$fn = aws cloudformation describe-stacks --stack-name forestqa-lab --region eu-north-1 --query "Stacks[0].Outputs[?OutputKey=='FunctionName'].OutputValue | [0]" --output text
if ($LASTEXITCODE -ne 0 -or !$fn -or $fn -eq "None") { throw "Funktiota ei löytynyt" }
.\.venv\Scripts\python.exe -m cloud.smoke --function $fn
.\.venv\Scripts\python.exe -m cloud.serve --function $fn
```

Smoke-testi luo kaksi tapahtumaa ja tarkistaa historian. Sulje ensin mahdollinen paikallissimulaatio. Avaa sama osoite kuin kohdassa 1 ja tarkista AWS Lambda -merkintä. Sivun lataus kirjaa uuden vertailun. Päävertailun korjaus onnistuu julkaisemalla uudelleen parametrilla Mode=fixed. Kehittäjätilan skenaariot toimivat molemmissa tiloissa.

## 6. Pura harjoitusympäristö

Pysäytä sovitin. Seuraava komento poistaa myös tämän pinon audit-taulun tietoineen ja lokiryhmän. Tarkista kohde ja vahvista vain, kun et enää tarvitse tapahtumia.

```powershell
sam delete --stack-name forestqa-lab --region eu-north-1
```

Varmista CloudFormationista DELETE_COMPLETE. Tarkista S3:sta mahdolliset jäljellä olevat asennuspaketit. Yhteinen SAM-säilö voi palvella muitakin projekteja.
