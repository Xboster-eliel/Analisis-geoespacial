"""Unit tests for M5 marked point patterns, metric DBSCAN clustering, and stratification."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Polygon

from point_patterns.clustering import (
    compute_k_distance_curve,
    main as clustering_main,
    run_metric_dbscan,
)
from point_patterns.config import load_config
from point_patterns.marked import (
    compute_marginal_mark_stats,
    compute_physical_mark_correlations,
    main as marked_main,
    validate_marked_config_raw,
    verify_pixel_area,
)
from point_patterns.r_bridge import invoke_r_script
from point_patterns.stratification import _safe_rate, audit_timezone_and_lst, main as strat_main


@pytest.mark.unit
def test_pixel_area_verification_and_mark_guards() -> None:
    """Pixel area audit checks 0.1 deg cos(phi) variation, and guards block coords-as-marks."""
    cfg = load_config()
    df_pix, summ = verify_pixel_area(cfg)
    assert summ["verified"] is True
    assert summ["grid_spacing_deg"] == 0.1
    assert summ["cos_phi_checked"] is True
    assert 0.5 <= summ["latitudinal_area_variation_pct"] <= 3.0
    assert len(df_pix) >= 5

    with pytest.raises(ValueError, match="Coordinate"):
        validate_marked_config_raw({"marked": {"mark_columns": ["max_pp", "lon"]}})

    with pytest.raises(ValueError, match="Pixel-area"):
        validate_marked_config_raw(
            {"marked": {"recover_pixel_area": True, "pixel_area_verification": False}}
        )


@pytest.mark.unit
def test_marked_r_script_degenerate_guard_and_mc(tmp_path: Path) -> None:
    """R marked_patterns.R computes finite mark/cross functions and skips degenerate n=1 classes."""
    rng = np.random.default_rng(101)
    n = 90
    xs = rng.uniform(10.0, 110.0, size=n)
    ys = rng.uniform(10.0, 110.0, size=n)
    max_pp = 5.0 + 0.15 * xs + rng.uniform(0.0, 10.0, size=n)
    area_tb = 3000.0 + 400.0 * rng.random(n)
    pp10 = [i < 45 for i in range(n)]
    tb_over = [False] + [True] * (n - 1)  # degenerate binary class (n_false = 1)

    w_poly = Polygon([(0.0, 0.0), (120.0, 0.0), (120.0, 120.0), (0.0, 120.0)])
    in_d = tmp_path / "in"
    out_d = tmp_path / "out"
    in_d.mkdir()
    pd.DataFrame(
        {
            "x_km": xs,
            "y_km": ys,
            "track_id": [f"t{i}" for i in range(n)],
            "max_pp": max_pp,
            "area_tb": area_tb,
            "pp_10rate": pp10,
            "tb_overshoot": tb_over,
        }
    ).to_csv(in_d / "points.csv", index=False)
    (in_d / "window.wkt").write_text(w_poly.wkt, encoding="utf-8")
    (in_d / "config.json").write_text(
        json.dumps(
            {
                "pattern": "SYN_MARK",
                "r_max_km": 28.0,
                "n_r": 15,
                "nsim": 49,
                "alpha": 0.05,
                "rlabel_mode": "rlabel",
                "continuous_marks": ["max_pp", "area_tb"],
                "categorical_marks": ["pp_10rate", "tb_overshoot"],
            }
        ),
        encoding="utf-8",
    )

    repo_root = Path(__file__).resolve().parents[2]
    invoke_r_script(repo_root / "r_scripts" / "marked_patterns.R", in_d, out_d, seed=99)

    mf = pd.read_csv(out_d / "mark_functions.csv")
    cf = pd.read_csv(out_d / "cross_type_functions.csv")
    assert {"markcorr", "markvario", "Kmark"}.issubset(set(mf["function"].unique()))
    assert np.all(mf.loc[mf["function"] == "markcorr", "obs"].dropna() > 0.0)
    assert np.all(mf.loc[mf["function"] == "markvario", "obs"].dropna() >= 0.0)
    assert {"Kcross", "Lcross", "pcfcross"}.issubset(set(cf["function"].unique()))
    assert "tb_overshoot" not in set(cf["mark_col"].unique())

    recs = json.loads((out_d / "marked_test_summary.json").read_text(encoding="utf-8"))
    skipped = [r for r in recs if r.get("mark_col") == "tb_overshoot"]
    assert len(skipped) == 1 and skipped[0]["status"] == "degenerate_class_skipped"
    assert skipped[0]["p_empirical"] is None


@pytest.mark.unit
def test_marked_cli_p4_naive_rejection_and_sparse_guard(tmp_path: Path) -> None:
    """Marked CLI blocks naive rlabel on P4 and handles tiny n=3 cleanly."""
    with pytest.raises(ValueError, match="P4"):
        marked_main(["--pattern", "P4", "--mode", "naive_rlabel"])

    tiny = tmp_path / "tiny.parquet"
    out_d = tmp_path / "out"
    pd.DataFrame({"x_km": [10.0, 20.0, 30.0], "y_km": [10.0, 15.0, 20.0], "max_pp": [5.0, 12.0, 18.0]}).to_parquet(
        tiny, index=False
    )
    assert marked_main(["--input", str(tiny), "--output-dir", str(out_d), "--pattern", "TINY"]) == 0
    st = json.loads((out_d / "marked_status.json").read_text(encoding="utf-8"))
    assert st["status"] == "insufficient_n"


@pytest.mark.unit
def test_dbscan_clustering_validation_kdist_and_repeatability(tmp_path: Path) -> None:
    """DBSCAN produces non-decreasing k-dist, rejects degrees/bad params, and is deterministic."""
    rng = np.random.default_rng(7)
    c1 = rng.normal([20.0, 20.0], 1.5, size=(20, 2))
    c2 = rng.normal([80.0, 80.0], 1.5, size=(20, 2))
    coords = np.vstack([c1, c2, np.array([[50.0, 120.0]])])

    kdf, elbow = compute_k_distance_curve(coords, k=5)
    assert np.all(np.diff(kdf["distance_km"].to_numpy()) >= -1e-12)
    assert elbow > 0.0

    labels = run_metric_dbscan(coords, eps_km=6.0, min_samples=5)
    assert len(set(labels) - {-1}) == 2
    assert labels[-1] == -1

    in_pq = tmp_path / "pts.parquet"
    out1 = tmp_path / "o1.csv"
    out2 = tmp_path / "o2.csv"
    pd.DataFrame({"x_km": coords[:, 0], "y_km": coords[:, 1], "track_id": [f"t{i}" for i in range(41)]}).to_parquet(
        in_pq, index=False
    )
    assert clustering_main(["--input", str(in_pq), "--output", str(out1), "--eps-km", "6", "--min-samples", "5"]) == 0
    assert clustering_main(["--input", str(in_pq), "--output", str(out2), "--eps-km", "6", "--min-samples", "5"]) == 0
    assert out1.read_text(encoding="utf-8") == out2.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="positive"):
        clustering_main(["--input", str(in_pq), "--eps-km", "-1", "--min-samples", "5"])
    with pytest.raises(ValueError, match="min_samples"):
        clustering_main(["--input", str(in_pq), "--eps-km", "10", "--min-samples", "2"])
    with pytest.raises(ValueError, match="EPSG:4326|metric"):
        clustering_main(["--input", str(in_pq), "--crs", "EPSG:4326"])


@pytest.mark.unit
def test_stratification_lst_wide_lon_guard_and_zero_exposure_nan(tmp_path: Path) -> None:
    """Wide-longitude (>15 deg) triggers multi-timezone guard and zero exposure produces NaN."""
    df_col = pd.DataFrame(
        {
            "lon": [-77.55, -75.0, -73.35],
            "time_utc": ["2015-05-01 05:00:00Z", "2015-05-01 06:00:00Z", "2015-05-01 07:00:00Z"],
            "time_local": ["2015-05-01 00:00:00", "2015-05-01 01:00:00", "2015-05-01 02:00:00"],
        }
    )
    audit = audit_timezone_and_lst(df_col)
    assert audit["all_rows_exact_utc5"] is True
    assert audit["max_lst_offset_min"] <= 18.0
    assert audit["wide_longitude_guard_triggered"] is False

    wide_pq = tmp_path / "wide.parquet"
    pd.DataFrame({"lon": np.linspace(-85.0, -65.0, 10), "lat": [6.0] * 10}).to_parquet(wide_pq, index=False)
    with pytest.raises(ValueError, match="Multi-timezone"):
        strat_main(["--input", str(wide_pq)])

    assert math.isnan(_safe_rate(10, 0.0, 296000.0))
