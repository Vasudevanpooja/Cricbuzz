# """
# Player Statistics Page
# Uses real database tables only
# """

# # pyright: reportUnknownMemberType=false
# import streamlit as st
# import pandas as pd
# from typing import Any, cast

# st = cast(Any, st)

# import sys
# import os
# sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# from utils.db_connection import get_db_connection


# def show():
#     st.markdown("<h1 class='page-title'>📊 Player Statistics</h1>", unsafe_allow_html=True)

#     # Get database connection with Streamlit secrets
#     try:
#         secrets = dict(st.secrets.get("mysql", {}))
#         db = get_db_connection(secrets)
#     except Exception:
#         # Fallback if secrets not available
#         db = get_db_connection()
    
#     db = cast(Any, db)

#     tab1, tab2, tab3, tab4, tab5 = st.tabs(
#         ["🧍 Players", "🏏 Batting", "🎯 Bowling", "🔁 Innings", "🤝 Partnerships"]
#     )

#     # -----------------------------
#     # TAB 1: PLAYERS
#     # -----------------------------
#     with tab1:
#         st.subheader("All Players")

#         try:
#             df = db.execute_query("SELECT * FROM players ORDER BY player_name")
#             st.dataframe(df)
#             st.info(f"Total players: {len(df)}")
#         except Exception as e:
#             st.error(f"Error loading players: {e}")

#     # -----------------------------
#     # TAB 2: BATTING
#     # -----------------------------
#     with tab2:
#         st.subheader("Batting Statistics")

#         try:
#             query = """
#                 SELECT 
#                     player_name,
#                     COUNT(*) AS innings_played,
#                     SUM(runs) AS total_runs,
#                     ROUND(AVG(runs), 2) AS average_runs,
#                     ROUND(AVG(strike_rate), 2) AS avg_strike_rate
#                 FROM batting_stats
#                 GROUP BY player_name
#                 ORDER BY total_runs DESC
#             """
#             df = db.execute_query(query)
#             df.insert(0, "Rank", range(1, len(df) + 1))
#             st.dataframe(df)

#         except Exception as e:
#             st.error(f"Error loading batting stats: {e}")

#     # -----------------------------
#     # TAB 3: BOWLING
#     # -----------------------------
#     with tab3:
#         st.subheader("Bowling Statistics")

#         try:
#             query = """
#                 SELECT 
#                     player_name,
#                     COUNT(*) AS innings_bowled,
#                     SUM(wickets) AS total_wickets,
#                     ROUND(AVG(economy), 2) AS avg_economy,
#                     ROUND(AVG(overs), 2) AS avg_overs
#                 FROM bowling_stats
#                 GROUP BY player_name
#                 ORDER BY total_wickets DESC
#             """
#             df = db.execute_query(query)
#             df.insert(0, "Rank", range(1, len(df) + 1))
#             st.dataframe(df)

#         except Exception as e:
#             st.error(f"Error loading bowling stats: {e}")

#     # -----------------------------
#     # TAB 4: INNINGS
#     # -----------------------------
#     with tab4:
#         st.subheader("Innings Records")

#         try:
#             query = """
#                 SELECT 
#                     external_match_id,
#                     innings_id,
#                     batting_team,
#                     bowling_team,
#                     runs,
#                     wickets,
#                     overs
#                 FROM innings
#                 ORDER BY external_match_id, innings_id
#             """
#             df = db.execute_query(query)
#             st.dataframe(df)
#             st.info(f"Total innings: {len(df)}")

#         except Exception as e:
#             st.error(f"Error loading innings: {e}")

#     # -----------------------------
#     # TAB 5: PARTNERSHIPS
#     # -----------------------------
#     with tab5:
#         st.subheader("Batting Partnerships")

#         try:
#             query = """
#                 SELECT 
#                     player1,
#                     player2,
#                     COUNT(*) AS partnerships,
#                     SUM(runs) AS total_runs,
#                     ROUND(AVG(runs), 2) AS avg_runs
#                 FROM batting_partnerships
#                 GROUP BY player1, player2
#                 ORDER BY total_runs DESC
#             """
#             df = db.execute_query(query)
#             df.insert(0, "Rank", range(1, len(df) + 1))
#             st.dataframe(df)

#         except Exception as e:
#             st.error(f"Error loading partnerships: {e}")

#     # -----------------------------
#     # SUMMARY
#     # -----------------------------
#     st.markdown("---")
#     st.subheader("📈 Database Summary")

#     try:
#         col1, col2, col3, col4 = st.columns(4)

#         with col1:
#             c = db.execute_query("SELECT COUNT(*) AS cnt FROM players")
#             st.metric("Players", int(c.iloc[0, 0]))

#         with col2:
#             c = db.execute_query("SELECT COUNT(*) AS cnt FROM matches")
#             st.metric("Matches", int(c.iloc[0, 0]))

#         with col3:
#             c = db.execute_query("SELECT COUNT(*) AS cnt FROM innings")
#             st.metric("Innings", int(c.iloc[0, 0]))

#         with col4:
#             c = db.execute_query("SELECT COUNT(*) AS cnt FROM batting_partnerships")
#             st.metric("Partnerships", int(c.iloc[0, 0]))

#     except Exception as e:
#         st.warning(f"Could not load summary: {e}")













"""
Player Statistics Page (No Tabs)
- Search player + donut chart
- Show all players
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from typing import Any, cast

st = cast(Any, st)

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.db_connection import get_db_connection


def show():
    st.markdown("<h1 class='page-title'>📊 Player Statistics</h1>", unsafe_allow_html=True)

    # -------------------------
    # DB CONNECTION
    # -------------------------
    try:
        secrets = dict(st.secrets.get("mysql", {}))
        db = get_db_connection(secrets)
    except Exception:
        db = get_db_connection()

    db = cast(Any, db)

    # =========================================================
    # SECTION 1: SEARCH PLAYER + DONUT CHART
    # =========================================================
    st.subheader("🔍 Search Player")

    player_name = st.text_input("Enter Player Name")

    if st.button("Search Player"):

        if player_name.strip() == "":
            st.warning("Please enter a player name")
        else:
            try:
                # -------------------------
                # PLAYER DETAILS
                # -------------------------
                player_query = f"""
                    SELECT ID, Player_ID, Player_Name, Country, Role, Batting_Style, Bowling_Style, DOB
                    FROM players
                    WHERE player_name LIKE '%{player_name}%'
                """
                player_df = db.execute_query(player_query)

                if len(player_df) == 0:
                    st.error("No player found")
                else:
                    st.success("Player Found")
                    st.dataframe(player_df)

                    # -------------------------
                    # BATTING STATS
                    # -------------------------
                    batting_query = f"""
                        SELECT
                            COUNT(*) AS innings_batted,
                            SUM(runs) AS total_runs,
                            ROUND(AVG(strike_rate), 2) AS avg_strike_rate,
                            ROUND(SUM(runs) / NULLIF(COUNT(*),0), 2) AS avg_runs
                        FROM batting_stats
                        WHERE player_name LIKE '%{player_name}%'
                    """
                    batting_df = db.execute_query(batting_query)

                    raw_innings_batted = batting_df.iloc[0]["innings_batted"]
                    raw_runs = batting_df.iloc[0]["total_runs"]
                    raw_avg_strike_rate = batting_df.iloc[0]["avg_strike_rate"]
                    raw_avg_runs = batting_df.iloc[0]["avg_runs"]

                    innings_batted = int(raw_innings_batted) if pd.notna(raw_innings_batted) else 0
                    runs = int(raw_runs) if pd.notna(raw_runs) else 0
                    avg_strike_rate = float(raw_avg_strike_rate) if pd.notna(raw_avg_strike_rate) else 0.0
                    avg_runs = float(raw_avg_runs) if pd.notna(raw_avg_runs) else 0.0

                    # -------------------------
                    # BOWLING STATS
                    # -------------------------
                    bowling_query = f"""
                        SELECT
                            COUNT(*) AS innings_bowled,
                            SUM(wickets) AS total_wickets,
                            ROUND(AVG(economy), 2) AS avg_economy,
                            ROUND(AVG(overs), 2) AS avg_overs
                        FROM bowling_stats
                        WHERE player_name LIKE '%{player_name}%'
                    """
                    bowling_df = db.execute_query(bowling_query)

                    raw_innings_bowled = bowling_df.iloc[0]["innings_bowled"]
                    raw_wickets = bowling_df.iloc[0]["total_wickets"]
                    raw_avg_economy = bowling_df.iloc[0]["avg_economy"]
                    raw_avg_overs = bowling_df.iloc[0]["avg_overs"]

                    innings_bowled = int(raw_innings_bowled) if pd.notna(raw_innings_bowled) else 0
                    wickets = int(raw_wickets) if pd.notna(raw_wickets) else 0
                    avg_economy = float(raw_avg_economy) if pd.notna(raw_avg_economy) else 0.0
                    avg_overs = float(raw_avg_overs) if pd.notna(raw_avg_overs) else 0.0

                    # -------------------------
                    # MATCHES PLAYED (from matches + appearances)
                    # -------------------------
                    matches_query = f"""
                        SELECT COUNT(DISTINCT m.Match_ID) AS matches_played
                        FROM matches m
                        WHERE m.Match_ID IN (
                            SELECT DISTINCT Match_ID FROM batting_stats WHERE player_name LIKE '%{player_name}%'
                            UNION
                            SELECT DISTINCT Match_ID FROM bowling_stats WHERE player_name LIKE '%{player_name}%'
                        )
                    """
                    matches_df = db.execute_query(matches_query)
                    raw_matches_played = matches_df.iloc[0]["matches_played"]
                    matches = int(raw_matches_played) if pd.notna(raw_matches_played) else 0

                    # -------------------------
                    # DONUT CHART
                    # -------------------------
                    st.subheader("📊 Player Performance")

                    # Show underlying data for batting/bowling/matches
                    st.markdown("**Batting details**")
                    st.dataframe(batting_df)

                    st.markdown("**Bowling details**")
                    st.dataframe(bowling_df)

                    st.markdown("**Matches played details**")
                    st.dataframe(matches_df)

                    values = [matches, runs, wickets]
                    labels = ["Matches", "Runs", "Wickets"]

                    if sum(values) == 0:
                        st.info("No performance data available for this player to show statistics.")
                    else:
                        fig, ax = plt.subplots(figsize=(10, 5))
                        ax.barh(labels, values, color=['#FF6B6B', '#4ECDC4', '#45B7D1'])
                        ax.set_xlabel("Total Count")
                        ax.set_title("Player Performance Statistics")
                        
                        # Add value labels on bars
                        for i, v in enumerate(values):
                            ax.text(v + (max(values) * 0.02), i, str(v), va='center', fontweight='bold')
                        
                        st.pyplot(fig)

                    # -------------------------
                    # SUMMARY METRICS
                    # -------------------------
                    col1, col2, col3, col4 = st.columns(4)

                    col1.metric("Matches", matches)
                    col2.metric("Runs", runs)
                    col3.metric("Wickets", wickets)
                    col4.metric("Innings Batting", innings_batted)

                    st.write("---")
                    col5, col6, col7, col8 = st.columns(4)
                    col5.metric("Innings Bowling", innings_bowled)
                    col6.metric("Avg Strike Rate", avg_strike_rate)
                    col7.metric("Avg Batting Runs", avg_runs)
                    col8.metric("Avg Economy", avg_economy)

            except Exception as e:
                st.error(f"Error: {e}")

    # =========================================================
    # SECTION 2: ALL PLAYERS TABLE
    # =========================================================
    st.markdown("---")
    st.subheader("📋 All Player Details")

    if "show_all_players" not in st.session_state:
        st.session_state.show_all_players = False

    if st.button("Show All Players"):
        st.session_state.show_all_players = True

    if st.session_state.show_all_players:
        try:
            df = db.execute_query("SELECT ID, Player_ID, Player_Name, Country, Role, Batting_Style, Bowling_Style, DOB FROM players ORDER BY player_name")

            # Filters
            country_options = sorted(df["Country"].dropna().unique())
            batting_options = sorted(df["Batting_Style"].dropna().unique())
            bowling_options = sorted(df["Bowling_Style"].dropna().unique())

            selected_countries = st.multiselect("Filter by Country", country_options, key="country_filter")
            selected_batting = st.multiselect("Filter by Batting Style", batting_options, key="batting_filter")
            selected_bowling = st.multiselect("Filter by Bowling Style", bowling_options, key="bowling_filter")

            filtered_df = df
            if selected_countries:
                filtered_df = filtered_df[filtered_df["Country"].isin(selected_countries)]
            if selected_batting:
                filtered_df = filtered_df[filtered_df["Batting_Style"].isin(selected_batting)]
            if selected_bowling:
                filtered_df = filtered_df[filtered_df["Bowling_Style"].isin(selected_bowling)]

            st.dataframe(filtered_df)
            st.info(f"Total players shown: {len(filtered_df)}")

            if st.button("Hide All Players"):
                st.session_state.show_all_players = False
                st.experimental_rerun()

        except Exception as e:
            st.error(f"Error loading players: {e}")
    else:
        st.info("Click 'Show All Players' to load and filter players")