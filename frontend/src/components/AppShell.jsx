import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import SiteFooter from "./SiteFooter";
import Logo from "./Logo";
import ThemeToggle from "./ThemeToggle";
import StudyBackground from "./StudyBackground";

// The frame around every page you see after logging in.
export default function AppShell({ children }) {
  const { user } = useAuth();

  return (
    <div className="site">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <StudyBackground />
      <header className="topbar">
        <div className="wrap">
          <Link to="/dashboard" className="brand">
            <Logo />
            StudyBuddy
          </Link>
          <div className="topbar-right">
            <span className="who">
              {user.name} &middot; <span className="cap">{user.role}</span>
            </span>
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main id="main" className="app-main">
        {children}
      </main>
      <SiteFooter />
    </div>
  );
}
