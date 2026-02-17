import cv2
import face_recognition
import os
from database import mark_attendance

KNOWN_PATH = "known_faces"

def run_face_recognition():
    

    known_encodings, known_users, known_names = [], [], []

    # ---------- Load known faces ----------
    for filename in os.listdir(KNOWN_PATH):
        if not filename.lower().endswith((".jpg", ".png", ".jpeg")):
            continue
        path = os.path.join(KNOWN_PATH, filename)
        img = face_recognition.load_image_file(path)
        encs = face_recognition.face_encodings(img)
        if not encs:
            continue

        # Extract username and name from filename
        base = os.path.splitext(filename)[0]
        if "_" in base:
            username, name = base.split("_", 1)
        else:
            username, name = base, base

        known_encodings.append(encs[0])
        known_users.append(username)
        known_names.append(name)

    if not known_encodings:
        print("⚠️  No known faces found in", KNOWN_PATH)
        return

    # ---------- Start camera ----------
    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Detect and encode current frame faces
        locations = face_recognition.face_locations(rgb)
        encodings = face_recognition.face_encodings(rgb, locations)

        for (top, right, bottom, left), face_enc in zip(locations, encodings):
            matches = face_recognition.compare_faces(known_encodings, face_enc)
            name_display = "Unknown"
            color = (0, 0, 255)  # red for unknown

            if True in matches:
                idx = matches.index(True)
                username = known_users[idx]
                person_name = known_names[idx]
                name_display = f"{person_name}"
                color = (0, 255, 0)  # green for known

                # ---- Mark attendance using username ----
                mark_attendance(username, person_name, "Present")

            # ---- Draw bounding box ----
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.rectangle(frame, (left, bottom - 30), (right, bottom), color, cv2.FILLED)
            cv2.putText(
                frame,
                name_display,
                (left + 6, bottom - 6),
                cv2.FONT_HERSHEY_DUPLEX,
                0.7,
                (255, 255, 255),
                1,
            )

        cv2.imshow("Face Recognition - Press Q to quit", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
