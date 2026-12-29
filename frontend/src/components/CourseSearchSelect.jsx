import { useEffect, useMemo, useRef, useState } from "react";

function normalize(text) {
  return String(text || "").toLowerCase().replace(/\s+/g, "");
}

export default function CourseSearchSelect({
  courses = [],
  value = "",
  onChange,
  valueKey = "id",
  placeholder = "Search course (e.g. CSE370 or Database)...",
  allowAll = false,
  allLabel = "All courses",
  disabled = false,
  required = false,
}) {
  const containerRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [isTyping, setIsTyping] = useState(false);

  const normalizedCourses = useMemo(
    () =>
      courses.map((c) => ({
        raw: c,
        val: String(c[valueKey] ?? c.id ?? c.course_id ?? ""),
        code: c.code ?? c.course_code ?? "",
        title: c.title ?? c.course_title ?? "",
      })),
    [courses, valueKey]
  );

  const selectedCourse = useMemo(
    () => normalizedCourses.find((c) => c.val === String(value ?? "")) || null,
    [normalizedCourses, value]
  );

  const displayLabel = selectedCourse
    ? `${selectedCourse.code} — ${selectedCourse.title}`
    : "";

  useEffect(() => {
    if (!isTyping) {
      setQuery(displayLabel);
    }
  }, [displayLabel, isTyping]);

  useEffect(() => {
    function handleOutsideClick(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
        setIsTyping(false);
        setQuery(displayLabel);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [displayLabel]);

  const filtered = useMemo(() => {
    const rawTerm = isTyping ? query.trim() : "";
    if (!rawTerm) return normalizedCourses;
    const lower = rawTerm.toLowerCase();
    const compact = normalize(rawTerm);
    return normalizedCourses.filter(
      (c) =>
        normalize(c.code).includes(compact) ||
        c.title.toLowerCase().includes(lower) ||
        normalize(`${c.code}${c.title}`).includes(compact)
    );
  }, [normalizedCourses, query, isTyping]);

  function handleSelect(val) {
    onChange(val);
    setOpen(false);
    setIsTyping(false);
  }

  return (
    <div ref={containerRef} style={{ position: "relative", minWidth: "220px" }}>
      <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
        <input
          type="text"
          value={query}
          disabled={disabled}
          required={required && !value}
          placeholder={allowAll ? `${allLabel} (type to search...)` : placeholder}
          onFocus={() => {
            setOpen(true);
            setIsTyping(false);
          }}
          onChange={(e) => {
            const next = e.target.value;
            setQuery(next);
            setIsTyping(true);
            setOpen(true);
            if (next.trim() === "") {
              onChange("");
            }
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              setOpen(false);
              setIsTyping(false);
              setQuery(displayLabel);
            } else if (e.key === "Enter" && open && filtered.length > 0) {
              e.preventDefault();
              handleSelect(filtered[0].val);
            }
          }}
          style={{ width: "100%", paddingRight: "28px" }}
        />

        {(query || value) && !disabled && (
          <button
            type="button"
            aria-label="Clear course search"
            onMouseDown={(e) => {
              e.preventDefault();
              setQuery("");
              setIsTyping(true);
              onChange("");
              setOpen(true);
            }}
            style={{
              position: "absolute",
              right: "6px",
              background: "transparent",
              border: "none",
              color: "#9ca3af",
              cursor: "pointer",
              padding: "2px 6px",
              fontSize: "0.95rem",
              lineHeight: 1,
            }}
          >
            &times;
          </button>
        )}
      </div>

      {open && !disabled && (
        <div
          style={{
            position: "absolute",
            top: "calc(100% + 4px)",
            left: 0,
            right: 0,
            maxHeight: "240px",
            overflowY: "auto",
            background: "#10211e",
            color: "#e6f4f1",
            border: "1px solid #2b4d46",
            borderRadius: "8px",
            boxShadow: "0 10px 24px rgba(0,0,0,0.35)",
            zIndex: 50,
          }}
        >
          {allowAll && (
            <div
              onMouseDown={(e) => {
                e.preventDefault();
                handleSelect("");
              }}
              style={{
                padding: "8px 10px",
                cursor: "pointer",
                borderBottom: "1px solid #1e3833",
                fontWeight: value === "" ? 600 : 400,
                background: value === "" ? "#1a3530" : "transparent",
              }}
            >
              {allLabel}
            </div>
          )}

          {filtered.length === 0 ? (
            <div style={{ padding: "10px", color: "#9fb5b0", fontSize: "0.88rem" }}>
              No matching courses found
            </div>
          ) : (
            filtered.map((c) => {
              const active = c.val === String(value ?? "");
              return (
                <div
                  key={c.val}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    handleSelect(c.val);
                  }}
                  style={{
                    padding: "8px 10px",
                    cursor: "pointer",
                    borderBottom: "1px solid rgba(255,255,255,0.06)",
                    background: active ? "#1d3d37" : "transparent",
                    fontSize: "0.9rem",
                  }}
                >
                  <strong>{c.code}</strong>
                  {c.title ? ` — ${c.title}` : ""}
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}