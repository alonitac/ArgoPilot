from datetime import date, datetime, timezone
from http import HTTPStatus

from fastapi import FastAPI, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from forecast import ForecastUnavailable, get_forecast

app = FastAPI(title="AgroPilot weather-service", version="0.1.0")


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


class DayOut(BaseModel):
    date: date
    et0_mm: float
    rain_mm: float


class ForecastOut(BaseModel):
    lat: float
    lon: float
    source: str
    fetched_at: str
    stale: bool
    days: list[DayOut]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/forecast", response_model=ForecastOut)
def forecast(
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
    days: int = Query(ge=1, le=7),
):
    try:
        cell, stale = get_forecast(lat, lon)
    except ForecastUnavailable:
        raise ApiError(
            503, "UNAVAILABLE", "Forecast provider unavailable", {"Retry-After": "300"}
        ) from None

    return ForecastOut(
        lat=lat,
        lon=lon,
        source="open-meteo",
        fetched_at=datetime.fromtimestamp(cell.fetched_at, tz=timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        ),
        stale=stale,
        days=[DayOut(date=d.date, et0_mm=d.et0_mm, rain_mm=d.rain_mm) for d in cell.days[:days]],
    )
