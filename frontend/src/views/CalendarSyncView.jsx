import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getMyBookings, getMySlots } from "../api/sessionApi";
import { downloadAllSessions, downloadOneSession } from "../api/calendarApi";
import StatusBadge from "../components/StatusBadge";
import { formatTime } from "../utils";

export default function CalendarSyncView() {
  const { token, user } = useAuth();
  const [sessions, setSessions] = useState([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (user.role === "admin") return;
    const request = user.role === "tutor" ? getMySlots(token) : getMyBookings(token);
    request
      .then((rows) => {
        // a student's list is bookings (the session is inside), a tutor's list is sessions
        const slots =
          user.role === "tutor"
            ? rows.filter((slot) => slot.status !== "cancelled")
            : rows.filter((booking) => booking.status === "booked").map((booking) => booking.slot);
        setSessions(slots.filter((slot) => new Date(slot.starts_at) > new Date()));
      })
      .catch((err) => setError(err.message));
  }, [token, user.role]);

  async function handleDownload(download) {
    setError("");
    setMessage("");
    try {
      await download();
      setMessage("Downloaded. Open the file to add the session to your calendar.");
    } catch (err) {
      setError(err.message);
    }
  }

  if (user.role === "admin") {
    return (
      <div className="page">
        <p className="muted">This page is for students and tutors.</p>
      </div>
    );
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Add to my calendar</h1>
      <p className="muted">
        Download a calendar file and open it. Google Calendar, Apple Calendar and Outlook can all
        import it. Times are in Dhaka time.
      </p>
      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}

      <div className="panel">
        <h2>Upcoming sessions</h2>
        {sessions.length === 0 ? (
          <p className="muted">You have no upcoming sessions.</p>
        ) : (
          <>
            <button onClick={() => handleDownload(() => downloadAllSessions(token))}>
              Download all upcoming sessions
            </button>
            {sessions.map((slot) => (
              <div className="result" key={slot.slot_id}>
                <div>
                  <p>
                    <strong>{slot.course_code}</strong> &middot; {formatTime(slot.starts_at)}{" "}
                    <StatusBadge status={slot.status} />
                  </p>
                  <p className="muted">
                    {slot.duration_minutes} minutes &middot; tutor {slot.tutor_name}
                  </p>
                </div>
                <div className="actions">
                  <button
                    className="small"
                    onClick={() => handleDownload(() => downloadOneSession(token, slot.slot_id))}
                  >
                    Add to calendar
                  </button>
                </div>
              </div>
            ))}
          </>
        )}
      </div>
    </div>
  );
}