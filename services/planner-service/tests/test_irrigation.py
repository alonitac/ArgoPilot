from datetime import date

import pytest

from irrigation import DayInput, PlotInput, UnknownCrop, build_plan, kc_for, run_minutes

START = date(2026, 12, 1)


def plot(**overrides) -> PlotInput:
    values = dict(
        area_m2=1000,
        crop_id="tomato",
        planting_date=START,  # planted today: initial stage
        row_spacing_m=1.5,
        emitter_spacing_m=0.4,
        soil_available_water_mm_per_m=175,  # loam; TAW = 175 * 0.6 = 105 mm, half = 52.5 mm
        emitter_flow_lph=1.0,
    )
    values.update(overrides)
    return PlotInput(**values)


def days(n: int, et0: float, rain: float = 0.0, stale: bool = False) -> list[DayInput]:
    return [DayInput(date=date.fromordinal(START.toordinal() + i), et0_mm=et0,
                     rain_mm=rain, stale=stale) for i in range(n)]


def test_run_minutes_matches_worked_example():
    # 1000 m2, rows 1.5 m, emitters every 0.4 m, 1.0 L/h, 6900 L -> 248 minutes
    assert run_minutes(6900, 1000, 1.5, 0.4, 1.0) == 248


def test_kc_follows_growth_stages():
    assert kc_for("tomato", 0) == 0.60
    assert kc_for("tomato", 30) == 0.90
    assert kc_for("tomato", 70) == 1.15
    assert kc_for("tomato", 200) == 0.80  # past the season: last stage


def test_unknown_crop_is_rejected():
    with pytest.raises(UnknownCrop):
        kc_for("rice", 0)


def test_irrigates_only_when_bucket_falls_below_half():
    # ETc = 15 * 0.6 = 9 mm/day. Depletion: 9, 18, 27, 36, 45 (<= 52.5), 54 (> 52.5) -> irrigate day 6
    plan = build_plan(plot(), days(7, et0=15))

    watered = [i for i, row in enumerate(plan) if row.run_minutes > 0]
    assert watered == [5]
    assert plan[4].bucket_level_mm == 105 - 45
    assert plan[5].bucket_level_mm == 105  # refilled to field capacity


def test_irrigation_volume_and_minutes():
    plan = build_plan(plot(), days(6, et0=15))

    # 54 mm over 1000 m2 = 54000 L, at 1666.7 L/h -> 1944 min
    assert plan[5].litres == 54000
    assert plan[5].run_minutes == 1944


def test_rain_delays_irrigation():
    dry = build_plan(plot(), days(7, et0=15))
    rainy = build_plan(plot(), days(7, et0=15, rain=3))

    assert [i for i, r in enumerate(dry) if r.run_minutes] == [5]
    assert [i for i, r in enumerate(rainy) if r.run_minutes] == []


def test_stale_flag_is_copied_to_every_day():
    plan = build_plan(plot(), days(3, et0=2, stale=True))

    assert all(row.stale for row in plan)


def test_day_without_irrigation_has_zero_minutes():
    plan = build_plan(plot(), days(2, et0=2))

    assert [row.run_minutes for row in plan] == [0, 0]
