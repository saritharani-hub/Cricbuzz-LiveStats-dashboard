
from db_connection import get_connection

connection = None

try:
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE(), COUNT(*) FROM matches")

    database, match_count = cursor.fetchone()

    print("MySQL connection successful!")
    print("Database:", database)
    print("Existing matches:", match_count)

    cursor.close()

except Exception as error:
    print("Connection test failed:", error)

finally:
    if connection and connection.is_connected():
        connection.close()
