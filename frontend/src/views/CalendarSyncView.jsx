import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getMyBookings, getMySlots } from "../api/sessionApi";
import { downloadAllSessions, downloadOneSession } from "../api/calendarApi";
import StatusBadge from "../components/StatusBadge";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

const pad = (n) => String(n).padStart(2, "0");
const dayKey = (year, month, day) => `${year}-${pad(month + 1)}-${pad(day)}`;
const clock = (date) => date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function timeRange(slot) {
  const start = new Date(slot.starts_at);
  const end = new Date(start.getTime() + slot.duration_minutes * 60000);
  return `${clock(start)} - ${clock(end)}`;
}

function statusOf(event, role) {
  if (event.cancelled) return "cancelled";
  if (event.slot.status === "completed") return "completed";
  return role === "student" ? "booked" : event.slot.status;
}

// F6: a month calendar of the user's sessions, plus a button to export them to Google/Outlook.
export default function CalendarSyncView() {
  const { token, user } = useAuth();
  const [now] = useState(() => new Date());
  const todayKey = dayKey(now.getFullYear(), now.getMonth(), now.getDate());
  const [view, setView] = useState({ year: now.getFullYear(), month: now.getMonth() });
  const [selected, setSelected] = useState(todayKey);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (user.role === "admin") return;
    const request = user.role === "tutor" ? getMySlots(token) : getMyBookings(token);
    request
      .then((rows) => {
        setEvents(
          user.role === "tutor"
            ? rows.map((slot) => ({ slot, cancelled: slot.status === "cancelled" }))
            : rows.map((booking) => ({
                slot: booking.slot,
                cancelled: booking.status === "cancelled" || booking.slot.status === "cancelled",
              }))
        );
      })
      .catch((err) => setError(err.message));
  }, [token, user.role]);

  async function handleDownload(download) {
    setError("");
    setMessage("");
    try {
      await download();
      setMessage("Downloaded. Open the file to add the sessions to your calendar app.");
    } catch (err) {
      setError(err.message);
    }
  }

  function moveMonth(step) {
    const date = new Date(view.year, view.month + step, 1);
    setView({ year: date.getFullYear(), month: date.getMonth() });
  }

  function goToToday() {
    setView({ year: now.getFullYear(), month: now.getMonth() });
    setSelected(todayKey);
  }

  if (user.role === "admin") {
    return (
      <div className="page">
        <p className="muted">This page is for students and tutors.</p>
      </div>
    );
  }

  // sessions grouped by day, using the date part of the stored time ("2026-12-12")
  const byDay = {};
  for (const event of events) {
    const key = event.slot.starts_at.slice(0, 10);
    (byDay[key] ??= []).push(event);
  }
  for (const list of Object.values(byDay)) {
    list.sort((a, b) => a.slot.starts_at.localeCompare(b.slot.starts_at));
  }

  const firstWeekday = new Date(view.year, view.month, 1).getDay();
  const daysInMonth = new Date(view.year, view.month + 1, 0).getDate();
  const cells = [
    ...Array(firstWeekday).fill(null),
    ...Array.from({ length: daysInMonth }, (_, i) => i + 1),
  ];
  const selectedEvents = byDay[selected] ?? [];

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>My calendar</h1>
      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}

      <div className="panel">
        <div className="actions" style={{ alignItems: "center" }}>
          <button type="button" className="small secondary" onClick={() => moveMonth(-1)}>
            &lsaquo; Previous
          </button>
          <h2 style={{ margin: 0, flex: 1, textAlign: "center" }}>
            {MONTHS[view.month]} {view.year}
          </h2>
          <button type="button" className="small secondary" onClick={goToToday}>
            Today
          </button>
          <button type="button" className="small secondary" onClick={() => moveMonth(1)}>
            Next &rsaquo;
          </button>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(7, 1fr)",
            gap: 4,
            minWidth: 560,
            marginTop: 12,
          }}
        >
          {WEEKDAYS.map((name) => (
            <div key={name} className="muted" style={{ textAlign: "center", fontSize: 13 }}>
              {name}
            </div>
          ))}

          {cells.map((day, index) => {
            if (day === null) return <div key={`blank-${index}`} />;
            const key = dayKey(view.year, view.month, day);
            const dayEvents = byDay[key] ?? [];
            return (
              <div
                key={key}
                onClick={() => setSelected(key)}
                style={{
                  minHeight: 84,
                  padding: 6,
                  borderRadius: 8,
                  cursor: "pointer",
                  overflow: "hidden",
                  border: key === selected ? "2px solid #2563eb" : "1px solid rgba(128,128,128,0.35)",
                  background: key === todayKey ? "rgba(37, 99, 235, 0.08)" : "transparent",
                }}
              >
                <strong>{day}</strong>
                {dayEvents.slice(0, 2).map((event) => (
                  <div
                    key={event.slot.slot_id}
                    style={{
                      marginTop: 3,
                      padding: "1px 4px",
                      borderRadius: 4,
                      fontSize: 12,
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      background: event.cancelled ? "rgba(128,128,128,0.2)" : "rgba(37, 99, 235, 0.18)",
                      textDecoration: event.cancelled ? "line-through" : "none",
                    }}
                  >
                    {clock(new Date(event.slot.starts_at))} {event.slot.course_code}
                  </div>
                ))}
                {dayEvents.length > 2 && (
                  <div className="muted" style={{ fontSize: 12 }}>
                    +{dayEvents.length - 2} more
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <div className="panel">
        <h2>
          {new Date(`${selected}T00:00:00`).toLocaleDateString([], {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric",
          })}
        </h2>
        {selectedEvents.length === 0 ? (
          <p className="muted">Nothing scheduled on this day.</p>
        ) : (
          selectedEvents.map((event) => (
            <div className="result" key={event.slot.slot_id}>
              <div>
                <p>
                  <strong>{event.slot.course_code}</strong> &middot; {timeRange(event.slot)}{" "}
                  <StatusBadge status={statusOf(event, user.role)} />
                </p>
                <p className="muted">
                  {event.slot.duration_minutes} minutes
                  {user.role === "student" && <> &middot; tutor {event.slot.tutor_name}</>}
                </p>
              </div>
              {!event.cancelled && (
                <div className="actions">
                  <button
                    type="button"
                    className="small secondary"
                    onClick={() => handleDownload(() => downloadOneSession(token, event.slot.slot_id))}
                  >
                    Add to my calendar app
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      <div className="panel">
        <h2>Use Google Calendar or Outlook</h2>
        <p className="muted">
          Download a calendar file (.ics) with all your upcoming sessions, then open it in your
          calendar app (e.g. Outlook).
        </p>
        <button type="button" onClick={() => handleDownload(() => downloadAllSessions(token))}>
          Download all upcoming sessions (.ics)
        </button>
      </div>
    </div>
  );
}