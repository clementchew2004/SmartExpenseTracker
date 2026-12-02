import pytest

from app.llm.client import get_llm_client
from app.main import app
from app.rate_limit import DAY, MINUTE, RateLimited, RateLimiter, in_words

# --- The limiter on its own, with a fake clock (no waiting a real day) ---------


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def limiter(clock):
    return RateLimiter(clock=clock)


def test_ten_a_minute_then_wait_until_the_oldest_is_a_minute_old(limiter, clock):
    for _ in range(10):
        limiter.hit(1)
        clock.now += 1  # calls at 1000, 1001, ... 1009

    with pytest.raises(RateLimited) as refused:
        limiter.hit(1)  # at 1010: the call from 1000 turns 60 s old at 1060
    assert refused.value.retry_after == 50

    clock.now = 1060
    limiter.hit(1)  # one has aged out: allowed again


def test_a_hundred_a_day(limiter, clock):
    for _ in range(100):
        limiter.hit(1)
        clock.now += 10 * MINUTE  # spread out: never 10 in a minute

    with pytest.raises(RateLimited) as refused:
        limiter.hit(1)
    # The first call was 1000 minutes ago; it turns a day old in 440 minutes.
    assert refused.value.retry_after == DAY - 1000 * MINUTE


def test_a_refused_call_is_not_counted(limiter, clock):
    for _ in range(10):
        limiter.hit(1)
    for _ in range(5):  # hammering while blocked...
        with pytest.raises(RateLimited):
            limiter.hit(1)

    clock.now += MINUTE
    limiter.hit(1)  # ...doesn't push the unblock time further away


def test_each_user_has_their_own_allowance(limiter):
    for _ in range(10):
        limiter.hit(1)

    limiter.hit(2)  # user 1 being blocked doesn't touch user 2
    with pytest.raises(RateLimited):
        limiter.hit(1)


@pytest.mark.parametrize(
    ("seconds", "words"),
    [(50, "50 seconds"), (119, "119 seconds"), (150, "3 minutes"), (26400, "8 hours")],
)
def test_waits_in_words(seconds, words):
    assert in_words(seconds) == words


# --- On the routes ------------------------------------------------------------


class CountingLLM:
    """Every call 'reads' the same bubble tea; counts how often it was asked."""

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, system_prompt, user_message):
        self.calls += 1
        return (
            '{"expenses": [{"amount": "4.50", "currency": "GBP", "date": '
            '"2026-10-21", "merchant": "Tea", "category": "Food", "note": null}]}'
        )


@pytest.fixture
def llm():
    fake = CountingLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


def parse(client):
    return client.post("/parse/text", json={"text": "4.50 tea"})


def test_the_eleventh_parse_in_a_minute_gets_429_and_no_ai_call(client, llm):
    for _ in range(10):
        assert parse(client).status_code == 200

    response = parse(client)

    assert response.status_code == 429
    assert response.headers["retry-after"].isdigit()
    assert response.json()["detail"].startswith("You're going a bit fast")
    assert llm.calls == 10  # the refused one never reached the (paid) AI


def test_one_busy_user_does_not_block_another(client, llm, make_user, client_for):
    for _ in range(10):
        parse(client)
    assert parse(client).status_code == 429

    friend = client_for(make_user(email="friend@example.com"))
    assert parse(friend).status_code == 200


def test_asking_counts_too(client, rate_limiter):
    for _ in range(10):
        rate_limiter.hit(1)  # `client` is user 1: IDs restart in every test

    response = client.post("/insights/ask", json={"question": "How much on food?"})

    assert response.status_code == 429


def test_free_routes_are_never_limited(client, rate_limiter):
    for _ in range(10):
        rate_limiter.hit(1)

    assert (
        client.get("/insights/weekly", params={"month": "2026-11"}).status_code == 200
    )
    assert client.get("/expenses").status_code == 200
