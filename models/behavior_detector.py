import cv2
import time
import numpy as np
from database.db_helper import log_activity
from models.behavior_classifier import BehaviorMLClassifier

class BehaviorDetector:
    def __init__(self):
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=50, detectShadows=True)
        self.last_movement_time = time.time()
        self.wandering_start_time = None
        self.is_wandering = False
        self.ml_classifier = BehaviorMLClassifier()
        self.current_prediction = "Resting"
        self.ml_confidence = 0.0
        
        self.prev_mouth_intensity = None
        
        # New Session-based Action Tracking
        self.session_action_count = 0
        self.session_last_active_time = 0
        self.is_session_active = False
        
        # Thresholds
        self.motion_threshold = 15000  # Minimum contour area
        self.wandering_threshold = 300 # 5 minutes
        self.absence_threshold = 3600  # 1 hour

    def get_room_location(self, x_center, y_center):
        if y_center < 0.3 and 0.3 < x_center < 0.7:
            return "Exit/Door Area"
        elif x_center < 0.4 and y_center > 0.6:
            return "Resting Zone"
        elif x_center > 0.6 and y_center > 0.6:
            return "Dining/Table Area"
        else:
            return "Living Room"

    def detect_actions(self, frame, faces):
        action_detected = None
        
        for (x, y, w, h), name, conf in faces:
            # ROI for mouth area (bottom 40% of face box)
            mouth_y = y + int(h * 0.6)
            mouth_h = int(h * 0.4)
            mouth_roi = frame[mouth_y:mouth_y+mouth_h, x:x+w]
            
            if mouth_roi.size == 0: continue
            
            # Use gray/blur for stability
            gray_mouth = cv2.cvtColor(mouth_roi, cv2.COLOR_BGR2GRAY)
            blur_mouth = cv2.GaussianBlur(gray_mouth, (15, 15), 0)
            avg_intensity = np.mean(blur_mouth)
            
            if self.prev_mouth_intensity is not None:
                diff = abs(avg_intensity - self.prev_mouth_intensity)
                # SENSITIVITY FIX: Lowered threshold from 15 to 8 for faster detection
                if diff > 8: 
                    if not self.is_session_active:
                        self.is_session_active = True
                        self.session_action_count = 0
                        print("AI DEBUG: Action session started.")
                    
                    self.session_action_count += 1
                    self.session_last_active_time = time.time()
                    
                    # Visual feedback on the monitor
                    cv2.rectangle(frame, (x, mouth_y), (x+w, mouth_y+mouth_h), (0, 255, 255), 2)
                    cv2.putText(frame, "Movement Detected", (x, mouth_y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                    print(f"AI DEBUG: Hand-to-mouth detected. Count: {self.session_action_count}")
            
            self.prev_mouth_intensity = avg_intensity
                    
        # Check if the session has ended (10 seconds of no hand-to-mouth activity for "immediate" feel)
        current_time = time.time()
        if self.is_session_active and (current_time - self.session_last_active_time > 10):
            # Session finished! Now determine what it was
            if self.session_action_count >= 15:
                action_detected = "eating_meal"
                print(f"AI LOGIC: Meal session completed. (Count: {self.session_action_count})")
            elif self.session_action_count >= 1:
                action_detected = "taking_medicine"
                print(f"AI LOGIC: Medicine session completed. (Count: {self.session_action_count})")
            
            # Reset the session
            self.is_session_active = False
            self.session_action_count = 0
            
        return action_detected

    def detect(self, frame):
        frame_resized = cv2.resize(frame, (640, 480))
        fg_mask = self.bg_subtractor.apply(frame_resized)
        
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        motion_detected = False
        patient_location = "Unknown"
        
        for contour in contours:
            if cv2.contourArea(contour) > self.motion_threshold:
                motion_detected = True
                x, y, w, h = cv2.boundingRect(contour)
                cx, cy = (x + w/2) / 640.0, (y + h/2) / 480.0
                patient_location = self.get_room_location(cx, cy)
                
                scale_x, scale_y = frame.shape[1] / 640, frame.shape[0] / 480
                rx, ry, rw, rh = int(x*scale_x), int(y*scale_y), int(w*scale_x), int(h*scale_y)
                cv2.rectangle(frame, (rx, ry), (rx+rw, ry+rh), (0, 255, 0), 2)
                break
                
        current_time = time.time()
        
        if motion_detected:
            self.last_movement_time = current_time
            if self.wandering_start_time is None:
                self.wandering_start_time = current_time
            
            duration = current_time - self.wandering_start_time
            
            # Simple ML classification simulation
            area = cv2.contourArea(contours[0]) if contours else 0
            x, y, w, h = cv2.boundingRect(contours[0]) if contours else (0,0,1,1)
            aspect_ratio = w / float(h)
            intensity = np.mean(fg_mask)
            
            self.current_prediction, self.ml_confidence = self.ml_classifier.predict(
                area, aspect_ratio, duration, intensity
            )
            
            if self.current_prediction == "Wandering" and not self.is_wandering and duration > self.wandering_threshold:
                self.is_wandering = True
                log_activity("wandering", f"Unusual movement pattern detected near {patient_location}.", "warning")
            elif self.current_prediction == "Normal Activity" and duration > 600:
                log_activity("activity", f"Patient active in {patient_location}.", "info")
            
            cv2.putText(frame, f"Activity: {self.current_prediction} in {patient_location}", 
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        else:
            self.wandering_start_time = None
            self.is_wandering = False
            self.current_prediction = "Resting"
            
            if (current_time - self.last_movement_time) > self.absence_threshold:
                if (current_time - self.last_movement_time) % 3600 < 5: 
                    log_activity("leaving_room", "No movement detected for over an hour.", "info")

        return frame, motion_detected
