import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { fetchSentimentDashboard, triggerReviewReanalysis } from "../api/nlp";

// the badge colours already in index.css: green, yellow, red
const BADGE_CLASS = { positive: "approved", neutral: "pending", negative: "rejected" };

// F14: review sentiment for admins. Every review is scored for helpfulness and clarity.
export default function SentimentDashboardView() {
  const { token, user } = useAuth();
  const [data, setData] = useState(null);
  const [tutorOptions, setTutorOptions] = useState([]);
  const [tutorId, setTutorId] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (user.role !== "admin") return;
    fetchSentimentDashboard(token, tutorId)
      .then((result) => {
        setData(result);
        setError("");
        // keep the full tutor list, so the drop-down still shows every tutor after filtering
        if (tutorId === "") setTutorOptions(result.tutors);
      })
      .catch((err) => setError(err.message));
  }, [token, user.role, tutorId, refresh]);

  async function handleReanalyze() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await triggerReviewReanalysis(token);
      setNotice(`Re-analyzed ${result.analyzed_count} review(s).`);
      setRefresh((n) => n + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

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
      <h1>Review sentiment</h1>
      <p className="muted">
        Each student review is scored from its rating and comment. Helpfulness and clarity are out
        of 5. The sentiment score goes from -1 (negative) to +1 (positive).
      </p>
      {error && <p className="error">{error}</p>}
      {notice && <p className="success">{notice}</p>}

      <div className="panel">
        <div className="filters">
          <label>
            Tutor
            <select value={tutorId} onChange={(e) => setTutorId(e.target.value)}>
              <option value="">All tutors</option>
              {tutorOptions.map((tutor) => (
                <option key={tutor.tutor_id} value={tutor.tutor_id}>
                  {tutor.tutor_name} ({tutor.review_count})
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="actions">
          <button type="button" onClick={handleReanalyze} disabled={busy}>
            {busy ? "Analyzing..." : "Re-run analysis"}
          </button>
        </div>
      </div>

      {data === null && !error && <p className="muted">Loading...</p>}

      {data && (
        <>
          <div className="panel totals">
            <div>
              <strong>{data.total_analyzed}</strong>
              <span className="muted">reviews analyzed</span>
            </div>
            <div>
              <strong>{data.avg_helpfulness} / 5</strong>
              <span className="muted">average helpfulness</span>
            </div>
            <div>
              <strong>{data.avg_clarity} / 5</strong>
              <span className="muted">average clarity</span>
            </div>
            <div>
              <strong>
                {data.positive_count} / {data.neutral_count} / {data.negative_count}
              </strong>
              <span className="muted">positive / neutral / negative</span>
            </div>
          </div>

          <div className="panel">
            <h2>Tutors</h2>
            {data.tutors.length === 0 ? (
              <p className="muted">No reviews yet. They appear here once students review sessions.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Tutor</th>
                    <th>Reviews</th>
                    <th>Helpfulness</th>
                    <th>Clarity</th>
                    <th>Sentiment</th>
                    <th>Pos / Neu / Neg</th>
                  </tr>
                </thead>
                <tbody>
                  {data.tutors.map((tutor) => (
                    <tr key={tutor.tutor_id}>
                      <td>{tutor.tutor_name}</td>
                      <td>{tutor.review_count}</td>
                      <td>{tutor.avg_helpfulness} / 5</td>
                      <td>{tutor.avg_clarity} / 5</td>
                      <td>{tutor.avg_overall_score}</td>
                      <td>
                        {tutor.positive_count} / {tutor.neutral_count} / {tutor.negative_count}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="panel">
            <h2>Analyzed reviews</h2>
            {data.reviews.length === 0 ? (
              <p className="muted">Nothing to show yet.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Course</th>
                    <th>Tutor</th>
                    <th>Student</th>
                    <th>Rating</th>
                    <th>Sentiment</th>
                    <th>Helpfulness</th>
                    <th>Clarity</th>
                    <th>Comment</th>
                  </tr>
                </thead>
                <tbody>
                  {data.reviews.map((review) => (
                    <tr key={review.review_id}>
                      <td>{review.course_code}</td>
                      <td>{review.tutor_name}</td>
                      <td>{review.student_name}</td>
                      <td>{review.rating} / 5</td>
                      <td>
                        <span className={`badge ${BADGE_CLASS[review.sentiment_label]}`}>
                          {review.sentiment_label}
                        </span>{" "}
                        {review.overall_score}
                      </td>
                      <td>{review.helpfulness_score}</td>
                      <td>{review.clarity_score}</td>
                      <td>{review.comment || <span className="muted">No comment</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}
    </div>
  );
}