import pytest
import requests

from app.services.http_client import USER_AGENT, ExternalServiceError, get_json
from tests.http_fakes import FakeResponse, install_fake_get


def test_get_json_returns_parsed_body(monkeypatch):
    install_fake_get(monkeypatch, FakeResponse({"ok": True}))

    assert get_json("https://example.test/api") == {"ok": True}


def test_get_json_returns_none_for_404(monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(status_code=404))

    assert get_json("https://example.test/api") is None


@pytest.mark.parametrize("status", [401, 429, 500, 503])
def test_get_json_raises_for_error_status(monkeypatch, status):
    install_fake_get(monkeypatch, FakeResponse(status_code=status))

    with pytest.raises(ExternalServiceError):
        get_json("https://example.test/api")


@pytest.mark.parametrize("error", [requests.Timeout(), requests.ConnectionError()])
def test_get_json_raises_on_network_errors(monkeypatch, error):
    install_fake_get(monkeypatch, error)

    with pytest.raises(ExternalServiceError):
        get_json("https://example.test/api")


def test_get_json_raises_on_invalid_json(monkeypatch):
    install_fake_get(monkeypatch, FakeResponse(json_error=True))

    with pytest.raises(ExternalServiceError):
        get_json("https://example.test/api")


def test_get_json_sends_user_agent_timeout_and_custom_headers(monkeypatch):
    fake = install_fake_get(monkeypatch, FakeResponse([]))

    get_json("https://example.test/api", params={"q": "x"}, headers={"x-api-key": "k"})

    call = fake.calls[0]
    assert call["headers"]["User-Agent"] == USER_AGENT
    assert call["headers"]["x-api-key"] == "k"
    assert call["params"] == {"q": "x"}
    assert call["timeout"] is not None