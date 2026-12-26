import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { checkIn, getAttendance, openCheckIn } from "../api/attendanceApi";
import QRScanner from "../components/QRScanner";
import { formatTime } from "../utils";

const REFRESH_MS = 5000; // so new check-ins appear by themselves

// the QR holds a link ending in ?code=..., a typed value is just the code
function codeFrom(text) {
  try {
    return new URL(text).searchParams.get("code") ?? text;
  } catch {
    return text;
  }
}

// F11: QR attendance for tutors and students.
export default function QRCheckInView() {
  const { token, user } = useAuth();
  const [params] = useSearchParams();
  const [data, setData] = useState(null);
  const [qr, setQr] = useState(null); // { slot_id, code, image }
  const [code, setCode] = useState(params.get("code") ?? "");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const allowed = user.role === "student" || user.role === "tutor";

  const load = useCallback(
    () =>
      getAttendance(token)
        .then(setData)
        .catch((err) => setError(err.message)),
    [token]
  );

  useEffect(() => {
    if (!allowed) return;
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, [allowed, load]);

  async function showQR(slotId) {
    setError("");
    try {
      const result = await openCheckIn(token, slotId);
      setQr({ slot_id: slotId, ...result });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitCode(value) {
    setError("");
    setMessage("");
    try {
      const session = await checkIn(token, codeFrom(value));
      setMessage(`You are checked in for ${session.course_code} with ${session.tutor_name}.`);
      setCode("");
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  if (!allowed) {
    return (
      <div className="page">
        <p className="muted">Attendance is for students and tutors.</p>
      </div>
    );
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Attendance</h1>
      <p className="muted">
        {user.role === "tutor"
          ? "Show the QR code to your students at the session. Showing it checks you in."
          : "Scan the QR code your tutor shows at the session."}{" "}
        Check-in is open from 15 minutes before the start until the session ends.
      </p>
      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}

      {user.role === "student" && (
        <div className="panel">
          <h2>Check in</h2>
          <QRScanner onResult={submitCode} />
          <form
            onSubmit={(event) => {
              event.preventDefault();
              submitCode(code);
            }}
          >
            <label>
              Or type the code shown under the QR
              <input value={code} onChange={(event) => setCode(event.target.value)} required />
            </label>
            <button type="submit">Check in</button>
          </form>
        </div>
      )}

      {data && (
        <>
          <p>
            <strong>Verified contact hours: {data.verified_hours}</strong> (
            {data.verified_sessions} verified{" "}
            {data.verified_sessions === 1 ? "session" : "sessions"})
          </p>
          <div className="panel">
            <h2>My sessions</h2>
            {data.sessions.length === 0 && <p className="muted">No sessions yet.</p>}
            {data.sessions.map((s) => (
              <div key={s.slot_id} className="result">
                <div>
                  <strong>
                    {s.course_code} with {s.tutor_name}
                  </strong>
                  <p className="muted">
                    {formatTime(s.starts_at)} &middot; {s.duration_minutes} minutes
                  </p>
                  <p>
                    Tutor:{" "}
                    {s.tutor_checked_in_at
                      ? `checked in ${formatTime(s.tutor_checked_in_at)}`
                      : "not checked in"}
                  </p>
                  {user.role === "student" && (
                    <p>
                      You:{" "}
                      {s.my_checked_in_at
                        ? `checked in ${formatTime(s.my_checked_in_at)}`
                        : "not checked in"}
                    </p>
                  )}
                  {s.students.map((student, index) => (
                    <p key={index}>
                      {student.name}:{" "}
                      {student.checked_in_at
                        ? `checked in ${formatTime(student.checked_in_at)}`
                        : "not checked in"}
                    </p>
                  ))}
                  {s.verified && <p className="success">Contact hours verified</p>}
                  {!s.verified && s.window === "early" && <p className="muted">Not open yet</p>}
                  {!s.verified && s.window === "closed" && <p className="muted">Not verified</p>}
                  {user.role === "tutor" && s.window === "open" && (
                    <button type="button" onClick={() => showQR(s.slot_id)}>
                      Show QR code
                    </button>
                  )}
                  {qr?.slot_id === s.slot_id && s.window === "open" && (
                    <div>
                      <img
                        src={qr.image}
                        alt="Check-in QR code"
                        style={{ width: "260px", maxWidth: "100%" }}
                      />
                      <p>
                        Code: <strong>{qr.code}</strong>
                      </p>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
