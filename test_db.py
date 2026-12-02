from db_connection import get_connection

try:
    connection = get_connection()

    if connection.is_connected():
        print("MySQL connection successful!")

    connection.close()

except Exception as e:
    print("Database connection error:")
    print(e)