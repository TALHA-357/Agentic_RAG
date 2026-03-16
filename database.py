import sqlite3
from datetime import datetime
from config import DB_FILE
from werkzeug.security import generate_password_hash, check_password_hash


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Conversations table (per user)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT,
        question TEXT,
        answer TEXT,
        timestamp TEXT
    )
    """)

    # Users table for SaaS multi-tenancy
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def create_user(username: str, password: str):
    """Register new user. Returns user_id or None if username exists."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    hashed = generate_password_hash(password)
    try:
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hashed)
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_username(username: str):
    """Return (user_id, hashed_password) or None."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, password FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    return row


def save_turn(session_id, question, answer):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO conversations (session_id, question, answer, timestamp)
    VALUES (?, ?, ?, ?)
    """, (session_id, question, answer, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def load_recent_history(session_id, max_turns=4):
    """Used by RAG for context (keeps last N turns)."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT question, answer FROM conversations
    WHERE session_id = ?
    ORDER BY id DESC
    LIMIT ?
    """, (session_id, max_turns))
    rows = cursor.fetchall()
    conn.close()
    rows.reverse()
    memory_text = ""
    for q, a in rows:
        memory_text += f"User: {q}\n"
        memory_text += f"Assistant: {a}\n\n"
    return memory_text


def load_chat_history(user_id, limit=50):
    """Used by frontend to display full chat history."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT question, answer FROM conversations
    WHERE session_id = ?
    ORDER BY id ASC
    LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return rows