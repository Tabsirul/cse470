from app.services.material_rules import (
    MAX_FILE_SIZE,
    can_manage,
    category_problem,
    file_problem,
    file_type_for,
    next_version_number,
    title_problem,
)

PDF = b"%PDF-1.7 rest of the file"
PNG = b"\x89PNG\r\n\x1a\n rest of the file"
JPG = b"\xff\xd8\xff\xe0 rest of the file"


# file_typ

def test_known_types():
    assert file_type_for("notes.pdf") == "application/pdf"
    assert file_type_for("board.png") == "image/png"
    assert file_type_for("page.jpg") == "image/jpeg"
    assert file_type_for("page.jpeg") == "image/jpeg"


def test_type_ignores_capital_letters():
    assert file_type_for("NOTES.PDF") == "application/pdf"


def test_unknown_type():
    assert file_type_for("virus.exe") is None
    assert file_type_for("no_ending") is None


# file problem

def test_good_files_pass():
    assert file_problem("notes.pdf", PDF) is None
    assert file_problem("board.png", PNG) is None
    assert file_problem("page.jpg", JPG) is None


def test_missing_file_name():
    assert file_problem("", PDF) == "Choose a file to upload"


def test_wrong_type_is_refused():
    assert file_problem("slides.docx", b"PK...") == "Only PDF, JPG and PNG files are allowed"


def test_empty_file_is_refused():
    assert file_problem("notes.pdf", b"") == "The file is empty"


def test_file_of_exactly_10_mb_passes():
    data = PDF + b"x" * (MAX_FILE_SIZE - len(PDF))
    assert file_problem("notes.pdf", data) is None


def test_file_over_10_mb_is_refused():
    data = PDF + b"x" * MAX_FILE_SIZE
    assert file_problem("notes.pdf", data) == "The file is larger than 10 MB"


def test_renamed_file_is_refused():
    # a PNG renamed to .pdf would not preview as a PDF
    assert file_problem("notes.pdf", PNG) == "The file content does not match its .pdf ending"


# title and category

def test_titles():
    assert title_problem("CSE470 midterm") is None
    assert title_problem("  ab  ") == "The title must be at least 3 characters"
    assert title_problem("x" * 151) == "The title must be at most 150 characters"


def test_categories():
    assert category_problem("practice_exam") is None
    assert category_problem("lecture_summary") is None
    assert category_problem("handwritten_notes") is None
    assert category_problem("memes") is not None


# versions 

def test_first_version_is_1():
    assert next_version_number([]) == 1


def test_next_version_follows_the_highest():
    assert next_version_number([1, 2, 3]) == 4
    assert next_version_number([3, 1]) == 4


# permissions

def test_uploader_can_manage():
    assert can_manage("student", 7, 7) is True


def test_admin_can_manage_anything():
    assert can_manage("admin", 1, 7) is True


def test_other_users_cannot_manage():
    assert can_manage("student", 8, 7) is False
    assert can_manage("tutor", 8, 7) is False