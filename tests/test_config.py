import pytest

from app.config import normalize_database_url


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("sqlite:///petplanner.db", "sqlite:///petplanner.db"),
        (None, None),
    ],
)
def test_normalize_database_url(raw, expected):
    assert normalize_database_url(raw) == expected