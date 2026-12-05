import os

# Set before the app modules read settings; overrides any local .env.
os.environ.update({
    "REGISTRY_URL": "http://registry.test",
    "WEATHER_URL": "http://weather.test",
    "UPSTREAM_TIMEOUT_SECONDS": "1",
})

from datetime import date, timedelta  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

TODAY = date.today()
PLOT_ID = "c1000000-0000-4000-8000-000000000001"

PLOT = {
    "id": PLOT_ID,
    "farm_id": "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1001",
    "name": "North block",
    "area_m2": 1000,
    "crop_id": "tomato",
    "planting_date": (TODAY - timedelta(days=10)).isoformat(),
    "soil_id": "loam",
    "row_spacing_m": 1.5,
    "emitter_spacing_m": 0.4,
    "emitter_id": "dripnet-pc-1.0",
    "lat": 31.25,
    "lon": 34.79,
}
SOIL = {"id": "loam", "name": "Loam", "available_water_mm_per_m": 175}
EMITTER = {"id": "dripnet-pc-1.0", "name": "DripNet PC", "flow_lph": 1.0}


def forecast_body(days: int = 7, et0: float = 4.0, rain: float = 0.0, stale: bool = False) -> dict:
    return {
        "lat": 31.25,
        "lon": 34.79,
        "source": "open-meteo",
        "fetched_at": "2026-12-05T06:00:00Z",
        "stale": stale,
        "days": [
            {"date": (TODAY + timedelta(days=i)).isoformat(), "et0_mm": et0, "rain_mm": rain}
            for i in range(days)
        ],
    }


class Upstreams:
    """Fake registry and weather. Set an entry to an httpx.Response, or an Exception to raise."""

    def __init__(self):
        self.routes: dict = {}

    def __call__(self, url, params=None, timeout=None):
        if url not in self.routes:
            return httpx.Response(404)
        item = self.routes[url]
        if callable(item):
            item = item(params)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def upstreams(monkeypatch):
    fake = Upstreams()
    fake.routes = {
        "http://registry.test/v1/plots/" + PLOT_ID: httpx.Response(200, json=PLOT),
        "http://registry.test/v1/soils/loam": httpx.Response(200, json=SOIL),
        "http://registry.test/v1/emitters/dripnet-pc-1.0": httpx.Response(200, json=EMITTER),
        "http://weather.test/v1/forecast": lambda params: httpx.Response(
            200, json=forecast_body(days=params["days"])
        ),
    }
    monkeypatch.setattr(httpx, "get", fake)
    return fake


@pytest.fixture
def client():
    return TestClient(app)
