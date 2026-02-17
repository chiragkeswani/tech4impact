# app.py
import sqlite3
import streamlit as st
from database import init_db, add_user, get_today_attendance
from face_recog import run_face_recognition

# ------------------------------
# App configuration & DB init
# ------------------------------
st.set_page_config("Smart Attendance", layout="wide")
init_db()

# ------------------------------
# Authentication
# ------------------------------
if "user" not in st.session_state:
    st.session_state.user = None

st.title("Smart Attendance System")

if st.session_state.user is None:
    tab1, tab2 = st.tabs(["Login", "Register"])

    # ----- Login -----
    with tab1:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            conn = sqlite3.connect("attendance.db")
            c = conn.cursor()
            c.execute(
                "SELECT * FROM users WHERE username=? AND password=?",
                (username, password),
            )
            row = c.fetchone()
            conn.close()
            if row:
                st.session_state.user = row
            else:
                st.error("Invalid credentials")

    # ----- Register -----
    with tab2:
        u = st.text_input("New Username")
        p = st.text_input("New Password", type="password")
        role = st.selectbox("Role", ["faculty", "student"])
        if st.button("Register"):
            add_user(u, p, role)
            st.success("User added. Please login.")
    st.stop()

# show user info in sidebar
if st.session_state.user:
    st.sidebar.success(
        f"Logged in as {st.session_state.user[1]} ({st.session_state.user[3]})"
    )

# ==========================================================
# Faculty Dashboard
# ==========================================================
if st.session_state.user[3] == "faculty":
    st.header("🎓 Faculty Dashboard")

    st.write(
        "Use the button below to launch the face-recognition camera "
        "and mark students' attendance in real time."
    )

    if st.button("Start Face Recognition & Mark Attendance"):
        run_face_recognition()

    st.subheader("Today's Attendance")
    data = get_today_attendance()
    if data:
        for roll, name, status in data:
            color = "green" if status == "Present" else "red"
            st.markdown(
                f"<span style='color:{color};font-size:18px'>"
                f"{roll} – {name} : {status}</span>",
                unsafe_allow_html=True,
            )
    else:
        st.write("No records yet for today.")

# ==========================================================
# Student Dashboard
# ==========================================================
elif st.session_state.user[3] == "student":
    st.header("👩‍🎓 Student Dashboard")
    roll_no = st.session_state.user[1]

    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute(
        "SELECT status FROM attendance WHERE roll_no=? ORDER BY date DESC LIMIT 1",
        (roll_no,),
    )
    rec = c.fetchone()
    conn.close()

    if rec:
        color = "green" if rec[0] == "Present" else "red"
        st.markdown(
            f"<h3 style='color:{color}'>Today's Status: {rec[0]}</h3>",
            unsafe_allow_html=True,
        )
    else:
        st.info("No attendance record for today yet.")
