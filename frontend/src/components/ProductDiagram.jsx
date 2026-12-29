// The five parts of StudyBuddy circling a 3D sphere.
const TILES = ["Verify", "Match", "Book", "Pay", "Review"];
const CENTER = 200;
const RADIUS = 162;
const SPHERE = 68;

function position(index) {
  const angle = ((-90 + index * 72) * Math.PI) / 180;
  return {
    x: CENTER + RADIUS * Math.cos(angle),
    y: CENTER + RADIUS * Math.sin(angle),
  };
}

export default function ProductDiagram() {
  return (
    <svg
      viewBox="0 0 400 400"
      overflow="visible"
      role="img"
      aria-label="StudyBuddy brings together tutor verification, matching, booking, payment and reviews"
    >
      <defs>
        <radialGradient id="sphereShade" cx="36%" cy="30%" r="75%">
          <stop offset="0%" stopColor="#6fc4b6" />
          <stop offset="28%" stopColor="#45ab9b" />
          <stop offset="68%" stopColor="#1f6e65" />
          <stop offset="100%" stopColor="#0b302f" />
        </radialGradient>
        <radialGradient id="sphereShine">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.3" />
          <stop offset="100%" stopColor="#ffffff" stopOpacity="0" />
        </radialGradient>
        <radialGradient id="sphereShadow">
          <stop offset="0%" stopColor="#0b302f" stopOpacity="0.4" />
          <stop offset="100%" stopColor="#0b302f" stopOpacity="0" />
        </radialGradient>
        <filter id="tileShadow" x="-20%" y="-30%" width="140%" height="190%">
          <feDropShadow dx="0" dy="3" stdDeviation="4" floodColor="#173b41" floodOpacity="0.2" />
        </filter>
      </defs>

      <g className="rings">
      <circle cx={CENTER} cy={CENTER} r="120" fill="none" stroke="var(--pill-border)" strokeWidth="2" />
      <circle cx={CENTER} cy={CENTER} r={RADIUS} fill="none" stroke="var(--pill-border)" strokeWidth="2" />
      </g>

      {/* the spokes and labels travel around the sphere */}
      <g className="reach">
      <g className="orbit">
        {TILES.map((label, index) => {
          const { x, y } = position(index);
          return (
            <line key={label} x1={CENTER} y1={CENTER} x2={x} y2={y} stroke="var(--control-border)" strokeWidth="1.5" />
          );
        })}
        {TILES.map((label, index) => {
          const { x, y } = position(index);
          return (
            // turns the other way, so the word stays upright
            <g key={label} className="orbit-label" style={{ transformOrigin: `${x}px ${y}px` }}>
                <g filter="url(#tileShadow)">
                  <rect x={x - 46} y={y - 18} width="92" height="36" rx="18" fill="var(--dp-color-panel)" stroke="var(--pill-border)" strokeWidth="2" />
                  <rect className="pill-light" x={x - 46} y={y - 18} width="92" height="36" rx="18" pathLength="100" />
                  <circle cx={x - 28} cy={y} r="4.5" fill="var(--dp-color-accent)" />
                  <text x={x - 16} y={y + 4.5} className="diagram-text">
                    {label}
                  </text>
                </g>
            </g>
          );
        })}
      </g>
      </g>

      <g className="sphere">
      <ellipse cx={CENTER} cy={CENTER + SPHERE + 14} rx="56" ry="10" fill="url(#sphereShadow)" />
      <circle cx={CENTER} cy={CENTER} r={SPHERE} fill="url(#sphereShade)" />
      {/* lines of longitude turning, and lines of latitude */}
      <g fill="none" stroke="#ffffff" strokeOpacity="0.22" strokeWidth="1">
        {[0, 1, 2, 3].map((n) => (
          <ellipse key={n} className="meridian" style={{ animationDelay: `${n * -2}s` }} cx={CENTER} cy={CENTER} rx={SPHERE} ry={SPHERE} />
        ))}
        <ellipse cx={CENTER} cy={CENTER} rx={SPHERE} ry="14" />
        <ellipse cx={CENTER} cy={CENTER - 34} rx="59" ry="10" />
        <ellipse cx={CENTER} cy={CENTER + 34} rx="59" ry="10" />
      </g>
      <ellipse cx={CENTER - 24} cy={CENTER - 34} rx="24" ry="17" fill="url(#sphereShine)" />
      <text x={CENTER} y={CENTER + 5} textAnchor="middle" className="diagram-center">
        StudyBuddy
      </text>
      </g>
    </svg>
  );
}
