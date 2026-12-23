import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getAllClaims } from "../api/verifyApi";
import { getRecentScans, scanTranscript } from "../api/ocrApi";
import { formatTime } from "../utils";

// the badge colours already in index.css: green, red, yellow
const BADGE_CLASS = { match: "approved", mismatch: "rejected", not_found: "pending" };
const VERDICT_WORDS = { match: "Match", mismatch: "Mismatch", not_found: "Not found" };

// F18: an admin uploads a transcript image, the server reads the grade with OCR
// and compares it with the grade the tutor claimed.
export default function OCRVerificationView() {
  const { token, user } = useAuth();
  const [claims, setClaims] = useState([]);
  const [scans, setScans] = useState([]);
  const [claimId, setClaimId] = useState("");
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user.role !== "admin") return;
    getAllClaims(token)
      .then(setClaims)
      .catch((err) => setError(err.message));
  }, [token, user.role]);

  useEffect(() => {
    if (user.role !== "admin") return;
    getRecentScans(token)
      .then(setScans)
      .catch((err) => setError(err.message));
  }, [token, user.role, refresh]);

  async function handleScan(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await scanTranscript(token, claimId, file));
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
      <h1>OCR transcript check</h1>
      <p className="muted">
        Upload a PNG or JPG of a tutor's transcript. The server reads the grade for that course and
        compares it with the grade the tutor claimed. The image is not saved. OCR can make
        mistakes, so you still approve or reject the claim yourself.
      </p>
      {error && <p className="error">{error}</p>}

      <div className="panel">
        <form onSubmit={handleScan}>
          <div className="filters">
            <label>
              Tutor claim
              <select value={claimId} onChange={(e) => setClaimId(e.target.value)} required>
                <option value="">Choose a claim</option>
                {claims.map((claim) => (
                  <option key={claim.id} value={claim.id}>
                    {claim.tutor_name} - {claim.course_code} - claimed {claim.claimed_grade} (
                    {claim.status})
                  </option>
                ))}
              </select>
            </label>
            <label>
              Transcript image
              <input
                type="file"
                accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                onChange={(e) => setFile(e.target.files[0] ?? null)}
                required
              />
            </label>
          </div>
          <button type="submit" disabled={busy || !file}>
            {busy ? "Scanning... the first scan can take a while" : "Scan transcript"}
          </button>
        </form>
      </div>

      {result && (
        <div className="panel">
          <h2>
            {result.tutor_name} - {result.course_code}{" "}
            <span className={`badge ${BADGE_CLASS[result.verdict]}`}>
              {VERDICT_WORDS[result.verdict]}
            </span>
          </h2>
          <p>{result.message}</p>
          <p className="muted">
            Claimed grade: {result.claimed_grade} &middot; Grade found in the image:{" "}
            {result.found_grade ?? "none"}
          </p>
          <details>
            <summary>Text the scanner read</summary>
            <pre style={{ whiteSpace: "pre-wrap" }}>{result.extracted_text || "(nothing)"}</pre>
          </details>
          <p>
            <Link to="/verify">Go to tutor course verification to approve or reject</Link>
          </p>
        </div>
      )}

      <div className="panel">
        <h2>Recent scans</h2>
        {scans.length === 0 ? (
          <p className="muted">No scans yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>When</th>
                <th>Tutor</th>
                <th>Course</th>
                <th>Claimed</th>
                <th>Found</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {scans.map((scan) => (
                <tr key={scan.scan_id}>
                  <td>{formatTime(scan.created_at)}</td>
                  <td>{scan.tutor_name}</td>
                  <td>{scan.course_code}</td>
                  <td>{scan.claimed_grade}</td>
                  <td>{scan.found_grade ?? "-"}</td>
                  <td>
                    <span className={`badge ${BADGE_CLASS[scan.verdict]}`}>
                      {VERDICT_WORDS[scan.verdict]}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}