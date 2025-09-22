import React, { useState, useEffect, useCallback } from "react";
// No longer importing components from separate files

// --- Configuration ---
const API_BASE_URL = "http://127.0.0.1:5001";
const POLLING_INTERVAL_MS = 15000; // 15 seconds
const OUR_TEAM_NUMBER = 88; // Your team's number

// --- Component Definitions (Previously in separate files) ---

// --- Navbar Components ---
function NavItem({ num, selected, setSelected, children }) {
    const style = {
        padding: '10px 15px',
        cursor: 'pointer',
        fontWeight: selected === num ? 'bold' : 'normal',
        borderBottom: selected === num ? '2px solid blue' : 'none',
        display: 'inline-block'
    };
    return (
        <p style={style} onClick={() => setSelected(num)}>
            {children}
        </p>
    );
}

function Navbar({ children }) {
     const navStyle = {
         display: 'flex',
         alignItems: 'center',
         borderBottom: '1px solid #ccc',
         padding: '5px 10px',
         backgroundColor: '#393D47'
     };
     const itemsStyle = {
          marginLeft: '20px'
     }
    return (
        <div className="navbar" style={navStyle}>
            <img
                src="/rebelracing_normal.png" // Assumes logo is in public folder
                alt="Logo"
                style={{ height: "50px", width: "auto", paddingTop: "1rem"}}
            />
            <div className="navbar-items" style={itemsStyle}>{children}</div>
        </div>
    );
}

// --- Event Selector Component ---
function EventSelector({ events, selectedEventKey, onSelectEvent }) {
     const containerStyle = { border: '1px solid lightgrey', padding: '10px', margin: '10px 0', borderRadius: '5px'};
     const buttonStyle = (key) => ({
         padding: '8px 12px',
         margin: '0 5px 5px 0',
         cursor: 'pointer',
         border: '1px solid #ccc',
         borderRadius: '4px',
         backgroundColor: selectedEventKey === key ? '#cce5ff' : 'transparent',
         fontWeight: selectedEventKey === key ? 'bold' : 'normal',
     });

    return (
        <div className="event-selector" style={containerStyle}>
             <h4>Select Event</h4>
             {events.map(event => (
                <button
                    key={event.key}
                    style={buttonStyle(event.key)}
                    onClick={() => onSelectEvent(event.key)}
                    disabled={selectedEventKey === event.key}
                >
                    {event.label}
                </button>
             ))}
        </div>
    );
}

// --- Car Input Component ---
function CarInput({ onSearch, initialValue = '' }) {
    const [inputValue, setInputValue] = useState(initialValue);

    // Update local state if initialValue prop changes (e.g., on first load)
    useEffect(() => {
        setInputValue(initialValue || '');
    }, [initialValue]);

    function handleSubmit(e) {
        e.preventDefault();
        if (inputValue.trim() === "" || Number(inputValue) <= 0) {
            onSearch(null);
            return;
        }
        onSearch(Number(inputValue));
    }

    function handleChange(e) {
        const value = e.target.value;
        if (/^\d*$/.test(value) && value.length < 4) {
            setInputValue(value);
        }
    }

    const containerStyle = { border: '1px solid lightgrey', padding: '10px', margin: '10px 0', borderRadius: '5px'};

    return (
        <div className="car-input" style={containerStyle}>
            <h4>Car Search</h4>
            <form onSubmit={handleSubmit}>
                <input
                    type="number"
                    inputMode="numeric"
                    value={inputValue}
                    onChange={handleChange}
                    placeholder="Enter Car #"
                    min="1"
                    style={{ marginRight: '5px' }}
                />
                <button type="submit">Search</button>
            </form>
        </div>
    );
}

// --- Selected Team Stats Component ---
function SelectedTeamStats({
    stats,              // The full team results object: { endurance: {...}, ... }
    selectedEventKey,   // The key of the event to display, e.g., 'endurance'
    isLoading,
    error,
    searchedCarNumber,
    ourTeamNumber
}) {
    const containerStyle = { border: '1px solid lightgrey', padding: '10px', margin: '10px 0', borderRadius: '5px', minHeight: '150px'}; // Added minHeight

    let content;
    if (isLoading) {
        content = <p>Loading stats for car #{searchedCarNumber}...</p>;
    } else if (error) {
        content = <p style={{ color: 'red' }}>Error: {error}</p>;
    } else if (!searchedCarNumber) {
        content = <p>Enter a car number to see stats.</p>;
    } else if (!stats) {
        content = <p>No data loaded yet for car #{searchedCarNumber}.</p>;
    } else if (!stats[selectedEventKey]) { // Check if stats exist for the specific selected event
         content = <p>No '{selectedEventKey}' data found for car #{searchedCarNumber}.</p>;
    } else {
        // *** TODO: Implement detailed stat display for the selected event ***
        const eventData = stats[selectedEventKey];
        // Example: Basic display
        content = (
            <div>
                 {/* Add Team/School info if available (might be consistent across events) */}
                 <p><strong>School:</strong> {eventData?.school ?? 'N/A'}</p>
                 <p><strong>Team:</strong> {eventData?.team ?? 'N/A'}</p>
                 <hr />
                 <p><strong>Rank:</strong> {eventData?.rank ?? 'N/A'}</p>
                 {/* Add more specific stats based on selectedEventKey */}
                 {selectedEventKey === 'endurance' && <>
                 <p>Laps: {eventData?.laps ?? 'N/A'} </p>
                 <p>Last Lap: {eventData?.lastLap ?? 'N/A'}</p>
                     <p></p>
                 </>}

                 {(selectedEventKey === 'suspension' || selectedEventKey === 'hillclimb') && (
                    <>
                        <p>Best Time: {eventData?.best_time ?? eventData?.time1 ?? 'N/A'}</p>
                        <p>Best Distance: {eventData?.best_distance ?? eventData?.distance1 ?? 'N/A'}</p>
                    </>
                 )}
                 {selectedEventKey === 'acceleration' && <p>Time: {eventData?.time1 ?? 'N/A'}</p>}
                  {selectedEventKey === 'maneuverability' && (
                    <>
                        <p>Best Time (Adj): {eventData?.bestTime ?? 'N/A'}</p>
                        <p>Raw Time: {eventData?.totalTime1 ?? 'N/A'}</p>
                        <p>Cones: {eventData?.minorPenalty1 ?? 'N/A'}</p>
                    </>
                 )}

                 {/* Fallback: Show raw data for debugging */}
                 {/* <details>
                     <summary>Raw Data</summary>
                     <pre style={{maxHeight: '100px', overflow: 'auto'}}>{JSON.stringify(eventData, null, 2)}</pre>
                 </details> */}
            </div>
        );
    }

    return (
        <div className="individual-stats" style={containerStyle}>
            <h4>
                Team Stats ({selectedEventKey}) for Car #{searchedCarNumber}
                {Number(searchedCarNumber) === ourTeamNumber ? ' (Us)' : ''}
            </h4>
            {content}
        </div>
    );
}


// --- Broad Stats Component ---
function BroadStats(/* props needed: leaderboardData, ourTeamNumber, selectedEvent */) {
     const containerStyle = { border: '1px solid lightgrey', padding: '10px', margin: '10px 0', borderRadius: '5px'};
    // TODO: Implement logic to find Leader, Ahead, Behind based on selected leaderboard
    return (
        <div className="broad-stats" style={containerStyle}>
            <h4>Quick Summary</h4>
            <p>(Placeholder for Broad Stats - Needs implementation)</p>
        </div>
    );
}

// --- Leaderboard Component ---
function Leaderboard({
    apiBaseUrl,
    pollInterval,
    ourTeamNumber,
    selectedEventKey, // Controlled by App.js now
    eventMap          // Map of event keys to labels/backend keys
}) {
    const [leaderboardData, setLeaderboardData] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    // Map frontend keys to backend event types & columns expected from API
    // These keys MUST match the keys returned by the API's query_latest_event_data function
    const eventColumns = {
        endurance: { headers: ["Rank", "Car #", "School", "Team", "Laps", "Last Lap"], dataKeys: ["rank", "car_number", "school", "team", "laps", "lastLap"] },
        maneuverability: { headers: ["Rank", "Car #", "School", "Team", "Best Time", "Raw Time", "Cones"], dataKeys: ["rank", "car_number", "school", "team", "bestTime", "totalTime1", "minorPenalty1"] },
        suspension: { headers: ["Rank", "Car #", "School", "Team", "Best Time", "Best Dist"], dataKeys: ["rank", "car_number", "school", "team", "best_time", "best_distance"] },
        acceleration: { headers: ["Rank", "Car #", "School", "Team", "Time"], dataKeys: ["rank", "car_number", "school", "team", "time1"] },
        hillclimb: { headers: ["Rank", "Car #", "School", "Team", "Time", "Distance"], dataKeys: ["rank", "car_number", "school", "team", "time1", "distance1"] },
    };

    const fetchLeaderboard = useCallback(async (eventKey) => {
        const eventInfo = eventMap?.[eventKey];
        if (!eventInfo) { setError("Invalid event selected in App"); setLeaderboardData([]); return; }

        const backendKey = eventInfo.backendKey || eventKey; // Use specific backend key if needed
        console.log(`[Leaderboard] Fetching ${backendKey} data...`);
        setLoading(true);
        setError(null);
        try {
            const response = await fetch(`${apiBaseUrl}/api/results/${backendKey}/latest`);
            const data = await response.json();
            if (!response.ok) { throw new Error(data.error || data.details || `HTTP error ${response.status}`); }
            setLeaderboardData(Array.isArray(data) ? data : []);
        } catch (fetchError) {
            console.error(`[Leaderboard] Error fetching ${backendKey}:`, fetchError);
            setError(fetchError.message);
            setLeaderboardData([]);
        } finally { setLoading(false); }
    }, [apiBaseUrl, eventMap]);

    // Effect 1: Fetch when controlled selectedEventKey changes
     useEffect(() => {
       if (selectedEventKey && eventMap) { fetchLeaderboard(selectedEventKey); }
     }, [selectedEventKey, fetchLeaderboard, eventMap]);

    // Effect 2: Polling
    useEffect(() => {
        if (!selectedEventKey || !eventMap) return;
        const intervalId = setInterval(() => { fetchLeaderboard(selectedEventKey); }, pollInterval);
        return () => { clearInterval(intervalId); };
    }, [selectedEventKey, fetchLeaderboard, pollInterval, eventMap]);

    const containerStyle = { border: '1px solid lightgrey', padding: '10px', margin: '10px 0', borderRadius: '5px'};
    const currentEventLabel = eventMap?.[selectedEventKey]?.label || selectedEventKey;
    const currentColumns = eventColumns[selectedEventKey] || { headers: ["Rank", "Car #", "School", "Team", "Data"], dataKeys: ["rank", "car_number", "school", "team", "???"] }; // Default fallback

    // Helper to format leaderboard cell values
    const formatValue = (value, key) => {
        if (value === null || value === undefined) return "N/A";
        if (typeof value === 'number' && !Number.isInteger(value)) {
            if (key.includes('time') || key.includes('Time') || key.includes('Penalty')) {
                 return value.toFixed(3); // More precision for time/penalty
            }
            return value.toFixed(2); // Default float
        }
        return value;
    };

    return (
        <div className="leaderboard" style={containerStyle}>
            <h4>Leaderboard ({currentEventLabel})</h4>
            {loading && <p>Loading leaderboard...</p>}
            {error && <p style={{color: 'red'}}>Error: {error}</p>}
            {!loading && !error && leaderboardData.length === 0 && <p>No data available for this event yet.</p>}
            {!loading && !error && leaderboardData.length > 0 && (
                 <div style={{ maxHeight: '400px', overflowY: 'auto', border: '1px solid #eee' }}>
                     <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                         <thead>
                             <tr style={{ backgroundColor: '#393D47', position: 'sticky', top: 0 }}>
                                 {currentColumns.headers.map((header, i) => (
                                     <th key={`h-${i}`} style={{ border: '1px solid #ddd', padding: '8px', textAlign: 'center' }}>{header}</th>
                                 ))}
                             </tr>
                         </thead>
                         <tbody>
                             {leaderboardData.map((row, rowIndex) => {
                                 const isOurTeam = Number(row.car_number) === ourTeamNumber;
                                 return (
                                     <tr key={row.log_id || `r-${rowIndex}`} style={{ backgroundColor: isOurTeam ? '#8B0000' : (rowIndex % 2 ? '#393D47' : '#393D47') }}>
                                         {currentColumns.dataKeys.map((key, colIndex) => (
                                             <td key={`c-${colIndex}`} style={{ border: '1px solid #393D47', padding: '6px', textAlign: 'center' }}>
                                                 {formatValue(row[key], key)}
                                             </td>
                                         ))}
                                     </tr>
                                 );
                             })}
                         </tbody>
                     </table>
                 </div>
            )}
        </div>
    );
}

// --- WarRoom Layout Component ---
function WarRoom({ children }) {
  const warRoomStyle = {
    padding: '15px',
    display: 'grid', // Using grid for layout
    gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', // Responsive columns
    gap: '20px', // Spacing between components
    alignItems: 'start', // Align items to the top of their grid cell
  };
  return <div className="war-room-content" style={warRoomStyle}>{children}</div>;
}


// --- Main App Component ---
export default function App() {
  // Define event configurations
  // *** Use keys that match backend/scraper event types ***
  const events = [
    { label: "Endurance", key: "endurance" },
    { label: "Maneuverability", key: "maneuverability" }, // Corrected spelling
    { label: "Suspension", key: "suspension" },
    { label: "Acceleration", key: "acceleration" },
    { label: "Hill Climb", key: "hillclimb" }, // Changed from 'hill'
  ];

  // State Hooks
  const [selectedTab, setSelectedTab] = useState(0);
  const [searchCarNumber, setSearchCarNumber] = useState(OUR_TEAM_NUMBER);
  const [selectedEventKey, setSelectedEventKey] = useState(events[0].key);
  const [teamResults, setTeamResults] = useState(null);
  const [teamLoading, setTeamLoading] = useState(false);
  const [teamError, setTeamError] = useState(null);

  // --- Data Fetching ---
  const fetchTeamData = useCallback(async (carNum) => {
    const numericCarNum = Number(carNum);
    if (!numericCarNum || isNaN(numericCarNum) || numericCarNum <= 0) {
      setTeamResults(null); setTeamError(null);
      if (carNum !== null) { setTeamError("Please enter a valid positive car number."); }
      return;
    }
    console.log(`[App] Fetching data for car: ${numericCarNum}`);
    setTeamLoading(true); setTeamError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/team/${numericCarNum}/latest`);
      const data = await response.json();
      if (!response.ok) { throw new Error( data.error || data.details || `HTTP error ${response.status}`); }
      console.log("[App] Team data received:", data);
      setTeamResults(data);
    } catch (error) {
      console.error("[App] Error fetching team data:", error);
      setTeamError(error.message); setTeamResults(null);
    } finally { setTeamLoading(false); }
  }, []); // Dependency array is empty as API_BASE_URL is constant

  // --- Effects ---
  // Fetch initial data
  useEffect(() => { fetchTeamData(searchCarNumber); }, []); // Run only on mount

  // Polling for team data
  useEffect(() => {
    if (!searchCarNumber || isNaN(Number(searchCarNumber)) || Number(searchCarNumber) <= 0) return;
    const intervalId = setInterval(() => { fetchTeamData(searchCarNumber); }, POLLING_INTERVAL_MS);
    return () => { clearInterval(intervalId); };
  }, [searchCarNumber, fetchTeamData, POLLING_INTERVAL_MS]);

  // --- Handlers ---
  function handleSearch(carNumInput) {
    const carNum = carNumInput ? Number(carNumInput) : null;
    setSearchCarNumber(carNum);
    fetchTeamData(carNum);
  }

  function handleSelectEvent(eventKey) { setSelectedEventKey(eventKey); }

  // --- Create eventMap for Leaderboard ---
  const eventMap = events.reduce((acc, event) => {
    acc[event.key] = { label: event.label, backendKey: event.key };
    return acc;
  }, {});

  // --- Render ---
  return (
    <div className="app-window">
      <Navbar>
        <NavItem num={0} selected={selectedTab} setSelected={setSelectedTab}>
          &#9876; War Room
        </NavItem>
        {/* <NavItem num={1} selected={selectedTab} setSelected={setSelectedTab}> Calculations </NavItem> */}
      </Navbar>

      {selectedTab === 0 && (
        <WarRoom>
          {/* Span components across grid columns if needed, using inline styles or CSS classes */}
          <div style={{ gridColumn: 'span 2' }}> {/* Example: Make EventSelector span 2 columns */}
              <EventSelector
                events={events}
                selectedEventKey={selectedEventKey}
                onSelectEvent={handleSelectEvent}
              />
          </div>

          <CarInput
             onSearch={handleSearch}
             initialValue={searchCarNumber}
          />

          <SelectedTeamStats
            stats={teamResults} // Pass the results object directly
            selectedEventKey={selectedEventKey} // Pass the selected event key
            isLoading={teamLoading}
            error={teamError}
            searchedCarNumber={searchCarNumber}
            ourTeamNumber={OUR_TEAM_NUMBER}
          />

          <BroadStats /* Needs props */ />

          {/* Make Leaderboard span 2 columns */}
          <div style={{ gridColumn: 'span 2' }}>
              <Leaderboard
                apiBaseUrl={API_BASE_URL}
                pollInterval={POLLING_INTERVAL_MS}
                ourTeamNumber={OUR_TEAM_NUMBER}
                selectedEventKey={selectedEventKey} // Controlled by App
                eventMap={eventMap} // Pass map for labels/backend keys
              />
          </div>
        </WarRoom>
      )}
      {/* {selectedTab === 1 && <div>Calculations Tab Content</div>} */}
    </div>
  );
}

// Note: If you use Create React App, you might also need a basic index.js and potentially index.css
// src/index.js typically looks like:
/*
import React from 'react';
import ReactDOM from 'react-dom/client';
// import './index.css'; // Optional CSS
import App from './App';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
*/

