import time
import threading
import pyttsx3
from plyer import notification
from database.db_helper import get_db_connection, log_reminder_trigger
import datetime

class ReminderService:
    def __init__(self):
        self.running = False
        self.thread = None
        self.engine = None
        self.last_triggered = {} # Track reminder_id -> last_date_triggered

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()
            print("Reminder service started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def speak(self, text):
        if self.engine:
            try:
                self.engine.say(text)
                self.engine.runAndWait()
            except Exception as e:
                print(f"Text-to-speech error: {e}")

    def show_notification(self, title, message):
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="CareCompanion",
                timeout=10
            )
        except Exception as e:
            print(f"Failed to show notification: {e}")

    def _check_reminders(self):
        connection = get_db_connection()
        if not connection:
            return
            
        try:
            cursor = connection.cursor(dictionary=True)
            now = datetime.datetime.now()
            current_time_str = now.strftime("%H:%M")
            today_str = now.strftime("%Y-%m-%d")
            
            # Find reminders due right now
            query = "SELECT * FROM reminders WHERE is_active = TRUE AND TIME_FORMAT(reminder_time, '%H:%i') = %s"
            cursor.execute(query, (current_time_str,))
            reminders = cursor.fetchall()
            
            for reminder in reminders:
                rid = reminder['id']
                # Only trigger once per day per reminder
                if self.last_triggered.get(rid) != today_str:
                    title = reminder['title']
                    desc = reminder.get('description', '')
                    msg = reminder.get('voice_message', f"Time for {title}")
                    
                    print(f"SYSTEM TRIGGERING REMINDER: {title}")
                    
                    # LOG TO DATABASE so the AI can find and complete it
                    log_reminder_trigger(rid)
                    
                    self.show_notification(title, desc)
                    self.speak(msg)
                    
                    self.last_triggered[rid] = today_str
                
        except Exception as e:
            print(f"Error checking reminders: {e}")
        finally:
            cursor.close()
            connection.close()

    def _run(self):
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except ImportError:
            pass
            
        try:
            self.engine = pyttsx3.init()
            voices = self.engine.getProperty('voices')
            if len(voices) > 1:
                self.engine.setProperty('voice', voices[1].id)
            self.engine.setProperty('rate', 150)
        except Exception as e:
            print(f"Failed to initialize pyttsx3: {e}")

        while self.running:
            self._check_reminders()
            time.sleep(10) # Check every 10 seconds

# Global instance
reminder_service = ReminderService()
