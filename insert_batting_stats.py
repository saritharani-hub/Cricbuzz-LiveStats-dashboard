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
# GET PLAYER IDs FROM DATABASE
# ============================================================

cursor.execute("SELECT player_id FROM players")

player_ids = [row[0] for row in cursor.fetchall()]

print("Players in database:", len(player_ids))

# ============================================================
# INSERT QUERY
# ============================================================

insert_query = """
INSERT INTO player_batting_stats
(
    player_id,
    format_name,
    matches,
    innings,
    runs,
    balls,
    highest_score,
    batting_average,
    strike_rate,
    not_out,
    fours,
    sixes,
    ducks,
    fifties,
    hundreds,
    double_hundreds,
    triple_hundreds,
    four_hundreds
)
VALUES
(
    %s, %s, %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s, %s, %s
)
ON DUPLICATE KEY UPDATE
    matches = VALUES(matches),
    innings = VALUES(innings),
    runs = VALUES(runs),
    balls = VALUES(balls),
    highest_score = VALUES(highest_score),
    batting_average = VALUES(batting_average),
    strike_rate = VALUES(strike_rate),
    not_out = VALUES(not_out),
    fours = VALUES(fours),
    sixes = VALUES(sixes),
    ducks = VALUES(ducks),
    fifties = VALUES(fifties),
    hundreds = VALUES(hundreds),
    double_hundreds = VALUES(double_hundreds),
    triple_hundreds = VALUES(triple_hundreds),
    four_hundreds = VALUES(four_hundreds)
"""

# ============================================================
# GET BATTING STATISTICS
# ============================================================

for player_id in player_ids:

    url = f"https://{API_HOST}/stats/v1/player/{player_id}/batting"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    print(f"\nGetting batting statistics for player ID: {player_id}")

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
        # Formats returned by API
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
                int(get_value("Runs")),
                int(get_value("Balls")),
                int(get_value("Highest")),
                float(get_value("Average", 0)),
                float(get_value("SR", 0)),
                int(get_value("Not Out")),
                int(get_value("Fours")),
                int(get_value("Sixes")),
                int(get_value("Ducks")),
                int(get_value("50s")),
                int(get_value("100s")),
                int(get_value("200s")),
                int(get_value("300s")),
                int(get_value("400s"))
            )

            cursor.execute(insert_query, values)

        print(f"Batting statistics inserted for player ID: {player_id}")

    except Exception as e:

        print(f"ERROR for player {player_id}:")
        print(e)

# ============================================================
# COMMIT
# ============================================================

connection.commit()

print("\nAll batting statistics inserted successfully!")

# ============================================================
# CLOSE CONNECTION
# ============================================================

cursor.close()
connection.close()

print("MySQL connection closed.")