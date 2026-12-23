from app.config import normalize_database_url


def test_postgres_scheme_is_replaced():
    url = normalize_database_url("postgres://u:p@host/db")

    assert url == "postgresql://u:p@host/db"


def test_postgresql_scheme_is_unchanged():
    url = normalize_database_url("postgresql://u:p@host/db")

    assert url == "postgresql://u:p@host/db"


def test_none_is_returned_as_none():
    assert normalize_database_url(None) is None