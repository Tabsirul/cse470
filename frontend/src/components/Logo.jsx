// The StudyBuddy mark: an open book shared by two study buddies.
export default function Logo({ size = 36 }) {
  return (
    <svg className="logo" width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="18" fill="#2f8f82" />
      <circle cx="22" cy="18" r="6" fill="#ffffff" />
      <circle cx="42" cy="18" r="6" fill="#ffd98a" />
      <path d="M31 31C25 27 18 27 11 29v20c7-2 14-2 20 2z" fill="#ffffff" />
      <path d="M33 31c6-4 13-4 20-2v20c-7-2-14-2-20 2z" fill="#d7f0eb" />
    </svg>
  );
}
