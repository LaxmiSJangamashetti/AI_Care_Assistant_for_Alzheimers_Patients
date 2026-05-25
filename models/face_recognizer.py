import cv2
import os
import numpy as np
import pickle
from config import Config

class FaceRecognizer:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.model_path = os.path.join(Config.MODELS_DIR, 'face_model.yml')
        self.labels_path = os.path.join(Config.MODELS_DIR, 'face_labels.pkl')
        self.labels = {}
        self.is_trained = False
        
        self.load_model()

    def load_model(self):
        if os.path.exists(self.model_path) and os.path.exists(self.labels_path):
            try:
                self.recognizer.read(self.model_path)
                with open(self.labels_path, 'rb') as f:
                    self.labels = pickle.load(f)
                self.is_trained = True
                print(f"Face recognition model loaded. Known faces: {list(self.labels.values())}")
            except Exception as e:
                print(f"Error loading face model: {e}")
                self.is_trained = False
        else:
            print("Face recognition model not found.")
            self.is_trained = False

    def recognize(self, frame):
        if frame is None:
            return []
            
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        
        faces = self.face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.1,
            minNeighbors=5, 
            minSize=(50, 50)
        )
        
        results = []
        for (x, y, w, h) in faces:
            face_roi = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face_roi, (200, 200))
            
            if not self.is_trained or not self.labels:
                # If not trained, we don't know who this is
                results.append(((x, y, w, h), "Unknown", 0))
                continue

            try:
                label_id, confidence = self.recognizer.predict(face_resized)
                
                # Threshold for LBPH (lower distance means better match)
                # Typically 0-100. 65 is a stricter threshold than 85.
                if label_id != -1 and confidence < 65:
                    name = self.labels.get(label_id, "Unknown").replace('-', ' ').title()
                else:
                    name = "Unknown"
                
                # Debug logging to console
                print(f"Face Recognition: {name} (Confidence: {confidence:.2f})")
                    
                results.append(((x, y, w, h), name, confidence))
            except Exception as e:
                print(f"Prediction error: {e}")
                results.append(((x, y, w, h), "Unknown", 0))
            
        return results
