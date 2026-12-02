
import os
import requests
import mysql.connector
from dotenv import load_dotenv
from db_connection import get_connection

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")
BASE_URL = f"https://{API_HOST}"

HEADERS = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

SERIES_ID = 6725
TEST_LIMIT = 137


def get_value(data, *keys, default=None):
    """Read a value using alternative API field names."""
    if not isinstance(data, dict):
        return default

    for key in keys:
        if key in data and data[key] is not None:
            return data[key]

    return default


def get_scorecard(match_id):
    """Fetch one match scorecard from Cricbuzz."""
    url = f"{BASE_URL}/mcenter/v1/{match_id}/scard"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    response.raise_for_status()
    return response.json()


def get_rows(data):
    """Convert an API dictionary or list into a list of records."""
    if isinstance(data, dict):
        return list(data.values())
    if isinstance(data, list):
        return data
    return []


def load_scorecard(cursor, match_id, data):
    scorecards = data.get("scorecard", [])

    if not isinstance(scorecards, list) or not scorecards:
        return 0, 0, 0

    batting_count = 0
    bowling_count = 0
    partnership_count = 0

    for innings in scorecards:
        innings_id = get_value(
            innings, "inningsid", "inningsId", "innings_id"
        )

        if innings_id is None:
            print(f"  Skipping innings without ID: match {match_id}")
            continue

        innings_id = int(innings_id)

        # Actual Cricbuzz historical scorecard structure
        batsmen_data = innings.get("batsman", [])
        bowlers_data = innings.get("bowler", [])

        # Batting records
        for batter in get_rows(batsmen_data):
            player_id = get_value(batter, "id", "batId")

            if player_id is None:
                continue

            cursor.execute(
                """
                INSERT INTO match_batting (
                    match_id, innings_id, player_id, player_name,
                    balls, runs, fours, sixes, strike_rate, dismissal
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    match_id,
                    innings_id,
                    int(player_id),
                    get_value(batter, "name", "batName"),
                    get_value(batter, "balls", default=0),
                    get_value(batter, "runs", default=0),
                    get_value(batter, "fours", default=0),
                    get_value(batter, "sixes", default=0),
                    get_value(batter, "strkrate", "strikeRate"),
                    get_value(batter, "outdec", "outDesc", "dismissal")
                )
            )
            batting_count += 1

        # Bowling records
        for bowler in get_rows(bowlers_data):
            player_id = get_value(bowler, "id", "bowlId")

            if player_id is None:
                continue

            cursor.execute(
                """
                INSERT INTO match_bowling (
                    match_id, innings_id, player_id, player_name,
                    overs, maidens, balls, runs, wickets, economy
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    match_id,
                    innings_id,
                    int(player_id),
                    get_value(bowler, "name", "bowlName"),
                    get_value(bowler, "overs", default=0),
                    get_value(bowler, "maidens", default=0),
                    get_value(bowler, "balls", default=0),
                    get_value(bowler, "runs", default=0),
                    get_value(bowler, "wickets", default=0),
                    get_value(bowler, "economy", "econ")
                )
            )
            bowling_count += 1

        # Partnership records
        partnership_data = get_value(
            innings,
            "partnership",
            "partnershipsData",
            "partnershipsdata",
            default={}
        ) or {}

        if isinstance(partnership_data, dict):
            partnership_rows = get_value(
                partnership_data,
                "partnership",
                "partnerships",
                default=[]
            )
        else:
            partnership_rows = partnership_data

        for partnership in get_rows(partnership_rows):
            cursor.execute(
                """
                INSERT INTO partnerships (
                    match_id, innings_id,
                    batsman1_id, batsman1_name,
                    batsman1_runs, batsman1_balls,
                    batsman2_id, batsman2_name,
                    batsman2_runs, batsman2_balls,
                    partnership_runs, partnership_balls
                )
                VALUES (%s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s)
                """,
                (
                    match_id,
                    innings_id,
                    get_value(partnership, "bat1id", "bat1Id"),
                    get_value(partnership, "bat1name", "bat1Name"),
                    get_value(partnership, "bat1runs", "bat1Runs", default=0),
                    get_value(partnership, "bat1balls", "bat1Balls", default=0),
                    get_value(partnership, "bat2id", "bat2Id"),
                    get_value(partnership, "bat2name", "bat2Name"),
                    get_value(partnership, "bat2runs", "bat2Runs", default=0),
                    get_value(partnership, "bat2balls", "bat2Balls", default=0),
                    get_value(
                        partnership, "totalruns", "totalRuns", default=0
                    ),
                    get_value(
                        partnership, "totalballs", "totalBalls", default=0
                    )
                )
            )
            partnership_count += 1

    return batting_count, bowling_count, partnership_count


def main():
    if not API_KEY or not API_HOST:
        print("ERROR: Check RAPIDAPI_KEY and RAPIDAPI_HOST in .env")
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT match_id, match_desc
            FROM matches
            WHERE series_id = %s
            ORDER BY start_date
            LIMIT %s
            """,
            (SERIES_ID, TEST_LIMIT)
        )

        matches = cursor.fetchall()

        print("=" * 65)
        print("HISTORICAL SCORECARD TEST")
        print("=" * 65)
        print("Matches selected:", len(matches))

        total_batting = 0
        total_bowling = 0
        total_partnerships = 0

        for match_id, match_desc in matches:
            print(f"\nMatch {match_id}: {match_desc}")

            # Skip matches that already have scorecard rows.
            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM match_batting
                     WHERE match_id = %s)
                  + (SELECT COUNT(*) FROM match_bowling
                     WHERE match_id = %s)
                  + (SELECT COUNT(*) FROM partnerships
                     WHERE match_id = %s)
                """,
                (match_id, match_id, match_id)
            )

            existing_rows = cursor.fetchone()[0]

            if existing_rows > 0:
                print(f"  Skipped: found {existing_rows} existing scorecard rows.")
                continue
            else:
                print("  No existing scorecard rows. Fetching scorecard...")

            try:
                data = get_scorecard(match_id)

                cursor.execute("SAVEPOINT before_scorecard")

                batting, bowling, partnerships = load_scorecard(
                    cursor, int(match_id), data
                )

                if batting == 0 and bowling == 0 and partnerships == 0:
                    cursor.execute("ROLLBACK TO SAVEPOINT before_scorecard")
                    connection.commit()
                    print("  No usable scorecard records found.")
                    continue

                connection.commit()

                total_batting += batting
                total_bowling += bowling
                total_partnerships += partnerships

                print(
                    f"  Inserted batting: {batting}, "
                    f"bowling: {bowling}, "
                    f"partnerships: {partnerships}"
                )

            except requests.RequestException as error:
                connection.rollback()
                print("  API request failed:", error)

            except (mysql.connector.Error, ValueError, TypeError) as error:
                connection.rollback()
                print("  Database/data error:", error)

        print("\n" + "=" * 65)
        print("TEST SUMMARY")
        print("=" * 65)
        print("Batting records inserted:", total_batting)
        print("Bowling records inserted:", total_bowling)
        print("Partnership records inserted:", total_partnerships)

    except Exception as error:
        if connection and connection.is_connected():
            connection.rollback()
        print("Loader failed:", error)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    main()
