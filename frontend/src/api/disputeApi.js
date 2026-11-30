import { apiRequest } from "./client";

export function listDisputes(token, status = "") {
  const qs = status ? `?status=${encodeURIComponent(status)}` : "";
  return apiRequest(`/api/disputes${qs}`, { token });
}

export function getDisputeDetail(token, disputeId) {
  return apiRequest(`/api/disputes/${disputeId}`, { token });
}

export function updateDisputeStatus(token, disputeId, payload) {
  return apiRequest(`/api/disputes/${disputeId}/status`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function resolveDispute(token, disputeId, payload) {
  return apiRequest(`/api/disputes/${disputeId}/resolve`, {
    method: "POST",
    token,
    body: payload,
  });
}