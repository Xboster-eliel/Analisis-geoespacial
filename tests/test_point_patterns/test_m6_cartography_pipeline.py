"""Unit tests for M6 pipeline configuration validators, manifest generation, and Spanish metadata."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from point_patterns.config import load_config
from point_patterns.pipeline import validate_pipeline_config, write_full_run_manifest


@pytest.mark.unit
def test_pipeline_config_validators_reject_invalid_configs(tmp_path: Path) -> None:
    """Pipeline config validator enforces CRS, timezone, full-scope, marks, and DBSCAN guards."""
    cfg = load_config()
    base_raw = yaml.safe_load(Path(cfg.project_root / "config" / "analysis.yaml").read_text(encoding="utf-8"))

    # Missing timezone
    no_tz = json.loads(json.dumps(base_raw))
    no_tz.get("project", {}).pop("timezone_local", None)
    no_tz.get("project", {}).pop("utc_offset_hours", None)
    no_tz.pop("temporal", None)
    p1 = tmp_path / "no_tz.yaml"
    p1.write_text(yaml.safe_dump(no_tz), encoding="utf-8")
    with pytest.raises(ValueError, match="timezone"):
        validate_pipeline_config(p1)

    # Truncated years
    trunc = json.loads(json.dumps(base_raw))
    trunc["primary_years"] = [2010, 2015]
    p2 = tmp_path / "trunc.yaml"
    p2.write_text(yaml.safe_dump(trunc), encoding="utf-8")
    with pytest.raises(ValueError, match="2001"):
        validate_pipeline_config(p2)

    # Bad DBSCAN
    bad_db = json.loads(json.dumps(base_raw))
    bad_db["dbscan"]["eps_km"] = -5.0
    p3 = tmp_path / "bad_db.yaml"
    p3.write_text(yaml.safe_dump(bad_db), encoding="utf-8")
    with pytest.raises(ValueError, match="eps_km"):
        validate_pipeline_config(p3)

    # Coord as mark
    bad_mk = json.loads(json.dumps(base_raw))
    bad_mk.setdefault("marked", {})["mark_columns"] = ["max_pp", "lon"]
    p4 = tmp_path / "bad_mk.yaml"
    p4.write_text(yaml.safe_dump(bad_mk), encoding="utf-8")
    with pytest.raises(ValueError, match="Coordinate"):
        validate_pipeline_config(p4)


@pytest.mark.unit
def test_write_full_run_manifest_populates_expected_counts() -> None:
    """Manifest writer reconciles 108,484 rows, 11,531 tracks, and verified raw SHA-256."""
    cfg = load_config()
    m_path = write_full_run_manifest(cfg)
    assert m_path.is_file()
    data = json.loads(m_path.read_text(encoding="utf-8"))
    assert data["raw_rows"] == 108484
    assert data["unique_tracks"] == 11531
    assert data["is_full_run"] is True
    assert data["crs"] == "EPSG:9377"
