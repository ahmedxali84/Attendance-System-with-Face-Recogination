import cv2
import numpy as np
import os
from pathlib import Path

def train_model():
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    faces, labels = [], []

    folder = Path("TrainingImages")
    if not folder.exists():
        print("[ERROR] TrainingImages folder does not exist!")
        return {}

    label_id = 0
    user_labels = {}

    for user_folder in folder.iterdir():
        if not user_folder.is_dir():
            continue
        user_labels[label_id] = user_folder.name
        for img_file in user_folder.iterdir():
            img = cv2.imread(str(img_file), cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            faces.append(np.array(img, dtype=np.uint8))
            labels.append(label_id)
        label_id += 1

    if faces and labels:
        recognizer.train(faces, np.array(labels))
        os.makedirs("TrainedModel", exist_ok=True)
        recognizer.save("TrainedModel/face_model.yml")
        print("[INFO] Model trained and saved.")
    else:
        print("[WARNING] No faces found to train model!")

    return user_labels
