import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const LINKS = {
  student: [
    { to: "/find-tutor", title: "Find a tutor", text: "Search by course, budget and rating." },
    { to: "/sessions", title: "Book a session", text: "Book, pay for and review sessions." },
    { to: "/roadmaps", title: "AI exam roadmaps", text: "Generate personalized syllabus study plans and track your prep." },
    { to: "/waitlist", title: "My waitlist", text: "Track your queue position for full sessions." },
    { to: "/alerts", title: "Event alerts & reminders", text: "Configure SMS alerts and view booking, waitlist, and session reminders." },
    { to: "/payments", title: "My payments", text: "See held, released and refunded payments." },
    { to: "/issues", title: "Report an issue", text: "Report a missed appointment, late arrival, or session problem." },
    { to: "/calendar", title: "My calendar", text: "See your sessions on a calendar and export them." },
    { to: "/badges", title: "Tutor badges", text: "See the badge each tutor earned in each course." },
    { to: "/materials", title: "Study materials", text: "Upload, organize and preview notes and practice exams." },
    { to: "/campus-map", title: "Campus study spots", text: "Find study zones, library rooms and coffee shops on a map." },
    { to: "/chat", title: "Messages", text: "Chat with the tutors of sessions you booked." },
    { to: "/attendance", title: "Attendance", text: "Scan the QR code to check in at your sessions." },
  ],
  tutor: [
    { to: "/profile", title: "My tutor profile", text: "Set your price and introduction." },
    { to: "/my-slots", title: "My session slots", text: "Offer one-to-one or group sessions." },
    { to: "/waitlist", title: "Session waitlists", text: "See students waiting for your full sessions." },
    { to: "/alerts", title: "Event alerts & reminders", text: "Configure SMS alerts and view booking, cancellation, and session reminders." },
    { to: "/earnings", title: "My earnings", text: "See what you earned and what is waiting." },
    { to: "REVIEWS", title: "My reviews", text: "See your rating and comments." },
    { to: "/verify", title: "Tutor course verification", text: "Apply to tutor a course with your grade." },
    { to: "/calendar", title: "My calendar", text: "See your sessions on a calendar and export them." },
    { to: "/badges", title: "My badges", text: "Your badge in each course and what you need for the next one." },
    { to: "/materials", title: "Study materials", text: "Upload, organize and preview notes and practice exams." },
    { to: "/campus-map", title: "Campus study spots", text: "Find study zones, library rooms and coffee shops on a map." },
    { to: "/chat", title: "Messages", text: "Chat with students who booked your sessions." },
    { to: "/attendance", title: "Attendance", text: "Show your session QR code and see who checked in." },
  ],
  admin: [
    {
      to: "/verify",
      title: "Tutor course verification",
      text: "Review applications and set grade rules.",
    },
    {
      to: "/disputes",
      title: "Dispute arbitration",
      text: "Review session logs, attendance proofs, and resolve payment holds or refunds.",
    },
    {
      to: "/alerts",
      title: "Event alerts & reminders",
      text: "Configure SMS alerts, view alert history, and run global session reminder checks.",
    },
    {
      to: "/materials",
      title: "Study materials",
      text: "Review, update or remove uploaded study materials.",
    },
    {
      to: "/badges",
      title: "Tutor leaderboard",
      text: "Tutors ranked by their badge in each course.",
    },
    {
      to: "/analytics",
      title: "Learning trend analytics",
      text: "Charts of subject demand, peak study hours and tutor earnings.",
    },
    {
      to: "/sentiments",
      title: "Review sentiment",
      text: "Helpfulness and clarity scores worked out from student reviews.",
    },
    {
      to: "/ocr",
      title: "OCR transcript check",
      text: "Scan a transcript image and compare the grade with a tutor's claim.",
    },
  ],
};

export default function DashboardView() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  const links = LINKS[user.role] ?? [];

  return (
    <div className="page">
      <h1>Welcome, {user.name}</h1>
      <p className="meta">
        Email: {user.email} &middot; Role: <span className="cap">{user.role}</span>
      </p>
      <div className="grid">
        {links.map((link) => (
          <Link
            key={link.title}
            className="tile"
            to={link.to === "REVIEWS" ? `/tutors/${user.id}/reviews` : link.to}
          >
            <strong>{link.title}</strong>
            <span>{link.text}</span>
          </Link>
        ))}
      </div>
      <button className="secondary" onClick={handleLogout}>
        Log out
      </button>
    </div>
  );
}