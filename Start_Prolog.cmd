@echo off
cd /d "%~dp0"
if exist "%ProgramFiles%\swipl\bin\swipl-win.exe" (
    start "" "%ProgramFiles%\swipl\bin\swipl-win.exe" -s "%~dp0prolog\main.pl"
    exit /b
)
where swipl-win.exe >nul 2>&1
if not errorlevel 1 (
    start "" swipl-win.exe -s "%~dp0prolog\main.pl"
    exit /b
)
echo SWI-Prolog was not found.
pause
