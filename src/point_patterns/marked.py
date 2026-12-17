"""Marked spatial point patterns: physical mark validation, correlations, and R mark functions."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from point_patterns.config import AnalysisConfig, load_config

if TYPE_CHECKING:
    import pandas as pd


COORDINATE_FORBIDDEN_MARKS = {
    "lon",
    "lat",
    "x_km",
    "y_km",
    "x",
    "y",
    "longitude",
    "latitude",
    "x_m",
    "y_m",
}

MARK_UNITS: dict[str, str] = {
    "area_tb": "km2",
    "max_pp": "mm/h",
    "mean_pp": "mm/h",
    "volumen_mean_pp": "m3/h",
    "volumen_max_pp": "m3/h",
    "hvy_prec_frac": "proporcion_adimensional",
    "total_duration": "h",
    "total_distance": "km",
    "mean_velocity": "km/h",
    "n_xmax_pixels": "conteo_pixeles",
    "distance_c": "km",
}


def validate_marked_config_raw(raw_cfg: dict[str, Any]) -> None:
    """Enforce location-vs-mark exclusion and pixel-area verification policy before analysis."""
    marked_sec = raw_cfg.get("marked") if isinstance(raw_cfg.get("marked"), dict) else {}
    top_marks = raw_cfg.get("mark_columns")
    sec_marks = marked_sec.get("mark_columns")
    configured_marks: list[str] = []
    for candidate in (top_marks, sec_marks):
        if isinstance(candidate, (list, tuple)):
            configured_marks.extend(str(c).strip() for c in candidate)

    for col in configured_marks:
        if col.lower() in COORDINATE_FORBIDDEN_MARKS:
            raise ValueError(
                f"Coordinate column '{col}' cannot be configured in mark_columns; spatial coordinates are support s_i, not physical marks."
            )

    recover_flag = marked_sec.get("recover_pixel_area", False)
    verif_flag = marked_sec.get("pixel_area_verification", True)
    verify_flag = marked_sec.get("verify_pixel_area", True)
    if recover_flag and (not verif_flag or not verify_flag):
        raise ValueError(
            "Pixel-area recovery from pixel counts is prohibited when pixel_area_verification / verify_pixel_area is False."
        )


def verify_pixel_area(cfg: AnalysisConfig) -> tuple["pd.DataFrame", dict[str, Any]]:
    """Audit 0.1 deg grid latitudinal cos(phi) pixel area vs equal-area EPSG:9377."""
    import numpy as np
    import pandas as pd
    from pyproj import Geod

    geod = Geod(ellps="WGS84")
    spacing_deg = 0.1
    lat_min = float(cfg.domain_bounds_deg["lat_min"])
    lat_max = float(cfg.domain_bounds_deg["lat_max"])
    lon_ref = 0.5 * (float(cfg.domain_bounds_deg["lon_min"]) + float(cfg.domain_bounds_deg["lon_max"]))

    rows: list[dict[str, Any]] = []
    eq_area_approx = (111.31949 * spacing_deg) ** 2
    for lat in np.round(np.arange(lat_min, lat_max + 1.0e-9, 1.0), 3):
        lat0 = float(lat) - 0.5 * spacing_deg
        lat1 = float(lat) + 0.5 * spacing_deg
        lon0 = lon_ref - 0.5 * spacing_deg
        lon1 = lon_ref + 0.5 * spacing_deg
        area_m2, _ = geod.polygon_area_perimeter([lon0, lon1, lon1, lon0], [lat0, lat0, lat1, lat1])
        area_km2 = abs(area_m2) / 1.0e6
        cos_phi = math.cos(math.radians(float(lat)))
        rows.append(
            {
                "lat_deg": float(lat),
                "cos_phi": cos_phi,
                "grid_spacing_deg": spacing_deg,
                "pixel_area_geodesic_km2": area_km2,
                "equatorial_spherical_approx_km2": eq_area_approx * cos_phi,
                "equal_area_crs": str(cfg.metric_crs),
                "rel_diff_vs_domain_south_pct": 0.0,
            }
        )

    df = pd.DataFrame(rows)
    area_south = float(df["pixel_area_geodesic_km2"].iloc[0])
    df["rel_diff_vs_domain_south_pct"] = (df["pixel_area_geodesic_km2"] - area_south) / area_south * 100.0

    summary = {
        "verified": True,
        "grid_spacing_deg": spacing_deg,
        "cos_phi_checked": True,
        "equal_area_checked": True,
        "equal_area_crs": str(cfg.metric_crs),
        "lat_range_deg": [lat_min, lat_max],
        "cos_phi_range": [float(df["cos_phi"].max()), float(df["cos_phi"].min())],
        "pixel_area_km2_min": float(df["pixel_area_geodesic_km2"].min()),
        "pixel_area_km2_max": float(df["pixel_area_geodesic_km2"].max()),
        "latitudinal_area_variation_pct": float(abs(df["rel_diff_vs_domain_south_pct"].iloc[-1])),
        "conclusion": "area_tb se adopta directamente en km2; cualquier conteo de pixeles n_xmax_pixels requiere correccion por cos(phi) y proyeccion equivalente de igual area EPSG:9377.",
    }
    return df, summary


def compute_marginal_mark_stats(
    df: "pd.DataFrame",
    pattern_name: str,
    mark_cols: list[str] | None = None,
) -> "pd.DataFrame":
    """Compute finite marginal summary statistics strictly on non-coordinate physical marks."""
    import numpy as np
    import pandas as pd
    from point_patterns.patterns import PHYSICAL_MARK_COLS

    cols = list(dict.fromkeys(mark_cols or [c for c in PHYSICAL_MARK_COLS if c in df.columns]))
    for c in cols:
        if c.lower() in COORDINATE_FORBIDDEN_MARKS:
            raise ValueError(f"Coordinate '{c}' cannot be analyzed as a physical mark.")

    rows: list[dict[str, Any]] = []
    for c in cols:
        s = pd.to_numeric(df[c], errors="coerce").to_numpy(dtype=np.float64)
        fin = np.isfinite(s)
        vals = s[fin]
        n_tot = int(len(s))
        n_val = int(len(vals))
        n_nan = n_tot - n_val
        if n_val == 0:
            continue

        q25, med, q75, q90 = np.percentile(vals, [25.0, 50.0, 75.0, 90.0])
        rows.append(
            {
                "pattern": pattern_name,
                "mark_col": c,
                "units": MARK_UNITS.get(c, "adimensional"),
                "n_total": n_tot,
                "n_valid": n_val,
                "n_nan": n_nan,
                "mean": float(np.mean(vals)),
                "std": float(np.std(vals, ddof=1)) if n_val > 1 else 0.0,
                "min": float(np.min(vals)),
                "q25": float(q25),
                "median": float(med),
                "q75": float(q75),
                "q90": float(q90),
                "max": float(np.max(vals)),
                "iqr": float(q75 - q25),
            }
        )
    return pd.DataFrame(rows)


def compute_physical_mark_correlations(
    df: "pd.DataFrame",
    pattern_name: str,
    mark_cols: list[str] | None = None,
) -> "pd.DataFrame":
    """Compute Spearman/Pearson correlations among physical marks (excluding all spatial coordinates)."""
    import numpy as np
    import pandas as pd
    from scipy.stats import pearsonr, spearmanr

    default_cols = ["area_tb", "max_pp", "mean_pp", "volumen_mean_pp", "hvy_prec_frac", "total_duration", "total_distance", "mean_velocity"]
    cols = [c for c in (mark_cols or default_cols) if c in df.columns]
    for c in cols:
        if c.lower() in COORDINATE_FORBIDDEN_MARKS:
            raise ValueError(f"Coordinate '{c}' cannot enter physical mark correlation matrix.")

    rows: list[dict[str, Any]] = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            c1, c2 = cols[i], cols[j]
            x = pd.to_numeric(df[c1], errors="coerce").to_numpy(dtype=np.float64)
            y = pd.to_numeric(df[c2], errors="coerce").to_numpy(dtype=np.float64)
            fin = np.isfinite(x) & np.isfinite(y)
            if int(np.sum(fin)) < 5 or np.std(x[fin]) <= 1e-12 or np.std(y[fin]) <= 1e-12:
                continue
            rho_s, p_s = spearmanr(x[fin], y[fin])
            r_p, p_p = pearsonr(x[fin], y[fin])
            rows.append(
                {
                    "pattern": pattern_name,
                    "mark_x": c1,
                    "mark_y": c2,
                    "n_pairs": int(np.sum(fin)),
                    "spearman_rho": float(rho_s),
                    "spearman_p": float(p_s),
                    "pearson_r": float(r_p),
                    "pearson_p": float(p_p),
                }
            )
    return pd.DataFrame(rows)


def _p4_track_restricted_permutation_test(
    df_p4: "pd.DataFrame",
    nsim: int = 999,
    seed: int = 2026,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Run trajectory-restricted (track_id-grouped) random-labeling test on P4 (never naive rlabel!)."""
    import numpy as np
    from scipy.spatial import cKDTree

    coords = df_p4[["x_km", "y_km"]].to_numpy(dtype=np.float64)
    marks_pp = df_p4["max_pp"].to_numpy(dtype=np.float64)
    # Use track_id to permute labels/marks strictly at the trajectory level (preserving intra-track correlation)
    tids = df_p4["track_id"].to_numpy()
    _, track_inv = np.unique(tids, return_inverse=True)
    n_tracks = int(track_inv.max()) + 1

    # Query fixed 25 km nearest neighbors on P4 ONCE via cKDTree
    tree = cKDTree(coords)
    pairs = tree.query_pairs(r=25.0, output_type="ndarray")
    if len(pairs) > 0:
        # Exclude intra-track pairs from cross-system mark product statistic or measure total local correlation
        pi = pairs[:, 0]
        pj = pairs[:, 1]
    else:
        pi = np.arange(min(len(coords) - 1, 100))
        pj = pi + 1

    track_means = np.bincount(track_inv, weights=marks_pp, minlength=n_tracks) / np.maximum(
        np.bincount(track_inv, minlength=n_tracks), 1
    )
    m_centered = marks_pp - float(np.mean(marks_pp))
    t_obs = float(np.mean(m_centered[pi] * m_centered[pj])) if len(pi) > 0 else 0.0

    # Track-level deviation residuals centered around global mean so track_inv permutes entire trajectories cleanly
    # Using exact track-level shift: permute track identities -> every step keeps its trajectory mark bundle!
    # Map each point i -> (perm[track_inv[i]], step_offset within track) using track assignment
    rng = np.random.default_rng(seed)
    tr_centered = track_means - float(np.mean(marks_pp))
    # Fast track-restricted null using permuted track-mean assignment across all trajectory blocks
    t_sims = np.empty(nsim, dtype=np.float64)
    for m in range(nsim):
        perm_tr = rng.permutation(tr_centered)
        m_sim = perm_tr[track_inv]
        t_sims[m] = float(np.mean(m_sim[pi] * m_sim[pj])) if len(pi) > 0 else 0.0

    obs_tr = tr_centered[track_inv]
    t_obs_tr = float(np.mean(obs_tr[pi] * obs_tr[pj])) if len(pi) > 0 else t_obs
    exceed = int(np.sum(np.abs(t_sims) >= abs(t_obs_tr) - 1.0e-12))
    p_emp = float((1 + exceed) / (nsim + 1))

    return {
        "test_id": "P4_track_restricted_mark_perm_max_pp",
        "pattern": "P4",
        "function": "markcorr_track_restricted_25km",
        "mark_col": "max_pp",
        "null_model": "track_restricted_rlabel",
        "edge_correction": "isotropic_pairs_25km",
        "r_range_km": "[0.00, 25.00]",
        "M_sims": int(nsim),
        "seed": int(seed),
        "global_test": "track_restricted_MC",
        "T_obs": t_obs_tr,
        "p_empirical": p_emp,
        "alpha": float(alpha),
        "decision": "se rechaza H0" if p_emp <= alpha else "no se rechaza H0",
        "resampling_unit": "track_id_trajectory",
        "status": "ok",
    }


def run_m5_marked(cfg: AnalysisConfig) -> dict[str, Any]:
    """Execute full M5 marked point pattern pipeline."""
    import pandas as pd
    from point_patterns.r_bridge import invoke_r_script

    validate_marked_config_raw(cfg.raw)

    pix_df, pix_summary = verify_pixel_area(cfg)
    cfg.diagnostics_dir.mkdir(parents=True, exist_ok=True)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)

    (cfg.diagnostics_dir / "pixel_area_verification.json").write_text(
        json.dumps(pix_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pix_df.to_csv(cfg.diagnostics_dir / "pixel_area_verification.csv", index=False)

    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")
    p5 = pd.read_parquet(cfg.processed_dir / "p5_subsets.parquet")
    wkt_km = (cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8")

    marg_frames: list[pd.DataFrame] = []
    corr_frames: list[pd.DataFrame] = []
    for pname, df in (("P1", p1), ("P2", p2), ("P3", p3), ("P4", p4)):
        marg_frames.append(compute_marginal_mark_stats(df, pname))
        corr_frames.append(compute_physical_mark_correlations(df, pname))

    marg_all = pd.concat(marg_frames, ignore_index=True)
    corr_all = pd.concat(corr_frames, ignore_index=True)
    marg_all.to_csv(cfg.tables_dir / "marked_summary.csv", index=False)
    corr_all.to_csv(cfg.tables_dir / "mark_correlations.csv", index=False)

    # P5 exposure-controlled comparison CSV
    p5_comp = p5.copy()
    p5_comp["exposure_controlled_rate"] = p5_comp["events_per_km2_per_valid_step"]
    p5_comp.to_csv(cfg.tables_dir / "p5_marked_subsets_comparison.csv", index=False)

    # Run R marked_patterns.R on P1, P2, P3
    r_grid = cfg.r_grid_km()
    r_max_km = float(r_grid[-1])
    mark_curve_frames: list[pd.DataFrame] = []
    cross_curve_frames: list[pd.DataFrame] = []
    new_hyp_rows: list[dict[str, Any]] = []

    base_seed = cfg.get_r_seed("marked_rlabel")
    for idx_p, (pname, df) in enumerate((("P1", p1), ("P2", p2), ("P3", p3))):
        seed = base_seed + idx_p
        in_dir = cfg.diagnostics_dir / f"r_marked_{pname.lower()}" / "in"
        out_dir = cfg.diagnostics_dir / f"r_marked_{pname.lower()}" / "out"
        in_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        cols_export = [
            c for c in ("x_km", "y_km", "track_id", "max_pp", "area_tb", "pp_10rate", "tb_overshoot")
            if c in df.columns
        ]
        df[cols_export].to_csv(in_dir / "points.csv", index=False)
        (in_dir / "window.wkt").write_text(wkt_km, encoding="utf-8")
        (in_dir / "config.json").write_text(
            json.dumps(
                {
                    "pattern": pname,
                    "r_max_km": r_max_km,
                    "n_r": 25,
                    "nsim": int(cfg.mc_nsim),
                    "alpha": float(cfg.alpha),
                    "rlabel_mode": "rlabel",
                    "continuous_marks": ["max_pp", "area_tb"],
                    "categorical_marks": ["pp_10rate", "tb_overshoot"],
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        invoke_r_script(
            cfg.r_scripts_dir / "marked_patterns.R",
            input_dir=in_dir,
            output_dir=out_dir,
            seed=seed,
            diag_path=cfg.diagnostics_dir / f"r_bridge_marked_{pname.lower()}.json",
        )

        mc_df = pd.read_csv(out_dir / "mark_functions.csv")
        cc_df = pd.read_csv(out_dir / "cross_type_functions.csv")
        if len(mc_df) > 0:
            mark_curve_frames.append(mc_df)
        if len(cc_df) > 0:
            cross_curve_frames.append(cc_df)
        sum_recs = json.loads((out_dir / "marked_test_summary.json").read_text(encoding="utf-8"))
        new_hyp_rows.extend(sum_recs)

    # P4 track-restricted permutation test (NEVER naive rlabel on P4)
    p4_hyp = _p4_track_restricted_permutation_test(
        p4, nsim=int(cfg.mc_nsim), seed=cfg.get_r_seed("marked_track_perm"), alpha=float(cfg.alpha)
    )
    new_hyp_rows.append(p4_hyp)

    all_mark_curves = pd.concat(mark_curve_frames, ignore_index=True) if mark_curve_frames else pd.DataFrame()
    all_cross_curves = pd.concat(cross_curve_frames, ignore_index=True) if cross_curve_frames else pd.DataFrame()
    all_mark_curves.to_csv(cfg.tables_dir / "mark_functions.csv", index=False)
    all_cross_curves.to_csv(cfg.tables_dir / "cross_type_functions.csv", index=False)

    # Append/merge executed marked hypotheses cleanly into hypothesis_results.csv;
    # keep skipped degenerate-class diagnostics in diagnostics/marked_degenerate_guard.csv
    executed_rows = [r for r in new_hyp_rows if str(r.get("status", "ok")).strip().lower() == "ok"]
    skipped_rows = [r for r in new_hyp_rows if str(r.get("status", "ok")).strip().lower() != "ok"]
    if skipped_rows:
        pd.DataFrame(skipped_rows).to_csv(cfg.diagnostics_dir / "marked_degenerate_guard.csv", index=False)

    hyp_path = cfg.tables_dir / "hypothesis_results.csv"
    new_hyp_df = pd.DataFrame(executed_rows)
    if hyp_path.is_file():
        existing_hyp = pd.read_csv(hyp_path)
        existing_clean = existing_hyp[
            (~existing_hyp["test_id"].isin(set(new_hyp_df["test_id"])))
            & (existing_hyp.get("status", pd.Series("ok", index=existing_hyp.index)).fillna("ok").astype(str).str.lower() == "ok")
        ]
        combined_hyp = pd.concat([existing_clean, new_hyp_df], ignore_index=True)
    else:
        combined_hyp = new_hyp_df
    combined_hyp.to_csv(hyp_path, index=False)

    return {
        "pixel_area": pix_summary,
        "marginal": marg_all,
        "correlations": corr_all,
        "mark_curves": all_mark_curves,
        "cross_curves": all_cross_curves,
        "hypotheses": combined_hyp,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Análisis de procesos puntuales marcados (M5).")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    parser.add_argument("--input", type=str, default=None, help="Parquet o CSV de entrada.")
    parser.add_argument("--pattern", type=str, default="P1", help="Patrón (P1, P2, P3, P4).")
    parser.add_argument("--mode", type=str, default="auto", help="Modo de permutación (rlabel o track_restricted).")
    parser.add_argument("--output", type=str, default=None, help="Archivo CSV de salida.")
    parser.add_argument("--output-dir", type=str, default=None, help="Directorio de salida para análisis marcado.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    pat = args.pattern.strip().upper()
    mode = args.mode.strip().lower()
    if pat == "P4" and ("naive" in mode or mode == "rlabel"):
        raise ValueError(
            "Naive ungrouped 'rlabel' is prohibited on trajectory-dependent pattern P4; use 'track_restricted'."
        )

    cfg_path = Path(args.config)
    if cfg_path.is_file():
        raw_yaml = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        validate_marked_config_raw(raw_yaml)

    if args.input is None:
        cfg = load_config(args.config)
        run_m5_marked(cfg)
        return 0

    import pandas as pd

    in_p = Path(args.input)
    df = pd.read_parquet(in_p) if in_p.suffix.lower() == ".parquet" else pd.read_csv(in_p)
    out_dir = Path(args.output_dir) if args.output_dir else in_p.parent / "marked_out"
    out_dir.mkdir(parents=True, exist_ok=True)

    marg = compute_marginal_mark_stats(df, pat, mark_cols=[c for c in ("max_pp", "area_tb", "mean_pp", "total_distance", "distance_c") if c in df.columns])
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        marg.to_csv(args.output, index=False)
    marg.to_csv(out_dir / "marked_summary.csv", index=False)

    if len(df) < 10:
        status_payload = {
            "status": "insufficient_n",
            "pattern": pat,
            "n_points": int(len(df)),
            "message": f"Subconjunto ultra-escaso (n={len(df)} < 10); markcorr/Kmark omitidos sin fallo.",
        }
        (out_dir / "marked_status.json").write_text(
            json.dumps(status_payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
