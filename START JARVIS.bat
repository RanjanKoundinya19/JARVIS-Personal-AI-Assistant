@echo off
title J.A.R.V.I.S. — AI Operating System
color 0B
cls

echo.
echo  ============================================================
echo       J . A . R . V . I . S .
echo       Just A Rather Very Intelligent System  ^|  Mark IV
echo  ============================================================
echo.
echo  [*] Booting core subsystems...
echo.

:: Navigate to backend folder
cd /d "%~dp0backend"

:: Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    color 0C
    echo  [ERROR] Python is not installed or not in PATH.
    echo  Please install Python 3.8+ from https://python.org
    echo.
    pause
    exit /b 1
)

echo  [+] Python detected.

:: Check if uvicorn is available, install if missing
python -c "import uvicorn" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo  [*] Installing uvicorn...
    python -m pip install uvicorn fastapi --quiet
)

echo  [+] Server engine ready.
echo.
echo  ============================================================
echo   Opening J.A.R.V.I.S. at:  http://127.0.0.1:8000
echo  ============================================================
echo.
echo  Keep this window open while using JARVIS.
echo  Close this window (or press Ctrl+C) to shut down.
echo.

:: Wait 2 seconds then open browser
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8000"

:: Start the server
python -m uvicorn main:app --host 127.0.0.1 --port 8000

:: If server exits
echo.
color 0C
echo  [!] J.A.R.V.I.S. has shut down.
pause
