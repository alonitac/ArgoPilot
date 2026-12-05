"""HTTP calls to registry-service and planner-service. Each failure names the service."""

from urllib.parse import quote

import httpx

from config import settings


class UpstreamError(Exception):
    def __init__(self, service: str):
        super().__init__(service)
        self.service = service


class UpstreamRejected(UpstreamError):
    """The service answered 4xx. `detail` is its problem+json detail, when it sent one."""

    def __init__(self, service: str, detail: str | None):
        super().__init__(service)
        self.detail = detail


def _send(service: str, method: str, base: str, path: str, **kwargs):
    try:
        response = httpx.request(method, f"{base.rstrip('/')}{path}",
                                 timeout=settings.upstream_timeout_seconds, **kwargs)
    except httpx.HTTPError as exc:
        raise UpstreamError(service) from exc
    if response.status_code >= 500:
        raise UpstreamError(service)
    if response.status_code >= 400:
        try:
            body = response.json()
        except ValueError:
            body = None
        detail = body.get("detail") if isinstance(body, dict) else None
        raise UpstreamRejected(service, detail if isinstance(detail, str) else None)
    try:
        return response.json()
    except ValueError as exc:
        raise UpstreamError(service) from exc


def list_farm_plots(farm_id: str) -> list[dict]:
    body = _send("registry-service", "GET", settings.registry_url, "/v1/plots",
                 params={"farm_id": farm_id})
    if not isinstance(body, list):
        raise UpstreamError("registry-service")
    return body


def set_plot_emitter(plot_id: str, emitter_id: str) -> dict:
    body = _send("registry-service", "PATCH", settings.registry_url,
                 f"/v1/plots/{quote(plot_id, safe='')}", json={"emitter_id": emitter_id})
    if not isinstance(body, dict):
        raise UpstreamError("registry-service")
    return body


def get_plan(plot_id: str, days: int) -> dict:
    body = _send("planner-service", "GET", settings.planner_url,
                 f"/v1/plots/{quote(plot_id, safe='')}/plan", params={"days": days})
    if not isinstance(body, dict):
        raise UpstreamError("planner-service")
    return body
