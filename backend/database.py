import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional
from config import DB_PATH

def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Tasks & Reminders
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        priority TEXT DEFAULT 'Medium',
        category TEXT DEFAULT 'General',
        due_date TEXT,
        due_time TEXT,
        reminder_set INTEGER DEFAULT 0,
        completed INTEGER DEFAULT 0,
        created_at TEXT
    );
    """)
    
    # Conversational Chat History
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        message TEXT NOT NULL,
        module TEXT DEFAULT 'chat',
        timestamp TEXT
    );
    """)
    
    # Automation Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS automation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        command TEXT NOT NULL,
        action_type TEXT NOT NULL,
        status TEXT NOT NULL,
        details TEXT,
        timestamp TEXT
    );
    """)
    
    # Saved Documents Index
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS saved_documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        filepath TEXT NOT NULL,
        filetype TEXT NOT NULL,
        word_count INTEGER DEFAULT 0,
        created_at TEXT
    );
    """)
    
    # System Settings (API Key, user preferences)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """)
    
    conn.commit()
    conn.close()

# --- Task Management ---

def get_tasks(status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    if status == 'completed':
        cursor.execute("SELECT * FROM tasks WHERE completed = 1 ORDER BY id DESC")
    elif status == 'pending':
        cursor.execute("SELECT * FROM tasks WHERE completed = 0 ORDER BY id DESC")
    else:
        cursor.execute("SELECT * FROM tasks ORDER BY completed ASC, id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def add_task(title: str, description: str = "", priority: str = "Medium", 
             category: str = "General", due_date: str = "", due_time: str = "", 
             reminder_set: bool = False) -> Dict[str, Any]:
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO tasks (title, description, priority, category, due_date, due_time, reminder_set, completed, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
    """, (title, description, priority, category, due_date, due_time, 1 if reminder_set else 0, now_str))
    task_id = cursor.lastrowid
    conn.commit()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row)

def toggle_task(task_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT completed FROM tasks WHERE id = ?", (task_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    new_status = 0 if row["completed"] else 1
    cursor.execute("UPDATE tasks SET completed = ? WHERE id = ?", (new_status, task_id))
    conn.commit()
    cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    updated_row = cursor.fetchone()
    conn.close()
    return dict(updated_row)

def delete_task(task_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def get_due_reminders() -> List[Dict[str, Any]]:
    """Retrieves tasks where reminder_set=1, not completed, and due datetime is now or past."""
    conn = get_connection()
    cursor = conn.cursor()
    today_str = datetime.now().strftime("%Y-%m-%d")
    now_time_str = datetime.now().strftime("%H:%M")
    cursor.execute("""
        SELECT * FROM tasks 
        WHERE completed = 0 AND reminder_set = 1 
        AND due_date <= ? AND due_time <= ?
    """, (today_str, now_time_str))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- Chat History ---

def log_chat(role: str, message: str, module: str = "chat"):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO chat_history (role, message, module, timestamp)
        VALUES (?, ?, ?, ?)
    """, (role, message, module, now_str))
    conn.commit()
    conn.close()

def get_chat_history(module: str = "chat", limit: int = 50) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM chat_history 
        WHERE module = ? 
        ORDER BY id ASC 
        LIMIT ?
    """, (module, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def clear_chat_history(module: str = "chat"):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_history WHERE module = ?", (module,))
    conn.commit()
    conn.close()

# --- Automation Logs ---

def log_automation(command: str, action_type: str, status: str, details: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO automation_logs (command, action_type, status, details, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (command, action_type, status, details, now_str))
    conn.commit()
    conn.close()

def get_automation_logs(limit: int = 20) -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM automation_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- Saved Documents Index ---

def register_document(filename: str, filepath: str, filetype: str, word_count: int = 0):
    conn = get_connection()
    cursor = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO saved_documents (filename, filepath, filetype, word_count, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (filename, filepath, filetype, word_count, now_str))
    conn.commit()
    conn.close()

def get_saved_documents() -> List[Dict[str, Any]]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM saved_documents ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# --- Settings ---

def get_setting(key: str, default: str = "") -> str:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM system_settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    if row and row["value"]:
        return row["value"]
    return default

def set_setting(key: str, value: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO system_settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    """, (key, value))
    conn.commit()
    conn.close()
