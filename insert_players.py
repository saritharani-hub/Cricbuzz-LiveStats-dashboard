import os
import requests
import mysql.connector
from dotenv import load_dotenv

# ============================================================
# LOAD .ENV
# ============================================================

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")

# ============================================================
# CONNECT TO MYSQL
# ============================================================

try:
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password=MYSQL_PASSWORD,
        database="cricbuzz_db"
    )

    cursor = connection.cursor()

    print("MySQL connection successful!")

except Exception as e:
    print("MYSQL CONNECTION ERROR:")
    print(e)
    exit()

# ============================================================
# GET PLAYERS ALREADY STORED IN MYSQL
# ============================================================

cursor.execute("SELECT player_id FROM players")

player_ids = [row[0] for row in cursor.fetchall()]

print("Players in database:", len(player_ids))

# ============================================================
# UPDATE PLAYER PROFILE INFORMATION
# ============================================================

update_query = """
UPDATE players
SET
    player_name = %s,
    full_name = %s,
    batting_style = %s,
    bowling_style = %s,
    playing_role = %s,
    birth_place = %s,
    international_team = %s
WHERE player_id = %s
"""

for player_id in player_ids:

    url = f"https://{API_HOST}/stats/v1/player/{player_id}"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    print(f"Getting profile for player ID: {player_id}")

    try:

        response = requests.get(
            url,
            headers=headers,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        values = (
            data.get("name"),
            data.get("fullName"),
            data.get("bat"),
            data.get("bowl"),
            data.get("role"),
            data.get("birthPlace"),
            data.get("intlTeam"),
            player_id
        )

        cursor.execute(update_query, values)

        print(
            f"Updated: {data.get('name')}"
        )

    except Exception as e:

        print(
            f"Error for player {player_id}: {e}"
        )

# ============================================================
# SAVE CHANGES
# ============================================================

connection.commit()

print("\nPlayer profile data updated successfully!")

# ============================================================
# CLOSE MYSQL
# ============================================================

cursor.close()
connection.close()

print("MySQL connection closed.")