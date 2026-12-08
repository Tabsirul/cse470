import { apiRequest } from "./client";

export const getStudySpots = (token) => apiRequest("/api/map/spots", { token });