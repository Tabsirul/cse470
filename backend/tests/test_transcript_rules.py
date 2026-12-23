from app.services.transcript_rules import (
    find_grade,
    image_problem,
    verdict,
    verdict_message,
)

# ---------- find_grade ----------

def test_grade_on_the_same_line():
    assert find_grade("CSE470 Software Engineering 3.00 A-", "CSE470") == "A-"


def test_grade_split_over_several_lines():
    text = "CSE470\nSoftware Engineering\n3.00\nB+\nCSE471\nSystem Analysis\n3.00\nA"
    assert find_grade(text, "CSE470") == "B+"


def test_course_code_with_a_space_or_dash_or_lowercase():
    assert find_grade("CSE 470 Software Engineering 3.00 B", "CSE470") == "B"
    assert find_grade("cse-470 Software Engineering 3.00 C+", "CSE470") == "C+"


def test_dash_lookalike_is_fixed():
    assert find_grade("CSE470 Software Engineering 3.00 A\u2212", "CSE470") == "A-"


def test_credit_numbers_are_not_grades():
    assert find_grade("CSE470 Software Engineering 3.00 4.00 B", "CSE470") == "B"


def test_a_lowercase_word_is_not_a_grade():
    assert find_grade("CSE470 Art of a Thing 3.00 B", "CSE470") == "B"


def test_grade_of_another_course_is_not_used():
    text = "CSE220 Data Structures 3.00 A CSE470 Software Engineering 3.00 C"
    assert find_grade(text, "CSE470") == "C"


def test_stops_at_the_next_course_when_the_grade_is_missing():
    text = "CSE470 Software Engineering 3.00 CSE471 System Analysis 3.00 A"
    assert find_grade(text, "CSE470") is None


def test_course_not_on_the_transcript():
    assert find_grade("CSE220 Data Structures 3.00 A", "CSE470") is None


def test_empty_text_and_bad_course_code():
    assert find_grade("", "CSE470") is None
    assert find_grade("CSE470 A", "not a code") is None


# ---------- verdict ----------

def test_verdict_match():
    assert verdict("A", "A") == "match"
    assert verdict("A-", " a- ") == "match"


def test_verdict_mismatch():
    assert verdict("B", "A") == "mismatch"


def test_verdict_not_found():
    assert verdict(None, "A") == "not_found"


def test_messages():
    assert "same as the claimed" in verdict_message("match", "A", "A")
    assert verdict_message("mismatch", "B", "A") == "The transcript shows B, but the tutor claimed A."
    assert "No grade" in verdict_message("not_found", None, "A")


# ---------- image_problem ----------

def test_png_and_jpg_are_fine():
    assert image_problem("scan.png", 1000) is None
    assert image_problem("SCAN.JPG", 1000) is None
    assert image_problem("scan.jpeg", 1000) is None


def test_other_file_types_are_refused():
    assert image_problem("transcript.pdf", 1000) is not None
    assert image_problem(None, 1000) is not None


def test_empty_and_huge_files_are_refused():
    assert image_problem("scan.png", 0) == "The file is empty."
    assert "too big" in image_problem("scan.png", 6 * 1024 * 1024)