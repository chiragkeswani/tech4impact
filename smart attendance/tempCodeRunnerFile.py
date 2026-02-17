import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from database import init_db, add_user, get_today_attendance, get_student_today_status
from face_recog import run_face_recognition

st.set_page_config(page_title="Smart Attendance System", layout="wide")

# Initialize DB
init_db()

# ------------------- Utility -------------------
def get_all_students():
    """Return list of all student usernames."""
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    c.execute("SELECT username FROM users WHERE role='student'")
    students = [row[0] for row in c.fetchall()]
    conn.close()
    return students

def send_automated_messages():
    """Generate automated sidebar messages."""
    messages = []
    today_data = get_today_attendance()
    total_students = len(get_all_students())
    present_count = len([r for r in today_data if r[1].lower() == "present"]) if today_data else 0
    rate = (present_count / total_students * 100) if total_students else 0

    messages.append({
        "type": "summary",
        "title": "📊 Daily Attendance Summary",
        "content": f"Today's attendance: {present_count}/{total_students} students ({rate:.1f}%)",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    if rate < 75 and total_students:
        messages.append({
            "type": "warning",
            "title": "⚠️ Low Attendance Alert",
            "content": f"Attendance rate below 75%. Only {rate:.1f}% present today.",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
    messages.append({
        "type": "info",
        "title": "✅ System Status",
        "content": "Attendance system is running smoothly. Face recognition ready.",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    return messages

# ------------------- Session -------------------
if "user" not in st.session_state:
    st.session_state.user = None

# ------------------- Banner -------------------
st.markdown("""
<div style='background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);
            padding:20px;border-radius:10px;color:white;text-align:center;margin-bottom:20px'>
  <h1 style='margin:0'>🎓 Automated Student Attendance Monitoring System</h1>
  <p style='margin:5px 0 0 0;font-size:16px'>Advanced facial recognition technology for colleges</p>
</div>
""", unsafe_allow_html=True)

# ------------------- Login / Register -------------------
if st.session_state.user is None:
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])

    with tab1:
        st.info("Welcome! Please login to continue.")
        u = st.text_input("👤 Username", key="login_username")
        p = st.text_input("🔒 Password", type="password", key="login_password")
        if st.button("🚪 Login", use_container_width=True):
            with sqlite3.connect("attendance.db") as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
                row = c.fetchone()
            if row:
                st.session_state.user = row
                st.success("✅ Login successful!")
                st.rerun()        # <---- updated call
            else:
                st.error("❌ Invalid credentials")

    with tab2:
        st.info("Create a new account")
        ru = st.text_input("👤 Choose Username", key="reg_username")
        rp = st.text_input("🔒 Set Password", type="password", key="reg_password")
        role = st.selectbox("🎭 Select Role", ["faculty", "student"], key="reg_role")
        if st.button("📋 Register", use_container_width=True):
            if ru and rp:
                add_user(ru, rp, role)
                st.success("✅ Registration successful! Please login.")
            else:
                st.warning("⚠️ Please fill all fields.")
    st.stop()

# ------------------- User Dashboard -------------------
user = st.session_state.user
username = user[1]
role = user[3] if len(user) >= 4 else "student"

# Sidebar messages
st.sidebar.markdown("### 📢 System Messages")
for msg in send_automated_messages():
    if msg["type"] == "warning":
        st.sidebar.error(f"**{msg['title']}**\n\n{msg['content']}\n\n*{msg['timestamp']}*")
    elif msg["type"] == "info":
        st.sidebar.info(f"**{msg['title']}**\n\n{msg['content']}\n\n*{msg['timestamp']}*")
    else:
        st.sidebar.success(f"**{msg['title']}**\n\n{msg['content']}\n\n*{msg['timestamp']}*")

st.sidebar.success(f"👤 {username}\n🎭 Role: {role.title()}")


# ------------------- Faculty Dashboard -------------------
if role == "faculty":
    col1, col2 = st.columns([2, 1])
    with col1:
        st.header("🏫 Faculty Dashboard")
        st.info("Manage student attendance using facial recognition.")
        if st.button("📸 Start Face Recognition", use_container_width=True, type="primary"):
            run_face_recognition()
            st.success("✅ Face recognition completed! Attendance recorded.")
            st.rerun()  # refresh dashboard

    with col2:
        today_data = get_today_attendance()
        present_count = len([r for r in today_data if r[2].lower() == "present"]) if today_data else 0
        st.metric("📊 Today's Attendance", f"{present_count} students")
        st.metric("👥 Total Students", f"{len(get_all_students())} students")

    st.subheader("📋 Today's Attendance Records")
    data = get_today_attendance()
    if data:
        # Skip the first column (ID) and use the remaining 3 columns
        df = pd.DataFrame([row[1:] for row in data], columns=["Student", "Status", "Timestamp"])
        st.dataframe(df, use_container_width=True)

        present = len(df[df["Status"].str.lower() == "present"])
        total = len(df)
        rate = (present / total * 100) if total else 0
        c1, c2, c3 = st.columns(3)
        c1.metric("✅ Present", present)
        c2.metric("❌ Absent", total - present)
        c3.metric("📈 Attendance Rate", f"{rate:.1f}%")
    else:
        st.info("📝 No attendance records yet for today.")


# ------------------- Student Dashboard -------------------
else:
    st.header("🎓 Student Dashboard")
    st.info("View your attendance status and history")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("📅 Today's Status")
        status = get_student_today_status(username)
        if status:
            color = "green" if status.lower() == "present" else "red"
            icon = "✅" if status.lower() == "present" else "❌"
            st.markdown(f"### {icon} <span style='color:{color}'>{status}</span>", unsafe_allow_html=True)
        else:
            st.info("⏳ No attendance recorded yet today.")
    with c2:
        st.subheader("ℹ️ Student Information")
        st.write(f"**Username:** {username}")
        st.write(f"**Role:** {role.title()}")
        st.write(f"**Last Login:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")

st.markdown("---")
st.markdown("""
<div style='text-align:center;color:#666;font-size:14px;'>
🤖 <strong>Automated Student Attendance Monitoring System</strong><br>
Powered by Facial Recognition Technology • College Management System<br>
© 2024 College Attendance System • All rights reserved
</div>
""", unsafe_allow_html=True)
