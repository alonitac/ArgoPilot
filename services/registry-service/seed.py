"""Create the tables and load the 15 seed rows. Run: uv run python seed.py

WARNING: drops all registry tables first. Do not run against a database with real data.
"""

from datetime import date

from db import Base, CropRow, EmitterRow, FarmRow, PlotRow, SessionLocal, SoilRow, engine


def main() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        db.add_all([
            CropRow(id="tomato", name="Tomato"),
            CropRow(id="bell-pepper", name="Bell pepper"),
            SoilRow(id="sand", name="Sand", available_water_mm_per_m=83),
            SoilRow(id="loam", name="Loam", available_water_mm_per_m=175),
            SoilRow(id="clay-loam", name="Clay loam", available_water_mm_per_m=200),
            EmitterRow(id="dripnet-pc-0.6", name="DripNet PC", flow_lph=0.6),
            EmitterRow(id="dripnet-pc-1.0", name="DripNet PC", flow_lph=1.0),
            EmitterRow(id="dripnet-pc-1.6", name="DripNet PC", flow_lph=1.6),
            EmitterRow(id="dripnet-pc-2.0", name="DripNet PC", flow_lph=2.0),
            FarmRow(id="b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1001", name="Demo cooperative"),
            FarmRow(id="b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1002", name="East farm"),
        ])
        db.flush()

        demo = "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1001"
        east = "b7e2c0a0-3c1d-4f0a-9a11-0c5d2e6f1002"
        common = dict(
            planting_date=date(2026, 11, 1), row_spacing_m=1.5, emitter_spacing_m=0.4,
            lat=31.25, lon=34.79,
        )
        db.add_all([
            PlotRow(id="c1000000-0000-4000-8000-000000000001", farm_id=demo, name="North block",
                    area_m2=1000, crop_id="tomato", soil_id="loam", emitter_id="dripnet-pc-1.0",
                    **common),
            PlotRow(id="c1000000-0000-4000-8000-000000000002", farm_id=demo, name="East block",
                    area_m2=800, crop_id="bell-pepper", soil_id="clay-loam",
                    emitter_id="dripnet-pc-1.6", **common),
            PlotRow(id="c1000000-0000-4000-8000-000000000003", farm_id=east, name="West block",
                    area_m2=1500, crop_id="tomato", soil_id="sand", emitter_id="dripnet-pc-0.6",
                    **common),
            PlotRow(id="c1000000-0000-4000-8000-000000000004", farm_id=east, name="Greenhouse",
                    area_m2=400, crop_id="bell-pepper", soil_id="loam", emitter_id="dripnet-pc-2.0",
                    **common),
        ])
        db.commit()
    print("Seeded registry: 15 rows.")


if __name__ == "__main__":
    main()
