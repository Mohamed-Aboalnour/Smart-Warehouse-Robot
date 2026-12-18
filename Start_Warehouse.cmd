@echo off
cd /d "%~dp0"
if exist ".runtime\python\tools\python.exe" (
    ".runtime\python\tools\python.exe" -B -m gui.app
    if errorlevel 1 pause
    exit /b
)
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B -m gui.app
    if errorlevel 1 pause
    exit /b
)
where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3 -B -m gui.app
    if errorlevel 1 pause
    exit /b
)
python -B -m gui.app
if errorlevel 1 pause
