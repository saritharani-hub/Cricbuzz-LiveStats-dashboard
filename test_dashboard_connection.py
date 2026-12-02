
from db_connection import get_connection

try:
    connection = get_connection()

    if connection.is_connected():
        print("MySQL connection successful!")

        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM matches")
        result = cursor.fetchone()

        print("Total matches:", result[0])

        cursor.close()
        connection.close()

except Exception as e:
    print("Database connection failed:", e)
