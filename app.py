from flask import Flask
from config import Config
from routes.main_routes import main_bp
from routes.video_routes import video_bp
from database.db_helper import init_db
import os

app = Flask(__name__)
app.config.from_object(Config)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Ensure upload directories exist
os.makedirs(Config.UPLOAD_DIR, exist_ok=True)
os.makedirs(Config.MEMORY_DIR, exist_ok=True)

# Register Blueprints
app.register_blueprint(main_bp)
app.register_blueprint(video_bp)

if __name__ == '__main__':
    # Initialize the database schema
    init_db()
    
    # Try to start background services (optional - won't crash if unavailable)
    try:
        from services.reminder_service import reminder_service
        reminder_service.start()
    except Exception as e:
        print(f"Reminder service not available: {e}")
    
    try:
        from services.camera_service import camera_service
        camera_started = camera_service.start()
        if not camera_started:
            print("Warning: Camera service failed to start.")
    except Exception as e:
        print(f"Camera service not available: {e}")

    try:
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
    finally:
        try:
            reminder_service.stop()
        except:
            pass
        try:
            camera_service.stop()
        except:
            pass
