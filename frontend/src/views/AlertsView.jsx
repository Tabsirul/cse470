import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  checkUpcomingReminders,
  getAlertPreferences,
  getMyAlerts,
  markAlertRead,
  markAllAlertsRead,
  sendTestAlert,
  updateAlertPreferences,
} from "../api/alertApi";

const EVENT_LABELS = {
  booking_confirmed: "Booking Confirmed",
  booking_cancelled: "Booking Cancelled",
  waitlist_promoted: "Waitlist Promoted",
  session_cancelled: "Session Cancelled",
  session_completed: "Session Completed",
  session_reminder: "Session Reminder",
  test_alert: "Test Alert",
};

const DELIVERY_STYLES = {
  sent: { background: "#dcfce7", color: "#166534", border: "1px solid #bbf7d0" },
  simulated: { background: "#ede9fe", color: "#5b21b6", border: "1px solid #ddd6fe" },
  in_app_only: { background: "#f3f4f6", color: "#374151", border: "1px solid #e5e7eb" },
  failed_fallback: { background: "#fef3c7", color: "#92400e", border: "1px solid #fde68a" },
};

function formatDateTime(value) {
  if (!value) return "";
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return String(value);
  return dt.toLocaleString();
}

export default function AlertsView() {
  const { user, token } = useAuth();

  const [phoneNumber, setPhoneNumber] = useState("");
  const [smsEnabled, setSmsEnabled] = useState(true);
  const [reminderMinutes, setReminderMinutes] = useState("60");
  const [notifyBooking, setNotifyBooking] = useState(true);
  const [notifyWaitlist, setNotifyWaitlist] = useState(true);
  const [notifyReminders, setNotifyReminders] = useState(true);
  const [twilioConfigured, setTwilioConfigured] = useState(false);

  const [alerts, setAlerts] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const [loading, setLoading] = useState(true);
  const [savingPrefs, setSavingPrefs] = useState(false);
  const [testing, setTesting] = useState(false);
  const [checkingReminders, setCheckingReminders] = useState(false);
  const [markingAll, setMarkingAll] = useState(false);
  const [markingId, setMarkingId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refreshInbox() {
    const inbox = await getMyAlerts(token);
    setAlerts(Array.isArray(inbox.alerts) ? inbox.alerts : []);
    setUnreadCount(inbox.unread_count ?? 0);
    setTwilioConfigured(Boolean(inbox.twilio_configured));
  }

  useEffect(() => {
    let active = true;
    async function loadAll() {
      setLoading(true);
      setError("");
      try {
        const [prefs, inbox] = await Promise.all([
          getAlertPreferences(token),
          getMyAlerts(token),
        ]);
        if (!active) return;

        setPhoneNumber(prefs.phone_number ?? "");
        setSmsEnabled(Boolean(prefs.sms_enabled));
        setReminderMinutes(String(prefs.reminder_minutes_before ?? 60));
        setNotifyBooking(Boolean(prefs.notify_booking_events));
        setNotifyWaitlist(Boolean(prefs.notify_waitlist_events));
        setNotifyReminders(Boolean(prefs.notify_session_reminders));
        setTwilioConfigured(Boolean(prefs.twilio_configured));

        setAlerts(Array.isArray(inbox.alerts) ? inbox.alerts : []);
        setUnreadCount(inbox.unread_count ?? 0);
      } catch (err) {
        if (active) setError(err.message || "Failed to load alerts.");
      } finally {
        if (active) setLoading(false);
      }
    }

    loadAll();
    return () => {
      active = false;
    };
  }, [token]);

  async function handleSavePreferences(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    setSavingPrefs(true);
    try {
      const updated = await updateAlertPreferences(token, {
        phone_number: phoneNumber.trim() || null,
        sms_enabled: smsEnabled,
        reminder_minutes_before: Number(reminderMinutes),
        notify_booking_events: notifyBooking,
        notify_waitlist_events: notifyWaitlist,
        notify_session_reminders: notifyReminders,
      });
      setPhoneNumber(updated.phone_number ?? "");
      setReminderMinutes(String(updated.reminder_minutes_before));
      setTwilioConfigured(Boolean(updated.twilio_configured));
      setNotice("Alert preferences saved.");
    } catch (err) {
      setError(err.message || "Could not save preferences.");
    } finally {
      setSavingPrefs(false);
    }
  }

  async function handleSendTest() {
    setError("");
    setNotice("");
    setTesting(true);
    try {
      const created = await sendTestAlert(token);
      setAlerts((prev) => [created, ...prev]);
      setUnreadCount((prev) => prev + 1);
      setNotice(
        created.delivery_status === "sent"
          ? `Test SMS sent via Twilio (SID: ${created.twilio_sid}).`
          : `Test alert logged (${created.delivery_status}).`
      );
    } catch (err) {
      setError(err.message || "Could not send test alert.");
    } finally {
      setTesting(false);
    }
  }

  async function handleCheckReminders() {
    setError("");
    setNotice("");
    setCheckingReminders(true);
    try {
      const res = await checkUpcomingReminders(token);
      await refreshInbox();
      setNotice(
        res.dispatched_count > 0
          ? `Dispatched ${res.dispatched_count} upcoming session reminder(s).`
          : "Checked upcoming sessions — no new reminders due right now."
      );
    } catch (err) {
      setError(err.message || "Could not run reminder check.");
    } finally {
      setCheckingReminders(false);
    }
  }

  async function handleMarkRead(alertId) {
    setError("");
    setMarkingId(alertId);
    try {
      const updated = await markAlertRead(token, alertId);
      setAlerts((prev) =>
        prev.map((a) => (a.id === updated.id ? updated : a))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch (err) {
      setError(err.message || "Could not mark alert as read.");
    } finally {
      setMarkingId(null);
    }
  }

  async function handleMarkAllRead() {
    setError("");
    setNotice("");
    setMarkingAll(true);
    try {
      const inbox = await markAllAlertsRead(token);
      setAlerts(Array.isArray(inbox.alerts) ? inbox.alerts : []);
      setUnreadCount(inbox.unread_count ?? 0);
      setNotice("All alerts marked as read.");
    } catch (err) {
      setError(err.message || "Could not mark alerts as read.");
    } finally {
      setMarkingAll(false);
    }
  }

  return (
    <div className="page" style={{ maxWidth: "980px" }}>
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
          <h1 style={{ marginBottom: "4px" }}>
            Event Alerts &amp; SMS Reminders
          </h1>
          <p className="meta" style={{ margin: 0 }}>
            Automatic notifications for bookings, waitlist promotions, and
            upcoming sessions.
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <span
            style={{
              fontSize: "0.78rem",
              padding: "4px 10px",
              borderRadius: "999px",
              fontWeight: 600,
              background: twilioConfigured ? "#dcfce7" : "#ede9fe",
              color: twilioConfigured ? "#166534" : "#5b21b6",
              border: twilioConfigured
                ? "1px solid #bbf7d0"
                : "1px solid #ddd6fe",
            }}
          >
            {twilioConfigured
              ? "Twilio SMS: Live"
              : "Twilio SMS: Simulated + In-App"}
          </span>
          <Link to="/dashboard">Back to dashboard</Link>
        </div>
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

      {loading ? (
        <p className="meta">Loading alert settings and inbox...</p>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(270px, 330px) 1fr",
            gap: "20px",
            alignItems: "start",
          }}
        >
          {/* Left Panel: Preferences & Dispatch Controls */}
          <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <form
              onSubmit={handleSavePreferences}
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "8px",
                padding: "16px",
                background: "#fafafa",
              }}
            >
              <h2 style={{ marginTop: 0, marginBottom: "12px", fontSize: "1.08rem" }}>
                Notification Settings
              </h2>

              <label
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "4px",
                  marginBottom: "12px",
                }}
              >
                <span>Phone Number (SMS)</span>
                <input
                  type="tel"
                  placeholder="e.g. 01712345678 or +8801712345678"
                  value={phoneNumber}
                  onChange={(e) => setPhoneNumber(e.target.value)}
                  disabled={savingPrefs}
                />
              </label>

              <label
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "4px",
                  marginBottom: "12px",
                }}
              >
                <span>Reminder Lead Time (minutes before session)</span>
                <input
                  type="number"
                  min="5"
                  max="1440"
                  step="5"
                  value={reminderMinutes}
                  onChange={(e) => setReminderMinutes(e.target.value)}
                  disabled={savingPrefs}
                  required
                />
              </label>

              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "8px",
                  marginBottom: "14px",
                  fontSize: "0.92rem",
                }}
              >
                <label style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <input
                    type="checkbox"
                    checked={smsEnabled}
                    onChange={(e) => setSmsEnabled(e.target.checked)}
                    disabled={savingPrefs}
                  />
                  <span>Enable SMS dispatching</span>
                </label>

                <label style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <input
                    type="checkbox"
                    checked={notifyBooking}
                    onChange={(e) => setNotifyBooking(e.target.checked)}
                    disabled={savingPrefs}
                  />
                  <span>Booking &amp; cancellation events</span>
                </label>

                <label style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <input
                    type="checkbox"
                    checked={notifyWaitlist}
                    onChange={(e) => setNotifyWaitlist(e.target.checked)}
                    disabled={savingPrefs}
                  />
                  <span>Waitlist auto-promotion alerts</span>
                </label>

                <label style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                  <input
                    type="checkbox"
                    checked={notifyReminders}
                    onChange={(e) => setNotifyReminders(e.target.checked)}
                    disabled={savingPrefs}
                  />
                  <span>Upcoming session reminders</span>
                </label>
              </div>

              <button type="submit" disabled={savingPrefs} style={{ width: "100%" }}>
                {savingPrefs ? "Saving..." : "Save Preferences"}
              </button>
            </form>

            <div
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "8px",
                padding: "16px",
                background: "#ffffff",
                display: "flex",
                flexDirection: "column",
                gap: "10px",
              }}
            >
              <h3 style={{ margin: 0, fontSize: "1rem" }}>Quick Actions</h3>
              <button
                type="button"
                onClick={handleSendTest}
                disabled={testing}
              >
                {testing ? "Sending..." : "Send Test Alert"}
              </button>
              <button
                type="button"
                className="secondary"
                onClick={handleCheckReminders}
                disabled={checkingReminders}
              >
                {checkingReminders
                  ? "Checking..."
                  : user?.role === "admin"
                    ? "Run Global Reminder Check"
                    : "Check My Upcoming Reminders"}
              </button>
            </div>
          </div>

          {/* Right Panel: Alert Inbox */}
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
                alignItems: "center",
                gap: "10px",
                flexWrap: "wrap",
                marginBottom: "14px",
              }}
            >
              <h2 style={{ margin: 0, fontSize: "1.1rem" }}>
                Alert History ({alerts.length}) &middot;{" "}
                <span style={{ color: unreadCount > 0 ? "#2563eb" : "#6b7280" }}>
                  {unreadCount} unread
                </span>
              </h2>

              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => refreshInbox().catch((e) => setError(e.message))}
                >
                  Refresh
                </button>
                <button
                  type="button"
                  className="secondary"
                  onClick={handleMarkAllRead}
                  disabled={markingAll || unreadCount === 0}
                >
                  {markingAll ? "Updating..." : "Mark All Read"}
                </button>
              </div>
            </div>

            {alerts.length === 0 ? (
              <div
                style={{
                  border: "1px dashed #d1d5db",
                  borderRadius: "8px",
                  padding: "24px",
                  textAlign: "center",
                }}
              >
                <p className="meta" style={{ margin: 0 }}>
                  No alerts yet. Book a session, get promoted from a waitlist, or
                  click <strong>Send Test Alert</strong> to verify delivery.
                </p>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                {alerts.map((alert) => {
                  const statusStyle =
                    DELIVERY_STYLES[alert.delivery_status] ||
                    DELIVERY_STYLES.in_app_only;
                  return (
                    <div
                      key={alert.id}
                      style={{
                        border: alert.is_read
                          ? "1px solid #e5e7eb"
                          : "2px solid #2563eb",
                        borderRadius: "8px",
                        padding: "14px",
                        background: alert.is_read ? "#ffffff" : "#eff6ff",
                      }}
                    >
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "flex-start",
                          gap: "10px",
                          flexWrap: "wrap",
                          marginBottom: "6px",
                        }}
                      >
                        <div>
                          <div
                            style={{
                              display: "flex",
                              alignItems: "center",
                              gap: "8px",
                              flexWrap: "wrap",
                            }}
                          >
                            <strong>{alert.title}</strong>
                            <span
                              style={{
                                fontSize: "0.72rem",
                                padding: "2px 7px",
                                borderRadius: "999px",
                                background: "#f3f4f6",
                                color: "#374151",
                                fontWeight: 600,
                              }}
                            >
                              {EVENT_LABELS[alert.event_type] || alert.event_type}
                            </span>
                            <span
                              style={{
                                ...statusStyle,
                                fontSize: "0.72rem",
                                padding: "2px 7px",
                                borderRadius: "999px",
                                fontWeight: 600,
                              }}
                            >
                              {alert.delivery_status}
                            </span>
                          </div>
                          <div className="meta" style={{ fontSize: "0.8rem", marginTop: "3px" }}>
                            {formatDateTime(alert.created_at)} &middot; Channel:{" "}
                            {alert.channel}
                            {alert.recipient_phone
                              ? ` · To: ${alert.recipient_phone}`
                              : ""}
                            {alert.twilio_sid ? ` · SID: ${alert.twilio_sid}` : ""}
                          </div>
                        </div>

                        {!alert.is_read && (
                          <button
                            type="button"
                            className="secondary"
                            onClick={() => handleMarkRead(alert.id)}
                            disabled={markingId === alert.id}
                          >
                            {markingId === alert.id ? "Saving..." : "Mark Read"}
                          </button>
                        )}
                      </div>

                      <p style={{ margin: "6px 0 0 0", fontSize: "0.93rem" }}>
                        {alert.message}
                      </p>

                      {alert.error_detail && (
                        <p
                          style={{
                            margin: "6px 0 0 0",
                            fontSize: "0.8rem",
                            color: "#92400e",
                          }}
                        >
                          SMS fallback note: {alert.error_detail}
                        </p>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}