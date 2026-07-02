import os
import sys
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from database.models import Base, District, RawClimateRecord, SourceEnum, State
from etl.extract import imd_grid
from etl.load.loader import load_rows


DATASET_DIR = Path("/home/swami/Desktop/dataset")
DISTRICT_GEOJSON = DATASET_DIR / "india_district.geojson_1.txt"
NETCDF_2024 = DATASET_DIR / "RF25_ind2024_rfp25.nc"


def test_discover_imd_assets_finds_expected_files():
    assets = imd_grid.discover_imd_assets(DATASET_DIR)

    assert len(assets.netcdf_files) == 11
    assert [path.name for path in assets.csv_files] == [
        "RF_AI_1901-2021.csv",
        "RF_NE_1901-2021.csv",
        "RF_NW_1901-2021.csv",
        "RF_SP_1901-2021.csv",
    ]
    assert assets.district_geojson.name == "india_district.geojson_1.txt"


def test_build_dataset_report_reads_real_schema():
    assets = imd_grid.discover_imd_assets(DATASET_DIR)
    report = imd_grid.build_dataset_report(assets)

    assert report["netcdf"][0]["data_vars"] == ["RAINFALL"]
    assert report["netcdf"][0]["dims"]["LATITUDE"] == 129
    assert report["netcdf"][0]["dims"]["LONGITUDE"] == 135
    assert report["geojson"]["feature_count"] == 594
    assert report["geojson"]["columns"][0] == "ID_0"
    assert set(report["csv"]["RF_NE_1901-2021.csv"]["columns"]) == {"YEAR", "JUN", "JUL", "AUG", "SEP", "JN-SP"}
    assert set(report["csv"]["RF_SP_1901-2021.csv"]["columns"]) == {"YEAR", "JUN", "JUL", "AUG", "SEP", "JUN-SEP"}


def test_extract_district_reference_rows_uses_real_geojson_columns():
    districts = imd_grid.extract_district_reference_rows(DISTRICT_GEOJSON)

    assert len(districts) == 594
    assert districts[0]["state_name"] == "Andaman and Nicobar"
    assert districts[0]["district_name"] == "Andaman Islands"
    assert districts[0]["district_code"] == 1
    assert "geometry_wkt" in districts[0]


def test_aggregate_netcdf_to_districts_returns_state_aware_rows():
    rows = imd_grid.aggregate_netcdf_to_district_rainfall(
        netcdf_path=NETCDF_2024,
        district_geojson_path=DISTRICT_GEOJSON,
        limit_dates=1,
        district_filter=[("Jammu and Kashmir", "Ladakh (Leh)"), ("Gujarat", "Kachchh")],
    )

    assert len(rows) == 2
    expected_pairs = {("Jammu and Kashmir", "Ladakh (Leh)"), ("Gujarat", "Kachchh")}
    for row in rows:
        assert set(row) >= {
            "state_name",
            "state_code",
            "district_name",
            "date",
            "rainfall_mm",
            "source",
            "source_version",
            "raw_payload",
        }
        assert row["source"] == SourceEnum.IMD
        assert row["date"] == date(2024, 1, 1)
        assert (row["state_name"], row["district_name"]) in expected_pairs
        assert row["rainfall_mm"] is None or row["rainfall_mm"] >= 0.0
        assert row["raw_payload"]["grid_cell_count"] > 0


def test_load_rows_creates_states_and_districts_without_hardcoding_maharashtra(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    session: Session = SessionLocal()
    try:
        summary = load_rows(
            session,
            [
                {
                    "state_name": "Andaman and Nicobar",
                    "state_code": "AN",
                    "district_name": "Andaman Islands",
                    "date": date(2024, 1, 1),
                    "rainfall_mm": 1.25,
                    "temperature_c": None,
                    "humidity_pct": None,
                    "raw_payload": {"grid_cell_count": 10},
                }
            ],
            source=SourceEnum.IMD,
            source_version="imd_rf25_2024",
        )

        assert summary["inserted"] == 1
        assert summary["districts_touched"] == ["Andaman Islands"]
        assert session.query(State).filter_by(code="AN").one().name == "Andaman and Nicobar"
        district = session.query(District).filter_by(name="Andaman Islands").one()
        record = session.query(RawClimateRecord).filter_by(district_id=district.district_id).one()
        assert record.source_version == "imd_rf25_2024"
        assert record.rainfall_mm == pytest.approx(1.25)
    finally:
        session.close()


def test_materialize_climate_snapshots_upserts_from_raw_records(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'snapshots.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    session: Session = SessionLocal()
    try:
        load_rows(
            session,
            [
                {
                    "state_name": "Andaman and Nicobar",
                    "state_code": "AN",
                    "district_name": "Andaman Islands",
                    "date": date(2024, 1, 1),
                    "rainfall_mm": 2.5,
                    "temperature_c": None,
                    "humidity_pct": None,
                    "raw_payload": {"grid_cell_count": 12},
                }
            ],
            source=SourceEnum.IMD,
            source_version="imd_rf25_2024",
        )

        snapshot_summary = imd_grid.materialize_climate_snapshots(session, source=SourceEnum.IMD)

        assert snapshot_summary["upserted"] == 1
        snapshot = session.execute(text("SELECT rainfall_mm, is_predicted FROM climate_snapshots")).fetchone()
        assert snapshot[0] == pytest.approx(2.5)
        assert snapshot[1] == 0
    finally:
        session.close()
