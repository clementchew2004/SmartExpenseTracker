import pytest


def test_monthly_totals_sum_per_category(client, make_expense):
    make_expense(amount="4.50", category="Food", date="2026-10-15")
    make_expense(amount="3.20", category="Food", date="2026-10-20")
    make_expense(amount="2.80", category="Transport", date="2026-10-03")

    response = client.get("/stats/monthly", params={"month": "2026-10"})

    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-10",
        "totals": {"GBP": {"Food": "7.70", "Transport": "2.80"}},
        "currency_totals": {"GBP": "10.50"},
    }


def test_monthly_totals_keep_currencies_separate(client, make_expense):
    make_expense(amount="4.50", currency="GBP", category="Food")
    make_expense(amount="12.00", currency="MYR", category="Food")

    response = client.get("/stats/monthly", params={"month": "2026-10"})

    assert response.json()["totals"] == {
        "GBP": {"Food": "4.50"},
        "MYR": {"Food": "12.00"},
    }
    # One total per currency, never added together.
    assert response.json()["currency_totals"] == {"GBP": "4.50", "MYR": "12.00"}


def test_monthly_totals_only_include_that_month(client, make_expense):
    make_expense(amount="1.00", date="2026-09-30")
    make_expense(amount="2.00", date="2026-10-01")
    make_expense(amount="3.00", date="2026-10-31")
    make_expense(amount="4.00", date="2026-11-01")

    response = client.get("/stats/monthly", params={"month": "2026-10"})

    assert response.json()["totals"] == {"GBP": {"Food": "5.00"}}


def test_monthly_totals_december_rolls_over_to_january(client, make_expense):
    make_expense(amount="1.00", date="2026-12-31")
    make_expense(amount="2.00", date="2027-01-01")

    response = client.get("/stats/monthly", params={"month": "2026-12"})

    assert response.json()["totals"] == {"GBP": {"Food": "1.00"}}


def test_monthly_totals_empty_month(client):
    response = client.get("/stats/monthly", params={"month": "2026-08"})

    assert response.status_code == 200
    assert response.json() == {"month": "2026-08", "totals": {}, "currency_totals": {}}


@pytest.mark.parametrize("bad_month", ["2026-13", "october", "2026/10"])
def test_monthly_totals_reject_bad_month(client, bad_month):
    response = client.get("/stats/monthly", params={"month": bad_month})

    assert response.status_code == 422
    assert response.json()["detail"] == "month must be in YYYY-MM format, e.g. 2026-10"


def test_monthly_totals_require_month(client):
    response = client.get("/stats/monthly")

    assert response.status_code == 422


# --- /stats/daily: the Expenses list's day totals and month total ---------------


def test_daily_totals_per_day_newest_first(client, make_expense):
    make_expense(amount="4.50", date="2026-10-15")
    make_expense(amount="3.20", date="2026-10-15", category="Transport")
    make_expense(amount="2.80", date="2026-10-03")

    response = client.get("/stats/daily", params={"month": "2026-10"})

    assert response.status_code == 200
    assert response.json() == {
        "month": "2026-10",
        "days": [
            {"date": "2026-10-15", "totals": {"GBP": "7.70"}},
            {"date": "2026-10-03", "totals": {"GBP": "2.80"}},
        ],
        "currency_totals": {"GBP": "10.50"},
    }


def test_daily_totals_keep_currencies_separate(client, make_expense):
    make_expense(amount="4.50", currency="GBP", date="2026-10-15")
    make_expense(amount="12.00", currency="MYR", date="2026-10-15")

    body = client.get("/stats/daily", params={"month": "2026-10"}).json()

    # Same day, two currencies: two totals, never added together.
    assert body["days"] == [
        {"date": "2026-10-15", "totals": {"GBP": "4.50", "MYR": "12.00"}}
    ]
    assert body["currency_totals"] == {"GBP": "4.50", "MYR": "12.00"}


def test_daily_totals_follow_the_category_filter(client, make_expense):
    make_expense(amount="4.50", category="Food", date="2026-10-15")
    make_expense(amount="3.20", category="Transport", date="2026-10-15")
    make_expense(amount="9.99", category="Transport", date="2026-10-03")

    body = client.get(
        "/stats/daily", params={"month": "2026-10", "category": "Food"}
    ).json()

    # The totals match the filtered list on screen, not the whole month.
    assert body["days"] == [{"date": "2026-10-15", "totals": {"GBP": "4.50"}}]
    assert body["currency_totals"] == {"GBP": "4.50"}


def test_daily_totals_only_include_that_month(client, make_expense):
    make_expense(amount="1.00", date="2026-09-30")
    make_expense(amount="2.00", date="2026-10-31")
    make_expense(amount="4.00", date="2026-11-01")

    body = client.get("/stats/daily", params={"month": "2026-10"}).json()

    assert body["days"] == [{"date": "2026-10-31", "totals": {"GBP": "2.00"}}]


def test_daily_totals_empty_month(client):
    response = client.get("/stats/daily", params={"month": "2026-08"})

    assert response.json() == {"month": "2026-08", "days": [], "currency_totals": {}}


def test_daily_totals_are_only_yours(client, make_expense, make_user, client_for):
    make_expense(amount="4.50", date="2026-10-15")
    friend = client_for(make_user(email="friend@example.com"))

    body = friend.get("/stats/daily", params={"month": "2026-10"}).json()

    assert body["days"] == []


@pytest.mark.parametrize(
    "params", [{"month": "2026-13"}, {"month": "2026-10", "category": "Snacks"}, {}]
)
def test_daily_totals_reject_bad_input(client, params):
    assert client.get("/stats/daily", params=params).status_code == 422
