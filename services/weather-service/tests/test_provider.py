import httpx
import pytest

from provider import ProviderError, parse_daily
from tests.conftest import daily_body


def test_parse_daily_maps_provider_fields():
    days = parse_daily(daily_body(days=2, et0=4.0, rain=1.5))

    assert [d.date.isoformat() for d in days] == ["2026-12-05", "2026-12-06"]
    assert days[0].et0_mm == 4.0
    assert days[0].rain_mm == 1.5


@pytest.mark.parametrize("broken", [
    {},
    {"daily": {"time": ["2026-12-05"]}},
    {"daily": {"time": "2026-12-05", "et0_fao_evapotranspiration": [1], "precipitation_sum": [0]}},
    {"daily": {"time": ["2026-12-05", "2026-12-06"], "et0_fao_evapotranspiration": [1],
               "precipitation_sum": [0, 0]}},
    {"daily": {"time": ["2026-12-05"], "et0_fao_evapotranspiration": [True],
               "precipitation_sum": [0]}},
    {"daily": {"time": ["2026-12-05"], "et0_fao_evapotranspiration": ["3"],
               "precipitation_sum": [0]}},
    {"daily": {"time": ["not-a-date"], "et0_fao_evapotranspiration": [1],
               "precipitation_sum": [0]}},
])
def test_parse_daily_rejects_bad_bodies(broken):
    with pytest.raises(ProviderError):
        parse_daily(broken)


def test_non_json_body_is_a_provider_failure(monkeypatch):
    from provider import fetch_daily

    monkeypatch.setattr(httpx, "get", lambda *a, **k: httpx.Response(200, content=b"<html>"))

    with pytest.raises(ProviderError):
        fetch_daily(31.25, 34.79, 7)
