from app.services.map_rules import availability_label


def test_no_rooms_to_book():
    assert availability_label(0, 0) == "No rooms to book"


def test_some_rooms_free():
    assert availability_label(2, 6) == "2 of 6 rooms free"


def test_all_rooms_free():
    assert availability_label(4, 4) == "4 of 4 rooms free"


def test_all_rooms_taken():
    assert availability_label(0, 4) == "Full (0 of 4 rooms free)"


def test_free_count_cannot_be_more_than_the_total():
    assert availability_label(9, 6) == "6 of 6 rooms free"


def test_negative_free_count_counts_as_full():
    assert availability_label(-1, 4) == "Full (0 of 4 rooms free)"