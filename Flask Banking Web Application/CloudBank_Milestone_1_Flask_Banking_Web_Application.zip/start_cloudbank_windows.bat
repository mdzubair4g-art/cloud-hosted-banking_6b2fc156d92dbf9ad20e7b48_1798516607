@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo          CloudBank - Milestone 1
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    py -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment. Make sure Python 3.10+ is installed.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo Installing Flask dependency...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Dependency installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

if not defined FLASK_SECRET_KEY (
    for /f %%i in ('python -c "import secrets; print(secrets.token_hex(32))"') do set FLASK_SECRET_KEY=%%i
)

echo.
echo CloudBank is starting. Open http://127.0.0.1:5000 in your browser.
echo Keep this window open while using the application.
echo Press Ctrl+C to stop the server.
echo.
python run.py
pause
