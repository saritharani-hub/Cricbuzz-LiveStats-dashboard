
from insert_historical_scorecards import get_scorecard
from db_connection import get_connection

def count_partnerships(innings):
    value = innings.get("partnership", {})

    if isinstance(value, dict):
        return len(value.get("partnership", []))

    if isinstance(value, list):
        return len(value)

    return 0


connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT m.match_id, m.match_desc
    FROM matches m
    WHERE m.series_id = 6725
      AND NOT EXISTS (
          SELECT 1
          FROM partnerships p
          WHERE p.match_id = m.match_id
      )
    ORDER BY m.start_date
""")

missing_matches = cursor.fetchall()
cursor.close()
connection.close()

print("=" * 65)
print("CHECKING MISSING HISTORICAL PARTNERSHIPS")
print("=" * 65)
print("Matches to check:", len(missing_matches))

for match_id, description in missing_matches:
    try:
        data = get_scorecard(match_id)
        innings_list = data.get("scorecard", [])

        counts = [
            count_partnerships(innings)
            for innings in innings_list
        ]

        total = sum(counts)
        print(
            f"Match {match_id} | {description} | "
            f"Innings: {len(innings_list)} | "
            f"Partnerships per innings: {counts} | "
            f"Total: {total}"
        )

    except Exception as error:
        print(f"Match {match_id} | API check failed: {error}")

print("\nCheck completed. No database records were changed.")
