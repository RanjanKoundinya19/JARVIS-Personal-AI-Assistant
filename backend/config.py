import os
import sys
from pathlib import Path

# Base Paths (Using abspath to avoid WinError 5 on Python 3.8 Windows sandbox)
CURRENT_FILE = os.path.abspath(__file__)
BACKEND_DIR = Path(os.path.dirname(CURRENT_FILE))
BASE_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "jarvis.db"

# Saved Documents Directory Resolution
PROJECT_DOCS_DIR = BASE_DIR / "saved_documents"
PROJECT_DOCS_DIR.mkdir(parents=True, exist_ok=True)

def resolve_desktop_dir() -> Path:
    """Finds the best writable Desktop or document repository path."""
    candidates = [
        Path(os.path.expanduser("~")) / "Desktop",
        Path(os.path.expanduser("~")) / "OneDrive" / "Desktop",
        Path(r"C:\Users\Ranjan Koundinya R\.gemini\antigravity\scratch\Desktop"),
        PROJECT_DOCS_DIR
    ]
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            test_file = candidate / ".jarvis_write_test"
            test_file.write_text("test")
            test_file.unlink()
            return candidate
        except Exception:
            continue
    return PROJECT_DOCS_DIR

DESKTOP_DIR = resolve_desktop_dir()

# User and Media Settings
USER_NAME = "sir"
MUSIC_DIR = os.path.join(os.path.expanduser("~"), "Music")

# API Keys and AI Settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"]

# Server settings
HOST = "127.0.0.1"
PORT = int(os.getenv("PORT", "8000"))
