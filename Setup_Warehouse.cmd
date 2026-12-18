@echo off
setlocal
cd /d "%~dp0"

if exist ".runtime\python\tools\python.exe" (
    echo The project already has a local Python runtime.
    echo Open Start_Warehouse.cmd to run the application.
    pause
    exit /b 0
)
if exist ".venv\Scripts\python.exe" goto install

where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3.12 -m venv .venv
    if exist ".venv\Scripts\python.exe" goto install
    py -3.13 -m venv .venv
    if exist ".venv\Scripts\python.exe" goto install
)

where python.exe >nul 2>&1
if not errorlevel 1 (
    python -m venv .venv
    if exist ".venv\Scripts\python.exe" goto install
)

echo Install 64-bit Python 3.12 or 3.13 from python.org, then reopen this file.
pause
exit /b 1

:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
)
echo Setup complete. Open Start_Warehouse.cmd.
pause
exit /b 0
