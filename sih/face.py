import streamlit as st
import pandas as pd
import numpy as np
import cv2, os, datetime
import face_recognition
import matplotlib.pyplot as plt

# Paths
KNOWN_PATH  = "known_faces"
ATTEND_CSV  = "attendance.csv"
USERS_CSV = "users.csv"

# --- Ensure users.csv exists ---
if not os.path.exists(USERS_CSV):
    df = pd.DataFrame([{"username":"Vaibhav Agrawal", "password":"Vaibhav"}])
    df.to_csv(USERS_CSV, index=False)
    print("Created default users.csv with username 'Vaibhav Agrawal' and password 'Vaibhav'")

# Load users
def load_users():
    return pd.read_csv(USERS_CSV)

def check_login(user, pwd):
    df = load_users()
    return any((df['username']==user) & (df['password']==pwd))

# Load known faces
def load_known_faces():
    encs, names = [], []
    if not os.path.isdir(KNOWN_PATH):
        os.makedirs(KNOWN_PATH)
    for fn in os.listdir(KNOWN_PATH):
        if fn.lower().endswith((".jpg",".png",".jpeg")):
            img = face_recognition.load_image_file(os.path.join(KNOWN_PATH, fn))
            e = face_recognition.face_encodings(img)
            if e:
                encs.append(e[0])
                names.append(os.path.splitext(fn)[0])
    return encs, names

# Mark attendance
def mark_attendance(name):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = {"name":name, "time":now}
    if not os.path.exists(ATTEND_CSV):
        pd.DataFrame([row]).to_csv(ATTEND_CSV, index=False)
    else:
        df = pd.read_csv(ATTEND_CSV)
        df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        df.to_csv(ATTEND_CSV, index=False)

# Draw boxes on detected faces
def draw_boxes(frame, locations, encs, known_encs, known_names):
    for (top,right,bottom,left), enc in zip(locations, encs):
        name = "Unknown"
        color = (0,0,255)
        if known_encs:
            matches = face_recognition.compare_faces(known_encs, enc, tolerance=0.5)
            dist = face_recognition.face_distance(known_encs, enc)
            if True in matches:
                best = np.argmin(dist)
                name = known_names[best]
                color = (0,255,0)
                mark_attendance(name)
        cv2.rectangle(frame,(left,top),(right,bottom),color,2)
        cv2.putText(frame,name,(left,top-10),cv2.FONT_HERSHEY_SIMPLEX,0.8,color,2)
    return frame

# Camera stream with stop functionality
def camera_stream(known_encs, known_names):
    if "stop_cam" not in st.session_state:
        st.session_state.stop_cam = False

    FRAME_WINDOW = st.image([])
    cap = cv2.VideoCapture(0)
    st.info("Press **Stop** button to end attendance.")

    if st.button("Stop Camera"):
        st.session_state.stop_cam = True

    while cap.isOpened() and not st.session_state.stop_cam:
        ret, frame = cap.read()
        if not ret: break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        locs = face_recognition.face_locations(rgb, model="hog")
        encs = face_recognition.face_encodings(rgb, locs)
        out = draw_boxes(frame, locs, encs, known_encs, known_names)
        FRAME_WINDOW.image(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))

    cap.release()
    st.session_state.stop_cam = False

# Attendance report
def show_report():
    if not os.path.exists(ATTEND_CSV):
        st.warning("No attendance recorded yet.")
        return
    df = pd.read_csv(ATTEND_CSV)
    st.dataframe(df)
    st.download_button("Download CSV", df.to_csv(index=False).encode(), "attendance_report.csv")
    counts = df['name'].value_counts()
    fig, ax = plt.subplots()
    ax.pie(counts, labels=counts.index, autopct="%1.1f%%")
    ax.set_title("Attendance Distribution")
    st.pyplot(fig)

# --- Streamlit App ---
st.title("🎯 Automated Student Attendance Monitoring")

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# Login page
if not st.session_state.logged_in:
    st.subheader("Login")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")
    if st.button("Login"):
        if check_login(u,p):
            st.session_state.logged_in = True
            st.session_state.user = u
            st.success("Login successful!")
        else:
            st.error("Invalid credentials.")

# Logged in
else:
    page = st.sidebar.radio("Menu", ["Mark Attendance", "Report", "Logout"])
    if page == "Mark Attendance":
        st.subheader("Live Camera Attendance")
        known_encs, known_names = load_known_faces()
        if not known_names:
            st.warning("No known faces found. Add images to `known_faces` folder.")
        else:
            camera_stream(known_encs, known_names)
    elif page == "Report":
        st.subheader("Attendance Report")
        show_report()
    elif page == "Logout":
        st.session_state.logged_in = False
        st.experimental_rerun()
