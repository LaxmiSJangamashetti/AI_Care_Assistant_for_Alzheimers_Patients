CREATE DATABASE IF NOT EXISTS alzheimer_care;
USE alzheimer_care;

-- Patients table with extended profile information
CREATE TABLE IF NOT EXISTS patients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    age INT,
    stage VARCHAR(50) DEFAULT 'moderate',
    emergency_contact_name VARCHAR(100),
    emergency_contact_phone VARCHAR(20),
    photo_path VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

ALTER TABLE patients ADD COLUMN age INT;
ALTER TABLE patients ADD COLUMN stage VARCHAR(50) DEFAULT 'moderate';
ALTER TABLE patients ADD COLUMN emergency_contact_name VARCHAR(100);
ALTER TABLE patients ADD COLUMN emergency_contact_phone VARCHAR(20);
ALTER TABLE patients ADD COLUMN photo_path VARCHAR(255);

-- Caregivers table
CREATE TABLE IF NOT EXISTS caregivers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    password_hash VARCHAR(255),
    patient_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL
);

-- Reminders with recurrence support and categories
CREATE TABLE IF NOT EXISTS reminders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    reminder_time TIME NOT NULL,
    category VARCHAR(50) DEFAULT 'general',
    icon VARCHAR(50) DEFAULT 'bell',
    color VARCHAR(20) DEFAULT '#3b82f6',
    is_active BOOLEAN DEFAULT TRUE,
    is_recurring BOOLEAN DEFAULT TRUE,
    days_of_week VARCHAR(50) DEFAULT 'mon,tue,wed,thu,fri,sat,sun',
    voice_message TEXT,
    patient_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

ALTER TABLE reminders ADD COLUMN category VARCHAR(50) DEFAULT 'general';
ALTER TABLE reminders ADD COLUMN icon VARCHAR(50) DEFAULT 'bell';
ALTER TABLE reminders ADD COLUMN color VARCHAR(20) DEFAULT '#3b82f6';
ALTER TABLE reminders ADD COLUMN is_active BOOLEAN DEFAULT TRUE;
ALTER TABLE reminders ADD COLUMN is_recurring BOOLEAN DEFAULT TRUE;
ALTER TABLE reminders ADD COLUMN days_of_week VARCHAR(50) DEFAULT 'mon,tue,wed,thu,fri,sat,sun';
ALTER TABLE reminders ADD COLUMN voice_message TEXT;
ALTER TABLE reminders ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE activity_logs ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE memory_items ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE emergency_events ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE cognitive_exercises ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE mood_logs ADD COLUMN patient_id INT DEFAULT 1;
ALTER TABLE family_contacts ADD COLUMN patient_id INT DEFAULT 1;

-- Reminder logs to track which reminders were triggered and acknowledged
CREATE TABLE IF NOT EXISTS reminder_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reminder_id INT,
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    acknowledged BOOLEAN DEFAULT FALSE,
    acknowledged_at TIMESTAMP NULL,
    FOREIGN KEY (reminder_id) REFERENCES reminders(id) ON DELETE CASCADE
);

-- Memory support - photos and notes
CREATE TABLE IF NOT EXISTS memory_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_type VARCHAR(50) NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    file_path VARCHAR(255),
    relationship VARCHAR(100),
    patient_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

-- Activity logs with enhanced tracking
CREATE TABLE IF NOT EXISTS activity_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    activity_type VARCHAR(100) NOT NULL,
    description TEXT,
    severity VARCHAR(50) DEFAULT 'info',
    patient_id INT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL
);

-- Emergency events
CREATE TABLE IF NOT EXISTS emergency_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    description TEXT,
    location VARCHAR(255),
    resolved BOOLEAN DEFAULT FALSE,
    patient_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP NULL,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE SET NULL
);

-- Cognitive exercises tracking
CREATE TABLE IF NOT EXISTS cognitive_exercises (
    id INT AUTO_INCREMENT PRIMARY KEY,
    exercise_type VARCHAR(100) NOT NULL,
    score INT DEFAULT 0,
    max_score INT DEFAULT 100,
    duration_seconds INT,
    patient_id INT,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

-- Daily mood tracking
CREATE TABLE IF NOT EXISTS mood_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    mood VARCHAR(50) NOT NULL,
    notes TEXT,
    patient_id INT,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

-- Family contacts - multiple loved ones with phone numbers and photos
CREATE TABLE IF NOT EXISTS family_contacts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    relationship VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(100),
    photo_path VARCHAR(255),
    notes TEXT,
    is_emergency BOOLEAN DEFAULT FALSE,
    sort_order INT DEFAULT 0,
    patient_id INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

-- Game rewards - stars, streaks, badges for gamified brain games
CREATE TABLE IF NOT EXISTS game_rewards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT DEFAULT 1,
    stars INT DEFAULT 0,
    streak_days INT DEFAULT 0,
    last_played DATE,
    badges VARCHAR(255) DEFAULT '',
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
);

-- Add phone column to memory_items (handled gracefully if it already exists)
ALTER TABLE memory_items ADD COLUMN phone VARCHAR(20);

-- Insert default patient if none exists
INSERT INTO patients (id, name, age, stage, emergency_contact_name, emergency_contact_phone) 
SELECT 1, 'Rohini', 70, 'moderate', 'Caregiver', '911'
WHERE NOT EXISTS (SELECT 1 FROM patients WHERE id = 1);

-- Initialize a rewards row for the default patient
INSERT INTO game_rewards (patient_id, stars, streak_days, badges)
SELECT 1, 0, 0, ''
WHERE NOT EXISTS (SELECT 1 FROM game_rewards WHERE patient_id = 1);
