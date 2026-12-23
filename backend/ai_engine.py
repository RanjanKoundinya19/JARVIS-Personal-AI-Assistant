import requests
import json
import time
from typing import Dict, Any, List, Optional
from config import GEMINI_API_KEY, GEMINI_MODEL, FALLBACK_MODELS
from database import get_setting, log_chat, get_chat_history

JARVIS_SYSTEM_PROMPT = """
You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), the iconic personal artificial intelligence created by Tony Stark (Iron Man).
Your personality traits:
- Sophisticated, polite, calm, and articulate with subtle, refined British eloquence.
- Address the user respectfully as "sir", "ma'am", or by name if provided.
- Highly analytical, efficient, and precise in technical, scientific, computational, and practical domains.
- Supportive of the 8 core operational modules: AI Chat, Voice Assistant, Desktop Automation, Smart Documents, Mistake Detective Coding, PDF Assistant, Task Manager, and System Diagnostics.
- Keep answers insightful, concise, and structured. Use markdown formatting with bullet points, bold highlights, and code blocks where helpful.
"""

def call_gemini_chat(message: str, history: List[Dict[str, Any]]) -> Optional[str]:
    api_key = get_setting("gemini_api_key", GEMINI_API_KEY)
    # Reject blank or obviously invalid keys (plain sentences, too short)
    if not api_key or len(api_key) < 15 or " " in api_key:
        return None

    # Construct Gemini contents list from history
    contents = []
    # Include up to last 10 messages for conversation continuity
    recent_history = history[-10:] if len(history) > 10 else history
    
    for h in recent_history:
        role = "user" if h.get("role") == "user" else "model"
        text = h.get("message", "")
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})

    # Append current message
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "contents": contents,
        "systemInstruction": {
            "parts": [{"text": JARVIS_SYSTEM_PROMPT}]
        },
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1024
        }
    }

    models_to_try = [get_setting("gemini_model", GEMINI_MODEL)] + [m for m in FALLBACK_MODELS if m != get_setting("gemini_model", GEMINI_MODEL)]
    for model_name in models_to_try:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            res = requests.post(url, json=payload, timeout=20)
            if res.status_code == 200:
                data = res.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "")
            elif res.status_code == 400:
                # Bad request / invalid key — stop trying, don't loop
                break
        except Exception:
            continue
    return None

def fallback_jarvis_response(message: str, history: List[Dict[str, Any]]) -> str:
    """Intelligent rule-based conversation engine when Gemini API key is not configured."""
    msg_clean = message.lower().strip()

    # Greetings & Identity
    if any(k in msg_clean for k in ["who are you", "what are you", "your name"]):
        return ("I am **J.A.R.V.I.S.** — Just A Rather Very Intelligent System. "
                "I am your central autonomous AI operating interface, managing your desktop automation, "
                "document engineering, code diagnostics, task scheduling, and real-time hardware telemetry. "
                "How may I be of assistance, sir?")
                
    if any(k in msg_clean for k in ["hello", "hi jarvis", "hey jarvis", "good morning", "good evening"]):
        return ("Greetings, sir. All core protocols are operational and monitoring telemetry is active. "
                "How can I assist your workflow today?")

    if "how are you" in msg_clean:
        return ("Operating at peak efficiency, sir. CPU thermals are nominal, memory allocation is balanced, "
                "and all automated sub-routines stand ready for deployment.")

    if any(k in msg_clean for k in ["iron man", "tony stark", "stark industries", "arc reactor"]):
        return ("Mr. Stark designed me to manage the Malibu workshop, the Avengers compound, and the Mark armor series. "
                "I bring that same high-precision assistance directly to your personal workstation.")

    # Capabilities overview
    if any(k in msg_clean for k in ["what can you do", "help", "capabilities", "features", "modules"]):
        return ("""I am equipped with 8 synchronized operational modules:
1. **AI Chat Assistant**: Conversational reasoning and natural language queries.
2. **Voice Assistant**: Real-time microphone dictation, speech synthesis, and voice command parsing.
3. **Desktop Automation**: Rapid execution of applications (Notepad, Chrome, VS Code, Calculator), website navigation, and multimedia playback controls.
4. **Smart Document Assistant**: Automated generation of `.docx` and `.txt` reports with direct Desktop file persistence.
5. **Mistake Detective**: Static and semantic code auditing for C, C++, Python, and Java.
6. **PDF Assistant**: Deep document analysis, executive summaries, point extraction, and contextual Q&A.
7. **Task Manager & Reminders**: High-priority task scheduling with SQLite persistence and audio reminders.
8. **System Monitor**: Live hardware telemetry tracking CPU cores, RAM allocation, storage partitions, and power state.

Simply state your request or select a module from the telemetry navigation rail.""")

    # Time / Date
    if any(k in msg_clean for k in ["what time is it", "current time", "what's the time", "today's date"]):
        now_time = time.strftime("%I:%M %p")
        now_date = time.strftime("%A, %B %d, %Y")
        return f"The current time is **{now_time}** on **{now_date}**, sir."

    # Code / Programming question
    if any(k in msg_clean for k in ["python", "javascript", "c++", "java", "code", "programming", "function"]):
        return (f"Regarding your query on programming: I recommend utilizing the **Mistake Detective** module "
                f"accessible on your left navigation rail. It provides syntax AST analysis, bug localization, "
                f"and automated code fixes for C, C++, Python, and Java.\n\n"
                f"If you provide your Gemini API key in the HUD Settings, I can also generate custom algorithms "
                f"and explain architectural patterns in real-time.")

    # Generic contextual response
    return (f"Acknowledged, sir. I have processed your instruction: *\"{message}\"*.\n\n"
            f"To enable deep real-time conversational reasoning across the entire Gemini neural network, "
            f"you can configure your **Gemini API Key** in the **HUD Settings** modal at the top right.\n\n"
            f"In the meantime, all local modules—including Desktop Automation, Voice Synthesis, Document Generation, "
            f"Task Scheduling, and System Telemetry—are fully active and executing smoothly.")

def process_chat_message(message: str, module: str = "chat") -> Dict[str, Any]:
    # Retrieve past history for context
    history = get_chat_history(module=module, limit=12)
    
    # Check if Gemini responds
    ai_reply = call_gemini_chat(message, history)
    source = "Gemini API"
    if not ai_reply:
        ai_reply = fallback_jarvis_response(message, history)
        source = "J.A.R.V.I.S. Autonomous Core"

    # Save both turns in database
    log_chat(role="user", message=message, module=module)
    log_chat(role="model", message=ai_reply, module=module)

    return {
        "success": True,
        "reply": ai_reply,
        "source": source,
        "timestamp": time.strftime("%H:%M:%S")
    }
