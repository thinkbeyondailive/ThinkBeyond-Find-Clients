@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0launcher.py" %1
) else (
    where python.exe >nul 2>nul
    if errorlevel 1 (
        echo Python 3.9 or newer is required. Install from https://www.python.org/downloads/windows/
        pause
        exit /b 1
    )
    python "%~dp0launcher.py" %1
)
set "result=%errorlevel%"
echo.
if not "%result%"=="0" echo Command did not complete successfully. See the message above.
pause
exit /b %result%
