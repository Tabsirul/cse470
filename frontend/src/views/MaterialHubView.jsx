import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  deleteMaterial,
  getMaterial,
  getMaterialCourses,
  getMaterials,
  getVersionFileUrl,
  updateMaterial,
  uploadMaterial,
  uploadNewVersion,
} from "../api/materialApi";
import CourseSearchSelect from "../components/CourseSearchSelect";
import { formatTime } from "../utils";

const CATEGORIES = [
  { value: "practice_exam", label: "Practice exam" },
  { value: "lecture_summary", label: "Lecture summary" },
  { value: "handwritten_notes", label: "Handwritten notes" },
];
const ACCEPTED_FILES = ".pdf,.jpg,.jpeg,.png";

function categoryLabel(value) {
  return CATEGORIES.find((c) => c.value === value)?.label ?? value;
}

function formatSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// F3: upload, organize, update and preview study materials.
export default function MaterialHubView() {
  const { token, user } = useAuth();
  const canUpload = user.role === "student" || user.role === "tutor";

  const [courses, setCourses] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [filterCourse, setFilterCourse] = useState("");
  const [filterCategory, setFilterCategory] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  // the upload form
  const [title, setTitle] = useState("");
  const [courseId, setCourseId] = useState("");
  const [category, setCategory] = useState("practice_exam");
  const [file, setFile] = useState(null);
  const [fileInputKey, setFileInputKey] = useState(0); // changing it empties the file box

  // the material that is open, with its edit forms and preview
  const [selected, setSelected] = useState(null);
  const [editTitle, setEditTitle] = useState("");
  const [editCategory, setEditCategory] = useState("");
  const [newFile, setNewFile] = useState(null);
  const [newFileKey, setNewFileKey] = useState(0);
  const [preview, setPreview] = useState(null); // { url, type, label }

  const loadMaterials = useCallback(async () => {
    try {
      setMaterials(await getMaterials(token, { courseId: filterCourse, category: filterCategory }));
    } catch (err) {
      setError(err.message);
    }
  }, [token, filterCourse, filterCategory]);

  useEffect(() => {
    getMaterialCourses(token)
      .then(setCourses)
      .catch((err) => setError(err.message));
  }, [token]);

  useEffect(() => {
    loadMaterials();
  }, [loadMaterials]);

  // free the temporary preview link when it is replaced or the page closes
  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview.url);
    };
  }, [preview]);

  function showMaterial(detail) {
    setSelected(detail);
    setEditTitle(detail.title);
    setEditCategory(detail.category);
    setNewFile(null);
    setNewFileKey((k) => k + 1);
  }

  // runs one action, shows "done" if it worked or the error if it failed
  async function run(action, done) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await action();
      if (done) setMessage(done);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handleOpen(materialId) {
    run(async () => {
      showMaterial(await getMaterial(token, materialId));
      setPreview(null);
    });
  }

  function handleUpload(event) {
    event.preventDefault();
    if (!courseId) {
      setError("Choose a course from the list");
      return;
    }
    if (!file) {
      setError("Choose a file to upload");
      return;
    }
    run(async () => {
      const created = await uploadMaterial(token, { title, category, courseId, file });
      setTitle("");
      setFile(null);
      setFileInputKey((k) => k + 1);
      showMaterial(created);
      setPreview(null);
      await loadMaterials();
    }, "Material uploaded");
  }

  function handleSaveDetails(event) {
    event.preventDefault();
    run(async () => {
      showMaterial(
        await updateMaterial(token, selected.id, { title: editTitle, category: editCategory }),
      );
      await loadMaterials();
    }, "Details saved");
  }

  function handleNewVersion(event) {
    event.preventDefault();
    if (!newFile) {
      setError("Choose a file for the new version");
      return;
    }
    run(async () => {
      const updated = await uploadNewVersion(token, selected.id, newFile);
      showMaterial(updated);
      await loadMaterials();
      setMessage(`Version ${updated.current_version} uploaded`);
    });
  }

  function handleDelete() {
    if (!window.confirm(`Delete "${selected.title}" and all its versions?`)) return;
    run(async () => {
      await deleteMaterial(token, selected.id);
      setSelected(null);
      setPreview(null);
      await loadMaterials();
    }, "Material deleted");
  }

  function handlePreview(version) {
    run(async () => {
      const url = await getVersionFileUrl(token, selected.id, version.version_number);
      setPreview({
        url,
        type: version.file_type,
        label: `${selected.title}, version ${version.version_number}`,
      });
    });
  }

  function handleDownload(version) {
    run(async () => {
      const url = await getVersionFileUrl(token, selected.id, version.version_number);
      const link = document.createElement("a");
      link.href = url;
      link.download = version.file_name;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Study materials</h1>
      <p className="muted">
        Practice exams, lecture summaries and handwritten notes, kept with all their versions.
      </p>
      {error && <p className="error">{error}</p>}
      {message && <p className="success">{message}</p>}

      {canUpload && (
        <div className="panel">
          <h2>Upload a material</h2>
          <form onSubmit={handleUpload}>
            <div className="filters">
              <label>
                Title
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  minLength={3}
                  maxLength={150}
                  required
                />
              </label>
              <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                <span>Course</span>
                <CourseSearchSelect
                  courses={courses}
                  value={courseId}
                  onChange={setCourseId}
                  placeholder="Search & choose a course..."
                  required
                />
              </div>
              <label>
                Category
                <select value={category} onChange={(e) => setCategory(e.target.value)}>
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                File
                <input
                  key={fileInputKey}
                  type="file"
                  accept={ACCEPTED_FILES}
                  onChange={(e) => setFile(e.target.files[0] ?? null)}
                  required
                />
              </label>
            </div>
            <p className="muted">PDF, JPG or PNG, up to 10 MB.</p>
            <button type="submit" disabled={busy}>
              {busy ? "Working..." : "Upload"}
            </button>
          </form>
        </div>
      )}

      <div className="panel">
        <h2>Browse materials</h2>
        <div className="filters">
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span>Course</span>
            <CourseSearchSelect
              courses={courses}
              value={filterCourse}
              onChange={setFilterCourse}
              allowAll
              allLabel="All courses"
            />
          </div>
          <label>
            Category
            <select value={filterCategory} onChange={(e) => setFilterCategory(e.target.value)}>
              <option value="">All categories</option>
              {CATEGORIES.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>
          </label>
        </div>
        {materials.length === 0 ? (
          <p className="muted">No materials found.</p>
        ) : (
          materials.map((m) => (
            <div className="result" key={m.id}>
              <div>
                <p>
                  <strong>{m.title}</strong> <span className="badge">{categoryLabel(m.category)}</span>
                </p>
                <p className="muted">
                  {m.course_code} &middot; version {m.current_version} &middot; by {m.uploader_name}{" "}
                  &middot; updated {formatTime(m.updated_at)}
                </p>
              </div>
              <div className="actions">
                <button className="small" onClick={() => handleOpen(m.id)} disabled={busy}>
                  Open
                </button>
              </div>
            </div>
          ))
        )}
      </div>

      {selected && (
        <div className="panel">
          <h2>{selected.title}</h2>
          <p className="muted">
            {selected.course_code} &middot; {categoryLabel(selected.category)} &middot; uploaded by{" "}
            {selected.uploader_name} on {formatTime(selected.uploaded_at)}
          </p>

          {preview && (
            <div>
              <h3>Preview: {preview.label}</h3>
              {preview.type === "application/pdf" ? (
                <iframe
                  title={preview.label}
                  src={preview.url}
                  style={{ width: "100%", height: "600px", border: "1px solid #d4d8e0" }}
                />
              ) : (
                <img src={preview.url} alt={preview.label} style={{ maxWidth: "100%" }} />
              )}
              <p>
                <button className="small secondary" onClick={() => setPreview(null)}>
                  Close preview
                </button>
              </p>
            </div>
          )}

          <h3>Versions</h3>
          {selected.versions.map((v) => (
            <div className="result" key={v.version_number}>
              <div>
                <p>
                  <strong>Version {v.version_number}</strong>
                  {v.version_number === selected.current_version && " (current)"}
                </p>
                <p className="muted">
                  {v.file_name} &middot; {formatSize(v.file_size)} &middot; by{" "}
                  {v.uploaded_by_name ?? "a removed user"} &middot; {formatTime(v.uploaded_at)}
                </p>
              </div>
              <div className="actions">
                <button className="small" onClick={() => handlePreview(v)} disabled={busy}>
                  Preview
                </button>
                <button className="small secondary" onClick={() => handleDownload(v)} disabled={busy}>
                  Download
                </button>
              </div>
            </div>
          ))}

          {selected.can_manage && (
            <>
              <h3>Edit details</h3>
              <form onSubmit={handleSaveDetails}>
                <div className="filters">
                  <label>
                    Title
                    <input
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      minLength={3}
                      maxLength={150}
                      required
                    />
                  </label>
                  <label>
                    Category
                    <select value={editCategory} onChange={(e) => setEditCategory(e.target.value)}>
                      {CATEGORIES.map((c) => (
                        <option key={c.value} value={c.value}>
                          {c.label}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <button type="submit" disabled={busy}>
                  Save details
                </button>
              </form>

              <h3>Upload a new version</h3>
              <form onSubmit={handleNewVersion}>
                <div className="filters">
                  <label>
                    New file
                    <input
                      key={newFileKey}
                      type="file"
                      accept={ACCEPTED_FILES}
                      onChange={(e) => setNewFile(e.target.files[0] ?? null)}
                      required
                    />
                  </label>
                </div>
                <button type="submit" disabled={busy}>
                  Upload new version
                </button>
              </form>

              <h3>Delete</h3>
              <p className="muted">This removes the material and every version of it.</p>
              <button className="danger" onClick={handleDelete} disabled={busy}>
                Delete material
              </button>
            </>
          )}

          <p>
            <button className="secondary" onClick={() => setSelected(null)}>
              Close
            </button>
          </p>
        </div>
      )}
    </div>
  );
}