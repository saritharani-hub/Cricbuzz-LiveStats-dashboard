
"""Import Cricbuzz historical series, matches and scorecards (2020-2025).

Uses the existing cricbuzz_db schema.
Never deletes existing records.
Saves unrecognized API responses in historical_api_debug/.
"""

import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import mysql.connector
import requests
from dotenv import load_dotenv


# ============================================================
# 1. CONFIGURATION
# ============================================================

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "cricbuzz_db")

BASE_URL = f"https://{API_HOST}" if API_HOST else None

START_YEAR = 2020
END_YEAR = 2025

CATEGORIES = [
    "international",
    "league",
    "domestic",
    "women"
]

REQUEST_DELAY_SECONDS = 0.5
REQUEST_TIMEOUT_SECONDS = 45

DEBUG_DIR = Path("historical_api_debug")
DEBUG_DIR.mkdir(exist_ok=True)


# ============================================================
# 2. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            "historical_import.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("historical_import")


if not API_KEY or not API_HOST:
    raise RuntimeError(
        "RAPIDAPI_KEY and RAPIDAPI_HOST must be set in .env"
    )

if MYSQL_PASSWORD is None:
    raise RuntimeError(
        "MYSQL_PASSWORD must be set in .env"
    )


SESSION = requests.Session()

SESSION.headers.update({
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST,
    "Accept": "application/json"
})


# ============================================================
# 3. GENERIC HELPERS
# ============================================================

def first_value(obj, *keys):

    if not isinstance(obj, dict):
        return None

    for key in keys:

        value = obj.get(key)

        if value not in (None, ""):
            return value

    return None


def as_int(value):

    if value in (None, ""):
        return None

    try:
        return int(float(value))

    except (TypeError, ValueError, OverflowError):
        return None


def as_decimal(value):

    if value in (None, ""):
        return None

    try:
        return Decimal(str(value))

    except (InvalidOperation, TypeError, ValueError):
        return None


def as_timestamp(value):
    """Return Unix milliseconds as BIGINT."""

    if value in (None, ""):
        return None

    try:

        number = int(float(value))

        if number < 10_000_000_000:
            number *= 1000

        return number

    except (TypeError, ValueError, OverflowError):
        return None


def timestamp_year(value):

    stamp = as_timestamp(value)

    if stamp is None:
        return None

    try:

        return datetime.fromtimestamp(
            stamp / 1000,
            tz=timezone.utc
        ).year

    except (OverflowError, OSError, ValueError):
        return None


def walk_dicts(value):
    """Yield every dictionary nested in JSON."""

    if isinstance(value, dict):

        yield value

        for child in value.values():
            yield from walk_dicts(child)

    elif isinstance(value, list):

        for child in value:
            yield from walk_dicts(child)


def save_debug_json(label, payload):

    safe_label = re.sub(
        r"[^A-Za-z0-9_.-]+",
        "_",
        label
    )[:100]

    path = DEBUG_DIR / f"{safe_label}.json"

    try:

        path.write_text(
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        logger.warning(
            "Saved unparsed API response to %s",
            path
        )

    except (OSError, TypeError) as exc:

        logger.warning(
            "Could not save debug response: %s",
            exc
        )


# ============================================================
# 4. API REQUESTS
# ============================================================

def api_get(endpoint, params=None):

    url = f"{BASE_URL}{endpoint}"

    try:

        response = SESSION.get(
            url,
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS
        )

        logger.info(
            "GET %s -> HTTP %s",
            response.url,
            response.status_code
        )

        if response.status_code != 200:

            logger.error(
                "API returned HTTP %s for %s: %s",
                response.status_code,
                endpoint,
                response.text[:500]
            )

            return None

        try:
            return response.json()

        except ValueError:

            logger.error(
                "Non-JSON response from %s: %s",
                endpoint,
                response.text[:500]
            )

            return None

    except requests.RequestException as exc:

        logger.exception(
            "API request failed for %s: %s",
            endpoint,
            exc
        )

        return None

    finally:

        time.sleep(REQUEST_DELAY_SECONDS)


def fetch_archive(category, year):

    return api_get(
        f"/series/v1/archives/{category}",
        params={"year": year}
    )


def fetch_series(series_id):

    return api_get(
        f"/series/v1/{series_id}"
    )


def fetch_match_details(match_id):

    return api_get(
        f"/mcenter/v1/{match_id}"
    )


def fetch_scorecard(match_id):

    return api_get(
        f"/mcenter/v1/{match_id}/scard"
    )


# ============================================================
# 5. ARCHIVE RESPONSE PARSER
# ============================================================

def extract_series_records(payload):
    """
    Supports nested archive structures such as:
    seriesMapProto -> series

    Also checks common alternative response structures.
    """

    found = []
    seen = set()

    containers = {
        "series",
        "serieslist",
        "seriesmapproto",
        "serieslistproto"
    }

    def visit(node, parent_key=""):

        if isinstance(node, dict):

            series_id = as_int(
                first_value(
                    node,
                    "id",
                    "seriesId",
                    "series_id"
                )
            )

            series_name = first_value(
                node,
                "name",
                "seriesName",
                "series_name"
            )

            has_series_fields = any(
                key in node
                for key in (
                    "startDt",
                    "startDate",
                    "endDt",
                    "endDate",
                    "matchType"
                )
            )

            if (
                series_id is not None
                and series_name
                and (
                    has_series_fields
                    or parent_key.lower() in containers
                )
            ):

                if series_id not in seen:

                    found.append(node)
                    seen.add(series_id)

            for key, child in node.items():

                if (
                    key.lower() in containers
                    and isinstance(child, list)
                ):

                    for item in child:
                        visit(item, key)

                else:

                    visit(child, key)

        elif isinstance(node, list):

            for item in node:
                visit(item, parent_key)

    visit(payload)

    return found


# ============================================================
# 6. MATCH RESPONSE PARSER
# ============================================================

def extract_match_records(payload):

    found = []
    seen = set()

    for item in walk_dicts(payload):

        match_id = as_int(
            first_value(
                item,
                "matchId",
                "match_id"
            )
        )

        if match_id is None:

            generic_id = as_int(item.get("id"))

            has_match_field = any(
                key in item
                for key in (
                    "matchDesc",
                    "matchDescription",
                    "startDate",
                    "startDt",
                    "matchFormat"
                )
            )

            if generic_id is None or not has_match_field:
                continue

            match_id = generic_id

        if not any(
            key in item
            for key in (
                "matchDesc",
                "matchDescription",
                "startDate",
                "startDt",
                "matchFormat",
                "matchInfo"
            )
        ):
            continue

        if match_id not in seen:

            found.append(item)
            seen.add(match_id)

    return found


# ============================================================
# 7. MYSQL CONNECTION
# ============================================================

def get_connection():

    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        autocommit=False
    )


def table_columns(cursor, table_name):

    cursor.execute(
        """
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
          AND TABLE_NAME = %s
        """,
        (MYSQL_DATABASE, table_name)
    )

    return {
        row[0]
        for row in cursor.fetchall()
    }


# ============================================================
# 8. SAVE SERIES
# ============================================================

def save_series(
    cursor,
    series_id,
    name,
    match_type
):

    cursor.execute(
        """
        INSERT INTO series
        (
            series_id,
            series_name,
            match_type
        )
        VALUES (%s, %s, %s)

        ON DUPLICATE KEY UPDATE
            series_name = COALESCE(
                VALUES(series_name),
                series_name
            ),
            match_type = COALESCE(
                VALUES(match_type),
                match_type
            )
        """,
        (
            series_id,
            name,
            match_type
        )
    )


# ============================================================
# 9. SAVE SERIES ARCHIVE
# ============================================================

def save_archive(
    cursor,
    series_id,
    name,
    category,
    start_date,
    end_date
):

    cursor.execute(
        """
        INSERT INTO series_archive
        (
            series_id,
            series_name,
            category,
            start_date,
            end_date
        )
        VALUES (%s, %s, %s, %s, %s)

        ON DUPLICATE KEY UPDATE
            series_name = VALUES(series_name),
            start_date = COALESCE(
                VALUES(start_date),
                start_date
            ),
            end_date = COALESCE(
                VALUES(end_date),
                end_date
            )
        """,
        (
            series_id,
            name,
            category,
            start_date,
            end_date
        )
    )


# ============================================================
# 10. SAVE TEAMS
# ============================================================

def save_team(cursor, team):

    if not isinstance(team, dict):
        return

    team_id = as_int(
        first_value(
            team,
            "id",
            "teamId",
            "team_id"
        )
    )

    team_name = first_value(
        team,
        "name",
        "teamName",
        "team_name"
    )

    if team_id is None or not team_name:
        return

    short_name = first_value(
        team,
        "teamSName",
        "shortName",
        "team_short_name"
    )

    cursor.execute(
        """
        INSERT INTO teams
        (
            team_id,
            team_name,
            team_short_name,
            country
        )
        VALUES (%s, %s, %s, %s)

        ON DUPLICATE KEY UPDATE
            team_name = COALESCE(
                VALUES(team_name),
                team_name
            ),
            team_short_name = COALESCE(
                VALUES(team_short_name),
                team_short_name
            )
        """,
        (
            team_id,
            team_name,
            short_name,
            first_value(team, "country")
        )
    )


# ============================================================
# 11. SAVE VENUES
# ============================================================

def save_venue(cursor, venue):

    if not isinstance(venue, dict):
        return

    venue_id = as_int(
        first_value(
            venue,
            "id",
            "groundId",
            "venueId",
            "venue_id"
        )
    )

    venue_name = first_value(
        venue,
        "ground",
        "name",
        "venueName",
        "venue_name"
    )

    if venue_id is None or not venue_name:
        return

    cursor.execute(
        """
        INSERT INTO venues
        (
            venue_id,
            venue_name,
            city,
            timezone,
            latitude,
            longitude,
            country,
            capacity
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)

        ON DUPLICATE KEY UPDATE
            venue_name = COALESCE(
                VALUES(venue_name),
                venue_name
            ),
            city = COALESCE(
                VALUES(city),
                city
            ),
            timezone = COALESCE(
                VALUES(timezone),
                timezone
            ),
            latitude = COALESCE(
                VALUES(latitude),
                latitude
            ),
            longitude = COALESCE(
                VALUES(longitude),
                longitude
            ),
            country = COALESCE(
                VALUES(country),
                country
            ),
            capacity = COALESCE(
                VALUES(capacity),
                capacity
            )
        """,
        (
            venue_id,
            venue_name,
            first_value(venue, "city"),
            first_value(venue, "timezone"),
            as_decimal(
                first_value(venue, "latitude", "lat")
            ),
            as_decimal(
                first_value(
                    venue,
                    "longitude",
                    "long",
                    "lng"
                )
            ),
            first_value(venue, "country"),
            as_int(first_value(venue, "capacity"))
        )
    )


# ============================================================
# 12. SAVE MATCH
# ============================================================

def unwrap_match(match):

    if isinstance(match.get("matchInfo"), dict):
        return match["matchInfo"]

    return match


def save_match(
    cursor,
    match,
    fallback_series_id=None
):

    match = unwrap_match(match)

    match_id = as_int(
        first_value(
            match,
            "matchId",
            "id",
            "match_id"
        )
    )

    if match_id is None:
        return None

    series_id = (
        as_int(
            first_value(
                match,
                "seriesId",
                "series_id"
            )
        )
        or fallback_series_id
    )

    team1 = first_value(match, "team1") or {}
    team2 = first_value(match, "team2") or {}

    venue = first_value(
        match,
        "venueInfo",
        "venue"
    ) or {}

    values = {
        "match_id": match_id,
        "series_id": series_id,
        "match_desc": first_value(
            match,
            "matchDesc",
            "matchDescription",
            "match_desc"
        ),
        "match_type": first_value(
            match,
            "matchFormat",
            "matchType",
            "match_type"
        ),
        "start_date": as_timestamp(
            first_value(
                match,
                "startDate",
                "startDt",
                "start_date"
            )
        ),
        "end_date": as_timestamp(
            first_value(
                match,
                "endDate",
                "endDt",
                "end_date"
            )
        ),
        "state": first_value(match, "state"),
        "status": first_value(match, "status"),
        "team1_id": as_int(
            first_value(team1, "id", "teamId")
        ),
        "team2_id": as_int(
            first_value(team2, "id", "teamId")
        ),
        "venue_id": as_int(
            first_value(
                venue,
                "id",
                "groundId",
                "venueId"
            )
        ),
        "team1_runs": None
    }

    allowed = table_columns(cursor, "matches")

    selected = [
        (key, value)
        for key, value in values.items()
        if key in allowed
    ]

    if not selected:
        return None

    columns = ", ".join(
        f"`{key}`"
        for key, value in selected
    )

    placeholders = ", ".join(
        ["%s"] * len(selected)
    )

    updates = ", ".join(
        f"`{key}` = COALESCE(VALUES(`{key}`), `{key}`)"
        for key, value in selected
        if key != "match_id"
    )

    sql = (
        f"INSERT INTO matches ({columns}) "
        f"VALUES ({placeholders})"
    )

    if updates:
        sql += f" ON DUPLICATE KEY UPDATE {updates}"

    cursor.execute(
        sql,
        tuple(value for key, value in selected)
    )

    return match_id


# ============================================================
# 13. SAVE TEAM AND VENUE DETAILS
# ============================================================

def save_related_match_entities(cursor, details):

    if not isinstance(details, dict):
        return

    for item in walk_dicts(details):

        if any(
            key in item
            for key in ("teamName", "teamSName")
        ):
            save_team(cursor, item)

        if any(
            key in item
            for key in ("groundId", "venueName")
        ):
            save_venue(cursor, item)

    for item in walk_dicts(details):

        if isinstance(item.get("team1"), dict):
            save_team(cursor, item["team1"])

        if isinstance(item.get("team2"), dict):
            save_team(cursor, item["team2"])

        if isinstance(item.get("venueInfo"), dict):
            save_venue(cursor, item["venueInfo"])


# ============================================================
# 14. DUPLICATE CHECK
# ============================================================

def already_exists(
    cursor,
    table,
    match_id,
    innings_id,
    player_id,
    player_column="player_id"
):

    cursor.execute(
        f"""
        SELECT id
        FROM `{table}`
        WHERE match_id = %s
          AND innings_id = %s
          AND `{player_column}` = %s
        LIMIT 1
        """,
        (
            match_id,
            innings_id,
            player_id
        )
    )

    return cursor.fetchone() is not None


# ============================================================
# 15. SAVE BATTING SCORECARD
# ============================================================

def save_batting(
    cursor,
    match_id,
    innings_id,
    batter
):

    player_id = as_int(
        first_value(
            batter,
            "id",
            "playerId",
            "player_id"
        )
    )

    if player_id is None:
        return False

    if already_exists(
        cursor,
        "match_batting",
        match_id,
        innings_id,
        player_id
    ):
        return False

    cursor.execute(
        """
        INSERT INTO match_batting
        (
            match_id,
            innings_id,
            player_id,
            player_name,
            balls,
            runs,
            fours,
            sixes,
            strike_rate,
            dismissal
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (
            match_id,
            innings_id,
            player_id,
            first_value(batter, "name", "playerName"),
            as_int(first_value(batter, "balls")),
            as_int(first_value(batter, "runs")),
            as_int(first_value(batter, "fours")),
            as_int(first_value(batter, "sixes")),
            as_decimal(
                first_value(
                    batter,
                    "strkrate",
                    "strikeRate"
                )
            ),
            first_value(
                batter,
                "outdec",
                "dismissal"
            )
        )
    )

    return True


# ============================================================
# 16. SAVE BOWLING SCORECARD
# ============================================================

def save_bowling(
    cursor,
    match_id,
    innings_id,
    bowler
):

    player_id = as_int(
        first_value(
            bowler,
            "id",
            "playerId",
            "player_id"
        )
    )

    if player_id is None:
        return False

    if already_exists(
        cursor,
        "match_bowling",
        match_id,
        innings_id,
        player_id
    ):
        return False

    cursor.execute(
        """
        INSERT INTO match_bowling
        (
            match_id,
            innings_id,
            player_id,
            player_name,
            overs,
            maidens,
            balls,
            runs,
            wickets,
            economy
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (
            match_id,
            innings_id,
            player_id,
            first_value(bowler, "name", "playerName"),
            as_decimal(first_value(bowler, "overs")),
            as_int(first_value(bowler, "maidens")),
            as_int(first_value(bowler, "balls")),
            as_int(first_value(bowler, "runs")),
            as_int(first_value(bowler, "wickets")),
            as_decimal(first_value(bowler, "economy"))
        )
    )

    return True


# ============================================================
# 17. SAVE PARTNERSHIPS
# ============================================================

def save_partnership(
    cursor,
    match_id,
    innings_id,
    partnership
):

    batter1_id = as_int(
        first_value(
            partnership,
            "bat1id",
            "batsman1Id"
        )
    )

    batter2_id = as_int(
        first_value(
            partnership,
            "bat2id",
            "batsman2Id"
        )
    )

    if batter1_id is None or batter2_id is None:
        return False

    cursor.execute(
        """
        SELECT id
        FROM partnerships
        WHERE match_id = %s
          AND innings_id = %s
          AND batsman1_id = %s
          AND batsman2_id = %s
        LIMIT 1
        """,
        (
            match_id,
            innings_id,
            batter1_id,
            batter2_id
        )
    )

    if cursor.fetchone():
        return False

    cursor.execute(
        """
        INSERT INTO partnerships
        (
            match_id,
            innings_id,
            batsman1_id,
            batsman1_name,
            batsman1_runs,
            batsman1_balls,
            batsman2_id,
            batsman2_name,
            batsman2_runs,
            batsman2_balls
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        (
            match_id,
            innings_id,
            batter1_id,
            first_value(
                partnership,
                "bat1name",
                "batsman1Name"
            ),
            as_int(
                first_value(
                    partnership,
                    "bat1runs",
                    "batsman1Runs"
                )
            ),
            as_int(
                first_value(
                    partnership,
                    "bat1balls",
                    "batsman1Balls"
                )
            ),
            batter2_id,
            first_value(
                partnership,
                "bat2name",
                "batsman2Name"
            ),
            as_int(
                first_value(
                    partnership,
                    "bat2runs",
                    "batsman2Runs"
                )
            ),
            as_int(
                first_value(
                    partnership,
                    "bat2balls",
                    "batsman2Balls"
                )
            )
        )
    )

    return True


# ============================================================
# 18. PROCESS SCORECARD
# ============================================================

def process_scorecard(cursor, match_id, payload):

    if not isinstance(payload, dict):
        return (0, 0, 0)

    innings_list = (
        payload.get("scorecard")
        or payload.get("scoreCard")
        or []
    )

    if not isinstance(innings_list, list):
        return (0, 0, 0)

    batting_count = 0
    bowling_count = 0
    partnership_count = 0

    for innings in innings_list:

        if not isinstance(innings, dict):
            continue

        innings_id = as_int(
            first_value(
                innings,
                "inningsid",
                "inningsId",
                "id"
            )
        )

        if innings_id is None:
            continue

        batters = (
            innings.get("batsman")
            or innings.get("batsmen")
            or []
        )

        bowlers = (
            innings.get("bowler")
            or innings.get("bowlers")
            or []
        )

        for batter in (
            batters if isinstance(batters, list) else []
        ):

            if save_batting(
                cursor,
                match_id,
                innings_id,
                batter
            ):
                batting_count += 1

        for bowler in (
            bowlers if isinstance(bowlers, list) else []
        ):

            if save_bowling(
                cursor,
                match_id,
                innings_id,
                bowler
            ):
                bowling_count += 1

        partnership_block = (
            innings.get("partnership") or {}
        )

        if isinstance(partnership_block, dict):

            partnerships = partnership_block.get(
                "partnership",
                []
            )

        else:

            partnerships = partnership_block

        for partnership in (
            partnerships
            if isinstance(partnerships, list)
            else []
        ):

            if save_partnership(
                cursor,
                match_id,
                innings_id,
                partnership
            ):
                partnership_count += 1

    return (
        batting_count,
        bowling_count,
        partnership_count
    )


# ============================================================
# 19. PROCESS SERIES MATCHES
# ============================================================

def process_series(
    connection,
    cursor,
    series_id,
    series_name,
    category,
    archive_year
):

    payload = fetch_series(series_id)

    if payload is None:

        logger.error(
            "No match-list response for series %s",
            series_id
        )

        return 0

    matches = extract_match_records(payload)

    if not matches:

        save_debug_json(
            f"series_{series_id}_{archive_year}",
            payload
        )

        logger.warning(
            "No matches recognized in series %s (%s)",
            series_id,
            series_name
        )

        return 0

    processed = 0

    for match in matches:

        match_obj = unwrap_match(match)

        match_id = as_int(
            first_value(
                match_obj,
                "matchId",
                "id",
                "match_id"
            )
        )

        if match_id is None:
            continue

        match_timestamp = as_timestamp(
            first_value(
                match_obj,
                "startDate",
                "startDt",
                "start_date"
            )
        )

        match_year = (
            timestamp_year(match_timestamp)
            if match_timestamp
            else archive_year
        )

        if (
            match_year is not None
            and not START_YEAR <= match_year <= END_YEAR
        ):
            continue

        try:

            saved_match_id = save_match(
                cursor,
                match_obj,
                fallback_series_id=series_id
            )

            if saved_match_id is None:

                logger.warning(
                    "Could not save match summary %s",
                    match_id
                )

                connection.rollback()
                continue

            details = fetch_match_details(match_id)

            if details:
                save_related_match_entities(
                    cursor,
                    details
                )

            scorecard = fetch_scorecard(match_id)

            if scorecard:

                batting, bowling, partnerships = process_scorecard(
                    cursor,
                    match_id,
                    scorecard
                )

            else:

                batting = 0
                bowling = 0
                partnerships = 0

            connection.commit()

            processed += 1

            logger.info(
                "Match %s processed; batting=%s bowling=%s partnerships=%s",
                match_id,
                batting,
                bowling,
                partnerships
            )

            print(
                f"  Match {match_id}: "
                f"batting +{batting}, "
                f"bowling +{bowling}, "
                f"partnerships +{partnerships}"
            )

        except Exception:

            connection.rollback()

            logger.exception(
                "Failed processing match %s in series %s",
                match_id,
                series_id
            )

        time.sleep(REQUEST_DELAY_SECONDS)

    return processed


# ============================================================
# 20. MAIN WORKFLOW
# ============================================================

def main():

    connection = None
    cursor = None

    series_seen = {}
    total_matches = 0

    try:

        print("=" * 64)

        print(
            f"CRICBUZZ HISTORICAL DATA IMPORT "
            f"({START_YEAR}-{END_YEAR})"
        )

        print("No existing rows will be deleted.")

        print("=" * 64)

        connection = get_connection()
        cursor = connection.cursor()

        # ----------------------------------------------------
        # Fetch each archive category for each year.
        # ----------------------------------------------------

        for category in CATEGORIES:

            for year in range(START_YEAR, END_YEAR + 1):

                print(
                    f"\nFetching archive: "
                    f"category={category}, year={year}"
                )

                payload = fetch_archive(
                    category,
                    year
                )

                if payload is None:

                    logger.warning(
                        "Archive request returned no payload: %s %s",
                        category,
                        year
                    )

                    continue

                records = extract_series_records(payload)

                print(
                    "Series records recognized:",
                    len(records)
                )

                if not records:

                    save_debug_json(
                        f"archive_{category}_{year}",
                        payload
                    )

                    logger.warning(
                        "No series parsed from archive %s/%s",
                        category,
                        year
                    )

                    continue

                for record in records:

                    series_id = as_int(
                        first_value(
                            record,
                            "id",
                            "seriesId",
                            "series_id"
                        )
                    )

                    name = first_value(
                        record,
                        "name",
                        "seriesName",
                        "series_name"
                    )

                    if series_id is None or not name:
                        continue

                    start_date = as_timestamp(
                        first_value(
                            record,
                            "startDt",
                            "startDate",
                            "start_date"
                        )
                    )

                    end_date = as_timestamp(
                        first_value(
                            record,
                            "endDt",
                            "endDate",
                            "end_date"
                        )
                    )

                    match_type = first_value(
                        record,
                        "matchType",
                        "matchFormat",
                        "match_type"
                    )

                    series_seen[
                        (series_id, category)
                    ] = {
                        "name": name,
                        "category": category,
                        "start_date": start_date,
                        "end_date": end_date,
                        "match_type": match_type,
                        "archive_year": year
                    }

                time.sleep(REQUEST_DELAY_SECONDS)

        print(
            "\nTotal distinct series/category entries found:",
            len(series_seen)
        )

        if not series_seen:

            print(
                "No series were parsed. Inspect JSON files in:",
                DEBUG_DIR.resolve()
            )

            print(
                "Check historical_import.log for API errors."
            )

            return

        # ----------------------------------------------------
        # Save series and process matches.
        # ----------------------------------------------------

        for (series_id, category), info in series_seen.items():

            print(
                f"\nProcessing series {series_id}: "
                f"{info['name']} [{category}]"
            )

            try:

                save_series(
                    cursor,
                    series_id,
                    info["name"],
                    info["match_type"]
                )

                save_archive(
                    cursor,
                    series_id,
                    info["name"],
                    category,
                    info["start_date"],
                    info["end_date"]
                )

                connection.commit()

                count = process_series(
                    connection,
                    cursor,
                    series_id,
                    info["name"],
                    category,
                    info["archive_year"]
                )

                total_matches += count

            except Exception:

                connection.rollback()

                logger.exception(
                    "Failed processing series %s",
                    series_id
                )

        print("\n" + "=" * 64)

        print("HISTORICAL IMPORT FINISHED")

        print("Series processed:", len(series_seen))

        print("Matches processed:", total_matches)

        print(
            "Debug responses:",
            DEBUG_DIR.resolve()
        )

        print(

            "Log file:",
            Path("historical_import.log").resolve()
        )

        print("=" * 64)

    except Exception:

        logger.exception(
            "Fatal historical import error"
        )

        if connection:
            connection.rollback()

        raise

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ============================================================
# 21. PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
