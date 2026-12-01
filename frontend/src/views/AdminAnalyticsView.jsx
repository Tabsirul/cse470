import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getAnalytics } from "../api/analyticsApi";

// F19: learning trend analytics for admins. Worked out fresh every time the page opens.
export default function AdminAnalyticsView() {
  const { token, user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user.role !== "admin") return;
    getAnalytics(token)
      .then(setData)
      .catch((err) => setError(err.message));
  }, [token, user.role]);

  if (user.role !== "admin") {
    return (
      <div className="page">
        <p className="muted">This page is for admins.</p>
      </div>
    );
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Learning trend analytics</h1>
      <p className="muted">
        Based on all active bookings (cancelled ones are left out). Updated every time this page
        opens.
      </p>
      {error && <p className="error">{error}</p>}
      {data && (
        <>
          <div className="panel totals">
            <div>
              <strong>{data.totals.bookings}</strong>
              <span className="muted">bookings</span>
            </div>
            <div>
              <strong>{data.totals.completed_sessions}</strong>
              <span className="muted">completed sessions</span>
            </div>
            <div>
              <strong>{data.totals.money_paid} taka</strong>
              <span className="muted">paid by students</span>
            </div>
            <div>
              <strong>{data.totals.paid_to_tutors} taka</strong>
              <span className="muted">paid out to tutors</span>
            </div>
          </div>

          <BarChart
            title="Subject demand"
            note="Bookings per course, most booked first."
            rows={data.subject_demand}
          />
          <BarChart
            title="Peak study hours"
            note="Bookings by the hour the session starts, busiest first."
            rows={data.peak_hours}
          />
          <BarChart
            title="Bookings per month"
            note="How bookings change over time, oldest month first."
            rows={data.monthly_trend}
          />
          <EarningsChart rows={data.tutor_earnings} />
        </>
      )}
    </div>
  );
}

// a simple horizontal bar chart; the longest bar is the biggest number
function BarChart({ title, note, rows }) {
  const biggest = Math.max(1, ...rows.map((row) => row.count));

  return (
    <div className="panel">
      <h2>{title}</h2>
      <p className="muted">{note}</p>
      {rows.length === 0 ? (
        <p className="muted">No bookings yet.</p>
      ) : (
        <div className="bars">
          {rows.map((row) => (
            <div className="bar-row" key={row.label}>
              <span style={{ minWidth: "120px" }}>{row.label}</span>
              <div className="bar">
                <div className="bar-fill" style={{ width: `${(row.count / biggest) * 100}%` }} />
              </div>
              <span className="muted">
                {row.count} {row.count === 1 ? "booking" : "bookings"}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function EarningsChart({ rows }) {
  const biggest = Math.max(1, ...rows.map((row) => row.total));

  return (
    <div className="panel">
      <h2>Tutor earnings</h2>
      <p className="muted">
        Money each tutor has been paid, plus money still held until their sessions are done.
        Highest first.
      </p>
      {rows.length === 0 ? (
        <p className="muted">No payments yet.</p>
      ) : (
        <>
          <div className="bars">
            {rows.map((row) => (
              <div className="bar-row" key={row.tutor_id}>
                <span style={{ minWidth: "120px" }}>{row.tutor_name}</span>
                <div className="bar">
                  <div className="bar-fill" style={{ width: `${(row.total / biggest) * 100}%` }} />
                </div>
                <span className="muted">{row.total} taka</span>
              </div>
            ))}
          </div>
          <table>
            <thead>
              <tr>
                <th>Tutor</th>
                <th>Paid to tutor</th>
                <th>Still held</th>
                <th>Total</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.tutor_id}>
                  <td>{row.tutor_name}</td>
                  <td>{row.released} taka</td>
                  <td>{row.pending} taka</td>
                  <td>{row.total} taka</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
