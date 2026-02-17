import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database import init_db, add_user, get_today_attendance, get_student_today_status
from face_recog import run_face_recognition

st.set_page_config(page_title="Smart Attendance", layout="wide")

# Initialize DB
init_db()

# Email configuration (you can move this to secrets/config)
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "sender_email": "attendance.system@college.edu",
    "sender_password": "your_password_here"
}

def send_email_notification(recipient_email, subject, message):
    """Send automated email notification"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG["sender_email"]
        msg['To'] = recipient_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(message, 'plain'))
        
        server = smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"])
        server.starttls()
        server.login(EMAIL_CONFIG["sender_email"], EMAIL_CONFIG["sender_password"])
        text = msg.as_string()
        server.sendmail(EMAIL_CONFIG["sender_email"], recipient_email, text)
        server.quit()
        
        return True
    except Exception as e:
        st.error(f"Email sending failed: {str(e)}")
        return False

def get_attendance_stats():
    """Get attendance statistics for automated reports"""
    conn = sqlite3.connect("attendance.db")
    c = conn.cursor()
    
    # Get today's date
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Get total students
    c.execute("SELECT COUNT(*) FROM users WHERE role='student'")
    total_students = c.fetchone()[0]
    
    # Get today's attendance
    c.execute("SELECT COUNT(*) FROM attendance WHERE date(timestamp)=date('now') AND status='Present'")
    present_today = c.fetchone()[0]
    
    # Get attendance rate
    attendance_rate = (present_today / total_students * 100) if total_students > 0 else 0
    
    conn.close()
    
    return {
        "total_students": total_students,
        "present_today": present_today,
        "absent_today": total_students - present_today,
        "attendance_rate": attendance_rate
    }

def generate_daily_report():
    """Generate automated daily attendance report"""
    stats = get_attendance_stats()
    
    report = f"""
    📊 Automated Attendance Report - {datetime.now().strftime('%Y-%m-%d')}
    ===================================================
    
    📈 Overall Statistics:
    • Total Students: {stats['total_students']}
    • Present Today: {stats['present_today']}
    • Absent Today: {stats['absent_today']}
    • Attendance Rate: {stats['attendance_rate']:.1f}%
    
    ⏰ Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    
    This is an automated message from the College Attendance System.
    """
    
    return report

def send_low_attendance_alert():
    """Send alert if attendance rate is below threshold"""
    stats = get_attendance_stats()
    
    if stats['attendance_rate'] < 75:  # 75% threshold
        alert_message = f"""
        ⚠️ LOW ATTENDANCE ALERT ⚠️
        
        Attendance rate for {datetime.now().strftime('%Y-%m-%d')} is below 75%!
        
        Current Statistics:
        • Total Students: {stats['total_students']}
        • Present: {stats['present_today']}
        • Absent: {stats['absent_today']}
        • Attendance Rate: {stats['attendance_rate']:.1f}%
        
        Please review and take necessary actions.
        
        Generated automatically by College Attendance System.
        """
        
        # Send to admin/faculty
        send_email_notification(
            "admin@college.edu", 
            f"⚠️ Low Attendance Alert - {datetime.now().strftime('%Y-%m-%d')}", 
            alert_message
        )

def send_student_reminder(student_email, student_name):
    """Send reminder to absent students"""
    message = f"""
    Dear {student_name},
    
    This is a reminder that you were marked absent for today's class ({datetime.now().strftime('%Y-%m-%d')}).
    
    If this is an error, please contact your faculty or administration office.
    
    Best regards,
    College Attendance System
    """
    
    send_email_notification(
        student_email,
        f"Attendance Reminder - {datetime.now().strftime('%Y-%m-%d')}",
        message
    )

# ---- LOGIN ----
if "user" not in st.session_state:
    st.session_state.user = None

st.title("🎓 Automated Student Attendance Monitoring and Analytics System for Colleges")

if st.session_state.user is None:
    tab1, tab2 = st.tabs(["Login", "Register"])

    # --- Login Tab ---
    with tab1:
        login_username = st.text_input("Username", key="login_username")
        login_password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            with sqlite3.connect("attendance.db") as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM users WHERE username=? AND password=?", (login_username, login_password))
                row = c.fetchone()
            if row:
                st.session_state.user = row
                st.experimental_rerun()
            else:
                st.error("Invalid credentials")

    # --- Register Tab ---
    with tab2:
        reg_username = st.text_input("New Username", key="reg_username")
        reg_password = st.text_input("New Password", type="password", key="reg_password")
        role = st.selectbox("Role", ["faculty", "student"], key="reg_role")
        if st.button("Register"):
            if reg_username and reg_password:
                add_user(reg_username, reg_password, role)
                st.success("User added. Please login.")
            else:
                st.warning("Please fill all fields before registering.")

    st.stop()

# ---- User Session ----
user = st.session_state.user

# Determine schema and extract username and role
if len(user) >= 4:
    username = user[1]
    role = user[3]
else:
    username = user[1]
    role = "student"

st.sidebar.success(f"👤 Logged in as {username} ({role})")

# Automated Messaging Section
st.sidebar.header("🤖 Automated Messaging")
if st.sidebar.button("📊 Generate Daily Report"):
    report = generate_daily_report()
    st.sidebar.text_area("Daily Report", report, height=300)
    
    if st.sidebar.button("📧 Email Report to Admin"):
        if send_email_notification("admin@college.edu", "Daily Attendance Report", report):
            st.sidebar.success("Report sent successfully!")

if st.sidebar.button("⚠️ Check Attendance Alerts"):
    send_low_attendance_alert()
    st.sidebar.info("Attendance alerts checked and sent if necessary")

# ---- FACULTY DASHBOARD ----
if role == "faculty":
    st.header("🎯 Faculty Dashboard")
    st.write("Manage attendance and view analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📸 Start Face Recognition"):
            run_face_recognition()
            st.success("Face recognition completed!")
            
            # Auto-generate report after attendance
            report = generate_daily_report()
            st.text_area("Latest Attendance Report", report, height=200)

    with col2:
        st.subheader("📈 Quick Stats")
        stats = get_attendance_stats()
        st.metric("Total Students", stats['total_students'])
        st.metric("Present Today", stats['present_today'])
        st.metric("Attendance Rate", f"{stats['attendance_rate']:.1f}%")

    st.subheader("📋 Today's Attendance")
    data = get_today_attendance()
    if data:
        for record in data:
            if len(record) >= 3:
                name, status, ts = record[0], record[1], record[2]
            else:
                name, status = record[0], record[1]
                ts = ""

            color = "green" if status.lower() == "present" else "red"
            emoji = "✅" if status.lower() == "present" else "❌"
            st.markdown(
                f"{emoji} <span style='color:{color};font-size:16px'>{name} : {status} ({ts})</span>",
                unsafe_allow_html=True
            )
    else:
        st.info("No attendance records yet.")

# ---- STUDENT DASHBOARD ----
else:
    st.header("🎓 Student Dashboard")
    st.write("View your attendance status and analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if username:
            status = get_student_today_status(username)
            if status:
                color = "green" if status.lower() == "present" else "red"
                emoji = "✅" if status.lower() == "present" else "❌"
                st.markdown(f"### {emoji} <span style='color:{color}'>Today's Status: {status}</span>", 
                           unsafe_allow_html=True)
                
                if status.lower() == "absent":
                    st.warning("You were marked absent today. Contact faculty if this is an error.")
            else:
                st.info("No attendance record for today.")
                
    with col2:
        st.subheader("ℹ️ System Information")
        st.info("""
        This automated system tracks your attendance using facial recognition technology.
        
        Features:
        • Real-time attendance tracking
        • Automated reports and alerts
        • Email notifications
        • Analytics dashboard
        """)

# Footer with automated system info
st.markdown("---")
st.caption(f"""
🤖 Automated Student Attendance Monitoring System | 
📧 Automated Reports | ⚡ Real-time Analytics | 
🕒 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
""")
