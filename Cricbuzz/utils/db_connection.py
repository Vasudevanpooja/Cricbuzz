# try:
#     from sqlalchemy import create_engine  # type: ignore
# except Exception:
#     create_engine = None
"""
Database Connection Layer (UI / Read Layer)

Used ONLY by Streamlit UI pages.
- No CREATE TABLE
- No UPSERT / INSERT of API data
- Only READ + minimal safe execute
"""

from typing import Any, Dict, Optional, Tuple
import sqlite3
import pandas as pd
import streamlit as st
from typing import cast


# Optional MySQL / SQLAlchemy
try:
    import pymysql  # type: ignore
except Exception:
    pymysql = None  # type: ignore

try:
    from sqlalchemy import create_engine, text  # type: ignore
except Exception:
    create_engine = None  # type: ignore
    text = None  # type: ignore

st = cast(Any, st)


# =====================================================
# Base SQLite connection
# =====================================================
class DatabaseConnection:
    """
    Base database connection for Streamlit UI (SQLite).
    """

    def __init__(self, db_path: str = "cricbuzz.db"):
        self.db_type = "sqlite"
        self.db_path = db_path
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row

    # ---------------------------
    # Core helpers
    # ---------------------------
    def read_df(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
        try:
            if params:
                return pd.read_sql(query, self.connection, params=params)
            return pd.read_sql(query, self.connection)
        except Exception as e:
            st.error(f"SQLite read error: {e}")
            return pd.DataFrame()

    def execute_query(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
        """Alias for read_df to support legacy code"""
        return self.read_df(query, params)

    def execute(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        try:
            cur = self.connection.cursor()
            cur.execute(query, params or ())
            self.connection.commit()
        except Exception as e:
            st.error(f"SQLite execute error: {e}")

    def close(self) -> None:
        if self.connection:
            self.connection.close()

    # =================================================
    # READ HELPERS (ALL TABLES)
    # =================================================
    def get_series(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM series ORDER BY start_date DESC")

    def get_teams(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM teams ORDER BY team_name")

    def get_players(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM players ORDER BY player_name")

    def get_matches(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM matches ORDER BY start_date DESC")

    def get_innings(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM innings ORDER BY id")

    def get_batting_stats(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM batting_stats ORDER BY external_match_id")

    def get_bowling_stats(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM bowling_stats ORDER BY external_match_id")

    def get_venues(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM venues ORDER BY venue_name")

    def get_partnerships(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM partnerships ORDER BY external_match_id")

    def get_toss_details(self) -> pd.DataFrame:
        return self.read_df("SELECT * FROM toss_details ORDER BY Match_ID")

    # ---------------------------
    # CRUD Operations
    # ---------------------------
    def insert_player(self, Player_Name: str, Country: str, Role: str, Batting_Style: str = "N/A", Bowling_Style: str = "N/A", Player_ID: Optional[str] = None, DOB: Optional[str] = None) -> int:
        """Insert a new player - Base class stub"""
        raise NotImplementedError("insert_player not supported for SQLite. Use MySQLDatabaseConnection.")

    def update_player(self, Player_ID: int, **kwargs: Any) -> None:
        """Update a player record - Base class stub"""
        raise NotImplementedError("update_player not supported for SQLite. Use MySQLDatabaseConnection.")

    def delete_player(self, Player_ID: int) -> None:
        """Delete a player record - Base class stub"""
        raise NotImplementedError("delete_player not supported for SQLite. Use MySQLDatabaseConnection.")

    def insert_match(self, Match_Desc: str, Match_Format: str, Team1: str, Team2: str) -> int:
        """Insert a new match - Base class stub"""
        raise NotImplementedError("insert_match not supported for SQLite. Use MySQLDatabaseConnection.")

    def insert_venue(self, Venue_Name: str, City: str, Country: str) -> int:
        """Insert a new venue - Base class stub"""
        raise NotImplementedError("insert_venue not supported for SQLite. Use MySQLDatabaseConnection.")


# =====================================================
# MySQL connection (same interface)
# =====================================================
class MySQLDatabaseConnection(DatabaseConnection):
    """
    MySQL-backed DB connection for Streamlit UI.
    """

    def __init__(self, secrets: Dict[str, Any]):
        self.db_type = "mysql"
        self.secrets = secrets

        host = secrets.get("host", "localhost")
        user = secrets.get("user")
        password = secrets.get("password")
        database = secrets.get("dbname") or secrets.get("database")
        port = int(secrets.get("port", 3306))

        if not (user and password and database):
            raise ValueError("MySQL secrets missing required fields")

        # SQLAlchemy preferred
        if create_engine is not None:
            from urllib.parse import quote_plus

            pwd = quote_plus(password)
            url = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{database}?charset=utf8mb4"
            self.connection = create_engine(url)
            self._engine_mode = True
        else:
            assert pymysql is not None
            self.connection = pymysql.connect(
                host=host,
                user=user,
                password=password,
                database=database,
                port=port,
                charset="utf8mb4",
                cursorclass=pymysql.cursors.DictCursor,
            )
            self._engine_mode = False

    # ---------------------------
    # Overrides
    # ---------------------------
    def read_df(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
        try:
            if self._engine_mode and not params:
                # Only use SQLAlchemy for queries without parameters
                return pd.read_sql(text(query), self.connection)
            else:
                # Use pymysql cursor for all parameterized queries or fallback
                cur = self.connection.cursor() if not self._engine_mode else self.connection.raw_connection().cursor()
                cur.execute(query, params or ())
                rows = cur.fetchall()

                
                # If using DictCursor, rows will be list of dicts
                if rows and isinstance(rows[0], dict):
                    return pd.DataFrame(rows)
                else:
                    # Regular cursor - rows are tuples
                    cols = [d[0] for d in cur.description] if cur.description else []
                    return pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame(rows)
        except Exception as e:
            error_msg = str(e)
            try:
                st.error(f"MySQL read error: {error_msg}")
            except Exception:
                # If st.error fails, silently continue
                print(f"MySQL read error: {error_msg}")
            return pd.DataFrame()

    def execute_query(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
        """Alias for read_df to support legacy code"""
        return self.read_df(query, params)

    def execute(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        try:
            if self._engine_mode:
                # For engine mode, use pymysql cursor to handle parameters properly
                conn = self.connection.raw_connection()
                cur = conn.cursor()
                cur.execute(query, params or ())
                conn.commit()
            else:
                cur = self.connection.cursor()
                cur.execute(query, params or ())
                self.connection.commit()
        except Exception as e:
            error_msg = str(e)
            try:
                st.error(f"MySQL execute error: {error_msg}")
            except Exception:
                print(f"MySQL execute error: {error_msg}")

    # ---------------------------
    # CRUD Operations
    # ---------------------------
    def get_players(self) -> pd.DataFrame:
        """Fetch all players from the database"""
        query = """
            SELECT 
                ID as id, 
                Player_ID as external_player_id, 
                Player_Name as player_name, 
                Country as country, 
                Role as role, 
                DOB as dob,
                Created_ON as created_on
            FROM players 
            ORDER BY Player_Name
        """
        return self.read_df(query)

    def insert_player(
        self,
        player_name: str,
        country: str,
        role: str,
        batting_style: str = "N/A",
        bowling_style: str = "N/A",
        player_id: Optional[str] = None,
        external_player_id: Optional[str] = None,
        date_of_birth: Optional[str] = None,
        # Legacy parameter support
        Player_Name: Optional[str] = None,
        Country: Optional[str] = None,
        Role: Optional[str] = None,
        Batting_Style: Optional[str] = None,
        Bowling_Style: Optional[str] = None,
        Player_ID: Optional[str] = None,
        DOB: Optional[str] = None,
    ) -> int:
        """Insert a new player and return the player ID"""
        # Support legacy PascalCase parameters
        if Player_Name is not None:
            player_name = Player_Name
        if Country is not None:
            country = Country
        if Role is not None:
            role = Role
        if Batting_Style is not None:
            batting_style = Batting_Style
        if Bowling_Style is not None:
            bowling_style = Bowling_Style
        if Player_ID is not None:
            player_id = Player_ID
        if DOB is not None:
            date_of_birth = DOB
        
        try:
            from .mysql_sync import upsert_player
        except ImportError:
            # Fallback if relative import doesn't work
            import sys
            import os
            utils_dir = os.path.dirname(os.path.abspath(__file__))
            sys.path.insert(0, utils_dir)
            from mysql_sync import upsert_player
        
        player_data = {
            "playerName": player_name,
            "country": country,
            "playingRole": role,
            "battingStyle": batting_style,
            "bowlingStyle": bowling_style,
        }
        
        # Add optional fields if provided
        if player_id:
            player_data["id"] = player_id
        if external_player_id:
            player_data["external_player_id"] = external_player_id
        if date_of_birth:
            player_data["dateOfBirth"] = date_of_birth
        
        rc = upsert_player(self.secrets, player_data)
        
        # Fetch the inserted player's ID
        try:
            if self._engine_mode:
                query = "SELECT id FROM players WHERE player_name = %s ORDER BY Created_ON DESC LIMIT 1"
                result = self.read_df(query, (player_name,))
            else:
                cur = self.connection.cursor()
                cur.execute("SELECT id FROM players WHERE player_name = %s ORDER BY Created_ON DESC LIMIT 1", (player_name,))
                rows = cur.fetchall()
                
                # Handle DictCursor (returns list of dicts)
                if rows and isinstance(rows[0], dict):
                    result = pd.DataFrame(rows)
                else:
                    # Handle regular cursor (returns tuples)
                    cols = [d[0] for d in cur.description] if cur.description else None
                    result = pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame(rows)
            
            if len(result) > 0:
                return int(result.iloc[0, 0])
        except Exception as e:
            error_msg = str(e)
            try:
                st.error(f"Error fetching player ID: {error_msg}")
            except Exception:
                print(f"Error fetching player ID: {error_msg}")
        
        return 0

    def update_player(self, player_id: int, **kwargs: Any) -> None:
        """Update a player record"""
        from datetime import datetime
        
        updates = []
        values = []
        
        # Map snake_case to PascalCase column names
        field_mapping = {
            "player_name": "Player_Name",
            "country": "Country",
            "role": "Role",
            "date_of_birth": "DOB",
            "batting_style": "Batting_Style",
            "bowling_style": "Bowling_Style",
            "Player_Name": "Player_Name",
            "Country": "Country",
            "Role": "Role",
            "DOB": "DOB",
            "Batting_Style": "Batting_Style",
            "Bowling_Style": "Bowling_Style",
        }
        
        for field, value in kwargs.items():
            col_name = field_mapping.get(field)
            if col_name and value is not None and value != "N/A":
                updates.append(f"{col_name} = %s")
                values.append(value)
        
        if not updates:
            return
        
        # Always update Created_ON with current timestamp
        updates.append("Created_ON = %s")
        values.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        values.append(player_id)
        
        query = f"UPDATE players SET {', '.join(updates)} WHERE id = %s"
        self.execute(query, tuple(values))

    def delete_player(self, player_id: int) -> None:
        """Delete a player record"""
        query = "DELETE FROM players WHERE id = %s"
        self.execute(query, (player_id,))

    def get_matches(self) -> pd.DataFrame:
        """Fetch all matches from the database"""
        query = """
            SELECT 
                ID as id,
                Match_ID as match_id,
                Series_ID as series_id,
                Venue_ID as venue_id,
                Match_Desc as match_desc,
                Match_Format as match_format,
                Start_Date as start_date,
                Status as status
            FROM matches
            ORDER BY Start_Date DESC
        """
        return self.read_df(query)

    def insert_match(
        self,
        match_description: str = None,
        match_format: str = None,
        team1: str = None,
        team2: str = None,
        match_date: str = None,
        external_match_id: str = None,
        external_series_id: str = None,
        external_venue_id: str = None,
        status: str = None,
        # Legacy parameter support
        Match_Desc: str = None,
        Match_Format: str = None,
        Team1: str = None,
        Team2: str = None,
    ) -> int:
        """Insert a new match"""
        from datetime import datetime
        
        # Support legacy PascalCase parameters
        if Match_Desc is not None:
            match_description = Match_Desc
        if Match_Format is not None:
            match_format = Match_Format
        if Team1 is not None:
            team1 = Team1
        if Team2 is not None:
            team2 = Team2
        
        # Validate required fields
        if not match_description or not match_format:
            raise ValueError("match_description and match_format are required")
        
        try:
            from .mysql_sync import upsert_match
        except ImportError:
            import sys
            import os
            utils_dir = os.path.dirname(os.path.abspath(__file__))
            sys.path.insert(0, utils_dir)
            from mysql_sync import upsert_match
        
        # Convert match_date to UNIX timestamp (milliseconds)
        start_date_ts = 0
        if match_date:
            try:
                if isinstance(match_date, str):
                    # Parse date string (can be YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)
                    if len(match_date) == 10:
                        dt_obj = datetime.strptime(match_date, "%Y-%m-%d")
                    else:
                        dt_obj = datetime.strptime(match_date, "%Y-%m-%d %H:%M:%S")
                else:
                    dt_obj = match_date
                start_date_ts = int(dt_obj.timestamp() * 1000)  # Convert to milliseconds
            except Exception as e:
                print(f"Error parsing date: {e}")
                start_date_ts = 0
        
        match_data = {
            "match_desc": match_description,
            "match_format": match_format,
            "start_date": start_date_ts,
        }
        
        # Add optional fields if provided
        if external_match_id:
            match_data["external_match_id"] = external_match_id
        if external_series_id:
            match_data["external_series_id"] = external_series_id
        if external_venue_id:
            match_data["external_venue_id"] = external_venue_id
        if team1:
            match_data["team1_name"] = team1
        if team2:
            match_data["team2_name"] = team2
        if status:
            match_data["status"] = status
        
        rc = upsert_match(self.secrets, match_data)
        
        # Fetch the inserted match's ID
        try:
            if self._engine_mode:
                result_query = "SELECT id FROM matches WHERE Match_Desc = %s ORDER BY id DESC LIMIT 1"
                result = self.read_df(result_query, (match_description,))
            else:
                cur = self.connection.cursor()
                cur.execute("SELECT id FROM matches WHERE Match_Desc = %s ORDER BY id DESC LIMIT 1", (match_description,))
                rows = cur.fetchall()
                
                # Handle DictCursor (returns list of dicts)
                if rows and isinstance(rows[0], dict):
                    result = pd.DataFrame(rows)
                else:
                    # Handle regular cursor (returns tuples)
                    cols = [d[0] for d in cur.description] if cur.description else None
                    result = pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame(rows)
            
            if len(result) > 0:
                return int(result.iloc[0, 0])
        except Exception as e:
            error_msg = str(e)
            try:
                st.error(f"Error fetching match ID: {error_msg}")
            except Exception:
                print(f"Error fetching match ID: {error_msg}")
        
        return 0

    def update_match(self, match_id: int, **kwargs: Any) -> None:
        """Update a match record"""
        from datetime import datetime
        
        updates = []
        values = []
        
        # Map snake_case to PascalCase column names
        field_mapping = {
            "match_desc": "Match_Desc",
            "match_description": "Match_Desc",
            "match_format": "Match_Format",
            "status": "Status",
            "start_date": "Start_Date",
            "series_id": "Series_ID",
            "venue_id": "Venue_ID",
            "Match_Desc": "Match_Desc",
            "Match_Format": "Match_Format",
            "Status": "Status",
            "Start_Date": "Start_Date",
        }
        
        for field, value in kwargs.items():
            col_name = field_mapping.get(field)
            if col_name and value is not None:
                updates.append(f"{col_name} = %s")
                values.append(value)
        
        if not updates:
            return
        
        # Always update timestamp
        updates.append("Created_ON = %s")
        values.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        values.append(match_id)
        
        query = f"UPDATE matches SET {', '.join(updates)} WHERE id = %s"
        self.execute(query, tuple(values))

    def delete_match(self, match_id: int) -> None:
        """Delete a match record"""
        query = "DELETE FROM matches WHERE id = %s"
        self.execute(query, (match_id,))

    def get_venues(self) -> pd.DataFrame:
        """Fetch all venues from the database"""
        query = """
            SELECT 
                ID as id,
                Venue_Name as venue_name,
                City as city,
                Country as country,
                Capacity as capacity
            FROM venues 
            ORDER BY Venue_Name
        """
        return self.read_df(query)

    def insert_venue(
        self,
        venue_name: str = None,
        city: str = None,
        country: str = None,
        external_venue_id: str = None,
        time_zone: str = None,
        capacity: int = 0,
        # Legacy parameter support
        Venue_Name: str = None,
        City: str = None,
        Country: str = None,
        Capacity: int = None,
    ) -> int:
        """Insert a new venue"""
        # Support legacy PascalCase parameters
        if Venue_Name is not None:
            venue_name = Venue_Name
        if City is not None:
            city = City
        if Country is not None:
            country = Country
        if Capacity is not None:
            capacity = Capacity
        
        # Validate required fields
        if not venue_name or not city:
            raise ValueError("venue_name and city are required")
        
        try:
            from .mysql_sync import upsert_venue
        except ImportError:
            import sys
            import os
            utils_dir = os.path.dirname(os.path.abspath(__file__))
            sys.path.insert(0, utils_dir)
            from mysql_sync import upsert_venue
        
        venue_data = {
            "venue_name": venue_name,
            "city": city,
            "country": country,
        }
        
        # Add optional fields if provided
        if external_venue_id:
            venue_data["external_venue_id"] = external_venue_id
        if time_zone:
            venue_data["time_zone"] = time_zone
        if capacity:
            venue_data["capacity"] = capacity
        
        rc = upsert_venue(self.secrets, venue_data)
        
        # Fetch the inserted venue's ID
        try:
            if self._engine_mode:
                result_query = "SELECT id FROM venues WHERE Venue_Name = %s ORDER BY id DESC LIMIT 1"
                result = self.read_df(result_query, (venue_name,))
            else:
                cur = self.connection.cursor()
                cur.execute("SELECT id FROM venues WHERE Venue_Name = %s ORDER BY id DESC LIMIT 1", (venue_name,))
                rows = cur.fetchall()
                
                # Handle DictCursor (returns list of dicts)
                if rows and isinstance(rows[0], dict):
                    result = pd.DataFrame(rows)
                else:
                    # Handle regular cursor (returns tuples)
                    cols = [d[0] for d in cur.description] if cur.description else None
                    result = pd.DataFrame(rows, columns=cols) if cols else pd.DataFrame(rows)
            
            if len(result) > 0:
                return int(result.iloc[0, 0])
        except Exception as e:
            error_msg = str(e)
            try:
                st.error(f"Error fetching Venue ID: {error_msg}")
            except Exception:
                print(f"Error fetching Venue ID: {error_msg}")
        
        return 0

    def update_venue(self, venue_id: int, **kwargs: Any) -> None:
        """Update a venue record"""
        updates = []
        values = []
        
        # Map snake_case to PascalCase column names
        field_mapping = {
            "venue_name": "Venue_Name",
            "city": "City",
            "country": "Country",
            "capacity": "Capacity",
            "time_zone": "Time_Zone",
            "external_venue_id": "Venue_ID",
            "Venue_Name": "Venue_Name",
            "City": "City",
            "Country": "Country",
            "Capacity": "Capacity",
            "Time_Zone": "Time_Zone",
            "Venue_ID": "Venue_ID",
        }
        
        for field, value in kwargs.items():
            col_name = field_mapping.get(field)
            if col_name and value is not None:
                updates.append(f"{col_name} = %s")
                values.append(value)
        
        if not updates:
            return
        
        values.append(venue_id)
        query = f"UPDATE venues SET {', '.join(updates)} WHERE id = %s"
        self.execute(query, tuple(values))

    def delete_venue(self, venue_id: int) -> None:
        """Delete a venue record"""
        query = "DELETE FROM venues WHERE id = %s"
        self.execute(query, (venue_id,))

    def close(self) -> None:
        try:
            if not self._engine_mode:
                self.connection.close()
        except Exception:
            pass


# =====================================================
# Factory (used by ALL Streamlit pages)
# =====================================================
def get_db_connection(secrets: Optional[Dict[str, Any]] = None) -> DatabaseConnection:
    """
    Return a DB connection for Streamlit UI.

    - MySQL if secrets provided
    - SQLite fallback
    """
    secrets = secrets or {}

    if any(k in secrets for k in ("host", "user", "password", "database", "dbname")):
        try:
            return MySQLDatabaseConnection(secrets)
        except Exception as e:
            st.warning(f"MySQL failed, falling back to SQLite: {e}")

    return DatabaseConnection()
