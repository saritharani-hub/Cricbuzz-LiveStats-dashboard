from api import get_recent_matches
from extract_data import extract_matches
from db_connection import get_connection


def insert_data():

    print("Fetching Cricbuzz API data...")

    data = get_recent_matches()
    matches = extract_matches(data)

    print(f"Total matches extracted: {len(matches)}")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # --------------------------------------------------
        # 1. INSERT SERIES
        # --------------------------------------------------

        series_data = {}

        for match in matches:
            series_id = match["series_id"]

            if series_id is not None:
                series_data[series_id] = (
                    series_id,
                    match["series_name"],
                    match["match_type"]
                )

        series_query = """
            INSERT IGNORE INTO series
            (series_id, series_name, match_type)
            VALUES (%s, %s, %s)
        """

        cursor.executemany(
            series_query,
            list(series_data.values())
        )

        print(f"Series inserted: {cursor.rowcount}")


        # --------------------------------------------------
        # 2. INSERT TEAMS
        # --------------------------------------------------

        teams_data = {}

        for match in matches:

            if match["team1_id"] is not None:
                teams_data[match["team1_id"]] = (
                    match["team1_id"],
                    match["team1_name"],
                    match["team1_short_name"]
                )

            if match["team2_id"] is not None:
                teams_data[match["team2_id"]] = (
                    match["team2_id"],
                    match["team2_name"],
                    match["team2_short_name"]
                )

        teams_query = """
            INSERT IGNORE INTO teams
            (team_id, team_name, team_short_name)
            VALUES (%s, %s, %s)
        """

        cursor.executemany(
            teams_query,
            list(teams_data.values())
        )

        print(f"Teams inserted: {cursor.rowcount}")


        # --------------------------------------------------
        # 3. INSERT VENUES
        # --------------------------------------------------

        venues_data = {}

        for match in matches:

            venue_id = match["venue_id"]

            if venue_id is not None:
                venues_data[venue_id] = (
                    venue_id,
                    match["venue"],
                    match["city"],
                    match["timezone"],
                    match["latitude"],
                    match["longitude"]
                )

        venues_query = """
            INSERT IGNORE INTO venues
            (
                venue_id,
                venue_name,
                city,
                timezone,
                latitude,
                longitude
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        cursor.executemany(
            venues_query,
            list(venues_data.values())
        )

        print(f"Venues inserted: {cursor.rowcount}")


        # --------------------------------------------------
        # 4. INSERT MATCHES
        # --------------------------------------------------

        matches_data = []

        for match in matches:

            matches_data.append((
                match["match_id"],
                match["series_id"],
                match["match_desc"],
                match["match_type"],
                match["start_date"],
                match["end_date"],
                match["state"],
                match["status"],
                match["team1_id"],
                match["team2_id"],
                match["venue_id"],
                match["team1_runs"],
                match["team1_wickets"],
                match["team1_overs"],
                match["team2_runs"],
                match["team2_wickets"],
                match["team2_overs"]
            ))

        matches_query = """
            INSERT IGNORE INTO matches
            (
                match_id,
                series_id,
                match_desc,
                match_type,
                start_date,
                end_date,
                state,
                status,
                team1_id,
                team2_id,
                venue_id,
                team1_runs,
                team1_wickets,
                team1_overs,
                team2_runs,
                team2_wickets,
                team2_overs
            )
            VALUES
            (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s
            )
        """

        cursor.executemany(
            matches_query,
            matches_data
        )

        print(f"Matches inserted: {cursor.rowcount}")


        # --------------------------------------------------
        # COMMIT
        # --------------------------------------------------

        connection.commit()

        print("\nData insertion completed successfully!")


    except Exception as e:

        connection.rollback()

        print("\nDatabase insertion error:")
        print(e)


    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":
    insert_data()