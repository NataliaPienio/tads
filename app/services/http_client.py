import requests

TIMEOUT_SECONDS = 5
USER_AGENT = "PetPlanner/1.0 (projekt zaliczeniowy)"


class ExternalServiceError(Exception):
    pass


def get_json(url, params=None, headers=None):
    merged_headers = {"User-Agent": USER_AGENT, **(headers or {})}
    try:
        response = requests.get(
            url, params=params, headers=merged_headers, timeout=TIMEOUT_SECONDS
        )
    except requests.RequestException as error:
        raise ExternalServiceError("Usługa zewnętrzna jest niedostępna.") from error
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ExternalServiceError(
            f"Usługa zewnętrzna zwróciła status {response.status_code}."
        )
    try:
        return response.json()
    except ValueError as error:
        raise ExternalServiceError("Nieprawidłowa odpowiedź usługi zewnętrznej.") from error