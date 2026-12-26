from datetime import date

import pytest

from app.filters import pet_age, plural_pl

TODAY = date(2026, 12, 26)


@pytest.mark.parametrize(
    "birth_date, expected",
    [
        (date(2025, 12, 26), "1 rok"),
        (date(2023, 12, 26), "3 lata"),
        (date(2021, 12, 26), "5 lat"),
        (date(2014, 12, 26), "12 lat"),
        (date(2004, 12, 26), "22 lata"),
        (date(2026, 8, 26), "4 miesiące"),
        (date(2026, 11, 26), "1 miesiąc"),
        (date(2026, 12, 20), "0 miesięcy"),
        (date(2025, 12, 27), "11 miesięcy"),
        (None, "brak danych"),
        (date(2027, 1, 1), "brak danych"),
    ],
)
def test_pet_age(birth_date, expected):
    assert pet_age(birth_date, today=TODAY) == expected


@pytest.mark.parametrize(
    "number, expected",
    [(1, "rok"), (2, "lata"), (5, "lat"), (12, "lat"), (22, "lata"), (112, "lat")],
)
def test_plural_pl(number, expected):
    assert plural_pl(number, "rok", "lata", "lat") == expected