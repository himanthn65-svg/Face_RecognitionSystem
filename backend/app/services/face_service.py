import os
import uuid
import cv2
import numpy as np
from fastapi import HTTPException

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS_DIR = os.path.join(BASE_DIR, "models_ml")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads", "faces")

PROTOTXT_PATH = os.path.join(MODELS_DIR, "deploy.prototxt")
CAFFEMODEL_PATH = os.path.join(MODELS_DIR, "res10_300x300_ssd_iter_140000.caffemodel")
EMBEDDING_MODEL_PATH = os.path.join(MODELS_DIR, "openface.nn4.small2.v1.t7")

os.makedirs(UPLOADS_DIR, exist_ok=True)

face_net = cv2.dnn.readNetFromCaffe(PROTOTXT_PATH, CAFFEMODEL_PATH)
embedder_net = cv2.dnn.readNetFromTorch(EMBEDDING_MODEL_PATH)


def detect_face(image: np.ndarray):
    (h, w) = image.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(image, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
    face_net.setInput(blob)
    detections = face_net.forward()

    best_confidence = 0
    best_box = None
    for i in range(detections.shape[2]):
        confidence = detections[0, 0, i, 2]
        if confidence > best_confidence and confidence > 0.5:
            best_confidence = confidence
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            best_box = box.astype("int")

    if best_box is None:
        return None

    (startX, startY, endX, endY) = best_box
    startX, startY = max(0, startX), max(0, startY)
    endX, endY = min(w, endX), min(h, endY)
    face = image[startY:endY, startX:endX]

    if face.size == 0:
        return None
    return face


def generate_embedding(face: np.ndarray) -> np.ndarray:
    face_blob = cv2.dnn.blobFromImage(face, 1.0 / 255, (96, 96), (0, 0, 0), swapRB=True, crop=False)
    embedder_net.setInput(face_blob)
    vec = embedder_net.forward()
    return vec.flatten()


def process_registration_photo(image_bytes: bytes, user_id: str, angle: str):
    np_arr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image file")

    face = detect_face(image)
    if face is None:
        raise HTTPException(status_code=400, detail=f"No face detected in {angle} photo. Please try again.")

    embedding = generate_embedding(face)

    filename = f"{user_id}_{angle}_{uuid.uuid4().hex[:8]}.jpg"
    save_path = os.path.join(UPLOADS_DIR, filename)
    cv2.imwrite(save_path, face)
    relative_path = os.path.join("uploads", "faces", filename)

    return relative_path, embedding