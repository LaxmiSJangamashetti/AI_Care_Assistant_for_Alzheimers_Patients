from database.db_helper import get_db_connection
try:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM reminders")
    print(cursor.fetchall())
except Exception as e:
    print(e)
finally:
    conn.close()
