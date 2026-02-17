import sqlite3
from pathlib import Path

DB_PATH = "attendance.db"

def init_db():
    """
    Create or upgrade the database schema.
    Ensures that `users` has a `role` column and `attendance` exists.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # --- Users table ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    # Add role column if it doesn't exist
    cols = [col[1] for col in c.execute("PRAGMA table_info(users);").fetchall()]
    if "role" not in cols:
        c.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'student'")

    # --- Attendance table ---
    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT,
            name TEXT,
            status TEXT,
            timestamp TEXT
        )
    """)

    conn.commit()
    conn.close()


def add_user(username: str, password: str, role: str = "student"):
    """Insert a new user with a role."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute(
            "INSERT INTO users (username, password, role) VALUES (?,?,?)",
            (username, password, role),
        )
        conn.commit()
        print(f"✅ User {username} added")
    except sqlite3.IntegrityError:
        raise ValueError("Username already exists.")
    finally:
        conn.close()


def get_today_attendance():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT roll_no, name, status, timestamp
        FROM attendance
        WHERE date(timestamp)=date('now','localtime')
    """)
    rows = c.fetchall()
    conn.close()
    return rows


def get_student_today_status(username: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT status
        FROM attendance
        WHERE roll_no=? AND date(timestamp)=date('now','localtime')
    """, (username,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None


def mark_attendance(roll_no: str, name: str, status: str = "Present"):
    """
    Insert a record only if the student hasn't been marked present today.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT 1 FROM attendance
        WHERE roll_no=? AND date(timestamp)=date('now','localtime')
    """, (roll_no,))
    if not c.fetchone():
        c.execute("""
            INSERT INTO attendance (roll_no, name, status, timestamp)
            VALUES (?,?,?,datetime('now','localtime'))
        """, (roll_no, name, status))
        conn.commit()
    conn.close()
