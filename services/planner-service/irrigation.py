"""Daily irrigation engine. Pure functions, no I/O.

Simplified FAO-56 water balance:
  ETc        = ET0 * Kc(crop stage)                     mm/day
  depletion  = max(0, depletion + ETc - rain)           mm of water missing from the root zone
  irrigate   when depletion > TAW / 2 (bucket below half), refill to field capacity
  litres     = depletion * area_m2                      since 1 mm over 1 m2 = 1 litre
  run_minutes = litres / (emitters * flow_lph) * 60

Kc values and stage lengths are placeholders recalled from FAO-56 Tables 11-12,
NOT verified against the source. See README.
"""

from dataclasses import dataclass
from datetime import date

ROOT_DEPTH_M = 0.6  # simplification: one root depth for every crop

# (stage name, length in days, Kc). Kc is constant within a stage (simplification).
STAGES: dict[str, list[tuple[str, int, float]]] = {
    "tomato": [("initial", 30, 0.60), ("development", 40, 0.90), ("mid", 45, 1.15), ("late", 30, 0.80)],
    "bell-pepper": [("initial", 30, 0.60), ("development", 35, 0.80), ("mid", 40, 1.05), ("late", 20, 0.90)],
}


class UnknownCrop(Exception):
    pass


@dataclass(frozen=True)
class PlotInput:
    area_m2: float
    crop_id: str
    planting_date: date
    row_spacing_m: float
    emitter_spacing_m: float
    soil_available_water_mm_per_m: float
    emitter_flow_lph: float


@dataclass(frozen=True)
class DayInput:
    date: date
    et0_mm: float
    rain_mm: float
    stale: bool


@dataclass(frozen=True)
class PlanDay:
    date: date
    et0_mm: float
    kc: float
    litres: float
    run_minutes: int
    stale: bool
    bucket_level_mm: float


def kc_for(crop_id: str, days_since_planting: int) -> float:
    if crop_id not in STAGES:
        raise UnknownCrop(crop_id)
    start = 0
    for _, length, kc in STAGES[crop_id]:
        if days_since_planting < start + length:
            return kc
        start += length
    return STAGES[crop_id][-1][2]


def run_minutes(litres: float, area_m2: float, row_spacing_m: float,
                emitter_spacing_m: float, flow_lph: float) -> int:
    emitters = area_m2 / (row_spacing_m * emitter_spacing_m)
    flow_total_lph = emitters * flow_lph
    return round(litres / flow_total_lph * 60)


def build_plan(plot: PlotInput, days: list[DayInput]) -> list[PlanDay]:
    taw_mm = plot.soil_available_water_mm_per_m * ROOT_DEPTH_M
    depletion = 0.0  # bucket starts full: assumption, no history is stored
    plan = []
    for day in days:
        kc = kc_for(plot.crop_id, max((day.date - plot.planting_date).days, 0))
        depletion = max(0.0, depletion + day.et0_mm * kc - day.rain_mm)

        litres = 0.0
        minutes = 0
        if depletion > taw_mm / 2:
            litres = depletion * plot.area_m2
            minutes = run_minutes(litres, plot.area_m2, plot.row_spacing_m,
                                  plot.emitter_spacing_m, plot.emitter_flow_lph)
            depletion = 0.0

        plan.append(PlanDay(
            date=day.date,
            et0_mm=day.et0_mm,
            kc=kc,
            litres=round(litres, 1),
            run_minutes=minutes,
            stale=day.stale,
            bucket_level_mm=round(taw_mm - depletion, 1),
        ))
    return plan
