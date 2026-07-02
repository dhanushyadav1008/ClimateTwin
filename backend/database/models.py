from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime, Boolean,
    ForeignKey, Enum, JSON, func, UniqueConstraint, Index
)
from sqlalchemy.orm import declarative_base, relationship
import enum

Base = declarative_base()


class SourceEnum(str, enum.Enum):
    IMD = "IMD"
    NRSC = "NRSC"
    CPCB = "CPCB"
    CWC = "CWC"
    NASA_POWER = "NASA_POWER"


class FloodRiskEnum(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class AlertTypeEnum(str, enum.Enum):
    FLOOD = "Flood"
    HEATWAVE = "Heatwave"
    DROUGHT = "Drought"
    AQI = "AQI"


class State(Base):
    __tablename__ = "states"

    state_id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    code = Column(String(4), nullable=False, unique=True)

    districts = relationship("District", back_populates="state")

    __table_args__ = (
        Index("ix_states_code", "code"),
    )


class District(Base):
    __tablename__ = "districts"

    district_id = Column(Integer, primary_key=True)
    state_id = Column(Integer, ForeignKey("states.state_id"), nullable=False)
    name = Column(String, nullable=False)
    geojson_ref = Column(String)

    state = relationship("State", back_populates="districts")
    raw_records = relationship("RawClimateRecord", back_populates="district")
    snapshots = relationship("ClimateSnapshot", back_populates="district")
    alerts = relationship("Alert", back_populates="district")
    predictions = relationship("ModelPrediction", back_populates="district")

    __table_args__ = (
        Index("ix_districts_state_id", "state_id"),
        UniqueConstraint("state_id", "name", name="uq_district_state_name"),
    )


class RawClimateRecord(Base):
    """One row per source per district per date — output of ETL Load stage."""
    __tablename__ = "raw_climate_records"

    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.district_id"), nullable=False)
    source = Column(Enum(SourceEnum), nullable=False)
    source_version = Column(String, nullable=True)
    date = Column(Date, nullable=False)
    rainfall_mm = Column(Float, nullable=True)
    temperature_c = Column(Float, nullable=True)
    humidity_pct = Column(Float, nullable=True)
    aqi = Column(Integer, nullable=True)
    raw_payload = Column(JSON, nullable=True)

    district = relationship("District", back_populates="raw_records")

    __table_args__ = (
        UniqueConstraint("district_id", "source", "date", name="uq_raw_district_source_date"),
        Index("ix_raw_district_id", "district_id"),
        Index("ix_raw_date", "date"),
        Index("ix_raw_source", "source"),
    )


class ClimateSnapshot(Base):
    """DTE-owned canonical unified record. One row per district per date."""
    __tablename__ = "climate_snapshots"

    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.district_id"), nullable=False)
    date = Column(Date, nullable=False)

    rainfall_mm = Column(Float, nullable=True)
    temperature_c = Column(Float, nullable=True)
    humidity_pct = Column(Float, nullable=True)
    aqi = Column(Integer, nullable=True)

    flood_risk = Column(Enum(FloodRiskEnum), nullable=True)
    flood_susceptibility_index = Column(Float, nullable=True)

    is_predicted = Column(Boolean, default=False, nullable=False)
    confidence_score = Column(Float, nullable=True)
    data_quality_score = Column(Float, nullable=True)

    source_flags = Column(JSON, nullable=True)
    last_updated = Column(DateTime, server_default=func.now(), onupdate=func.now())

    district = relationship("District", back_populates="snapshots")
    alerts = relationship("Alert", back_populates="snapshot")

    __table_args__ = (
        UniqueConstraint("district_id", "date", name="uq_snapshot_district_date"),
        Index("ix_snapshot_district_id", "district_id"),
        Index("ix_snapshot_date", "date"),
        Index("ix_snapshot_flood_risk", "flood_risk"),
    )


class ModelRegistry(Base):
    """Tracks every trained model artifact."""
    __tablename__ = "model_registry"

    model_id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    algorithm = Column(String, nullable=False)
    trained_on = Column(DateTime, server_default=func.now())
    training_data_range_start = Column(Date, nullable=True)
    training_data_range_end = Column(Date, nullable=True)
    feature_list = Column(JSON, nullable=True)
    metrics = Column(JSON, nullable=True)
    artifact_path = Column(String, nullable=False)
    is_active = Column(Boolean, default=False)

    predictions = relationship("ModelPrediction", back_populates="model")

    __table_args__ = (
        UniqueConstraint("name", "version", name="uq_model_name_version"),
        Index("ix_model_name", "name"),
        Index("ix_model_active", "is_active"),
    )


class ModelPrediction(Base):
    """Full prediction audit trail."""
    __tablename__ = "model_predictions"

    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.district_id"), nullable=False)
    model_id = Column(Integer, ForeignKey("model_registry.model_id"), nullable=False)
    date = Column(Date, nullable=False)
    predicted_on = Column(DateTime, server_default=func.now())

    rainfall_pred_mm = Column(Float, nullable=True)
    flood_risk_pred = Column(Enum(FloodRiskEnum), nullable=True)
    confidence_score = Column(Float, nullable=False)

    district = relationship("District", back_populates="predictions")
    model = relationship("ModelRegistry", back_populates="predictions")

    __table_args__ = (
        UniqueConstraint("district_id", "date", "model_id", name="uq_prediction_district_date_model"),
        Index("ix_prediction_district_id", "district_id"),
        Index("ix_prediction_date", "date"),
        Index("ix_prediction_model_id", "model_id"),
    )


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey("districts.district_id"), nullable=False)
    snapshot_id = Column(Integer, ForeignKey("climate_snapshots.id"), nullable=True)

    type = Column(Enum(AlertTypeEnum), nullable=False)
    severity = Column(Enum(FloodRiskEnum), nullable=False)
    triggered_on = Column(Date, nullable=False)
    message = Column(String, nullable=False)

    district = relationship("District", back_populates="alerts")
    snapshot = relationship("ClimateSnapshot", back_populates="alerts")

    __table_args__ = (
        Index("ix_alert_district_id", "district_id"),
        Index("ix_alert_triggered_on", "triggered_on"),
        Index("ix_alert_type", "type"),
    )


class SystemMetadata(Base):
    """Operational tracking — ETL runs, training runs, DB version, last prediction."""
    __tablename__ = "system_metadata"

    id = Column(Integer, primary_key=True)
    key = Column(String, nullable=False, unique=True)
    value = Column(String, nullable=True)
    extra = Column(JSON, nullable=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_metadata_key", "key"),
    )
