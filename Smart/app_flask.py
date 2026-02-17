import os, time, threading, json
from datetime import date
from flask import (
    Flask, render_template_string, request,
    redirect, url_for, session, flash
)
from sqlalchemy import (
    create_engine, MetaData, Table, Column,
    Integer, String, DateTime, Text, select
)
from sqlalchemy.sql import func
from sqlalchemy.orm import sessionmaker
import cv2
import face_recognition
from face_utils import image_file_to_encoding, encode_to_json, json_to_enc, compare_encodings

# ---------------- Config ----------------
DB_URL = os.getenv("DATABASE_URL", "sqlite:///attendance.db")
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
users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String, unique=True),
    Column("password", String),
)
metadata.create_all(engine)
Session = sessionmaker(bind=engine, future=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "change_this_secret_key"

camera_threads = {}

# ---------------- Auth Pages ----------------
LOGIN_HTML = """
<h2>Login</h2>
{% with msgs = get_flashed_messages() %}
  {% if msgs %}<p style="color:red">{{ msgs[0] }}</p>{% endif %}
{% endwith %}
<form method="post">
  Username: <input name="username"><br>
  Password: <input name="password" type="password"><br>
  <button type="submit">Login</button>
</form>
<p><a href="{{ url_for('register') }}">Register</a></p>
"""

REGISTER_HTML = """
<h2>Register</h2>
{% with msgs = get_flashed_messages() %}
  {% if msgs %}<p style="color:red">{{ msgs[0] }}</p>{% endif %}
{% endwith %}
<form method="post">
  Username: <input name="username"><br>
  Password: <input name="password" type="password"><br>
  <button type="submit">Register</button>
</form>
"""

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u, p = request.form["username"], request.form["password"]
        s = Session()
        row = s.execute(select(users).where(users.c.username == u)).first()
        s.close()
        if row and row.users.password == p:
            session["user"] = u
            return redirect(url_for("index"))
        flash("Invalid credentials")
    return render_template_string(LOGIN_HTML)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u, p = request.form["username"], request.form["password"]
        if not u or not p:
            flash("All fields required")
        else:
            s = Session()
            try:
                s.execute(users.insert().values(username=u, password=p))
                s.commit()
                flash("Registered! Please login.")
                return redirect(url_for("login"))
            except Exception:
                flash("Username already exists.")
            finally:
                s.close()
    return render_template_string(REGISTER_HTML)

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

# -------------- Main Pages --------------
def login_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*a, **kw):
        if "user" not in session:
            return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapper

@app.route("/")
@login_required
def index():
    s = Session()
    studs = s.execute(select(students)).all()
    s.close()
    html = """
    <h2>Smart Attendance</h2>
    <p>Hello {{session['user']}} |
       <a href="{{url_for('logout')}}">Logout</a></p>
    <p><a href='/enroll'>Enroll Student</a> |
       <a href='/start_camera'>Start Camera</a> |
       <a href='/report'>Attendance Report</a></p>
    <ul>
    {% for r in studs %}
      <li>{{r.students.id}} - {{r.students.name}} ({{r.students.roll_no}})</li>
    {% endfor %}
    </ul>
    """
    return render_template_string(html, studs=studs)

@app.route("/enroll", methods=["GET", "POST"])
@login_required
def enroll():
    if request.method == "POST":
        name = request.form["name"]
        roll = request.form.get("roll")
        f = request.files["photo"]
        path = os.path.join(app.config["UPLOAD_FOLDER"], f.filename)
        f.save(path)
        enc = image_file_to_encoding(path)
        if enc is None:
            return "No face found. Try another image."
        enc_json = json.dumps(encode_to_json(enc))
        s = Session()
        s.execute(students.insert().values(
            name=name, roll_no=roll, photo_path=path, encoding_json=enc_json
        ))
        s.commit(); s.close()
        return redirect(url_for("index"))
    return """
    <h3>Enroll Student</h3>
    <form method="post" enctype="multipart/form-data">
      Name: <input name="name"><br>
      Roll: <input name="roll"><br>
      Photo: <input type="file" name="photo"><br>
      <button type="submit">Enroll</button>
    </form>
    """

@app.route("/report")
@login_required
def report():
    s = Session()
    rows = s.execute(select(attendance)).all()
    s.close()
    html = "<h3>Attendance Logs</h3><table border=1><tr><th>ID</th><th>Student</th><th>Class</th><th>Date</th><th>Status</th><th>Time</th></tr>"
    for r in rows:
        html += f"<tr><td>{r.attendance.id}</td><td>{r.attendance.student_id}</td><td>{r.attendance.class_name}</td><td>{r.attendance.date}</td><td>{r.attendance.status}</td><td>{r.attendance.timestamp}</td></tr>"
    html += "</table>"
    return html

# -------------- Camera Worker --------------
def camera_worker(rtsp_url, class_name, sample_rate=1.0):
    cap = None
    while True:
        try:
            if cap is None or not cap.isOpened():
                cap = cv2.VideoCapture(rtsp_url)
            ret, frame = cap.read()
            if not ret:
                if cap: cap.release()
                cap = None
                time.sleep(2)
                continue
            time.sleep(sample_rate)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locs = face_recognition.face_locations(rgb)
            encs = face_recognition.face_encodings(rgb, face_locs)

            s = Session()
            rows = s.execute(select(students)).all()
            known_encs, ids = [], []
            for r in rows:
                if r.students.encoding_json:
                    known_encs.append(json_to_enc(json.loads(r.students.encoding_json)))
                    ids.append(r.students.id)
            for enc in encs:
                if not known_encs: continue
                idx, dist = compare_encodings(known_encs, enc, tolerance=0.5)
                if dist < 0.5:
                    sid = ids[idx]
                    today = date.today().isoformat()
                    q = select(attendance).where(
                        attendance.c.student_id==sid,
                        attendance.c.date==today
                    )
                    if not s.execute(q).first():
                        s.execute(attendance.insert().values(
                            student_id=sid,
                            class_name=class_name,
                            date=today,
                            status="present",
                            confidence=str(dist),
                        ))
                        s.commit()
            s.close()
        except Exception as e:
            print("Camera worker error:", e)
            time.sleep(2)

@app.route("/start_camera", methods=["GET","POST"])
@login_required
def start_camera():
    if request.method == "POST":
        rtsp = request.form["rtsp"]
        cname = request.form.get("class", "DemoClass")
        if cname in camera_threads:
            return "Camera already running"
        t = threading.Thread(target=camera_worker, args=(rtsp, cname), daemon=True)
        camera_threads[cname] = t
        t.start()
        return redirect(url_for("index"))
    return """
    <h3>Start Camera</h3>
    <form method="post">
      RTSP URL (use 0 for webcam): <input name="rtsp"><br>
      Class name: <input name="class" value="DemoClass"><br>
      <button type="submit">Start</button>
    </form>
    """

# -------------- Run --------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
