

from insert_historical_scorecards import get_scorecard

match_id = 74748
data = get_scorecard(match_id)

print("Match ID:", match_id)
print("Top-level keys:", list(data.keys()))

scorecards = data.get("scorecard", [])
print("Number of innings:", len(scorecards))

for innings in scorecards:
    batsmen = innings.get("batsman", [])
    bowlers = innings.get("bowler", [])

    partnership_data = innings.get("partnership", {})
    if isinstance(partnership_data, dict):
        partnerships = partnership_data.get("partnership", [])
    elif isinstance(partnership_data, list):
        partnerships = partnership_data
    else:
        partnerships = []

    print(
        f"Innings {innings.get('inningsid')}: "
        f"Batting players={len(batsmen)}, "
        f"Bowling players={len(bowlers)}, "
        f"Partnership entries={len(partnerships)}"
    )

print("\nDebug inspection completed.")
