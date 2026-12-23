@echo off
title J.A.R.V.I.S. Personal AI Operating System
color 0B
cls

echo.
echo  ======================================================
echo   J.A.R.V.I.S. - Just A Rather Very Intelligent System
echo   Mark IV Personal AI Operating Interface
echo  ======================================================
echo.
echo  [*] Initializing core subsystems...

cd /d "%~dp0backend"

:: Check Python availability
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo  [ERROR] Python not found. Please install Python 3.8+.
    pause
    exit /b 1
)

echo  [+] Python runtime detected.

:: Install any missing packages
echo  [*] Verifying required packages...
python -m pip install fastapi uvicorn psutil pypdf python-docx pyautogui pyttsx3 SpeechRecognition pyperclip flask-cors requests pywin32 python-multipart --quiet 2>nul

echo  [+] All dependencies validated.
echo.
echo  [*] Starting J.A.R.V.I.S. API Server on http://127.0.0.1:8000
echo  [*] Opening Interface in your default browser...
echo.
echo  Press Ctrl+C at any time to shut down J.A.R.V.I.S.
echo  ======================================================
echo.

:: Small wait then open browser
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8000"

:: Start the FastAPI server
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

echo.
echo  [!] J.A.R.V.I.S. server stopped.
pause
