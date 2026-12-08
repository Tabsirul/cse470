import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { useAuth } from "../context/AuthContext";
import { getStudySpots } from "../api/studySpotApi";

const FILTERS = [
  { value: "", label: "All" },
  { value: "study_zone", label: "Study zones" },
  { value: "library_room", label: "Library rooms" },
  { value: "coffee_shop", label: "Coffee shops" },
];
const COLORS = { study_zone: "#2563eb", library_room: "#7c3aed", coffee_shop: "#b45309" };
const NAMES = { study_zone: "Study zone", library_room: "Library room", coffee_shop: "Coffee shop" };

// moves the map to the chosen place
function FlyToSelected({ spot }) {
  const map = useMap();
  useEffect(() => {
    if (spot) map.flyTo([spot.latitude, spot.longitude], 18);
  }, [map, spot]);
  return null;
}

// The spots and room numbers are sample data.
export default function CampusMapView() {
  const { token, user } = useAuth();
  const [spots, setSpots] = useState(null);
  const [kind, setKind] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user.role === "admin") return;
    getStudySpots(token)
      .then(setSpots)
      .catch((err) => setError(err.message));
  }, [token, user.role]);

  if (user.role === "admin") {
    return (
      <div className="page">
        <p className="muted">This page is for students and tutors.</p>
      </div>
    );
  }

  const shown = (spots ?? []).filter((spot) => !kind || spot.kind === kind);
  const selected = shown.find((spot) => spot.id === selectedId);
  const center =
    spots && spots.length > 0
      ? [
          spots.reduce((sum, spot) => sum + spot.latitude, 0) / spots.length,
          spots.reduce((sum, spot) => sum + spot.longitude, 0) / spots.length,
        ]
      : null;

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Campus study spots</h1>
      <p className="muted">
        Study zones, library rooms and coffee shops. The places and room numbers are sample data.
        The map needs an internet connection.
      </p>
      {error && <p className="error">{error}</p>}

      <div className="panel">
        <div className="filters">
          <div className="chips">
            {FILTERS.map((filter) => (
              <button
                type="button"
                key={filter.value}
                className={kind === filter.value ? "chip active" : "chip"}
                onClick={() => setKind(filter.value)}
              >
                {filter.label}
              </button>
            ))}
          </div>
        </div>

        {center && (
          <MapContainer
            center={center}
            zoom={17}
            // "isolate" keeps the map's layers from covering the page header when you scroll
            style={{ height: 380, width: "100%", borderRadius: 12, isolation: "isolate" }}
          >
            <TileLayer
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            />
            <FlyToSelected spot={selected} />
            {shown.map((spot, index) => (
              <CircleMarker
                key={spot.id}
                center={[spot.latitude, spot.longitude]}
                radius={spot.id === selectedId ? 16 : 12}
                pathOptions={{ color: "#ffffff", weight: 2, fillColor: COLORS[spot.kind], fillOpacity: 1 }}
                eventHandlers={{ click: () => setSelectedId(spot.id) }}
              >
                <Tooltip direction="top">
                  #{index + 1} {spot.name}
                </Tooltip>
              </CircleMarker>
            ))}
          </MapContainer>
        )}

        <p className="muted" style={{ marginTop: 12 }}>
          {Object.keys(COLORS).map((key) => (
            <span key={key} style={{ marginRight: 16 }}>
              <span style={{ color: COLORS[key] }}>&#9679;</span> {NAMES[key]}
            </span>
          ))}
        </p>
        {selected && (
          <p>
            Selected: <strong>{selected.name}</strong>
          </p>
        )}
      </div>

      <div className="panel">
        <h2>Places</h2>
        {spots === null && !error && <p className="muted">Loading...</p>}
        {spots !== null && shown.length === 0 && (
          <p className="muted">No places to show. Run the seed script to add the sample places.</p>
        )}
        {shown.map((spot, index) => (
          <div
            className="result"
            key={spot.id}
            style={{
              paddingLeft: 12,
              borderLeft: `4px solid ${spot.id === selectedId ? COLORS[spot.kind] : "transparent"}`,
            }}
          >
            <div>
              <p>
                <span className="rank">#{index + 1}</span> <strong>{spot.name}</strong>{" "}
                <span className="muted">{NAMES[spot.kind]}</span>
              </p>
              <p>{spot.description}</p>
              <p className="muted">
                Open {spot.opening_hours}
                {spot.kind === "library_room" && (
                  <>
                    {" "}
                    &middot;{" "}
                    <span className={`badge ${spot.rooms_free > 0 ? "approved" : "rejected"}`}>
                      {spot.availability}
                    </span>
                  </>
                )}
              </p>
            </div>
            <div className="actions">
              <button type="button" className="small secondary" onClick={() => setSelectedId(spot.id)}>
                Show on map
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}