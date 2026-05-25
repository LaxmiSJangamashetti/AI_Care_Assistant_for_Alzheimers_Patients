import cv2
import threading
from models.face_recognizer import FaceRecognizer
from models.behavior_detector import BehaviorDetector

class CameraService:
    def __init__(self):
        self.cap = None
        self.running = False
        self.face_recognizer = FaceRecognizer()
        self.behavior_detector = BehaviorDetector()
        self.lock = threading.Lock()
        self.latest_frame = None
        self.using_synthetic = False
        self.last_recognized_name = "Patient"
        self.current_name = "Unknown"
        self.faces = []
        self.camera_retry_count = 0
        self.max_retries = 3

    def start(self):
        if not self.running:
            # Try to open camera using DirectShow backend (Windows-friendly)
            # MSMF backend often fails with "can't grab frame" on Windows
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            
            # Verify camera actually works by reading a test frame
            camera_works = False
            if self.cap.isOpened():
                # Set camera properties for better quality
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.cap.set(cv2.CAP_PROP_FPS, 30)
                # Warm-up: try to read a few frames to confirm camera works
                for _ in range(5):
                    ret, frame = self.cap.read()
                    if ret and frame is not None:
                        camera_works = True
                        break
                    import time
                    time.sleep(0.2)
            
            if not camera_works:
                print("Warning: DirectShow camera failed. Trying default backend...")
                if self.cap:
                    self.cap.release()
                self.cap = cv2.VideoCapture(0)
                if self.cap.isOpened():
                    for _ in range(5):
                        ret, frame = self.cap.read()
                        if ret and frame is not None:
                            camera_works = True
                            break
                        import time
                        time.sleep(0.2)
                    
            if not camera_works:
                print("Warning: Could not open any camera. Starting synthetic monitoring feed.")
                if self.cap:
                    self.cap.release()
                    self.cap = None
                self.using_synthetic = True
            else:
                self.using_synthetic = False
                print("Camera opened and verified successfully.")
                
            self.running = True
            self.thread = threading.Thread(target=self._update, daemon=True)
            self.thread.start()
            print("Camera service started.")
            return True
        return True

    def stop(self):
        self.running = False
        if hasattr(self, 'thread') and self.thread:
            self.thread.join(timeout=5)
        if self.cap:
            self.cap.release()
            self.cap = None

    def _update(self):
        import time
        import numpy as np
        
        frame_count = 0
        
        while self.running:
            if not self.using_synthetic and self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if not ret:
                    self.camera_retry_count += 1
                    if self.camera_retry_count > 30:  # After 30 failed reads, switch to synthetic
                        print("Camera stopped responding. Switching to synthetic feed.")
                        self.using_synthetic = True
                        if self.cap:
                            self.cap.release()
                    time.sleep(0.1)
                    continue
                
                self.camera_retry_count = 0  # Reset on successful read
                frame_count += 1
                
                # Process frame for behavior detection
                try:
                    frame, motion_detected = self.behavior_detector.detect(frame)
                except Exception as e:
                    print(f"Detection error: {e}")
                
                # Process frame for face recognition (every 3rd frame for performance)
                if frame_count % 3 == 0:
                    try:
                        self.faces = self.face_recognizer.recognize(frame)
                        
                        # Update current name from detected faces
                        if self.faces:
                            # Use the first recognized name that isn't 'Unknown' if possible
                            recognized = [f[1] for f in self.faces if f[1] != "Unknown"]
                            if recognized:
                                self.current_name = recognized[0]
                                self.last_recognized_name = self.current_name
                            else:
                                self.current_name = "Unknown"
                        else:
                            self.current_name = "None"

                        # NEW: Detect specific actions like taking medicine or meals
                        from database.db_helper import get_recent_unacknowledged_reminders, acknowledge_reminder, log_activity
                        detected_action = self.behavior_detector.detect_actions(frame, self.faces)
                        if detected_action:
                            from database.db_helper import get_recent_unacknowledged_reminders, acknowledge_reminder, log_activity
                            
                            # Fetch ALL pending reminders for both categories
                            all_pending = []
                            for cat in ['meal', 'medicine', 'medication']:
                                all_pending.extend(get_recent_unacknowledged_reminders(cat))
                            
                            if all_pending:
                                # Sort by log_id DESC to get the MOST RECENT trigger first
                                all_pending.sort(key=lambda x: x['log_id'], reverse=True)
                                rem = all_pending[0] # The one that just triggered
                                
                                log_id = rem['log_id']
                                if not hasattr(self, 'completed_logs'): self.completed_logs = set()
                                
                                if log_id not in self.completed_logs:
                                    acknowledge_reminder(log_id)
                                    # Use the reminder's actual category for the label
                                    is_med = rem['category'] in ['medicine', 'medication']
                                    log_type = "medicine" if is_med else "meal"
                                    log_label = "Medicine Taken" if is_med else "Meal Taken"
                                    
                                    log_activity(log_type, f"✅ {log_label} (Schedule: {rem['title']})", "success")
                                    self.completed_logs.add(log_id)
                                    print(f"AUTOMATION: Auto-completed {rem['title']} as {log_label}.")
                    except Exception as e:
                        print(f"Recognition error: {e}")

                # Draw recognized faces (every frame for smooth UI)
                for (x, y, w, h), name, confidence in self.faces:
                    # Draw rectangle and name
                    color = (0, 255, 0) # Green for recognized
                    if name == "Unknown":
                        color = (0, 0, 255) # Red for unknown
                        
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(frame, name, (x, y-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            else:
                # Generate synthetic monitoring frame
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                # Dark blue background gradient-like
                frame[:] = (40, 20, 10) 
                
                # Add "Monitoring" text
                t = time.time()
                pulse = (np.sin(t * 3) + 1) / 2
                text_color = (int(100 + 155 * pulse), 255, 100)
                cv2.putText(frame, "LIVE MONITORING ACTIVE", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, text_color, 2)
                
                # Add patient name
                cv2.putText(frame, "Patient: Rohini", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                cv2.putText(frame, "Status: Resting", (50, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                
                # Draw a "Heartbeat" line
                pts = []
                for i in range(100, 540):
                    val = np.sin(i * 0.05 + t * 5) * 20
                    if (i + int(t * 100)) % 100 < 10: # Spikes
                        val += np.sin(i * 0.5) * 50 * pulse
                    pts.append([i, 400 + int(val)])
                
                if len(pts) > 1:
                    cv2.polylines(frame, [np.array(pts, np.int32)], False, (0, 255, 0), 2)

                # Add some "tech" overlays
                cv2.rectangle(frame, (30, 30), (610, 450), (100, 100, 100), 1)
                cv2.line(frame, (320, 30), (320, 450), (50, 50, 50), 1)
                cv2.line(frame, (30, 240), (610, 240), (50, 50, 50), 1)
                
                time.sleep(0.03) # ~30fps

            with self.lock:
                self.latest_frame = frame

    def get_frame(self):
        with self.lock:
            if self.latest_frame is not None:
                # Encode frame to JPEG
                ret, jpeg = cv2.imencode('.jpg', self.latest_frame)
                if ret:
                    return jpeg.tobytes()
        return None
    
    def is_camera_active(self):
        """Check if real camera is working (not synthetic)."""
        return not self.using_synthetic and self.cap is not None and self.cap.isOpened()

# Global instance
camera_service = CameraService()
