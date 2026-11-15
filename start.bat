@echo off
setlocal enableextensions
cd /d "%~dp0"

rem Usage :  start.bat          -> demarre le serveur backend
rem          start.bat mobile   -> lance l'application Flutter
rem          start.bat all      -> les deux (backend dans une nouvelle fenetre)

if not exist backend\.venv\Scripts\python.exe (
  echo Environnement introuvable. Lancez d'abord install.bat.
  pause
  exit /b 1
)

set "PORT=5000"
set "API_BASE_URL=http://10.0.2.2:5000"
if exist .env (
  for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
    if /i "%%a"=="PORT" set "PORT=%%b"
    if /i "%%a"=="API_BASE_URL" set "API_BASE_URL=%%b"
  )
)

if /i "%~1"=="mobile" goto :mobile
if /i "%~1"=="all" goto :all
goto :backend

:all
start "SmoothRoad - backend" cmd /k ""%~f0""
timeout /t 6 /nobreak >nul
goto :mobile

:mobile
where flutter >nul 2>nul
if errorlevel 1 (
  echo Flutter est introuvable. Voir README.md.
  pause
  exit /b 1
)
if not exist mobile\android\app (
  echo Projet Android absent. Relancez install.bat.
  pause
  exit /b 1
)
echo Application mobile -> serveur : %API_BASE_URL%
pushd mobile
call flutter run --dart-define=API_BASE_URL=%API_BASE_URL%
popd
exit /b 0

:backend
pushd backend
set "FLASK_APP=run.py"
".venv\Scripts\python.exe" -m flask db upgrade
echo.
echo Serveur SmoothRoad : http://localhost:%PORT%/api/health
echo Arret : Ctrl+C
echo.
".venv\Scripts\python.exe" -m flask run --host 0.0.0.0 --port %PORT% --debug
popd
pause
