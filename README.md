# J.A.R.V.I.S. Personal AI Operating System

**Just A Rather Very Intelligent System — Mark IV**

---

## 🚀 Quick Start

**Double-click `start_jarvis.bat`** (Windows) or run:

```bash
python launch.py
```

This automatically opens **http://127.0.0.1:8000** in your browser.

---

## 📁 Project Structure

```
jarvis-ai/
├── backend/
│   ├── main.py              # FastAPI server — 41 API endpoints
│   ├── config.py            # Paths, API keys, server settings
│   ├── database.py          # SQLite — tasks, chat, documents, logs
│   ├── ai_engine.py         # Gemini AI chat + fallback engine
│   ├── automation.py        # App launch, website, media, multi-step macros
│   ├── voice_engine.py      # STT/TTS + command routing
│   ├── document_assistant.py # .docx/.txt creation, dictation
│   ├── coding_assistant.py  # Static + AI code analysis
│   ├── pdf_assistant.py     # PDF parsing, Q&A, summarization
│   ├── system_monitor.py    # CPU, RAM, battery, storage telemetry
│   └── data/
│       ├── jarvis.db        # SQLite database (auto-created)
│       └── uploads/         # PDF uploads (auto-created)
├── frontend/
│   ├── index.html           # Main J.A.R.V.I.S. UI
│   ├── css/
│   │   ├── jarvis.css       # Layout, glassmorphism, HUD design
│   │   ├── reactor.css      # Arc reactor + state animations
│   │   └── modules.css      # All 8 module-specific styles
│   └── js/
│       ├── audio.js         # Web Audio API synthesizer
│       ├── reactor.js       # Arc reactor & 7-state visualizer
│       ├── voice.js         # Web Speech API (STT + TTS)
│       ├── telemetry.js     # WebSocket telemetry + chart engine
│       ├── modules.js       # All 8 module controllers
│       └── app.js           # Main coordinator & navigation
├── saved_documents/         # Created documents saved here
├── launch.py                # Cross-platform Python launcher
└── start_jarvis.bat         # Windows one-click launcher
```

---

## ⚙️ 8 Core Modules

| # | Module | Features |
|---|--------|----------|
| 1 | **AI Chat Assistant** | Gemini API chat, conversation history, follow-up understanding |
| 2 | **Voice Assistant** | Live STT via Web Speech API, TTS with voice/pitch control |
| 3 | **Desktop Automation** | Launch 8+ apps, website navigation, media controls, multi-step macros |
| 4 | **Smart Documents** | Create .docx/.txt, AI content generation, dictation, Desktop save |
| 5 | **Mistake Detective** | AST + AI code audit for C, C++, Python, Java |
| 6 | **PDF Assistant** | Upload PDF, executive summary, Q&A, key points, study notes |
| 7 | **Task Manager** | SQLite tasks, priorities, reminders, voice notification when due |
| 8 | **System Monitor** | Real-time CPU/RAM/Battery/Storage charts via WebSocket |

---

## 🔑 Gemini API Key (Optional but Recommended)

1. Go to **https://aistudio.google.com**
2. Click **Get API Key** → **Create API Key**
3. In J.A.R.V.I.S., click the **⚙ Settings** icon (top right)
4. Paste your key and click **Save Configuration**

> Without a key, J.A.R.V.I.S. runs using its built-in autonomous core with smart responses for all features.

---

## 🎨 UI Design

- **Deep black** background with **cyan holographic** accents
- **Glassmorphism** panels with animated glowing borders
- **Central Arc Reactor** with 7 animated states:
  - 🔵 **Idle** — slow pulse
  - 🟢 **Listening** — audio ripple waves
  - 🟡 **Thinking** — orbiting data particles
  - 🔵 **Speaking** — oscillating waveform
  - 🟠 **Executing** — task progress rings
  - ✅ **Completed** — success flare
  - 🔴 **Failed** — shake animation + error display
- **Real-time WebSocket telemetry** dials and charts
- **Web Audio API** for futuristic UI sound effects

---

## 💻 System Requirements

- Python **3.8+**
- Windows 10/11
- Chrome, Edge, or Firefox (for voice features: Chrome recommended)
- Internet connection (optional, for Gemini AI and web fonts)

---

*"Let's face it, this is not the worst thing you've caught me doing." — Tony Stark*
