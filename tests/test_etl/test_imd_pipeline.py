import sys
import os
from datetime import date

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from etl.extract.imd_extractor import extract_imd_csv
from etl.transform.normalize import transform_imd_rows
from etl.validate.validators import validate_rows


SAMPLE_CSV = os.path.join(
    os.path.dirname(__file__), "../../data/raw/imd/maharashtra_rainfall_sample.csv"
)


def test_extract_reads_all_rows():
    rows = extract_imd_csv(SAMPLE_CSV)
    assert len(rows) == 17
    assert rows[0]["district"] == "Pune"


def test_extract_raises_on_missing_file():
    try:
        extract_imd_csv("/nonexistent/path.csv")
        assert False, "should have raised FileNotFoundError"
    except FileNotFoundError:
        pass


def test_transform_parses_types_correctly():
    raw = [{"district": "Pune", "date": "2024-07-01", "rainfall_mm": "12.4",
            "temperature_c": "26.8", "humidity_pct": "78"}]
    result = transform_imd_rows(raw)
    assert len(result) == 1
    assert result[0]["date"] == date(2024, 7, 1)
    assert result[0]["rainfall_mm"] == 12.4
    assert isinstance(result[0]["rainfall_mm"], float)


def test_transform_handles_missing_value_as_none():
    raw = [{"district": "Mumbai City", "date": "2024-07-04", "rainfall_mm": "",
            "temperature_c": "27.5", "humidity_pct": "89"}]
    result = transform_imd_rows(raw)
    assert result[0]["rainfall_mm"] is None


def test_validate_rejects_negative_rainfall():
    rows = [{"district": "Pune", "date": date(2024, 7, 6), "rainfall_mm": -5.0,
             "temperature_c": 26.0, "humidity_pct": 70.0}]
    valid, rejected = validate_rows(rows)
    assert len(valid) == 0
    assert len(rejected) == 1
    assert "rainfall_mm_out_of_range" in rejected[0]["rejection_reason"]


def test_validate_rejects_duplicate_district_date():
    row = {"district": "Kolhapur", "date": date(2024, 7, 4), "rainfall_mm": 201.4,
           "temperature_c": 22.8, "humidity_pct": 96.0}
    rows = [row, dict(row)]  # exact duplicate
    valid, rejected = validate_rows(rows)
    assert len(valid) == 1
    assert len(rejected) == 1
    assert rejected[0]["rejection_reason"] == "duplicate_district_date"


def test_validate_accepts_valid_row():
    rows = [{"district": "Pune", "date": date(2024, 7, 1), "rainfall_mm": 12.4,
             "temperature_c": 26.8, "humidity_pct": 78.0}]
    valid, rejected = validate_rows(rows)
    assert len(valid) == 1
    assert len(rejected) == 0


def test_full_pipeline_extract_transform_validate():
    """End-to-end check: real sample CSV produces expected valid/rejected split."""
    raw = extract_imd_csv(SAMPLE_CSV)
    transformed = transform_imd_rows(raw)
    valid, rejected = validate_rows(transformed)

    assert len(raw) == 17
    assert len(transformed) == 17
    assert len(valid) == 15
    assert len(rejected) == 2

    reasons = [r["rejection_reason"] for r in rejected]
    assert any("duplicate_district_date" in r for r in reasons)
    assert any("rainfall_mm_out_of_range" in r for r in reasons)
