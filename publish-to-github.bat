@echo off
setlocal
cd /d "%~dp0"
set "REMOTE=https://github.com/Oivavarjonimi/ForestQA.git"

echo ForestQA GitHub -julkaisu
echo.
where git >nul 2>nul
if errorlevel 1 (
  echo VIRHE: Git-komentoa ei loydy. Asenna Git for Windows ja yrita uudelleen.
  pause
  exit /b 1
)

if not exist ".git" (
  git init -b main
  if errorlevel 1 goto :failed
)

 git add -A
if errorlevel 1 goto :failed

git diff --cached --quiet
if errorlevel 1 (
  git commit -m "Publish ForestQA demo"
  if errorlevel 1 goto :failed
) else (
  echo Ei uusia muutoksia committoitavaksi.
)

set "CURRENT_REMOTE="
for /f "delims=" %%R in ('git remote get-url origin 2^>nul') do set "CURRENT_REMOTE=%%R"
if not defined CURRENT_REMOTE (
  git remote remove origin >nul 2>nul
  git remote add origin "%REMOTE%"
  if errorlevel 1 goto :failed
) else (
  if /i not "%CURRENT_REMOTE%"=="%REMOTE%" (
    echo VIRHE: origin osoittaa muualle kuin %REMOTE%
    echo Nykyinen origin: %CURRENT_REMOTE%
    echo Tarkista Git-remote ennen julkaisua.
    pause
    exit /b 1
  )
)

git push -u origin HEAD:main
if errorlevel 1 (
  echo.
  echo Push ei onnistunut. Jos GitHub-repossa on jo README tai muuta historiaa,
  echo yhdista historiat kasin ennen uutta yritysta. Tama tiedosto ei ylikirjoita sita.
  goto :failed
)

echo.
echo ForestQA julkaistiin: %REMOTE%
pause
exit /b 0

:failed
echo.
echo Julkaisu epaonnistui. Tarkista virheilmoitus ja GitHub-kirjautuminen.
pause
exit /b 1
