"""The only module that knows Open-Meteo's field names and units."""

import math
from dataclasses import dataclass
from datetime import date

import httpx

from config import settings

# Open-Meteo daily variables used:
#   et0_fao_evapotranspiration  reference ET0 (FAO-56 Penman-Monteith), mm/day
#   precipitation_sum           total precipitation, mm/day
DAILY_VARIABLES = "et0_fao_evapotranspiration,precipitation_sum"


class ProviderError(Exception):
    """The provider failed: timeout, error status, bad JSON, or a missing or invalid value."""


@dataclass(frozen=True)
class DayValues:
    date: date
    et0_mm: float
    rain_mm: float


def _number(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ProviderError(f"invalid number from provider: {value!r}")
    return float(value)


def parse_daily(body) -> list[DayValues]:
    try:
        daily = body["daily"]
        times = daily["time"]
        et0 = daily["et0_fao_evapotranspiration"]
        rain = daily["precipitation_sum"]
    except (KeyError, TypeError) as exc:
        raise ProviderError("provider response is missing a daily field") from exc

    if not (isinstance(times, list) and isinstance(et0, list) and isinstance(rain, list)):
        raise ProviderError("provider daily fields are not lists")
    if not len(times) == len(et0) == len(rain) or not times:
        raise ProviderError("provider daily lists have different lengths")

    try:
        return [
            DayValues(date=date.fromisoformat(t), et0_mm=_number(e), rain_mm=_number(r))
            for t, e, r in zip(times, et0, rain)
        ]
    except ValueError as exc:
        raise ProviderError("provider returned a bad date") from exc


def _request_once(lat: float, lon: float, days: int) -> list[DayValues]:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": DAILY_VARIABLES,
        "timezone": "auto",
        "forecast_days": days,
    }
    if settings.open_meteo_api_key:
        params["apikey"] = settings.open_meteo_api_key
    try:
        response = httpx.get(
            f"{settings.open_meteo_base_url.rstrip('/')}/v1/forecast",
            params=params,
            timeout=settings.provider_timeout_seconds,
        )
    except httpx.HTTPError as exc:
        raise ProviderError(f"provider request failed: {exc}") from exc
    if response.status_code != 200:
        raise ProviderError(f"provider returned status {response.status_code}")
    try:
        body = response.json()
    except ValueError as exc:
        raise ProviderError("provider returned a body that is not JSON") from exc
    result = parse_daily(body)
    if len(result) < days:
        raise ProviderError(f"provider returned {len(result)} days, expected {days}")
    return result


def fetch_daily(lat: float, lon: float, days: int) -> list[DayValues]:
    """Call the provider, retrying `provider_retries` times after the first failure."""
    last_error: ProviderError | None = None
    for _ in range(settings.provider_retries + 1):
        try:
            return _request_once(lat, lon, days)
        except ProviderError as exc:
            last_error = exc
    raise last_error
