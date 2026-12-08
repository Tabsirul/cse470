import { apiRequest } from "./client";

export const fetchSentimentDashboard = (token, tutorId = "") =>
  apiRequest(`/api/admin/nlp/sentiments${tutorId ? `?tutor_id=${tutorId}` : ""}`, { token });

export const triggerReviewReanalysis = (token) =>
  apiRequest("/api/admin/nlp/analyze", { method: "POST", token });