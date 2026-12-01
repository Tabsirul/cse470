import { apiRequest } from "./client";

// admin: charts of subject demand, peak hours, monthly bookings and tutor earnings
export const getAnalytics = (token) => apiRequest("/api/analytics", { token });
