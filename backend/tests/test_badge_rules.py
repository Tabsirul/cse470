from app.services.badge_rules import (
    CourseStats,
    earned_badge,
    next_badge,
    rank_courses,
    requirements,
)


def course(name="Tutor", code="CSE470", points=4.0, grade="A", rating=5.0, reviews=10, sessions=20, tutor_id=1):
    """A tutor's numbers in one course."""
    return CourseStats(tutor_id, name, code, grade, points, rating, reviews, sessions)


# ---------- earned_badge ----------

def test_gold_when_every_gold_rule_is_met():
    assert earned_badge(course(points=3.7, rating=4.5, reviews=5, sessions=10)).tier == "gold"


def test_silver_when_gold_rating_is_missed():
    assert earned_badge(course(rating=4.4)).tier == "silver"


def test_silver_when_gold_needs_more_sessions():
    assert earned_badge(course(sessions=9)).tier == "silver"


def test_silver_when_course_grade_is_below_gold():
    assert earned_badge(course(points=3.3, grade="B+")).tier == "silver"


def test_bronze_when_course_grade_is_below_silver():
    assert earned_badge(course(points=3.0, grade="B")).tier == "bronze"


def test_bronze_with_one_session_and_no_reviews():
    assert earned_badge(course(rating=None, reviews=0, sessions=1)).tier == "bronze"


def test_no_badge_without_a_completed_session():
    assert earned_badge(course(sessions=0)) is None


def test_each_course_gets_its_own_badge():
    # same tutor: strong in CSE470, weaker in CSE220
    cse470 = course(code="CSE470")
    cse220 = course(code="CSE220", points=3.3, grade="B+", rating=4.2, reviews=3, sessions=6)
    assert earned_badge(cse470).tier == "gold"
    assert earned_badge(cse220).tier == "silver"


# ---------- next_badge ----------

def test_next_badges():
    assert next_badge(None).tier == "bronze"
    assert next_badge(earned_badge(course(sessions=1, rating=None, reviews=0))).tier == "silver"
    assert next_badge(earned_badge(course(sessions=5, rating=4.0, reviews=3, points=3.3))).tier == "gold"
    assert next_badge(earned_badge(course())) is None


# ---------- requirements ----------

def test_requirements_show_what_is_missing():
    stats = course(points=3.0, grade="B", sessions=1, rating=3.5, reviews=2)
    silver = next_badge(earned_badge(stats))
    checks = {c["label"]: c for c in requirements(silver, stats)}
    assert checks["Course grade point of 3.3 or more"]["met"] is False
    assert checks["Course grade point of 3.3 or more"]["current"] == "3.00 (B)"
    assert checks["Average rating of 4.0 or more"]["current"] == "3.5"
    assert checks["At least 3 reviews"]["met"] is False
    assert checks["At least 5 completed sessions"]["met"] is False


def test_bronze_only_needs_a_completed_session():
    bronze = next_badge(None)
    labels = [c["label"] for c in requirements(bronze, course())]
    assert labels == ["At least 1 completed session"]


# ---------- rank_courses ----------

def test_rank_by_tier_then_rating_then_sessions():
    gold = course("Gina", tutor_id=1)
    silver_high = course("Sam", rating=4.4, sessions=8, tutor_id=2)
    silver_low = course("Sara", rating=4.1, sessions=30, tutor_id=3)
    nothing = course("Nadia", sessions=0, tutor_id=4)
    order = [s.tutor_name for s, _ in rank_courses([nothing, silver_low, gold, silver_high])]
    assert order == ["Gina", "Sam", "Sara", "Nadia"]


def test_unrated_courses_come_after_rated_ones_in_the_same_tier():
    rated = course("Rated", rating=3.0, reviews=1, sessions=1, tutor_id=1)
    unrated = course("Unrated", rating=None, reviews=0, sessions=4, tutor_id=2)
    assert [s.tutor_name for s, _ in rank_courses([unrated, rated])] == ["Rated", "Unrated"]


def test_one_tutor_can_appear_once_per_course():
    a = course("Gina", code="CSE470")
    b = course("Gina", code="CSE220", points=3.3, grade="B+", rating=4.0, reviews=3, sessions=5)
    ranked = rank_courses([b, a])
    assert [(s.course_code, badge.tier) for s, badge in ranked] == [("CSE470", "gold"), ("CSE220", "silver")]
