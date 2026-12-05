import httpx

from tests.conftest import PLOT_ID, forecast_body

PLAN = f"/v1/plots/{PLOT_ID}/plan"
REGISTRY_PLOT = "http://registry.test/v1/plots/" + PLOT_ID
WEATHER = "http://weather.test/v1/forecast"


def assert_problem(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code
    return body


def test_plan_has_seven_days_with_required_fields(client, upstreams):
    response = client.get(PLAN)

    assert response.status_code == 200
    body = response.json()
    assert body["plot_id"] == PLOT_ID
    assert len(body["days"]) == 7
    assert set(body["days"][0]) == {
        "date", "et0_mm", "kc", "litres", "run_minutes", "stale", "bucket_level_mm",
    }


def test_days_parameter_limits_the_plan(client, upstreams):
    assert len(client.get(PLAN + "?days=3").json()["days"]) == 3


def test_bad_days_return_422(client, upstreams):
    assert_problem(client.get(PLAN + "?days=0"), 422, "VALIDATION")
    assert_problem(client.get(PLAN + "?days=8"), 422, "VALIDATION")


def test_unknown_plot_returns_404(client, upstreams):
    assert_problem(client.get("/v1/plots/nope/plan"), 404, "NOT_FOUND")


def test_stale_forecast_marks_every_day_stale(client, upstreams):
    upstreams.routes[WEATHER] = lambda params: httpx.Response(
        200, json=forecast_body(days=7, stale=True)
    )

    days = client.get(PLAN).json()["days"]

    assert all(day["stale"] for day in days)


def test_registry_down_returns_503_naming_registry(client, upstreams):
    upstreams.routes[REGISTRY_PLOT] = httpx.ConnectError("refused")

    body = assert_problem(client.get(PLAN), 503, "UPSTREAM_UNAVAILABLE")

    assert "registry-service" in body["detail"]


def test_weather_down_returns_503_naming_weather(client, upstreams):
    upstreams.routes[WEATHER] = httpx.ReadTimeout("slow")

    body = assert_problem(client.get(PLAN), 503, "UPSTREAM_UNAVAILABLE")

    assert "weather-service" in body["detail"]


def test_weather_error_status_never_produces_a_plan(client, upstreams):
    upstreams.routes[WEATHER] = httpx.Response(503)

    response = client.get(PLAN)

    assert response.status_code == 503
    assert "days" not in response.json()


def test_registry_response_in_wrong_shape_returns_503(client, upstreams):
    upstreams.routes[REGISTRY_PLOT] = httpx.Response(200, json={"id": PLOT_ID, "latitude": 31.25})

    body = assert_problem(client.get(PLAN), 503, "UPSTREAM_UNAVAILABLE")

    assert "registry-service" in body["detail"]
