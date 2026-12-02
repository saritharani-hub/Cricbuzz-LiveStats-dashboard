from api import get_recent_matches


def extract_matches(data):
    matches = []

    for match_type in data.get("typeMatches", []):

        match_format = match_type.get("matchType")

        for series_group in match_type.get("seriesMatches", []):

            series_wrapper = series_group.get("seriesAdWrapper")

            if not series_wrapper:
                continue

            series_id = series_wrapper.get("seriesId")
            series_name = series_wrapper.get("seriesName")

            for match in series_wrapper.get("matches", []):

                match_info = match.get("matchInfo", {})
                venue_info = match_info.get("venueInfo", {})

                team1 = match_info.get("team1", {})
                team2 = match_info.get("team2", {})

                match_score = match.get("matchScore", {})

                team1_score = match_score.get("team1Score", {})
                team2_score = match_score.get("team2Score", {})

                matches.append({
                    "match_id": match_info.get("matchId"),
                    "series_id": series_id,
                    "series_name": series_name,
                    "match_type": match_format,
                    "match_desc": match_info.get("matchDesc"),
                    "start_date": match_info.get("startDate"),
                    "end_date": match_info.get("endDate"),
                    "state": match_info.get("state"),
                    "status": match_info.get("status"),

                    "team1_id": team1.get("teamId"),
                    "team1_name": team1.get("teamName"),
                    "team1_short_name": team1.get("teamSName"),

                    "team2_id": team2.get("teamId"),
                    "team2_name": team2.get("teamName"),
                    "team2_short_name": team2.get("teamSName"),

                    "venue_id": venue_info.get("id"),
                    "venue": venue_info.get("ground"),
                    "city": venue_info.get("city"),
                    "timezone": venue_info.get("timezone"),
                    "latitude": venue_info.get("latitude"),
                    "longitude": venue_info.get("longitude"),

                    "team1_runs": team1_score.get("inngs1", {}).get("runs"),
                    "team1_wickets": team1_score.get("inngs1", {}).get("wickets"),
                    "team1_overs": team1_score.get("inngs1", {}).get("overs"),

                    "team2_runs": team2_score.get("inngs1", {}).get("runs"),
                    "team2_wickets": team2_score.get("inngs1", {}).get("wickets"),
                    "team2_overs": team2_score.get("inngs1", {}).get("overs")
                })

    return matches


if __name__ == "__main__":

    print("Fetching Cricbuzz data...")

    try:
        data = get_recent_matches()

        matches = extract_matches(data)

        print(f"Total matches extracted: {len(matches)}")

        print("\nFirst 5 matches:")
        print("=" * 80)

        for match in matches[:5]:
            print(match)

    except Exception as e:
        print("ERROR:")
        print(e)