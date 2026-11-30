import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  getDisputeDetail,
  listDisputes,
  resolveDispute,
  updateDisputeStatus,
} from "../api/disputeApi";

const STATUS_FILTERS = ["", "pending", "reviewing", "escalated", "resolved"];

const ACTION_LABELS = {
  refund_student: "Refund student (cancel booking & refund escrow)",
  no_show_refund: "No-show refund (verify no-show & refund student)",
  release_payment: "Release held payment to tutor",
  dismiss: "Dismiss dispute (no financial change)",
};

function formatDate(value) {
  if (!value) return "N/A";
  return new Date(value).toLocaleString();
}

export default function DisputeArbitrationView() {
  const { user, token } = useAuth();
  const [statusFilter, setStatusFilter] = useState("");
  const [disputes, setDisputes] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);

  const [resolutionAction, setResolutionAction] = useState("dismiss");
  const [adminNotes, setAdminNotes] = useState("");
  const [loadingList, setLoadingList] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadList(filter = statusFilter) {
    setLoadingList(true);
    setError("");
    try {
      const data = await listDisputes(token, filter);
      setDisputes(data);
    } catch (err) {
      setError(err.message || "Failed to load disputes.");
    } finally {
      setLoadingList(false);
    }
  }

  async function loadDetail(id) {
    setSelectedId(id);
    setLoadingDetail(true);
    setError("");
    setSuccess("");
    try {
      const data = await getDisputeDetail(token, id);
      setDetail(data);
      setAdminNotes(data.admin_notes || "");
      setResolutionAction(
        data.payment?.status === "held" ? "refund_student" : "dismiss"
      );
    } catch (err) {
      setError(err.message || "Failed to load case dossier.");
    } finally {
      setLoadingDetail(false);
    }
  }

  useEffect(() => {
    if (user?.role === "admin" && token) {
      loadList(statusFilter);
    }
  }, [user, token, statusFilter]);

  if (user?.role !== "admin") {
    return (
      <div className="page">
        <p>
          <Link to="/dashboard">&larr; Back to dashboard</Link>
        </p>
        <h1>Dispute Arbitration</h1>
        <p className="muted">This page is restricted to administrators.</p>
      </div>
    );
  }

  async function handleStatusChange(nextStatus) {
    if (!detail) return;
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      const updated = await updateDisputeStatus(token, detail.id, {
        status: nextStatus,
        admin_notes: adminNotes || null,
      });
      setDetail(updated);
      setSuccess(`Dispute #${detail.id} marked as ${nextStatus}.`);
      await loadList(statusFilter);
    } catch (err) {
      setError(err.message || "Failed to update status.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResolve(e) {
    e.preventDefault();
    if (!detail) return;
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      const updated = await resolveDispute(token, detail.id, {
        resolution_action: resolutionAction,
        admin_notes: adminNotes,
      });
      setDetail(updated);
      setSuccess(`Dispute #${detail.id} resolved (${resolutionAction}).`);
      await loadList(statusFilter);
    } catch (err) {
      setError(err.message || "Failed to resolve dispute.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Dispute Arbitration</h1>
      <p className="meta">
        Review session logs, attendance proofs, and escrow records to resolve disputes.
      </p>

      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginBottom: "16px" }}>
        {STATUS_FILTERS.map((st) => (
          <button
            key={st || "all"}
            className={statusFilter === st ? "" : "secondary"}
            onClick={() => {
              setStatusFilter(st);
              setSelectedId(null);
              setDetail(null);
            }}
          >
            {st ? st.charAt(0).toUpperCase() + st.slice(1) : "All"}
          </button>
        ))}
      </div>

      {error && <p style={{ color: "#c0392b", marginBottom: "12px" }}>{error}</p>}
      {success && <p style={{ color: "#27ae60", marginBottom: "12px" }}>{success}</p>}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1.5fr", gap: "20px", alignItems: "start" }}>
        <div>
          <h3>Dispute Queue ({disputes.length})</h3>
          {loadingList ? (
            <p className="muted">Loading disputes...</p>
          ) : disputes.length === 0 ? (
            <p className="muted">No disputes found for this filter.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {disputes.map((d) => (
                <div
                  key={d.id}
                  onClick={() => loadDetail(d.id)}
                  style={{
                    border: selectedId === d.id ? "2px solid #2563eb" : "1px solid #d1d5db",
                    borderRadius: "8px",
                    padding: "12px",
                    cursor: "pointer",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "4px" }}>
                    <strong>
                      #{d.id} &middot; {d.course_code}
                    </strong>
                    <span style={{ textTransform: "uppercase", fontSize: "12px", fontWeight: 600 }}>
                      {d.status}
                    </span>
                  </div>
                  <div style={{ fontSize: "14px" }}>
                    Issue: <strong>{d.issue_type.replaceAll("_", " ")}</strong>
                  </div>
                  <div className="muted" style={{ fontSize: "13px" }}>
                    Reported by {d.reporter_name} ({d.reporter_role}) &middot;{" "}
                    {d.payment_amount != null
                      ? `BDT ${d.payment_amount} (${d.payment_status})`
                      : "Unpaid"}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div style={{ border: "1px solid #d1d5db", borderRadius: "8px", padding: "16px" }}>
          {loadingDetail ? (
            <p className="muted">Loading case details...</p>
          ) : !detail ? (
            <p className="muted">Select a dispute from the queue to inspect logs and arbitrate.</p>
          ) : (
            <div>
              <h2>
                Case #{detail.id} — {detail.course_code} ({detail.course_title})
              </h2>
              <p className="meta">
                Status: <strong>{detail.status}</strong> &middot; Filed:{" "}
                {formatDate(detail.created_at)}
              </p>

              <section style={{ marginBottom: "16px" }}>
                <h4>Complaint</h4>
                <p>
                  <strong>Type:</strong> {detail.issue_type.replaceAll("_", " ")} <br />
                  <strong>Reporter:</strong> {detail.reporter_name} ({detail.reporter_role}) <br />
                  <strong>Student:</strong> {detail.student_name} &middot;{" "}
                  <strong>Tutor:</strong> {detail.tutor_name}
                </p>
                <p style={{ padding: "10px", background: "#f8fafc", borderRadius: "6px" }}>
                  {detail.description}
                </p>
              </section>

              <section style={{ marginBottom: "16px" }}>
                <h4>Session & Escrow Payment</h4>
                <p>
                  <strong>Session:</strong> {formatDate(detail.starts_at)} ({detail.duration_minutes}{" "}
                  mins) &middot; Slot: {detail.slot_status} &middot; Booking: {detail.booking_status}
                </p>
                {detail.payment ? (
                  <p>
                    <strong>Amount:</strong> BDT {detail.payment.amount} &middot;{" "}
                    <strong>Status:</strong> {detail.payment.status} <br />
                    <strong>Method:</strong> {detail.payment.method} (****
                    {detail.payment.account_last4}) &middot; <strong>Ref:</strong>{" "}
                    {detail.payment.reference}
                    {detail.payment.refund_reference && (
                      <>
                        <br />
                        <strong>Refund Ref:</strong> {detail.payment.refund_reference}
                      </>
                    )}
                  </p>
                ) : (
                  <p className="muted">No escrow payment found for this booking.</p>
                )}
              </section>

              <section style={{ marginBottom: "16px" }}>
                <h4>Attendance Proof</h4>
                <p>
                  <strong>Status:</strong> {detail.attendance_proof.status} —{" "}
                  {detail.attendance_proof.note}
                </p>
              </section>

              <section style={{ marginBottom: "16px" }}>
                <h4>System Audit Log</h4>
                <ul style={{ paddingLeft: "18px", margin: 0 }}>
                  {detail.system_logs.map((entry, idx) => (
                    <li key={idx} style={{ marginBottom: "6px", fontSize: "14px" }}>
                      <strong>{entry.event}</strong>{" "}
                      {entry.timestamp && (
                        <span className="muted">({formatDate(entry.timestamp)})</span>
                      )}
                      : {entry.detail}
                    </li>
                  ))}
                </ul>
              </section>

              {detail.status === "resolved" ? (
                <section style={{ padding: "12px", background: "#ecfdf5", borderRadius: "6px" }}>
                  <strong>Resolved</strong> by {detail.resolved_by_name || "Admin"} on{" "}
                  {formatDate(detail.resolved_at)}
                  <br />
                  <strong>Action:</strong> {detail.resolution_action}
                  <br />
                  <strong>Admin Notes:</strong> {detail.admin_notes}
                </section>
              ) : (
                <section>
                  <h4>Arbitration Decision</h4>
                  <div style={{ display: "flex", gap: "8px", marginBottom: "12px" }}>
                    <button
                      type="button"
                      className="secondary"
                      disabled={submitting || detail.status === "reviewing"}
                      onClick={() => handleStatusChange("reviewing")}
                    >
                      Mark Reviewing
                    </button>
                    <button
                      type="button"
                      className="secondary"
                      disabled={submitting || detail.status === "escalated"}
                      onClick={() => handleStatusChange("escalated")}
                    >
                      Escalate
                    </button>
                  </div>

                  <form onSubmit={handleResolve}>
                    <div style={{ marginBottom: "10px" }}>
                      <label>
                        <strong>Resolution Action</strong>
                        <select
                          value={resolutionAction}
                          onChange={(e) => setResolutionAction(e.target.value)}
                          style={{ display: "block", width: "100%", marginTop: "4px", padding: "8px" }}
                        >
                          {Object.entries(ACTION_LABELS).map(([val, label]) => (
                            <option key={val} value={val}>
                              {label}
                            </option>
                          ))}
                        </select>
                      </label>
                    </div>

                    <div style={{ marginBottom: "10px" }}>
                      <label>
                        <strong>Admin Arbitration Notes</strong>
                        <textarea
                          required
                          minLength={5}
                          maxLength={1000}
                          rows={3}
                          placeholder="Record evidence reviewed and justification for this ruling..."
                          value={adminNotes}
                          onChange={(e) => setAdminNotes(e.target.value)}
                          style={{ display: "block", width: "100%", marginTop: "4px", padding: "8px" }}
                        />
                      </label>
                    </div>

                    <button type="submit" disabled={submitting}>
                      {submitting ? "Applying ruling..." : "Resolve Dispute"}
                    </button>
                  </form>
                </section>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}