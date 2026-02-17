import os
import cv2
import face_recognition
import numpy as np

# --- Absolute path to known_faces folder ---
KNOWN_PATH = r"C:\Users\Asus\OneDrive\Documents\sih\known_faces"

if not os.path.isdir(KNOWN_PATH):
    raise FileNotFoundError(
        f"Known faces folder not found: {KNOWN_PATH}\n"
        "→ Create the folder and put at least one JPG/PNG face photo inside."
    )

# Stores encodings and names for faces learned during this run
known_encodings = []
known_names = []

# Pre-load all known faces from the folder
for fn in os.listdir(KNOWN_PATH):
    if fn.lower().endswith((".jpg", ".jpeg", ".png")):
        img_path = os.path.join(KNOWN_PATH, fn)
        img = face_recognition.load_image_file(img_path)
        encs = face_recognition.face_encodings(img)
        if encs:  # Only add if a face is detected
            known_encodings.append(encs[0])
            known_names.append(os.path.splitext(fn)[0])
            print(f"[INFO] Loaded face from {fn}")
        else:
            print(f"[WARN] No face detected in {fn}, skipping.")

# Open webcam
video = cv2.VideoCapture(0)
if not video.isOpened():
    raise RuntimeError("Cannot open webcam")

print("Press 'q' to quit.")

while True:
    ret, frame = video.read()
    if not ret:
        print("[ERROR] Failed to capture frame from camera. Exiting.")
        break

    # Optional: Resize for faster processing
    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    # Detect faces
    face_locations = face_recognition.face_locations(rgb_small, model="hog")
    face_encs = face_recognition.face_encodings(rgb_small, face_locations)

    for (top, right, bottom, left), face_enc in zip(face_locations, face_encs):
        name = "Unknown"

        if known_encodings:
            matches = face_recognition.compare_faces(known_encodings, face_enc, tolerance=0.5)
            face_distances = face_recognition.face_distance(known_encodings, face_enc)
            if True in matches:
                best_match = np.argmin(face_distances)
                name = known_names[best_match]

        # Scale back up face locations since we used small frame
        top *= 2
        right *= 2
        bottom *= 2
        left *= 2

        # Draw box and label
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.imshow("Live Face Recognition", frame)
    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):  # Quit
        break

video.release()
cv2.destroyAllWindows()
