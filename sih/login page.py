# login_page.py
import streamlit as st
import pyrebase

config = {
    "apiKey": "<your-api-key>",
    "authDomain": "<project-id>.firebaseapp.com",
    "databaseURL": "",
    "storageBucket": "<project-id>.appspot.com"
}
firebase = pyrebase.initialize_app(config)
auth = firebase.auth()

st.title("Smart Attendance Login")
email = st.text_input("Email")
password = st.text_input("Password", type="password")

if st.button("Login"):
    try:
        user = auth.sign_in_with_email_and_password(email, password)
        st.session_state['user'] = user
        st.success("Logged in")
        st.switch_page("face_recognition_app")   # Streamlit multipage
    except Exception as e:
        st.error(f"Login failed: {e}")
