# save.py
import requests
from bs4 import BeautifulSoup
import pyodbc
import hashlib
import datetime
import time
import sys
import os


import os
from dotenv import load_dotenv
load_dotenv()
db_connection_string = os.getenv('DB_CONNECTION_STRING')
race_identifier = 'Arizona25'  # Ensure this matches the desired race identifier

monitored_event_types = ["Endurance", "hillclimb", "Suspension", "Acceleration", "Maneuverability"]


def query_latest_event_data(event_type):
    if not db_connection_string: return None, "Database connection string not configured"
    conn = None;
    table_name = f"{event_type}{race_identifier}"
    results = []
    error_message = None
    sql_query = f"""WITH LatestLogs AS (SELECT car_number, MAX(log_id) AS max_log_id FROM [{table_name}] GROUP BY car_number) SELECT t.* FROM [{table_name}] t INNER JOIN LatestLogs ll ON t.car_number = ll.car_number AND t.log_id = ll.max_log_id ORDER BY CASE WHEN ISNUMERIC(t.rank) = 1 THEN CAST(t.rank AS INT) ELSE 9999 END ASC, t.car_number ASC;"""
    print(f"[DB Query] Executing query for {table_name}: {sql_query}")
    try:
        conn = pyodbc.connect(db_connection_string);
        cursor = conn.cursor();
        cursor.execute(sql_query)
        columns = [column[0] for column in cursor.description]
        for row in cursor.fetchall(): results.append({col_name: row[i] for i, col_name in enumerate(columns)})
        print(f"[DB Query] Found {len(results)} rows for {table_name}")
    except pyodbc.Error as ex:
        sqlstate = ex.args[0];
        error_message = f"Results table '[{table_name}]' not found." if '42S02' in sqlstate else f"Database error fetching latest {event_type} results from [{table_name}]: {ex}";
        print(f"[DB Query] Error: {error_message}")
    except Exception as e:
        error_message = f"Unexpected error fetching {event_type} results: {e}"; print(
            f"[DB Query] Error: {error_message}")
    finally:
        if conn: conn.close()
    return (None, error_message) if error_message else (results, None)


def query_latest_team_data(car_number):
    """ Fetches the latest results across ALL monitored event types for a specific car number. """
    if not db_connection_string: return None, "Database connection string not configured"
    if not car_number: return None, "Car number not provided"

    conn = None
    team_results = {} # Store results keyed by event type
    error_message = None
    print(f"Querying latest data for car: {car_number}") # Debug print

    try:
        conn = pyodbc.connect(db_connection_string)
        cursor = conn.cursor()
        # Use the defined list of event types
        for event_type in monitored_event_types:
            event_type_lower = event_type.lower()
            table_name_pascal = event_type_lower.capitalize().replace('h','H') if event_type_lower == 'hillclimb' else event_type_lower.capitalize()
            table_name = f"{table_name_pascal}{race_identifier}"

            # Query to get the single latest record for this car in this event table
            sql_query = f"""
                SELECT TOP 1 *
                FROM [{table_name}]
                WHERE car_number = ?
                ORDER BY log_id DESC;
            """
            # print(f"  Executing query for {table_name}: {sql_query} with car_number={car_number}") # Debug print (optional)
            try:
                cursor.execute(sql_query, (car_number,))
                row = cursor.fetchone()
                if row:
                    # print(f"    Found data for car {car_number} in {table_name}") # Debug print
                    columns = [column[0] for column in cursor.description]
                    team_results[event_type_lower] = dict(zip(columns, row))
                # else: print(f"    No data found for car {car_number} in {table_name}") # Debug print (optional)
            except pyodbc.Error as ex:
                 sqlstate = ex.args[0]
                 if '42S02' in sqlstate: # Ignore table not found errors silently for specific car query
                     # print(f"  Warning: Table [{table_name}] not found while fetching for car {car_number}.")
                     pass
                 else: # Log other SQL errors
                     print(f"  Warning: DB error fetching {event_type} for car {car_number} from [{table_name}]: {ex}")
                                                                                                                              #i like
    except pyodbc.Error as ex:
        error_message = f"Database connection error fetching team results: {ex}"
        print(f"Error: {error_message}") # Debug print
    except Exception as e:
        error_message = f"Unexpected error fetching team results: {e}"
        print(f"Error: {error_message}") # Debug print
    finally:
        if conn: conn.close()

    # Return None, error OR results, None
    if error_message:
         return None, error_message
    elif not team_results:
        error_message = f"No results found for car number {car_number} in any monitored event table."
        print(f"Warning: {error_message}") # Debug print
        return None, error_message
    else:
         return team_results, None


def query_latest_deltas_data(car_number):
    """ Fetches the latest results across ALL monitored event types for a specific car number. """
    table_name = f"Endurance{race_identifier}"
    ql_query = f"""
                SELECT TOP 1 rank
                FROM [{table_name}]
                WHERE car_number = ?
                ORDER BY log_id DESC;
            """

    try:
        conn = pyodbc.connect(db_connection_string)
        cursor = conn.cursor()
        # Use the defined list of event types
        for event_type in monitored_event_types:
            event_type_lower = event_type.lower()
            table_name_pascal = event_type_lower.capitalize().replace('h','H') if event_type_lower == 'hillclimb' else event_type_lower.capitalize()
            table_name = f"{table_name_pascal}{race_identifier}"

            # Query to get the single latest record for this car in this event table
            sql_query = f"""
                SELECT TOP 1 *
                FROM [{table_name}]
                WHERE car_number = ?
                ORDER BY log_id DESC;
            """
            # print(f"  Executing query for {table_name}: {sql_query} with car_number={car_number}") # Debug print (optional)
            try:
                cursor.execute(sql_query, (car_number,))
                row = cursor.fetchone()
                rank = row[0]
            except pyodbc.Error as ex:
                 sqlstate = ex.args[0]
                 if '42S02' in sqlstate: # Ignore table not found errors silently for specific car query
                     # print(f"  Warning: Table [{table_name}] not found while fetching for car {car_number}.")
                     pass
                 else: # Log other SQL errors
                     print(f"  Warning: DB error fetching {event_type} for car {car_number} from [{table_name}]: {ex}")
                                                                                                                              #i like
    except pyodbc.Error as ex:
        error_message = f"Database connection error fetching team results: {ex}"
        print(f"Error: {error_message}") # Debug print
    except Exception as e:
        error_message = f"Unexpected error fetching team results: {e}"
        print(f"Error: {error_message}") # Debug print
    finally:
        if conn: conn.close()

    if not db_connection_string: return None, "Database connection string not configured"
    if not rank: return None, "Car number not provided"

    conn = None
    lastLap = ""  # Store results keyed by event type
    error_message = None
    print(f"Querying latest data for car: {rank}")  # Debug print

    try:
        conn = pyodbc.connect(db_connection_string)
        cursor = conn.cursor()
        # Use the defined list of event types
        event_type = 'Endurance'
        table_name = f"{event_type}{race_identifier}"

        # Query to get the single latest record for this car in this event table
        sql_query = f"""
                SELECT TOP 1 lastLap
                FROM [{table_name}]
                WHERE rank = ?
                ORDER BY log_id DESC;
            """
        # print(f"  Executing query for {table_name}: {sql_query} with car_number={car_number}") # Debug print (optional)
        try:
            conn = pyodbc.connect(db_connection_string)
            cursor = conn.cursor()
            # Execute query with rank (passed as a tuple)
            rankAhead = rank -1
            rankBehind = rank + 1
            cursor.execute(sql_query, (rank,))
            result = cursor.fetchone()  # Fetch the first (and only) row/column
            if result:
                # result is a tuple, e.g., ('4:23.107',). Access the first element.
                OurlastLap = result[0]
                print(f"[DB Query] Found lastLap '{OurlastLap}' for rank {rank}.")
            else:
                # No error, but no entry found for this rank
                print(f"[DB Query] No entry found for rank {rank} in {table_name}.")
                # Return None for data, None for error
                return None, None

            cursor.execute(sql_query, (rankAhead,))
            result = cursor.fetchone()  # Fetch the first (and only) row/column

            if result:
                # result is a tuple, e.g., ('4:23.107',). Access the first element.
                AheadlastLap = result[0]
                print(f"[DB Query] Found lastLap '{AheadlastLap}' for rank {rank}.")
            else:
                # No error, but no entry found for this rank
                print(f"[DB Query] No entry found for rank {rank} in {table_name}.")
                # Return None for data, None for error
                return None, None
            cursor.execute(sql_query, (rankBehind,))
            result = cursor.fetchone()  # Fetch the first (and only) row/column
            if result:
                # result is a tuple, e.g., ('4:23.107',). Access the first element.
                BehindlastLap = result[0]
                print(f"[DB Query] Found lastLap '{BehindlastLap}' for rank {rank}.")
            else:
                # No error, but no entry found for this rank
                print(f"[DB Query] No entry found for rank {rank} in {table_name}.")
                # Return None for data, None for error
                return None, None
        except pyodbc.Error as ex:
            sqlstate = ex.args[0]
            if '42S02' in sqlstate:  # Table not found
                error_message = f"Endurance table '[{table_name}]' not found."
                print(f"[DB Query] Error: {error_message}")
            elif '42S22' in sqlstate:  # Column not found
                error_message = f"Column 'lastLap' not found in table '[{table_name}]'. Please ensure it was added correctly."
                print(f"[DB Query] Error: {error_message}")
            else:  # Other SQL error
                error_message = f"Database error fetching lastLap for rank {rank} from [{table_name}]: {ex}"
                print(f"[DB Query] Error: {error_message}")
        except Exception as e:
            error_message = f"Unexpected error fetching lastLap for rank {rank}: {e}"
            print(f"[DB Query] Error: {error_message}")
    finally:
        if conn:
            conn.close()
            # Return based on whether an error occurred
        if error_message:
            return None, error_message
        else:
            # Return the found string (or None if fetchone failed, though handled above)
            deltasAhead = calculate_time_delta_string(AheadlastLap, OurlastLap)
            deltasBehind = calculate_time_delta_string(BehindlastLap, OurlastLap)
            deltas = {deltasAhead, deltasBehind}
            return deltas, None


if not db_connection_string: print("FATAL ERROR: scraper.py - DB_CONNECTION_STRING is not configured."); sys.exit(1)
print("[Scraper] Available ODBC Drivers:", pyodbc.drivers())

BASE_URL_LEADERBOARD = "https://results.bajasae.net/"

# --- Mappings (Event Type -> Details) ---
event_url_keys = {
    "DetailedEndurance": "endurance", "endurance": "ENDUR", "hillclimb": "TRAC", "suspension": "SPEC",
    "acceleration": "ACCEL", "maneuverability": "MANU"
}

# *** UPDATED Table IDs for Leaderboard.aspx pages ***
event_table_ids = {
    "endurance": "MainContent_GridViewEnduranceResults",  # Assumption - Verify if Endurance fails
    "hillclimb": "MainContent_GridViewDynamicResults",
    "suspension": "MainContent_GridViewDynamicResults",
    "acceleration": "MainContent_GridViewDynamicResults",
    "maneuverability": "MainContent_GridViewDynamicResults",
}

# --- Database INSERT Statements (ADAPTED FOR LEADERBOARD DATA AVAILABILITY) ---
# Inserts data available from Leaderboard into *relevant* DB columns.
# Assumes DB table columns allow NULLs for fields not provided by leaderboard.
event_insert_sql = {
    "endurance": f"INSERT INTO Endurance{race_identifier} (car_number, rank, school, team, laps, lastLap) VALUES (?, ?, ?, ?, ?, ?)",
    # Leaderboard only provides these 5
    "suspension": f"INSERT INTO Suspension{race_identifier} (car_number, rank, school, team, best_time, best_distance) VALUES (?, ?, ?, ?, ?, ?)",
    # Map Leaderboard Time/Dist -> Best Time/Dist
    "acceleration": f"INSERT INTO Acceleration{race_identifier} (car_number, rank, school, team, time1) VALUES (?, ?, ?, ?, ?)",
    # Map Leaderboard Time -> time1 (as proxy)
    "maneuverability": f"INSERT INTO Maneuverability{race_identifier} (car_number, rank, school, team, bestTime, totalTime1, minorPenalty1) VALUES (?, ?, ?, ?, ?, ?, ?)",
    # Map AdjTime->bestTime, RawTime->totalTime1, Cones->minorPenalty1 (proxies)
    "hillclimb": f"INSERT INTO HillClimb{race_identifier} (car_number, rank, school, team, time1, distance1) VALUES (?, ?, ?, ?, ?, ?)",
    # Map Leaderboard Time/Dist -> time1/distance1 (proxies)
}

# --- Columns to Compare (ADAPTED FOR LEADERBOARD DATA AVAILABILITY) ---
# Only compares fields we are actually extracting and mapping from the leaderboard.
event_compare_columns = {
    "endurance": ["rank", "laps"],
    "suspension": ["rank", "best_time", "best_distance"],
    "acceleration": ["rank", "time1"],  # Compare rank and mapped time
    "maneuverability": ["rank", "bestTime", "minorPenalty1"],  # Compare rank, mapped bestTime, mapped cones
    "hillclimb": ["rank", "time1", "distance1"],  # Compare rank and mapped time/distance
}


# --- Helper Functions ---

import math # Needed for floor and fmod (or use // and %)

# Assume _convert_time_string exists from your scraper code:
def _convert_time_string(time_str):
    """ Converts MM:SS.ms or SS.ms time string to total seconds (float), handles errors/DNF/DNS/empty. """
    if time_str is None: return None
    time_str = str(time_str).strip().lower() # Lowercase for 'dns', 'dnf'
    if not time_str or time_str in ['dns', 'dnf', '---', '']: return None
    try:
        time_str_cleaned = time_str.split()[0]
        if ':' in time_str_cleaned:
            parts = time_str_cleaned.split(':')
            minutes = int(parts[0])
            seconds = float(parts[1])
            return (minutes * 60) + seconds
        else:
            # Assume it's seconds.milliseconds
            return float(time_str_cleaned)
    except (ValueError, IndexError, TypeError):
        return None # Failed conversion

# --- New Function to Format Seconds to MM:SS.ms String ---
def _format_seconds_to_mm_ss_ms(total_seconds):
    """ Formats total seconds (float) into a MM:SS.ms string. Handles negative values. """
    if total_seconds is None:
        return "N/A" # Or return None, depending on desired handling

    sign = "-" if total_seconds < 0 else ""
    abs_total_seconds = abs(total_seconds)

    minutes = int(abs_total_seconds // 60)
    remaining_seconds = abs_total_seconds % 60

    # Format seconds with leading zero padding for the integer part (SS)
    # and exactly 3 decimal places for milliseconds (.ms)
    # Example: 5.123 -> "05.123", 15.9 -> "15.900"
    formatted_seconds = f"{remaining_seconds:06.3f}" # 06 = total width (SS.ms), .3f = 3 decimal places

    return f"{sign}{minutes}:{formatted_seconds}"

# --- Function to Calculate and Format the Delta ---
def calculate_time_delta_string(time_str1, time_str2):
    """
    Calculates the difference between two time strings (time2 - time1)
    and returns the result as a formatted MM:SS.ms string.
    Returns None if either input time string is invalid.
    """
    seconds1 = _convert_time_string(time_str1)
    seconds2 = _convert_time_string(time_str2)

    if seconds1 is None or seconds2 is None:
        print(f"Warning: Invalid input for delta calculation ('{time_str1}', '{time_str2}')")
        return None # Indicate error

    delta_seconds = seconds2 - seconds1

    return _format_seconds_to_mm_ss_ms(delta_seconds)

# *** Targets Leaderboard.aspx ***
def _build_event_url(event_type):
    #https://results.bajasae.net/Leaderboard.aspx?Event=MANU

    event_key = event_url_keys.get(event_type.lower())
    if not event_key: return None
    return f"{BASE_URL_LEADERBOARD}Leaderboard.aspx?Event={event_key}"


def _extract_html(url):
    if not url: return None
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, timeout=30, headers=headers)
        response.raise_for_status()
        return response.content
    except requests.exceptions.Timeout:
        print(f"[Scraper] Warning: Timeout fetching URL {url}"); return None
    except requests.exceptions.RequestException as e:
        print(f"[Scraper] Warning: Error fetching URL {url}: {e}"); return None


# --- Type Conversion Helpers (Unchanged) ---
def _safe_int_convert(value):
    if value is None: return None
    try:
        return int(str(value).strip().split()[0])
    except (ValueError, TypeError):
        return None


def _safe_float_convert(value):
    if value is None: return None
    try:
        cleaned_value = str(value).strip().split()[0]
        if not cleaned_value or cleaned_value == '---': return None
        # Remove 'Ft' etc. specific to leaderboard output
        cleaned_value = ''.join(filter(lambda x: x.isdigit() or x == '.' or x == '-', cleaned_value))
        return float(cleaned_value) if cleaned_value else None
    except (ValueError, TypeError):
        return None


def _convert_time_string(time_str):
    if time_str is None: return None
    time_str = str(time_str).strip().lower()
    if not time_str or time_str in ['dns', 'dnf', '---', '']: return None
    try:
        time_str_cleaned = time_str.split()[0]
        if ':' in time_str_cleaned:
            parts = time_str_cleaned.split(':'); return (int(parts[0]) * 60) + float(parts[1])
        else:
            return float(time_str_cleaned)
    except (ValueError, IndexError, TypeError):
        return None

# --- Event Specific Parsing Functions (ADAPTED FOR LEADERBOARD.ASPX) ---

# --- Helper Functions ---

# ... (existing helpers: _build_event_url, _extract_html, _safe_int_convert, etc.) ...

def _parse_detailed_timestamp(ts_str):
    """ Parses 'MM/DD/YYYY HH:MM:SS AM/PM' into a datetime object, returns None on error. """
    if not ts_str: return None
    try:
        # Adjust format string based on observed format
        # %I for 12-hour clock, %p for AM/PM
        return datetime.datetime.strptime(ts_str.strip(), '%m/%d/%Y %I:%M:%S %p')
    except (ValueError, TypeError):
        print(f"[Helper] Warning: Could not parse timestamp: '{ts_str}'")
        return None

def _extract_common_leaderboard_data(cols):
    """ Helper: Extracts Pos, Car, School, Team, Status from common Leaderboard columns. """
    school_team_span = cols[2].find_all('span')
    school = school_team_span[0].text.strip() if len(school_team_span) > 0 else cols[2].text.strip()
    team = school_team_span[1].text.strip() if len(school_team_span) > 1 else None
    return {
        "rank": cols[0].text.strip() or None,
        "car_number": _safe_int_convert(cols[1].text),
        "school": school,
        "team": team,
        "status": cols[3].text.strip() if len(cols) > 3 else None,
    }


def _parse_endurance(html_content):
    """ Parses Endurance Leaderboard: Pos, Car, School/Team, Status, Laps(idx 4) """
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': event_table_ids['endurance']})
    results = []
    if not table: print("[Scraper] Warning: Endurance table not found."); return results
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 5:  # Need at least 5 columns for Laps
            try:
                data = _extract_common_leaderboard_data(cols)
                data["laps"] = cols[3].text.strip() or None  # Laps is 5th col (index 4)
                lastLap = cols[5].text.strip()
                time_part = lastLap.split('\n')[0]
                data["lastLap"] = time_part or None
                results.append(data)
            except Exception as e:
                print(f"[Scraper] Error parsing endurance row: {e}, Cols: {[c.text for c in cols]}")
    return results


def _parse_suspension(html_content):
    """ Parses Suspension Leaderboard: Pos, Car, School/Team, Status, Time(idx 4), Distance(idx 5) """
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': event_table_ids['suspension']})
    results = []
    if not table: print("[Scraper] Warning: Suspension table not found."); return results
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 6:  # Need at least 6 columns for Time and Distance
            try:
                data = _extract_common_leaderboard_data(cols)
                data["best_time"] = _convert_time_string(cols[4].text)  # Map Time -> best_time
                data["best_distance"] = _safe_float_convert(cols[5].text)  # Map Dist -> best_distance
                results.append(data)
            except Exception as e:
                print(f"[Scraper] Error parsing suspension row: {e}, Cols: {[c.text for c in cols]}")
    return results


def _parse_acceleration(html_content):
    """ Parses Acceleration Leaderboard: Pos, Car, School/Team, Status, Time(idx 4) """
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': event_table_ids['acceleration']})
    results = []
    if not table: print("[Scraper] Warning: Acceleration table not found."); return results
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 5:  # Need at least 5 columns for Time
            try:
                data = _extract_common_leaderboard_data(cols)
                data["time1"] = _convert_time_string(cols[4].text)  # Map Time -> time1 (proxy)
                results.append(data)
            except Exception as e:
                print(f"[Scraper] Error parsing acceleration row: {e}, Cols: {[c.text for c in cols]}")
    return results


def _parse_maneuverability(html_content):
    """ Parses Maneuverability Leaderboard: Pos, Car, S/T, Status, AdjTime(4), RawTime(5), Cones(6) """
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': event_table_ids['maneuverability']})
    results = []
    if not table: print("[Scraper] Warning: Maneuverability table not found."); return results
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 7:  # Need at least 7 columns for AdjTime, RawTime, Cones
            try:
                data = _extract_common_leaderboard_data(cols)
                data["bestTime"] = _convert_time_string(cols[4].text)  # Map AdjTime -> bestTime
                data["totalTime1"] = _convert_time_string(cols[5].text)  # Map RawTime -> totalTime1 (proxy)
                data["minorPenalty1"] = _safe_float_convert(cols[6].text)  # Map Cones -> minorPenalty1 (proxy)
                results.append(data)
            except Exception as e:
                print(f"[Scraper] Error parsing maneuverability row: {e}, Cols: {[c.text for c in cols]}")
    return results


def _parse_hillclimb(html_content):
    """ Parses HillClimb Leaderboard: Pos, Car, School/Team, Status, Time(idx 4), Distance(idx 5) """
    # Assuming same structure as Suspension Leaderboard
    soup = BeautifulSoup(html_content, 'html.parser')
    table = soup.find('table', {'id': event_table_ids['hillclimb']})
    results = []
    if not table: print("[Scraper] Warning: HillClimb table not found."); return results
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 6:  # Need at least 6 columns for Time and Distance
            try:
                data = _extract_common_leaderboard_data(cols)
                data["time1"] = _convert_time_string(cols[4].text)  # Map Time -> time1 (proxy)
                data["distance1"] = _safe_float_convert(cols[5].text)  # Map Dist -> distance1 (proxy)
                results.append(data)
            except Exception as e:
                print(f"[Scraper] Error parsing hillclimb row: {e}, Cols: {[c.text for c in cols]}")
    return results


def _parse_car_detailed_laps(car_number):
    """ Fetches and parses detailed lap times for a single car_number.
        Returns a dictionary {lap_number: (lap_time_seconds, passed_at_dt)}
    """
    laps_data = {}
    url = f"{BASE_URL_LEADERBOARD}MyResults.aspx?carnum={car_number}&tab=endurance" # Use correct base URL
    print(f"[Detailed Laps] Fetching: {url}")
    html_content = _extract_html(url)
    if not html_content:
        print(f"[Detailed Laps] Failed to get HTML for car {car_number}")
        return laps_data # Return empty dict on fetch failure

    soup = BeautifulSoup(html_content, 'html.parser')
    # Find the panel containing the lap times table
    # The id is MainContent_PanelEnduranceLaps based on the HTML provided
    laps_panel = soup.find('div', {'id': 'MainContent_PanelEnduranceLaps'})
    if not laps_panel:
        print(f"[Detailed Laps] Warning: Lap times panel 'MainContent_PanelEnduranceLaps' not found for car {car_number}")
        return laps_data

    table = laps_panel.find('table') # Find the first table within the panel
    if not table:
        print(f"[Detailed Laps] Warning: Lap times table not found within panel for car {car_number}")
        return laps_data

    lap_counter = 0 # Start counter for lap number
    for row in table.find_all('tr')[1:]: # Skip header row
        cols = row.find_all('td')
        # Expected columns: Checkpoint(0), Passed At(1), Segment Time(2), Lap Time(3), Battery(4), Status(5)
        if len(cols) >= 4:
            checkpoint = cols[0].text.strip()
            # Only count laps at the Start/Finish Line
            if "start/finish" in checkpoint.lower():
                lap_counter += 1
                lap_time_str = cols[3].text.strip()
                passed_at_str = cols[1].text.strip()

                lap_time_sec = _convert_time_string(lap_time_str) # Assumes MM:SS.ms or SS.ms
                passed_at_dt = _parse_detailed_timestamp(passed_at_str)

                if lap_time_sec is not None:
                     laps_data[lap_counter] = (lap_time_sec, passed_at_dt)
                else:
                    print(f"[Detailed Laps] Warning: Could not parse lap time '{lap_time_str}' for car {car_number}, lap {lap_counter}")
        else:
            print(f"[Detailed Laps] Warning: Skipping short row in lap table for car {car_number}")

    print(f"[Detailed Laps] Parsed {len(laps_data)} laps for car {car_number}")
    return laps_data
# Map event type strings (lowercase) to the updated parsing functions
event_parser_functions = {
    "endurance": _parse_endurance,
    "hillclimb": _parse_hillclimb,
    "suspension": _parse_suspension,
    "acceleration": _parse_acceleration,
    "maneuverability": _parse_maneuverability,
}

# --- Core Scraping/DB Functions ---
# These functions use the updated mappings, parsers, and SQL statements

def get_monitored_events():
    return list(event_url_keys.keys())


def get_html_and_hash(event_type):
    event_type_lower = event_type.lower()
    url = _build_event_url(event_type_lower)
    table_id = event_table_ids.get(event_type_lower)
    if not url or not table_id: print(
        f"[Scraper] Error: No URL or Table ID for event type '{event_type_lower}'"); return None, None
    print(f"[Scraper] Fetching URL: {url}")
    full_html_content = _extract_html(url)
    if not full_html_content: print(f"[Scraper] Failed to fetch HTML for {event_type_lower}"); return None, None
    try:
        soup = BeautifulSoup(full_html_content, 'html.parser')
        table_element = soup.find('table', {'id': table_id})
        if not table_element:
            print(
                f"[Scraper] Warning: Table ID '{table_id}' not found for {event_type_lower} in fetched HTML from {url}.")
            return None, None
        table_html_str = str(table_element);
        table_html_bytes = table_html_str.encode('utf-8');
        table_hash_str = hashlib.sha256(table_html_bytes).hexdigest()
        return full_html_content, table_hash_str
    except Exception as e:
        print(f"[Scraper] Error parsing/hashing for {event_type_lower}: {e}"); return None, None


def parse_event_html(event_type, full_html_content_bytes):
    parser_func = event_parser_functions.get(event_type.lower())
    if not parser_func: print(f"[Scraper] Error: No parser function found for event type '{event_type}'"); return None
    if not full_html_content_bytes: print(
        f"[Scraper] Error: Cannot parse empty HTML content for {event_type}."); return None
    try:
        print(parser_func(full_html_content_bytes))
        return parser_func(full_html_content_bytes)
    except Exception as e:
        print(f"[Scraper] Error calling parser for {event_type}: {e}"); return None


def get_stored_hash(cursor, event_type):
    table_name = f"EventState{race_identifier}";
    query = f"SELECT last_hash FROM [{table_name}] WHERE event_type = ?"
    try:
        cursor.execute(query, (event_type.lower(),)); result = cursor.fetchone(); return result[0] if result else None
    except pyodbc.Error as ex:
        sqlstate = ex.args[0]; print(
            f"[DB Op] DB error getting hash from [{table_name}]: {ex}") if '42S02' not in sqlstate else None
    except Exception as e:
        print(f"[DB Op] Unexpected error getting hash: {e}")
    return None


def update_stored_hash(cursor, event_type, new_hash):
    table_name = f"EventState{race_identifier}"
    query = f"""MERGE INTO [{table_name}] AS target USING (VALUES (?, ?, ?)) AS source (et, nh, ct) ON target.event_type = source.et WHEN MATCHED THEN UPDATE SET target.last_hash = source.nh, target.last_checked = source.ct WHEN NOT MATCHED THEN INSERT (event_type, last_hash, last_checked) VALUES (source.et, source.nh, source.ct); """
    try:
        current_time = datetime.datetime.now(); cursor.execute(query, (
        event_type.lower(), new_hash, current_time)); return True
    except pyodbc.Error as ex:
        print(f"[DB Op] DB error updating hash for {event_type} in [{table_name}]: {ex}"); return False
    except Exception as e:
        print(f"[DB Op] Unexpected error updating hash for {event_type}: {e}"); return False


def get_latest_record(cursor, event_type, car_number_to_check):
    if car_number_to_check is None: return None
    event_type_lower = event_type.lower();
    table_key = event_type_lower
    table_name_pascal = event_type_lower.capitalize().replace('h',
                                                              'H') if event_type_lower == 'hillclimb' else event_type_lower.capitalize()
    table_name = f"{table_name_pascal}{race_identifier}"
    compare_cols_list = event_compare_columns.get(table_key)  # Uses updated comparison list
    if not compare_cols_list: print(
        f"[DB Op] Warning: No compare columns defined for event type '{table_key}'"); return None
    columns_to_select = ", ".join([f"[{col}]" for col in compare_cols_list])
    if 'car_number' not in compare_cols_list: columns_to_select += ", [car_number]"
    query = f"SELECT TOP 1 {columns_to_select} FROM [{table_name}] WHERE car_number = ? ORDER BY log_id DESC"
    try:
        cursor.execute(query, (car_number_to_check,));
        row = cursor.fetchone()
        if row:
            selected_columns = [column[0] for column in cursor.description]; return dict(zip(selected_columns, row))
        else:
            return None
    except pyodbc.Error as ex:
        sqlstate = ex.args[0]; print(
            f"[DB Op] DB error in get_latest_record for car {car_number_to_check} in [{table_name}]: {ex}") if '42S02' not in sqlstate else None
    except Exception as e:
        print(f"[DB Op] Unexpected error in get_latest_record for car {car_number_to_check}: {e}")
    return None


def data_has_changed(event_type, new_data_dict, latest_db_record_dict):
    # Uses updated event_compare_columns
    if latest_db_record_dict is None: return True
    fields_to_compare = event_compare_columns.get(event_type.lower())
    if not fields_to_compare: return True
    car_num = new_data_dict.get('car_number')
    for field in fields_to_compare:
        new_value = new_data_dict.get(field);
        old_value = latest_db_record_dict.get(field)
        if new_value is None and old_value is None: continue
        if new_value is None or old_value is None: return True  # Changed if one is None
        try:
            # Use tolerance for floats, direct compare otherwise
            if isinstance(new_value, float):
                # Convert old value to float for comparison if needed
                try:
                    old_float = float(old_value)
                except (ValueError, TypeError):
                    return True  # Treat type mismatch as change
                if abs(new_value - old_float) > 0.0001: return True
            elif isinstance(new_value, str):
                if str(new_value).strip() != str(old_value).strip(): return True
            elif new_value != old_value:
                return True
        except (TypeError, ValueError) as e:
            return True  # Treat comparison errors as a change
    return False  # No differences found in compared fields


def insert_event_data_batch(cursor, event_type, data_tuples_list):
    # Uses updated event_insert_sql
    event_type_lower = event_type.lower()
    sql_insert = event_insert_sql.get(event_type_lower)
    table_name_pascal = event_type_lower.capitalize().replace('h',
                                                              'H') if event_type_lower == 'hillclimb' else event_type_lower.capitalize()
    table_name = f"{event_type}{race_identifier}"
    if not sql_insert: print(f"[DB Op] Error: No INSERT SQL defined for event type '{event_type_lower}'"); return False
    if not data_tuples_list: return True
    print(f"[DB Op] Attempting batch INSERT into [{table_name}] for {len(data_tuples_list)} rows...")
    try:
        if hasattr(cursor, 'fast_executemany'):
            cursor.fast_executemany = True; print("  (Using fast_executemany)")
        else:
            cursor.fast_executemany = False
        cursor.executemany(sql_insert, data_tuples_list)
        print(f"  Batch INSERT for {event_type} potentially successful. cursor.rowcount: {cursor.rowcount}")
        return True
    except pyodbc.Error as ex:
        print(f"[DB Op] CRITICAL DB error during batch INSERT into [{table_name}]: {ex}"); print(
            f"  First tuple: {data_tuples_list[0] if data_tuples_list else 'N/A'}"); return False
    except Exception as e:
        print(f"[DB Op] CRITICAL Unexpected error during batch INSERT into {table_name}: {e}"); print(
            f"  First tuple: {data_tuples_list[0] if data_tuples_list else 'N/A'}"); return False


def initialize_tables():
    # Schema definition remains unchanged - relies on NULLable columns
    if not db_connection_string: print(
        "[DB Init] Error: Cannot initialize tables, DB connection string missing."); return
    conn = None;
    print("[DB Init] Initializing database tables...")
    try:
        conn = pyodbc.connect(db_connection_string);
        cursor = conn.cursor()
        event_state_table = f"EventState{race_identifier}"
        sql_event_state = f"""IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = '{event_state_table}') BEGIN CREATE TABLE [{event_state_table}] ( event_type VARCHAR(50) PRIMARY KEY, last_hash VARCHAR(64) NOT NULL, last_checked DATETIME2 NULL ); PRINT '[DB Init] Table [{event_state_table}] created.'; END ELSE BEGIN PRINT '[DB Init] Table [{event_state_table}] already exists.'; END """
        base_dynamic_columns = """log_id INT IDENTITY(1,1) PRIMARY KEY, car_number INT NULL, rank VARCHAR(50) NULL, school VARCHAR(255) NULL, team VARCHAR(255) NULL, scraped_at DATETIME2 NOT NULL DEFAULT GETDATE() """
        table_schemas = {
            f"Endurance{race_identifier}": f"laps VARCHAR(50) NULL, points FLOAT NULL, lastLap VARCHAR(50) NULL, gapToNext VARCHAR(50) NULL",
            f"Suspension{race_identifier}": f"distance_run1 FLOAT NULL, time_run1 FLOAT NULL, distance_run2 FLOAT NULL, time_run2 FLOAT NULL, best_time FLOAT NULL, best_distance FLOAT NULL, score FLOAT NULL",
            f"Acceleration{race_identifier}": f"time1 FLOAT NULL, time2 FLOAT NULL, score FLOAT NULL",
            f"Maneuverability{race_identifier}": f"time1 FLOAT NULL, minorPenalty1 FLOAT NULL, totalTime1 FLOAT NULL, time2 FLOAT NULL, minorPenalty2 FLOAT NULL, totalTime2 FLOAT NULL, bestTime FLOAT NULL, score FLOAT NULL",
            f"HillClimb{race_identifier}": f"distance1 FLOAT NULL, time1 FLOAT NULL, distance2 FLOAT NULL, time2 FLOAT NULL, score FLOAT NULL"}
        all_tables_sql = {event_state_table: sql_event_state}
        for table_name, specific_columns in table_schemas.items():
            full_column_sql = base_dynamic_columns + "," + specific_columns
            create_sql = f""" IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = '{table_name}') BEGIN CREATE TABLE [{table_name}] ( {full_column_sql} ); PRINT '[DB Init] Table [{table_name}] created.'; END ELSE BEGIN PRINT '[DB Init] Table [{table_name}] already exists.'; END """
            all_tables_sql[table_name] = create_sql
        for table_name, sql_command in all_tables_sql.items():
            try:
                print(f"[DB Init] Checking/Creating table: [{table_name}]..."); cursor.execute(
                    sql_command); conn.commit()
            except pyodbc.Error as table_ex:
                print(f"[DB Init] DB error for table [{table_name}]: {table_ex}"); conn.rollback()
            except Exception as table_gen_ex:
                print(f"[DB Init] Python error creating SQL for [{table_name}]: {table_gen_ex}")
        print("[DB Init] Finished table initialization check.")
    except pyodbc.Error as e:
        print(f"[DB Init] DB connection error: {e}")
    except Exception as e:
        print(f"[DB Init] Unexpected error: {e}")
    finally:
        if conn: conn.close(); print("[DB Init] DB connection closed.")


# --- Main Scraping Cycle Function (Uses updated logic) ---
def run_scrape_cycle():
    if not db_connection_string: print(
        "[Scraper Cycle] Error: Cannot run scrape cycle, DB connection string missing."); return []
    print(f"\n--- Starting Scrape Cycle: {datetime.datetime.now()} ---")
    conn = None;
    updated_event_list = [];
    data_to_insert_batches = {};
    hashes_to_update = {};
    any_changes_detected = False
    try:
        conn = pyodbc.connect(db_connection_string);
        cursor = conn.cursor();
        print("[Scraper Cycle] DB connected.")
        for event_type in get_monitored_events():
            print(f"[Scraper Cycle] Checking: {event_type}...")
            html_content, current_hash = None, None
            html_content, current_hash = get_html_and_hash(event_type)
            if current_hash is None or html_content is None: print(
                f"  Skipping {event_type}: Could not get current HTML/hash."); continue

            last_hash = get_stored_hash(cursor, event_type)
            if current_hash != last_hash:
                any_changes_detected = True;
                print(f"  Change detected for {event_type}! (Hash mismatch)")
                parsed_rows = parse_event_html(event_type, html_content)  # Uses updated parsers
                if parsed_rows is None: print(
                    f"  Error: Failed parsing {event_type} HTML after hash change. Skipping DB inserts."); continue
                if not parsed_rows: print(
                    f"  Warning: Parsing for {event_type} returned zero rows. Skipping DB inserts."); hashes_to_update[
                    event_type] = current_hash; continue

                print(f"  Parsed {len(parsed_rows)} rows for {event_type}.");
                event_batch = []
                for new_row_data in parsed_rows:
                    car_num = new_row_data.get('car_number')
                    if car_num is None: continue
                    latest_db_record = get_latest_record(cursor, event_type,
                                                         car_num)  # Uses updated compare columns internally
                    if data_has_changed(event_type, new_row_data, latest_db_record):  # Uses updated compare columns
                        # Prepare tuple based on the *specific event's* INSERT statement (event_insert_sql)
                        try:
                            tuple_vals = None
                            if event_type == "endurance":
                                tuple_vals = (
                                new_row_data.get('car_number'), new_row_data.get('rank'), new_row_data.get('school'),
                                new_row_data.get('team'), new_row_data.get('laps'), new_row_data.get('lastLap'))
                            elif event_type == "suspension":
                                tuple_vals = (
                                new_row_data.get('car_number'), new_row_data.get('rank'), new_row_data.get('school'),
                                new_row_data.get('team'), new_row_data.get('best_time'),
                                new_row_data.get('best_distance'))
                            elif event_type == "acceleration":
                                tuple_vals = (
                                new_row_data.get('car_number'), new_row_data.get('rank'), new_row_data.get('school'),
                                new_row_data.get('team'), new_row_data.get('time1'))  # Mapped Time -> time1
                            elif event_type == "maneuverability":
                                tuple_vals = (
                                new_row_data.get('car_number'), new_row_data.get('rank'), new_row_data.get('school'),
                                new_row_data.get('team'), new_row_data.get('bestTime'), new_row_data.get('totalTime1'),
                                new_row_data.get('minorPenalty1'))  # Mapped AdjT, RawT, Cones
                            elif event_type == "hillclimb":
                                tuple_vals = (
                                new_row_data.get('car_number'), new_row_data.get('rank'), new_row_data.get('school'),
                                new_row_data.get('team'), new_row_data.get('time1'),
                                new_row_data.get('distance1'))  # Mapped Time, Dist
                            if tuple_vals:
                                event_batch.append(tuple_vals)
                            else:
                                print(f"  Warning: Could not create data tuple for {event_type}, car {car_num}.")
                        except Exception as prep_ex:
                            print(f"  Error preparing data tuple for {event_type}, car {car_num}: {prep_ex}.")
                if event_batch: data_to_insert_batches[event_type] = event_batch
                hashes_to_update[event_type] = current_hash  # Mark hash for update if parsing succeeded
            else:
                print(f"  No change detected for {event_type} (hash match).")  # Verbose logging for no change
        # --- End of Event Loop ---
        if data_to_insert_batches or hashes_to_update:
            print("[Scraper Cycle] Performing database updates...")
            all_db_ops_successful = True
            if data_to_insert_batches:
                for event_type_to_insert, data_list in data_to_insert_batches.items():
                    if not insert_event_data_batch(cursor, event_type_to_insert,
                                                   data_list): all_db_ops_successful = False; print(
                        f"CRITICAL: Batch insert FAILED for {event_type_to_insert}. Rolling back."); break
            if all_db_ops_successful and hashes_to_update:
                print("[Scraper Cycle] Updating stored hashes...")
                for event_type_to_update, hash_to_update in hashes_to_update.items():
                    if not update_stored_hash(cursor, event_type_to_update,
                                              hash_to_update): all_db_ops_successful = False; print(
                        f"CRITICAL: Failed to update stored hash for {event_type_to_update}. Rolling back."); break
            if all_db_ops_successful:
                conn.commit();
                updated_event_list = list(hashes_to_update.keys());
                print(f"[Scraper Cycle] Transaction committed. Updated events recorded: {updated_event_list}")
                if updated_event_list:
                    try:
                        script_dir = os.path.dirname(__file__);
                        status_file_path = os.path.join(script_dir, "update_status.txt");
                        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat();
                        events_str = ','.join(updated_event_list)
                        with open(status_file_path, "w") as f:
                            f.write(f"{timestamp}\n"); f.write(f"{events_str}\n")
                        print(f"UPDATE_SIGNAL: Wrote update status to {status_file_path}")
                    except Exception as file_ex:
                        print(f"[Scraper Cycle] Error writing update status file '{status_file_path}': {file_ex}")
            else:
                print(
                    "[Scraper Cycle] Errors occurred during DB operations. Rolling back transaction."); conn.rollback(); updated_event_list = []
        elif any_changes_detected:
            print(
                "[Scraper Cycle] Changes detected, but no data inserted. Hashes not updated."); updated_event_list = []
        else:
            print("[Scraper Cycle] No hash changes detected requiring DB updates."); updated_event_list = []
    except pyodbc.Error as db_ex:
        print(f"[Scraper Cycle] FATAL DB connection or transaction error: {db_ex}"); updated_event_list = [];
        if conn: conn.rollback()
    except Exception as e:
        import traceback
        print(f"[Scraper Cycle] FATAL Unexpected error: {e}")
        traceback.print_exc()
    if conn: conn.rollback()
    if conn: conn.close(); print("[Scraper Cycle] DB connection closed.")
    return updated_event_list

# --- Main execution block ---
if __name__ == "__main__":

    print("Running scraper.py as main script...")
    print("\n--- Initializing Tables (if needed) ---")
    initialize_tables()
    # interval_seconds = 60 # 1 minute
    interval_seconds = 15  # 2 minutes
    # interval_seconds = 300 # 5 minutes
    print(f"\n--- Starting Continuous Scraping (Interval: {interval_seconds}s) ---")
    print("Targeting Leaderboard URL:", BASE_URL_LEADERBOARD)
    print("Press Ctrl+C to stop.")
    while True:
        updated_events_loop = run_scrape_cycle()
        print(f"Sleeping for {interval_seconds} seconds...")
        try:
            time.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("\nStopping continuous scraping.")
            break
        except Exception as sleep_err:
            print(f"Error during sleep: {sleep_err}")
            break
