import datetime
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.llm.client import LLMClient, get_openai_sdk
from app.main import app
from app.models import LLMCall
from app.today import get_today

# A fake OpenAI SDK stands in for the real one, so the REAL LLMClient and the
# real per-request dependency run - only the network call is pretend.

TEA = {
    "amount": "4.50",
    "currency": "GBP",
    "date": "2026-10-21",
    "merchant": "Tea",
    "category": "Food",
    "note": None,
}


def response(text, prompt_tokens=812, completion_tokens=64):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
        ),
    )


def stream(*pieces, prompt_tokens=300, completion_tokens=8):
    for piece in pieces:
        yield SimpleNamespace(
            choices=[SimpleNamespace(delta=SimpleNamespace(content=piece))],
            usage=None,
        )
    yield SimpleNamespace(  # the last chunk: only the token counts
        choices=[],
        usage=SimpleNamespace(
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
        ),
    )


class FakeSDK:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        return self.outcomes.pop(0)


@pytest.fixture
def sdk():
    def _use(*outcomes):
        app.dependency_overrides[get_openai_sdk] = lambda: FakeSDK(*outcomes)

    yield _use
    app.dependency_overrides.pop(get_openai_sdk, None)


def saved(db_session):
    return db_session.scalars(select(LLMCall).order_by(LLMCall.id)).all()


# --- Recording ------------------------------------------------------------------


def test_each_ai_call_is_saved_with_user_route_and_tokens(client, sdk, db_session):
    sdk(response(json.dumps({"expenses": [TEA]})))

    assert client.post("/parse/text", json={"text": "4.50 tea"}).status_code == 200

    [row] = saved(db_session)
    assert row.user_id == 1  # `client` is user 1: IDs restart in every test
    assert row.feature == "/parse/text"
    assert row.model == get_settings().OPENAI_MODEL
    assert (row.input_tokens, row.output_tokens) == (812, 64)


def test_calls_are_saved_even_when_the_request_then_fails(client, sdk, db_session):
    # Two unusable replies (the first try, then the one retry): the route
    # answers 502, but both calls happened and both cost money.
    sdk(response('{"nonsense": 1}'), response('{"nonsense": 2}'))

    assert client.post("/parse/text", json={"text": "4.50 tea"}).status_code == 502

    assert len(saved(db_session)) == 2


def test_a_week_is_saved_under_the_route_pattern_not_its_address(
    client, sdk, db_session, make_expense
):
    app.dependency_overrides[get_today] = lambda: datetime.date(2026, 11, 11)
    make_expense(amount="12.00", date="2026-11-04")
    sdk(stream("A calm ", "week."))

    response = client.get(
        "/insights/weekly/2026-11-02/summary", params={"month": "2026-11"}
    )
    app.dependency_overrides.pop(get_today)

    assert response.status_code == 200
    [row] = saved(db_session)
    assert row.feature == "/insights/weekly/{week_start}/summary"
    assert (row.input_tokens, row.output_tokens) == (300, 8)


def test_failing_to_save_usage_never_fails_the_users_request():
    def broken_hook(model, input_tokens, output_tokens):
        raise RuntimeError("database down")

    client = LLMClient(FakeSDK(response('{"ok": true}')), "m", on_usage=broken_hook)

    assert client.complete("Reply in JSON.", "hi") == '{"ok": true}'


# --- The report -----------------------------------------------------------------


@pytest.fixture
def admin(monkeypatch):
    monkeypatch.setattr(get_settings(), "ADMIN_EMAIL", "Me@Example.com ")


def add_call(db_session, user_id, feature, model, tokens_in, tokens_out, when):
    db_session.add(
        LLMCall(
            user_id=user_id,
            feature=feature,
            model=model,
            input_tokens=tokens_in,
            output_tokens=tokens_out,
            created_at=when,
        )
    )
    db_session.commit()


def test_the_report_sums_tokens_in_sql_and_prices_them_in_code(
    client, admin, db_session, make_user
):
    friend = make_user(email="friend@example.com")
    dec = datetime.datetime(2026, 12, 2, 15, tzinfo=datetime.UTC)
    add_call(db_session, 1, "/parse/text", "gpt-4o-mini", 1_000_000, 0, dec)
    add_call(db_session, 1, "/parse/text", "gpt-4o-mini", 0, 1_000_000, dec)
    add_call(db_session, friend.id, "/insights/ask", "gpt-4o-mini", 2_000_000, 0, dec)
    add_call(db_session, None, "/parse/text", "gpt-4o-mini", 100_000, 0, dec)
    add_call(db_session, 1, "/parse/text", "mystery-model", 5, 5, dec)
    # Last month, and 1 second before December in UTC: not counted.
    nov = datetime.datetime(2026, 11, 30, 23, 59, 59, tzinfo=datetime.UTC)
    add_call(db_session, 1, "/parse/text", "gpt-4o-mini", 9_999_999, 0, nov)

    report = client.get("/admin/usage", params={"month": "2026-12"}).json()

    assert report["calls"] == 5
    assert report["input_tokens"] == 3_100_005
    # $0.15 + $0.60 + $0.30 + $0.015; the mystery model has no price yet.
    assert report["cost_usd"] == "1.0650"
    assert report["unpriced_models"] == ["mystery-model"]
    by_feature = {(line["name"], line["model"]): line for line in report["by_feature"]}
    assert by_feature[("/parse/text", "gpt-4o-mini")]["calls"] == 3
    assert by_feature[("/parse/text", "gpt-4o-mini")]["cost_usd"] == "0.7650"
    assert by_feature[("/parse/text", "mystery-model")]["cost_usd"] is None
    by_user = {line["name"]: line for line in report["by_user"] if line["cost_usd"]}
    assert by_user["me@example.com"]["cost_usd"] == "0.7500"
    assert by_user["friend@example.com"]["cost_usd"] == "0.3000"
    assert by_user["deleted account"]["cost_usd"] == "0.0150"
    assert report["by_feature"][0]["name"] == "/parse/text"  # most expensive first


def test_an_empty_month_is_all_zeros(client, admin):
    report = client.get("/admin/usage", params={"month": "2026-12"}).json()

    assert report["calls"] == 0
    assert report["cost_usd"] == "0"
    assert report["by_feature"] == []


def test_deleting_an_account_keeps_its_usage_but_not_who_it_was(
    client, admin, db_session, make_user, client_for
):
    friend = make_user(email="friend@example.com")
    now = datetime.datetime.now(datetime.UTC)
    add_call(db_session, friend.id, "/parse/text", "gpt-4o-mini", 1_000_000, 0, now)

    gone = client_for(friend).request("DELETE", "/auth/me", json={"confirm": "DELETE"})

    assert gone.status_code == 204
    [row] = saved(db_session)
    db_session.refresh(row)
    assert row.user_id is None


# --- Who may see it ---------------------------------------------------------------


@pytest.mark.parametrize("admin_email", [None, "someone-else@example.com"])
def test_anyone_but_the_admin_gets_404(client, monkeypatch, admin_email):
    monkeypatch.setattr(get_settings(), "ADMIN_EMAIL", admin_email)

    response = client.get("/admin/usage", params={"month": "2026-12"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}  # same as a missing page


def test_the_admin_email_matches_ignoring_case_and_spaces(client, admin):
    assert client.get("/admin/usage", params={"month": "2026-12"}).status_code == 200
