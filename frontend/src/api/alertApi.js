import { apiRequest } from "./client";

export const getAlertPreferences = (token) =>
  apiRequest("/api/alerts/preferences", { token });

export const updateAlertPreferences = (token, payload) =>
  apiRequest("/api/alerts/preferences", {
    method: "PUT",
    body: payload,
    token,
  });

export const getMyAlerts = (token) =>
  apiRequest("/api/alerts/my", { token });

export const markAlertRead = (token, alertId) =>
  apiRequest(`/api/alerts/${alertId}/read`, {
    method: "PATCH",
    token,
  });

export const markAllAlertsRead = (token) =>
  apiRequest("/api/alerts/read-all", {
    method: "POST",
    token,
  });

export const checkUpcomingReminders = (token) =>
  apiRequest("/api/alerts/check-reminders", {
    method: "POST",
    token,
  });

export const sendTestAlert = (token) =>
  apiRequest("/api/alerts/test", {
    method: "POST",
    token,
  });