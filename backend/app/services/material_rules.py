"""Small F3 rule"""

from pathlib import PurePath

CATEGORIES = ("practice_exam", "lecture_summary", "handwritten_notes")

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# file ending 88888 the file type store and send back to the browser
FILE_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}

# the first bytes every real file of that type starts with
SIGNATURES = {
    "application/pdf": b"%PDF",
    "image/jpeg": b"\xff\xd8\xff",
    "image/png": b"\x89PNG\r\n\x1a\n",
}


def file_extension(file_name: str) -> str:
    """'Notes.PDF' -> '.pdf'"""
    return PurePath(file_name or "").suffix.lower()


def file_type_for(file_name: str) -> str | None:
    """The stored file type for this name, or None if we do not accept it."""
    return FILE_TYPES.get(file_extension(file_name))


def title_problem(title: str) -> str | None:
    title = (title or "").strip()
    if len(title) < 3:
        return "The title must be at least 3 characters"
    if len(title) > 150:
        return "The title must be at most 150 characters"
    return None


def category_problem(category: str) -> str | None:
    if category not in CATEGORIES:
        return "Choose a category: practice exam, lecture summary or handwritten notes"
    return None


def file_problem(file_name: str, data: bytes) -> str | None:
    """Why this upload cannot be accepted, or None if it is fine."""
    if not file_name:
        return "Choose a file to upload"
    file_type = file_type_for(file_name)
    if file_type is None:
        return "Only PDF, JPG and PNG files are allowed"
    if len(data) == 0:
        return "The file is empty"
    if len(data) > MAX_FILE_SIZE:
        return "The file is larger than 10 MB"
    if not data.startswith(SIGNATURES[file_type]):
        return f"The file content does not match its {file_extension(file_name)} ending"
    return None


def next_version_number(existing: list[int]) -> int:
    """[1, 2] -> 3. A material with no versions yet starts at 1."""
    return max(existing, default=0) + 1


def can_manage(user_role: str, user_id: int, uploader_id: int) -> bool:
    """Only the uploader or an admin may edit, add versions to, or delete a material."""
    return user_role == "admin" or user_id == uploader_id