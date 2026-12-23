"""
Media & Music Control Module for JARVIS
Supports YouTube playback, local audio playback, and system media volume keys.
"""

import os
import random
import webbrowser
import pyautogui
import config
from voice_engine import speak
from database import log_automation

# Disable PyAutoGUI fail-safe exception when mouse is near screen corner
pyautogui.FAILSAFE = False

def press_media_key(key_name: str):
    """Safely triggers media keystrokes using native Windows user32 or PyAutoGUI."""
    vk_map = {
        'volumeup': 0xAF,
        'volumedown': 0xAE,
        'volumemute': 0xAD,
        'playpause': 0xB3,
        'nexttrack': 0xB0,
        'prevtrack': 0xB1
    }
    # 1. Native Windows keybd_event (bypasses any cursor failsafe)
    if key_name in vk_map:
        try:
            import ctypes
            user32 = ctypes.windll.user32
            vk = vk_map[key_name]
            user32.keybd_event(vk, 0, 0, 0)
            user32.keybd_event(vk, 0, 2, 0)
            return True
        except Exception:
            pass
    # 2. PyAutoGUI fallback
    try:
        pyautogui.press(key_name)
        return True
    except Exception:
        return False

def play_music(query: str = ""):
    """
    Plays music based on user query:
    1. Checks local music directory first.
    2. Fallback to YouTube streaming automatically.
    """
    clean_query = query.replace("play", "").replace("music", "").replace("song", "").strip()
    
    # 1. Local Music Check
    if os.path.exists(config.MUSIC_DIR):
        local_songs = [f for f in os.listdir(config.MUSIC_DIR) if f.endswith(('.mp3', '.wav', '.m4a'))]
        if local_songs:
            # If specific song mentioned
            matched = [s for s in local_songs if clean_query in s.lower()]
            selected_song = matched[0] if matched else random.choice(local_songs)
            
            speak(f"Playing {selected_song} from local archives, {config.USER_NAME}.")
            file_path = os.path.join(config.MUSIC_DIR, selected_song)
            try:
                os.startfile(file_path)
            except Exception:
                pass
            msg = f"Playing {selected_song} from local archives, {config.USER_NAME}."
            log_automation(f"Play Music {selected_song}", "media_control", "success", msg)
            return {"success": True, "source": "local", "track": selected_song, "message": msg}

    # 2. Online YouTube Playback
    target_track = clean_query if clean_query else "Iron Man AC DC theme"
    speak(f"Locating and streaming {target_track} on YouTube, {config.USER_NAME}.")
    
    search_url = f"https://www.youtube.com/results?search_query={target_track.replace(' ', '+')}"
    try:
        import pywhatkit
        pywhatkit.playonyt(target_track)
    except Exception:
        # Open exactly once — Chrome direct first, else webbrowser
        import subprocess
        from automation import CHROME_EXE
        opened = False
        if CHROME_EXE:
            try:
                subprocess.Popen([CHROME_EXE, search_url])
                opened = True
            except Exception:
                pass
        if not opened:
            webbrowser.open(search_url)
    
    msg = f"Locating and streaming {target_track} on YouTube, {config.USER_NAME}."
    log_automation(f"Stream Track {target_track}", "media_control", "success", msg)
    return {"success": True, "source": "youtube", "track": target_track, "url": search_url, "message": msg}

def pause_resume_media():
    """Toggles play/pause using the system media key."""
    speak("Toggling playback.")
    press_media_key('playpause')
    log_automation("Toggle Play/Pause", "media_control", "success", "Toggled playback via system media key.")
    return {"success": True, "action": "play_pause", "message": "Toggling playback, sir."}

def adjust_volume(action: str):
    """Controls Windows system audio volume."""
    act = action.lower().strip()
    if "up" in act or "increase" in act or "louder" in act or "vol_up" in act or "volume_up" in act:
        speak("Increasing volume.")
        for _ in range(5):
            press_media_key('volumeup')
        log_automation("Volume Up", "media_control", "success", "Increased system volume by 5 steps.")
        return {"success": True, "action": "volume_up", "message": "Volume increased, sir."}
    elif "down" in act or "decrease" in act or "lower" in act or "quieter" in act or "vol_down" in act or "volume_down" in act:
        speak("Lowering volume.")
        for _ in range(5):
            press_media_key('volumedown')
        log_automation("Volume Down", "media_control", "success", "Decreased system volume by 5 steps.")
        return {"success": True, "action": "volume_down", "message": "Volume lowered, sir."}
    elif "mute" in act or "unmute" in act or "silence" in act:
        speak("Muting audio.")
        press_media_key('volumemute')
        log_automation("Mute Audio", "media_control", "success", "Toggled system audio mute.")
        return {"success": True, "action": "mute", "message": "Audio mute toggled, sir."}
    elif "next" in act or "skip" in act:
        speak("Next track.")
        press_media_key('nexttrack')
        log_automation("Next Track", "media_control", "success", "Skipped to next track.")
        return {"success": True, "action": "next", "message": "Skipped to next track, sir."}
    elif "prev" in act or "previous" in act:
        speak("Previous track.")
        press_media_key('prevtrack')
        log_automation("Previous Track", "media_control", "success", "Returned to previous track.")
        return {"success": True, "action": "prev", "message": "Returned to previous track, sir."}
    
    # Default to toggle
    return pause_resume_media()
