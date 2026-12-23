import os
import pyttsx3
import re
from typing import Dict, Any, Optional
from automation import parse_and_execute_command
from ai_engine import process_chat_message

def speak(text: str):
    """Speaks text using pyttsx3 host synthesizer if supported."""
    return test_pyttsx3_voice(text)

def test_pyttsx3_voice(text: str = "J.A.R.V.I.S. voice synthesis online.") -> bool:
    """Attempts to speak directly on host computer through pyttsx3 if supported."""
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 165)
        voices = engine.getProperty('voices')
        for v in voices:
            # Prefer male UK or US voices, avoid female voices
            name_lower = v.name.lower()
            if not any(f in name_lower for f in ['zira', 'hazel', 'susan', 'female', 'jenny', 'aria']):
                if "george" in name_lower or "david" in name_lower or "male" in name_lower or "uk" in v.id.lower():
                    engine.setProperty('voice', v.id)
                    break
        engine.say(text)
        engine.runAndWait()
        return True
    except Exception:
        return False

def process_voice_transcript(transcript: str) -> Dict[str, Any]:
    """
    Takes text converted from speech and processes it:
    1. Detects wake call ("Jarvis", "Hey Jarvis") -> returns immediate friendly greeting
    2. Checks if it is a desktop automation / system control command (Notepad, Chrome, YouTube, Calc, etc.)
    3. If not, passes it to the AI chat engine
    Returns structured result including voice response text.
    """
    raw = transcript.strip()
    if not raw:
        return {
            "success": False,
            "response_text": "I did not detect any speech input, sir.",
            "action_executed": None
        }

    lower_raw = raw.lower()

    # Check for direct stop command
    if lower_raw in ["stop", "quiet", "silence", "pause speech", "shut up", "be quiet"]:
        return {
            "success": True,
            "response_text": "Silenced, sir.",
            "action_executed": "stop_speech"
        }

    # Calling Jarvis directly
    pure_clean = re.sub(r"[,\.!\?]+", "", lower_raw).strip()
    if pure_clean in ["jarvis", "hey jarvis", "hello jarvis", "hi jarvis", "ok jarvis", "are you there jarvis", "you there jarvis", "wake up jarvis", "wake up"]:
        return {
            "success": True,
            "response_text": "At your service, sir. All core protocols are operational. How may I assist you?",
            "action_executed": "wake_greeting",
            "data": {"greeting": True}
        }

    # Strip leading wake prefix if followed by command, e.g. "Jarvis open youtube" -> "open youtube"
    cleaned = raw
    for prefix in ["hey jarvis", "hello jarvis", "ok jarvis", "hi jarvis", "jarvis"]:
        if lower_raw.startswith(prefix):
            remainder = raw[len(prefix):].strip(" ,.:;!?")
            if remainder:
                cleaned = remainder
            break

    # 1. Try automation command (Notepad, YouTube, Chrome, Media, Google, etc.)
    auto_res = parse_and_execute_command(cleaned)
    if not auto_res and cleaned != raw:
        # Also try with the raw transcript
        auto_res = parse_and_execute_command(raw)

    if auto_res:
        result_payload = auto_res.get("result", {})
        msg = result_payload.get("message", "Instruction executed, sir.")
        return {
            "success": True,
            "response_text": msg,
            "action_executed": auto_res.get("action"),
            "data": result_payload
        }

    # 2. Otherwise route to AI Chat Assistant
    chat_res = process_chat_message(cleaned, module="voice")
    return {
        "success": True,
        "response_text": chat_res.get("reply", "Understood, sir."),
        "action_executed": "ai_chat",
        "data": chat_res
    }
