import { apiRequest } from "./client";

// people the user may chat with (they share a booking), newest conversation first
export const getContacts = (token) => apiRequest("/api/chat/contacts", { token });

// messages with one person; afterId = only messages newer than this one
export const getMessages = (token, partnerId, afterId = 0) =>
  apiRequest(`/api/chat/${partnerId}/messages?after_id=${afterId}`, { token });

export const sendMessage = (token, partnerId, body) =>
  apiRequest(`/api/chat/${partnerId}/messages`, { method: "POST", body: { body }, token });
