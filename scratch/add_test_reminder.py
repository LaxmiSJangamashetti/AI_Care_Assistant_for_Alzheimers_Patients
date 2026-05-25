from database.db_helper import get_db_connection
import mysql.connector

try:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE reminders SET reminder_time = '01:40:00', category = 'medicine', title = 'Medicine Time', voice_message = 'It is 1:40 AM, take your medicine.' WHERE title = 'Test Meal Time'")
    conn.commit()
    print('Test reminder updated for 01:40')
except Exception as e:
    print(f'Error: {e}')
finally:
    if 'conn' in locals() and conn.is_connected():
        cursor.close()
        conn.close()
