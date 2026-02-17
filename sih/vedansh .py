import os
import cv2
import face_recognition
import numpy as np

from sih import KNOWN_PATH

# Stores encodings and names for faces learned during this run
known_encodings = []
known_names = []

video = cv2.VideoCapture(0)
print("Press 'q' to quit, 'l' to label an unknown face.")

while True:
    ret, frame = video.read()
    if not ret:
        break

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb, model="hog")
    face_encs = face_recognition.face_encodings(rgb, face_locations)

    for (top, right, bottom, left), face_enc in zip(face_locations, face_encs):
        name = "Unknown"

        if known_encodings:
            matches = face_recognition.compare_faces(known_encodings, face_enc, tolerance=0.5)
            face_distances = face_recognition.face_distance(known_encodings, face_enc)
            if True in matches:
                best_match = np.argmin(face_distances)
                name = known_names[best_match]

        # Draw box and name
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.putText(frame, name, (left, top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.imshow("Live Face Recognition", frame)
    key = cv2.waitKey(1) & 0xFF

    # Quit
    if key == ord('q'):
        break

    # Label an unknown face on demand
    if key == ord('l') and face_encs:
        print("\nDetected faces:")
    for fn in os.listdir(KNOWN_PATH):
        if fn.lower().endswith((".jpg", ".png")):
            img = face_recognition.load_image_file(os.path.join(KNOWN_PATH, fn))
            encs = face_recognition.face_encodings(img)
        if encs:            # only add if at least one face encoding exists
            known_encodings.append(encs[0])
            known_names.append(os.path.splitext(fn)[0])
        else:
            print(f"⚠️  No face found in {fn}, skipping this file.")


video.release()
cv2.destroyAllWindows()
