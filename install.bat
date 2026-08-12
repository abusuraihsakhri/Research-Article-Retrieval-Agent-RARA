@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo Scholarly Retrieval Agent - Installation
echo ============================================

where py >nul 2>&1
if %errorlevel% neq 0 where python >nul 2>&1
if %errorlevel% neq 0 (
    echo Python was not found.
    echo Install Python 3.11+ and enable "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    where py >nul 2>&1
    if %errorlevel% equ 0 (py -3 -m venv .venv) else (python -m venv .venv)
    if not exist ".venv\Scripts\python.exe" (
        echo Could not create the virtual environment.
        pause
        exit /b 1
    )
)

if not exist ".venv\Scripts\pip.exe" (
    echo Repairing the virtual environment package manager...
    .venv\Scripts\python.exe -m ensurepip --upgrade
    if errorlevel 1 (
        echo The virtual environment is incomplete. Delete the .venv folder and run install.bat again.
        pause
        exit /b 1
    )
)

echo Installing Python dependencies...
.venv\Scripts\python.exe -m pip install --upgrade pip
if %errorlevel% neq 0 exit /b 1

.venv\Scripts\python.exe -m pip install -r requirements.txt
if %errorlevel% neq 0 exit /b 1

echo Installing Chromium for Playwright...
set NODE_OPTIONS=--use-system-ca
.venv\Scripts\python.exe -m playwright install chromium
if %errorlevel% neq 0 (
    echo WARNING: Bundled Chromium could not be downloaded.
    echo The app can use an installed Edge/Chrome browser if configured in .env.
)

if not exist ".env" copy ".env.example" ".env" >nul
if not exist "data\input" mkdir "data\input"
if not exist "data\papers" mkdir "data\papers"
if not exist "data\logs" mkdir "data\logs"
if not exist "data\browser_profile" mkdir "data\browser_profile"

echo.
echo Installation complete.
echo Next: double-click run.bat to open the user interface.
pause
