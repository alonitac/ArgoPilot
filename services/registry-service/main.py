import uuid
from http import HTTPStatus

from fastapi import Depends, FastAPI, Query, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException



from db import CropRow, EmitterRow, FarmRow, PlotRow, SessionLocal, SoilRow
from schemas import (
    CropOut,
    EmitterOut,
    FarmBody,
    FarmOut,
    FarmPatch,
    PlotBody,
    PlotOut,
    PlotPatch,
    SoilOut,
)

app = FastAPI(title="AgroPilot registry-service", version="0.1.0")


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
    code = {404: "NOT_FOUND", 409: "CONFLICT"}.get(exc.status_code, "VALIDATION")
    return problem(exc.status_code, code, str(exc.detail), exc.headers)


@app.exception_handler(OperationalError)
async def database_down_handler(request, exc: OperationalError):
    return problem(503, "UNAVAILABLE", "Database unavailable", {"Retry-After": "5"})


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def validate(model: type[BaseModel], data: dict):
    try:
        return model(**data)
    except ValidationError as exc:
        first = exc.errors()[0]
        raise ApiError(422, "VALIDATION", f"{first['loc'][0]}: {first['msg']}") from exc


def get_or_404(db: Session, model, item_id: str, what: str):
    row = db.get(model, item_id)
    if row is None:
        raise ApiError(404, "NOT_FOUND", f"{what} not found")
    return row


def check_references(db: Session, body: PlotBody) -> None:
    if db.get(FarmRow, body.farm_id) is None:
        raise ApiError(422, "VALIDATION", "Unknown farm")
    if db.get(CropRow, body.crop_id) is None:
        raise ApiError(422, "VALIDATION", "Unknown crop")
    if db.get(SoilRow, body.soil_id) is None:
        raise ApiError(422, "VALIDATION", "Unknown soil")
    if db.get(EmitterRow, body.emitter_id) is None:
        raise ApiError(422, "VALIDATION", "Unknown emitter")


def save_plot(db: Session, row: PlotRow) -> PlotOut:
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "CONFLICT", "A plot with this name already exists on this farm") from exc
    return PlotOut.model_validate(row, from_attributes=True)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health2")
def health2() -> dict[str, str]:
    return {"status": "ok"}


# Farms

@app.post("/v1/farms", status_code=201, response_model=FarmOut)
def create_farm(body: FarmBody, db: Session = Depends(get_db)):
    row = FarmRow(id=str(uuid.uuid4()), name=body.name)
    db.add(row)
    db.commit()
    return FarmOut.model_validate(row, from_attributes=True)


@app.get("/v1/farms", response_model=list[FarmOut])
def list_farms(db: Session = Depends(get_db)):
    rows = db.scalars(select(FarmRow)).all()
    return [FarmOut.model_validate(row, from_attributes=True) for row in rows]


@app.get("/v1/farms/{farm_id}", response_model=FarmOut)
def get_farm(farm_id: str, db: Session = Depends(get_db)):
    row = get_or_404(db, FarmRow, farm_id, "Farm")
    return FarmOut.model_validate(row, from_attributes=True)


@app.patch("/v1/farms/{farm_id}", response_model=FarmOut)
def update_farm(farm_id: str, body: FarmPatch, db: Session = Depends(get_db)):
    row = get_or_404(db, FarmRow, farm_id, "Farm")
    data = body.model_dump(exclude_unset=True)
    valid = validate(FarmBody, {"name": data.get("name", row.name)})
    row.name = valid.name
    db.commit()
    return FarmOut.model_validate(row, from_attributes=True)


@app.delete("/v1/farms/{farm_id}", status_code=204)
def delete_farm(farm_id: str, db: Session = Depends(get_db)):
    row = get_or_404(db, FarmRow, farm_id, "Farm")
    plot_count = db.scalar(select(func.count()).select_from(PlotRow).where(PlotRow.farm_id == farm_id))
    if plot_count:
        raise ApiError(409, "CONFLICT", "Farm still has plots")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


# Plots

@app.post("/v1/plots", status_code=201, response_model=PlotOut)
def create_plot(body: PlotBody, db: Session = Depends(get_db)):
    check_references(db, body)
    row = PlotRow(id=str(uuid.uuid4()), **body.model_dump())
    return save_plot(db, row)


@app.get("/v1/plots", response_model=list[PlotOut])
def list_plots(farm_id: str | None = Query(default=None), db: Session = Depends(get_db)):
    query = select(PlotRow)
    if farm_id is not None:
        query = query.where(PlotRow.farm_id == farm_id)
    rows = db.scalars(query).all()
    return [PlotOut.model_validate(row, from_attributes=True) for row in rows]


@app.get("/v1/plots/{plot_id}", response_model=PlotOut)
def get_plot(plot_id: str, db: Session = Depends(get_db)):
    row = get_or_404(db, PlotRow, plot_id, "Plot")
    return PlotOut.model_validate(row, from_attributes=True)


@app.patch("/v1/plots/{plot_id}", response_model=PlotOut)
def update_plot(plot_id: str, body: PlotPatch, db: Session = Depends(get_db)):
    row = get_or_404(db, PlotRow, plot_id, "Plot")
    merged = {
        name: getattr(row, name)
        for name in PlotBody.model_fields
    }
    merged.update(body.model_dump(exclude_unset=True))
    valid = validate(PlotBody, merged)
    check_references(db, valid)
    for name, value in valid.model_dump().items():
        setattr(row, name, value)
    return save_plot(db, row)


@app.delete("/v1/plots/{plot_id}", status_code=204)
def delete_plot(plot_id: str, db: Session = Depends(get_db)):
    row = get_or_404(db, PlotRow, plot_id, "Plot")
    db.delete(row)
    db.commit()
    return Response(status_code=204)


# Catalogues (read-only)

@app.get("/v1/crops", response_model=list[CropOut])
def list_crops(db: Session = Depends(get_db)):
    return [CropOut.model_validate(r, from_attributes=True) for r in db.scalars(select(CropRow))]


@app.get("/v1/crops/{crop_id}", response_model=CropOut)
def get_crop(crop_id: str, db: Session = Depends(get_db)):
    return CropOut.model_validate(get_or_404(db, CropRow, crop_id, "Crop"), from_attributes=True)


@app.get("/v1/soils", response_model=list[SoilOut])
def list_soils(db: Session = Depends(get_db)):
    return [SoilOut.model_validate(r, from_attributes=True) for r in db.scalars(select(SoilRow))]


@app.get("/v1/soils/{soil_id}", response_model=SoilOut)
def get_soil(soil_id: str, db: Session = Depends(get_db)):
    return SoilOut.model_validate(get_or_404(db, SoilRow, soil_id, "Soil"), from_attributes=True)


@app.get("/v1/emitters", response_model=list[EmitterOut])
def list_emitters(db: Session = Depends(get_db)):
    return [EmitterOut.model_validate(r, from_attributes=True) for r in db.scalars(select(EmitterRow))]


@app.get("/v1/emitters/{emitter_id}", response_model=EmitterOut)
def get_emitter(emitter_id: str, db: Session = Depends(get_db)):
    row = get_or_404(db, EmitterRow, emitter_id, "Emitter")
    return EmitterOut.model_validate(row, from_attributes=True)
