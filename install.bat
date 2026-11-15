@echo off
setlocal enableextensions
cd /d "%~dp0"
echo ===================================================
echo   SmoothRoad Oriental - Installation
echo ===================================================

rem ---------- Python ----------
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo [ERREUR] Python 3.10 ou plus recent est introuvable.
  echo Installez-le depuis https://www.python.org/downloads/ en cochant "Add python.exe to PATH".
  pause
  exit /b 1
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo [ERREUR] Python 3.10 ou plus recent est requis.
  pause
  exit /b 1
)

rem ---------- Fichier .env ----------
if not exist .env (
  copy /y .env.example .env >nul
  echo [OK] Fichier .env cree a partir de .env.example.
) else (
  echo [OK] Fichier .env deja present - conserve.
)

rem ---------- Environnement virtuel + backend ----------
if not exist backend\.venv\Scripts\python.exe (
  echo [..] Creation de l'environnement virtuel...
  %PY% -m venv backend\.venv
  if errorlevel 1 goto :fail
)
set "VPY=%~dp0backend\.venv\Scripts\python.exe"
"%VPY%" -m pip install --upgrade pip
echo [..] Installation des dependances du backend...
"%VPY%" -m pip install -r backend\requirements-dev.txt
if errorlevel 1 goto :fail

rem ---------- Module IA (optionnel) ----------
echo.
set "INSTALL_AI="
set /p INSTALL_AI="Installer aussi le module IA - PyTorch et YOLOv8, environ 2 Go ? [o/N] : "
if /i "%INSTALL_AI%"=="o" (
  "%VPY%" -m pip install -r ai\requirements.txt
  if errorlevel 1 (
    echo [ATTENTION] Echec de l'installation du module IA. Le backend fonctionne sans.
  )
) else (
  echo [--] Module IA ignore. Relancez install.bat plus tard pour l'ajouter.
)

rem ---------- Base de donnees ----------
echo [..] Creation de la base de donnees...
pushd backend
set "FLASK_APP=run.py"
"%VPY%" -m flask db upgrade
if errorlevel 1 (
  echo [ATTENTION] Les migrations ont echoue, tentative avec init_db.py...
  "%VPY%" init_db.py
  if errorlevel 1 (
    popd
    goto :fail
  )
)

rem ---------- Tests backend ----------
echo [..] Lancement des tests du backend...
"%VPY%" -m pytest -q
if errorlevel 1 (
  echo [ATTENTION] Certains tests du backend echouent. Copiez la sortie ci-dessus pour obtenir de l'aide.
) else (
  echo [OK] Tests du backend reussis.
)
popd

rem ---------- Tests du module IA ----------
pushd ai
"%VPY%" -m pytest -q
if errorlevel 1 (
  echo [ATTENTION] Certains tests du module IA echouent.
) else (
  echo [OK] Tests du module IA reussis.
)
popd

rem ---------- Flutter (optionnel) ----------
where flutter >nul 2>nul
if errorlevel 1 (
  echo.
  echo [--] Flutter est introuvable : application mobile non preparee.
  echo      Installez Flutter ^(https://docs.flutter.dev/get-started/install/windows^) puis relancez install.bat.
  goto :done
)
echo [..] Preparation de l'application Flutter...
if not exist mobile\android\app (
  if exist mobile\_tmp_android rmdir /s /q mobile\_tmp_android
  call flutter create --platforms=android --project-name smoothroad_mobile --org ma.smoothroad mobile\_tmp_android
  if errorlevel 1 goto :fail
  xcopy /e /i /y /q mobile\_tmp_android\android mobile\android >nul
  rmdir /s /q mobile\_tmp_android
)
pushd mobile
call flutter pub get
if errorlevel 1 (
  popd
  goto :fail
)
popd
"%VPY%" scripts\configure_android.py

:done
echo.
echo ===================================================
echo   Installation terminee.
echo   1. Editez .env  ^(cle Google Maps : docs\google-maps.md^)
echo   2. Lancez start.bat pour demarrer le serveur
echo   3. Lancez "start.bat mobile" pour l'application
echo ===================================================
pause
exit /b 0

:fail
echo.
echo [ERREUR] L'installation a echoue. Lisez le message ci-dessus.
pause
exit /b 1
