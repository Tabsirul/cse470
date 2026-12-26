import { apiRequest } from "./client";

// my sessions with their check-ins and verified contact hours
export const getAttendance = (token) => apiRequest("/api/attendance/sessions", { token });

// tutor: check in and get the QR code to show
export const openCheckIn = (token, slotId) =>
  apiRequest(`/api/attendance/slots/${slotId}/open`, {
    method: "POST",
    body: { site: window.location.origin },
    token,
  });

// student: check in with the code from the QR
export const checkIn = (token, code) =>
  apiRequest("/api/attendance/check-in", { method: "POST", body: { code }, token });
