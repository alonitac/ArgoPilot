from datetime import date

from pydantic import BaseModel, Field, field_validator


class FarmBody(BaseModel):
    name: str = Field(min_length=1)


class FarmOut(BaseModel):
    id: str
    name: str


class FarmPatch(BaseModel):
    name: str | None = None


class PlotBody(BaseModel):
    farm_id: str
    name: str = Field(min_length=1)
    area_m2: float = Field(gt=0)
    crop_id: str
    planting_date: date
    soil_id: str
    row_spacing_m: float = Field(gt=0)
    emitter_spacing_m: float = Field(gt=0)
    emitter_id: str
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)

    @field_validator("planting_date")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("planting_date is in the future")
        return value


class PlotPatch(BaseModel):
    farm_id: str | None = None
    name: str | None = None
    area_m2: float | None = None
    crop_id: str | None = None
    planting_date: date | None = None
    soil_id: str | None = None
    row_spacing_m: float | None = None
    emitter_spacing_m: float | None = None
    emitter_id: str | None = None
    lat: float | None = None
    lon: float | None = None


class PlotOut(BaseModel):
    id: str
    farm_id: str
    name: str
    area_m2: float
    crop_id: str
    planting_date: date
    soil_id: str
    row_spacing_m: float
    emitter_spacing_m: float
    emitter_id: str
    lat: float
    lon: float


class CropOut(BaseModel):
    id: str
    name: str


class SoilOut(BaseModel):
    id: str
    name: str
    available_water_mm_per_m: float


class EmitterOut(BaseModel):
    id: str
    name: str
    flow_lph: float
