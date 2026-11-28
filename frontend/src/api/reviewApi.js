import { apiRequest } from "./client";

export const createReview = (token, bookingId, rating, comment) =>
  apiRequest(`/api/reviews/bookings/${bookingId}`, {
    method: "POST",
    token,
    body: { rating, comment },
  });

export function getTutorReviews(token, tutorId, { stars, sort } = {}) {
  const params = new URLSearchParams();
  if (stars) params.set("stars", stars);
  if (sort) params.set("sort", sort);
  const query = params.toString();
  return apiRequest(`/api/reviews/tutors/${tutorId}${query ? `?${query}` : ""}`, { token });
}