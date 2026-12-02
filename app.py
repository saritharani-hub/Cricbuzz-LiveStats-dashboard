import streamlit as st
from db_connection import get_connection
from datetime import datetime


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="Cricbuzz LiveStats",
    page_icon="🏏",
    layout="wide"
)


# ==========================================================
# DATABASE HELPER FUNCTIONS
# ==========================================================

def read_data(query, params=None):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params or ())
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def execute_query(query, params=None):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()
        cursor.execute(query, params or ())
        connection.commit()
        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def show_records(rows, empty_message="No records found."):
    """Display database records without Pandas."""
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.info(empty_message)


def safe_value(value, fallback="Not available"):
    return fallback if value is None or value == "" else value

def format_timestamp(value):
    if value is None or value == "":
        return "Not available"

    try:
        timestamp = int(value)

        if timestamp > 100000000000:
            timestamp = timestamp / 1000

        return datetime.fromtimestamp(timestamp).strftime(
            "%d %B %Y, %I:%M %p"
        )

    except (ValueError, TypeError, OSError, OverflowError):
        return str(value)



# ==========================================================
# SIDEBAR NAVIGATION
# ==========================================================

st.sidebar.title("🏏 Cricbuzz LiveStats")

page = st.sidebar.selectbox(
    "Choose a section",
    [
        "Live Scores",
        "Player Stats",
        "SQL Analytics",
        "CRUD Operations"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Python • Streamlit • MySQL")

show_debug = st.sidebar.checkbox("Show debug information")


# ==========================================================
# PAGE 1: LIVE SCORES
# ==========================================================

if page == "Live Scores":

    st.title("🏏 Cricbuzz Live Match Dashboard")

    st.caption(
        "Match and scorecard information stored in your MySQL database."
    )

    try:
        matches = read_data("""
            SELECT
                m.match_id,
                m.series_id,
                m.match_desc,
                m.match_type,
                m.state,
                m.status,
                m.start_date,
                s.series_name,
                t1.team_name AS team1_name,
                t2.team_name AS team2_name,
                v.venue_name,
                v.city
            FROM matches m
            LEFT JOIN series s ON m.series_id = s.series_id
            LEFT JOIN teams t1 ON m.team1_id = t1.team_id
            LEFT JOIN teams t2 ON m.team2_id = t2.team_id
            LEFT JOIN venues v ON m.venue_id = v.venue_id
            ORDER BY m.start_date DESC
        """)

        st.metric("Matches stored", len(matches))

        if matches:

            match_labels = {
                row["match_id"]: (
                    f'{safe_value(row["team1_name"], "Team 1")} vs '
                    f'{safe_value(row["team2_name"], "Team 2")} — '
                    f'{safe_value(row["match_desc"], "Match")} '
                    f'(ID: {row["match_id"]})'
                )
                for row in matches
            }

            selected_match_id = st.selectbox(
                "Select a match",
                list(match_labels.keys()),
                format_func=lambda match_id: match_labels[match_id]
            )

            match = next(
                row for row in matches
                if row["match_id"] == selected_match_id
            )

            st.header(
                f'{safe_value(match["team1_name"], "Team 1")} vs '
                f'{safe_value(match["team2_name"], "Team 2")}'
            )

            left, right = st.columns(2)

            with left:
                st.subheader("Match Information")
                st.write("**Description:**", safe_value(match["match_desc"]))
                st.write("**Format:**", safe_value(match["match_type"]))
                st.write("**Venue:**", safe_value(match["venue_name"]))
                st.write("**City:**", safe_value(match["city"]))

            with right:
                st.subheader("Series Information")
                st.write("**Series:**", safe_value(match["series_name"]))
                st.write("**State:**", safe_value(match["state"]))
                st.write("**Status:**", safe_value(match["status"]))
                st.write(
                    "**Start date:**",
                    format_timestamp(match["start_date"])
                )



            st.info(
                "These are stored database records. Live score refresh depends "
                "on a working Cricbuzz API connection and available API quota."
            )

            st.divider()

            # BATTING SCORECARD

            st.subheader("🏏 Batting Scorecard")

            batting = read_data("""
                SELECT
                    innings_id,
                    player_name,
                    runs,
                    balls,
                    fours,
                    sixes,
                    strike_rate,
                    dismissal
                FROM match_batting
                WHERE match_id = %s
                ORDER BY innings_id, runs DESC
            """, (selected_match_id,))

            innings_ids = sorted({
                row["innings_id"] for row in batting
                if row["innings_id"] is not None
            })

            if batting:
                for innings_id in innings_ids:
                    st.markdown(f"**Innings {innings_id}**")

                    show_records([
                        {
                            key: value
                            for key, value in row.items()
                            if key != "innings_id"
                        }
                        for row in batting
                        if row["innings_id"] == innings_id
                    ])
            else:
                st.info(
                    "No batting scorecard is stored for this match."
                )

            st.divider()

            # BOWLING SCORECARD

            st.subheader("🎯 Bowling Scorecard")

            bowling = read_data("""
                SELECT
                    innings_id,
                    player_name,
                    overs,
                    maidens,
                    runs,
                    wickets,
                    economy
                FROM match_bowling
                WHERE match_id = %s
                ORDER BY innings_id, wickets DESC
            """, (selected_match_id,))

            bowling_innings = sorted({
                row["innings_id"] for row in bowling
                if row["innings_id"] is not None
            })

            if bowling:
                for innings_id in bowling_innings:
                    st.markdown(f"**Innings {innings_id}**")

                    show_records([
                        {
                            key: value
                            for key, value in row.items()
                            if key != "innings_id"
                        }
                        for row in bowling
                        if row["innings_id"] == innings_id
                    ])
            else:
                st.info(
                    "No bowling scorecard is stored for this match."
                )

            st.divider()

            # PARTNERSHIPS

            st.subheader("🤝 Partnerships")

            partnerships = read_data("""
                SELECT
                    innings_id,
                    batsman1_name,
                    batsman1_runs,
                    batsman1_balls,
                    batsman2_name,
                    batsman2_runs,
                    batsman2_balls
                FROM partnerships
                WHERE match_id = %s
                ORDER BY innings_id
            """, (selected_match_id,))

            show_records(
                partnerships,
                "No partnership data is stored for this match."
            )

            if show_debug:
                st.write({
                    "selected_match_id": selected_match_id,
                    "batting_rows": len(batting),
                    "bowling_rows": len(bowling),
                    "partnership_rows": len(partnerships)
                })

        else:
            st.warning("No matches are stored in the database.")

    except Exception as error:
        st.error(f"Live Scores page error: {error}")


# ==========================================================
# PAGE 2: PLAYER STATS
# ==========================================================

elif page == "Player Stats":

    st.title("🏏 Player Statistics")

    st.write(
        "Search for a player to view batting and bowling performance."
    )

    try:
        search_name = st.text_input(
            "Enter player name",
            placeholder="Example: Virat Kohli"
        )

        if search_name.strip():

            search_pattern = f"%{search_name.strip()}%"

            players = read_data("""
                SELECT DISTINCT player_id, player_name
                FROM players
                WHERE player_name LIKE %s

                UNION

                SELECT DISTINCT player_id, player_name
                FROM match_batting
                WHERE player_name LIKE %s

                UNION

                SELECT DISTINCT player_id, player_name
                FROM match_bowling
                WHERE player_name LIKE %s

                ORDER BY player_name
            """, (
                search_pattern,
                search_pattern,
                search_pattern
            ))

            if players:

                player_options = {
                    f'{row["player_name"]} (ID: {row["player_id"]})':
                    row["player_id"]
                    for row in players
                }

                selected_player = st.selectbox(
                    "Select player",
                    list(player_options.keys())
                )

                player_id = player_options[selected_player]

                st.divider()

                # PLAYER PROFILE

                st.subheader("👤 Player Profile")

                profile = read_data("""
                    SELECT
                        player_id,
                        player_name,
                        full_name,
                        team_name,
                        batting_style,
                        bowling_style,
                        playing_role,
                        birth_place,
                        international_team
                    FROM players
                    WHERE player_id = %s
                """, (player_id,))

                if profile:

                    player = profile[0]

                    left, right = st.columns(2)

                    with left:
                        st.write(
                            "**Player name:**",
                            safe_value(player["player_name"])
                        )
                        st.write(
                            "**Full name:**",
                            safe_value(player["full_name"])
                        )
                        st.write(
                            "**Team:**",
                            safe_value(player["team_name"])
                        )
                        st.write(
                            "**Role:**",
                            safe_value(player["playing_role"])
                        )

                    with right:
                        st.write(
                            "**Batting style:**",
                            safe_value(player["batting_style"])
                        )
                        st.write(
                            "**Bowling style:**",
                            safe_value(player["bowling_style"])
                        )
                        st.write(
                            "**Birth place:**",
                            safe_value(player["birth_place"])
                        )
                        st.write(
                            "**International team:**",
                            safe_value(player["international_team"])
                        )

                else:
                    st.info(
                        "Player profile is not available in the players "
                        "table. Match performance records are shown below."
                    )

                st.divider()

                # BATTING CAREER STATISTICS

                st.subheader("🏏 Batting Career Statistics")

                batting_stats = read_data("""
                    SELECT
                        COUNT(DISTINCT match_id) AS matches,
                        COUNT(*) AS innings,
                        COALESCE(SUM(runs), 0) AS total_runs,
                        COALESCE(MAX(runs), 0) AS highest_score,
                        COALESCE(SUM(balls), 0) AS total_balls,
                        COALESCE(SUM(fours), 0) AS total_fours,
                        COALESCE(SUM(sixes), 0) AS total_sixes,
                        COALESCE(AVG(strike_rate), 0) AS average_strike_rate
                    FROM match_batting
                    WHERE player_id = %s
                """, (player_id,))

                batting = batting_stats[0]

                c1, c2, c3, c4 = st.columns(4)

                c1.metric("Matches", batting["matches"])
                c2.metric("Innings", batting["innings"])
                c3.metric("Total Runs", batting["total_runs"])
                c4.metric("Highest Score", batting["highest_score"])

                c5, c6, c7, c8 = st.columns(4)

                c5.metric("Balls Faced", batting["total_balls"])
                c6.metric("Fours", batting["total_fours"])
                c7.metric("Sixes", batting["total_sixes"])
                c8.metric(
                    "Average Strike Rate",
                    round(float(batting["average_strike_rate"] or 0), 2)
                )

                # BATTING MATCH RECORDS

                st.markdown("**Match-wise Batting Performance**")

                batting_records = read_data("""
                    SELECT
                        match_id,
                        innings_id,
                        runs,
                        balls,
                        fours,
                        sixes,
                        strike_rate,
                        dismissal
                    FROM match_batting
                    WHERE player_id = %s
                    ORDER BY match_id DESC
                """, (player_id,))

                show_records(
                    batting_records,
                    "No batting records found for this player."
                )

                st.divider()

                # BOWLING CAREER STATISTICS

                st.subheader("🎯 Bowling Career Statistics")

                bowling_stats = read_data("""
                    SELECT
                        COUNT(DISTINCT match_id) AS matches,
                        COUNT(*) AS innings,
                        COALESCE(SUM(wickets), 0) AS total_wickets,
                        COALESCE(SUM(runs), 0) AS runs_conceded,
                        COALESCE(SUM(maidens), 0) AS total_maidens,
                        COALESCE(AVG(economy), 0) AS average_economy
                    FROM match_bowling
                    FROM match_bowling
                    WHERE player_id = %s
                """, (player_id,))

                bowling = bowling_stats[0]

                b1, b2, b3 = st.columns(3)

                b1.metric("Matches", bowling["matches"])
                b2.metric("Innings", bowling["innings"])
                b3.metric("Total Wickets", bowling["total_wickets"])

                b4, b5, b6 = st.columns(3)

                b4.metric("Runs Conceded", bowling["runs_conceded"])
                b5.metric("Maidens", bowling["total_maidens"])
                b6.metric(
                    "Average Economy",
                    round(float(bowling["average_economy"] or 0), 2)
                )

                # BOWLING MATCH RECORDS

                st.markdown("**Match-wise Bowling Performance**")

                bowling_records = read_data("""
                    SELECT
                        match_id,
                        innings_id,
                        overs,
                        maidens,
                        balls,
                        runs,
                        wickets,
                        economy
                    FROM match_bowling
                    WHERE player_id = %s
                    ORDER BY match_id DESC
                """, (player_id,))

                show_records(
                    bowling_records,
                    "No bowling records found for this player."
                )

            else:
                st.warning("No matching player found.")

        else:
            st.info("Enter a player name to search.")

    except Exception as error:
        st.error(f"Player Stats page error: {error}")


# ==========================================================
# PAGE 3: SQL ANALYTICS
# ==========================================================

elif page == "SQL Analytics":

    st.title("📊 Cricket SQL Analytics")

    st.write(
        "Explore cricket statistics using SQL queries "
        "from your Cricbuzz database."
    )

    # ======================================================
    # SQL QUERY COLLECTION
    # ======================================================

    analytics_queries = {

        "Database Overview": """
            SELECT
                (SELECT COUNT(*) FROM matches) AS total_matches,
                (SELECT COUNT(*) FROM players) AS player_profiles,
                (SELECT COUNT(*) FROM teams) AS total_teams,
                (SELECT COUNT(*) FROM venues) AS total_venues
        """,

        "Top 10 Run Scorers": """
            SELECT
                player_id,
                player_name,
                SUM(runs) AS total_runs
            FROM match_batting
            GROUP BY player_id, player_name
            ORDER BY total_runs DESC
            LIMIT 10
        """,

        "Top 10 Wicket Takers": """
            SELECT
                player_id,
                player_name,
                SUM(wickets) AS total_wickets
            FROM match_bowling
            GROUP BY player_id, player_name
            ORDER BY total_wickets DESC
            LIMIT 10
        """,

        "Highest Individual Scores": """
            SELECT
                player_name,
                match_id,
                innings_id,
                runs,
                balls,
                fours,
                sixes,
                strike_rate
            FROM match_batting
            ORDER BY runs DESC
            LIMIT 10
        """,

        "Best Bowling Figures": """
            SELECT
                player_name,
                match_id,
                innings_id,
                wickets,
                runs,
                overs,
                economy
            FROM match_bowling
            ORDER BY wickets DESC, runs ASC
            LIMIT 10
        """,

        "Matches by Format": """
            SELECT
                match_type,
                COUNT(*) AS total_matches
            FROM matches
            GROUP BY match_type
            ORDER BY total_matches DESC
        """,

        "Matches by State": """
            SELECT
                state,
                COUNT(*) AS total_matches
            FROM matches
            GROUP BY state
            ORDER BY total_matches DESC
        """,

        "Team List": """
            SELECT
                team_id,
                team_name,
                team_short_name,
                country
            FROM teams
            ORDER BY team_name
        """,

        "Venue List": """
            SELECT
                venue_id,
                venue_name,
                city,
                country,
                capacity
            FROM venues
            ORDER BY venue_name
        """,

        "Series List": """
            SELECT
                series_id,
                series_name,
                match_type
            FROM series
            ORDER BY series_name
        """,

        "Player Profiles by Team": """
            SELECT
                team_name,
                COUNT(*) AS player_count
            FROM players
            GROUP BY team_name
            ORDER BY player_count DESC
        """,

        "Batting Runs by Player": """
            SELECT
                player_name,
                SUM(runs) AS total_runs,
                SUM(fours) AS total_fours,
                SUM(sixes) AS total_sixes
            FROM match_batting
            GROUP BY player_id, player_name
            ORDER BY total_runs DESC
            LIMIT 20
        """,

        "Bowling Economy Leaders": """
            SELECT
                player_name,
                ROUND(AVG(economy), 2) AS average_economy,
                SUM(wickets) AS total_wickets
            FROM match_bowling
            GROUP BY player_id, player_name
            HAVING SUM(wickets) > 0
            ORDER BY average_economy ASC
            LIMIT 20
        """,

        "Matches with Venue Details": """
            SELECT
                m.match_id,
                m.match_desc,
                m.match_type,
                t1.team_name AS team1,
                t2.team_name AS team2,
                v.venue_name,
                v.city
            FROM matches m
            LEFT JOIN teams t1
                ON m.team1_id = t1.team_id
            LEFT JOIN teams t2
                ON m.team2_id = t2.team_id
            LEFT JOIN venues v
                ON m.venue_id = v.venue_id
            ORDER BY m.start_date DESC
            LIMIT 50
        """,

        "Recent Matches": """
            SELECT
                match_id,
                match_desc,
                match_type,
                start_date,
                state,
                status
            FROM matches
            ORDER BY start_date DESC
            LIMIT 20
        """
    }

    # ======================================================
    # SELECT ANALYSIS
    # ======================================================

    selected_analysis = st.selectbox(
        "Select an SQL Analysis",
        list(analytics_queries.keys())
    )

    # ======================================================
    # RUN SQL QUERY
    # ======================================================

    if st.button("▶ Run SQL Query", type="primary"):

        try:

            query = analytics_queries[selected_analysis]

            result = read_data(query)

            st.subheader(selected_analysis)

            if result:

                show_records(result)

                st.success(
                    f"Query completed successfully. "
                    f"Rows returned: {len(result)}"
                )

            else:

                st.info("The query returned no records.")

            # DISPLAY SQL QUERY

            if show_debug:

                st.subheader("SQL Query")

                st.code(
                    query,
                    language="sql"
                )

        except Exception as error:

            st.error(
                f"SQL Analytics Error: {error}"
            )


# ==========================================================
# PAGE 4: CRUD OPERATIONS
# ==========================================================
# ==========================================================
# PAGE 4: CRUD OPERATIONS
# ==========================================================

elif page == "CRUD Operations":

    st.title("🛠️ Player CRUD Operations")
    st.write("View, add, update, and delete player profile records.")

    crud_action = st.selectbox(
        "Choose an operation",
        ["View Players", "Add Player", "Update Player", "Delete Player"]
    )

    # ------------------------------------------------------
    # VIEW PLAYERS
    # ------------------------------------------------------

    if crud_action == "View Players":

        st.subheader("📋 Player Records")

        search_name = st.text_input(
            "Search player by name",
            key="view_player_search"
        )

        query = """
            SELECT
                player_id,
                player_name,
                full_name,
                batting_style,
                bowling_style,
                playing_role,
                birth_place,
                international_team,
                team_name
            FROM players
        """

        if search_name.strip():
            query += " WHERE player_name LIKE %s OR full_name LIKE %s"
            search_pattern = f"%{search_name.strip()}%"
            rows = read_data(
                query + " ORDER BY player_name",
                (search_pattern, search_pattern)
            )
        else:
            rows = read_data(query + " ORDER BY player_name")

        st.write(f"Records found: {len(rows)}")
        show_records(rows, "No player profiles found.")

    # ------------------------------------------------------
    # ADD PLAYER
    # ------------------------------------------------------

    elif crud_action == "Add Player":

        st.subheader("➕ Add New Player")

        with st.form("add_player_form"):

            player_id = st.number_input(
                "Player ID",
                min_value=1,
                step=1,
                key="add_player_id"
            )

            player_name = st.text_input("Player Name")
            full_name = st.text_input("Full Name")
            batting_style = st.text_input("Batting Style")
            bowling_style = st.text_input("Bowling Style")
            playing_role = st.text_input("Playing Role")
            birth_place = st.text_input("Birth Place")
            international_team = st.text_input("International Team")
            team_name = st.text_input("Team Name")

            submitted = st.form_submit_button("Add Player")

            if submitted:

                if not player_name.strip():
                    st.error("Player Name is required.")

                else:
                    try:
                        execute_query(
                            """
                            INSERT INTO players (
                                player_id,
                                player_name,
                                full_name,
                                batting_style,
                                bowling_style,
                                playing_role,
                                birth_place,
                                international_team,
                                team_name
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                int(player_id),
                                player_name.strip(),
                                full_name.strip() or None,
                                batting_style.strip() or None,
                                bowling_style.strip() or None,
                                playing_role.strip() or None,
                                birth_place.strip() or None,
                                international_team.strip() or None,
                                team_name.strip() or None
                            )
                        )

                        st.success("Player added successfully!")

                    except Exception as error:
                        st.error(f"Unable to add player: {error}")

    # ------------------------------------------------------
    # UPDATE PLAYER
    # ------------------------------------------------------

    elif crud_action == "Update Player":

        st.subheader("✏️ Update Player Details")

        player_rows = read_data(
            """
            SELECT player_id, player_name
            FROM players
            ORDER BY player_name
            """
        )

        if not player_rows:
            st.info("No player profiles are available to update.")

        else:

            player_options = {
                f"{row['player_name']} (ID: {row['player_id']})":
                row["player_id"]
                for row in player_rows
            }

            selected_player = st.selectbox(
                "Select Player",
                list(player_options.keys())
            )

            selected_id = player_options[selected_player]

            player_data = read_data(
                """
                SELECT *
                FROM players
                WHERE player_id = %s
                """,
                (selected_id,)
            )

            if player_data:

                current = player_data[0]

                with st.form("update_player_form"):

                    new_player_name = st.text_input(
                        "Player Name",
                        value=safe_value(current.get("player_name"), "")
                    )

                    new_full_name = st.text_input(
                        "Full Name",
                        value=safe_value(current.get("full_name"), "")
                    )

                    new_batting_style = st.text_input(
                        "Batting Style",
                        value=safe_value(current.get("batting_style"), "")
                    )

                    new_bowling_style = st.text_input(
                        "Bowling Style",
                        value=safe_value(current.get("bowling_style"), "")
                    )

                    new_playing_role = st.text_input(
                        "Playing Role",
                        value=safe_value(current.get("playing_role"), "")
                    )

                    new_birth_place = st.text_input(
                        "Birth Place",
                        value=safe_value(current.get("birth_place"), "")
                    )

                    new_international_team = st.text_input(
                        "International Team",
                        value=safe_value(
                            current.get("international_team"), ""
                        )
                    )

                    new_team_name = st.text_input(
                        "Team Name",
                        value=safe_value(current.get("team_name"), "")
                    )

                    update_submitted = st.form_submit_button(
                        "Update Player"
                    )

                    if update_submitted:

                        if not new_player_name.strip():
                            st.error("Player Name cannot be empty.")

                        else:
                            try:
                                execute_query(
                                    """
                                    UPDATE players
                                    SET
                                        player_name = %s,
                                        full_name = %s,
                                        batting_style = %s,
                                        bowling_style = %s,
                                        playing_role = %s,
                                        birth_place = %s,
                                        international_team = %s,
                                        team_name = %s
                                    WHERE player_id = %s
                                    """,
                                    (
                                        new_player_name.strip(),
                                        new_full_name.strip() or None,
                                        new_batting_style.strip() or None,
                                        new_bowling_style.strip() or None,
                                        new_playing_role.strip() or None,
                                        new_birth_place.strip() or None,
                                        new_international_team.strip() or None,
                                        new_team_name.strip() or None,
                                        selected_id
                                    )
                                )

                                st.success("Player updated successfully!")

                            except Exception as error:
                                st.error(f"Unable to update player: {error}")

    # ------------------------------------------------------
    # DELETE PLAYER
    # ------------------------------------------------------

    elif crud_action == "Delete Player":

        st.subheader("🗑️ Delete Player Profile")

        st.warning(
            "Deleting a player profile may affect related records "
            "if your database has foreign-key constraints. "
            "This operation only targets the players table; "
            "it does not intentionally delete match batting or bowling data."
        )

        player_rows = read_data(
            """
            SELECT player_id, player_name
            FROM players
            ORDER BY player_name
            """
        )

        if not player_rows:
            st.info("No player profiles are available to delete.")

        else:

            player_options = {
                f"{row['player_name']} (ID: {row['player_id']})":
                row["player_id"]
                for row in player_rows
            }

            selected_player = st.selectbox(
                "Select Player to Delete",
                list(player_options.keys()),
                key="delete_player_select"
            )

            selected_id = player_options[selected_player]

            confirm_delete = st.checkbox(
                "I understand that I am deleting this player profile."
            )

            if st.button("Delete Player", type="primary"):

                if not confirm_delete:
                    st.error("Please confirm before deleting.")

                else:
                    try:
                        execute_query(
                            """
                            DELETE FROM players
                            WHERE player_id = %s
                            """,
                            (selected_id,)
                        )

                        st.success("Player profile deleted successfully!")
                        st.rerun()

                    except Exception as error:
                        st.error(f"Unable to delete player: {error}")
    # ==========================================================
    # DASHBOARD FOOTER
    # ==========================================================

    st.divider()

    st.markdown(
        """
        <div style="text-align:center;">
            <p>🏏 Cricbuzz LiveStats — Real-Time Cricket Insights</p>
            <p>Developed using Python, Streamlit and MySQL</p>
        </div>
        """,
        unsafe_allow_html=True
    )