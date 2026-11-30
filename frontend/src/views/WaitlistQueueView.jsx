import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getMySlots } from "../api/sessionApi";
import { getMyWaitlist, getSlotWaitlist, leaveWaitlist } from "../api/waitlistApi";
import StatusBadge from "../components/StatusBadge";
import { formatTime } from "../utils";

export default function WaitlistQueueView() {
  const { token, user } = useAuth();
  const [entries, setEntries] = useState([]);
  const [tutorSlots, setTutorSlots] = useState([]);
  const [selectedSlotId, setSelectedSlotId] = useState(null);
  const [slotQueue, setSlotQueue] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadStudentWaitlist = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getMyWaitlist(token);
      setEntries(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [token]);

  const loadTutorSlots = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getMySlots(token);
      setTutorSlots(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (!token || !user) return;
    if (user.role === "student") {
      loadStudentWaitlist();
    } else if (user.role === "tutor") {
      loadTutorSlots();
    }
  }, [token, user, loadStudentWaitlist, loadTutorSlots]);

  async function handleLeave(entryId) {
    setError("");
    setMessage("");
    try {
      await leaveWaitlist(token, entryId);
      setMessage("You have left the waitlist.");
      await loadStudentWaitlist();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleInspectSlot(slotId) {
    setSelectedSlotId(slotId);
    setError("");
    try {
      const data = await getSlotWaitlist(token, slotId);
      setSlotQueue(data);
    } catch (err) {
      setError(err.message);
    }
  }

  if (user.role === "student") {
    const activeEntries = entries.filter((e) => e.status === "waiting");
    const pastEntries = entries.filter((e) => e.status !== "waiting");

    return (
      <div className="page">
        <p>
          <Link to="/dashboard">&larr; Back to dashboard</Link>
        </p>
        <h1>My Waitlist Queue</h1>
        <p className="meta">
          When a seat opens up in a full session, the first student in line is promoted automatically.
        </p>
        {error && <p className="error">{error}</p>}
        {message && <p className="success">{message}</p>}

        <div className="panel">
          <h2>Active Waitlist Positions ({activeEntries.length})</h2>
          {loading ? (
            <p className="muted">Loading waitlist...</p>
          ) : activeEntries.length === 0 ? (
            <p className="muted">
              You are not currently on any waitlist. Visit{" "}
              <Link to="/sessions">Book a session</Link> to join a full session&apos;s waitlist.
            </p>
          ) : (
            activeEntries.map((entry) => (
              <div className="result" key={entry.entry_id}>
                <div>
                  <p>
                    <strong>{entry.slot.course_code}</strong> with {entry.slot.tutor_name}{" "}
                    <StatusBadge status={entry.status} />
                  </p>
                  <p className="muted">
                    {formatTime(entry.slot.starts_at)} &middot; {entry.slot.duration_minutes} minutes
                    &middot; {entry.slot.price} taka
                  </p>
                  <p>
                    <strong>Queue Position:</strong> #{entry.position} of {entry.queue_size}
                  </p>
                </div>
                <div className="actions">
                  <button
                    className="small danger"
                    onClick={() => handleLeave(entry.entry_id)}
                  >
                    Leave waitlist
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        <div className="panel">
          <h2>Waitlist History ({pastEntries.length})</h2>
          {pastEntries.length === 0 ? (
            <p className="muted">No past waitlist entries yet.</p>
          ) : (
            pastEntries.map((entry) => (
              <div className="result" key={entry.entry_id}>
                <div>
                  <p>
                    <strong>{entry.slot.course_code}</strong> with {entry.slot.tutor_name}{" "}
                    <StatusBadge status={entry.status} />
                  </p>
                  <p className="muted">
                    {formatTime(entry.slot.starts_at)} &middot; {entry.slot.duration_minutes} minutes
                    &middot; {entry.slot.price} taka
                  </p>
                  {entry.status === "promoted" && (
                    <p className="muted">
                      Promoted on {formatTime(entry.promoted_at)} — check{" "}
                      <Link to="/sessions">My bookings</Link> to complete payment.
                    </p>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    );
  }

  if (user.role === "tutor") {
    return (
      <div className="page">
        <p>
          <Link to="/dashboard">&larr; Back to dashboard</Link>
        </p>
        <h1>Session Waitlist Queues</h1>
        <p className="meta">
          Select one of your sessions to inspect students waiting for an open seat.
        </p>
        {error && <p className="error">{error}</p>}

        <div className="panel">
          <h2>My Sessions</h2>
          {loading ? (
            <p className="muted">Loading sessions...</p>
          ) : tutorSlots.length === 0 ? (
            <p className="muted">You have not created any session slots yet.</p>
          ) : (
            tutorSlots.map((slot) => (
              <div className="result" key={slot.slot_id}>
                <div>
                  <p>
                    <strong>{slot.course_code}</strong> <StatusBadge status={slot.status} />
                  </p>
                  <p className="muted">
                    {formatTime(slot.starts_at)} &middot; {slot.duration_minutes} minutes &middot;{" "}
                    {slot.booked_count}/{slot.capacity} booked
                  </p>
                </div>
                <div className="actions">
                  <button
                    className={selectedSlotId === slot.slot_id ? "small" : "small secondary"}
                    onClick={() => handleInspectSlot(slot.slot_id)}
                  >
                    View waitlist
                  </button>
                </div>
              </div>
            ))
          )}
        </div>

        {slotQueue && (
          <div className="panel">
            <h2>
              Waitlist for {slotQueue.course_code} ({formatTime(slotQueue.starts_at)})
            </h2>
            <p className="muted">
              Seats: {slotQueue.booked_count}/{slotQueue.capacity} &middot; Waiting:{" "}
              {slotQueue.queue_size}
            </p>
            {slotQueue.entries.length === 0 ? (
              <p className="muted">No students are currently waiting for this session.</p>
            ) : (
              slotQueue.entries.map((item) => (
                <div className="result" key={item.entry_id}>
                  <div>
                    <p>
                      <strong>#{item.position}</strong> {item.student_name} ({item.student_email})
                    </p>
                    <p className="muted">Joined {formatTime(item.created_at)}</p>
                  </div>
                  <StatusBadge status={item.status} />
                </div>
              ))
            )}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Waitlist Queue</h1>
      <p className="muted">This view is for students and tutors.</p>
    </div>
  );
}