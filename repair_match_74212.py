
from insert_historical_scorecards import get_scorecard, load_scorecard
from db_connection import get_connection

MATCH_ID = 74212

connection = None
cursor = None

try:
    connection = get_connection()
    cursor = connection.cursor()

    # Verify the match exists.
    cursor.execute(
        "SELECT match_id FROM matches WHERE match_id = %s",
        (MATCH_ID,)
    )

    if cursor.fetchone() is None:
        raise ValueError(f"Match {MATCH_ID} is not in the matches table.")

    # Confirm that batting and bowling are both missing.
    cursor.execute(
        "SELECT COUNT(*) FROM match_batting WHERE match_id = %s",
        (MATCH_ID,)
    )
    batting_existing = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM match_bowling WHERE match_id = %s",
        (MATCH_ID,)
    )
    bowling_existing = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM partnerships WHERE match_id = %s",
        (MATCH_ID,)
    )
    partnerships_existing = cursor.fetchone()[0]

    print("Match ID:", MATCH_ID)
    print("Existing batting rows:", batting_existing)
    print("Existing bowling rows:", bowling_existing)
    print("Existing partnership rows:", partnerships_existing)

    if batting_existing or bowling_existing or partnerships_existing:
        raise ValueError(
            "Scorecard rows already exist. Stopping to avoid duplicates."
        )

    # Fetch scorecard and insert its available records.
    data = get_scorecard(MATCH_ID)

    batting, bowling, partnerships = load_scorecard(
        cursor, MATCH_ID, data
    )

    connection.commit()

    print("\nRepair completed successfully.")
    print("Batting rows inserted:", batting)
    print("Bowling rows inserted:", bowling)
    print("Partnership rows inserted:", partnerships)

    print("\nRepair completed successfully.")
    print("Batting rows inserted:", batting)
    print("Bowling rows inserted:", bowling)
    print("Partnership rows inserted:", partnerships)

except Exception as error:
    if connection and connection.is_connected():
        connection.rollback()

    print("Repair failed:", error)

finally:
    if cursor:
        cursor.close()

    if connection and connection.is_connected():
        connection.close()
