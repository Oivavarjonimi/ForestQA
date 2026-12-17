@echo off
setlocal EnableExtensions DisableDelayedExpansion
title ForestQA - AWS Stockholm
echo === ForestQA Cloud Edition / Windows 11 / eu-north-1 ===
set "ROOT=E:\Ohjelmointi\ForestQA-Cloud"
if exist "%~dp0..\cloud\template.yaml" set "ROOT=%~dp0.."
if exist "%~dp0cloud\template.yaml" set "ROOT=%~dp0."
if exist "%CD%\cloud\template.yaml" set "ROOT=%CD%"
if not "%~1"=="" set "ROOT=%~f1"
if not exist "%ROOT%\cloud\requirements.txt" goto missing
if not exist "%ROOT%\cloud\template.yaml" goto missing
pushd "%ROOT%" || goto missing
echo Projekti: "%CD%"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PIP_NO_CACHE_DIR=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "AWS_REGION=eu-north-1"
set "AWS_DEFAULT_REGION=eu-north-1"
set "AWS_PAGER="
set "AWS_EC2_METADATA_DISABLED=true"
set "AWS_ACCESS_KEY_ID="
set "AWS_SECRET_ACCESS_KEY="
set "AWS_SESSION_TOKEN="
set "AWS_SECURITY_TOKEN="
set "AWS_PROFILE="
set "AWS_DEFAULT_PROFILE="
set "VIRTUAL_ENV="
set "WORK=%LOCALAPPDATA%\ForestQA"
if exist E:\ set "WORK=E:\Temp\ForestQA-%USERNAME%"
if not exist "%WORK%\tmp" mkdir "%WORK%\tmp"
if not exist "%WORK%\tmp" goto failed
set "TEMP=%WORK%\tmp"
set "TMP=%TEMP%"
echo Valiaikaistiedostot: "%TEMP%"
powershell.exe -NoProfile -Command "if ($env:Path.Length -gt 6700) { exit 1 }"
if errorlevel 1 set "PATH=%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\WindowsPowerShell\v1.0;%SystemRoot%\py;%LocalAppData%\Programs\Python\Launcher;%ProgramFiles%\Python311;%ProgramFiles%\Python312"
set "PATH=%SystemRoot%\System32;%SystemRoot%;%SystemRoot%\System32\WindowsPowerShell\v1.0;E:\Program Files\Amazon\AWSCLIV2;%ProgramFiles%\Amazon\AWSCLIV2;E:\Program Files\Amazon\AWSSAMCLI\bin;%ProgramFiles%\Amazon\AWSSAMCLI\bin;%PATH%"
echo [1/5] ForestQA Python
set "PY=%CD%\.venv\Scripts\python.exe"
if exist "%PY%" goto packages
py -3.12 -m venv .venv
if exist "%PY%" goto packages
py -3.11 -m venv .venv
if exist "%PY%" goto packages
python -m venv .venv
if not exist "%PY%" goto failed
:packages
"%PY%" -c "import sys; print(sys.version); assert sys.prefix != sys.base_prefix and sys.version_info >= (3,10)"
if errorlevel 1 goto failed
"%PY%" -m pip install -r cloud\requirements.txt "boto3[crt]>=1.41.0,<2"
if errorlevel 1 goto failed
"%PY%" -c "import boto3, botocore, awscrt; from botocore.compat import HAS_CRT; print('Boto3', boto3.__version__, 'Botocore', botocore.__version__, 'AWS CRT', awscrt.__version__); raise SystemExit(0 if HAS_CRT else 'AWS CRT ei ole aktiivinen. Tarkista BOTO_DISABLE_CRT.')"
if errorlevel 1 goto failed
echo [2/5] AWS CLI
aws.exe --version
if errorlevel 1 goto noaws
echo [3/5] AWS SAM CLI
set "SAMENV=%LOCALAPPDATA%\ForestQA\.venv-sam"
if exist E:\ set "SAMENV=E:\Ohjelmointi\ForestQA-Tools-%USERNAME%\.venv-sam"
if exist "%SAMENV%\Scripts\sam.exe" set "PATH=%SAMENV%\Scripts;%PATH%"
call :checksam
if not errorlevel 1 goto login
echo SAM puuttuu tai sen Python-ymparisto antoi virheen.
echo Alkuperaiseen MSI-asennukseen ei tehda muutoksia.
echo Vaihtoehto: asenna erillinen AWS SAM CLI PyPI:sta kansioon "%SAMENV%".
echo Asennus vaatii vapaata levytilaa. Vain erillista ymparistoa muutetaan.
choice /C KE /N /M "Asenna erillinen SAM CLI? [K/E] "
if errorlevel 2 goto samfail
if not errorlevel 1 goto samfail
"%PY%" -m venv "%SAMENV%"
if errorlevel 1 goto samfail
"%SAMENV%\Scripts\python.exe" -m pip install --upgrade aws-sam-cli
if errorlevel 1 goto samfail
if not exist "%SAMENV%\Scripts\sam.exe" goto samfail
set "PATH=%SAMENV%\Scripts;%PATH%"
call :checksam
if errorlevel 1 goto samfail
:login
echo [4/5] AWS-tili ja profiili
aws.exe configure list-profiles > "%WORK%\profiles.txt"
if errorlevel 1 goto failed
set "AWS_PROFILE=forestqa"
findstr /X /L /C:"forestqa" "%WORK%\profiles.txt" >nul
if errorlevel 1 goto newprofile
aws.exe sts get-caller-identity --query Account --output text
if not errorlevel 1 goto verify
aws.exe configure get credential_process --profile forestqa | findstr /I /L /C:"--profile forestqa-login" >nul
if errorlevel 1 goto existing
goto signin
:newprofile
echo Luodaan AWS CLI -profiili forestqa. Kirjautumisprofiili on forestqa-login.
echo Profiilit tallentuvat AWS-asetuksiisi. Valitse alueeksi eu-north-1.
choice /C KE /N /M "Jatka selainkirjautumiseen? [K/E] "
if errorlevel 2 goto failed
if not errorlevel 1 goto failed
aws.exe login --profile forestqa-login --region eu-north-1
if errorlevel 1 goto authfail
aws.exe configure set credential_process "aws configure export-credentials --profile forestqa-login --format process" --profile forestqa
if errorlevel 1 goto failed
aws.exe configure set region eu-north-1 --profile forestqa
if errorlevel 1 goto failed
goto account
:signin
aws.exe login --profile forestqa-login --region eu-north-1
if errorlevel 1 goto authfail
:account
aws.exe sts get-caller-identity --query Account --output text
if errorlevel 1 goto authfail
:verify
echo [5/5] Boto3, paketointi ja SAM-mallin tarkistus
"%PY%" -B -c "import boto3; s=boto3.Session(); print('AWS:',s.region_name,s.client('sts').get_caller_identity()['Account']); assert s.region_name=='eu-north-1'"
if errorlevel 1 goto authfail
"%PY%" -B -m cloud.package_code
if errorlevel 1 goto failed
call sam validate --template-file cloud\template.yaml --region eu-north-1 --profile forestqa
if errorlevel 1 goto failed
echo.
echo OK - tarkista ylla nakyva AWS-tilinumero. Pilviresursseja ei luotu.
echo PowerShell avautuu projektikansioon. Sulje se komennolla exit.
set "VIRTUAL_ENV=%CD%\.venv"
set "PATH=%VIRTUAL_ENV%\Scripts;%PATH%"
powershell.exe -NoLogo -NoProfile -NoExit -Command "$py = $env:PY; Write-Host 'ForestQA / forestqa / eu-north-1'; Get-Command aws,sam,python | Select-Object Name,Source"
popd
exit /b 0

:checksam
where.exe sam
if errorlevel 1 exit /b 1
call sam --version > "%WORK%\sam-check.txt" 2>&1
set "SAMRC=%ERRORLEVEL%"
type "%WORK%\sam-check.txt"
if not "%SAMRC%"=="0" exit /b 1
findstr /I /C:"pywin32_bootstrap" /C:"Error processing line" /C:"Traceback" "%WORK%\sam-check.txt" >nul
if not errorlevel 1 exit /b 1
findstr /I /C:"SAM CLI" "%WORK%\sam-check.txt" >nul
exit /b %ERRORLEVEL%

:missing
echo ForestQA-projektia ei loytynyt. Kopioi BAT projektin juureen tai anna polku argumenttina.
pause
exit /b 1
:noaws
echo Asenna AWS CLI v2: https://awscli.amazonaws.com/AWSCLIV2.msi
goto failed
:samfail
echo Korjaa AWS SAM CLI Windowsin asennusohjelmalla ja yrita uudelleen.
goto failed
:existing
echo Nykyinen forestqa-profiili ei toimi. Sen asetuksia ei korvattu.
echo Jos profiili on SSO-profiili, suorita aws sso login --profile forestqa
goto failed
:authfail
echo Tarkista AWS-oikeudet ja kirjautuminen. aws login vaatii AWS CLI 2.32.0 tai uudemman.
:failed
echo Keskeytetty. Tarkista virheilmoitus ylla. Julkaisua ei kaynnistetty.
popd
pause
exit /b 1
