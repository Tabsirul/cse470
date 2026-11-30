import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getTutorReviews } from "../api/reviewApi";
import Stars from "../components/Stars";
import { formatTime } from "../utils";

export default function TutorReviewsView() {
  const { token } = useAuth();
  const { tutorId } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [stars, setStars] = useState(null); // null = all ratings
  const [sort, setSort] = useState("newest");

  useEffect(() => {
    getTutorReviews(token, tutorId, { stars, sort })
      .then(setData)
      .catch((err) => setError(err.message));
  }, [token, tutorId, stars, sort]);

  return (
    <div className="page">
      <p>
        <Link to="/dashboard">&larr; Back to dashboard</Link>
      </p>
      {error && <p className="error">{error}</p>}
      {data && (
        <>
          <h1>Reviews for {data.tutor_name}</h1>
          <div className="panel summary">
            {data.count === 0 ? (
              <p className="muted">No reviews yet.</p>
            ) : (
              <>
                <div className="big">
                  <strong>{data.average}</strong>
                  <Stars value={data.average} />
                  <span className="muted">
                    {data.count} {data.count === 1 ? "review" : "reviews"}
                  </span>
                </div>
                <div className="bars">
                  {[5, 4, 3, 2, 1].map((star) => (
                    <div className="bar-row" key={star}>
                      <span>{star}★</span>
                      <div className="bar">
                        <div
                          className="bar-fill"
                          style={{ width: `${(data.stars[star] / data.count) * 100}%` }}
                        />
                      </div>
                      <span className="muted">{data.stars[star]}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
                    {data.count > 0 && (
            <div className="filters">
              <div className="chips">
                <button
                  type="button"
                  className={stars === null ? "chip active" : "chip"}
                  onClick={() => setStars(null)}
                >
                  All
                </button>
                {[5, 4, 3, 2, 1].map((star) => (
                  <button
                    type="button"
                    key={star}
                    className={stars === star ? "chip active" : "chip"}
                    onClick={() => setStars(star)}
                  >
                    {star}★
                  </button>
                ))}
              </div>
              <label className="muted">
                Sort by{" "}
                <select value={sort} onChange={(e) => setSort(e.target.value)}>
                  <option value="newest">Newest</option>
                  <option value="highest">Highest rating</option>
                  <option value="lowest">Lowest rating</option>
                </select>
              </label>
              <span className="muted">
                Showing {data.shown} of {data.count}
              </span>
            </div>
          )}
          {data.count > 0 && data.shown === 0 && (
            <p className="muted">No {stars}-star reviews.</p>
          )}
          {data.reviews.length > 0 && (
            <div className="panel">
              {data.reviews.map((review) => (
                <div className="result" key={review.review_id}>
                  <div>
                    <p>
                      <Stars value={review.rating} /> <strong>{review.student_name}</strong>
                    </p>
                    {review.comment && <p>{review.comment}</p>}
                    <p className="muted">
                      {review.course_code} &middot; {formatTime(review.created_at)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}