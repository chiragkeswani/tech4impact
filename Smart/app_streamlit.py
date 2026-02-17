# app_streamlit.py
import os, json
import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
from face_utils import image_file_to_encoding, encode_to_json
from datetime import datetime

DB_URL = os.environ.get("DATABASE_URL", "sqlite:///attendance.db")
engine = create_engine(DB_URL, future=True)

st.set_page_config(page_title="Smart Attendance", layout="wide")
st.title("📸 Smart Attendance ")

tabs = st.tabs(["Enroll Student", "Attendance Report"])

# -------- Enroll Tab --------
with tabs[0]:
    st.header("Enroll a Student")
    name = st.text_input("Name")
    roll = st.text_input("Roll No.")
    photo = st.file_uploader("Upload Face Photo", type=["jpg", "jpeg", "png"])
    if st.button("Enroll") and name and photo:
        upload_dir = "uploads"
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, photo.name)
        with open(file_path, "wb") as f:
            f.write(photo.read())

        enc = image_file_to_encoding(file_path)
        if enc is None:
            st.error("No face detected. Try another image.")
        else:
            enc_json = json.dumps(encode_to_json(enc))
            with engine.begin() as conn:
                conn.execute(
                    text("""INSERT INTO students(name, roll_no, photo_path, encoding_json)
                            VALUES (:n,:r,:p,:e)"""),
                    {"n": name, "r": roll, "p": file_path, "e": enc_json},
                )
            st.success("Student enrolled successfully!")

# -------- Report Tab --------
with tabs[1]:
    st.header("Attendance Logs")
    df = pd.read_sql("SELECT * FROM attendance", engine)
    if df.empty:
        st.info("No attendance records yet.")
    else:
        st.dataframe(df, use_container_width=True)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", csv, "attendance.csv", "text/csv")
