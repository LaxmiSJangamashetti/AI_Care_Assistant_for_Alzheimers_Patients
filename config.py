import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'you-will-never-guess'
    
    # MySQL Database Configuration
    # Make sure to update the password if your root user has one!
    DB_HOST = 'localhost'
    DB_USER = 'root'
    DB_PASSWORD = 'Laxmi@129' # Add your MySQL password here
    DB_NAME = 'alzheimer_care'

    # Paths for data and models
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    MODELS_DIR = os.path.join(BASE_DIR, 'models')
    UPLOAD_DIR = os.path.join(BASE_DIR, 'static', 'uploads')
    MEMORY_DIR = os.path.join(UPLOAD_DIR, 'memory')
    
    # Ensure directories exist
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(MEMORY_DIR, exist_ok=True)
    
    # Reminder categories with their icons and colors
    REMINDER_CATEGORIES = {
        'medicine': {'icon': 'fa-pills', 'color': '#ef4444', 'label': '💊 Medicine'},
        'meal': {'icon': 'fa-utensils', 'color': '#f59e0b', 'label': '🍽️ Meal'},
        'exercise': {'icon': 'fa-person-walking', 'color': '#10b981', 'label': '🚶 Exercise'},
        'appointment': {'icon': 'fa-calendar-check', 'color': '#8b5cf6', 'label': '📅 Appointment'},
        'hydration': {'icon': 'fa-glass-water', 'color': '#06b6d4', 'label': '💧 Drink Water'},
        'sleep': {'icon': 'fa-bed', 'color': '#6366f1', 'label': '😴 Sleep'},
        'general': {'icon': 'fa-bell', 'color': '#3b82f6', 'label': '🔔 General'},
    }
