from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Expense
from app.services import expense_service, pet_service
from app.services.expense_service import to_grosze


def make_expense(pet, amount="10.00", category="karma", spent_on=None, description=None):
    return expense_service.create_expense(
        pet,
        {
            "category": category,
            "amount": Decimal(amount),
            "spent_on": spent_on or date.today(),
            "description": description,
        },
    )


def expense_data(pet, **overrides):
    data = {
        "pet_id": str(pet.id),
        "category": "karma",
        "amount": "49.99",
        "spent_on": date.today().isoformat(),
        "description": "Karma sucha",
    }
    data.update(overrides)
    return data


def count_expenses():
    return db.session.query(Expense).count()


@pytest.mark.parametrize(
    "amount, expected",
    [
        (Decimal("12.5"), 1250),
        (Decimal("0.01"), 1),
        (Decimal("12.345"), 1235),
        (Decimal("100"), 10000),
    ],
)
def test_to_grosze(amount, expected):
    assert to_grosze(amount) == expected


def test_expense_amount_property_returns_decimal():
    assert Expense(amount_grosze=1250).amount == Decimal("12.5")


@pytest.mark.parametrize("url", ["/expenses/", "/expenses/new"])
def test_expense_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_create_expense_stores_amount_in_grosze(auth_client, pet):
    response = auth_client.post(
        "/expenses/new", data=expense_data(pet), follow_redirects=True
    )

    expense = db.session.query(Expense).one()
    assert "Dodano wydatek" in response.get_data(as_text=True)
    assert expense.amount_grosze == 4999
    assert expense.category == "karma"
    assert expense.pet_id == pet.id


@pytest.mark.parametrize("value", ["0", "-5"])
def test_create_expense_rejects_non_positive_amount(auth_client, pet, value):
    response = auth_client.post("/expenses/new", data=expense_data(pet, amount=value))

    assert "Podaj kwotę" in response.get_data(as_text=True)
    assert count_expenses() == 0


def test_create_expense_rejects_future_date(auth_client, pet):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    response = auth_client.post(
        "/expenses/new", data=expense_data(pet, spent_on=tomorrow)
    )

    assert "nie może być z przyszłości" in response.get_data(as_text=True)
    assert count_expenses() == 0


def test_create_expense_for_other_users_pet_is_rejected(auth_client, pet, other_pet):
    response = auth_client.post("/expenses/new", data=expense_data(other_pet))

    assert response.status_code == 200
    assert count_expenses() == 0

def test_list_shows_only_own_expenses_and_total(auth_client, pet, other_pet):
    make_expense(pet, "10.00", description="Moja karma")
    make_expense(pet, "25.50")
    make_expense(other_pet, "99.00", description="Cudze wydatki")

    html = auth_client.get("/expenses/").get_data(as_text=True)

    assert "Moja karma" in html
    assert "Cudze wydatki" not in html
    assert "35,50 zł" in html


def test_edit_expense_updates_amount(auth_client, pet):
    expense = make_expense(pet, "10.00")

    response = auth_client.post(
        f"/expenses/{expense.id}/edit",
        data=expense_data(pet, amount="20.25"),
        follow_redirects=True,
    )

    assert "Zapisano zmiany" in response.get_data(as_text=True)
    assert expense.amount_grosze == 2025


def test_edit_other_users_expense_returns_404(auth_client, pet, other_pet):
    expense = make_expense(other_pet, "10.00")

    response = auth_client.post(
        f"/expenses/{expense.id}/edit", data=expense_data(pet, amount="1.00")
    )

    assert response.status_code == 404
    assert expense.amount_grosze == 1000


def test_delete_expense_removes_it(auth_client, pet):
    expense = make_expense(pet)

    response = auth_client.post(f"/expenses/{expense.id}/delete")

    assert response.status_code == 302
    assert count_expenses() == 0


def test_delete_other_users_expense_returns_404(auth_client, other_pet):
    expense = make_expense(other_pet)

    response = auth_client.post(f"/expenses/{expense.id}/delete")

    assert response.status_code == 404
    assert count_expenses() == 1


def test_deleting_pet_removes_expenses(pet):
    make_expense(pet)

    pet_service.delete_pet(pet)

    assert count_expenses() == 0