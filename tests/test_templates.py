from datetime import date

from app.filters import format_date


def test_index_renders_base_layout(app, client):
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert app.config["APP_NAME"] in html
    assert '<html lang="pl">' in html

def test_flash_message_is_displayed(client):
    with client.session_transaction() as session:
        session["_flashes"] = [("success", "Zapisano zmiany")]

    response = client.get("/")
    html = response.get_data(as_text=True)

    assert "Zapisano zmiany" in html
    assert "alert-success" in html


def test_format_date_returns_polish_format():
    assert format_date(date(2026, 12, 23)) == "23.12.2026"


def test_format_date_handles_none():
    assert format_date(None) == ""