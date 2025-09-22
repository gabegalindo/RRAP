# api_server.py
import os
from flask import Flask, jsonify, abort, send_from_directory
from flask_cors import CORS
import sys
import datetime # Needed for timestamp comparison (optional here, mainly in frontend)
from apscheduler.schedulers.background import BackgroundScheduler
import time

# --- Import Query Functions and Config from db_queries.py ---
try:
    # Import the necessary functions and config variables
    from save import (
        query_latest_event_data,
        query_latest_team_data,
        run_scrape_cycle,
        initialize_tables,
        db_connection_string, # Needed for check
        race_identifier # Potentially needed if API logic uses it directly
    )
    QUERY_FUNCTIONS_AVAILABLE = True
    print("Successfully imported query functions and config from db_queries.py")
    if not db_connection_string:
         print("Warning: db_connection_string loaded as None/empty from db_queries.py")
except ImportError as e:
    print(f"FATAL ERROR: Could not import from db_queries.py: {e}")
    QUERY_FUNCTIONS_AVAILABLE = False
    # Define dummy functions to prevent crashes if import fails, but API will be useless
    def query_latest_event_data(event_type): return None, "Query functions unavailable due to import error."
    def query_latest_team_data(car_number): return None, "Query functions unavailable due to import error."
    db_connection_string = None
    race_identifier = None
except Exception as e:
    print(f"FATAL ERROR: Unexpected error importing from db_queries.py: {e}")
    QUERY_FUNCTIONS_AVAILABLE = False
    # Define dummy functions
    def query_latest_event_data(event_type): return None, "Query functions unavailable due to unexpected import error."
    def query_latest_team_data(car_number): return None, "Query functions unavailable due to unexpected import error."
    db_connection_string = None
    race_identifier = None

# --- Flask App Setup ---
app = Flask(__name__)
CORS(app) # Enable CORS for all routes, suitable for local dev
print("Flask app created and CORS enabled.")

# --- Define path to the status file ---
# Use __file__ to get the directory where api_server.py is located
script_dir = os.path.dirname(__file__)
STATUS_FILE_PATH = os.path.join(script_dir, "update_status.txt")
print(f"Monitoring status file at: {STATUS_FILE_PATH}")

# --- API Routes ---

@app.route('/')
def home():
    return jsonify({"message": f"Baja Competition Data API ({race_identifier}) is Running"})

@app.route('/api/update-status', methods=['GET'])
def get_update_status():
    """Reads the status file and returns the last update timestamp and events."""
    # print("[API /api/update-status] Request received") # Verbose logging
    try:
        if os.path.exists(STATUS_FILE_PATH):
            with open(STATUS_FILE_PATH, "r") as f:
                lines = f.readlines()
                last_update_timestamp = lines[0].strip() if len(lines) > 0 else None
                # Ensure events are split correctly, handle empty string case, filter empty strings
                updated_events = lines[1].strip().split(',') if len(lines) > 1 and lines[1].strip() else []
                updated_events = [event for event in updated_events if event] # Filter out potential empty strings

            # print(f"  Status file found: Timestamp={last_update_timestamp}, Events={updated_events}")
            return jsonify({
                "last_update_timestamp": last_update_timestamp,
                "updated_events": updated_events
            })
        else:
            # File doesn't exist yet (scraper might not have run/updated)
            # print("  Status file not found.")
            return jsonify({
                "last_update_timestamp": None,
                "updated_events": []
            })
    except Exception as e:
        print(f"[API /api/update-status] Error reading status file '{STATUS_FILE_PATH}': {e}")
        # Return 500 Internal Server Error
        return jsonify({"error": "Could not read update status file", "details": str(e)}), 500

# --- Endpoint for Event Results ---
@app.route('/api/results/<event_type>/latest', methods=['GET'])
def get_event_results_api(event_type):
    """API endpoint to get latest results for a specific event."""
    print(f"[API /api/results/{event_type}/latest] Request received")
    if not QUERY_FUNCTIONS_AVAILABLE:
        print("  Error: Query functions unavailable.")
        return jsonify({"error": "Query functions unavailable due to server configuration error"}), 500
    if not db_connection_string:
        print("  Error: DB connection string not configured.")
        return jsonify({"error": "Database connection is not configured on the server"}), 500

    # Basic validation of event_type? (Optional)
    # known_events = ["endurance", "hillclimb", "suspension", "acceleration", "maneuverability"]
    # if event_type.lower() not in known_events:
    #     print(f"  Error: Invalid event type '{event_type}' requested.")
    #     return jsonify({"error": f"Invalid event type specified: {event_type}"}), 400

    results, error = query_latest_event_data(event_type.lower()) # Call function from db_queries.py

    if error:
        # Determine status code based on error message
        if 'not found' in error.lower():
            status_code = 404
            print(f"  Info: Table/Data not found for {event_type}: {error}")
            return jsonify({"error": error}), status_code # Return 404
        else:
            status_code = 500 # Assume other errors are server-side
            print(f"  Error fetching {event_type}: {error}")
            return jsonify({"error": "An error occurred while fetching event results", "details": error}), status_code # Return 500
    elif results is None:
         # Should not happen if error is None, but handle defensively
         print(f"  Warning: No data returned for {event_type}, but no error reported.")
         return jsonify([]), 200 # OK, but empty data
    else:
        print(f"  Success: Sending {len(results)} results for {event_type}")
        # Ensure results are serializable (datetime objects might need conversion, though pyodbc usually handles this)
        # For safety, could iterate and convert datetime if issues arise
        return jsonify(results), 200

# --- Endpoint for Team Results ---
@app.route('/api/team/<int:car_number>/latest', methods=['GET'])
def get_team_results_api(car_number):
    """API endpoint to get latest results for a specific team."""
    print(f"[API /api/team/{car_number}/latest] Request received")
    if not QUERY_FUNCTIONS_AVAILABLE:
        print("  Error: Query functions unavailable.")
        return jsonify({"error": "Query functions unavailable due to server configuration error"}), 500
    if not db_connection_string:
        print("  Error: DB connection string not configured.")
        return jsonify({"error": "Database connection is not configured on the server"}), 500

    results, error = query_latest_team_data(car_number) # Call function from db_queries.py

    if error:
        # Determine status code
        if 'not found' in error.lower():
             status_code = 404
             print(f"  Info: Data not found for car {car_number}: {error}")
             return jsonify({"error": error}), status_code # 404 Not Found
        else:
             status_code = 500
             print(f"  Error fetching results for car {car_number}: {error}")
             return jsonify({"error": "An error occurred while fetching team results", "details": error}), status_code # 500 Internal Server Error
    elif results is None:
        # Should not happen if error is None, but handle defensively
        print(f"  Warning: No data returned for car {car_number}, but no error reported.")
        # Return 404 as the primary reason is likely no data found for the car
        return jsonify({"error": f"No results found for car number {car_number}."}), 404
    else:
        print(f"  Success: Sending results for car {car_number}")
        # Ensure results are JSON serializable
        return jsonify(results), 200

def background_scraper_task():
    print(f"\n--- Running start time {time.strftime('%Y-%m-%d %H:%M:%S')} ---")
    try:
        run_scrape_cycle()
    except Exception as e:
        print(f"Error during background scraping task: {e}")
    print(f"--- Completed at {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")

# --- Run the Server ---
if __name__ == '__main__':
    print("application starting")
    if QUERY_FUNCTIONS_AVAILABLE:
        initialize_tables() 
    else:
        print("FATAL: Query functions unavailable. Exiting.")
    scheduler = BackgroundScheduler()
    scrape_interval_seconds = 30
    scheduler.add_job(func=background_scraper_task, trigger="interval", seconds=scrape_interval_seconds)
    scheduler.start()
    print(f"Background scraper task scheduled every {scrape_interval_seconds} seconds.")
    api_port = 5001
    app.run(host='127.0.0.1', port=api_port, debug=True)
