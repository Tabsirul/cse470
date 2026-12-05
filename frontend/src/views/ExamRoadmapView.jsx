import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { fetchCourses } from "../api/courseApi";
import {
  deleteRoadmap,
  generateRoadmap,
  getMyRoadmaps,
  toggleRoadmapStep,
} from "../api/roadmapApi";

function toLocalIsoDate(dateObj) {
  const year = dateObj.getFullYear();
  const month = String(dateObj.getMonth() + 1).padStart(2, "0");
  const day = String(dateObj.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function getDefaultExamDate(daysAhead = 7) {
  const d = new Date();
  d.setDate(d.getDate() + daysAhead);
  return toLocalIsoDate(d);
}

function getDaysRemaining(examDateStr) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const [y, m, d] = examDateStr.split("-").map(Number);
  const examDate = new Date(y, m - 1, d);
  const diffDays = Math.round((examDate - today) / (1000 * 60 * 60 * 24));
  if (diffDays < 0) return "Exam passed";
  if (diffDays === 0) return "Exam is today";
  if (diffDays === 1) return "1 day left";
  return `${diffDays} days left`;
}

const PRIORITY_STYLES = {
  high: { background: "#fee2e2", color: "#991b1b", border: "1px solid #fecaca" },
  medium: { background: "#fef3c7", color: "#92400e", border: "1px solid #fde68a" },
  low: { background: "#e0f2fe", color: "#075985", border: "1px solid #bae6fd" },
};

export default function ExamRoadmapView() {
  const { user, token } = useAuth();

  const [courses, setCourses] = useState([]);
  const [roadmaps, setRoadmaps] = useState([]);
  const [selectedId, setSelectedId] = useState(null);

  const [courseId, setCourseId] = useState("");
  const [examType, setExamType] = useState("midterm");
  const [examDate, setExamDate] = useState(() => getDefaultExamDate(7));
  const [hoursPerDay, setHoursPerDay] = useState("2");
  const [weakTopics, setWeakTopics] = useState("");

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [togglingStepId, setTogglingStepId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const todayIso = toLocalIsoDate(new Date());

  useEffect(() => {
    if (user?.role !== "student") {
      setLoading(false);
      return;
    }

    let active = true;
    async function loadInitialData() {
      setLoading(true);
      setError("");
      try {
        const [courseData, roadmapData] = await Promise.all([
          fetchCourses(),
          getMyRoadmaps(token),
        ]);
        if (!active) return;

        const courseList = Array.isArray(courseData) ? courseData : [];
        const roadmapList = Array.isArray(roadmapData) ? roadmapData : [];

        setCourses(courseList);
        if (courseList.length > 0) {
          setCourseId(String(courseList[0].id));
        }
        setRoadmaps(roadmapList);
        if (roadmapList.length > 0) {
          setSelectedId(roadmapList[0].id);
        }
      } catch (err) {
        if (active) setError(err.message || "Failed to load exam roadmaps.");
      } finally {
        if (active) setLoading(false);
      }
    }

    loadInitialData();
    return () => {
      active = false;
    };
  }, [token, user?.role]);

  async function handleGenerate(e) {
    e.preventDefault();
    setError("");
    setNotice("");

    if (!courseId) {
      setError("Please select a course first.");
      return;
    }

    setGenerating(true);
    try {
      const created = await generateRoadmap(token, {
        course_id: Number(courseId),
        exam_type: examType,
        exam_date: examDate,
        hours_per_day: Number(hoursPerDay),
        weak_topics: weakTopics.trim() || null,
      });

      setRoadmaps((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setWeakTopics("");
      setNotice(
        created.generation_source === "openai"
          ? `AI roadmap generated for ${created.course_code} using ${created.model_used}.`
          : `Syllabus-based roadmap generated for ${created.course_code}.`
      );
    } catch (err) {
      setError(err.message || "Could not generate roadmap.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleToggleStep(roadmapId, step) {
    setError("");
    setTogglingStepId(step.step_id);
    try {
      const updated = await toggleRoadmapStep(
        token,
        roadmapId,
        step.step_id,
        !step.completed
      );
      setRoadmaps((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch (err) {
      setError(err.message || "Could not update step progress.");
    } finally {
      setTogglingStepId(null);
    }
  }

  async function handleDelete(roadmapId) {
    if (!window.confirm("Delete this exam roadmap?")) return;
    setError("");
    setNotice("");
    setDeletingId(roadmapId);
    try {
      await deleteRoadmap(token, roadmapId);
      setRoadmaps((prev) => {
        const remaining = prev.filter((r) => r.id !== roadmapId);
        if (selectedId === roadmapId) {
          setSelectedId(remaining.length > 0 ? remaining[0].id : null);
        }
        return remaining;
      });
      setNotice("Roadmap deleted.");
    } catch (err) {
      setError(err.message || "Could not delete roadmap.");
    } finally {
      setDeletingId(null);
    }
  }

  if (user?.role !== "student") {
    return (
      <div className="page">
        <h1>AI Exam Roadmaps</h1>
        <p className="meta">
          Exam roadmaps are available for student accounts only.
        </p>
        <Link to="/dashboard">Back to dashboard</Link>
      </div>
    );
  }

  const activeRoadmap =
    roadmaps.find((r) => r.id === selectedId) ?? roadmaps[0] ?? null;

  return (
    <div className="page" style={{ maxWidth: "960px" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "12px",
          flexWrap: "wrap",
          marginBottom: "16px",
        }}
      >
        <div>
          <h1 style={{ marginBottom: "4px" }}>AI Exam Roadmaps</h1>
          <p className="meta" style={{ margin: 0 }}>
            Generate a personalized study schedule from your course syllabus and
            track daily progress.
          </p>
        </div>
        <Link to="/dashboard">Back to dashboard</Link>
      </div>

      {error && (
        <div
          style={{
            padding: "10px 14px",
            marginBottom: "16px",
            borderRadius: "6px",
            background: "#fee2e2",
            color: "#991b1b",
            border: "1px solid #fecaca",
          }}
        >
          {error}
        </div>
      )}

      {notice && (
        <div
          style={{
            padding: "10px 14px",
            marginBottom: "16px",
            borderRadius: "6px",
            background: "#dcfce7",
            color: "#166534",
            border: "1px solid #bbf7d0",
          }}
        >
          {notice}
        </div>
      )}

      {/* Generator Form */}
      <form
        onSubmit={handleGenerate}
        style={{
          border: "1px solid #e5e7eb",
          borderRadius: "8px",
          padding: "16px",
          marginBottom: "24px",
          background: "#fafafa",
        }}
      >
        <h2 style={{ marginTop: 0, marginBottom: "12px", fontSize: "1.15rem" }}>
          Generate a New Study Roadmap
        </h2>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
            gap: "12px",
            marginBottom: "12px",
          }}
        >
          <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span>Course</span>
            <select
              value={courseId}
              onChange={(e) => setCourseId(e.target.value)}
              disabled={courses.length === 0 || generating}
              required
            >
              {courses.length === 0 ? (
                <option value="">No courses available</option>
              ) : (
                courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.code} — {c.title}
                  </option>
                ))
              )}
            </select>
          </label>

          <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span>Exam Type</span>
            <select
              value={examType}
              onChange={(e) => setExamType(e.target.value)}
              disabled={generating}
            >
              <option value="midterm">Midterm</option>
              <option value="final">Final Exam</option>
              <option value="quiz">Quiz / Lab Test</option>
            </select>
          </label>

          <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span>Exam Date</span>
            <input
              type="date"
              min={todayIso}
              value={examDate}
              onChange={(e) => setExamDate(e.target.value)}
              disabled={generating}
              required
            />
          </label>

          <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span>Study Hours / Day</span>
            <input
              type="number"
              min="0.5"
              max="12"
              step="0.5"
              value={hoursPerDay}
              onChange={(e) => setHoursPerDay(e.target.value)}
              disabled={generating}
              required
            />
          </label>
        </div>

        <label
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "4px",
            marginBottom: "12px",
          }}
        >
          <span>Weak Topics (optional, comma-separated)</span>
          <textarea
            rows={2}
            placeholder="e.g. UML sequence diagrams, normalization, concurrency locks"
            value={weakTopics}
            onChange={(e) => setWeakTopics(e.target.value)}
            disabled={generating}
          />
        </label>

        <button type="submit" disabled={generating || courses.length === 0}>
          {generating ? "Generating Roadmap..." : "Generate Roadmap"}
        </button>
      </form>

      {/* Saved Roadmaps & Active Timeline */}
      {loading ? (
        <p className="meta">Loading your roadmaps...</p>
      ) : roadmaps.length === 0 ? (
        <div
          style={{
            border: "1px dashed #d1d5db",
            borderRadius: "8px",
            padding: "24px",
            textAlign: "center",
          }}
        >
          <p style={{ margin: 0 }}>
            You haven&apos;t generated any exam roadmaps yet. Pick a course and
            exam date above to create your first study plan.
          </p>
        </div>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(220px, 260px) 1fr",
            gap: "20px",
            alignItems: "start",
          }}
        >
          {/* Left Sidebar: Saved Roadmaps */}
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <h2 style={{ margin: "0 0 4px 0", fontSize: "1.05rem" }}>
              Saved Roadmaps ({roadmaps.length})
            </h2>
            {roadmaps.map((rm) => {
              const isSelected = activeRoadmap?.id === rm.id;
              return (
                <button
                  key={rm.id}
                  type="button"
                  onClick={() => setSelectedId(rm.id)}
                  style={{
                    textAlign: "left",
                    padding: "12px",
                    borderRadius: "8px",
                    cursor: "pointer",
                    border: isSelected
                      ? "2px solid #2563eb"
                      : "1px solid #d1d5db",
                    background: isSelected ? "#eff6ff" : "#ffffff",
                    color: "#111827",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      fontWeight: 600,
                      marginBottom: "4px",
                    }}
                  >
                    <span>{rm.course_code}</span>
                    <span
                      style={{
                        fontSize: "0.75rem",
                        textTransform: "uppercase",
                        color: "#4b5563",
                      }}
                    >
                      {rm.exam_type}
                    </span>
                  </div>
                  <div
                    style={{
                      fontSize: "0.85rem",
                      color: "#4b5563",
                      marginBottom: "6px",
                    }}
                  >
                    Exam: {rm.exam_date} ({getDaysRemaining(rm.exam_date)})
                  </div>
                  <div style={{ fontSize: "0.8rem", fontWeight: 500 }}>
                    Progress: {rm.progress_percent}% ({rm.completed_steps}/
                    {rm.total_steps})
                  </div>
                </button>
              );
            })}
          </div>

          {/* Right Panel: Selected Roadmap Detail */}
          {activeRoadmap && (
            <div
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "8px",
                padding: "18px",
                background: "#ffffff",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: "12px",
                  flexWrap: "wrap",
                  marginBottom: "12px",
                }}
              >
                <div>
                  <h2 style={{ margin: "0 0 4px 0" }}>
                    {activeRoadmap.course_code}: {activeRoadmap.course_title}
                  </h2>
                  <p className="meta" style={{ margin: 0 }}>
                    {activeRoadmap.exam_type.toUpperCase()} &middot; Exam Date:{" "}
                    <strong>{activeRoadmap.exam_date}</strong> (
                    {getDaysRemaining(activeRoadmap.exam_date)}) &middot;{" "}
                    {activeRoadmap.hours_per_day} hrs/day
                  </p>
                </div>

                <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
                  <span
                    style={{
                      fontSize: "0.75rem",
                      padding: "4px 8px",
                      borderRadius: "999px",
                      background:
                        activeRoadmap.generation_source === "openai"
                          ? "#ede9fe"
                          : "#f3f4f6",
                      color:
                        activeRoadmap.generation_source === "openai"
                          ? "#5b21b6"
                          : "#374151",
                      fontWeight: 600,
                    }}
                  >
                    {activeRoadmap.generation_source === "openai"
                      ? `AI (${activeRoadmap.model_used || "OpenAI"})`
                      : "Syllabus Engine"}
                  </span>

                  <button
                    type="button"
                    className="secondary"
                    onClick={() => handleDelete(activeRoadmap.id)}
                    disabled={deletingId === activeRoadmap.id}
                  >
                    {deletingId === activeRoadmap.id ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>

              {activeRoadmap.summary && (
                <p
                  style={{
                    margin: "0 0 12px 0",
                    padding: "10px 12px",
                    borderRadius: "6px",
                    background: "#f9fafb",
                    border: "1px solid #e5e7eb",
                    fontSize: "0.92rem",
                  }}
                >
                  {activeRoadmap.summary}
                </p>
              )}

              {activeRoadmap.weak_topics && (
                <p className="meta" style={{ marginTop: 0, marginBottom: "12px" }}>
                  <strong>Prioritized weak topics:</strong>{" "}
                  {activeRoadmap.weak_topics}
                </p>
              )}

              {/* Progress Bar */}
              <div style={{ marginBottom: "18px" }}>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    fontSize: "0.85rem",
                    marginBottom: "6px",
                  }}
                >
                  <span>
                    Study Progress ({activeRoadmap.completed_steps} of{" "}
                    {activeRoadmap.total_steps} steps completed)
                  </span>
                  <strong>{activeRoadmap.progress_percent}%</strong>
                </div>
                <div
                  style={{
                    height: "10px",
                    borderRadius: "999px",
                    background: "#e5e7eb",
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${activeRoadmap.progress_percent}%`,
                      height: "100%",
                      background:
                        activeRoadmap.progress_percent === 100
                          ? "#16a34a"
                          : "#2563eb",
                      transition: "width 0.2s ease",
                    }}
                  />
                </div>
              </div>

              {/* Steps List */}
              <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                {activeRoadmap.steps.map((step) => {
                  const priorityStyle =
                    PRIORITY_STYLES[step.priority] || PRIORITY_STYLES.medium;
                  return (
                    <div
                      key={step.step_id}
                      style={{
                        border: "1px solid #e5e7eb",
                        borderRadius: "8px",
                        padding: "14px",
                        background: step.completed ? "#f0fdf4" : "#ffffff",
                        opacity: step.completed ? 0.85 : 1,
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "flex-start",
                          gap: "10px",
                          flexWrap: "wrap",
                          marginBottom: "8px",
                        }}
                      >
                        <label
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "10px",
                            cursor: "pointer",
                            fontWeight: 600,
                          }}
                        >
                          <input
                            type="checkbox"
                            checked={step.completed}
                            disabled={togglingStepId === step.step_id}
                            onChange={() =>
                              handleToggleStep(activeRoadmap.id, step)
                            }
                          />
                          <span
                            style={{
                              textDecoration: step.completed
                                ? "line-through"
                                : "none",
                            }}
                          >
                            {step.day_label}: {step.focus_topic}
                          </span>
                        </label>

                        <div
                          style={{
                            display: "flex",
                            gap: "8px",
                            alignItems: "center",
                            fontSize: "0.78rem",
                          }}
                        >
                          <span className="meta" style={{ margin: 0 }}>
                            {step.target_date} &middot; {step.estimated_hours}h
                          </span>
                          <span
                            style={{
                              ...priorityStyle,
                              padding: "2px 8px",
                              borderRadius: "999px",
                              fontWeight: 600,
                              textTransform: "uppercase",
                            }}
                          >
                            {step.priority}
                          </span>
                        </div>
                      </div>

                      <ul style={{ margin: "0 0 0 24px", padding: 0 }}>
                        {step.tasks.map((task, index) => (
                          <li
                            key={index}
                            style={{
                              marginBottom: "4px",
                              fontSize: "0.9rem",
                              color: "#374151",
                            }}
                          >
                            {task}
                          </li>
                        ))}
                      </ul>
                    </div>
                  );
                })}
              </div>

              <div
                style={{
                  marginTop: "18px",
                  paddingTop: "12px",
                  borderTop: "1px solid #e5e7eb",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  flexWrap: "wrap",
                  gap: "10px",
                }}
              >
                <span className="meta" style={{ margin: 0 }}>
                  Stuck on a high-priority topic in {activeRoadmap.course_code}?
                </span>
                <Link to="/find-tutor">Find a verified tutor &rarr;</Link>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}