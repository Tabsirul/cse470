import { useEffect, useMemo, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { getCourses, getGrades, getMyClaims, previewClaim, submitClaim } from "../api/verifyApi";
import CourseSearchSelect from "./CourseSearchSelect";
import StatusBadge from "./StatusBadge";

function normalize(text) {
  return String(text || "").toLowerCase().replace(/\s+/g, "");
}

export default function TutorClaimsPanel() {
  const { token } = useAuth();
  const [courses, setCourses] = useState([]);
  const [grades, setGrades] = useState([]);
  const [claims, setClaims] = useState([]);
  const [claimSearch, setClaimSearch] = useState("");
  const [courseId, setCourseId] = useState("");
  const [grade, setGrade] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [preview, setPreview] = useState(null); // what would happen if I applied now

  async function loadAll() {
    try {
      const [courseList, gradeList, claimList] = await Promise.all([
        getCourses(token),
        getGrades(token),
        getMyClaims(token),
      ]);
      setCourses(courseList);
      setGrades(gradeList);
      setClaims(claimList);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  const courseOptions = useMemo(
    () =>
      courses.map((course) => ({
        course_id: course.course_id,
        course_code: course.course_code,
        course_title: `${course.course_title} (${
          course.min_grade ? `minimum ${course.min_grade}` : "no rule yet"
        })`,
      })),
    [courses]
  );

  const filteredClaims = useMemo(() => {
    const compact = normalize(claimSearch.trim());
    if (!compact) return claims;
    return claims.filter((claim) => normalize(claim.course_code).includes(compact));
  }, [claims, claimSearch]);

  // Ask the server what the result would be, every time the course or grade changes.
  useEffect(() => {
    if (!courseId || !grade) {
      setPreview(null);
      return;
    }
    let stale = false;
    previewClaim(token, Number(courseId), grade)
      .then((result) => {
        if (!stale) setPreview(result);
      })
      .catch(() => {
        if (!stale) setPreview(null);
      });
    return () => {
      stale = true;
    };
  }, [token, courseId, grade]);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    if (!courseId) {
      setError("Please select a course from the list");
      return;
    }
    setSubmitting(true);
    try {
      const claim = await submitClaim(token, Number(courseId), grade);
      setMessage(`${claim.course_code}: ${claim.status}. ${claim.reason}`);
      setCourseId("");
      setGrade("");
      await loadAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="panel">
        <h2>Apply to tutor a course</h2>
        {error && <p className="error">{error}</p>}
        {message && <p className="success">{message}</p>}
        <form onSubmit={handleSubmit}>
          <div style={{ display: "flex", flexDirection: "column", gap: "4px", marginBottom: "12px" }}>
            <span>Course</span>
            <CourseSearchSelect
              courses={courseOptions}
              value={courseId}
              onChange={setCourseId}
              valueKey="course_id"
              placeholder="Search course (e.g. CSE370 or Database)..."
              required
            />
          </div>
          <label>
            The grade you got in this course
            <select value={grade} onChange={(e) => setGrade(e.target.value)} required>
              <option value="">Choose a grade</option>
              {grades.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </label>
          {preview && (
            <p
              className={
                preview.outcome === "approved"
                  ? "success"
                  : preview.outcome === "rejected"
                    ? "error"
                    : "muted"
              }
            >
              If you apply now: {preview.outcome}. {preview.reason}
              {preview.steps_below > 0 &&
                ` Your grade is ${preview.steps_below} step${preview.steps_below > 1 ? "s" : ""} below the minimum (${preview.min_grade}).`}
            </p>
          )}
          <button type="submit" disabled={submitting}>
            {submitting ? "Sending..." : "Apply"}
          </button>
        </form>
      </div>

      <div className="panel">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: "12px",
            flexWrap: "wrap",
            marginBottom: "12px",
          }}
        >
          <h2 style={{ margin: 0 }}>My applications</h2>
          {claims.length > 0 && (
            <input
              type="text"
              placeholder="Search applications by course..."
              value={claimSearch}
              onChange={(e) => setClaimSearch(e.target.value)}
              style={{ maxWidth: "260px" }}
            />
          )}
        </div>

        {filteredClaims.length === 0 ? (
          <p className="muted">
            {claims.length === 0
              ? "You have not applied for any course yet."
              : `No applications match "${claimSearch}".`}
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Course</th>
                <th>My grade</th>
                <th>Status</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {filteredClaims.map((claim) => (
                <tr key={claim.id}>
                  <td>{claim.course_code}</td>
                  <td>{claim.claimed_grade}</td>
                  <td>
                    <StatusBadge status={claim.status} />
                  </td>
                  <td>{claim.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}