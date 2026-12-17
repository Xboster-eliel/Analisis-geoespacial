"""Unit tests for M4 second-order R/spatstat bridge and trajectory-level MC tests."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Polygon

from point_patterns.r_bridge import (
    _p4_trajectory_block_shift_test,
    invoke_r_script,
    locate_rscript,
    main as r_bridge_main,
)


@pytest.mark.unit
def test_locate_rscript_and_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """locate_rscript resolves conda Rscript and rejects broken RSCRIPT_BIN overrides."""
    exe = locate_rscript()
    assert Path(exe).is_file()

    monkeypatch.setenv("RSCRIPT_BIN", str(tmp_path / "missing_rscript.exe"))
    with pytest.raises(FileNotFoundError):
        locate_rscript()


@pytest.mark.unit
def test_r_bridge_cli_enforces_seed_mc_and_p4_guard(tmp_path: Path) -> None:
    """CLI strictly rejects missing seed, low mc_sims without justification, and CSR_independent on P4."""
    in_d = tmp_path / "in"
    out_d = tmp_path / "out"
    in_d.mkdir()
    out_d.mkdir()

    with pytest.raises(ValueError, match="seed"):
        r_bridge_main(["--script", "r_scripts/kde_bandwidths.R", "--input-dir", str(in_d), "--output-dir", str(out_d)])

    with pytest.raises(ValueError, match="mc_sims"):
        r_bridge_main([
            "--script",
            "r_scripts/kde_bandwidths.R",
            "--input-dir",
            str(in_d),
            "--output-dir",
            str(out_d),
            "--seed",
            "42",
            "--mc-sims",
            "19",
        ])

    with pytest.raises(ValueError, match="CSR_independent"):
        r_bridge_main([
            "--script",
            "r_scripts/kde_bandwidths.R",
            "--input-dir",
            str(in_d),
            "--output-dir",
            str(out_d),
            "--seed",
            "42",
            "--pattern",
            "P4",
            "--null-model",
            "CSR_independent",
        ])


@pytest.mark.unit
def test_second_order_r_deterministic_on_clustered_synthetic(tmp_path: Path) -> None:
    """R second_order.R produces deterministic curves, global p-values, and Spanish decisions."""
    rng = np.random.default_rng(314)
    cx = rng.uniform(25.0, 95.0, size=8)
    cy = rng.uniform(25.0, 95.0, size=8)
    pts_x = np.concatenate([rng.normal(cx[i], 3.0, size=10) for i in range(8)])
    pts_y = np.concatenate([rng.normal(cy[i], 3.0, size=10) for i in range(8)])
    pts_x = np.clip(pts_x, 2.0, 118.0)
    pts_y = np.clip(pts_y, 2.0, 118.0)

    w_poly = Polygon([(0.0, 0.0), (120.0, 0.0), (120.0, 120.0), (0.0, 120.0)])
    in_d = tmp_path / "in"
    out_1 = tmp_path / "out1"
    out_2 = tmp_path / "out2"
    in_d.mkdir()
    pd.DataFrame({"x_km": pts_x, "y_km": pts_y, "track_id": [f"t{i // 10}" for i in range(80)]}).to_csv(
        in_d / "points.csv", index=False
    )
    (in_d / "window.wkt").write_text(w_poly.wkt, encoding="utf-8")
    (in_d / "config.json").write_text(
        json.dumps(
            {
                "pattern": "SYN",
                "r_max_km": 28.0,
                "n_r": 21,
                "nsim": 49,
                "alpha": 0.05,
                "bw_bg_km": 40.0,
            }
        ),
        encoding="utf-8",
    )

    repo_root = Path(__file__).resolve().parents[2]
    script_p = repo_root / "r_scripts" / "second_order.R"
    invoke_r_script(script_p, in_d, out_1, seed=2026)
    invoke_r_script(script_p, in_d, out_2, seed=2026)

    c1 = (out_1 / "second_order_curves.csv").read_text(encoding="utf-8")
    c2 = (out_2 / "second_order_curves.csv").read_text(encoding="utf-8")
    assert c1 == c2

    curves = pd.read_csv(out_1 / "second_order_curves.csv")
    fns = set(curves["function"].unique())
    assert {"G", "F", "J", "K", "L", "pcf", "Kinhom", "Linhom", "pcfinhom"}.issubset(fns)

    recs = json.loads((out_1 / "test_summary.json").read_text(encoding="utf-8"))
    assert len(recs) >= 4
    for r in recs:
        p = float(r["p_empirical"])
        m = int(r["M_sims"])
        assert (1.0 / (m + 1.0)) <= p <= 1.0
        assert r["decision"] in ("se rechaza H0", "no se rechaza H0")


@pytest.mark.unit
def test_p4_trajectory_block_shift_preserves_track_resampling() -> None:
    """Trajectory block-shift test on P4 uses track_id resampling with valid Monte Carlo bounds."""
    w_poly = Polygon([(0.0, 0.0), (200.0, 0.0), (200.0, 200.0), (0.0, 200.0)])
    rows = []
    for tid in range(20):
        bx = 40.0 + (tid % 5) * 25.0
        by = 40.0 + (tid // 5) * 25.0
        for step in range(4):
            rows.append({"track_id": f"trk_{tid}", "x_km": bx + step * 3.0, "y_km": by + step * 1.5})
    df_p4 = pd.DataFrame(rows)
    res = _p4_trajectory_block_shift_test(df_p4, w_poly, nsim=29, seed=77, alpha=0.05)
    assert res["resampling_unit"] == "track_id_trajectory"
    assert res["null_model"] == "trajectory_block_shift"
    assert (1.0 / 30.0) <= res["p_empirical"] <= 1.0
    assert res["decision"] in ("se rechaza H0", "no se rechaza H0")
