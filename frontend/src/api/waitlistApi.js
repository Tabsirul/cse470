import { apiRequest } from "./client";

export const joinWaitlist = (token, slotId) =>
  apiRequest(`/api/waitlist/slots/${slotId}/join`, { method: "POST", token });

export const leaveWaitlist = (token, entryId) =>
  apiRequest(`/api/waitlist/${entryId}/leave`, { method: "POST", token });

export const getMyWaitlist = (token) =>
  apiRequest("/api/waitlist/my", { token });

export const getSlotWaitlist = (token, slotId) =>
  apiRequest(`/api/waitlist/slots/${slotId}`, { token });