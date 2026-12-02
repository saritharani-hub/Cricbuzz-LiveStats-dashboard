
import os
import time
import requests
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")

YEARS = range(2020, 2026)

CATEGORIES = [
    "international",
    "league",
    "domestic",
    "women"
]

if not API_KEY or not API_HOST:
    raise ValueError(
        "Missing RAPIDAPI_KEY or RAPIDAPI_HOST in your .env file."
    )

BASE_URL = f"https://{API_HOST}"

HEADERS = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

# ============================================================
# DATABASE CONNECTION
# ============================================================

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password=MYSQL_PASSWORD,
    database="cricbuzz_db"
)

cursor = connection.cursor()

try:

    # ========================================================
    # CREATE TABLE IF IT DOES NOT EXIST
    # ========================================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS series_archive (
            series_id BIGINT NOT NULL,
            series_name VARCHAR(255) NOT NULL,
            category VARCHAR(50) NOT NULL,
            start_date BIGINT NULL,
            end_date BIGINT NULL,
            PRIMARY KEY (series_id, category)
        )
    """)

    connection.commit()

    # ========================================================
    # LOAD ONE YEAR AND CATEGORY
    # ========================================================

    def load_series(year, category):

        url = f"{BASE_URL}/series/v1/archives/{category}"

        params = {
            "year": str(year)
        }

        print()
        print("-" * 60)
        print(f"Loading {category.upper()} series for {year}")
        print("-" * 60)

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                params=params,
                timeout=30
            )
        except requests.RequestException as error:
            print("Request failed:", error)
            return 0

        print("Status code:", response.status_code)

        # Stop the complete loading process if quota is exhausted.
        if response.status_code == 429:
            print("API quota/rate limit reached.")
            return -1

        if response.status_code != 200:
            print("API error:", response.text[:500])
            return 0

        try:
            data = response.json()
        except ValueError:
            print("API response was not valid JSON.")
            return 0

        series_groups = data.get("seriesMapProto", [])

        if not isinstance(series_groups, list):
            print("Unexpected API response format.")
            return 0

        processed = 0

        for group in series_groups:

            if not isinstance(group, dict):
                continue

            series_list = group.get("series", [])

            for item in series_list:

                if not isinstance(item, dict):
                    continue

                series_id = item.get("id")
                series_name = item.get("name")

                # Correct Cricbuzz archive response fields.
                start_date = item.get("startDt")
                end_date = item.get("endDt")

                if series_id is None or series_name is None:
                    continue

                try:
                    series_id = int(series_id)
                    start_date = (
                        int(start_date)
                        if start_date is not None else None
                    )
                    end_date = (
                        int(end_date)
                        if end_date is not None else None
                    )
                except (TypeError, ValueError):
                    print(
                        "Skipping invalid series record:",
                        series_name
                    )
                    continue

                cursor.execute("""
                    INSERT INTO series_archive (
                        series_id,
                        series_name,
                        category,
                        start_date,
                        end_date
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        series_name = VALUES(series_name),
                        start_date = VALUES(start_date),
                        end_date = VALUES(end_date)
                """, (
                    series_id,
                    series_name,
                    category,
                    start_date,
                    end_date
                ))

                processed += 1

        # Save each successful year/category batch.
        connection.commit()

        print(
            f"Records processed for {year} - {category}: "
            f"{processed}"
        )

        return processed

    # ========================================================
    # LOAD HISTORICAL SERIES
    # ========================================================

    total_loaded = 0
    quota_exhausted = False

    for year in YEARS:

        for category in CATEGORIES:

            count = load_series(year, category)

            if count == -1:
                quota_exhausted = True
                break

            total_loaded += count

            # Small delay between API calls.
            time.sleep(1)

        if quota_exhausted:
            print()
            print("Loading stopped because HTTP 429 was returned.")
            break

    # ========================================================
    # VERIFY DATABASE
    # ========================================================

    print()
    print("=" * 60)
    print("SERIES ARCHIVE LOADING SUMMARY")
    print("=" * 60)

    print("Records processed this run:", total_loaded)

    cursor.execute("""
        SELECT
            COUNT(*) AS total_series,
            SUM(start_date IS NULL) AS missing_start_dates,
            SUM(end_date IS NULL) AS missing_end_dates
        FROM series_archive
    """)

    result = cursor.fetchone()

    print("Total records:", result[0])
    print("Missing start dates:", result[1] or 0)
    print("Missing end dates:", result[2] or 0)

    # Show counts by year for records with dates.
    cursor.execute("""
        SELECT
            YEAR(FROM_UNIXTIME(start_date / 1000)) AS series_year,
            COUNT(*) AS series_count
        FROM series_archive
        WHERE start_date IS NOT NULL
        GROUP BY YEAR(FROM_UNIXTIME(start_date / 1000))
        ORDER BY series_year
    """)

    print()
    print("Series count by start year:")

    for row in cursor.fetchall():
        print(row)

    if quota_exhausted:
        print()
        print(
            "Some records may still need repair. "
            "Run the verification query again after resolving the quota."
        )

finally:

    cursor.close()
    connection.close()

    print()
    print("Database connection closed.")
