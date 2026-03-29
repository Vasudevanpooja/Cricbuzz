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
                    st.dataframe(players_df[display_columns], width='stretch')  # type: ignore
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
                            st.dataframe(filtered_players[available_cols], width='stretch')  # type: ignore[call-arg]
                            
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
                                    new_batting_style = st.selectbox("Batting Style", ["Right", "Left", "Ambidextrous", "N/A"], index=3)
                                    new_bowling_style = st.selectbox("Bowling Style", ["Right", "Left", "N/A"], index=2)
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
                                            if new_batting_style != "N/A":
                                                update_kwargs["batting_style"] = new_batting_style
                                            if new_bowling_style != "N/A":
                                                update_kwargs["bowling_style"] = new_bowling_style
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
                            st.dataframe(filtered_players[available_cols], width='stretch')  # type: ignore[call-arg]
                            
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
            ["Create", "Read", "Update", "Delete"],
            horizontal=True,
            key="match_op"
        )

        if match_operation == "Create":
            st.markdown("### Add New Match")
            with st.form("add_match_form"):
                import datetime as dt
                
                col1, col2 = st.columns(2)
                with col1:
                    external_match_id = st.text_input("Match ID (External)", placeholder="e.g., 108811")
                    external_series_id = st.text_input("Series ID (External)", placeholder="e.g., 9107")
                    match_desc = st.text_input("Match Description", placeholder="e.g., 5th Test")
                with col2:
                    external_venue_id = st.text_input("Venue ID (External)", placeholder="e.g., 34")
                    match_format = st.selectbox("Format", ["Test", "ODI", "T20I", "T20", "IPL"])
                    team1 = st.text_input("Team 1", placeholder="e.g., England")
                
                col3, col4 = st.columns(2)
                with col3:
                    team2 = st.text_input("Team 2", placeholder="e.g., Australia")
                    status = st.text_input("Status", placeholder="e.g., Australia won by 5 wkts")
                with col4:
                    match_date = st.date_input("Match Date")
                    match_time = st.time_input("Match Time", value=dt.time(0, 0))

                if st.form_submit_button("➕ Add Match"):
                    if match_desc and match_format:
                        try:
                            # Combine date and time
                            match_datetime = dt.datetime.combine(match_date, match_time)
                            
                            match_id = db.insert_match(
                                match_description=match_desc,
                                match_format=match_format.upper(),
                                team1=team1 if team1 else None,
                                team2=team2 if team2 else None,
                                external_match_id=external_match_id if external_match_id else None,
                                external_series_id=external_series_id if external_series_id else None,
                                external_venue_id=external_venue_id if external_venue_id else None,
                                status=status if status else None,
                                match_date=str(match_datetime)
                            )
                            st.success(f"✓ Match added successfully! (ID: {match_id})")
                        except Exception as e:
                            st.error(f"Error adding match: {e}")
                    else:
                        st.warning("Please fill in Match Description and Format")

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
                        # Filter matches by match_id or match_desc
                        filtered_matches = matches_df[
                            (matches_df["match_id"].astype(str).str.contains(search_query, case=False, na=False)) |
                            (matches_df["match_desc"].astype(str).str.contains(search_query, case=False, na=False))
                        ]
                    else:
                        filtered_matches = matches_df

                    if not filtered_matches.empty:
                        # Display search results count
                        st.info(f"Found {len(filtered_matches)} match(es)")

                        # Select which match to update
                        match_desc_list = filtered_matches["match_desc"].tolist()
                        selected_match = st.selectbox(
                            "Select Match to Update",
                            match_desc_list,
                            key="update_match_select"
                        )

                        if selected_match:
                            # Get selected match data
                            match_row = filtered_matches[filtered_matches["match_desc"] == selected_match].iloc[0]
                            match_id = match_row.get("id", "")
                            match_match_id = match_row.get("match_id", "")
                            series_id = match_row.get("series_id", "")
                            venue_id = match_row.get("venue_id", "")
                            match_format = match_row.get("match_format", "")
                            match_status = match_row.get("status", "")
                            start_date = match_row.get("start_date", "")

                            st.markdown("#### Current Match Details")
                            details_cols = st.columns(4)
                            details_cols[0].write(f"**Match ID:** {match_match_id}")
                            details_cols[1].write(f"**Series ID:** {series_id}")
                            details_cols[2].write(f"**Venue ID:** {venue_id}")
                            details_cols[3].write(f"**Format:** {match_format}")

                            # Update form
                            with st.form("update_match_form"):
                                import datetime as dt
                                
                                col1, col2 = st.columns(2)
                                with col1:
                                    new_match_id = st.text_input("Match ID (External)", value=str(match_match_id) if match_match_id else "")
                                    new_series_id = st.text_input("Series ID (External)", value=str(series_id) if series_id else "")
                                    new_venue_id = st.text_input("Venue ID (External)", value=str(venue_id) if venue_id else "")
                                with col2:
                                    new_match_format = st.selectbox("Format", ["TEST", "ODI", "T20I", "T20", "IPL"], 
                                                                     index=["TEST", "ODI", "T20I", "T20", "IPL"].index(match_format.upper()) if match_format and match_format.upper() in ["TEST", "ODI", "T20I", "T20", "IPL"] else 0)
                                    new_match_desc = st.text_input("Match Description", value=selected_match)
                                    new_status = st.text_input("Status", value=match_status if match_status else "Not Started", placeholder="e.g., Team A won by 5 wkts")
                                
                                st.markdown("**Team & Date Information**")
                                col3, col4 = st.columns(2)
                                with col3:
                                    new_match_date = st.date_input("Match Date", value=None)
                                    new_match_time = st.time_input("Match Time", value=dt.time(0, 0))
                                with col4:
                                    st.write("")  # Spacer
                                    st.write("")  # Spacer
                                    st.write("")  # Spacer

                                if st.form_submit_button("✏️ Update Match"):
                                    try:
                                        update_kwargs = {}
                                        if new_match_desc and new_match_desc != selected_match:
                                            update_kwargs["match_desc"] = new_match_desc
                                        if new_match_format and new_match_format != match_format:
                                            update_kwargs["match_format"] = new_match_format
                                        if new_status and new_status != match_status:
                                            update_kwargs["status"] = new_status
                                        if new_series_id and str(new_series_id) != str(series_id):
                                            update_kwargs["series_id"] = new_series_id
                                        if new_venue_id and str(new_venue_id) != str(venue_id):
                                            update_kwargs["venue_id"] = new_venue_id
                                        
                                        # Handle date/time update
                                        if new_match_date:
                                            match_datetime = dt.datetime.combine(new_match_date, new_match_time)
                                            start_date_ts = int(match_datetime.timestamp() * 1000)  # Convert to milliseconds
                                            update_kwargs["start_date"] = start_date_ts
                                        
                                        if update_kwargs:
                                            db.update_match(match_id, **update_kwargs)
                                            st.success(f"✓ Match '{new_match_desc}' updated successfully!")
                                        else:
                                            st.info("No changes made")
                                    except Exception as e:
                                        st.error(f"Error updating match: {e}")
                    else:
                        st.warning(f"No matches found matching '{search_query}'")
                else:
                    st.info("No matches available to update")
            except Exception as e:
                st.error(f"Error: {e}")

        elif match_operation == "Delete":
            st.markdown("### Delete Match Record")
            try:
                matches_df = db.get_matches()
                if not matches_df.empty:
                    # Search/Filter matches
                    search_query = st.text_input(
                        "🔍 Search Match to Delete by ID or Description",
                        placeholder="Enter Match ID or match description...",
                        help="Search by Match ID or keywords from match description"
                    )

                    if search_query:
                        # Filter matches by match_id or match_desc
                        filtered_matches = matches_df[
                            (matches_df["match_id"].astype(str).str.contains(search_query, case=False, na=False)) |
                            (matches_df["match_desc"].astype(str).str.contains(search_query, case=False, na=False))
                        ]
                    else:
                        filtered_matches = matches_df

                    if not filtered_matches.empty:
                        # Display search results count
                        st.info(f"Found {len(filtered_matches)} match(es)")

                        # Select which match to delete
                        match_desc_list = filtered_matches["match_desc"].tolist()
                        selected_match = st.selectbox(
                            "Select Match to Delete",
                            match_desc_list,
                            key="delete_match_select"
                        )

                        if selected_match:
                            # Get selected match data
                            match_row = filtered_matches[filtered_matches["match_desc"] == selected_match].iloc[0]
                            match_id = match_row.get("id", "")
                            match_match_id = match_row.get("match_id", "")

                            st.warning(f"⚠️ Are you sure you want to delete match: **{selected_match}** (ID: {match_match_id})?")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button("🗑️ Delete Match", key="delete_match_btn"):
                                    try:
                                        db.delete_match(match_id)
                                        st.success(f"✓ Match '{selected_match}' deleted successfully!")
                                    except Exception as e:
                                        st.error(f"Error deleting match: {e}")
                            with col2:
                                if st.button("Cancel"):
                                    st.info("Deletion cancelled")
                    else:
                        st.warning(f"No matches found matching '{search_query}'")
                else:
                    st.info("No matches available to delete")
            except Exception as e:
                st.error(f"Error: {e}")

    # Tab 3: Venue Management
    with tab3:
        st.markdown("## 🏟️ Venue Management")

        venue_operation = st.radio(
            "Select Operation",
            ["Create", "Read", "Update", "Delete"],
            horizontal=True,
            key="venue_op"
        )

        if venue_operation == "Create":
            st.markdown("### Add New Venue")
            with st.form("add_venue_form"):
                col1, col2 = st.columns(2)
                with col1:
                    external_venue_id = st.text_input("Venue ID (External)", placeholder="e.g., 456")
                    venue_name = st.text_input("Venue Name", placeholder="e.g., MCG, Eden Gardens")
                    city = st.text_input("City", placeholder="e.g., Melbourne, Kolkata")
                with col2:
                    country = st.selectbox(
                        "Country",
                        ["India", "Australia", "England", "Pakistan", "South Africa", "New Zealand", "West Indies", "Sri Lanka", "Bangladesh", "Afghanistan"]
                    )
                    time_zone_options = [
                        "UTC+0:00", "UTC+1:00", "UTC+2:00", "UTC+3:00", "UTC+3:30", "UTC+4:00", "UTC+4:30", "UTC+5:00", 
                        "UTC+5:30", "UTC+5:45", "UTC+6:00", "UTC+6:30", "UTC+7:00", "UTC+8:00", "UTC+8:45", "UTC+9:00", 
                        "UTC+9:30", "UTC+10:00", "UTC+10:30", "UTC+11:00", "UTC+11:30", "UTC+12:00", "UTC+12:45", "UTC+13:00", "UTC+14:00",
                        "UTC-1:00", "UTC-2:00", "UTC-3:00", "UTC-3:30", "UTC-4:00", "UTC-5:00", "UTC-6:00", "UTC-7:00", "UTC-8:00", "UTC-9:00", "UTC-10:00", "UTC-11:00", "UTC-12:00"
                    ]
                    time_zone = st.selectbox(
                        "Time Zone",
                        time_zone_options,
                        index=8 if "UTC+5:30" in time_zone_options else 0
                    )
                    capacity = st.number_input("Capacity", min_value=0, step=1000, value=0)

                if st.form_submit_button("➕ Add Venue"):
                    if venue_name and city:
                        try:
                            venue_id = db.insert_venue(
                                external_venue_id=external_venue_id if external_venue_id else None,
                                venue_name=venue_name,
                                city=city,
                                country=country,
                                time_zone=time_zone if time_zone else None,
                                capacity=int(capacity) if capacity else 0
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

        elif venue_operation == "Update":
            st.markdown("### Update Venue Record")
            try:
                venues_df = db.get_venues()
                if not venues_df.empty:
                    # Search/Filter venues
                    search_query = st.text_input(
                        "🔍 Search Venue by Name or City",
                        placeholder="Enter venue name or city...",
                        help="Search by venue name or city"
                    )

                    if search_query:
                        # Filter venues by venue_name or city
                        filtered_venues = venues_df[
                            (venues_df["venue_name"].astype(str).str.contains(search_query, case=False, na=False)) |
                            (venues_df["city"].astype(str).str.contains(search_query, case=False, na=False))
                        ]
                    else:
                        filtered_venues = venues_df

                    if not filtered_venues.empty:
                        # Display search results count
                        st.info(f"Found {len(filtered_venues)} venue(s)")

                        # Select which venue to update
                        venue_list = filtered_venues["venue_name"].tolist()
                        selected_venue = st.selectbox(
                            "Select Venue to Update",
                            venue_list,
                            key="update_venue_select"
                        )

                        if selected_venue:
                            # Get selected venue data
                            venue_row = filtered_venues[filtered_venues["venue_name"] == selected_venue].iloc[0]
                            venue_id = venue_row.get("id", "")
                            external_venue_id = venue_row.get("external_venue_id", "")
                            venue_city = venue_row.get("city", "")
                            venue_country = venue_row.get("country", "")
                            venue_capacity = venue_row.get("capacity", 0)
                            time_zone = venue_row.get("time_zone", "")

                            st.markdown("#### Current Venue Details")
                            detail_cols = st.columns(4)
                            detail_cols[0].write(f"**External ID:** {external_venue_id}")
                            detail_cols[1].write(f"**City:** {venue_city}")
                            detail_cols[2].write(f"**Country:** {venue_country}")
                            detail_cols[3].write(f"**Time Zone:** {time_zone}")

                            # Update form
                            with st.form("update_venue_form"):
                                col1, col2 = st.columns(2)
                                with col1:
                                    new_external_venue_id = st.text_input("Venue ID (External)", value=str(external_venue_id) if external_venue_id else "")
                                    new_venue_name = st.text_input("Venue Name", value=selected_venue)
                                    new_city = st.text_input("City", value=venue_city)
                                with col2:
                                    new_country = st.text_input("Country", value=venue_country)
                                    time_zone_options = [
                                        "UTC+0:00", "UTC+1:00", "UTC+2:00", "UTC+3:00", "UTC+3:30", "UTC+4:00", "UTC+4:30", "UTC+5:00", 
                                        "UTC+5:30", "UTC+5:45", "UTC+6:00", "UTC+6:30", "UTC+7:00", "UTC+8:00", "UTC+8:45", "UTC+9:00", 
                                        "UTC+9:30", "UTC+10:00", "UTC+10:30", "UTC+11:00", "UTC+11:30", "UTC+12:00", "UTC+12:45", "UTC+13:00", "UTC+14:00",
                                        "UTC-1:00", "UTC-2:00", "UTC-3:00", "UTC-3:30", "UTC-4:00", "UTC-5:00", "UTC-6:00", "UTC-7:00", "UTC-8:00", "UTC-9:00", "UTC-10:00", "UTC-11:00", "UTC-12:00"
                                    ]
                                    try:
                                        default_index = time_zone_options.index(time_zone) if time_zone in time_zone_options else 0
                                    except:
                                        default_index = 0
                                    new_time_zone = st.selectbox(
                                        "Time Zone",
                                        time_zone_options,
                                        index=default_index
                                    )
                                    new_capacity = st.number_input("Capacity", min_value=0, value=int(venue_capacity if venue_capacity else 0), step=1000)

                                if st.form_submit_button("✏️ Update Venue"):
                                    try:
                                        update_kwargs = {}
                                        if new_venue_name and new_venue_name != selected_venue:
                                            update_kwargs["venue_name"] = new_venue_name
                                        if new_city and new_city != venue_city:
                                            update_kwargs["city"] = new_city
                                        if new_country and new_country != venue_country:
                                            update_kwargs["country"] = new_country
                                        if new_time_zone and new_time_zone != time_zone:
                                            update_kwargs["time_zone"] = new_time_zone
                                        if new_external_venue_id and str(new_external_venue_id) != str(external_venue_id):
                                            update_kwargs["external_venue_id"] = new_external_venue_id
                                        if new_capacity != venue_capacity:
                                            update_kwargs["capacity"] = new_capacity
                                        
                                        if update_kwargs:
                                            db.update_venue(venue_id, **update_kwargs)
                                            st.success(f"✓ Venue '{new_venue_name}' updated successfully!")
                                        else:
                                            st.info("No changes made")
                                    except Exception as e:
                                        st.error(f"Error updating venue: {e}")
                    else:
                        st.warning(f"No venues found matching '{search_query}'")
                else:
                    st.info("No venues available to update")
            except Exception as e:
                st.error(f"Error: {e}")

        elif venue_operation == "Delete":
            st.markdown("### Delete Venue Record")
            try:
                venues_df = db.get_venues()
                if not venues_df.empty:
                    # Search/Filter venues
                    search_query = st.text_input(
                        "🔍 Search Venue to Delete by Name or City",
                        placeholder="Enter venue name or city...",
                        help="Search by venue name or city"
                    )

                    if search_query:
                        # Filter venues by venue_name or city
                        filtered_venues = venues_df[
                            (venues_df["venue_name"].astype(str).str.contains(search_query, case=False, na=False)) |
                            (venues_df["city"].astype(str).str.contains(search_query, case=False, na=False))
                        ]
                    else:
                        filtered_venues = venues_df

                    if not filtered_venues.empty:
                        # Display search results count
                        st.info(f"Found {len(filtered_venues)} venue(s)")

                        # Select which venue to delete
                        venue_list = filtered_venues["venue_name"].tolist()
                        selected_venue = st.selectbox(
                            "Select Venue to Delete",
                            venue_list,
                            key="delete_venue_select"
                        )

                        if selected_venue:
                            # Get selected venue data
                            venue_row = filtered_venues[filtered_venues["venue_name"] == selected_venue].iloc[0]
                            venue_id = venue_row.get("id", "")
                            venue_city = venue_row.get("city", "")

                            st.warning(f"⚠️ Are you sure you want to delete venue: **{selected_venue}** ({venue_city})?")
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.button("🗑️ Delete Venue", key="delete_venue_btn"):
                                    try:
                                        db.delete_venue(venue_id)
                                        st.success(f"✓ Venue '{selected_venue}' deleted successfully!")
                                    except Exception as e:
                                        st.error(f"Error deleting venue: {e}")
                            with col2:
                                if st.button("Cancel", key="cancel_delete_venue"):
                                    st.info("Deletion cancelled")
                    else:
                        st.warning(f"No venues found matching '{search_query}'")
                else:
                    st.info("No venues available to delete")
            except Exception as e:
                st.error(f"Error: {e}")

    # Tab 4: Summary (simplified)
    with tab4:
        st.markdown("## 📊 Database Summary")

        try:
            players_df = db.get_players()
            matches_df = db.get_matches()
            venues_df = db.get_venues()

            # Summary metrics in a table
            summary_data = cast(Any, {  # type: ignore
                "Category": ["Players", "Matches", "Venues"],
                "Count": [
                    len(players_df) if not players_df.empty else 0,
                    len(matches_df) if not matches_df.empty else 0,
                    len(venues_df) if not venues_df.empty else 0
                ]
            })
            
            summary_df = pd.DataFrame(summary_data)  # type: ignore
            
            # Display as table
            st.markdown("### Summary Statistics Table")
            st.dataframe(summary_df, width='stretch')  # type: ignore
            
            # Display as bar chart
            st.markdown("### Summary Statistics Chart")
            fig, ax = plt.subplots(figsize=(10, 5))  # type: ignore
            ax.bar(summary_df["Category"], summary_df["Count"], color=['#FF6B6B', '#4ECDC4', '#45B7D1'])  # type: ignore
            ax.set_ylabel("Count", fontsize=12)  # type: ignore
            ax.set_title("Database Summary Overview", fontsize=14, fontweight='bold')  # type: ignore
            
            # Add value labels on bars
            for i, v in enumerate(summary_df["Count"]):
                ax.text(i, v + (max(summary_df["Count"]) * 0.02), str(v), ha='center', fontweight='bold', fontsize=12)  # type: ignore
            
            st.pyplot(fig)

        except Exception as e:
            st.error(f"Error loading summary: {e}")


