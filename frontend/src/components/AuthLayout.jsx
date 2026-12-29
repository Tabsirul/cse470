import ProductDiagram from "./ProductDiagram";
import HowItWorks from "./HowItWorks";
import SiteFooter from "./SiteFooter";
import Logo from "./Logo";
import ThemeToggle from "./ThemeToggle";
import StudyBackground from "./StudyBackground";

// The frame around the log in and register pages.
export default function AuthLayout({ children }) {
  return (
    <div className="site">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <StudyBackground />
      <header className="topbar">
        <div className="wrap">
          <span className="brand">
            <Logo />
            StudyBuddy
          </span>
          <ThemeToggle />
        </div>
      </header>
      <main id="main">
        <div className="wrap hero">
          <div>
            <div className="logo-stage">
              <Logo size={76} />
            </div>
            <p className="eyebrow">Campus peer tutoring</p>
            <p className="lead">
              Learn from students who have done well in your course. Find your tutor, book a session and pay safely.
            </p>
            {children}
          </div>
          <div className="hero-visual">
            <ProductDiagram />
          </div>
        </div>
        <HowItWorks />
      </main>
      <SiteFooter />
    </div>
  );
}
