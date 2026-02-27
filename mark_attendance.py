import cv2
import pandas as pd
from datetime import datetime
import os
from train_model import train_model
import winsound  # for beep on unknown face
import tkinter as tk
from tkinter import messagebox
import time

def mark_attendance_with_confirmation():
    """Mark attendance with user confirmation for each recognized face"""
    # Paths
    model_path = "TrainedModel/face_model.yml"
    attendance_folder = "AttendanceRecords"
    unknown_folder = "UnknownFaces"

    if not os.path.exists(model_path):
        print("[ERROR] Model file not found! Train model first.")
        return None

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(model_path)

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    user_labels = train_model()
    if not user_labels:
        print("[ERROR] No users trained yet!")
        return None

    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        print("[ERROR] Cannot access webcam.")
        return None

    os.makedirs(attendance_folder, exist_ok=True)
    os.makedirs(unknown_folder, exist_ok=True)

    # Daily CSV file
    today_str = datetime.now().strftime("%Y-%m-%d")
    csv_file = os.path.join(attendance_folder, f"attendance_{today_str}.csv")
    if os.path.exists(csv_file):
        df_existing = pd.read_csv(csv_file)
        attendance = {name: True for name in df_existing["Name"].tolist()}
    else:
        df_existing = pd.DataFrame(columns=["Name", "Time", "Status"])
        attendance = {}

    CONFIDENCE_THRESHOLD = 70  # strict = lower
    recognized_name = None
    confidence_value = 0
    frame_count = 0
    confirmed = False

    print("[INFO] Press ESC to stop attendance.")
    print("[INFO] Looking for faces...")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Cannot grab frame.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face_img = gray[y:y+h, x:x+w]
            try:
                label, confidence = recognizer.predict(face_img)
                confidence_value = confidence
                
                if confidence < CONFIDENCE_THRESHOLD:
                    name = user_labels.get(label, "Unknown")
                else:
                    name = "Unknown"
            except:
                name = "Unknown"

            # Draw rectangle
            if name == "Unknown":
                # Sound alert for unknown face
                winsound.Beep(1000, 200)
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
                cv2.putText(frame, "Unknown Face!", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                
                # Save unknown face
                timestamp = datetime.now().strftime("%H%M%S")
                unknown_path = os.path.join(unknown_folder, f"unknown_{timestamp}.jpg")
                cv2.imwrite(unknown_path, face_img)
                
                print(f"[INFO] Unknown face detected and saved: {unknown_path}")
            else:
                # Known face detected
                recognized_name = name
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, f"{name} ({int(confidence)})", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                
                frame_count += 1
                
                # After 5 consecutive frames with same recognition, show confirmation
                if frame_count >= 5 and not confirmed:
                    cam.release()
                    cv2.destroyAllWindows()
                    
                    # Create temporary Tkinter root for messagebox
                    root = tk.Tk()
                    root.withdraw()  # Hide main window
                    
                    # Ask for confirmation
                    response = messagebox.askyesno(
                        "Confirm Attendance",
                        f"Recognized: {recognized_name}\nConfidence: {100 - confidence:.1f}%\n\nDo you want to mark attendance for {recognized_name}?"
                    )
                    
                    root.destroy()
                    
                    if response:
                        # Mark attendance
                        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        
                        # Add to CSV
                        new_row = pd.DataFrame([[recognized_name, time_str, "Present"]], 
                                              columns=["Name", "Time", "Status"])
                        df_existing = pd.concat([df_existing, new_row], ignore_index=True)
                        df_existing.to_csv(csv_file, index=False)
                        
                        print(f"[SUCCESS] Attendance marked for: {recognized_name} at {time_str}")
                        
                        # Show confirmation
                        root2 = tk.Tk()
                        root2.withdraw()
                        messagebox.showinfo("Attendance Marked", 
                                          f"✅ Attendance marked for {recognized_name}")
                        root2.destroy()
                        
                        return recognized_name
                    else:
                        # User said No, restart camera
                        print("[INFO] User declined. Restarting camera...")
                        confirmed = False
                        frame_count = 0
                        recognized_name = None
                        
                        # Reopen camera
                        cam = cv2.VideoCapture(0)
                        if not cam.isOpened():
                            print("[ERROR] Cannot reopen webcam.")
                            return None
                        
                        # Skip the rest of current frame
                        break

        # Display count if known face is being detected
        if recognized_name and not confirmed:
            cv2.putText(frame, f"Detecting: {recognized_name} ({frame_count}/5)", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        else:
            cv2.putText(frame, "Looking for faces...", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        cv2.putText(frame, "Press ESC to cancel", (10, frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)

        cv2.imshow("Attendance System - Press ESC to Cancel", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC key
            print("[INFO] Attendance process cancelled by user.")
            break

    cam.release()
    cv2.destroyAllWindows()
    return None

# Original function for backward compatibility
def mark_attendance():
    """Original mark_attendance function (auto-mark without confirmation)"""
    # Paths
    model_path = "TrainedModel/face_model.yml"
    attendance_folder = "AttendanceRecords"
    unknown_folder = "UnknownFaces"

    if not os.path.exists(model_path):
        print("[ERROR] Model file not found! Train model first.")
        return

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(model_path)

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    user_labels = train_model()
    if not user_labels:
        print("[ERROR] No users trained yet!")
        return

    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        print("[ERROR] Cannot access webcam.")
        return

    os.makedirs(attendance_folder, exist_ok=True)
    os.makedirs(unknown_folder, exist_ok=True)

    # Daily CSV file
    today_str = datetime.now().strftime("%Y-%m-%d")
    csv_file = os.path.join(attendance_folder, f"attendance_{today_str}.csv")
    if os.path.exists(csv_file):
        df_existing = pd.read_csv(csv_file)
        attendance = {name: True for name in df_existing["Name"].tolist()}
    else:
        df_existing = pd.DataFrame(columns=["Name", "Time", "Status"])
        attendance = {}

    CONFIDENCE_THRESHOLD = 70
    recognized_count = 0
    unknown_count = 0

    print("[INFO] Press ESC to stop attendance.")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("[ERROR] Cannot grab frame.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            face_img = gray[y:y+h, x:x+w]
            try:
                label, confidence = recognizer.predict(face_img)
                if confidence < CONFIDENCE_THRESHOLD:
                    name = user_labels.get(label, "Unknown")
                else:
                    name = "Unknown"
            except:
                name = "Unknown"

            if name == "Unknown":
                unknown_count += 1
                # Save unknown face for retraining
                timestamp = datetime.now().strftime("%H%M%S")
                cv2.imwrite(os.path.join(unknown_folder, f"unknown_{timestamp}.jpg"), face_img)
                # Sound alert
                winsound.Beep(1000, 300)
                cv2.putText(frame, "Unknown Face!", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                continue  # skip attendance marking

            # Mark attendance automatically
            if name not in attendance:
                recognized_count += 1
                time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                attendance[name] = time_str
                
                # Add to DataFrame
                new_row = pd.DataFrame([[name, time_str, "Present"]], 
                                      columns=["Name", "Time", "Status"])
                df_existing = pd.concat([df_existing, new_row], ignore_index=True)
                
                print(f"[INFO] Attendance marked for: {name}")

            # Draw rectangle & name + confidence
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            cv2.putText(frame, f"{name} ({int(confidence)})", (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        # Overlay stats
        cv2.putText(frame, f"Recognized: {recognized_count}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, f"Unknown: {unknown_count}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.imshow("Attendance", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cam.release()
    cv2.destroyAllWindows()

    # Save to CSV
    if recognized_count > 0:
        df_existing.to_csv(csv_file, index=False)
        print(f"[SUCCESS] Attendance updated in '{csv_file}'")
        print(f"[INFO] Total Recognized: {recognized_count}, Unknown Faces Saved: {unknown_count}")
    else:
        print("[INFO] No new attendance recorded.")

if __name__ == "__main__":
    # By default run with confirmation
    mark_attendance_with_confirmation()