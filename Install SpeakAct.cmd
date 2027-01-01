@echo off
title SpeakAct
if not exist "%~dp0legacy\install.ps1" (
  echo Unzip the whole folder first, then open this file again.
  echo Decompresse d abord tout le dossier, puis rouvre ce fichier.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0legacy\install.ps1"
if errorlevel 1 (echo. & echo The installation stopped. Read the message above. / L installation s est arretee. Lis le message ci-dessus.)
pause
