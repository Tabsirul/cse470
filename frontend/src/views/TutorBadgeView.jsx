import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getLeaderboard, getMyBadge, getTutorBadges } from "../api/badgeApi";

const TIER_COLORS = {
  gold: { background: "#fef3c7", color: "#92400e" },
  silver: { background: "#e5e7eb", color: "#374151" },
  bronze: { background: "#fde4cf", color: "#9a3412" },
};

// F15: tutor badges, one per verified course. Tutors see their own badges, admins the
// leaderboard, students the badges of tutors. Badges are worked out fresh every time.
export default function TutorBadgeView() {
  const { user } = useAuth();

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      {user.role === "tutor" && <MyBadges />}
      {user.role === "admin" && <Leaderboard />}
      {user.role === "student" && <TutorBadges />}
    </div>
  );
}

const TIER_MEDALS = { gold: "🥇", silver: "🥈", bronze: "🥉" };

function BadgePill({ badge, earned = true }) {
  if (!badge) return <span className="badge">No badge yet</span>;
  return (
    <span className="badge" style={TIER_COLORS[badge.tier]}>
      {earned && <span className="medal" aria-hidden="true">{TIER_MEDALS[badge.tier]} </span>}
      {badge.label}
    </span>
  );
}

function showRating(rating, count) {
  if (rating === null) return "No reviews yet";
  return `${rating} ★ (${count} ${count === 1 ? "review" : "reviews"})`;
}

function useLoad(load) {
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    load(token)
      .then(setData)
      .catch((err) => setError(err.message));
  }, [token, load]);

  return { data, error };
}

// a drop-down to show one course only; "" means all courses
function CourseFilter({ rows, value, onChange }) {
  const codes = [...new Set(rows.map((row) => row.course_code))].sort();
  return (
    <p>
      <label>
        Course:{" "}
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">All courses</option>
          {codes.map((code) => (
            <option key={code} value={code}>
              {code}
            </option>
          ))}
        </select>
      </label>
    </p>
  );
}

function MyBadges() {
  const { data, error } = useLoad(getMyBadge);

  return (
    <>
      <h1>My badges</h1>
      <p className="muted">You earn a separate badge in each course you are verified for.</p>
      {error && <p className="error">{error}</p>}
      {data && data.courses.length === 0 && (
        <div className="panel">
          <p className="muted">
            You have no verified courses yet. Once an admin approves a course, its badge will
            show here.
          </p>
        </div>
      )}
      {data && data.courses.map((course) => <CourseBadge key={course.course_code} course={course} />)}
    </>
  );
}

function CourseBadge({ course }) {
  return (
    <div className="panel">
      <h2>
        {course.course_code}: <BadgePill badge={course.badge} />
      </h2>
      <table>
        <tbody>
          <tr>
            <th>Your grade point</th>
            <td>
              {course.points.toFixed(2)} ({course.grade})
            </td>
          </tr>
          <tr>
            <th>Average rating</th>
            <td>{showRating(course.rating, course.review_count)}</td>
          </tr>
          <tr>
            <th>Completed sessions</th>
            <td>{course.completed_sessions}</td>
          </tr>
        </tbody>
      </table>

      {course.next_badge ? (
        <>
          <h3>
            Next badge in {course.course_code}: <BadgePill badge={course.next_badge} earned={false} />
          </h3>
          <p className="muted">You need every item below.</p>
          {course.next_requirements.map((item) => (
            <div className="result" key={item.label}>
              <div>
                <p>
                  <strong>
                    {item.met ? "✓" : "✗"} {item.label}
                  </strong>
                </p>
                <p className="muted">
                  You have: {item.current} &middot; needed: {item.needed}
                </p>
              </div>
              <span className={`badge ${item.met ? "approved" : "pending"}`}>
                {item.met ? "done" : "not yet"}
              </span>
            </div>
          ))}
        </>
      ) : (
        <p className="muted">
          You have the highest badge in {course.course_code}. Keep your rating up to stay Gold.
        </p>
      )}
    </div>
  );
}

function Leaderboard() {
  const { data, error } = useLoad(getLeaderboard);
  const [course, setCourse] = useState("");
  const shown = data ? data.filter((row) => !course || row.course_code === course) : [];

  return (
    <>
      <h1>Tutor leaderboard</h1>
      <p className="muted">
        One row per tutor per verified course. Ranked by badge, then average rating, then
        completed sessions. Updated every time this page opens.
      </p>
      {error && <p className="error">{error}</p>}
      {data && (
        <div className="panel">
          {data.length === 0 ? (
            <p className="muted">There are no verified tutors yet.</p>
          ) : (
            <>
              <CourseFilter rows={data} value={course} onChange={setCourse} />
              <table>
                <thead>
                  <tr>
                    <th>Rank</th>
                    <th>Tutor</th>
                    <th>Course (grade point)</th>
                    <th>Badge</th>
                    <th>Rating</th>
                    <th>Sessions</th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((row, index) => (
                    <tr key={`${row.tutor_id}-${row.course_code}`}>
                      <td>{index + 1}</td>
                      <td>{row.tutor_name}</td>
                      <td>
                        {row.course_code} ({row.points.toFixed(2)})
                      </td>
                      <td>
                        <BadgePill badge={row.badge} />
                      </td>
                      <td>{showRating(row.rating, row.review_count)}</td>
                      <td>{row.completed_sessions}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </>
  );
}

function TutorBadges() {
  const { data, error } = useLoad(getTutorBadges);
  const [course, setCourse] = useState("");
  const shown = data ? data.filter((row) => !course || row.course_code === course) : [];

  return (
    <>
      <h1>Tutor badges</h1>
      <p className="muted">
        Each tutor earns a Gold, Silver or Bronze badge for each course they teach, based on
        their grade, ratings and completed sessions in that course.
      </p>
      {error && <p className="error">{error}</p>}
      {data && (
        <div className="panel">
          {data.length === 0 ? (
            <p className="muted">There are no verified tutors yet.</p>
          ) : (
            <>
              <CourseFilter rows={data} value={course} onChange={setCourse} />
              {shown.map((row) => (
                <div className="result" key={`${row.tutor_id}-${row.course_code}`}>
                  <div>
                    <p>
                      <strong>{row.tutor_name}</strong> &middot; {row.course_code}{" "}
                      <BadgePill badge={row.badge} />
                    </p>
                    <p className="muted">
                      {showRating(row.rating, row.review_count)} &middot;{" "}
                      {row.completed_sessions} completed sessions in {row.course_code}
                    </p>
                  </div>
                  <div className="actions">
                    <Link className="small" to={`/tutors/${row.tutor_id}/reviews`}>
                      See reviews
                    </Link>
                  </div>
                </div>
              ))}
            </>
          )}
        </div>
      )}
    </>
  );
}
