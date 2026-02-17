import streamlit as st
import sqlite3
from datetime import datetime

DB_FILE = "attendance.db"

# ---------- Database Helpers ----------
def get_connection():
    return sqlite3.connect(DB_FILE, check_same_thread=False)

def get_attendance_stats():
    """Return (today_count, total_count, weekly_count) of DISTINCT rolls marked Present."""
    conn = get_connection()
    c = conn.cursor()
    # ✅ use the correct column name; adjust if yours differs
    c.execute("""
        SELECT COUNT(DISTINCT roll)
        FROM attendance
        WHERE DATE(timestamp) = DATE('now') AND status='Present'
    """)
    today = c.fetchone()[0] or 0

    c.execute("""
        SELECT COUNT(DISTINCT roll)
        FROM attendance
        WHERE status='Present'
    """)
    total = c.fetchone()[0] or 0

    c.execute("""
        SELECT COUNT(DISTINCT roll)
        FROM attendance
        WHERE DATE(timestamp) >= DATE('now','-7 day') AND status='Present'
    """)
    weekly = c.fetchone()[0] or 0

    conn.close()
    return today, total, weekly

def validate_user(username, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    result = c.fetchone()
    conn.close()
    return result is not None

# ---------- Streamlit UI ----------
st.set_page_config(page_title="Smart Attendance", layout="wide")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# --- Login Page ---
if not st.session_state.logged_in:
    st.title("Smart Attendance – Login")
    with st.form("login_form"):
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Login")

    if submitted:
        if validate_user(u, p):
            st.session_state.logged_in = True
            st.success("Login successful!")
            st.rerun()          # ✅ use st.rerun instead of experimental_rerun
        else:
            st.error("Invalid username or password")

# --- Dashboard ---
else:
    st.title("Attendance Dashboard")
    today, total, weekly = get_attendance_stats()

    c1, c2, c3 = st.columns(3)
    c1.metric("Present Today", today)
    c2.metric("Total Present", total)
    c3.metric("Present (last 7 days)", weekly)

    if st.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()
