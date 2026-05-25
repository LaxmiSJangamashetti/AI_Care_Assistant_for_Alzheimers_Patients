import cv2
import os
from config import Config

def capture_faces():
    patient_name = input("Enter the patient's name (default: Rohini): ").strip()
    if not patient_name:
        patient_name = "Rohini"

    patient_dir = os.path.join(Config.DATA_DIR, 'faces', patient_name)
    os.makedirs(patient_dir, exist_ok=True)

    # Check how many images already exist
    existing = len([f for f in os.listdir(patient_dir) if f.endswith(('.jpg', '.png'))])
    print(f"Found {existing} existing images for {patient_name}.")

    # Load Haar cascade for face detection
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        # Fallback to default backend
        cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        print("Make sure no other application is using the camera.")
        print("Try closing any video call apps, other browser tabs using camera, etc.")
        return

    total_to_capture = 100
    print(f"\nCapturing faces for '{patient_name}'.")
    print(f"  - Look directly at the camera")
    print(f"  - Slowly turn your head left and right")
    print(f"  - Move slightly closer and farther from camera")
    print(f"  - Press 'q' to stop early")
    print(f"  - Will capture {total_to_capture} images.\n")
    
    count = existing
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Warning: Could not read frame from camera. Retrying...")
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Apply histogram equalization for better detection in varied lighting
        gray = cv2.equalizeHist(gray)
        
        faces = face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.1, 
            minNeighbors=5, 
            minSize=(80, 80)  # Larger minimum to avoid false detections
        )

        for (x, y, w, h) in faces:
            count += 1
            face = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face, (200, 200))
            
            img_path = os.path.join(patient_dir, f"{count}.jpg")
            cv2.imwrite(img_path, face_resized)
            
            # Draw green rectangle on detected face
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(frame, f"Captured: {count}/{total_to_capture + existing}", 
                       (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
            # Small delay to prevent capturing exact same frames instantly
            cv2.waitKey(150)

        cv2.imshow(f'Capturing Faces for {patient_name}', frame)

        if count >= (total_to_capture + existing) or cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"\nCapture complete! Total {count} images for '{patient_name}'.")
    print(f"\nNext step: Run 'python train_models.py' to train the face recognition model.")

if __name__ == "__main__":
    capture_faces()
