import { apiRequest } from "./client";

export const generateRoadmap = (token, payload) =>
  apiRequest("/api/roadmaps/generate", {
    method: "POST",
    body: payload,
    token,
  });

export const getMyRoadmaps = (token) =>
  apiRequest("/api/roadmaps/my", { token });

export const getRoadmapById = (token, roadmapId) =>
  apiRequest(`/api/roadmaps/${roadmapId}`, { token });

export const toggleRoadmapStep = (token, roadmapId, stepId, completed) =>
  apiRequest(`/api/roadmaps/${roadmapId}/steps/${stepId}`, {
    method: "PATCH",
    body: { completed },
    token,
  });

export const deleteRoadmap = (token, roadmapId) =>
  apiRequest(`/api/roadmaps/${roadmapId}`, {
    method: "DELETE",
    token,
  });