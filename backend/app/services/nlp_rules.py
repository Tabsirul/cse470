import re


HELPFULNESS_POSITIVE = {
    "helpful",
    "patient",
    "supportive",
    "friendly",
    "kind",
    "responsive",
    "attentive",
    "encouraging",
    "caring",
    "guided",
    "assisted",
    "resourceful",
    "accommodating",
}

HELPFULNESS_NEGATIVE = {
    "unhelpful",
    "rude",
    "impatient",
    "dismissive",
    "late",
    "ignored",
    "unresponsive",
    "cold",
    "missed",
}

CLARITY_POSITIVE = {
    "clear",
    "clearly",
    "understand",
    "understood",
    "structured",
    "organized",
    "concise",
    "explained",
    "explains",
    "simple",
    "easy",
    "thorough",
    "step",
    "examples",
}

CLARITY_NEGATIVE = {
    "confusing",
    "confused",
    "unclear",
    "rushed",
    "vague",
    "disorganized",
    "messy",
    "hard",
    "difficult",
    "lost",
    "complicated",
}

GENERAL_POSITIVE = {"great", "good", "awesome", "excellent", "amazing", "best", "useful"}
GENERAL_NEGATIVE = {"bad", "poor", "boring", "slow", "worst", "waste"}

NEGATIONS = {"not", "no", "never", "hardly", "barely", "wasn't", "didn't", "isn't"}


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z']+", (text or "").lower())


def _aspect_score(
    tokens: list[str],
    pos_words: set[str],
    neg_words: set[str],
    base_rating: int,
) -> float:
    score = float(base_rating)
    for idx, token in enumerate(tokens):
        prev_token = tokens[idx - 1] if idx > 0 else ""
        negated = prev_token in NEGATIONS

        if token in pos_words:
            score += -0.6 if negated else 0.5
        elif token in neg_words:
            score += 0.4 if negated else -0.6

    return round(max(1.0, min(5.0, score)), 2)


def analyze_review_nlp(rating: int, comment: str | None) -> dict:
    tokens = _tokenize(comment or "")

    helpfulness_score = _aspect_score(
        tokens, HELPFULNESS_POSITIVE, HELPFULNESS_NEGATIVE, rating
    )
    clarity_score = _aspect_score(
        tokens, CLARITY_POSITIVE, CLARITY_NEGATIVE, rating
    )

    polarity = (rating - 3) * 0.25
    for idx, token in enumerate(tokens):
        prev_token = tokens[idx - 1] if idx > 0 else ""
        negated = prev_token in NEGATIONS
        is_pos = token in (HELPFULNESS_POSITIVE | CLARITY_POSITIVE | GENERAL_POSITIVE)
        is_neg = token in (HELPFULNESS_NEGATIVE | CLARITY_NEGATIVE | GENERAL_NEGATIVE)

        if is_pos:
            polarity += -0.25 if negated else 0.25
        elif is_neg:
            polarity += 0.2 if negated else -0.25

    overall_score = round(max(-1.0, min(1.0, polarity)), 2)

    if overall_score >= 0.2:
        sentiment_label = "positive"
    elif overall_score <= -0.2:
        sentiment_label = "negative"
    else:
        sentiment_label = "neutral"

    return {
        "sentiment_label": sentiment_label,
        "overall_score": overall_score,
        "helpfulness_score": helpfulness_score,
        "clarity_score": clarity_score,
    }