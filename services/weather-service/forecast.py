"""Forecast cache: one forecast per 0.1 degree grid cell, kept in process memory."""

import math
import time
from dataclasses import dataclass

from config import settings
from provider import DayValues, ProviderError, fetch_daily

PROVIDER_DAYS = 7


@dataclass
class CellForecast:
    fetched_at: float  # unix seconds, when the provider answered
    days: list[DayValues]


class ForecastUnavailable(Exception):
    pass


_cache: dict[tuple[int, int], CellForecast] = {}


def now() -> float:
    return time.time()


def cell_key(lat: float, lon: float) -> tuple[int, int]:
    return math.floor(lat * 10), math.floor(lon * 10)


def get_forecast(lat: float, lon: float) -> tuple[CellForecast, bool]:
    """Return (forecast, stale). Raises ForecastUnavailable when nothing usable exists."""
    key = cell_key(lat, lon)
    cached = _cache.get(key)
    current = now()

    if cached and current - cached.fetched_at < settings.forecast_fresh_seconds:
        return cached, False

    try:
        days = fetch_daily(lat, lon, PROVIDER_DAYS)
    except ProviderError:
        if cached and current - cached.fetched_at <= settings.forecast_max_stale_seconds:
            return cached, True
        raise ForecastUnavailable() from None

    fresh = CellForecast(fetched_at=current, days=days)
    _cache[key] = fresh
    return fresh, False
