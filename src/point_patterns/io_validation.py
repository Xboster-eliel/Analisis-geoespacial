"""Non-destructive raw checksum verification and quality-control engine (Frente B)."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from shapely import wkt as shapely_wkt

from point_patterns.config import AnalysisConfig, load_config

RAW_COLUMNS_25: tuple[str, ...] = (
    "track_id",
    "polygon_id",
    "time",
    "geometry",
    "area_tb",
    "tb_overshoot",
    "pp_10rate",
    "volumen_mean_pp",
    "volumen_max_pp",
    "mean_pp",
    "max_pp",
    "id_xmax",
    "n_xmax_pixels",
    "mean_pp_above_rate",
    "hvy_prec_frac",
    "centroids",
    "distance_c",
    "direction",
    "u",
    "v",
    "total_duration",
    "total_distance",
    "mean_velocity",
    "year_source",
    "source_file",
)


def compute_sha256(path: Path | str, chunk_size: int = 1024 * 1024) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file."""
    file_path = Path(path)
    digest = hashlib.sha256()
    with file_path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest().lower()


def validate_raw_schema(df: pd.DataFrame) -> None:
    """Ensure all 25 expected extended-ATRACKCS columns are present."""
    missing = [col for col in RAW_COLUMNS_25 if col not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required raw dataset columns ({len(missing)}): {missing}"
        )


def _parse_wkt_geometries(
    series: pd.Series, *, is_point: bool = False
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Parse WKT strings safely without failing on malformed individual rows."""
    n = len(series)
    invalid = np.zeros(n, dtype=bool)
    bounds = np.full((n, 4), np.nan, dtype=np.float64)
    cx = np.full(n, np.nan, dtype=np.float64)
    cy = np.full(n, np.nan, dtype=np.float64)

    for idx, raw_val in enumerate(series.tolist()):
        if not isinstance(raw_val, str) or not raw_val.strip():
            invalid[idx] = True
            continue
        try:
            geom = shapely_wkt.loads(raw_val)
        except Exception:
            invalid[idx] = True
            continue
        if geom.is_empty or not geom.is_valid:
            invalid[idx] = True
            continue
        b = geom.bounds
        if len(b) != 4 or not all(np.isfinite(b)):
            invalid[idx] = True
            continue
        minx, miny, maxx, maxy = b
        if not (-180.0 <= minx <= 180.0 and -180.0 <= maxx <= 180.0):
            invalid[idx] = True
            continue
        if not (-90.0 <= miny <= 90.0 and -90.0 <= maxy <= 90.0):
            invalid[idx] = True
            continue
        bounds[idx] = (minx, miny, maxx, maxy)
        if is_point:
            px, py = float(geom.x), float(geom.y)
            if not (np.isfinite(px) and np.isfinite(py)):
                invalid[idx] = True
                continue
            cx[idx] = px
            cy[idx] = py
        else:
            c = geom.centroid
            cx[idx] = float(c.x)
            cy[idx] = float(c.y)

    return invalid, bounds, cx, cy, np.hypot(cx, cy)


def run_quality_control(
    input_path: Path | str,
    output_path: Path | str | None = None,
    summary_path: Path | str | None = None,
    expected_sha256: str | None = None,
    config: AnalysisConfig | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run non-destructive quality control and checksum verification on raw data."""
    in_path = Path(input_path)
    if not in_path.is_file():
        raise FileNotFoundError(f"Input dataset not found: {in_path}")

    actual_sha = compute_sha256(in_path)
    actual_bytes = int(in_path.stat().st_size)

    target_sha = expected_sha256
    if target_sha is None and config is not None and in_path.resolve() == config.raw_parquet.resolve():
        target_sha = config.raw_parquet_sha256

    if target_sha is not None and actual_sha != target_sha.strip().lower():
        raise ValueError(
            f"SHA-256 checksum mismatch for {in_path}: expected {target_sha}, got {actual_sha}"
        )

    df = pd.read_parquet(in_path).copy()
    validate_raw_schema(df)

    qc_cfg = config.qc if config is not None else {}
    bounds_deg = (
        config.domain_bounds_deg
        if config is not None
        else {"lon_min": -77.65, "lon_max": -73.25, "lat_min": 3.95, "lat_max": 9.45}
    )
    vol_rel_tol = float(qc_cfg.get("vol_rel_tol", 1.0e-4))
    max_hvy_frac = float(qc_cfg.get("max_hvy_prec_frac", 1.0))
    edge_tol_deg = float(qc_cfg.get("edge_contact_tol_deg", 0.01))

    # Timestamp parsing
    ts_utc = pd.to_datetime(df["time"], errors="coerce", utc=True)
    df["time_utc"] = ts_utc
    df["qc_invalid_time"] = ts_utc.isna()

    # Duplicate checks
    df["qc_duplicate_track_time"] = df.duplicated(subset=["track_id", "time"], keep=False)
    df["qc_duplicate_polygon_id"] = df.duplicated(subset=["polygon_id"], keep=False)

    # Geometry & centroid WKT parsing
    inv_geom, geom_bounds, geom_cx, geom_cy, _ = _parse_wkt_geometries(
        df["geometry"], is_point=False
    )
    inv_cent, _, cent_lon, cent_lat, _ = _parse_wkt_geometries(
        df["centroids"], is_point=True
    )

    df["lon"] = cent_lon
    df["lat"] = cent_lat
    df["qc_invalid_wkt"] = inv_geom | inv_cent
    df["qc_invalid_coords"] = (
        inv_cent
        | ~np.isfinite(cent_lon)
        | ~np.isfinite(cent_lat)
        | (cent_lon < -180.0)
        | (cent_lon > 180.0)
        | (cent_lat < -90.0)
        | (cent_lat > 90.0)
    )

    cent_diff = np.hypot(cent_lon - geom_cx, cent_lat - geom_cy)
    df["qc_centroid_geom_offset_deg"] = cent_diff
    df["qc_centroid_differs_from_geom"] = np.where(
        np.isfinite(cent_diff), cent_diff > 1.0e-4, False
    )

    # Track ordering and kinematic checks (preserving original row order)
    n_rows = len(df)
    if n_rows > 0:
        sort_frame = pd.DataFrame(
            {
                "orig_idx": np.arange(n_rows),
                "track_id": df["track_id"].to_numpy(),
                "ts": ts_utc.to_numpy(),
                "polygon_id": df["polygon_id"].to_numpy(),
            }
        ).sort_values(["track_id", "ts", "polygon_id"], kind="mergesort")
        step_idx_sorted = sort_frame.groupby("track_id", sort=False).cumcount().to_numpy()
        step_idx = np.empty(n_rows, dtype=np.int64)
        step_idx[sort_frame["orig_idx"].to_numpy()] = step_idx_sorted
        track_row_count = df.groupby("track_id")["polygon_id"].transform("size").to_numpy()
    else:
        step_idx = np.empty(0, dtype=np.int64)
        track_row_count = np.empty(0, dtype=np.int64)

    dist_na = df["distance_c"].isna().to_numpy()
    dur_gt1 = (df["total_duration"].fillna(0) > 1).to_numpy()
    df["qc_kinematic_nan"] = ((step_idx > 0) | ((track_row_count == 1) & dur_gt1)) & dist_na
    df["qc_zero_disp"] = (df["distance_c"] == 0.0).fillna(False)

    # Physical magnitude & internal consistency flags
    df["qc_hvy_frac_gt1"] = (df["hvy_prec_frac"] > max_hvy_frac).fillna(False)
    expected_vol_max = df["area_tb"] * df["max_pp"] * 1000.0
    vol_diff = (df["volumen_max_pp"] - expected_vol_max).abs()
    vol_scale = np.maximum(df["volumen_max_pp"].abs().fillna(0.0), 1.0)
    df["qc_vol_max_mismatch"] = (vol_diff > vol_rel_tol * vol_scale).fillna(False)

    expected_vol_mean = df["area_tb"] * df["mean_pp"] * 1000.0
    vol_mean_diff = (df["volumen_mean_pp"] - expected_vol_mean).abs()
    vol_mean_scale = np.maximum(df["volumen_mean_pp"].abs().fillna(0.0), 1.0)
    df["qc_vol_mean_mismatch"] = (vol_mean_diff > vol_rel_tol * vol_mean_scale).fillna(False)

    df["qc_zero_precip"] = (df["max_pp"] <= 0.0).fillna(False)
    df["qc_tb_overshoot_false"] = ~df["tb_overshoot"].fillna(False).astype(bool)

    id_xmax_str = df["id_xmax"].fillna("").astype(str)
    df["qc_id_xmax_tie"] = id_xmax_str.str.contains("|", regex=False)
    df["id_xmax_count"] = np.where(
        id_xmax_str.str.strip() == "",
        0,
        id_xmax_str.str.count(r"\|") + 1,
    )

    # Domain boundary contacts
    lon_min = float(bounds_deg["lon_min"])
    lon_max = float(bounds_deg["lon_max"])
    lat_min = float(bounds_deg["lat_min"])
    lat_max = float(bounds_deg["lat_max"])

    df["qc_edge_contact_w"] = np.where(
        np.isfinite(geom_bounds[:, 0]), geom_bounds[:, 0] <= lon_min + edge_tol_deg, False
    )
    df["qc_edge_contact_s"] = np.where(
        np.isfinite(geom_bounds[:, 1]), geom_bounds[:, 1] <= lat_min + edge_tol_deg, False
    )
    df["qc_edge_contact_e"] = np.where(
        np.isfinite(geom_bounds[:, 2]), geom_bounds[:, 2] >= lon_max - edge_tol_deg, False
    )
    df["qc_edge_contact_n"] = np.where(
        np.isfinite(geom_bounds[:, 3]), geom_bounds[:, 3] >= lat_max - edge_tol_deg, False
    )
    df["qc_edge_contact_any"] = (
        df["qc_edge_contact_w"]
        | df["qc_edge_contact_s"]
        | df["qc_edge_contact_e"]
        | df["qc_edge_contact_n"]
    )

    # Batch and temporal boundary censoring
    if n_rows > 0 and ts_utc.notna().any():
        batch_min = ts_utc.groupby(df["source_file"]).transform("min")
        batch_max = ts_utc.groupby(df["source_file"]).transform("max")
        global_min = ts_utc.min()
        global_max = ts_utc.max()
        df["qc_batch_censored"] = (
            (ts_utc == batch_min)
            | (ts_utc == batch_max)
            | (ts_utc == global_min)
            | (ts_utc == global_max)
        ).fillna(False)
    else:
        df["qc_batch_censored"] = False

    df["qc_single_step"] = (track_row_count == 1) | (df["total_duration"].fillna(0) <= 1)
    df["qc_accepted_primary"] = ~(
        df["qc_duplicate_track_time"]
        | df["qc_invalid_time"]
        | df["qc_invalid_wkt"]
        | df["qc_invalid_coords"]
    )

    # Temporal gap audit
    valid_ts = ts_utc.dropna()
    if len(valid_ts) > 1:
        uniq_ts = np.sort(valid_ts.unique())
        diffs_h = np.diff(uniq_ts) / np.timedelta64(1, "h")
        hourly_gaps_ge_120h = int((diffs_h >= 120.0).sum())
        uniq_days = pd.Series(valid_ts.dt.normalize().unique()).sort_values()
        day_diffs = uniq_days.diff().dt.days.dropna()
        calendar_gaps_ge_5d = int((day_diffs >= 5.0).sum())
        t_min_str = pd.Timestamp(valid_ts.min()).isoformat()
        t_max_str = pd.Timestamp(valid_ts.max()).isoformat()
    else:
        hourly_gaps_ge_120h = 0
        calendar_gaps_ge_5d = 0
        t_min_str = None
        t_max_str = None

    qc_flag_cols = [c for c in df.columns if c.startswith("qc_") and df[c].dtype == bool]
    qc_counts = {col: int(df[col].sum()) for col in qc_flag_cols}

    summary: dict[str, Any] = {
        "input_file": in_path.name,
        "raw_parquet_sha256": actual_sha,
        "raw_parquet_size_bytes": actual_bytes,
        "row_count": int(len(df)),
        "col_count": int(df.shape[1]),
        "unique_tracks": int(df["track_id"].nunique()) if n_rows else 0,
        "unique_source_files": int(df["source_file"].nunique()) if n_rows else 0,
        "time_min_utc": t_min_str,
        "time_max_utc": t_max_str,
        "calendar_gaps_ge_5d": calendar_gaps_ge_5d,
        "hourly_gaps_ge_120h": hourly_gaps_ge_120h,
        "kinematic_nan_tracks": int(df.loc[df["qc_kinematic_nan"], "track_id"].nunique()) if n_rows else 0,
        "mean_pp_above_rate_equals_mean_pp": bool((df["mean_pp_above_rate"] == df["mean_pp"]).all()) if n_rows else True,
        "qc_counts": qc_counts,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    if output_path is not None:
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(out_p, index=False)

    if summary_path is not None:
        sum_p = Path(summary_path)
        sum_p.parent.mkdir(parents=True, exist_ok=True)
        sum_p.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    return df, summary


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Control de calidad no destructivo y verificación SHA-256 de datos ATRACKCS."
    )
    parser.add_argument("--input", type=str, default=None, help="Ruta al Parquet de entrada.")
    parser.add_argument("--output", type=str, default=None, help="Ruta al Parquet QC de salida.")
    parser.add_argument("--summary", type=str, default=None, help="Ruta al JSON de manifiesto/resumen.")
    parser.add_argument("--expected-sha256", type=str, default=None, help="SHA-256 esperado del archivo de entrada.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Archivo de configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config) if Path(args.config).is_file() else None

    in_path = Path(args.input) if args.input else (cfg.raw_parquet if cfg else None)
    if in_path is None:
        parser.error("Debe especificar --input o contar con config/analysis.yaml.")

    out_path = Path(args.output) if args.output else (cfg.interim_dir / "mcs_qc.parquet" if cfg else None)
    if args.summary:
        sum_path: Path | None = Path(args.summary)
    elif cfg is not None and out_path is not None and out_path.resolve() == (cfg.interim_dir / "mcs_qc.parquet").resolve():
        sum_path = cfg.interim_dir / "raw_checksum_manifest.json"
    else:
        sum_path = None

    run_quality_control(
        input_path=in_path,
        output_path=out_path,
        summary_path=sum_path,
        expected_sha256=args.expected_sha256,
        config=cfg,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
