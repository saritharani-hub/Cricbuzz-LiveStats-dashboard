import os
import requests
import mysql.connector
from dotenv import load_dotenv

# ============================================================
# LOAD ENVIRONMENT VARIABLES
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
# GET PLAYER IDs
# ============================================================

cursor.execute("SELECT player_id FROM players")

player_ids = [row[0] for row in cursor.fetchall()]

print("Players in database:", len(player_ids))

# ============================================================
# INSERT / UPDATE QUERY
# ============================================================

insert_query = """
INSERT INTO player_bowling_stats
(
    player_id,
    format_name,
    matches,
    innings,
    balls,
    runs,
    wickets,
    bowling_average,
    economy,
    strike_rate,
    best_bowling_innings,
    best_bowling_match,
    four_wickets,
    five_wickets,
    ten_wickets
)
VALUES
(
    %s, %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s
)
ON DUPLICATE KEY UPDATE
    matches = VALUES(matches),
    innings = VALUES(innings),
    balls = VALUES(balls),
    runs = VALUES(runs),
    wickets = VALUES(wickets),
    bowling_average = VALUES(bowling_average),
    economy = VALUES(economy),
    strike_rate = VALUES(strike_rate),
    best_bowling_innings = VALUES(best_bowling_innings),
    best_bowling_match = VALUES(best_bowling_match),
    four_wickets = VALUES(four_wickets),
    five_wickets = VALUES(five_wickets),
    ten_wickets = VALUES(ten_wickets)
"""

# ============================================================
# GET BOWLING STATISTICS
# ============================================================

for player_id in player_ids:

    url = f"https://{API_HOST}/stats/v1/player/{player_id}/bowling"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    print(f"\nGetting bowling statistics for player ID: {player_id}")

    try:

        response = requests.get(
            url,
            headers=headers,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        headers_list = data.get("headers", [])
        values_list = data.get("values", [])

        print("Formats:", headers_list)

        # ----------------------------------------------------
        # Convert API response into a dictionary
        # ----------------------------------------------------

        stats = {}

        for row in values_list:

            row_values = row.get("values", [])

            if len(row_values) > 1:

                stat_name = row_values[0]

                stats[stat_name] = row_values[1:]

        # ----------------------------------------------------
        # Get formats
        # ----------------------------------------------------

        formats = headers_list[1:]

        # ----------------------------------------------------
        # Insert each format
        # ----------------------------------------------------

        for index, format_name in enumerate(formats):

            def get_value(stat_name, default=0):

                values = stats.get(stat_name, [])

                if index >= len(values):
                    return default

                value = values[index]

                if value in ["-", "", "NA", "null", None]:
                    return default

                return value

            values = (
                player_id,
                format_name,
                int(get_value("Matches")),
                int(get_value("Innings")),
                int(get_value("Balls")),
                int(get_value("Runs")),
                int(get_value("Wickets")),
                float(get_value("Avg", 0)),
                float(get_value("Eco", 0)),
                float(get_value("SR", 0)),
                get_value("BBI", "-"),
                get_value("BBM", "-"),
                int(get_value("4W", 0)),
                int(get_value("5W", 0)),
                int(get_value("10W", 0))
            )

            cursor.execute(insert_query, values)

        print(
            f"Bowling statistics inserted for player ID: {player_id}"
        )

    except Exception as e:

        print(f"ERROR for player {player_id}:")
        print(e)

# ============================================================
# SAVE CHANGES
# ============================================================

connection.commit()

print("\nAll bowling statistics inserted successfully!")

# ============================================================
# CLOSE CONNECTION
# ============================================================

cursor.close()
connection.close()

print("MySQL connection closed.")