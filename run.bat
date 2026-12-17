@echo off
setlocal
cd /d "%~dp0"

set "PY="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) and sys.maxsize > 2**32 else 1)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) and sys.maxsize > 2**32 else 1)" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto :need_python

if not exist "src\main.py" goto :missing_files
if not exist "requirements.txt" goto :missing_files

rem A .venv copied from another computer contains absolute paths and cannot be reused.
rem Verify the interpreter by making it write a marker; a broken stub may still exit 0.
set "VENV_OK="
if exist ".venv\Scripts\python.exe" (
  if exist ".venv\.venv_ok" del /q ".venv\.venv_ok" >nul 2>nul
  ".venv\Scripts\python.exe" -c "open('.venv/.venv_ok','w').close()" >nul 2>nul
  if exist ".venv\.venv_ok" set "VENV_OK=1"
  if exist ".venv\.venv_ok" del /q ".venv\.venv_ok" >nul 2>nul
)
if not defined VENV_OK (
  if exist ".venv\Scripts\python.exe" (
    echo [setup] The existing .venv does not work on this computer. Rebuilding...
    rmdir /s /q ".venv"
    if exist ".venv\Scripts\python.exe" goto :setup_error
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo [setup] Creating virtual environment...
  %PY% -m venv .venv
  if errorlevel 1 goto :setup_error
)

rem Repair an interrupted first-run install without touching a healthy environment.
".venv\Scripts\python.exe" -c "import pygame, cv2, numpy" >nul 2>nul
if errorlevel 1 (
  echo [setup] Installing dependencies. The first run needs internet access...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check
  if errorlevel 1 goto :setup_error
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
  if errorlevel 1 goto :setup_error
)

if not exist "assets" (
  echo [warn] assets folder not found. The game will use placeholder art and sound.
)

rem Environment self-check: run.bat --doctor
if /I "%~1"=="--doctor" goto :doctor

echo [run] Starting Flow Agent...
".venv\Scripts\python.exe" "src\main.py" %*
if errorlevel 1 (
  echo.
  echo [hint] If the game failed to start, run this file from cmd.exe and check the error above.
  pause
)
exit /b 0

:need_python
echo.
echo [error] Python 3.10+ 64-bit was not found.
echo Install Python from https://www.python.org/downloads/windows/
echo During installation, enable "Add python.exe to PATH".
echo Then double-click this file again.
pause
exit /b 1

:missing_files
echo.
echo [error] Project files are incomplete. Keep src\, assets\, requirements.txt and this .bat together.
echo If you only copied src\, copy the whole extracted folder instead.
pause
exit /b 1

:setup_error
echo.
echo [error] Environment setup failed.
echo Check that this folder is writable, that Python 3.10+ 64-bit is installed,
echo and that the computer can access the internet for the first run.
pause
exit /b 1

:doctor
echo [doctor] Running environment self-check...
".venv\Scripts\python.exe" "tools\doctor.py"
echo.
pause
exit /b 0
