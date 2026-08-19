# ai/memory.py
import sqlite3
import os
import time

DB_DIR = "memory"
DB_PATH = os.path.join(DB_DIR, "sqlite.db")

def init_db():
    """
    Database, memory store, aur naye follow-up tables ko initialize karta hai.
    """
    try:
        os.makedirs(DB_DIR, exist_ok=True)
        # timeout=10.0 database lock issues ko avoid karega
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memory_store (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                alert_time REAL NOT NULL,
                is_completed INTEGER DEFAULT 0
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS life_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_desc TEXT NOT NULL,
                event_date TEXT NOT NULL,
                is_greeted INTEGER DEFAULT 0,
                is_followed_up INTEGER DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[Memory Engine] Database initialization failed: {e}")

def set_memory(key: str, value: str):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO memory_store (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        ''', (key.lower().strip(), value.strip()))
        conn.commit()
        conn.close()
        print(f"[Memory Engine] Saved -> {key}: {value}")
    except Exception as e:
        print(f"[Memory Engine] Error saving memory: {e}")

def get_memory(key: str) -> str:
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM memory_store WHERE key = ?', (key.lower().strip(),))
        row = cursor.fetchone()
        conn.close()
        if row:
            return row[0]
        return None
    except Exception as e:
        print(f"[Memory Engine] Error retrieving memory: {e}")
        return None

# ==================== SHORT-TERM TIMERS & REMINDERS HELPER ACTIONS ====================

def add_short_term_reminder(task: str, delay_seconds: int):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        alert_epoch = time.time() + delay_seconds
        cursor.execute(
            "INSERT INTO reminders (task, alert_time) VALUES (?, ?)",
            (task.strip(), alert_epoch)
        )
        conn.commit()
        conn.close()
        print(f"[Memory Engine] Saved Short-term Reminder: '{task}' in {delay_seconds} seconds")
    except Exception as e:
        print(f"[Memory Engine] Failed to save short-term reminder: {e}")

def get_pending_reminders() -> list:
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        current_time = time.time()
        cursor.execute(
            "SELECT id, task FROM reminders WHERE alert_time <= ? AND is_completed = 0",
            (current_time,)
        )
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"[Memory Engine] Error retrieving pending reminders: {e}")
        return []

def mark_reminder_completed(reminder_id: int):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET is_completed = 1 WHERE id = ?", (reminder_id,))
        conn.commit()
        conn.close()
        print(f"[Memory Engine] Marked Reminder ID {reminder_id} as completed.")
    except Exception as e:
        print(f"[Memory Engine] Error updating reminder state: {e}")

# ==================== LONG-TERM EVENTS & PROACTIVE FOLLOW-UPS ====================

def add_life_event(event_desc: str, target_date_str: str):
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO life_events (event_desc, event_date) VALUES (?, ?)",
            (event_desc.strip(), target_date_str.strip())
        )
        conn.commit()
        conn.close()
        print(f"[Memory Engine] Saved Life Event: '{event_desc}' on {target_date_str}")
    except Exception as e:
        print(f"[Memory Engine] Error saving life event: {e}")

def get_todays_events(date_str: str) -> list:
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, event_desc FROM life_events WHERE event_date = ? AND is_greeted = 0",
            (date_str.strip(),)
        )
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"[Memory Engine] Error retrieving today's events: {e}")
        return []

def mark_event_greeted(event_id: int):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("UPDATE life_events SET is_greeted = 1 WHERE id = ?", (event_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[Memory Engine] Error updating greeted event: {e}")

def get_unfollowed_past_events(date_str: str) -> list:
    try:
        init_db()
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, event_desc, event_date FROM life_events WHERE event_date < ? AND is_followed_up = 0",
            (date_str.strip(),)
        )
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"[Memory Engine] Error retrieving unfollowed past events: {e}")
        return []

def mark_event_followed_up(event_id: int):
    try:
        conn = sqlite3.connect(DB_PATH, timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("UPDATE life_events SET is_followed_up = 1 WHERE id = ?", (event_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[Memory Engine] Error updating followed-up event: {e}")






