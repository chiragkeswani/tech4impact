import os
import smtplib
from email.mime.text import MIMEText
from sqlalchemy import create_engine, text
import pandas as pd

# ---------- Configuration ----------
DB_URL        = os.environ.get("DATABASE_URL", "sqlite:///attendance.db")
SMTP_SERVER   = "smtp.gmail.com"
SMTP_PORT     = 587
EMAIL_USER    = "youremail@example.com"     # your Gmail / SMTP email
EMAIL_PASS    = "your_app_password"         # Gmail App Password or SMTP password
TOTAL_CLASSES = 40                           # total classes conducted

# >>>>> Change these to match your actual column names if needed <<<<<
STUDENT_KEY   = "student_id"                 # primary key column in students table
ATTEND_KEY    = "student_id"                 # matching column in attendance table

# ---------- Connect to database ----------
engine = create_engine(DB_URL, future=True)

# ---------- Load students ----------
# Alias the key column as 'roll_no' internally so the rest of the code is consistent
students = pd.read_sql(
    text(f"SELECT id, name, {STUDENT_KEY} AS roll_no, email FROM students"),
    engine
)

# ---------- Count attendance ----------
att_counts = pd.read_sql(
    text(f"""
        SELECT {ATTEND_KEY} AS roll_no,
               COUNT(*) AS attended
        FROM attendance
        GROUP BY {ATTEND_KEY}
    """),
    engine
)

# ---------- Merge and calculate percentage ----------
data = students.merge(att_counts, on="roll_no", how="left")
data["attended"] = data["attended"].fillna(0)
data["percent"]  = (data["attended"] / TOTAL_CLASSES) * 100

low  = data[data["percent"] < 75]
high = data[data["percent"] > 90]

# ---------- Email sending helper ----------
def send_email(to_email: str, subject: str, body: str):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"]    = EMAIL_USER
    msg["To"]      = to_email

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASS)
        server.send_message(msg)

# ---------- Send alerts ----------
for _, row in low.iterrows():
    body = (
        f"Hello {row['name']},\n\n"
        f"Your current attendance is {row['percent']:.1f}% "
        f"which is below the required 75%.\n"
        f"Please attend upcoming classes to meet the requirement.\n\n"
        f"Regards,\nAttendance Team"
    )
    send_email(row["email"], "Low Attendance Alert", body)

for _, row in high.iterrows():
    body = (
        f"Hello {row['name']},\n\n"
        f"Great job! Your current attendance is {row['percent']:.1f}%, "
        f"which is above 90%.\nKeep up the excellent work!\n\n"
        f"Regards,\nAttendance Team"
    )
    send_email(row["email"], "Outstanding Attendance", body)

print("✅ Emails sent to students below 75% and above 90%.")
