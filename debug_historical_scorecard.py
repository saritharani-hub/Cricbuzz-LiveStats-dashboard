
import json
from insert_historical_scorecards import get_scorecard

match_id = 74261

data = get_scorecard(match_id)

print("Top-level keys:")
print(list(data.keys()))

scorecards = data.get("scorecard", [])

print("\nNumber of innings:", len(scorecards))

if scorecards:
    innings = scorecards[0]

    print("\nFirst innings keys:")
    print(list(innings.keys()))

    for key, value in innings.items():
        if isinstance(value, dict):
            print(f"\n{key} keys:")
            print(list(value.keys()))

            for nested_key, nested_value in value.items():
                if isinstance(nested_value, (dict, list)):
                    print(f"  {nested_key}: {type(nested_value).__name__}")
                    if isinstance(nested_value, list) and nested_value:
                        print("  First item:", nested_value[0])
                    elif isinstance(nested_value, dict) and nested_value:
                        print("  First item:", next(iter(nested_value.items())))
        elif isinstance(value, list):
            print(f"\n{key}: list with {len(value)} items")
            if value:
                print("First item:", value[0])

print("\nDebug inspection complete. No database records were changed.")
