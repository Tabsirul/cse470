// Faint study-related drawings that drift slowly behind every page.
const SHAPES = {
  book: "M12 6c-2-2-5-2-9-1v14c4-1 7-1 9 1 2-2 5-2 9-1V5c-4-1-7-1-9 1zM12 6v14",
  cap: "M2 9l10-5 10 5-10 5zM6 11v5c3 3 9 3 12 0v-5M22 9v6",
  pencil: "M4 20l1-5L16 4l4 4L9 19zM14 6l4 4",
  bulb: "M9 18h6M10 21h4M12 3a6 6 0 0 0-3 11v2h6v-2a6 6 0 0 0-3-11z",
  clock: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l4 2",
  calendar: "M5 5h14v15H5zM5 10h14M9 3v4M15 3v4",
  search: "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5L21 21",
  flask: "M9 3h6M10 3v6l-5 10c-.5 1 0 2 1 2h12c1 0 1.500-1 1-2L14 9V3M8 15h8",
  ruler: "M3 16L16 3l5 5L8 21zM7 12l2 2M10 9l2 2M13 6l2 2",
  laptop: "M5 5h14v10H5zM2 19h20l-3-4H5z",
  code: "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
  chip: "M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4",
  resistor: "M2 12h4l2-5 3 10 3-10 3 10 2-5h3",
  atom: "M12 13.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3zM2 12c0-5 20-5 20 0s-20 5-20 0zM7 3.300c4.300-2.500 14.300 14.900 10 17.400S2.700 5.800 7 3.300zM17 3.300c4.300 2.500-5.700 19.900-10 17.400S12.700.800 17 3.300z",
  graph: "M4 3v17h17M7 15l4-5 3 3 6-7M16 6h4v4",
  bars: "M4 20h16M7 20v-7M12 20V6M17 20v-10",
  calculator: "M6 3h12v18H6zM9 6h6v3H9zM9 13h.010M12 13h.010M15 13h.010M9 17h.010M12 17h.010M15 17h.010",
  sigma: "M17 5H6l7 7-7 7h11",
};

// logic gates
Object.assign(SHAPES, {
  andGate: "M2 8h5M2 16h5M7 4h5a8 8 0 0 1 0 16H7zM20 12h3",
  nandGate: "M1 8h5M1 16h5M6 4h4a8 8 0 0 1 0 16H6zM20 12a2 2 0 1 0-4 0a2 2 0 1 0 4 0M20 12h3",
  xorGate: "M1 8h6M1 16h6M4 4q4 8 0 16M7 4q4 8 0 16M7 4c7 0 11 3 14 8c-3 5-7 8-14 8M21 12h2",
});

// words from our courses: text, left %, top %, size in px, animation delay
const WORDS = [
  ["emu8086", 79, 20, 17, -4],
  ["MOV AX, BX", 6, 74, 15, -13],
  ["Python", 90, 60, 18, -8],
  ["Java", 3, 27, 19, -17],
  ["Linux $_", 24, 86, 16, -2],
  ["Operating System", 60, 95, 14, -10],
];

// shape, left %, top %, size in px, animation delay in seconds
const ITEMS = [
  ["nandGate", 89, 39, 58, -5], ["xorGate", 8, 47, 54, -12], ["andGate", 54, 5, 46, -18],
  ["resistor", 80, 92, 56, -7],
  ["book", 4, 16, 74, 0],
  ["cap", 88, 12, 86, -6],
  ["pencil", 9, 62, 56, -11],
  ["bulb", 93, 48, 60, -3],
  ["clock", 3, 87, 58, -17],
  ["laptop", 82, 80, 70, -9],
  ["calendar", 48, 90, 52, -14],
  ["cap", 27, 7, 46, -20],
  ["book", 70, 34, 44, -23],
  ["bulb", 34, 46, 40, -8],
  ["pencil", 76, 6, 42, -5],
  ["code", 14, 38, 46, -16],
  ["cap", 61, 68, 48, -12],
  ["clock", 57, 14, 34, -2],
  ["search", 18, 80, 46, -7], ["flask", 92, 68, 48, -19],
  ["ruler", 89, 30, 50, -15],
  ["search", 52, 52, 36, -24],
  ["flask", 37, 74, 38, -1],
  ["code", 63, 9, 44, -6], ["chip", 5, 34, 48, -12], ["resistor", 30, 92, 56, -3],
  ["atom", 94, 27, 52, -18], ["graph", 72, 72, 48, -22], ["bars", 20, 56, 38, -9],
  ["calculator", 96, 86, 40, -15], ["sigma", 46, 30, 32, -20], ["laptop", 17, 9, 50, -25],
  ["chip", 58, 80, 34, -5], ["graph", 39, 6, 34, -11],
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
          style={{ left: `${left}%`, width: size, height: size, animationDuration: `${seconds * 3}s`, animationDelay: `${delay * 3}s` }}
        />
      ))}
      {WORDS.map(([word, left, top, size, delay]) => (
        <svg
          key={word}
          className="word"
          width={word.length * size * 0.68}
          height={size * 1.6}
          style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${delay}s` }}
        >
          <text x="0" y={size * 1.15} fontSize={size}>
            {word}
          </text>
        </svg>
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
