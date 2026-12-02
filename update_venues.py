import os
import requests
import mysql.connector
from dotenv import load_dotenv

# --------------------------------------------------
# Load environment variables
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")


# --------------------------------------------------
# MySQL connection
# --------------------------------------------------

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password=os.getenv("MYSQL_PASSWORD"),
    database="cricbuzz_db"
)

cursor = connection.cursor()


# --------------------------------------------------
# API headers
# --------------------------------------------------

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}


# --------------------------------------------------
# Get venue IDs from database
# --------------------------------------------------

cursor.execute("""
    SELECT venue_id
    FROM venues
""")

venue_ids = [row[0] for row in cursor.fetchall()]

print("Total venues found:", len(venue_ids))


updated = 0
failed = 0


# --------------------------------------------------
# Update each venue
# --------------------------------------------------

for venue_id in venue_ids:

    print("\nProcessing venue:", venue_id)

    url = f"https://{API_HOST}/venues/v1/{venue_id}"

    try:

        response = requests.get(
            url,
            headers=headers,
            timeout=60
        )

        if response.status_code != 200:

            print(
                "API error:",
                response.status_code
            )

            failed += 1
            continue

        data = response.json()

        ground = data.get("ground")
        city = data.get("city")
        country = data.get("country")
        capacity = data.get("capacity")

        # Convert capacity to integer
        try:
            capacity = int(capacity)
        except:
            capacity = None

        # Update venue
        cursor.execute("""
            UPDATE venues
            SET
                venue_name = %s,
                city = %s,
                country = %s,
                capacity = %s
            WHERE venue_id = %s
        """, (
            ground,
            city,
            country,
            capacity,
            venue_id
        ))

        connection.commit()

        updated += 1

        print(
            "Updated:",
            ground,
            "|",
            city,
            "|",
            country,
            "| Capacity:",
            capacity
        )

    except Exception as e:

        print(
            "ERROR processing venue",
            venue_id,
            ":",
            e
        )

        failed += 1


# --------------------------------------------------
# Final result
# --------------------------------------------------

cursor.close()
connection.close()

print("\n===================================")
print("VENUE UPDATE COMPLETED")
print("===================================")

print("Venues updated:", updated)
print("Venues failed:", failed)