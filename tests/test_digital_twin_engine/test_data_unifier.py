import sys
import os
from datetime import date

sys.path.append(os.path.join(os.path.dirname(__file__), "../../backend"))

from digital_twin_engine.data_unifier import (
    _compute_completeness_score,
    _compute_trust_score,
    SOURCE_TRUST_WEIGHTS,
)
from database.models import SourceEnum


def test_completeness_score_all_fields_present():
    fields = {"rainfall_mm": 12.4, "temperature_c": 26.8, "humidity_pct": 78.0}
    assert _compute_completeness_score(fields) == 1.0


def test_completeness_score_one_field_missing():
    fields = {"rainfall_mm": None, "temperature_c": 26.8, "humidity_pct": 78.0}
    score = _compute_completeness_score(fields)
    assert round(score, 2) == 0.67


def test_completeness_score_all_missing():
    fields = {"rainfall_mm": None, "temperature_c": None, "humidity_pct": None}
    assert _compute_completeness_score(fields) == 0.0


def test_trust_score_single_source_matches_fixed_weight():
    score = _compute_trust_score({SourceEnum.IMD})
    assert score == SOURCE_TRUST_WEIGHTS[SourceEnum.IMD]
    assert score == 0.75


def test_trust_score_multi_source_boosted_above_single():
    single = _compute_trust_score({SourceEnum.IMD})
    multi = _compute_trust_score({SourceEnum.IMD, SourceEnum.NRSC})
    assert multi > single


def test_trust_score_empty_sources_is_zero():
    assert _compute_trust_score(set()) == 0.0


def test_data_quality_score_combines_trust_and_completeness():
    """Full IMD data -> 0.75. Missing one field -> 0.5 (0.75 * 0.667 rounds to 0.5)."""
    full_completeness = _compute_completeness_score(
        {"rainfall_mm": 1.0, "temperature_c": 1.0, "humidity_pct": 1.0}
    )
    trust = _compute_trust_score({SourceEnum.IMD})
    assert round(trust * full_completeness, 2) == 0.75

    partial_completeness = _compute_completeness_score(
        {"rainfall_mm": None, "temperature_c": 1.0, "humidity_pct": 1.0}
    )
    assert round(trust * partial_completeness, 2) == 0.5
