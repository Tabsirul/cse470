"""Rules for reading grades out of the text an OCR scan found. No database here, so they are easy to test."""

import re
from pathlib import Path

from app.services.grade_rules import GRADE_POINTS

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
IMAGE_TYPES = (".png", ".jpg", ".jpeg")
LOOK_AHEAD = 8  # how many words after the course code we search for a grade


def image_problem(file_name: str | None, size: int) -> str | None:
    """Why this upload cannot be used, or None if it is fine."""
    if Path(file_name or "").suffix.lower() not in IMAGE_TYPES:
        return "Please upload a PNG or JPG image of the transcript."
    if size == 0:
        return "The file is empty."
    if size > MAX_IMAGE_SIZE:
        return "The image is too big (5 MB at most)."
    return None


def clean_text(text: str) -> str:
    """OCR often turns a minus sign into a longer dash. Make them all a normal '-'."""
    for dash in ("\u2212", "\u2013", "\u2014"):
        text = text.replace(dash, "-")
    return text


def find_grade(text: str, course_code: str) -> str | None:
    """The letter grade written after this course code in the text, or None if we cannot find one."""
    match = re.fullmatch(r"([A-Za-z]+)(\d+)", course_code.strip())
    if match is None:
        return None
    letters, digits = match.group(1), match.group(2)

    # "CSE 470" and "cse-470" both become "CSE470"
    text = re.sub(rf"\b{letters}\s*-?\s*{digits}\b", f"{letters}{digits}".upper(), clean_text(text), flags=re.I)
    words = text.split()

    for index, word in enumerate(words):
        if word != f"{letters}{digits}".upper():
            continue
        for candidate in words[index + 1 : index + 1 + LOOK_AHEAD]:
            if re.fullmatch(r"[A-Za-z]{2,4}\d{3}", candidate):
                break  # we reached the next course, so this course had no readable grade
            if candidate in GRADE_POINTS:
                return candidate
    return None


def verdict(found_grade: str | None, claimed_grade: str) -> str:
    """match / mismatch / not_found"""
    if found_grade is None:
        return "not_found"
    if found_grade == claimed_grade.strip().upper():
        return "match"
    return "mismatch"


def verdict_message(result: str, found_grade: str | None, claimed_grade: str) -> str:
    if result == "match":
        return f"The transcript shows {found_grade}, the same as the claimed grade."
    if result == "mismatch":
        return f"The transcript shows {found_grade}, but the tutor claimed {claimed_grade}."
    return "No grade for this course was found in the image. Try a clearer image."