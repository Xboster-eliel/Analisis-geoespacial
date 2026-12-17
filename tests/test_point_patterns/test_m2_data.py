"""Unit and integration tests for M2 modules (io_validation, geometry_crs, patterns)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from point_patterns.config import load_config
from point_patterns.geometry_crs import audit_crs_distortion, build_observation_window_w, validate_metric_crs
from point_patterns.io_validation import compute_sha256, run_quality_control
from point_patterns.patterns import build_patterns


@pytest.mark.unit
def test_validate_metric_crs_rejects_geographic_and_web_mercator() -> None:
    with pytest.raises(ValueError):
        validate_metric_crs("EPSG:4326")
    with pytest.raises(ValueError):
        validate_metric_crs(3857)
    crs_ok = validate_metric_crs("EPSG:9377")
    assert crs_ok.is_projected


@pytest.mark.unit
def test_qc_and_patterns_synthetic_tie_break_and_censoring(tmp_path: Path) -> None:
    cfg = load_config()
    in_pq = tmp_path / "syn.parquet"
    rows = [
        {
            "track_id": "trk-tie",
            "polygon_id": "p2",
            "time": "2010-05-01 02:00:00",
            "geometry": "POLYGON ((-75.5 6.4, -75.4 6.4, -75.4 6.5, -75.5 6.5, -75.5 6.4))",
            "area_tb": 8000.0,
            "tb_overshoot": True,
            "pp_10rate": True,
            "volumen_mean_pp": 40000000.0,
            "volumen_max_pp": 320000000.0,
            "mean_pp": 5.0,
            "max_pp": 40.0,
            "id_xmax": "-75.45,6.45",
            "n_xmax_pixels": 1.0,
            "mean_pp_above_rate": 5.0,
            "hvy_prec_frac": 0.3,
            "centroids": "POINT (-75.45 6.45)",
            "distance_c": 10.0,
            "direction": 90.0,
            "u": 10.0,
            "v": 0.0,
            "total_duration": 3,
            "total_distance": 20.0,
            "mean_velocity": 10.0,
            "year_source": 2010,
            "source_file": "batch1.csv",
        },
        {
            "track_id": "trk-tie",
            "polygon_id": "p1",
            "time": "2010-05-01 01:00:00",
            "geometry": "POLYGON ((-75.6 6.4, -75.5 6.4, -75.5 6.5, -75.6 6.5, -75.6 6.4))",
            "area_tb": 5000.0,
            "tb_overshoot": True,
            "pp_10rate": True,
            "volumen_mean_pp": 20000000.0,
            "volumen_max_pp": 200000000.0,
            "mean_pp": 4.0,
            "max_pp": 40.0,
            "id_xmax": "-75.55,6.45",
            "n_xmax_pixels": 1.0,
            "mean_pp_above_rate": 4.0,
            "hvy_prec_frac": 0.25,
            "centroids": "POINT (-75.55 6.45)",
            "distance_c": np.nan,
            "direction": np.nan,
            "u": np.nan,
            "v": np.nan,
            "total_duration": 3,
            "total_distance": 20.0,
            "mean_velocity": 10.0,
            "year_source": 2010,
            "source_file": "batch1.csv",
        },
        {
            "track_id": "trk-tie",
            "polygon_id": "p3",
            "time": "2010-05-01 03:00:00",
            "geometry": "POLYGON ((-75.4 6.4, -75.3 6.4, -75.3 6.5, -75.4 6.5, -75.4 6.4))",
            "area_tb": 6000.0,
            "tb_overshoot": True,
            "pp_10rate": True,
            "volumen_mean_pp": 18000000.0,
            "volumen_max_pp": 120000000.0,
            "mean_pp": 3.0,
            "max_pp": 20.0,
            "id_xmax": "-75.35,6.45",
            "n_xmax_pixels": 1.0,
            "mean_pp_above_rate": 3.0,
            "hvy_prec_frac": 0.2,
            "centroids": "POINT (-75.35 6.45)",
            "distance_c": 10.0,
            "direction": 90.0,
            "u": 10.0,
            "v": 0.0,
            "total_duration": 3,
            "total_distance": 20.0,
            "mean_velocity": 10.0,
            "year_source": 2010,
            "source_file": "batch1.csv",
        },
    ]
    pd.DataFrame(rows).to_parquet(in_pq, index=False)
    df_qc, summary = run_quality_control(in_pq, config=cfg)
    assert summary["row_count"] == 3
    assert bool(df_qc["qc_accepted_primary"].all())

    gdf_w, _ = build_observation_window_w(cfg)
    res = build_patterns(df_qc, float(gdf_w["area_km2"].iloc[0]), cfg, output_dir=tmp_path / "out")
    assert res["P1"]["polygon_id"].iloc[0] == "p1"
    assert res["P2"]["polygon_id"].iloc[0] == "p3"
    # P3 breaks tie by earliest time -> p1 wins over p2 even though p2 has larger area_tb
    assert res["P3"]["polygon_id"].iloc[0] == "p1"


@pytest.mark.integration
def test_full_m2_outputs_reconcile_with_raw_parquet() -> None:
    cfg = load_config()
    assert compute_sha256(cfg.raw_parquet) == cfg.raw_parquet_sha256
    _, payload = audit_crs_distortion(cfg)
    assert payload["max_linear_distortion_pct"] < 1.0
    assert payload["max_area_distortion_pct"] < 1.0

    qc_path = cfg.interim_dir / "mcs_qc.parquet"
    if qc_path.is_file():
        df_qc = pd.read_parquet(qc_path)
        assert len(df_qc) == cfg.expected_rows
        assert int(df_qc["qc_kinematic_nan"].sum()) == 174
        assert int(df_qc["qc_vol_max_mismatch"].sum()) == 397
