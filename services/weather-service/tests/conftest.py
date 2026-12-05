import os

# Set before the app modules read settings; overrides any local .env.
os.environ.update({
    "OPEN_METEO_BASE_URL": "https://provider.test",
    "OPEN_METEO_API_KEY": "",
    "PROVIDER_TIMEOUT_SECONDS": "5",
    "PROVIDER_RETRIES": "2",
    "FORECAST_FRESH_SECONDS": "10800",
    "FORECAST_MAX_STALE_SECONDS": "86400",
})

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import forecast  # noqa: E402
from main import app  # noqa: E402


def daily_body(days: int = 7, et0: float = 3.1, rain: float = 0.0) -> dict:
    return {
        "daily": {
            "time": [f"2026-12-{5 + i:02d}" for i in range(days)],
            "et0_fao_evapotranspiration": [et0 + i * 0.1 for i in range(days)],
            "precipitation_sum": [rain for _ in range(days)],
        }
    }


class FakeProvider:
    """Stands in for httpx.get. Pops scripted responses; once empty, returns a 7-day body."""

    def __init__(self):
        self.calls = 0
        self.script: list = []

    def __call__(self, url, params=None, timeout=None):
        self.calls += 1
        if self.script:
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return httpx.Response(200, json=daily_body())


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


@pytest.fixture
def provider(monkeypatch):
    fake = FakeProvider()
    monkeypatch.setattr(httpx, "get", fake)
    return fake


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(forecast, "now", c)
    return c


@pytest.fixture(autouse=True)
def empty_cache():
    forecast._cache.clear()
    yield
    forecast._cache.clear()


@pytest.fixture
def client():
    return TestClient(app)
