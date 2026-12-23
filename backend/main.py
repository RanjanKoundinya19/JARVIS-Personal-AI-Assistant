import os
import sys
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

# Add backend directory to sys.path
CURRENT_FILE = os.path.abspath(__file__)
BACKEND_DIR = Path(os.path.dirname(CURRENT_FILE))
sys.path.insert(0, str(BACKEND_DIR))

from config import BASE_DIR, PROJECT_DOCS_DIR, DESKTOP_DIR, GEMINI_API_KEY, GEMINI_MODEL
from database import (
    init_db, get_tasks, add_task, toggle_task, delete_task, get_due_reminders,
    get_chat_history, clear_chat_history, get_automation_logs,
    get_setting, set_setting
)
from system_monitor import get_system_metrics
from automation import (
    launch_application, open_website, control_media, execute_multistep,
    parse_and_execute_command, APPS, WEBSITES
)
from document_assistant import (
    create_document, open_document_file, read_document_content,
    list_all_documents, type_dictation_to_active_window, open_editor_app
)
from coding_assistant import diagnose_code
from pdf_assistant import (
    extract_pdf_data, summarize_pdf_content, ask_pdf_question,
    extract_pdf_points, generate_pdf_notes, PDF_UPLOADS_DIR
)
from ai_engine import process_chat_message
from voice_engine import process_voice_transcript, test_pyttsx3_voice

# Initialize Database tables
init_db()

app = FastAPI(title="J.A.R.V.I.S. Personal AI Operating System", version="4.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------- PYDANTIC SCHEMAS -----------------

class ChatRequest(BaseModel):
    message: str
    module: Optional[str] = "chat"

class VoiceCommandRequest(BaseModel):
    transcript: str

class AppLaunchRequest(BaseModel):
    app: str

class WebsiteRequest(BaseModel):
    target: str

class MediaRequest(BaseModel):
    action: str

class MultiStepRequest(BaseModel):
    steps: List[Dict[str, Any]]

class DocumentCreateRequest(BaseModel):
    title: str
    content: str
    file_type: Optional[str] = "docx"
    filename: Optional[str] = None
    save_to_desktop: Optional[bool] = True

class DocumentOpenRequest(BaseModel):
    filepath: str

class DictationRequest(BaseModel):
    text: str

class EditorOpenRequest(BaseModel):
    editor: str

class CodeDiagnosisRequest(BaseModel):
    code: str
    language: str

class PDFActionRequest(BaseModel):
    doc_id: str
    question: Optional[str] = None

class TaskCreateRequest(BaseModel):
    title: str
    description: Optional[str] = ""
    priority: Optional[str] = "Medium"
    category: Optional[str] = "General"
    due_date: Optional[str] = ""
    due_time: Optional[str] = ""
    reminder_set: Optional[bool] = False

class SettingsUpdateRequest(BaseModel):
    gemini_api_key: Optional[str] = None

# ----------------- 1. AI CHAT ASSISTANT -----------------

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Empty message.")
    result = process_chat_message(req.message, module=req.module or "chat")
    return result

@app.get("/api/chat/history")
async def chat_history_endpoint(module: str = "chat", limit: int = 50):
    return {"history": get_chat_history(module=module, limit=limit)}

@app.delete("/api/chat/history")
async def clear_history_endpoint(module: str = "chat"):
    clear_chat_history(module=module)
    return {"success": True, "message": "Chat memory cleared."}

# ----------------- 2. VOICE ASSISTANT -----------------

@app.post("/api/voice/process-command")
async def voice_command_endpoint(req: VoiceCommandRequest):
    return process_voice_transcript(req.transcript)

@app.post("/api/voice/test-tts")
async def test_tts_endpoint():
    res = test_pyttsx3_voice("J.A.R.V.I.S. vocal synthesizer online and functioning at full capacity.")
    return {"success": res, "message": "Voice test signal broadcasted."}

# ----------------- 3. DESKTOP AUTOMATION -----------------

@app.get("/api/automation/apps")
async def list_apps_endpoint():
    return {"apps": APPS, "websites": WEBSITES}

@app.post("/api/automation/launch-app")
async def launch_app_endpoint(req: AppLaunchRequest):
    return launch_application(req.app)

@app.post("/api/automation/open-website")
async def open_website_endpoint(req: WebsiteRequest):
    return open_website(req.target)

@app.post("/api/automation/media-control")
async def media_control_endpoint(req: MediaRequest):
    return control_media(req.action)

@app.post("/api/automation/multi-step")
async def multi_step_endpoint(req: MultiStepRequest):
    return execute_multistep(req.steps)

@app.get("/api/automation/logs")
async def automation_logs_endpoint(limit: int = 25):
    return {"logs": get_automation_logs(limit=limit)}

# ----------------- 4. SMART DOCUMENT ASSISTANT -----------------

@app.post("/api/documents/create")
async def create_document_endpoint(req: DocumentCreateRequest):
    return create_document(
        title=req.title,
        content=req.content,
        file_type=req.file_type or "docx",
        filename=req.filename,
        save_to_desktop=req.save_to_desktop if req.save_to_desktop is not None else True
    )

@app.get("/api/documents/list")
async def list_documents_endpoint():
    return {"documents": list_all_documents(), "desktop_dir": str(DESKTOP_DIR)}

@app.post("/api/documents/open")
async def open_document_endpoint(req: DocumentOpenRequest):
    return open_document_file(req.filepath)

@app.post("/api/documents/read")
async def read_document_endpoint(req: DocumentOpenRequest):
    return read_document_content(req.filepath)

@app.post("/api/documents/dictate")
async def dictate_endpoint(req: DictationRequest):
    return type_dictation_to_active_window(req.text)

@app.post("/api/documents/open-editor")
async def open_editor_endpoint(req: EditorOpenRequest):
    return open_editor_app(req.editor)

# ----------------- 5. MISTAKE DETECTIVE (CODING ASSISTANT) -----------------

@app.post("/api/coding/diagnose")
async def diagnose_code_endpoint(req: CodeDiagnosisRequest):
    return diagnose_code(req.code, req.language)

# ----------------- 6. PDF ASSISTANT -----------------

@app.post("/api/pdf/upload")
async def upload_pdf_endpoint(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    save_path = PDF_UPLOADS_DIR / file.filename
    with open(save_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    try:
        doc_data = extract_pdf_data(str(save_path))
        return {
            "success": True,
            "doc_id": doc_data["id"],
            "metadata": doc_data["metadata"],
            "message": f"Successfully parsed '{file.filename}' ({doc_data['metadata']['num_pages']} pages)."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse PDF: {str(e)}")

@app.post("/api/pdf/summarize")
async def pdf_summarize_endpoint(req: PDFActionRequest):
    return summarize_pdf_content(req.doc_id)

@app.post("/api/pdf/qa")
async def pdf_qa_endpoint(req: PDFActionRequest):
    if not req.question:
        raise HTTPException(status_code=400, detail="Question is required.")
    return ask_pdf_question(req.doc_id, req.question)

@app.post("/api/pdf/extract-points")
async def pdf_extract_points_endpoint(req: PDFActionRequest):
    return extract_pdf_points(req.doc_id)

@app.post("/api/pdf/generate-notes")
async def pdf_generate_notes_endpoint(req: PDFActionRequest):
    return generate_pdf_notes(req.doc_id)

# ----------------- 7. TASK MANAGER & REMINDERS -----------------

@app.get("/api/tasks")
async def get_tasks_endpoint(status: Optional[str] = None):
    return {"tasks": get_tasks(status=status)}

@app.post("/api/tasks")
async def add_task_endpoint(req: TaskCreateRequest):
    task = add_task(
        title=req.title,
        description=req.description or "",
        priority=req.priority or "Medium",
        category=req.category or "General",
        due_date=req.due_date or "",
        due_time=req.due_time or "",
        reminder_set=req.reminder_set or False
    )
    return {"success": True, "task": task}

@app.put("/api/tasks/{task_id}/toggle")
async def toggle_task_endpoint(task_id: int):
    task = toggle_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return {"success": True, "task": task}

@app.delete("/api/tasks/{task_id}")
async def delete_task_endpoint(task_id: int):
    deleted = delete_task(task_id)
    return {"success": deleted}

@app.get("/api/tasks/reminders")
async def due_reminders_endpoint():
    return {"reminders": get_due_reminders()}

# ----------------- 8. SYSTEM MONITOR -----------------

@app.get("/api/system/status")
async def system_status_endpoint():
    return get_system_metrics()

# ----------------- SETTINGS & CONFIG -----------------

@app.get("/api/settings")
async def get_settings_endpoint():
    key = get_setting("gemini_api_key", GEMINI_API_KEY)
    masked_key = (key[:6] + "..." + key[-4:]) if len(key) > 10 else ("Configured" if key else "")
    return {
        "has_gemini_key": bool(key),
        "masked_key": masked_key,
        "model": get_setting("gemini_model", GEMINI_MODEL),
        "desktop_dir": str(DESKTOP_DIR),
        "docs_dir": str(PROJECT_DOCS_DIR)
    }

@app.post("/api/settings")
async def update_settings_endpoint(req: SettingsUpdateRequest):
    if req.gemini_api_key is not None:
        raw_key = req.gemini_api_key.strip()
        # Basic sanity check: reject obviously wrong values (too short or plain English sentences)
        if raw_key and (len(raw_key) < 15 or " " in raw_key):
            raise HTTPException(
                status_code=400,
                detail="Invalid API key. Keys should not contain spaces. Get yours at aistudio.google.com."
            )
        set_setting("gemini_api_key", raw_key)
    return {"success": True, "message": "Settings updated successfully."}

@app.post("/api/settings/test-key")
async def test_key_endpoint(req: Optional[SettingsUpdateRequest] = None):
    key = None
    if req and req.gemini_api_key and req.gemini_api_key.strip():
        key = req.gemini_api_key.strip()
    if not key:
        key = get_setting("gemini_api_key", GEMINI_API_KEY)
    if not key or len(key) < 10:
        return {"success": False, "message": "No API key currently provided. Please enter a key and save first."}
    try:
        import requests as _requests
        import json as _json
        models_to_test = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"]
        last_error = ""
        for m in models_to_test:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={key}"
                res = _requests.post(url, json={"contents": [{"parts": [{"text": "Hello Jarvis, test signal."}]}]}, timeout=15)
                if res.status_code == 200:
                    set_setting("gemini_api_key", key)
                    set_setting("gemini_model", m)
                    return {"success": True, "message": f"✅ Verified & Saved! Connected to Google Gemini API using model: {m}."}
                else:
                    # Parse the actual error from Google
                    try:
                        err_body = res.json()
                        err_msg = err_body.get("error", {}).get("message", res.text[:200])
                    except Exception:
                        err_msg = res.text[:200]
                    last_error = f"HTTP {res.status_code} on {m}: {err_msg}"
                    # 401 / 403 = key is definitely wrong, no point trying more models
                    if res.status_code in (401, 403):
                        break
            except Exception as ex:
                last_error = f"Connection error: {str(ex)}"
                continue
        return {"success": False, "message": f"❌ API Error — {last_error}"}
    except Exception as e:
        return {"success": False, "message": f"Connection failed: {str(e)}"}

# ----------------- WEBSOCKET FOR REAL-TIME TELEMETRY & REMINDERS -----------------

@app.websocket("/ws/telemetry")
async def websocket_telemetry_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            metrics = get_system_metrics()
            reminders = get_due_reminders()
            payload = {
                "type": "telemetry_update",
                "metrics": metrics,
                "due_reminders": reminders
            }
            await websocket.send_json(payload)
            await asyncio.sleep(1.5)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass

# ----------------- STATIC FRONTEND MOUNTING -----------------

FRONTEND_DIR = BASE_DIR / "frontend"

if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
    
    @app.get("/")
    async def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))

@app.get("/download/{filename}")
async def download_file_endpoint(filename: str):
    p = PROJECT_DOCS_DIR / filename
    if not p.exists():
        p = DESKTOP_DIR / filename
    if not p.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(str(p), filename=filename)
