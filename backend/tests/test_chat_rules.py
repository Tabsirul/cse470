from app.services.chat_rules import (
    MAX_LENGTH,
    UNREADABLE,
    decrypt,
    encrypt,
    make_key,
    message_problem,
    pair_for,
    preview,
)

KEY = make_key("test-secret")


# ---------- message_problem ----------

def test_normal_message_is_fine():
    assert message_problem("See you at 5 in the library") is None


def test_empty_or_spaces_only_is_refused():
    assert message_problem("") == "Message cannot be empty"
    assert message_problem("   \n ") == "Message cannot be empty"


def test_too_long_is_refused():
    assert message_problem("a" * MAX_LENGTH) is None
    assert message_problem("a" * (MAX_LENGTH + 1)).startswith("Message is too long")


# ---------- encryption ----------

def test_encrypt_then_decrypt_gives_the_same_text():
    text = "Meet link: https://meet.example.com/abc ✓"
    assert decrypt(encrypt(text, KEY), KEY) == text


def test_stored_text_is_not_readable():
    token = encrypt("my secret plan", KEY)
    assert "secret" not in token and token != "my secret plan"


def test_same_text_encrypts_differently_each_time():
    assert encrypt("hello", KEY) != encrypt("hello", KEY)


def test_wrong_key_cannot_read_it():
    token = encrypt("hello", KEY)
    assert decrypt(token, make_key("another-secret")) == UNREADABLE


def test_damaged_text_cannot_be_read():
    assert decrypt("not-a-real-token", KEY) == UNREADABLE


def test_key_is_the_same_for_the_same_secret():
    assert make_key("abc") == make_key("abc") != make_key("abd")


# ---------- pair_for and preview ----------

def test_pair_is_always_student_then_tutor():
    assert pair_for("student", 5, 9) == (5, 9)
    assert pair_for("tutor", 9, 5) == (5, 9)


def test_preview_shortens_long_messages():
    assert preview("short") == "short"
    assert preview("a" * 100) == "a" * 57 + "..."
    assert preview("two\nlines") == "two lines"
