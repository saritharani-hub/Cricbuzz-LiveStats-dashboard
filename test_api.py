from api import get_recent_matches

print("Testing Recent Matches API...")

try:
    data = get_recent_matches()

    print("API SUCCESS!")
    print("=" * 60)

    print("Top-level keys:")
    print(data.keys())

    print("\nNumber of match types:")
    print(len(data.get("typeMatches", [])))

    print("\nMatch Types:")

    for match_type in data.get("typeMatches", []):
        print(
            match_type.get("matchType"),
            "-",
            len(match_type.get("seriesMatches", [])),
            "series groups"
        )

except Exception as e:
    print("API ERROR:")
    print(e)