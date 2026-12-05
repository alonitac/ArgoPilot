import httpx

from tests.conftest import daily_body

URL = "/v1/forecast?lat=31.25&lon=34.79&days=7"


def assert_problem(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code


def test_returns_requested_number_of_days(client, provider):
    response = client.get("/v1/forecast?lat=31.25&lon=34.79&days=3")

    assert response.status_code == 200
    body = response.json()
    assert len(body["days"]) == 3
    assert set(body["days"][0]) == {"date", "et0_mm", "rain_mm"}


def test_success_body_shape(client, provider):
    body = client.get(URL).json()

    assert body["lat"] == 31.25
    assert body["lon"] == 34.79
    assert body["source"] == "open-meteo"
    assert body["stale"] is False
    assert body["fetched_at"].endswith("Z")
    assert len(body["days"]) == 7
    assert body["days"][0] == {"date": "2026-12-05", "et0_mm": 3.1, "rain_mm": 0.0}


def test_invalid_coordinates_and_days_return_422(client, provider):
    for query in [
        "lat=91&lon=0&days=1",
        "lat=-91&lon=0&days=1",
        "lat=0&lon=181&days=1",
        "lat=0&lon=0&days=0",
        "lat=0&lon=0&days=8",
    ]:
        assert_problem(client.get(f"/v1/forecast?{query}"), 422, "VALIDATION")
    assert provider.calls == 0


def test_fresh_forecast_does_not_call_provider_again(client, provider, clock):
    client.get(URL)
    clock.t += 60

    response = client.get(URL)

    assert response.status_code == 200
    assert provider.calls == 1


def test_same_0_1_degree_cell_shares_one_forecast(client, provider):
    client.get("/v1/forecast?lat=31.25&lon=34.79&days=7")

    response = client.get("/v1/forecast?lat=31.21&lon=34.71&days=7")

    assert response.status_code == 200
    assert provider.calls == 1


def test_expired_forecast_calls_provider_again(client, provider, clock):
    client.get(URL)
    clock.t += 3 * 3600 + 1

    response = client.get(URL)

    assert response.status_code == 200
    assert response.json()["stale"] is False
    assert provider.calls == 2


def test_provider_failure_serves_last_forecast_as_stale(client, provider, clock):
    first = client.get(URL).json()
    clock.t += 4 * 3600
    provider.script = [httpx.Response(500)] * 3  # first try + 2 retries all fail

    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["stale"] is True
    assert body["days"] == first["days"]


def test_provider_failure_without_earlier_forecast_returns_503(client, provider):
    provider.script = [httpx.Response(500)] * 3

    response = client.get(URL)

    assert_problem(response, 503, "UNAVAILABLE")
    assert response.headers["retry-after"]


def test_forecast_older_than_max_stale_is_not_served(client, provider, clock):
    client.get(URL)
    clock.t += 86400 + 1
    provider.script = [httpx.Response(500)] * 3

    assert_problem(client.get(URL), 503, "UNAVAILABLE")


def test_retries_twice_before_giving_up(client, provider):
    provider.script = [httpx.Response(500), httpx.Response(500)]

    response = client.get(URL)

    assert response.status_code == 200
    assert response.json()["stale"] is False
    assert provider.calls == 3


def test_timeout_is_a_provider_failure(client, provider):
    provider.script = [httpx.ReadTimeout("slow")] * 3

    assert_problem(client.get(URL), 503, "UNAVAILABLE")
    assert provider.calls == 3


def test_provider_returning_fewer_days_is_rejected(client, provider):
    provider.script = [httpx.Response(200, json=daily_body(days=5))] * 3

    assert_problem(client.get(URL), 503, "UNAVAILABLE")


def test_provider_null_value_never_becomes_zero(client, provider):
    bad = daily_body()
    bad["daily"]["precipitation_sum"][2] = None
    provider.script = [httpx.Response(200, json=bad)] * 3

    response = client.get(URL)

    assert_problem(response, 503, "UNAVAILABLE")
