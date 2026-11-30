import { apiRequest } from "./client";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";


async function sendForm(path, token, formData) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(readError(data));
  return data;
}

function readError(data) {
  if (!data || !data.detail) return "Something went wrong";
  if (typeof data.detail === "string") return data.detail;
  return data.detail.map((item) => item.msg).join(". ");
}

export const getMaterialCourses = (token) => apiRequest("/api/materials/courses", { token });

export const getMaterials = (token, { courseId, category } = {}) => {
  const params = new URLSearchParams();
  if (courseId) params.set("course_id", courseId);
  if (category) params.set("category", category);
  const query = params.toString();
  return apiRequest(`/api/materials${query ? `?${query}` : ""}`, { token });
};

export const getMaterial = (token, materialId) =>
  apiRequest(`/api/materials/${materialId}`, { token });

export const uploadMaterial = (token, { title, category, courseId, file }) => {
  const form = new FormData();
  form.append("title", title);
  form.append("category", category);
  form.append("course_id", courseId);
  form.append("file", file);
  return sendForm("/api/materials", token, form);
};

export const updateMaterial = (token, materialId, { title, category }) =>
  apiRequest(`/api/materials/${materialId}`, {
    method: "PATCH",
    token,
    body: { title, category },
  });

export const uploadNewVersion = (token, materialId, file) => {
  const form = new FormData();
  form.append("file", file);
  return sendForm(`/api/materials/${materialId}/versions`, token, form);
};

export const deleteMaterial = (token, materialId) =>
  apiRequest(`/api/materials/${materialId}`, { method: "DELETE", token });

// Fetches one version's file and returns a temporary browser link to it,
// which the page uses to preview or download the file.
export async function getVersionFileUrl(token, materialId, versionNumber) {
  let response;
  try {
    response = await fetch(
      `${API_URL}/api/materials/${materialId}/versions/${versionNumber}/file`,
      { headers: { Authorization: `Bearer ${token}` } },
    );
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(readError(data));
  }
  return URL.createObjectURL(await response.blob());
}