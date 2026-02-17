# app_flask.py
import os, time, threading, json
from flask import Flask, request, render_template_string, redirect, url_for
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, DateTime, Text, select
from sqlalchemy.sql import func
from sqlalchemy.orm import sessionmaker
from datetime import date
import cv2
import face_recognition
from face_utils import (
    image_file_to_encoding, encode_to_json,
    json_to_enc, compare_encodings
)

DB_URL = os.environ.get("DATABASE_URL", "sqlite:///attendance.db")
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

engine = create_engine(DB_URL, echo=False, future=True)
metadata = MetaData()
students = Table(
    "students", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String, nullable=False),
    Column("roll_no", String),
    Column("photo_path", String),
    Column("encoding_json", Text),
    Column("created_at", DateTime, default=func.now()),
)
attendance = Table(
    "attendance", metadata,
    Column("id", Integer, primary_key=True),
    Column("student_id", Integer),
    Column("class_name", String),
    Column("date", String),
    Column("status", String),
    Column("timestamp", DateTime, default=func.now()),
    Column("confidence", String),
)
metadata.create_all(engine)
Session = sessionmaker(bind=engine, future=True)

app = Flask(__name__)                # ✅ fixed
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
camera_threads = {}                  # keep track of workers
