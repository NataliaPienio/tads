import requests


class FakeResponse:
    def __init__(self, data=None, status_code=200, json_error=False):
        self.data = data
        self.status_code = status_code
        self.json_error = json_error

    def json(self):
        if self.json_error:
            raise ValueError("niepoprawny JSON")
        return self.data


class FakeGet:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, params=None, headers=None, timeout=None):
        self.calls.append(
            {"url": url, "params": params, "headers": headers, "timeout": timeout}
        )
        if len(self.responses) > 1:
            response = self.responses.pop(0)
        else:
            response = self.responses[0]
        if isinstance(response, Exception):
            raise response
        return response


def install_fake_get(monkeypatch, *responses):
    fake = FakeGet(*responses)
    monkeypatch.setattr(requests, "get", fake)
    return fake