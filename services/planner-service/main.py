from dataclasses import asdict
from datetime import date
from http import HTTPStatus

from fastapi import FastAPI, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

import upstream
from irrigation import DayInput, PlotInput, UnknownCrop, build_plan

app = FastAPI(title="AgroPilot planner-service", version="0.1.0")


class ApiError(Exception):
    def __init__(self, status: int, code: str, detail: str, headers: dict | None = None):
        self.status = status
        self.code = code
        self.detail = detail
        self.headers = headers


def problem(status: int, code: str, detail: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        headers=headers,
        content={
            "type": "about:blank",
            "title": HTTPStatus(status).phrase,
            "status": status,
            "detail": detail,
            "code": code,
        },
    )


@app.exception_handler(ApiError)
async def api_error_handler(request, exc: ApiError):
    return problem(exc.status, exc.code, exc.detail, exc.headers)


@app.exception_handler(RequestValidationError)
async def request_validation_handler(request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(part) for part in first["loc"][1:])
    detail = f"{field}: {first['msg']}" if field else first["msg"]
    return problem(422, "VALIDATION", detail)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request, exc: StarletteHTTPException):
    code = {404: "NOT_FOUND"}.get(exc.status_code, "VALIDATION")
    return problem(exc.status_code, code, str(exc.detail), exc.headers)


class PlanDayOut(BaseModel):
    date: date
    et0_mm: float
    kc: float
    litres: float
    run_minutes: int
    stale: bool
    bucket_level_mm: float


class PlanOut(BaseModel):
    plot_id: str
    days: list[PlanDayOut]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/plots/{plot_id}/plan", response_model=PlanOut)
def plot_plan(plot_id: str, days: int = Query(default=7, ge=1, le=7)):
    try:
        plot = upstream.get_plot(plot_id)
    except upstream.UpstreamNotFound:
        raise ApiError(404, "NOT_FOUND", "Plot not found") from None
    except upstream.UpstreamError as exc:
        raise ApiError(503, "UPSTREAM_UNAVAILABLE", f"{exc.service} is unavailable") from None

    try:
        soil = upstream.get_soil(plot["soil_id"])
        emitter = upstream.get_emitter(plot["emitter_id"])
        forecast = upstream.get_forecast(plot["lat"], plot["lon"], days)
    except upstream.UpstreamError as exc:
        raise ApiError(503, "UPSTREAM_UNAVAILABLE", f"{exc.service} is unavailable") from None

    try:
        day_inputs = [
            DayInput(
                date=date.fromisoformat(d["date"]),
                et0_mm=float(d["et0_mm"]),
                rain_mm=float(d["rain_mm"]),
                stale=bool(forecast["stale"]),
            )
            for d in forecast["days"][:days]
        ]
    except (KeyError, TypeError, ValueError):
        raise ApiError(503, "UPSTREAM_UNAVAILABLE", "weather-service is unavailable") from None

    try:
        plot_input = PlotInput(
            area_m2=float(plot["area_m2"]),
            crop_id=plot["crop_id"],
            planting_date=date.fromisoformat(plot["planting_date"]),
            row_spacing_m=float(plot["row_spacing_m"]),
            emitter_spacing_m=float(plot["emitter_spacing_m"]),
            soil_available_water_mm_per_m=float(soil["available_water_mm_per_m"]),
            emitter_flow_lph=float(emitter["flow_lph"]),
        )
    except (TypeError, ValueError):
        raise ApiError(503, "UPSTREAM_UNAVAILABLE", "registry-service is unavailable") from None

    try:
        rows = build_plan(plot_input, day_inputs)
    except UnknownCrop:
        raise ApiError(422, "VALIDATION", f"No irrigation data for crop {plot['crop_id']}") from None

    return PlanOut(plot_id=plot_id, days=[PlanDayOut(**asdict(row)) for row in rows])
