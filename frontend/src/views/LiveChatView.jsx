import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getContacts, getMessages, sendMessage } from "../api/chatApi";
import { formatTime } from "../utils";

const REFRESH_MS = 3000; // check for new messages every 3 seconds

// F7: chat between a student and a tutor who share a booking.
export default function LiveChatView() {
  const { token, user } = useAuth();
  const [contacts, setContacts] = useState([]);
  const [partner, setPartner] = useState(null); // { partner_id, partner_name }
  const [error, setError] = useState("");

  // the chat list refreshes too, so new conversations and previews appear
  useEffect(() => {
    if (user.role !== "student" && user.role !== "tutor") return;
    const load = () =>
      getContacts(token)
        .then(setContacts)
        .catch((err) => setError(err.message));
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, [token, user.role]);

  if (user.role !== "student" && user.role !== "tutor") {
    return (
      <div className="page">
        <p className="muted">Chat is for students and tutors.</p>
      </div>
    );
  }

  const other = user.role === "student" ? "tutors" : "students";

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      <h1>Messages</h1>
      <p className="muted">
        Chat with {other} you share a booking with. Messages are stored encrypted.
      </p>
      {error && <p className="error">{error}</p>}
      <div style={{ display: "flex", gap: "16px", flexWrap: "wrap", alignItems: "flex-start" }}>
        <div className="panel" style={{ flex: "1 1 220px", maxWidth: "320px" }}>
          <h2>Chats</h2>
          {contacts.length === 0 ? (
            <p className="muted">
              {user.role === "student"
                ? "Book a session first. Then you can message its tutor here."
                : "When a student books one of your sessions, you can message them here."}
            </p>
          ) : (
            contacts.map((c) => (
              <button
                key={c.partner_id}
                type="button"
                className={partner?.partner_id === c.partner_id ? "" : "secondary"}
                style={{ display: "block", width: "100%", textAlign: "left", marginBottom: "8px" }}
                onClick={() => setPartner(c)}
              >
                <strong>{c.partner_name}</strong>
                <br />
                <small>{c.last_message ?? "No messages yet"}</small>
              </button>
            ))
          )}
        </div>
        <div className="panel" style={{ flex: "3 1 360px" }}>
          {partner ? (
            <Conversation key={partner.partner_id} partner={partner} />
          ) : (
            <p className="muted">Choose a chat on the left.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function Conversation({ partner }) {
  const { token } = useAuth();
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const lastId = useRef(0); // id of the newest message we already have
  const bottom = useRef(null);

  function addMessages(newOnes) {
    const fresh = newOnes.filter((m) => m.message_id > lastId.current);
    if (fresh.length === 0) return;
    lastId.current = fresh[fresh.length - 1].message_id;
    setMessages((old) => [...old, ...fresh]);
  }

  // load the conversation, then ask for new messages every 3 seconds
  useEffect(() => {
    const load = () =>
      getMessages(token, partner.partner_id, lastId.current)
        .then((data) => addMessages(data.messages))
        .catch((err) => setError(err.message));
    load();
    const timer = setInterval(load, REFRESH_MS);
    return () => clearInterval(timer);
  }, [token, partner.partner_id]);

  // keep the newest message in view
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest" });
  }, [messages.length]);

  async function handleSend(e) {
    e.preventDefault();
    if (!text.trim()) return;
    setSending(true);
    setError("");
    try {
      const message = await sendMessage(token, partner.partner_id, text);
      addMessages([message]);
      setText("");
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      <h2>{partner.partner_name}</h2>
      <div
        style={{
          height: "380px",
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          padding: "8px 0",
        }}
      >
        {messages.length === 0 && (
          <p className="muted">No messages yet. Say hello and plan your session!</p>
        )}
        {messages.map((m) => (
          <div
            key={m.message_id}
            style={{
              alignSelf: m.mine ? "flex-end" : "flex-start",
              maxWidth: "75%",
              padding: "8px 12px",
              borderRadius: "12px",
              background: m.mine ? "var(--dp-color-accent)" : "var(--dp-color-ground-muted)",
              color: m.mine ? "#fff" : "inherit",
              whiteSpace: "pre-wrap",
              overflowWrap: "anywhere",
            }}
          >
            <MessageText text={m.body} />
            <div style={{ fontSize: "0.75em", opacity: 0.75, marginTop: "4px" }}>
              {formatTime(m.created_at)}
            </div>
          </div>
        ))}
        <div ref={bottom} />
      </div>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleSend} style={{ display: "flex", gap: "8px", marginTop: "8px" }}>
        <input
          type="text"
          placeholder="Type a message or paste a link..."
          value={text}
          maxLength={1000}
          onChange={(e) => setText(e.target.value)}
          style={{ flex: 1 }}
        />
        <button type="submit" disabled={sending || !text.trim()}>
          {sending ? "Sending..." : "Send"}
        </button>
      </form>
    </>
  );
}

// shows links (http://... or https://...) as clickable links that open in a new tab
function MessageText({ text }) {
  const parts = text.split(/(https?:\/\/[^\s]+)/g);
  return parts.map((part, i) =>
    /^https?:\/\//.test(part) ? (
      <a
        key={i}
        href={part}
        target="_blank"
        rel="noopener noreferrer"
        style={{ color: "inherit", textDecoration: "underline" }}
      >
        {part}
      </a>
    ) : (
      <span key={i}>{part}</span>
    )
  );
}
