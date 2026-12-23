import { apiRequest } from "./client";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// A file goes up as form data. We must not set Content-Type ourselves,
// the browser adds it with the right boundary.
export async function scanTranscript(token, claimId, file) {
  const form = new FormData();
  form.append("claim_id", claimId);
  form.append("file", file);

  let response;
  try {
    response = await fetch(`${API_URL}/api/admin/ocr/scan`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: form,
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof data?.detail === "string" ? data.detail : "Could not scan the transcript");
  }
  return data;
}

export const getRecentScans = (token) => apiRequest("/api/admin/ocr/scans", { token });