from datetime import date
from decimal import Decimal

import pytest

from app.services import expense_service, stats_service

TODAY = date(2026, 12, 26)


def make_expense(pet, amount, category="karma", spent_on=TODAY):
    return expense_service.create_expense(
        pet,
        {
            "category": category,
            "amount": Decimal(amount),
            "spent_on": spent_on,
            "description": None,
        },
    )


def test_expenses_by_category_sums_and_sorts_descending(user, pet, other_pet):
    make_expense(pet, "10.00", "karma")
    make_expense(pet, "20.00", "karma")
    make_expense(pet, "50.00", "weterynarz")
    make_expense(other_pet, "999.99", "karma")

    result = stats_service.expenses_by_category(user)

    assert result == {
        "labels": ["Weterynarz i leki", "Karma"],
        "values": [50.0, 30.0],
    }


def test_expenses_by_category_is_empty_without_expenses(user):
    assert stats_service.expenses_by_category(user) == {"labels": [], "values": []}


def test_expenses_by_month_groups_within_window(user, pet, other_pet):
    make_expense(pet, "99.00", spent_on=date(2026, 9, 30))
    make_expense(pet, "50.00", spent_on=date(2026, 10, 15))
    make_expense(pet, "20.00", spent_on=date(2026, 11, 1))
    make_expense(pet, "5.50", spent_on=date(2026, 11, 30))
    make_expense(pet, "10.00", spent_on=date(2026, 12, 26))
    make_expense(other_pet, "500.00", spent_on=date(2026, 12, 1))

    result = stats_service.expenses_by_month(user, months=3, today=TODAY)

    assert result == {
        "labels": ["2026-10", "2026-11", "2026-12"],
        "values": [50.0, 25.5, 10.0],
    }


def test_expenses_by_month_fills_empty_months_with_zero(user, pet):
    make_expense(pet, "10.00", spent_on=date(2026, 12, 1))

    result = stats_service.expenses_by_month(user, months=2, today=TODAY)

    assert result == {"labels": ["2026-11", "2026-12"], "values": [0.0, 10.0]}


def test_expense_summary_returns_total_and_current_month(user, pet, other_pet):
    make_expense(pet, "10.00", spent_on=date(2026, 12, 3))
    make_expense(pet, "5.00", spent_on=date(2026, 11, 20))
    make_expense(other_pet, "100.00", spent_on=date(2026, 12, 3))

    summary = stats_service.expense_summary(user, today=TODAY)

    assert summary == {"total_grosze": 1500, "month_grosze": 1000}


def test_expense_summary_without_expenses_is_zero(user):
    summary = stats_service.expense_summary(user, today=TODAY)

    assert summary == {"total_grosze": 0, "month_grosze": 0}


@pytest.mark.parametrize("url", ["/stats/", "/stats/by-category", "/stats/by-month"])
def test_stats_pages_require_login(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_stats_by_category_endpoint_returns_json(auth_client, pet):
    make_expense(pet, "12.00", "zabawki", spent_on=date.today())

    response = auth_client.get("/stats/by-category")

    assert response.get_json() == {"labels": ["Zabawki"], "values": [12.0]}


def test_stats_by_month_endpoint_returns_twelve_months(auth_client):
    response = auth_client.get("/stats/by-month")
    body = response.get_json()

    assert len(body["labels"]) == 12
    assert body["values"] == [0.0] * 12


def test_stats_page_contains_charts(auth_client):
    html = auth_client.get("/stats/").get_data(as_text=True)

    assert "category-chart" in html
    assert "month-chart" in html


def test_charts_script_is_served(client):
    response = client.get("/static/js/charts.js")

    assert response.status_code == 200