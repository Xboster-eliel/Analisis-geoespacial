"""Formal point-process construction X = {(s_i, t_i, m_i, id_i)} and P1-P5 builders."""

from __future__ import annotations

import argparse
from datetime import timedelta
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from shapely import wkt as shapely_wkt

from point_patterns.config import AnalysisConfig, load_config
from point_patterns.geometry_crs import (
    audit_crs_distortion,
    build_exposure_summary,
    build_observation_window_w,
    project_lon_lat_to_km,
)
from point_patterns.io_validation import run_quality_control

PHYSICAL_MARK_COLS: tuple[str, ...] = (
    "area_tb",
    "tb_overshoot",
    "pp_10rate",
    "volumen_mean_pp",
    "volumen_max_pp",
    "mean_pp",
    "max_pp",
    "n_xmax_pixels",
    "mean_pp_above_rate",
    "hvy_prec_frac",
    "distance_c",
    "direction",
    "u",
    "v",
    "total_duration",
    "total_distance",
    "mean_velocity",
)


def _empty_pattern_df(include_censor_col: str | None = None) -> pd.DataFrame:
    cols = [
        "track_id",
        "polygon_id",
        "time_utc",
        "time_local",
        "lon",
        "lat",
        "x_km",
        "y_km",
        *PHYSICAL_MARK_COLS,
        "year_source",
        "source_file",
        "qc_accepted_primary",
        "border_truncated",
        "batch_censored",
        "single_step_flag",
    ]
    if include_censor_col:
        cols.append(include_censor_col)
    return pd.DataFrame(columns=cols)


def _extract_centroids_lon_lat(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    if "lon" in df.columns and "lat" in df.columns and df["lon"].notna().all():
        return df["lon"].to_numpy(dtype=np.float64), df["lat"].to_numpy(dtype=np.float64)
    lons = np.full(len(df), np.nan, dtype=np.float64)
    lats = np.full(len(df), np.nan, dtype=np.float64)
    for i, val in enumerate(df["centroids"].tolist()):
        if isinstance(val, str) and val.strip():
            pt = shapely_wkt.loads(val)
            lons[i] = float(pt.x)
            lats[i] = float(pt.y)
    return lons, lats


def build_p5_subsets(
    patterns_map: dict[str, pd.DataFrame],
    total_exposure_hours: float,
    w_area_km2: float,
    cfg: AnalysisConfig,
) -> pd.DataFrame:
    """Build justified P5 marked subsets based on physical regimes and exploratory quantiles."""
    rows: list[dict[str, Any]] = []
    denom = max(float(total_exposure_hours) * float(w_area_km2), 1.0e-12)

    for pname in ("P1", "P2", "P3"):
        df = patterns_map[pname]
        if df.empty:
            continue

        # Physical precipitation threshold pp_10rate (>= 10 mm/h vs < 10 mm/h)
        for flag_val, tag, label in (
            (True, "pp10_true", "pp_10rate == True (max_pp >= 10 mm/h)"),
            (False, "pp10_false", "pp_10rate == False (max_pp < 10 mm/h)"),
        ):
            sub = df[df["pp_10rate"].astype(bool) == flag_val]
            n_pts = int(len(sub))
            if n_pts > 0:
                rows.append(
                    {
                        "subset_id": f"{pname.lower()}_{tag}",
                        "base_pattern": pname,
                        "mark_col": "pp_10rate",
                        "criterion": label,
                        "threshold_low": 10.0 if flag_val else 0.0,
                        "threshold_high": float(sub["max_pp"].max()) if flag_val else 10.0,
                        "n_points": n_pts,
                        "exposure_hours": float(total_exposure_hours),
                        "area_km2": float(w_area_km2),
                        "events_per_km2_per_valid_step": float(n_pts) / denom,
                    }
                )

        # Quantile partitions on physical marks (never coordinates)
        for mark_col in cfg.patterns["P5_subsets"]["quantile_marks"]:
            if mark_col not in df.columns:
                continue
            vals = df[mark_col].dropna().astype(float)
            if len(vals) < 10:
                continue
            q25, q50, q75, q90 = np.quantile(vals, [0.25, 0.50, 0.75, 0.90])
            strata_defs = [
                ("q1_bajo", f"{mark_col} <= Q25 ({q25:.2f})", float(vals.min()), float(q25), vals <= q25),
                ("q2_medio_bajo", f"Q25 ({q25:.2f}) < {mark_col} <= Q50 ({q50:.2f})", float(q25), float(q50), (vals > q25) & (vals <= q50)),
                ("q3_medio_alto", f"Q50 ({q50:.2f}) < {mark_col} <= Q75 ({q75:.2f})", float(q50), float(q75), (vals > q50) & (vals <= q75)),
                ("q4_alto", f"{mark_col} > Q75 ({q75:.2f})", float(q75), float(vals.max()), vals > q75),
                ("p90_extremo", f"{mark_col} >= P90 ({q90:.2f})", float(q90), float(vals.max()), vals >= q90),
            ]
            for qtag, crit, tlo, thi, mask in strata_defs:
                n_pts = int(mask.sum())
                if n_pts > 0:
                    rows.append(
                        {
                            "subset_id": f"{pname.lower()}_{mark_col}_{qtag}",
                            "base_pattern": pname,
                            "mark_col": mark_col,
                            "criterion": crit,
                            "threshold_low": tlo,
                            "threshold_high": thi,
                            "n_points": n_pts,
                            "exposure_hours": float(total_exposure_hours),
                            "area_km2": float(w_area_km2),
                            "events_per_km2_per_valid_step": float(n_pts) / denom,
                        }
                    )

        # Convective core fraction regime (hvy_prec_frac median split within valid [0,1])
        hvy = df["hvy_prec_frac"].dropna()
        hvy_valid = hvy[(hvy >= 0.0) & (hvy <= 1.0)]
        if len(hvy_valid) >= 10:
            med_hvy = float(hvy_valid.median())
            for htag, crit, mask in (
                ("hvy_low", f"hvy_prec_frac <= mediana ({med_hvy:.4f})", df["hvy_prec_frac"] <= med_hvy),
                ("hvy_high", f"hvy_prec_frac > mediana ({med_hvy:.4f}) & <= 1.0", (df["hvy_prec_frac"] > med_hvy) & (df["hvy_prec_frac"] <= 1.0)),
            ):
                n_pts = int(mask.sum())
                if n_pts > 0:
                    rows.append(
                        {
                            "subset_id": f"{pname.lower()}_{htag}",
                            "base_pattern": pname,
                            "mark_col": "hvy_prec_frac",
                            "criterion": crit,
                            "threshold_low": 0.0 if htag == "hvy_low" else med_hvy,
                            "threshold_high": med_hvy if htag == "hvy_low" else 1.0,
                            "n_points": n_pts,
                            "exposure_hours": float(total_exposure_hours),
                            "area_km2": float(w_area_km2),
                            "events_per_km2_per_valid_step": float(n_pts) / denom,
                        }
                    )

    if not rows:
        return pd.DataFrame(
            columns=[
                "subset_id",
                "base_pattern",
                "mark_col",
                "criterion",
                "threshold_low",
                "threshold_high",
                "n_points",
                "exposure_hours",
                "area_km2",
                "events_per_km2_per_valid_step",
            ]
        )
    return pd.DataFrame(rows)


def build_patterns(
    df_qc: pd.DataFrame,
    w_area_km2: float,
    cfg: AnalysisConfig,
    output_dir: Path | str | None = None,
) -> dict[str, pd.DataFrame]:
    """Construct P1 (initiation), P2 (dissipation), P3 (max attr), P4 (occupation), and P5 (subsets)."""
    out_path = Path(output_dir) if output_dir is not None else cfg.processed_dir
    out_path.mkdir(parents=True, exist_ok=True)

    if df_qc.empty:
        empty_map = {
            "P1": _empty_pattern_df("censoring_init"),
            "P2": _empty_pattern_df("censoring_diss"),
            "P3": _empty_pattern_df("censoring_max"),
            "P4": _empty_pattern_df(None),
            "P5": build_p5_subsets({"P1": pd.DataFrame(), "P2": pd.DataFrame(), "P3": pd.DataFrame()}, 0.0, w_area_km2, cfg),
        }
        empty_map["P1"].to_parquet(out_path / "p1_initiation.parquet", index=False)
        empty_map["P2"].to_parquet(out_path / "p2_dissipation.parquet", index=False)
        empty_map["P3"].to_parquet(out_path / "p3_max_attr.parquet", index=False)
        empty_map["P4"].to_parquet(out_path / "p4_occupation.parquet", index=False)
        empty_map["P5"].to_parquet(out_path / "p5_subsets.parquet", index=False)
        return empty_map

    work = df_qc.copy()
    if "qc_accepted_primary" in work.columns:
        work = work[work["qc_accepted_primary"].astype(bool)].copy()

    if "time_utc" not in work.columns:
        work["time_utc"] = pd.to_datetime(work["time"], errors="coerce", utc=True)
    else:
        work["time_utc"] = pd.to_datetime(work["time_utc"], errors="coerce", utc=True)

    utc_offset = int(cfg.project.get("utc_offset_hours", -5))
    work["time_local"] = work["time_utc"].dt.tz_localize(None) + timedelta(hours=utc_offset)

    lons, lats = _extract_centroids_lon_lat(work)
    work["lon"] = lons
    work["lat"] = lats
    x_km, y_km = project_lon_lat_to_km(lons, lats, cfg.metric_crs, cfg.source_crs)
    work["x_km"] = x_km
    work["y_km"] = y_km

    # Drop heavy WKT polygon strings from P1-P4 processed tables (preserved in raw + interim)
    keep_qc = [c for c in work.columns if c.startswith("qc_")]
    base_cols = [
        "track_id",
        "polygon_id",
        "time_utc",
        "time_local",
        "lon",
        "lat",
        "x_km",
        "y_km",
        *[c for c in PHYSICAL_MARK_COLS if c in work.columns],
        "id_xmax",
        "year_source",
        "source_file",
        *keep_qc,
    ]
    base_cols = list(dict.fromkeys([c for c in base_cols if c in work.columns]))
    p4_df = work[base_cols].sort_values(["track_id", "time_utc", "polygon_id"], kind="mergesort").reset_index(drop=True)

    global_t_min = p4_df["time_utc"].min()
    global_t_max = p4_df["time_utc"].max()
    edge_flag = p4_df["qc_edge_contact_any"].astype(bool) if "qc_edge_contact_any" in p4_df.columns else pd.Series(False, index=p4_df.index)
    batch_flag = p4_df["qc_batch_censored"].astype(bool) if "qc_batch_censored" in p4_df.columns else pd.Series(False, index=p4_df.index)
    single_flag = p4_df["qc_single_step"].astype(bool) if "qc_single_step" in p4_df.columns else (p4_df.groupby("track_id")["polygon_id"].transform("size") == 1)

    p4_df["border_truncated"] = edge_flag
    p4_df["batch_censored"] = batch_flag
    p4_df["single_step_flag"] = single_flag

    # P1: Initiation observed (first chronological observation per track_id)
    p1_df = (
        p4_df.sort_values(["track_id", "time_utc", "polygon_id"], ascending=[True, True, True], kind="mergesort")
        .drop_duplicates(subset=["track_id"], keep="first")
        .copy()
        .reset_index(drop=True)
    )
    p1_df["censoring_init"] = (
        (p1_df["time_utc"] == global_t_min)
        | p1_df["batch_censored"]
        | p1_df["border_truncated"]
    )

    # P2: Dissipation observed (last chronological observation per track_id)
    p2_df = (
        p4_df.sort_values(["track_id", "time_utc", "polygon_id"], ascending=[True, True, True], kind="mergesort")
        .drop_duplicates(subset=["track_id"], keep="last")
        .copy()
        .reset_index(drop=True)
    )
    p2_df["censoring_diss"] = (
        (p2_df["time_utc"] == global_t_max)
        | p2_df["batch_censored"]
        | p2_df["border_truncated"]
    )

    # P3: Maximum physical attribute (max_pp desc, earliest time asc, area_tb desc, polygon_id asc)
    p3_df = (
        p4_df.sort_values(
            ["track_id", "max_pp", "time_utc", "area_tb", "polygon_id"],
            ascending=[True, False, True, False, True],
            kind="mergesort",
        )
        .drop_duplicates(subset=["track_id"], keep="first")
        .copy()
        .reset_index(drop=True)
    )
    p3_df["censoring_max"] = p3_df["batch_censored"] | p3_df["border_truncated"]

    total_exposure_hours = float(p4_df["time_utc"].nunique())
    p5_df = build_p5_subsets(
        {"P1": p1_df, "P2": p2_df, "P3": p3_df},
        total_exposure_hours=total_exposure_hours,
        w_area_km2=w_area_km2,
        cfg=cfg,
    )

    p1_df.to_parquet(out_path / "p1_initiation.parquet", index=False)
    p2_df.to_parquet(out_path / "p2_dissipation.parquet", index=False)
    p3_df.to_parquet(out_path / "p3_max_attr.parquet", index=False)
    p4_df.to_parquet(out_path / "p4_occupation.parquet", index=False)
    p5_df.to_parquet(out_path / "p5_subsets.parquet", index=False)

    return {
        "P1": p1_df,
        "P2": p2_df,
        "P3": p3_df,
        "P4": p4_df,
        "P5": p5_df,
    }


def run_m2_full_pipeline(cfg: AnalysisConfig) -> dict[str, Any]:
    """Execute complete M2 pipeline: QC, CRS audit, Window W, P1-P5, and exposure summary."""
    df_qc, qc_summary = run_quality_control(
        input_path=cfg.raw_parquet,
        output_path=cfg.interim_dir / "mcs_qc.parquet",
        summary_path=cfg.interim_dir / "raw_checksum_manifest.json",
        expected_sha256=cfg.raw_parquet_sha256,
        config=cfg,
    )

    df_crs, crs_payload = audit_crs_distortion(cfg)
    cfg.diagnostics_dir.mkdir(parents=True, exist_ok=True)
    df_crs.to_csv(cfg.diagnostics_dir / "crs_distortion.csv", index=False)
    (cfg.diagnostics_dir / "crs_distortion.json").write_text(
        json.dumps(crs_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    gdf_w, _ = build_observation_window_w(
        cfg,
        output_gpkg=cfg.processed_dir / "window_w.gpkg",
        output_wkt_km=cfg.processed_dir / "window_w_km.wkt",
    )
    w_area_km2 = float(gdf_w["area_km2"].iloc[0])

    patterns = build_patterns(df_qc, w_area_km2=w_area_km2, cfg=cfg, output_dir=cfg.processed_dir)
    exp_df = build_exposure_summary(
        patterns["P1"],
        patterns["P4"],
        w_area_km2=w_area_km2,
        output_path=cfg.processed_dir / "exposure_summary.parquet",
    )
    return {
        "qc_summary": qc_summary,
        "crs_audit": crs_payload,
        "w_area_km2": w_area_km2,
        "p1_count": len(patterns["P1"]),
        "p2_count": len(patterns["P2"]),
        "p3_count": len(patterns["P3"]),
        "p4_count": len(patterns["P4"]),
        "p5_count": len(patterns["P5"]),
        "exposure_rows": len(exp_df),
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Construcción determinística de patrones P1-P5 para sistemas convectivos ATRACKCS."
    )
    parser.add_argument("--input", type=str, default=None, help="Parquet QC o crudo de entrada.")
    parser.add_argument("--output-dir", type=str, default=None, help="Directorio de salida para P1-P5.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.input is None:
        run_m2_full_pipeline(cfg)
        return 0

    in_path = Path(args.input)
    df_in = pd.read_parquet(in_path)
    if not df_in.empty and "qc_accepted_primary" not in df_in.columns:
        df_in, _ = run_quality_control(in_path, output_path=None, summary_path=None, config=cfg)

    gdf_w, _ = build_observation_window_w(cfg, output_gpkg=None, output_wkt_km=None)
    w_area_km2 = float(gdf_w["area_km2"].iloc[0])
    out_dir = Path(args.output_dir) if args.output_dir else cfg.processed_dir
    build_patterns(df_in, w_area_km2=w_area_km2, cfg=cfg, output_dir=out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
