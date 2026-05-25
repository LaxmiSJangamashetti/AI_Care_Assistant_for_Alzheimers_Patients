import mysql.connector
from mysql.connector import Error
from config import Config
import os

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error connecting to MySQL Database: {e}")
    return None

def init_db():
    try:
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD
        )
        cursor = connection.cursor()
        
        # Read the schema file and execute it
        schema_path = os.path.join(Config.BASE_DIR, 'database', 'schema.sql')
        with open(schema_path, 'r') as f:
            sql_script = f.read()
            
        # Execute each statement
        # Ignored error codes:
        #   1060 - duplicate column (re-running ALTER TABLE on existing column)
        #   1061 - duplicate key
        #   1062 - duplicate entry (re-running INSERT seed data)
        IGNORED_ERRNOS = {1060, 1061, 1062}
        for statement in sql_script.split(';'):
            if statement.strip():
                try:
                    cursor.execute(statement)
                except Error as e:
                    if e.errno not in IGNORED_ERRNOS:
                        print(f"SQL Warning: {e}")
                
        connection.commit()
        print("Database initialized successfully.")
    except Error as e:
        print(f"Error initializing database: {e}")
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()

def log_activity(activity_type, description, severity='info', patient_id=1):
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO activity_logs (activity_type, description, severity, patient_id) VALUES (%s, %s, %s, %s)"
            cursor.execute(query, (activity_type, description, severity, patient_id))
            connection.commit()
        except Error as e:
            print(f"Failed to log activity: {e}")
        finally:
            cursor.close()
            connection.close()

def get_active_reminders(patient_id=1):
    """Fetch all active reminders for a patient."""
    connection = get_db_connection()
    reminders = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM reminders WHERE is_active = TRUE AND (patient_id = %s OR patient_id IS NULL) ORDER BY reminder_time"
            cursor.execute(query, (patient_id,))
            reminders = cursor.fetchall()
        except Error as e:
            print(f"Error fetching reminders: {e}")
        finally:
            cursor.close()
            connection.close()
    return reminders

def get_recent_logs(limit=20, patient_id=1):
    """Fetch recent activity logs."""
    connection = get_db_connection()
    logs = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM activity_logs WHERE patient_id = %s OR patient_id IS NULL ORDER BY timestamp DESC LIMIT %s"
            cursor.execute(query, (patient_id, limit))
            logs = cursor.fetchall()
        except Error as e:
            print(f"Error fetching logs: {e}")
        finally:
            cursor.close()
            connection.close()
    return logs

def get_memory_items(patient_id=1):
    """Fetch all memory items for a patient."""
    connection = get_db_connection()
    items = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM memory_items WHERE patient_id = %s ORDER BY created_at DESC"
            cursor.execute(query, (patient_id,))
            items = cursor.fetchall()
        except Error as e:
            print(f"Error fetching memory items: {e}")
        finally:
            cursor.close()
            connection.close()
    return items

def get_patient(patient_id=1):
    """Fetch patient details."""
    connection = get_db_connection()
    patient = None
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM patients WHERE id = %s", (patient_id,))
            patient = cursor.fetchone()
        except Error as e:
            print(f"Error fetching patient: {e}")
        finally:
            cursor.close()
            connection.close()
    return patient

def log_reminder_trigger(reminder_id):
    """Log when a reminder is triggered."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO reminder_logs (reminder_id) VALUES (%s)"
            cursor.execute(query, (reminder_id,))
            connection.commit()
            return cursor.lastrowid
        except Error as e:
            print(f"Failed to log reminder trigger: {e}")
        finally:
            cursor.close()
            connection.close()
    return None

def acknowledge_reminder(log_id):
    """Mark a reminder as acknowledged."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "UPDATE reminder_logs SET acknowledged = TRUE, acknowledged_at = NOW() WHERE id = %s"
            cursor.execute(query, (log_id,))
            connection.commit()
        except Error as e:
            print(f"Failed to acknowledge reminder: {e}")
        finally:
            cursor.close()
            connection.close()

def get_recent_unacknowledged_reminders(category, patient_id=1, minutes_window=30):
    """Fetch unacknowledged reminders of a specific category within a time window."""
    connection = get_db_connection()
    reminders = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            # Find reminders where a log exists in the last X minutes but hasn't been acknowledged
            query = """
                SELECT rl.id as log_id, r.title, r.category 
                FROM reminder_logs rl
                JOIN reminders r ON rl.reminder_id = r.id
                WHERE r.category = %s 
                AND rl.acknowledged = FALSE
                AND rl.triggered_at >= NOW() - INTERVAL %s MINUTE
                AND r.patient_id = %s
            """
            cursor.execute(query, (category, minutes_window, patient_id))
            reminders = cursor.fetchall()
        except Error as e:
            print(f"Error fetching unacknowledged reminders: {e}")
        finally:
            cursor.close()
            connection.close()
    return reminders

def log_emergency(event_type, description, patient_id=1):
    """Log an emergency event."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO emergency_events (event_type, description, patient_id) VALUES (%s, %s, %s)"
            cursor.execute(query, (event_type, description, patient_id))
            connection.commit()
            return cursor.lastrowid
        except Error as e:
            print(f"Failed to log emergency: {e}")
        finally:
            cursor.close()
            connection.close()
    return None

def log_mood(mood, notes='', patient_id=1):
    """Log patient mood."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO mood_logs (mood, notes, patient_id) VALUES (%s, %s, %s)"
            cursor.execute(query, (mood, notes, patient_id))
            connection.commit()
        except Error as e:
            print(f"Failed to log mood: {e}")
        finally:
            cursor.close()
            connection.close()

def log_exercise(exercise_type, score, max_score, duration, patient_id=1):
    """Log a cognitive exercise result."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = "INSERT INTO cognitive_exercises (exercise_type, score, max_score, duration_seconds, patient_id) VALUES (%s, %s, %s, %s, %s)"
            cursor.execute(query, (exercise_type, score, max_score, duration, patient_id))
            connection.commit()
        except Error as e:
            print(f"Failed to log exercise: {e}")
        finally:
            cursor.close()
            connection.close()

def get_today_moods(patient_id=1):
    """Get today's mood entries."""
    connection = get_db_connection()
    moods = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM mood_logs WHERE patient_id = %s AND DATE(logged_at) = CURDATE() ORDER BY logged_at DESC"
            cursor.execute(query, (patient_id,))
            moods = cursor.fetchall()
        except Error as e:
            print(f"Error fetching moods: {e}")
        finally:
            cursor.close()
            connection.close()
    return moods

def get_exercise_history(patient_id=1, limit=10):
    """Get recent exercise results."""
    connection = get_db_connection()
    exercises = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT * FROM cognitive_exercises WHERE patient_id = %s ORDER BY completed_at DESC LIMIT %s"
            cursor.execute(query, (patient_id, limit))
            exercises = cursor.fetchall()
        except Error as e:
            print(f"Error fetching exercises: {e}")
        finally:
            cursor.close()
            connection.close()
    return exercises


# =====================================================================
# Family contacts
# =====================================================================

def get_family_contacts(patient_id=1):
    """Fetch all family contacts for a patient (emergency contacts first)."""
    connection = get_db_connection()
    contacts = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = ("SELECT * FROM family_contacts WHERE patient_id = %s "
                     "ORDER BY is_emergency DESC, sort_order ASC, name ASC")
            cursor.execute(query, (patient_id,))
            contacts = cursor.fetchall()
        except Error as e:
            print(f"Error fetching family contacts: {e}")
        finally:
            cursor.close()
            connection.close()
    return contacts


def get_emergency_contacts(patient_id=1):
    """Fetch only the contacts marked as emergency."""
    connection = get_db_connection()
    contacts = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            query = ("SELECT * FROM family_contacts "
                     "WHERE patient_id = %s AND is_emergency = TRUE "
                     "ORDER BY sort_order ASC, name ASC")
            cursor.execute(query, (patient_id,))
            contacts = cursor.fetchall()
        except Error as e:
            print(f"Error fetching emergency contacts: {e}")
        finally:
            cursor.close()
            connection.close()
    return contacts


def get_family_contact(contact_id, patient_id=1):
    """Fetch a single family contact."""
    connection = get_db_connection()
    contact = None
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM family_contacts WHERE id = %s AND patient_id = %s",
                (contact_id, patient_id),
            )
            contact = cursor.fetchone()
        except Error as e:
            print(f"Error fetching family contact: {e}")
        finally:
            cursor.close()
            connection.close()
    return contact


def add_family_contact(name, relationship='', phone='', email='', photo_path=None,
                       notes='', is_emergency=False, patient_id=1):
    """Insert a new family contact and return its id."""
    connection = get_db_connection()
    new_id = None
    if connection:
        try:
            cursor = connection.cursor()
            query = ("INSERT INTO family_contacts "
                     "(name, relationship, phone, email, photo_path, notes, "
                     " is_emergency, patient_id) "
                     "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)")
            cursor.execute(query, (name, relationship, phone, email, photo_path,
                                   notes, bool(is_emergency), patient_id))
            connection.commit()
            new_id = cursor.lastrowid
        except Error as e:
            print(f"Failed to add family contact: {e}")
        finally:
            cursor.close()
            connection.close()
    return new_id


def update_family_contact(contact_id, name, relationship='', phone='', email='',
                          photo_path=None, notes='', is_emergency=False, patient_id=1):
    """Update an existing family contact. Photo path is updated only when provided."""
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            if photo_path:
                query = ("UPDATE family_contacts SET name=%s, relationship=%s, "
                         "phone=%s, email=%s, photo_path=%s, notes=%s, is_emergency=%s "
                         "WHERE id=%s AND patient_id=%s")
                cursor.execute(query, (name, relationship, phone, email, photo_path,
                                       notes, bool(is_emergency), contact_id, patient_id))
            else:
                query = ("UPDATE family_contacts SET name=%s, relationship=%s, "
                         "phone=%s, email=%s, notes=%s, is_emergency=%s "
                         "WHERE id=%s AND patient_id=%s")
                cursor.execute(query, (name, relationship, phone, email, notes,
                                       bool(is_emergency), contact_id, patient_id))
            connection.commit()
        except Error as e:
            print(f"Failed to update family contact: {e}")
        finally:
            cursor.close()
            connection.close()


def delete_family_contact(contact_id, patient_id=1):
    """Delete a family contact and return its photo_path so the caller can clean up."""
    connection = get_db_connection()
    photo_path = None
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT photo_path FROM family_contacts WHERE id = %s AND patient_id = %s",
                (contact_id, patient_id),
            )
            row = cursor.fetchone()
            if row:
                photo_path = row.get('photo_path')
            cursor.close()
            cursor = connection.cursor()
            cursor.execute(
                "DELETE FROM family_contacts WHERE id = %s AND patient_id = %s",
                (contact_id, patient_id),
            )
            connection.commit()
        except Error as e:
            print(f"Failed to delete family contact: {e}")
        finally:
            cursor.close()
            connection.close()
    return photo_path


# =====================================================================
# Game rewards (stars, streaks, badges)
# =====================================================================

def get_game_rewards(patient_id=1):
    """Get the current rewards row, creating it if missing."""
    connection = get_db_connection()
    rewards = {'stars': 0, 'streak_days': 0, 'last_played': None, 'badges': ''}
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM game_rewards WHERE patient_id = %s", (patient_id,))
            row = cursor.fetchone()
            if row:
                rewards.update(row)
            else:
                cursor.execute(
                    "INSERT INTO game_rewards (patient_id, stars, streak_days, badges) "
                    "VALUES (%s, 0, 0, '')",
                    (patient_id,),
                )
                connection.commit()
                cursor.execute("SELECT * FROM game_rewards WHERE patient_id = %s", (patient_id,))
                row = cursor.fetchone()
                if row:
                    rewards.update(row)
        except Error as e:
            print(f"Error fetching game rewards: {e}")
        finally:
            cursor.close()
            connection.close()
    # Normalize badges to a list for the caller
    badges_str = rewards.get('badges') or ''
    rewards['badges_list'] = [b for b in badges_str.split(',') if b]
    return rewards


def log_game_reward(stars_earned=1, badge=None, patient_id=1):
    """Add stars, update the daily streak and optionally award a badge.
    Returns the updated rewards dict."""
    import datetime as _dt
    connection = get_db_connection()
    if not connection:
        return get_game_rewards(patient_id)

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM game_rewards WHERE patient_id = %s", (patient_id,))
        row = cursor.fetchone()

        today = _dt.date.today()
        if not row:
            stars = max(0, int(stars_earned))
            streak = 1
            badges_str = badge or ''
        else:
            stars = int(row.get('stars') or 0) + max(0, int(stars_earned))
            last_played = row.get('last_played')
            current_streak = int(row.get('streak_days') or 0)
            if last_played == today:
                streak = max(current_streak, 1)
            elif last_played and (today - last_played).days == 1:
                streak = current_streak + 1
            else:
                streak = 1
            existing = [b for b in (row.get('badges') or '').split(',') if b]
            if badge and badge not in existing:
                existing.append(badge)
            badges_str = ','.join(existing)

        # Auto-award milestone badges
        auto_badges = []
        if stars >= 1:
            auto_badges.append('first_game')
        if streak >= 7:
            auto_badges.append('week_streak')
        if stars >= 100:
            auto_badges.append('hundred_stars')
        if streak >= 30:
            auto_badges.append('month_streak')
        existing_set = set(b for b in badges_str.split(',') if b)
        for b in auto_badges:
            existing_set.add(b)
        badges_str = ','.join(sorted(existing_set))

        cursor.close()
        cursor = connection.cursor()
        if not row:
            cursor.execute(
                "INSERT INTO game_rewards (patient_id, stars, streak_days, last_played, badges) "
                "VALUES (%s, %s, %s, %s, %s)",
                (patient_id, stars, streak, today, badges_str),
            )
        else:
            cursor.execute(
                "UPDATE game_rewards SET stars=%s, streak_days=%s, last_played=%s, "
                "badges=%s WHERE patient_id=%s",
                (stars, streak, today, badges_str, patient_id),
            )
        connection.commit()
    except Error as e:
        print(f"Failed to log game reward: {e}")
    finally:
        cursor.close()
        connection.close()

    return get_game_rewards(patient_id)
