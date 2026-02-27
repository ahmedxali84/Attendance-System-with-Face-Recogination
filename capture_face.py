import cv2
import os

def capture_face(user_id, user_name):
    # Use OpenCV built-in haarcascade path
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        print("[ERROR] Cannot access webcam. Make sure it is connected.")
        return

    folder_path = f"TrainingImages/{user_name}_{user_id}"
    os.makedirs(folder_path, exist_ok=True)

    count = 0
    while True:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Failed to grab frame from camera.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        for (x, y, w, h) in faces:
            count += 1
            face_img = gray[y:y+h, x:x+w]
            cv2.imwrite(f"{folder_path}/{count}.jpg", face_img)
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

        cv2.imshow("Capture Faces", frame)
        if cv2.waitKey(1) & 0xFF == 27 or count >= 50:  # ESC or 50 images
            break

    cam.release()
    cv2.destroyAllWindows()
    print(f"[INFO] Captured {count} images for {user_name}.")
