from app.services.nlp_rules import analyze_review_nlp


def test_helpful_and_clear_review_scores_high():
    res = analyze_review_nlp(
        5, "Very helpful and patient tutor, explained concepts clearly with examples."
    )
    assert res["sentiment_label"] == "positive"
    assert res["helpfulness_score"] == 5.0
    assert res["clarity_score"] == 5.0


def test_confusing_and_unhelpful_review_scores_low():
    res = analyze_review_nlp(
        1, "Unhelpful and rushed session, explanation was very confusing and unclear."
    )
    assert res["sentiment_label"] == "negative"
    assert res["helpfulness_score"] == 1.0
    assert res["clarity_score"] == 1.0


def test_negation_flips_clarity_and_helpfulness():
    res = analyze_review_nlp(3, "Not helpful and not clear at all.")
    assert res["sentiment_label"] == "negative"
    assert res["helpfulness_score"] < 3.0
    assert res["clarity_score"] < 3.0