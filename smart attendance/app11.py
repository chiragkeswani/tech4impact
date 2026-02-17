import streamlit as st
import sqlite3
from database import init_db, add_user, get_today_attendance, get_student_today_status
from face_recog import run_face_recognition

st.set_page_config(page_title="Smart Attendance", layout="wide")

# Initialize / migrate DB
init_db()

# ---- Session State ----
if "user" not in st.session_state:
    st.session_state.user = None

st.title("Smart Attendance System")

# ---- LOGIN ----
if st.session_state.user is None:
    tab1, tab2 = st.tabs(["Login", "Register"])

    # --- Login Tab ---
    with tab1:
        login_username = st.text_input("Username")
        login_password = st.text_input("Password", type="password")
        if st.button("Login"):
            with sqlite3.connect("attendance.db") as conn:
                c = conn.cursor()
                c.execute(
                    "SELECT * FROM users WHERE username=? AND password=?",
                    (login_username, login_password),
                )
                row = c.fetchone()
            if row:
                st.session_state.user = row
                st.rerun()   # <-- works on Streamlit 1.31+
            else:
                st.error("Invalid credentials")

    # --- Register Tab ---
    with tab2:
        reg_username = st.text_input("New Username")
        reg_password = st.text_input("New Password", type="password")
        role = st.selectbox("Role", ["faculty", "student"])
        if st.button("Register"):
            if reg_username and reg_password:
                try:
                    add_user(reg_username, reg_password, role)
                    st.success("User added. Please login.")
                except ValueError as e:
                    st.error(str(e))
            else:
                st.warning("Please fill all fields before registering.")

    st.stop()

# ---- User Info ----
user = st.session_state.user
username = user[1]
role = user[3] if len(user) >= 4 else "student"

st.sidebar.success(f"Logged in as {username} ({role})")

# ---- FACULTY DASHBOARD ----
if role == "faculty":
    st.header("Faculty Dashboard")
    st.write("Start face recognition and view today's attendance.")

    if st.button("Start Face Recognition"):
        run_face_recognition()
        st.success("Face recognition completed!")

    st.subheader("Today's Attendance")
    data = get_today_attendance()
    if data:
        for roll, name, status, ts in data:
            color = "green" if status.lower() == "present" else "red"
            st.markdown(
                f"<span style='color:{color};font-size:18px'>"
                f"{roll} - {name} : {status} ({ts})</span>",
                unsafe_allow_html=True
            )
    else:
        st.info("No records yet.")

# ---- STUDENT DASHBOARD ----
else:
    st.header("Student Dashboard")
    st.write("Your attendance today:")

    status = get_student_today_status(username)
    if status:
        color = "green" if status.lower() == "present" else "red"
        st.markdown(f"<h3 style='color:{color}'>{status}</h3>", unsafe_allow_html=True)
    else:
        st.info("No record yet.")
