import streamlit as st
import pandas as pd

from db_connection import get_connection


st.set_page_config(
    page_title="Cricket Player Statistics",
    page_icon="🏏",
    layout="wide"
)

st.title("🏏 Cricket Player Statistics")
st.write("Search players and explore their batting and bowling performance.")

# --------------------------------------------------
# DATABASE FUNCTION
# --------------------------------------------------

def run_query(query, params=None):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params or ())
        records = cursor.fetchall()
        return pd.DataFrame(records)

    finally:
        if cursor:
            cursor.close()
        connection.close()


# --------------------------------------------------
# PLAYER SEARCH
# --------------------------------------------------

st.header("🔍 Search for a Player")

with st.form("player_search_form"):
    player_name = st.text_input(
        "Enter player name",
        placeholder="e.g. Agni Chopra, Virat Kohli"
    )

    search_button = st.form_submit_button("🔍 Search")

if search_button:

    if not player_name.strip():
        st.warning("Please enter a player name.")

    else:

        try:
            # Search all three tables.
            players = run_query(
                """
                SELECT player_id, player_name
                FROM players
                WHERE player_name LIKE %s

                UNION

                SELECT player_id, player_name
                FROM match_batting
                WHERE player_name LIKE %s

                UNION

                SELECT player_id, player_name
                FROM match_bowling
                WHERE player_name LIKE %s
                """,
                (
                    f"%{player_name.strip()}%",
                    f"%{player_name.strip()}%",
                    f"%{player_name.strip()}%"
                )
            )

            if players.empty:
                st.warning("No player found. Try another name.")

            else:

                selected_player = players.iloc[0]
                player_id = int(selected_player["player_id"])
                actual_name = selected_player["player_name"]

                st.success(f"Player found: {actual_name}")

                st.subheader("👤 Player Profile")

                profile = run_query(
                    """
                    SELECT *
                    FROM players
                    WHERE player_id = %s
                    """,
                    (player_id,)
                )

                if not profile.empty:
                    st.dataframe(
                        profile,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info(
                        "Profile details are not available in the "
                        "players table. Match performance records exist."
                    )

                # --------------------------------------
                # BATTING STATISTICS
                # --------------------------------------

                st.divider()
                st.subheader("🏏 Career Batting Statistics")

                batting = run_query(
                    """
                    SELECT
                        COUNT(*) AS innings,
                        SUM(runs) AS total_runs,
                        SUM(balls) AS balls_faced,
                        SUM(fours) AS total_fours,
                        SUM(sixes) AS total_sixes,
                        ROUND(AVG(strike_rate), 2) AS average_strike_rate,
                        MAX(runs) AS highest_score
                    FROM match_batting
                    WHERE player_id = %s
                    """,
                    (player_id,)
                )

                if not batting.empty and batting.iloc[0]["innings"]:

                    stats = batting.iloc[0]

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Innings", int(stats["innings"] or 0))
                    c2.metric("Total Runs", int(stats["total_runs"] or 0))
                    c3.metric("Highest Score", int(stats["highest_score"] or 0))

                    c4, c5, c6 = st.columns(3)
                    c4.metric("Balls Faced", int(stats["balls_faced"] or 0))
                    c5.metric("Fours", int(stats["total_fours"] or 0))
                    c6.metric("Sixes", int(stats["total_sixes"] or 0))

                    st.metric(
                        "Average Strike Rate",
                        float(stats["average_strike_rate"] or 0)
                    )

                else:
                    st.info("No batting statistics available.")

                batting_details = run_query(
                    """
                    SELECT
                        match_id,
                        runs,
                        balls,
                        fours,
                        sixes,
                        strike_rate,
                        dismissal
                    FROM match_batting
                    WHERE player_id = %s
                    ORDER BY match_id DESC
                    """,
                    (player_id,)
                )

                st.write("**Match-wise Batting Performance**")

                if not batting_details.empty:
                    st.dataframe(
                        batting_details,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No match-wise batting records found.")

                # --------------------------------------
                # BOWLING STATISTICS
                # --------------------------------------

                st.divider()
                st.subheader("🎯 Career Bowling Statistics")

                bowling = run_query(
                    """
                    SELECT
                        COUNT(*) AS innings,
                        SUM(wickets) AS total_wickets,
                        SUM(runs) AS runs_conceded,
                        SUM(balls) AS balls_bowled,
                        SUM(maidens) AS total_maidens,
                        ROUND(AVG(economy), 2) AS average_economy
                    FROM match_bowling
                    WHERE player_id = %s
                    """,
                    (player_id,)
                )

                if not bowling.empty and bowling.iloc[0]["innings"]:

                    stats = bowling.iloc[0]

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Bowling Innings", int(stats["innings"] or 0))
                    c2.metric("Total Wickets", int(stats["total_wickets"] or 0))
                    c3.metric("Runs Conceded", int(stats["runs_conceded"] or 0))

                    c4, c5, c6 = st.columns(3)
                    c4.metric("Balls Bowled", int(stats["balls_bowled"] or 0))
                    c5.metric("Maidens", int(stats["total_maidens"] or 0))
                    c6.metric("Average Economy", float(stats["average_economy"] or 0))

                else:
                    st.info("No bowling statistics available.")

                bowling_details = run_query(
                    """
                    SELECT
                        match_id,
                        overs,
                        maidens,
                        runs,
                        wickets,
                        economy
                    FROM match_bowling
                    WHERE player_id = %s
                    ORDER BY match_id DESC
                    """,
                    (player_id,)
                )

                st.write("**Match-wise Bowling Performance**")

                if not bowling_details.empty:
                    st.dataframe(
                        bowling_details,
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No match-wise bowling records found.")

        except Exception as error:
            st.error(f"Player statistics error: {error}")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption("Cricbuzz LiveStats | Cricket Player Statistics")
