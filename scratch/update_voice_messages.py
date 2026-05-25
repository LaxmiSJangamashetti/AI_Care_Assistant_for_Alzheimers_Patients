from database.db_helper import get_db_connection
import datetime

try:
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, title, reminder_time, category FROM reminders")
    reminders = cursor.fetchall()
    
    for r in reminders:
        rid = r['id']
        title = r['title']
        cat = r['category']
        rt = r['reminder_time']
        
        # Format time for speech
        if isinstance(rt, datetime.timedelta):
            total_seconds = int(rt.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            rt_obj = datetime.time(hours, minutes)
        else:
            rt_obj = rt
            
        time_str = rt_obj.strftime("%I:%M %p")
        if time_str.startswith('0'): time_str = time_str[1:]
        
        if cat == 'medication' or cat == 'medicine':
            msg = f"Take your medicine, it is {time_str}."
        else:
            msg = f"It is {time_str}, time for your {title.lower()}."
            
        cursor.execute("UPDATE reminders SET voice_message = %s WHERE id = %s", (msg, rid))
        print(f"Updated ID {rid}: {msg}")
        
    conn.commit()
    print("Successfully updated all voice messages.")
except Exception as e:
    print(f"Error: {e}")
finally:
    if 'conn' in locals() and conn.is_connected():
        cursor.close()
        conn.close()
