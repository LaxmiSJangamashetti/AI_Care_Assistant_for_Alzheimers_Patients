from flask import Blueprint, Response
from services.camera_service import camera_service

video_bp = Blueprint('video', __name__)

def generate_frames():
    while True:
        frame = camera_service.get_frame()
        if frame is not None:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
        else:
            # Sleep briefly to avoid busy loop if camera isn't ready
            import time
            time.sleep(0.1)

@video_bp.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@video_bp.route('/camera_status')
def camera_status():
    return {
        "current_name": camera_service.current_name,
        "last_recognized": camera_service.last_recognized_name,
        "is_active": camera_service.is_camera_active(),
        "using_synthetic": camera_service.using_synthetic
    }
