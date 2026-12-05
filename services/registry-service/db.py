from datetime import date

from sqlalchemy import Date, Float, ForeignKey, String, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool

from config import settings

url = settings.database_url
# An in-memory SQLite database (used by the tests) must share one connection.
in_memory = url in ("sqlite://", "sqlite:///:memory:")
engine = create_engine(
    url,
    connect_args={"check_same_thread": False} if url.startswith("sqlite") else {},
    poolclass=StaticPool if in_memory else None,
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class CropRow(Base):
    __tablename__ = "crops"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)


class SoilRow(Base):
    __tablename__ = "soils"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    available_water_mm_per_m: Mapped[float] = mapped_column(Float, nullable=False)


class EmitterRow(Base):
    __tablename__ = "emitters"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    flow_lph: Mapped[float] = mapped_column(Float, nullable=False)


class FarmRow(Base):
    __tablename__ = "farms"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)


class PlotRow(Base):
    __tablename__ = "plots"
    __table_args__ = (UniqueConstraint("farm_id", "name", name="uq_plot_name_per_farm"),)
    id: Mapped[str] = mapped_column(String, primary_key=True)
    farm_id: Mapped[str] = mapped_column(ForeignKey("farms.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    area_m2: Mapped[float] = mapped_column(Float, nullable=False)
    crop_id: Mapped[str] = mapped_column(String, nullable=False)
    planting_date: Mapped[date] = mapped_column(Date, nullable=False)
    soil_id: Mapped[str] = mapped_column(String, nullable=False)
    row_spacing_m: Mapped[float] = mapped_column(Float, nullable=False)
    emitter_spacing_m: Mapped[float] = mapped_column(Float, nullable=False)
    emitter_id: Mapped[str] = mapped_column(String, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lon: Mapped[float] = mapped_column(Float, nullable=False)
