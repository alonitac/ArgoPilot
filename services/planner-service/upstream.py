"""HTTP calls to registry-service and weather-service. Each failure names the service."""

import httpx

from config import settings


class UpstreamError(Exception):
    def __init__(self, service: str):
        super().__init__(service)
        self.service = service


class UpstreamNotFound(UpstreamError):
    pass


PLOT_FIELDS = ("crop_id", "soil_id", "emitter_id", "area_m2", "planting_date",
               "row_spacing_m", "emitter_spacing_m", "lat", "lon")


def _get(service: str, base: str, path: str, params: dict | None = None):
    try:
        response = httpx.get(f"{base.rstrip('/')}{path}", params=params,
                             timeout=settings.upstream_timeout_seconds)
    except httpx.HTTPError as exc:
        raise UpstreamError(service) from exc
    if response.status_code == 404:
        raise UpstreamNotFound(service)
    if response.status_code != 200:
        raise UpstreamError(service)
    try:
        return response.json()
    except ValueError as exc:
        raise UpstreamError(service) from exc


def _registry(path: str) -> dict:
    body = _get("registry-service", settings.registry_url, path)
    if not isinstance(body, dict):
        raise UpstreamError("registry-service")
    return body


def get_plot(plot_id: str) -> dict:
    plot = _registry(f"/v1/plots/{plot_id}")
    if any(key not in plot for key in PLOT_FIELDS):
        raise UpstreamError("registry-service")
    return plot


def get_soil(soil_id: str) -> dict:
    soil = _registry(f"/v1/soils/{soil_id}")
    if "available_water_mm_per_m" not in soil:
        raise UpstreamError("registry-service")
    return soil


def get_emitter(emitter_id: str) -> dict:
    emitter = _registry(f"/v1/emitters/{emitter_id}")
    if "flow_lph" not in emitter:
        raise UpstreamError("registry-service")
    return emitter


def get_forecast(lat: float, lon: float, days: int) -> dict:
    body = _get("weather-service", settings.weather_url, "/v1/forecast",
                params={"lat": lat, "lon": lon, "days": days})
    if not isinstance(body, dict) or not isinstance(body.get("days"), list):
        raise UpstreamError("weather-service")
    if len(body["days"]) < days:
        raise UpstreamError("weather-service")
    return body
