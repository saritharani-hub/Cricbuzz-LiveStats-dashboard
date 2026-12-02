
import os
import time
import requests
import mysql.connector
from dotenv import load_dotenv

from db_connection import get_connection

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

SERIES_ID = 6725
BASE_URL = f"https://{API_HOST}"

HEADERS = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}


def fetch_historical_matches():
    """Fetch match information for one historical series."""
    url = f"{BASE_URL}/series/v1/{SERIES_ID}"

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    print("API status:", response.status_code)
    response.raise_for_status()

    data = response.json()
    matches = {}

    for item in data.get("matchDetails", []):
        if not isinstance(item, dict):
            continue

        details = item.get("matchDetailsMap", item)

        if not isinstance(details, dict):
            continue

        for match in details.get("match", []):
            info = match.get("matchInfo", {})

            match_id = info.get("matchId")

            if match_id is not None:
                matches[int(match_id)] = info

    return list(matches.values())


def insert_historical_matches():
    if not API_KEY or not API_HOST:
        raise ValueError(
            "RAPIDAPI_KEY or RAPIDAPI_HOST is missing from .env"
        )

    connection = None
    cursor = None

    try:
        print("=" * 65)
        print("HISTORICAL CRICKET MATCH LOADER")
        print("=" * 65)

        historical_matches = fetch_historical_matches()

        print("Historical matches received:", len(historical_matches))

        connection = get_connection()
        cursor = connection.cursor()

        inserted = 0
        skipped = 0
        failed = 0

        for index, info in enumerate(historical_matches, start=1):
            match_id = info.get("matchId")

            try:
                # Check for an existing match first.
                cursor.execute(
                    "SELECT match_id FROM matches WHERE match_id = %s",
                    (match_id,)
                )

                if cursor.fetchone():
                    skipped += 1
                    continue

                # Prepare series information.
                series_id = info.get("seriesId") or SERIES_ID
                series_name = (
                    info.get("seriesName") or "Ranji Trophy 2023-24"
                )
                match_type = info.get("matchFormat")

                # Ensure the parent series exists.
                cursor.execute(
                    """
                    INSERT INTO series
                        (series_id, series_name, match_type)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        series_name = VALUES(series_name)
                    """,
                    (series_id, series_name, match_type)
                )

                # Prepare and insert both teams.
                team_ids = []

                for team_key in ("team1", "team2"):
                    team = info.get(team_key) or {}
                    team_id = team.get("teamId")

                    if team_id is None:
                        raise ValueError(
                            f"Missing {team_key} ID for match {match_id}"
                        )

                    team_id = int(team_id)
                    team_name = team.get("teamName") or "Unknown"
                    short_name = team.get("teamSName")

                    cursor.execute(
                        """
                        INSERT INTO teams
                            (team_id, team_name, team_short_name)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            team_name = VALUES(team_name),
                            team_short_name = VALUES(team_short_name)
                        """,
                        (team_id, team_name, short_name)
                    )

                    team_ids.append(team_id)

                # Insert venue only when the API provides its ID.
                venue = info.get("venueInfo") or {}
                venue_id = venue.get("id")

                if venue_id is not None:
                    venue_id = int(venue_id)

                    cursor.execute(
                        """
                        INSERT INTO venues
                            (venue_id, venue_name, city, timezone)
                        VALUES (%s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            venue_name = VALUES(venue_name),
                            city = VALUES(city),
                            timezone = VALUES(timezone)
                        """,
                        (
                            venue_id,
                            venue.get("ground") or "Unknown",
                            venue.get("city"),
                            venue.get("timezone")
                        )
                    )

                # Historical API dates are epoch milliseconds.
                start_date = info.get("startDate")
                end_date = info.get("endDate")

                start_date = (
                    int(start_date) if start_date is not None else None
                )
                end_date = (
                    int(end_date) if end_date is not None else None
                )

                # Insert the match without overwriting existing matches.
                cursor.execute(
                    """
                    INSERT INTO matches (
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
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    """,
                    (
                        int(match_id),
                        int(series_id),
                        info.get("matchDesc"),
                        match_type,
                        start_date,
                        end_date,
                        info.get("state"),
                        info.get("status"),
                        team_ids[0],
                        team_ids[1],
                        venue_id,
                        None, None, None,
                        None, None, None
                    )
                )

                inserted += 1

                # Commit periodically to avoid losing a large batch.
                if inserted % 20 == 0:
                    connection.commit()
                    print(f"Inserted {inserted} historical matches")

            except mysql.connector.Error as exc:
                connection.rollback()
                failed += 1
                print(f"Database error for match {match_id}: {exc}")

            except (ValueError, TypeError, KeyError) as exc:
                connection.rollback()
                failed += 1
                print(f"Data error for match {match_id}: {exc}")

            if index % 25 == 0:
                time.sleep(0.5)

        connection.commit()

        print("\n" + "=" * 65)
        print("HISTORICAL LOAD FINISHED")
        print("=" * 65)
        print("Matches received:", len(historical_matches))
        print("New matches inserted:", inserted)
        print("Existing matches skipped:", skipped)
        print("Failed matches:", failed)

        cursor.execute("SELECT COUNT(*) FROM matches")
        print("Total matches now in database:", cursor.fetchone()[0])

    except requests.RequestException as exc:
        if connection and connection.is_connected():
            connection.rollback()
        print("API request failed:", exc)

    except Exception as exc:
        if connection and connection.is_connected():
            connection.rollback()
        print("Loader failed:", exc)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    insert_historical_matches()
