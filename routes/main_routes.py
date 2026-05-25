from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from database.db_helper import (
    get_db_connection, get_active_reminders, get_recent_logs,
    get_patient, log_mood, get_today_moods,
    get_exercise_history, log_exercise, log_emergency, log_activity,
    get_family_contacts, get_emergency_contacts, get_family_contact,
    add_family_contact, update_family_contact, delete_family_contact,
    get_game_rewards, log_game_reward,
)
from config import Config
import datetime
import os
from services.notification_service import notification_service
from models.music_recommender import music_recommender

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def home():
    """Patient-friendly home screen with big, clear buttons."""
    patient = get_patient()
    now = datetime.datetime.now()
    hour = now.hour
    
    if hour < 12:
        greeting = "Good Morning"
        greeting_icon = "☀️"
    elif hour < 17:
        greeting = "Good Afternoon"
        greeting_icon = "🌤️"
    else:
        greeting = "Good Evening"
        greeting_icon = "🌙"
    
    # Get upcoming reminders for today
    reminders = get_active_reminders()
    current_time = now.time()
    upcoming = []
    for r in reminders:
        reminder_time = r['reminder_time']
        if isinstance(reminder_time, datetime.timedelta):
            total_seconds = int(reminder_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            reminder_time = datetime.time(hours, minutes)
        if reminder_time >= current_time:
            r['formatted_time'] = reminder_time.strftime('%I:%M %p')
            r['category_info'] = Config.REMINDER_CATEGORIES.get(r.get('category', 'general'), Config.REMINDER_CATEGORIES['general'])
            upcoming.append(r)
    
    today_moods = get_today_moods()
    
    return render_template('home.html', 
                         patient=patient, 
                         greeting=greeting, 
                         greeting_icon=greeting_icon,
                         upcoming_reminders=upcoming[:5],
                         today_moods=today_moods,
                         now=now)

@main_bp.route('/dashboard')
def dashboard():
    """Caregiver dashboard with monitoring data."""
    connection = get_db_connection()
    logs = []
    reminders = []
    patient = get_patient()
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM activity_logs ORDER BY timestamp DESC LIMIT 10")
            logs = cursor.fetchall()
            cursor.execute("SELECT * FROM reminders WHERE is_active = TRUE ORDER BY reminder_time")
            reminders = cursor.fetchall()
        except Exception as e:
            print(f"Error fetching data: {e}")
        finally:
            cursor.close()
            connection.close()
    
    # Format reminder times
    for r in reminders:
        reminder_time = r['reminder_time']
        if isinstance(reminder_time, datetime.timedelta):
            total_seconds = int(reminder_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            reminder_time = datetime.time(hours, minutes)
        r['formatted_time'] = reminder_time.strftime('%I:%M %p')
        r['category_info'] = Config.REMINDER_CATEGORIES.get(r.get('category', 'general'), Config.REMINDER_CATEGORIES['general'])
            
    return render_template('dashboard.html', logs=logs, reminders=reminders, patient=patient)

@main_bp.route('/reminders')
def reminders_page():
    """Patient-friendly reminders page with big buttons."""
    reminders = get_active_reminders()
    now = datetime.datetime.now()
    
    for r in reminders:
        reminder_time = r['reminder_time']
        if isinstance(reminder_time, datetime.timedelta):
            total_seconds = int(reminder_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            reminder_time = datetime.time(hours, minutes)
        r['formatted_time'] = reminder_time.strftime('%I:%M %p')
        r['category_info'] = Config.REMINDER_CATEGORIES.get(r.get('category', 'general'), Config.REMINDER_CATEGORIES['general'])
    
    return render_template('reminders.html', 
                         reminders=reminders, 
                         categories=Config.REMINDER_CATEGORIES,
                         now=now)

@main_bp.route('/add_reminder', methods=['POST'])
def add_reminder():
    reminder_time = request.form.get('reminder_time')
    category = request.form.get('category', 'general')
    title = request.form.get('title', '').strip()
    
    cat_info = Config.REMINDER_CATEGORIES.get(category, Config.REMINDER_CATEGORIES['general'])
    
    # Use category label as title if not provided by user
    if not title:
        label = cat_info.get('label', 'Reminder')
        title = label.split(' ')[1] if ' ' in label else label
        
    description = request.form.get('description', '')
    
    # Format voice message for natural speech (e.g., "It is 9:51 AM, time for meal")
    voice_message = request.form.get('voice_message')
    if not voice_message and reminder_time:
        try:
            # Convert 24h to 12h AM/PM for clearer speech
            t_obj = datetime.datetime.strptime(reminder_time, "%H:%M")
            time_str = t_obj.strftime("%I:%M %p")
            if time_str.startswith('0'): time_str = time_str[1:] # Remove leading zero
            
            if category == 'medicine':
                voice_message = f"It is {time_str}, take your medicine."
            else:
                # Direct format: "1:16 AM, it's meal time"
                voice_message = f"It is {time_str}, {title.lower()}."
        except:
            voice_message = f"It is {reminder_time}, time for {title.lower()}."
    
    if reminder_time:
        connection = get_db_connection()
        if connection:
            try:
                cursor = connection.cursor()
                query = """INSERT INTO reminders (title, description, reminder_time, category, icon, color, voice_message, patient_id) 
                           VALUES (%s, %s, %s, %s, %s, %s, %s, 1)"""
                cursor.execute(query, (title, description, reminder_time, category, cat_info['icon'], cat_info['color'], voice_message))
                connection.commit()
                flash(f"✅ Reminder for '{title}' at {reminder_time} added!", "success")
            except Exception as e:
                flash(f"Error adding reminder: {e}", "danger")
                print(f"DEBUG: Error adding reminder: {e}")
            finally:
                cursor.close()
                connection.close()
        else:
            flash("Database connection error.", "danger")
    else:
        flash("Please select a time.", "danger")
        
    # Redirect based on where the request came from
    referrer = request.referrer
    if referrer and 'dashboard' in referrer:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('main.reminders_page'))

@main_bp.route('/delete_reminder/<int:reminder_id>')
def delete_reminder(reminder_id):
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            cursor.execute("DELETE FROM reminders WHERE id = %s", (reminder_id,))
            connection.commit()
            flash("Reminder deleted.", "success")
        except Exception as e:
            flash(f"Error deleting reminder: {e}", "danger")
        finally:
            cursor.close()
            connection.close()
    
    referrer = request.referrer
    if referrer and 'dashboard' in referrer:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('main.reminders_page'))

@main_bp.route('/edit_reminder/<int:reminder_id>', methods=['POST'])
def edit_reminder(reminder_id):
    new_time = request.form.get('reminder_time')
    if new_time:
        connection = get_db_connection()
        if connection:
            try:
                cursor = connection.cursor()
                # Get current title and category to rebuild voice message
                cursor.execute("SELECT title, category FROM reminders WHERE id = %s", (reminder_id,))
                row = cursor.fetchone()
                if row:
                    title = row[0]
                    category = row[1]
                    
                    try:
                        # Convert 24h to 12h AM/PM for clearer speech
                        t_obj = datetime.datetime.strptime(new_time, "%H:%M")
                        time_str = t_obj.strftime("%I:%M %p")
                        if time_str.startswith('0'): time_str = time_str[1:]
                        
                        if category == 'medicine' or category == 'medication':
                            new_voice = f"It is {time_str}, take your medicine."
                        else:
                            new_voice = f"It is {time_str}, {title.lower()}."
                    except:
                        new_voice = f"It is {new_time}, {title.lower()}."

                    query = "UPDATE reminders SET reminder_time = %s, voice_message = %s WHERE id = %s"
                    cursor.execute(query, (new_time, new_voice, reminder_id))
                    connection.commit()
                    flash(f"🕒 Updated to {time_str} successfully!", "success")
            except Exception as e:
                flash(f"Error updating time: {e}", "danger")
            finally:
                cursor.close()
                connection.close()
    return redirect(url_for('main.reminders_page'))



@main_bp.route('/emergency')
def emergency_page():
    """Emergency SOS page - big button for calling help."""
    patient = get_patient()
    emergency_contacts = get_emergency_contacts()
    return render_template('emergency.html', patient=patient,
                           emergency_contacts=emergency_contacts)

@main_bp.route('/trigger_emergency', methods=['POST'])
def trigger_emergency():
    event_type = request.form.get('event_type', 'sos')
    description = request.form.get('description', 'Emergency SOS triggered by patient')
    
    event_id = log_emergency(event_type, description)
    log_activity('emergency', f'SOS Alert: {description}', 'critical')
    
    # Send actual notifications to family
    notification_service.send_emergency_alert(event_type, description)
    
    flash("🆘 Emergency alert sent! Help is on the way.", "danger")
    return redirect(url_for('main.emergency_page'))

@main_bp.route('/alerts')
def alerts_page():
    """Alerts and activity history page."""
    logs = get_recent_logs(limit=50)
    
    # Get emergency events
    connection = get_db_connection()
    emergencies = []
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM emergency_events ORDER BY created_at DESC LIMIT 20")
            emergencies = cursor.fetchall()
        except Exception as e:
            print(f"Error: {e}")
        finally:
            cursor.close()
            connection.close()
    
    return render_template('alerts.html', logs=logs, emergencies=emergencies)

@main_bp.route('/mood', methods=['POST'])
def log_mood_route():
    mood = request.form.get('mood')
    notes = request.form.get('notes', '')
    if mood:
        log_mood(mood, notes)
        flash(f"Mood logged: {mood}", "success")
        # Redirect to music page after logging mood to show mood-based songs
        return redirect(url_for('main.music_page', mood=mood))
    return redirect(url_for('main.home'))

@main_bp.route('/music')
def music_page():
    """Music page with mood-based suggestions."""
    mood = request.args.get('mood')
    if not mood:
        # Get latest mood from DB
        today_moods = get_today_moods()
        mood = today_moods[0]['mood'] if today_moods else 'calm'
    
    # Get ML-based recommendations
    suggestions = music_recommender.recommend(mood)
    
    return render_template('music.html', mood=mood, suggestions=suggestions)

@main_bp.route('/exercises')
def exercises_page():
    """Cognitive exercises page."""
    history = get_exercise_history()
    return render_template('exercises.html', history=history)

@main_bp.route('/log_exercise', methods=['POST'])
def log_exercise_route():
    data = request.get_json()
    if data:
        log_exercise(
            data.get('exercise_type', 'memory'),
            data.get('score', 0),
            data.get('max_score', 100),
            data.get('duration', 0)
        )
        return jsonify({'status': 'success'})
    return jsonify({'status': 'error'}), 400

@main_bp.route('/patient_profile')
def patient_profile():
    """Patient profile page."""
    patient = get_patient()
    recent_moods = get_today_moods()
    exercises = get_exercise_history(limit=5)
    rewards = get_game_rewards()
    family = get_family_contacts()
    return render_template('patient_profile.html', patient=patient,
                           moods=recent_moods, exercises=exercises,
                           rewards=rewards, family=family)

@main_bp.route('/update_patient', methods=['POST'])
def update_patient():
    name = request.form.get('name')
    age = request.form.get('age')
    emergency_name = request.form.get('emergency_contact_name')
    emergency_phone = request.form.get('emergency_contact_phone')
    
    connection = get_db_connection()
    if connection:
        try:
            cursor = connection.cursor()
            query = """UPDATE patients SET name=%s, age=%s, emergency_contact_name=%s, emergency_contact_phone=%s WHERE id=1"""
            cursor.execute(query, (name, age, emergency_name, emergency_phone))
            connection.commit()
            flash("✅ Profile updated!", "success")
        except Exception as e:
            flash(f"Error: {e}", "danger")
        finally:
            cursor.close()
            connection.close()
    
    return redirect(url_for('main.patient_profile'))

# API endpoints for AJAX requests
@main_bp.route('/api/reminders')
def api_reminders():
    """Get reminders as JSON for the frontend."""
    reminders = get_active_reminders()
    now = datetime.datetime.now()
    result = []
    for r in reminders:
        reminder_time = r['reminder_time']
        if isinstance(reminder_time, datetime.timedelta):
            total_seconds = int(reminder_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            reminder_time = datetime.time(hours, minutes)
        
        result.append({
            'id': r['id'],
            'title': r['title'],
            'description': r.get('description', ''),
            'time': reminder_time.strftime('%H:%M'),
            'formatted_time': reminder_time.strftime('%I:%M %p'),
            'category': r.get('category', 'general'),
            'voice_message': r.get('voice_message', ''),
            'icon': r.get('icon', 'fa-bell'),
            'color': r.get('color', '#3b82f6'),
        })
    
    return jsonify(result)

@main_bp.route('/api/check_reminders')
def api_check_reminders():
    """Check if any reminders match the current time - called by frontend polling."""
    reminders = get_active_reminders()
    now = datetime.datetime.now()
    current_time_str = now.strftime('%H:%M')
    current_day = now.strftime('%a').lower()
    
    triggered = []
    for r in reminders:
        reminder_time = r['reminder_time']
        if isinstance(reminder_time, datetime.timedelta):
            total_seconds = int(reminder_time.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            reminder_time_str = f"{hours:02d}:{minutes:02d}"
        else:
            reminder_time_str = reminder_time.strftime('%H:%M')
        
        if reminder_time_str == current_time_str:
            days = r.get('days_of_week', 'mon,tue,wed,thu,fri,sat,sun')
            if days and current_day in days:
                cat_info = Config.REMINDER_CATEGORIES.get(r.get('category', 'general'), Config.REMINDER_CATEGORIES['general'])
                triggered.append({
                    'id': r['id'],
                    'title': r['title'],
                    'description': r.get('description', ''),
                    'voice_message': r.get('voice_message', r['title']),
                    'category': r.get('category', 'general'),
                    'category_label': cat_info['label'],
                    'color': r.get('color', '#3b82f6'),
                    'icon': r.get('icon', 'fa-bell'),
                })
    
    return jsonify(triggered)

@main_bp.route('/api/activity_summary')
def api_activity_summary():
    """Get activity summary for the dashboard charts."""
    connection = get_db_connection()
    summary = {'total': 0, 'warnings': 0, 'critical': 0, 'info': 0}
    if connection:
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT severity, COUNT(*) as count 
                FROM activity_logs 
                WHERE DATE(timestamp) = CURDATE() 
                GROUP BY severity
            """)
            for row in cursor.fetchall():
                summary[row['severity']] = row['count']
                summary['total'] += row['count']
        except Exception as e:
            print(f"Error: {e}")
        finally:
            cursor.close()
            connection.close()
    
    return jsonify(summary)


# =====================================================================
# Family contacts
# =====================================================================

FAMILY_DIR_NAME = 'family'


def _family_upload_dir():
    """Directory for family contact photos. Created lazily."""
    path = os.path.join(Config.MEMORY_DIR, FAMILY_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def _save_family_photo(file_storage):
    """Save an uploaded photo and return its static-relative path, or None."""
    if not file_storage or not file_storage.filename:
        return None
    safe_name = file_storage.filename.replace('\\', '_').replace('/', '_')
    filename = f"{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{safe_name}"
    save_path = os.path.join(_family_upload_dir(), filename)
    file_storage.save(save_path)
    return f"uploads/memory/{FAMILY_DIR_NAME}/{filename}"


@main_bp.route('/family')
def family_page():
    """Family Contacts page - multiple loved ones with phone numbers."""
    contacts = get_family_contacts()
    return render_template('family.html', contacts=contacts)


@main_bp.route('/add_family', methods=['POST'])
def add_family():
    name = (request.form.get('name') or '').strip()
    relationship = (request.form.get('relationship') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    notes = (request.form.get('notes') or '').strip()
    is_emergency = bool(request.form.get('is_emergency'))

    if not name:
        flash("Please enter a name.", "danger")
        return redirect(url_for('main.family_page'))

    photo_path = _save_family_photo(request.files.get('photo'))

    new_id = add_family_contact(
        name=name, relationship=relationship, phone=phone, email=email,
        photo_path=photo_path, notes=notes, is_emergency=is_emergency,
    )
    if new_id:
        log_activity('family', f"Added family contact: {name}", 'info')
        flash(f"Saved {name} to your family contacts.", "success")
    else:
        flash("Could not save the contact. Please try again.", "danger")
    return redirect(url_for('main.family_page'))


@main_bp.route('/update_family/<int:contact_id>', methods=['POST'])
def update_family(contact_id):
    name = (request.form.get('name') or '').strip()
    relationship = (request.form.get('relationship') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    notes = (request.form.get('notes') or '').strip()
    is_emergency = bool(request.form.get('is_emergency'))
    if not name:
        flash("Please enter a name.", "danger")
        return redirect(url_for('main.family_page'))

    photo_path = _save_family_photo(request.files.get('photo'))
    update_family_contact(contact_id, name=name, relationship=relationship,
                          phone=phone, email=email, photo_path=photo_path,
                          notes=notes, is_emergency=is_emergency)
    flash(f"Updated {name}.", "success")
    return redirect(url_for('main.family_page'))


@main_bp.route('/delete_family/<int:contact_id>')
def delete_family(contact_id):
    photo_path = delete_family_contact(contact_id)
    if photo_path:
        full_path = os.path.join(Config.BASE_DIR, 'static', photo_path)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except OSError:
                pass
    flash("Contact removed.", "success")
    return redirect(url_for('main.family_page'))


@main_bp.route('/api/family_contacts')
def api_family_contacts():
    """JSON list of family contacts (used by Picture Memory game)."""
    contacts = get_family_contacts()
    result = []
    for c in contacts:
        result.append({
            'id': c['id'],
            'name': c['name'],
            'relationship': c.get('relationship') or '',
            'phone': c.get('phone') or '',
            'photo': url_for('static', filename=c['photo_path']) if c.get('photo_path') else None,
            'is_emergency': bool(c.get('is_emergency')),
        })
    return jsonify(result)


# =====================================================================
# Game rewards (stars / streaks / badges)
# =====================================================================

@main_bp.route('/api/game_rewards')
def api_game_rewards():
    rewards = get_game_rewards()
    return jsonify({
        'stars': int(rewards.get('stars') or 0),
        'streak_days': int(rewards.get('streak_days') or 0),
        'badges': rewards.get('badges_list', []),
    })


@main_bp.route('/api/log_game_reward', methods=['POST'])
def api_log_game_reward():
    data = request.get_json(silent=True) or {}
    stars = int(data.get('stars', 1) or 0)
    badge = data.get('badge')
    rewards = log_game_reward(stars_earned=stars, badge=badge)
    return jsonify({
        'stars': int(rewards.get('stars') or 0),
        'streak_days': int(rewards.get('streak_days') or 0),
        'badges': rewards.get('badges_list', []),
    })
