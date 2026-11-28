const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function downloadFile(path, token, filename) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(typeof data?.detail === "string" ? data.detail : "Could not download the file");
  }

  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export const downloadAllSessions = (token) =>
  downloadFile("/api/calendar/my-sessions.ics", token, "studybuddy.ics");

export const downloadOneSession = (token, slotId) =>
  downloadFile(`/api/calendar/slots/${slotId}/event.ics`, token, `session-${slotId}.ics`);