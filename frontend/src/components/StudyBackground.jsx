// Faint study-related drawings that drift slowly behind every page.
const SHAPES = {
  book: "M12 6c-2-2-5-2-9-1v14c4-1 7-1 9 1 2-2 5-2 9-1V5c-4-1-7-1-9 1zM12 6v14",
  cap: "M2 9l10-5 10 5-10 5zM6 11v5c3 3 9 3 12 0v-5M22 9v6",
  pencil: "M4 20l1-5L16 4l4 4L9 19zM14 6l4 4",
  bulb: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3 11v2h6v-2a6 6 0 0 0-3-11z",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l4 2",
  chat: "M4 4h16v12H9l-5 4zM8 9h8M8 12h5",
  calendar: "M5 5h14v15H5zM5 10h14M9 3v4M15 3v4",
};

// shape, left %, top %, size in px, animation delay in seconds
const ITEMS = [
  ["book", 4, 16, 74, 0],
  ["cap", 88, 12, 86, -6],
  ["pencil", 9, 62, 56, -11],
  ["bulb", 93, 48, 60, -3],
  ["clock", 3, 87, 58, -17],
  ["chat", 82, 80, 66, -9],
  ["calendar", 48, 90, 52, -14],
  ["cap", 27, 7, 46, -20],
  ["book", 70, 34, 44, -23],
  ["bulb", 34, 46, 40, -8],
  ["pencil", 76, 6, 42, -5],
  ["chat", 14, 38, 38, -16],
  ["cap", 61, 68, 48, -12],
  ["clock", 57, 14, 34, -2],
];

// small dots that float up the screen: left %, size in px, seconds to cross, delay
const DOTS = [
  [6, 10, 22, -3], [15, 6, 30, -18], [24, 8, 26, -9], [33, 5, 34, -27],
  [44, 9, 24, -14], [53, 6, 31, -1], [63, 11, 28, -21], [72, 5, 23, -7],
  [81, 8, 33, -25], [90, 6, 27, -11], [96, 10, 29, -16],
];

export default function StudyBackground() {
  return (
    <div className="study-bg" aria-hidden="true">
      <span className="glow glow-one" />
      <span className="glow glow-two" />
      {DOTS.map(([left, size, seconds, delay]) => (
        <span
          key={left}
          className="dot"
          style={{ left: `${left}%`, width: size, height: size, animationDuration: `${seconds}s`, animationDelay: `${delay}s` }}
        />
      ))}
      {ITEMS.map(([shape, left, top, size, delay], index) => (
        <svg
          key={index}
          viewBox="0 0 24 24"
          width={size}
          height={size}
          style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${delay}s` }}
        >
          <path d={SHAPES[shape]} vectorEffect="non-scaling-stroke" />
        </svg>
      ))}
    </div>
  );
}
