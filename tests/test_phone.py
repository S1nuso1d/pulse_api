import pytest

from app.utils.phone import normalize_phone


@pytest.mark.parametrize(
    "raw",
    [
        "+79990000001",
        "79990000001",
        "89990000001",
        "9990000001",
        "+7 (999) 000-00-01",
        "8-999-000-00-01",
        " 79990000001",
    ],
)
def test_russian_formats_collapse_to_one_number(raw):
    assert normalize_phone(raw) == "+79990000001"


def test_international_number_is_kept():
    assert normalize_phone("+44 20 7946 0958") == "+442079460958"
    assert normalize_phone("442079460958") == "+442079460958"


@pytest.mark.parametrize("raw", ["", "abc", "123", "+7999abc0001", "1" * 16, "+", "7999000000a"])
def test_invalid_numbers_are_rejected(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)
