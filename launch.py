#!/usr/bin/env python3
"""
J.A.R.V.I.S. Launcher Script
Run this from project root to start the AI operating system.
"""
import subprocess
import sys
import os
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).parent
BACKEND_DIR = BASE_DIR / "backend"
PORT = 8000
HOST = "127.0.0.1"

def check_packages():
    required = [
        "fastapi", "uvicorn", "psutil", "pypdf", "docx",
        "pyautogui", "pyttsx3", "speech_recognition", "pyperclip",
        "requests", "multipart"
    ]
    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            install_name = {
                "docx": "python-docx",
                "speech_recognition": "SpeechRecognition",
                "multipart": "python-multipart"
            }.get(pkg, pkg)
            missing.append(install_name)

    if missing:
        print(f"[*] Installing {len(missing)} missing packages: {', '.join(missing)}")
        subprocess.run([sys.executable, "-m", "pip", "install"] + missing + ["--quiet"], check=False)

def main():
    print()
    print("=" * 56)
    print("  J.A.R.V.I.S. Personal AI Operating System")
    print("  Just A Rather Very Intelligent System — Mark IV")
    print("=" * 56)

    print("[*] Checking Python packages...")
    check_packages()
    print("[+] All systems ready.")

    url = f"http://{HOST}:{PORT}"
    print(f"\n[*] Starting server at {url}")
    print("[*] Press Ctrl+C to shut down J.A.R.V.I.S.\n")

    # Open browser after short delay
    def open_browser():
        time.sleep(2.0)
        webbrowser.open(url)

    import threading
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()

    # Start uvicorn
    os.chdir(str(BACKEND_DIR))
    subprocess.run([
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", HOST,
        "--port", str(PORT),
        "--reload"
    ])

if __name__ == "__main__":
    main()
