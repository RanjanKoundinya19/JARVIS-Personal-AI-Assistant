import subprocess
import webbrowser
import os
import time
import re
import ctypes
from typing import Dict, Any, List, Optional
import pyautogui

from database import log_automation, add_task

# Known application executable paths on Windows
CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.join(os.path.expanduser("~"), r"AppData\Local\Google\Chrome\Application\chrome.exe")
]

VSCODE_PATHS = [
    os.path.join(os.path.expanduser("~"), r"AppData\Local\Programs\Microsoft VS Code\Code.exe"),
    r"C:\Program Files\Microsoft VS Code\Code.exe",
    r"C:\Program Files (x86)\Microsoft VS Code\Code.exe"
]

def find_first_existing(paths: List[str]) -> Optional[str]:
    for p in paths:
        if os.path.exists(p):
            return p
    return None

CHROME_EXE = find_first_existing(CHROME_PATHS)
VSCODE_EXE = find_first_existing(VSCODE_PATHS)

APPS = {
    "notepad": {
        "cmd": ["notepad.exe"],
        "name": "Notepad",
        "aliases": ["notepad", "nodepad", "notpad", "note pad", "text editor"]
    },
    "chrome": {
        "cmd": [CHROME_EXE] if CHROME_EXE else ["start", "chrome"],
        "shell": not bool(CHROME_EXE),
        "name": "Google Chrome",
        "aliases": ["chrome", "crome", "google chrome", "google", "browser", "internet"]
    },
    "calculator": {
        "cmd": ["calc.exe"],
        "name": "Calculator",
        "aliases": ["calc", "calculator", "calclator", "calcy"]
    },
    "vscode": {
        "cmd": [VSCODE_EXE] if VSCODE_EXE else ["code"],
        "shell": not bool(VSCODE_EXE),
        "name": "Visual Studio Code",
        "aliases": ["vscode", "vs code", "visual studio code", "code editor", "code"]
    },
    "paint": {
        "cmd": ["mspaint.exe"],
        "name": "Paint",
        "aliases": ["paint", "mspaint", "ms paint", "drawing"]
    },
    "taskmgr": {
        "cmd": ["taskmgr.exe"],
        "name": "Task Manager",
        "aliases": ["taskmgr", "task manager", "task monitor", "processes"]
    },
    "explorer": {
        "cmd": ["explorer.exe"],
        "name": "File Explorer",
        "aliases": ["explorer", "file explorer", "files", "my computer", "folder", "directories"]
    },
    "cmd": {
        "cmd": ["start", "cmd.exe"],
        "shell": True,
        "name": "Command Prompt",
        "aliases": ["cmd", "command prompt", "terminal", "powershell", "console"]
    }
}

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://www.github.com",
    "stackoverflow": "https://stackoverflow.com",
    "wikipedia": "https://www.wikipedia.org",
    "reddit": "https://www.reddit.com",
    "chatgpt": "https://chatgpt.com",
    "gmail": "https://mail.google.com",
    "twitter": "https://twitter.com",
    "instagram": "https://www.instagram.com"
}

VK_MAP = {
    "volume_up": 0xAF,
    "volume_down": 0xAE,
    "mute": 0xAD,
    "play_pause": 0xB3,
    "next": 0xB0,
    "prev": 0xB1
}

def send_win_key(vk_code: int) -> bool:
    try:
        user32 = ctypes.windll.user32
        user32.keybd_event(vk_code, 0, 0, 0)
        time.sleep(0.05)
        user32.keybd_event(vk_code, 0, 2, 0)
        return True
    except Exception:
        return False

def launch_application(app_key: str) -> Dict[str, Any]:
    key = app_key.strip().lower()
    matched_app = None

    # Check exact key or aliases
    for k, info in APPS.items():
        if key == k or key in info.get("aliases", []):
            matched_app = info
            break
        if any(a in key for a in info.get("aliases", [])):
            matched_app = info
            break

    if not matched_app:
        # Try custom command directly
        try:
            subprocess.Popen(key, shell=True)
            log_automation(f"Launch {key}", "app_launch", "success", f"Executed custom executable: {key}")
            return {"success": True, "message": f"Successfully launched {key}.", "app": key}
        except Exception as e:
            log_automation(f"Launch {key}", "app_launch", "failed", str(e))
            return {"success": False, "message": f"Failed to launch application '{key}': {str(e)}"}

    name = matched_app["name"]
    try:
        cmd = matched_app["cmd"]
        
        # 1. Specialized launchers for guaranteed desktop visibility
        if key in ["notepad", "nodepad", "notpad"] or name == "Notepad":
            try:
                subprocess.Popen(r"C:\Windows\system32\notepad.exe")
            except Exception:
                subprocess.Popen(["notepad.exe"])
        elif key in ["calculator", "calc"] or name == "Calculator":
            try:
                subprocess.Popen(r"C:\Windows\system32\calc.exe")
            except Exception:
                subprocess.Popen(["calc.exe"])
        elif key in ["chrome", "browser"] or name == "Google Chrome":
            target_url = "https://www.google.com"
            if CHROME_EXE:
                subprocess.Popen([CHROME_EXE, target_url])
            else:
                subprocess.Popen(f'start chrome "{target_url}"', shell=True)
        elif key in ["vscode", "code"] or name == "Visual Studio Code":
            if VSCODE_EXE:
                subprocess.Popen([VSCODE_EXE])
            else:
                subprocess.Popen("code", shell=True)
        elif key in ["paint"] or name == "Paint":
            subprocess.Popen(["mspaint.exe"])
        elif key in ["taskmgr"] or name == "Task Manager":
            subprocess.Popen(["taskmgr.exe"])
        elif key in ["explorer"] or name == "File Explorer":
            subprocess.Popen(["explorer.exe"])
        elif key in ["cmd"] or name == "Command Prompt":
            subprocess.Popen("start cmd.exe", shell=True)
        else:
            if isinstance(cmd, list):
                cmd_str = " ".join(f'"{c}"' if " " in c else c for c in cmd)
                subprocess.Popen(f'start "" {cmd_str}', shell=True)
            else:
                subprocess.Popen(str(cmd), shell=True)

        log_automation(f"Launch {name}", "app_launch", "success", f"Initialized {name}")
        return {"success": True, "message": f"Initialized {name}. Running on your desktop, sir.", "app": name}
    except Exception as e:
        log_automation(f"Launch {name}", "app_launch", "failed", str(e))
        return {"success": False, "message": f"Error starting {name}: {str(e)}"}

def open_website(target: str) -> Dict[str, Any]:
    target_clean = target.strip().lower()

    url = WEBSITES.get(target_clean)
    if not url:
        for k, v in WEBSITES.items():
            if k in target_clean:
                url = v
                break

    if not url:
        if target.startswith("http://") or target.startswith("https://"):
            url = target
        elif "." in target and " " not in target:
            url = f"https://{target}"
        else:
            query_encoded = target.replace(" ", "+")
            url = f"https://www.google.com/search?q={query_encoded}"

    try:
        # Open URL exactly ONCE — prefer Chrome direct launch, else os.startfile, else webbrowser
        opened = False
        if CHROME_EXE:
            try:
                subprocess.Popen([CHROME_EXE, url])
                opened = True
            except Exception:
                pass

        if not opened:
            if hasattr(os, "startfile"):
                try:
                    os.startfile(url)
                    opened = True
                except Exception:
                    pass

        if not opened:
            webbrowser.open(url)

        readable = url if len(url) < 45 else url[:42] + "..."
        log_automation(f"Open URL {readable}", "web_browse", "success", f"Opened {url}")
        return {"success": True, "message": f"Opening {readable} for you now, sir.", "url": url}
    except Exception as e:
        log_automation(f"Open URL {target}", "web_browse", "failed", str(e))
        return {"success": False, "message": f"Failed to open website: {str(e)}", "url": url}

def control_media(action: str, query: str = "") -> Dict[str, Any]:
    from media_control import play_music, pause_resume_media, adjust_volume
    act = action.strip().lower()
    if "music" in act or "song" in act or "track" in act:
        return play_music(query or act)
    elif act in ["play", "pause", "play_pause", "toggle_play", "toggle_playback", "pause_music", "resume_music"]:
        return pause_resume_media()
    else:
        return adjust_volume(act)

def create_quick_memo(content: str = None) -> Dict[str, Any]:
    from config import DESKTOP_DIR
    import datetime
    now_str = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    memo_path = DESKTOP_DIR / f"JARVIS_Memo_{now_str}.txt"
    if not content:
        content = (
            "============================================================\n"
            "             J . A . R . V . I . S .   M E M O              \n"
            "============================================================\n"
            f"TIMESTAMP: {datetime.datetime.now().strftime('%A, %B %d, %Y | %I:%M:%S %p')}\n"
            "AUTHOR: Tony Stark (via J.A.R.V.I.S. Mark IV Interface)\n"
            "STATUS: All primary neural protocols validated and operational.\n"
            "------------------------------------------------------------\n"
            "ACTION DIRECTIVES:\n"
            "  1. Telemetry sensors synchronized at peak efficiency.\n"
            "  2. Desktop automation routines standing by for task deployment.\n"
            "  3. Voice matrix calibrated to authentic British male frequency.\n"
            "------------------------------------------------------------\n"
            "Generated autonomously on your Desktop by J.A.R.V.I.S.\n"
            "============================================================\n"
        )
    try:
        with open(memo_path, "w", encoding="utf-8") as f:
            f.write(content)
        try:
            subprocess.Popen(["notepad.exe", str(memo_path)])
        except Exception:
            if hasattr(os, "startfile"):
                os.startfile(str(memo_path))
        log_automation("Auto Write Notepad Memo", "macro", "success", f"Created {memo_path.name}")
        return {
            "success": True,
            "message": "Memorandum generated and opened in Notepad on your desktop, sir.",
            "filepath": str(memo_path),
            "content": content
        }
    except Exception as e:
        log_automation("Auto Write Notepad Memo", "macro", "failed", str(e))
        return {"success": False, "message": f"Failed to create memo: {str(e)}"}

def execute_multistep(steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    results = []
    overall_success = True
    for idx, step in enumerate(steps, 1):
        stype = step.get("type", "").lower()
        step_res = {"step": idx, "type": stype, "status": "ok"}
        try:
            if stype == "memo":
                r = create_quick_memo(step.get("content"))
                step_res.update(r)
            elif stype == "app":
                r = launch_application(step.get("target", ""))
                step_res.update(r)
            elif stype == "website":
                r = open_website(step.get("target", ""))
                step_res.update(r)
            elif stype == "media":
                r = control_media(step.get("action", ""))
                step_res.update(r)
            elif stype == "wait":
                dur = float(step.get("duration", 1.0))
                time.sleep(dur)
                step_res["message"] = f"Waited {dur}s"
            elif stype == "type":
                # Create memorandum and open directly in Notepad
                r = create_quick_memo(step.get("text", ""))
                step_res.update(r)
            elif stype == "task":
                t = add_task(title=step.get("title", "Automated Task"), 
                             description=step.get("description", "Created via multi-step automation"),
                             priority=step.get("priority", "Medium"))
                step_res["message"] = f"Created task: {t['title']}"
            else:
                step_res["status"] = "failed"
                step_res["message"] = f"Unknown step type '{stype}'"
                overall_success = False
        except Exception as e:
            step_res["status"] = "failed"
            step_res["error"] = str(e)
            overall_success = False
        results.append(step_res)

    log_automation(f"Multi-step Routine ({len(steps)} steps)", "macro", 
                   "success" if overall_success else "partial", f"{len(results)} steps executed")
    return {
        "success": overall_success,
        "message": f"Multi-step protocol completed with {len(results)} steps.",
        "steps": results
    }

def parse_and_execute_command(command: str) -> Optional[Dict[str, Any]]:
    """
    Intelligently parses natural language voice or text commands.
    Handles YouTube, Google, Notepad (with typo tolerance like 'nodepad'), Chrome, Calculator, VS Code, etc.
    """
    cmd = command.strip().lower()

    # 0. Calling Jarvis wake phrases
    pure_wake = re.sub(r"[,\.!\?]+", "", cmd).strip()
    if pure_wake in ["jarvis", "hey jarvis", "hello jarvis", "hi jarvis", "ok jarvis", "are you there jarvis", "wake up jarvis"]:
        return {
            "module": "voice",
            "action": "wake_greeting",
            "result": {
                "success": True,
                "message": "At your service, sir. All core protocols are operational. How can I assist you?",
                "response_text": "At your service, sir. All core protocols are operational. How can I assist you?"
            }
        }

    # 1. YouTube Play / Search — handle all variants:
    #    "play X on youtube", "play X in youtube", "play X youtube",
    #    "search X on youtube", "watch X on youtube", "listen to X on youtube",
    #    "open youtube and play X", "youtube play X", "youtube search X"
    
    # Pattern A: "play/search/watch/listen to/stream X on/in/from youtube"
    m_yt_play = re.search(
        r"(?:play|search(?:\s+for)?|watch|listen\s+to|stream|find)\s+(.+?)\s+(?:on|in|at|from)\s+you\s*tube",
        cmd
    )
    if m_yt_play:
        q = m_yt_play.group(1).strip()
        encoded = q.replace(" ", "+")
        url = f"https://www.youtube.com/results?search_query={encoded}"
        res = open_website(url)
        res["message"] = f"Playing '{q}' on YouTube, sir."
        return {"module": "automation", "action": "youtube_search", "result": res}

    # Pattern B: "play/search/watch X youtube" (no on/in)
    m_yt_no_on = re.search(
        r"(?:play|search(?:\s+for)?|watch|listen\s+to|stream)\s+(.+?)\s+you\s*tube\s*$",
        cmd
    )
    if m_yt_no_on:
        q = m_yt_no_on.group(1).strip()
        encoded = q.replace(" ", "+")
        url = f"https://www.youtube.com/results?search_query={encoded}"
        res = open_website(url)
        res["message"] = f"Playing '{q}' on YouTube, sir."
        return {"module": "automation", "action": "youtube_search", "result": res}

    # Pattern C: "open youtube and play X" / "go to youtube and play X"
    m_yt_open_play = re.search(
        r"(?:open|go\s+to|launch)\s+you\s*tube\s+(?:and\s+)?(?:play|search(?:\s+for)?|watch|find)\s+(.+)",
        cmd
    )
    if m_yt_open_play:
        q = m_yt_open_play.group(1).strip()
        encoded = q.replace(" ", "+")
        url = f"https://www.youtube.com/results?search_query={encoded}"
        res = open_website(url)
        res["message"] = f"Playing '{q}' on YouTube, sir."
        return {"module": "automation", "action": "youtube_search", "result": res}

    # 2. General YouTube Opening or Search (youtube is in cmd but no play command matched)
    if "youtube" in cmd or "you tube" in cmd:
        m_yt_q = re.search(r"you\s*tube\s+(?:play|search(?:\s+for)?|watch|find)?\s*(.+)", cmd)
        if m_yt_q:
            remainder = m_yt_q.group(1).strip()
            if remainder and not any(k == remainder or remainder.startswith(k)
                                     for k in ["app", "website", "page", "dot com", "open", "launch", "home"]):
                encoded = remainder.replace(" ", "+")
                url = f"https://www.youtube.com/results?search_query={encoded}"
                res = open_website(url)
                res["message"] = f"Searching for '{remainder}' on YouTube, sir."
                return {"module": "automation", "action": "youtube_search", "result": res}
        res = open_website("https://www.youtube.com")
        res["message"] = "Opening YouTube for you now, sir."
        return {"module": "automation", "action": "open_website", "result": res}

    # 3. Google Search
    m_g_search = re.search(r"(?:search\s+for|search|google)\s+(.+?)(?:\s+(?:on|in)\s+google)?$", cmd)
    if m_g_search and not any(cmd.startswith(k) for k in ["open google", "launch google"]):
        q = m_g_search.group(1).strip()
        if q not in ["google", "chrome"]:
            encoded = q.replace(" ", "+")
            url = f"https://www.google.com/search?q={encoded}"
            res = open_website(url)
            res["message"] = f"Searching for {q} on Google, sir."
            return {"module": "automation", "action": "google_search", "result": res}

    # 4. Applications (Notepad, Chrome, Calculator, VS Code, Paint, Task Manager, etc.)
    # Support typo 'nodepad'
    for app_key, app_data in APPS.items():
        for alias in app_data.get("aliases", []):
            pattern = r"\b" + re.escape(alias) + r"\b"
            if re.search(pattern, cmd):
                res = launch_application(app_key)
                return {"module": "automation", "action": "app_launch", "result": res}

    # 5. Other Websites (GitHub, Gmail, Wikipedia, Reddit, ChatGPT, etc.)
    for web_key, web_url in WEBSITES.items():
        if web_key in cmd:
            res = open_website(web_url)
            return {"module": "automation", "action": "open_website", "result": res}

    # 6. Direct URLs
    m_web = re.search(r"\b(?:open|go to|browse)\s+(?:the\s+)?(https?://\S+|www\.\S+|[a-z0-9\.\-]+(?:\.com|\.org|\.net|\.io|\.edu|\.gov|\.ai))\b", cmd)
    if m_web:
        url = m_web.group(1)
        res = open_website(url)
        return {"module": "automation", "action": "open_website", "result": res}

    # 7. Media & Music Controls
    m_play = re.search(r"^(?:play\s+music|play\s+a?\s*song|play\s+(.+))$", cmd)
    if m_play and not any(k in cmd for k in ["youtube", "video", "game"]):
        track_query = m_play.group(1) if m_play.group(1) else ""
        from media_control import play_music
        res = play_music(track_query)
        return {"module": "automation", "action": "play_music", "result": res}

    if any(phrase in cmd for phrase in ["volume up", "increase volume", "raise volume", "turn it up"]):
        res = control_media("volume_up")
        return {"module": "automation", "action": "media", "result": res}
    if any(phrase in cmd for phrase in ["volume down", "decrease volume", "lower volume", "turn it down"]):
        res = control_media("volume_down")
        return {"module": "automation", "action": "media", "result": res}
    if any(phrase in cmd for phrase in ["mute audio", "mute sound", "unmute", "silence audio", "mute"]):
        res = control_media("mute")
        return {"module": "automation", "action": "media", "result": res}
    if any(phrase in cmd for phrase in ["pause music", "resume music", "play music", "play audio", "pause video", "toggle playback", "pause"]):
        res = control_media("play_pause")
        return {"module": "automation", "action": "media", "result": res}
    if any(phrase in cmd for phrase in ["next song", "next track", "skip song"]):
        res = control_media("next")
        return {"module": "automation", "action": "media", "result": res}
    if any(phrase in cmd for phrase in ["previous song", "previous track"]):
        res = control_media("prev")
        return {"module": "automation", "action": "media", "result": res}

    # 8. Multi-step prompt pattern: "open notepad and type ..."
    m_type_note = re.search(r"\b(?:open (?:notepad|nodepad) and type|write in (?:notepad|nodepad)|type in (?:notepad|nodepad))\s+(.+)", cmd)
    if m_type_note:
        text_to_type = m_type_note.group(1).strip()
        steps = [
            {"type": "app", "target": "notepad"},
            {"type": "wait", "duration": 1.0},
            {"type": "type", "text": text_to_type + "\n"}
        ]
        res = execute_multistep(steps)
        return {"module": "automation", "action": "multistep", "result": res}

    return None
