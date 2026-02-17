# face_utils.py
import face_recognition
import numpy as np
import io

def image_file_to_encoding(path):
    img = face_recognition.load_image_file(path)
    locs = face_recognition.face_locations(img)
    if not locs:
        return None
    return face_recognition.face_encodings(img, known_face_locations=locs)[0]

def json_to_enc(arr):
    return np.array(arr)

def encode_to_json(enc):
    return enc.tolist()

def compare_encodings(known, candidate, tolerance=0.5):
    if not known:
        return None, 1.0
    dists = face_recognition.face_distance(known, candidate)
    idx = int(np.argmin(dists))
    return idx, float(dists[idx])
