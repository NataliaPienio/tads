from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import WeightLog
from app.services import pet_service, weight_service


def make_weight(pet, weight_kg=10.0, measured_on=None):
    return weight_service.add_weight(
        pet, {"measured_on": measured_on or date.today(), "weight_kg": weight_kg}
    )


def weight_data(pet, **overrides):
    data = {
        "pet_id": str(pet.id),
        "measured_on": date.today().isoformat(),
        "weight_kg": "12.5",
    }
    data.update(overrides)
    return data


def count_weights():
    return db.session.query(WeightLog).count()


@pytest.mark.parametrize("url", ["/weights/new", "/weights/pet/1/data"])
def test_weight_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_add_weight_saves_measurement(auth_client, pet):
    response = auth_client.post(
        "/weights/new", data=weight_data(pet), follow_redirects=True
    )

    weight = db.session.query(WeightLog).one()
    assert "Dodano pomiar wagi" in response.get_data(as_text=True)
    assert weight.weight_kg == 12.5
    assert weight.pet_id == pet.id


@pytest.mark.parametrize("value", ["0", "-1", "500"])
def test_add_weight_rejects_out_of_range_values(auth_client, pet, value):
    response = auth_client.post("/weights/new", data=weight_data(pet, weight_kg=value))

    assert "Waga musi mieścić się" in response.get_data(as_text=True)
    assert count_weights() == 0


def test_add_weight_requires_value(auth_client, pet):
    response = auth_client.post("/weights/new", data=weight_data(pet, weight_kg=""))

    assert "To pole jest wymagane" in response.get_data(as_text=True)
    assert count_weights() == 0


def test_add_weight_rejects_future_date(auth_client, pet):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = auth_client.post(
        "/weights/new", data=weight_data(pet, measured_on=tomorrow)
    )

    assert "nie może być z przyszłości" in response.get_data(as_text=True)
    assert count_weights() == 0


def test_add_weight_for_other_users_pet_is_rejected(auth_client, pet, other_pet):
    response = auth_client.post("/weights/new", data=weight_data(other_pet))

    assert response.status_code == 200
    assert count_weights() == 0


def test_add_weight_without_pets_redirects_to_add_pet(auth_client):
    response = auth_client.get("/weights/new", follow_redirects=True)

    assert "Najpierw dodaj zwierzaka" in response.get_data(as_text=True)


def test_delete_weight_removes_it(auth_client, pet):
    weight = make_weight(pet)

    response = auth_client.post(f"/weights/{weight.id}/delete")

    assert response.status_code == 302
    assert count_weights() == 0


def test_delete_other_users_weight_returns_404(auth_client, other_pet):
    weight = make_weight(other_pet)

    response = auth_client.post(f"/weights/{weight.id}/delete")

    assert response.status_code == 404
    assert count_weights() == 1


def test_weight_data_is_sorted_by_date(auth_client, pet):
    today = date.today()
    make_weight(pet, 11.0, today - timedelta(days=2))
    make_weight(pet, 13.0, today)
    make_weight(pet, 12.0, today - timedelta(days=1))

    response = auth_client.get(f"/weights/pet/{pet.id}/data")

    assert response.get_json() == {
        "labels": [
            (today - timedelta(days=2)).isoformat(),
            (today - timedelta(days=1)).isoformat(),
            today.isoformat(),
        ],
        "values": [11.0, 12.0, 13.0],
    }


def test_weight_data_of_other_users_pet_returns_404(auth_client, other_pet):
    response = auth_client.get(f"/weights/pet/{other_pet.id}/data")

    assert response.status_code == 404


def test_pet_detail_shows_weight_chart_when_data_exists(auth_client, pet):
    make_weight(pet)

    html = auth_client.get(f"/pets/{pet.id}").get_data(as_text=True)

    assert "weight-chart" in html


def test_deleting_pet_removes_weights(pet):
    make_weight(pet)

    pet_service.delete_pet(pet)

    assert count_weights() == 0