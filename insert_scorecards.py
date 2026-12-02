import os
import requests
import mysql.connector
from dotenv import load_dotenv

# --------------------------------------------------
# Load environment variables
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

# --------------------------------------------------
# MySQL connection
# --------------------------------------------------

def get_connection():

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("MYSQL_PASSWORD"),
        database="cricbuzz_db"
    )


# --------------------------------------------------
# API headers
# --------------------------------------------------

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}


# --------------------------------------------------
# Get match IDs from database
# --------------------------------------------------

connection = get_connection()
cursor = connection.cursor()

cursor.execute("""
    SELECT match_id
    FROM matches
    WHERE state = 'complete'
       OR state = 'complete '
       OR status LIKE '%won%'
       OR status LIKE '%tied%'
       OR status LIKE '%draw%'
""")

match_ids = [row[0] for row in cursor.fetchall()]

print("Total matches found:", len(match_ids))


# --------------------------------------------------
# Clear old scorecard data
# --------------------------------------------------

cursor.execute("DELETE FROM match_batting")
cursor.execute("DELETE FROM match_bowling")
cursor.execute("DELETE FROM partnerships")

connection.commit()

print("Old scorecard data cleared.")


# --------------------------------------------------
# Insert scorecard data
# --------------------------------------------------

batting_inserted = 0
bowling_inserted = 0
partnerships_inserted = 0

for match_id in match_ids:

    print("\nProcessing match:", match_id)

    url = f"https://{API_HOST}/mcenter/v1/{match_id}/scard"

    try:

        response = requests.get(
            url,
            headers=headers,
            timeout=60
        )

        if response.status_code != 200:

            print(
                "API error:",
                response.status_code,
                match_id
            )

            continue

        data = response.json()

        scorecards = data.get("scorecard", [])

        if not scorecards:

            print("No scorecard found.")
            continue


        # --------------------------------------------------
        # Process each innings
        # --------------------------------------------------

        for innings in scorecards:

            innings_id = innings.get("inningsid")


            # ==================================================
            # BATTING
            # ==================================================

            batsmen = innings.get("batsman", [])

            for batsman in batsmen:

                player_id = batsman.get("id")
                player_name = batsman.get("name")

                balls = batsman.get("balls", 0)
                runs = batsman.get("runs", 0)
                fours = batsman.get("fours", 0)
                sixes = batsman.get("sixes", 0)

                strike_rate = batsman.get("strkrate", 0)

                dismissal = batsman.get("outdec", "")

                try:
                    strike_rate = float(strike_rate)
                except:
                    strike_rate = 0


                cursor.execute("""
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
                    VALUES
                    (
                        %s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s
                    )
                """, (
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
                ))

                batting_inserted += 1


            # ==================================================
            # BOWLING
            # ==================================================

            bowlers = innings.get("bowler", [])

            for bowler in bowlers:

                player_id = bowler.get("id")
                player_name = bowler.get("name")

                overs_text = str(
                    bowler.get("overs", "0")
                )

                maidens = bowler.get("maidens", 0)
                balls = bowler.get("balls", 0)
                runs = bowler.get("runs", 0)
                wickets = bowler.get("wickets", 0)

                economy_text = str(
                    bowler.get("economy", "0")
                )


                try:
                    overs = float(overs_text)
                except:
                    overs = 0

                try:
                    economy = float(economy_text)
                except:
                    economy = 0


                cursor.execute("""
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
                    VALUES
                    (
                        %s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s
                    )
                """, (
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
                ))

                bowling_inserted += 1


            # ==================================================
            # PARTNERSHIPS
            # ==================================================

            partnership_data = innings.get(
                "partnership",
                {}
            )

            partnership_list = partnership_data.get(
                "partnership",
                []
            )


            for partnership in partnership_list:

                batsman1_id = partnership.get("bat1id")
                batsman1_name = partnership.get("bat1name")

                batsman1_runs = partnership.get(
                    "bat1runs",
                    0
                )

                batsman1_balls = partnership.get(
                    "bat1balls",
                    0
                )


                batsman2_id = partnership.get("bat2id")
                batsman2_name = partnership.get("bat2name")

                batsman2_runs = partnership.get(
                    "bat2runs",
                    0
                )

                batsman2_balls = partnership.get(
                    "bat2balls",
                    0
                )


                partnership_runs = partnership.get(
                    "totalruns",
                    0
                )

                partnership_balls = partnership.get(
                    "totalballs",
                    0
                )


                cursor.execute("""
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
                        batsman2_balls,
                        partnership_runs,
                        partnership_balls
                    )
                    VALUES
                    (
                        %s,%s,%s,%s,%s,%s,
                        %s,%s,%s,%s,%s,%s
                    )
                """, (
                    match_id,
                    innings_id,
                    batsman1_id,
                    batsman1_name,
                    batsman1_runs,
                    batsman1_balls,
                    batsman2_id,
                    batsman2_name,
                    batsman2_runs,
                    batsman2_balls,
                    partnership_runs,
                    partnership_balls
                ))

                partnerships_inserted += 1


        connection.commit()

        print("Successfully processed:", match_id)


    except Exception as e:

        print(
            "ERROR processing match",
            match_id,
            ":",
            e
        )


# --------------------------------------------------
# Final result
# --------------------------------------------------

cursor.close()
connection.close()

print("\n===================================")
print("SCORECARD INSERTION COMPLETED")
print("===================================")

print("Batting records inserted:",
      batting_inserted)

print("Bowling records inserted:",
      bowling_inserted)

print("Partnership records inserted:",
      partnerships_inserted)