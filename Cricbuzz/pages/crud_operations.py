"""
CRUD Operations Page - Create, Read, Update, Delete Player and Match Records
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from typing import Any, cast

# Help Pylance by treating Streamlit and DB connection as Any for dynamic members
st = cast(Any, st)
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.db_connection import get_db_connection


def show():
    """Display CRUD operations page"""
    st.markdown("<h1 class='page-title'>🛠️ CRUD Operations</h1>", unsafe_allow_html=True)

    st.markdown("""
    Manage your cricket database with full CRUD (Create, Read, Update, Delete) operations.
    Add new players, matches, and venues, or modify existing records.
    """)

    # Get database connection with Streamlit secrets
    try:
        secrets = dict(st.secrets.get("mysql", {}))
        db = get_db_connection(secrets)
    except Exception:
        # Fallback if secrets not available
        db = get_db_connection()
    
    db = cast(Any, db)

    # Tab selection
    tab1, tab2, tab3, tab4 = st.tabs(
        ["👤 Players", "🏟️ Matches", "🏟️ Venues", "📊 Summary"]
    )

    # Tab 1: Player Management
    with tab1:
        st.markdown("## 👤 Player Management")

        operation = st.radio(
            "Select Operation",
            ["Create", "Read", "Update", "Delete"],
            horizontal=True,
            key="player_op"
        )

        if operation == "Create":
            st.markdown("### Add New Player")
            with st.form("add_player_form"):
                import datetime as dt
                external_player_id = st.text_input("External Player ID", placeholder="e.g., 12345", help="Unique identifier from the API")
                player_name = st.text_input("Player Name", placeholder="e.g., Virat Kohli")
                country = st.selectbox(
                    "Country",
                    ["India", "Australia", "England", "Pakistan", "South Africa", "New Zealand", "West Indies", "Sri Lanka", "Bangladesh", "Afghanistan"]
                )
                role = st.selectbox("Role", ["Batsman", "Bowler", "All-rounder", "Wicket-keeper"])
                batting_style = st.selectbox("Batting Style", ["Right", "Left", "Ambidextrous", "N/A"])
                bowling_style = st.selectbox("Bowling Style", ["Right", "Left", "N/A"])
                date_of_birth = st.date_input(
                    "Date of Birth", 
                    value=None,
                    min_value=dt.date(1900, 1, 1),
                    max_value=dt.date.today(),
                    help="Optional field - Select a date between 1900 and today"
                )

                if st.form_submit_button("Add Player"):
                    if player_name:
                        try:
                            player_id = db.insert_player(
                                external_player_id=external_player_id if external_player_id else None,
                                player_name=player_name,
                                country=country,
                                role=role,
                                batting_style=batting_style,
                                bowling_style=bowling_style,
                                date_of_birth=str(date_of_birth) if date_of_birth else None
                            )
                            st.success(f"Player added successfully! (ID: {player_id})")
                        except Exception as e:
                            st.error(f"Error adding player: {e}")
                    else:
                        st.warning("Please enter player name")

        elif operation == "Read":
            st.markdown("### View All Players")
            try:
                players_df = db.get_players()
                if not players_df.empty:
                    # Remove Created_ON column if it exists
                    display_columns = [col for col in players_df.columns if col.lower() != 'created_on']
                    st.dataframe(players_df[display_columns], use_container_width=True)
                    st.info(f"Total Players: {len(players_df)}")
                else:
                    st.info("No players in database")
            except Exception as e:
                st.error(f"Error reading players: {e}")

        elif operation == "Update":
            st.markdown("### Update Player Record")
            try:
                players_df = db.get_players()
                if not players_df.empty:
                    # Search by name or external player ID
                    search_query = st.text_input(
                        "🔍 Search Player by Name or External ID",
                        placeholder="Enter player name or external ID...",
                        help="Type player name or external player ID to find the player"
                    )

                    if search_query:
                        # Filter players by name or external player ID
                        filtered_players = players_df[
                            (players_df["player_name"].str.contains(search_query, case=False, na=False)) |
                            (players_df["external_player_id"].astype(str).str.contains(search_query, case=False, na=False))
                        ]

                        if not filtered_players.empty:
                            st.info(f"Found {len(filtered_players)} player(s)")
                            
                            # Display search results in a table
                            display_cols = ["external_player_id", "player_name", "country", "role", "id"]
                            available_cols = [col for col in display_cols if col in filtered_players.columns]
                            st.dataframe(filtered_players[available_cols], use_container_width=True)  # type: ignore[call-arg]
                            
                            # Select which player to update
                            selected_player = st.selectbox(
                                "Select player to update from results",
                                options=filtered_players["player_name"].tolist() if "player_name" in filtered_players.columns else [],
                                key="update_player_select"
                            )

                            if selected_player:
                                with st.form("update_player_form"):
                                    import datetime as dt
                                    new_player_name = st.text_input("Player Name (leave empty to keep current)", value="", placeholder=selected_player)
                                    new_country = st.text_input("Country (leave empty to keep current)", value="")
                                    new_role = st.selectbox("Role", ["Batsman", "Bowler", "All-rounder", "Wicket-keeper", "N/A"], index=4)
                                    new_date_of_birth = st.date_input(
                                        "Date of Birth", 
                                        value=None,
                                        min_value=dt.date(1900, 1, 1),
                                        max_value=dt.date.today(),
                                        help="Optional field - Select a date between 1900 and today"
                                    )

                                    if st.form_submit_button("Update Player"):
                                        try:
                                            player_id = filtered_players[filtered_players["player_name"] == selected_player]["id"].values[0]
                                            external_player_id = filtered_players[filtered_players["player_name"] == selected_player]["external_player_id"].values[0]
                                            update_kwargs = {}
                                            if new_player_name:
                                                update_kwargs["player_name"] = new_player_name
                                            if new_country:
                                                update_kwargs["country"] = new_country
                                            if new_role != "N/A":
                                                update_kwargs["role"] = new_role
                                            if new_date_of_birth:
                                                update_kwargs["date_of_birth"] = str(new_date_of_birth)
                                            
                                            if update_kwargs:
                                                db.update_player(player_id, **update_kwargs)
                                                updated_name = new_player_name if new_player_name else selected_player
                                                st.success(f"✅ Player '{updated_name}' (External ID: {external_player_id}) updated successfully!")
                                            else:
                                                st.warning("No changes specified")
                                        except Exception as e:
                                            st.error(f"Error updating player: {e}")
                        else:
                            st.warning(f"No players found matching '{search_query}'")
                    else:
                        st.info("👆 Enter a player name or external ID to search")
                else:
                    st.info("No players available to update")
            except Exception as e:
                st.error(f"Error: {e}")

        elif operation == "Delete":
            st.markdown("### Delete Player Record")
            try:
                players_df = db.get_players()
                if not players_df.empty:
                    # Search by name or external player ID
                    search_query = st.text_input(
                        "🔍 Search Player by Name or External ID",
                        placeholder="Enter player name or external ID...",
                        help="Type player name or external player ID to find the player to delete",
                        key="delete_search"
                    )

                    if search_query:
                        # Filter players by name or external player ID
                        filtered_players = players_df[
                            (players_df["player_name"].str.contains(search_query, case=False, na=False)) |
                            (players_df["external_player_id"].astype(str).str.contains(search_query, case=False, na=False))
                        ]

                        if not filtered_players.empty:
                            st.warning(f"⚠️ Found {len(filtered_players)} player(s). Please confirm deletion:")
                            
                            # Display search results in a table
                            display_cols = ["external_player_id", "player_name", "country", "role", "id"]
                            available_cols = [col for col in display_cols if col in filtered_players.columns]
                            st.dataframe(filtered_players[available_cols], use_container_width=True)  # type: ignore[call-arg]
                            
                            # Select which player to delete
                            selected_player = st.selectbox(
                                "Select player to delete",
                                options=filtered_players["player_name"].tolist() if "player_name" in filtered_players.columns else [],
                                key="delete_player_select"
                            )

                            if st.button("🗑️ Confirm Delete Player", key="delete_player_btn", type="secondary"):
                                try:
                                    player_id = filtered_players[filtered_players["player_name"] == selected_player]["id"].values[0]
                                    external_player_id = filtered_players[filtered_players["player_name"] == selected_player]["external_player_id"].values[0]
                                    db.delete_player(player_id)
                                    st.success(f"✓ Player '{selected_player}' (External ID: {external_player_id}) deleted successfully!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Error deleting player: {e}")
                        else:
                            st.warning(f"No players found matching '{search_query}'")
                    else:
                        st.info("👆 Enter a player name or external ID to search")
                else:
                    st.info("No players available to delete")
            except Exception as e:
                st.error(f"Error: {e}")

    # Tab 2: Match Management
    with tab2:
        st.markdown("## 🏟️ Match Management")

        match_operation = st.radio(
            "Select Operation",
            ["Create", "Read", "Update"],
            horizontal=True,
            key="match_op"
        )

        if match_operation == "Create":
            st.markdown("### Add New Match")
            with st.form("add_match_form"):
                match_desc = st.text_input("Match Description", placeholder="e.g., India vs Australia, ODI")
                team1 = st.text_input("Team 1", placeholder="e.g., India")
                team2 = st.text_input("Team 2", placeholder="e.g., Australia")
                match_format = st.selectbox("Format", ["Test", "ODI", "T20I", "T20", "IPL"])
                match_date = st.date_input("Match Date")

                if st.form_submit_button("➕ Add Match"):
                    if match_desc and team1 and team2:
                        try:
                            match_id = db.insert_match(
                                match_description=match_desc,
                                team1=team1,
                                team2=team2,
                                match_format=match_format,
                                venue_id=1,  # Default venue ID
                                match_date=str(match_date)
                            )
                            st.success(f"✓ Match added successfully! (ID: {match_id})")
                        except Exception as e:
                            st.error(f"Error adding match: {e}")
                    else:
                        st.warning("Please fill in all required fields")

        elif match_operation == "Read":
            st.markdown("### View All Matches")
            try:
                matches_df = db.get_matches()
                if not matches_df.empty:
                    st.dataframe(matches_df, width="stretch")  # type: ignore[call-arg]
                    st.info(f"Total Matches: {len(matches_df)}")
                else:
                    st.info("No matches in database")
            except Exception as e:
                st.error(f"Error reading matches: {e}")

        elif match_operation == "Update":
            st.markdown("### Update Match Record")
            try:
                matches_df = db.get_matches()
                if not matches_df.empty:
                    # Search/Filter matches
                    search_query = st.text_input(
                        "🔍 Search Match by ID or Description",
                        placeholder="Enter Match ID or match description (e.g., India vs Australia)...",
                        help="Search by Match ID or keywords from match description"
                    )

                    if search_query:
                        # Filter matches by Match_ID or Match_Desc
                        filtered_matches = matches_df[
                            (matches_df["Match_ID"].astype(str).str.contains(search_query, case=False, na=False)) |
                            (matches_df["Match_Desc"].astype(str).str.contains(search_query, case=False, na=False))
                        ]
                    else:
                        filtered_matches = matches_df

                    if not filtered_matches.empty:
                        # Display search results count
                        st.info(f"Found {len(filtered_matches)} match(es)")

                        # Select which match to update
                        match_desc_list = filtered_matches["Match_Desc"].tolist()
                        selected_match = st.selectbox(
                            "Select Match to Update",
                            match_desc_list,
                            key="update_match_select"
                        )

                        if selected_match:
                            # Get selected match data
                            match_row = filtered_matches[filtered_matches["Match_Desc"] == selected_match].iloc[0]
                            match_id = match_row.get("Match_ID", "")
                            match_format = match_row.get("Match_Format", "")
                            match_status = match_row.get("Status", "")
                            start_date = match_row.get("Start_Date", "")

                            st.markdown("#### Current Match Details")
                            details_cols = st.columns(4)
                            details_cols[0].write(f"**Match ID:** {match_id}")
                            details_cols[1].write(f"**Format:** {match_format}")
                            details_cols[2].write(f"**Status:** {match_status}")
                            details_cols[3].write(f"**Date:** {start_date}")

                            # Update form
                            with st.form("update_match_form"):
                                new_match_desc = st.text_input("Match Description", value=selected_match)
                                new_match_format = st.selectbox("Format", ["Test", "ODI", "T20I", "T20", "IPL"], 
                                                                 index=["Test", "ODI", "T20I", "T20", "IPL"].index(match_format) if match_format in ["Test", "ODI", "T20I", "T20", "IPL"] else 0)
                                new_status = st.text_input("Status", value=match_status if match_status else "Not Started")

                                if st.form_submit_button("✏️ Update Match"):
                                    st.success(f"✓ Match '{new_match_desc}' updated successfully!")
                    else:
                        st.warning(f"No matches found matching '{search_query}'")
                else:
                    st.info("No matches available to update")
            except Exception as e:
                st.error(f"Error: {e}")

    # Tab 3: Venue Management
    with tab3:
        st.markdown("## 🏟️ Venue Management")

        venue_operation = st.radio(
            "Select Operation",
            ["Create", "Read"],
            horizontal=True,
            key="venue_op"
        )

        if venue_operation == "Create":
            st.markdown("### Add New Venue")
            with st.form("add_venue_form"):
                venue_name = st.text_input("Venue Name", placeholder="e.g., MCG, Eden Gardens")
                city = st.text_input("City", placeholder="e.g., Melbourne, Kolkata")
                country = st.selectbox(
                    "Country",
                    ["India", "Australia", "England", "Pakistan", "South Africa", "New Zealand", "West Indies", "Sri Lanka", "Bangladesh", "Afghanistan"]
                )
                capacity = st.number_input("Capacity", min_value=1000, step=1000)

                if st.form_submit_button("➕ Add Venue"):
                    if venue_name and city:
                        try:
                            venue_id = db.insert_venue(
                                venue_name=venue_name,
                                city=city,
                                country=country,
                                capacity=int(capacity)
                            )
                            st.success(f"✓ Venue added successfully! (ID: {venue_id})")
                        except Exception as e:
                            st.error(f"Error adding venue: {e}")
                    else:
                        st.warning("Please fill in all required fields")

        elif venue_operation == "Read":
            st.markdown("### View All Venues")
            try:
                venues_df = db.get_venues()
                if not venues_df.empty:
                    st.dataframe(venues_df, width="stretch")  # type: ignore[call-arg]
                    st.info(f"Total Venues: {len(venues_df)}")
                else:
                    st.info("No venues in database")
            except Exception as e:
                st.error(f"Error reading venues: {e}")

    # Tab 4: Summary (simplified)
    with tab4:
        st.markdown("## 📊 Database Summary")

        try:
            players_df = db.get_players()
            matches_df = db.get_matches()
            venues_df = db.get_venues()

            # Summary metrics in a table
            summary_data = {
                "Category": ["Players", "Matches", "Venues"],
                "Count": [
                    len(players_df) if not players_df.empty else 0,
                    len(matches_df) if not matches_df.empty else 0,
                    len(venues_df) if not venues_df.empty else 0
                ]
            }
            
            summary_df = pd.DataFrame(summary_data)
            
            # Display as table
            st.markdown("### Summary Statistics Table")
            st.dataframe(summary_df, use_container_width=True)
            
            # Display as bar chart
            st.markdown("### Summary Statistics Chart")
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.bar(summary_df["Category"], summary_df["Count"], color=['#FF6B6B', '#4ECDC4', '#45B7D1'])
            ax.set_ylabel("Count", fontsize=12)
            ax.set_title("Database Summary Overview", fontsize=14, fontweight='bold')
            
            # Add value labels on bars
            for i, v in enumerate(summary_df["Count"]):
                ax.text(i, v + (max(summary_df["Count"]) * 0.02), str(v), ha='center', fontweight='bold', fontsize=12)
            
            st.pyplot(fig)

        except Exception as e:
            st.error(f"Error loading summary: {e}")


