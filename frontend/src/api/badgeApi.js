import { apiRequest } from "./client";

// tutor: own badge in each verified course, and what each course needs next
export const getMyBadge = (token) => apiRequest("/api/badges/me", { token });

// admin: every tutor's every verified course, ranked
export const getLeaderboard = (token) => apiRequest("/api/badges/leaderboard", { token });

// student: badges of tutors, one per course
export const getTutorBadges = (token) => apiRequest("/api/badges/tutors", { token });
