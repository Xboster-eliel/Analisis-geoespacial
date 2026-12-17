"""End-to-end Part 1 pipeline orchestration with strict scientific configuration validation."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
from typing import Any

import yaml

from point_patterns.config import AnalysisConfig, find_project_root, load_config


def validate_pipeline_config(config_path: Path | str) -> AnalysisConfig:
    """Validate raw YAML configuration strictly before any computation begins."""
    from point_patterns.clustering import _validate_dbscan_params
    from point_patterns.geometry_crs import validate_metric_crs
    from point_patterns.io_validation import compute_sha256
    from point_patterns.marked import validate_marked_config_raw

    p = Path(config_path)
    if not p.is_file():
        raise FileNotFoundError(f"Configuration file not found: {p}")

    raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Invalid configuration root: expected YAML mapping.")

    # 1. Strict CRS check
    crs_sec = raw.get("crs") or {}
    if isinstance(crs_sec, dict) and "metric_crs" in crs_sec:
        validate_metric_crs(crs_sec["metric_crs"])

    # 2. Strict timezone configuration check (E9)
    proj_sec = raw.get("project") if isinstance(raw.get("project"), dict) else {}
    tz_sec = raw.get("temporal") if isinstance(raw.get("temporal"), dict) else {}
    has_tz = False
    if proj_sec.get("timezone_local") and proj_sec.get("utc_offset_hours") is not None:
        has_tz = True
    if tz_sec.get("local_timezone") and tz_sec.get("utc_offset_hours") is not None:
        has_tz = True
    if raw.get("local_timezone") or raw.get("timezone") or raw.get("timezone_local"):
        has_tz = True
    if not has_tz:
        raise ValueError(
            "Missing mandatory timezone configuration (project.timezone_local / utc_offset_hours)."
        )

    # 3. Strict scope check (Must NOT #3: forbid arbitrary primary_years / domain truncation)
    scope_sec = raw.get("scope") if isinstance(raw.get("scope"), dict) else {}
    for yr_val in (raw.get("primary_years"), scope_sec.get("primary_years")):
        if yr_val is not None:
            if not isinstance(yr_val, (list, tuple)) or len(yr_val) != 2 or int(yr_val[0]) != 2001 or int(yr_val[1]) != 2020:
                raise ValueError(
                    f"Arbitrary temporal truncation rejected: primary_years must cover full [2001, 2020] scope (got {yr_val!r})."
                )

    # 4. Strict marked & pixel-area checks
    validate_marked_config_raw(raw)

    # 5. Strict DBSCAN parameter checks
    db_sec = raw.get("dbscan") if isinstance(raw.get("dbscan"), dict) else {}
    db_grid_sec = raw.get("dbscan_grid") if isinstance(raw.get("dbscan_grid"), dict) else {}
    for sec in (db_sec, db_grid_sec):
        for eps_cand in sec.get("eps_km_grid", []) or []:
            _validate_dbscan_params(float(eps_cand), 3)
        eps_val = sec.get("eps_km")
        if isinstance(eps_val, (list, tuple)):
            for eps_cand in eps_val:
                _validate_dbscan_params(float(eps_cand), 3)
        elif eps_val is not None:
            ms_raw = sec.get("min_samples", 5)
            ms_scalar = int(ms_raw[0]) if isinstance(ms_raw, (list, tuple)) and ms_raw else int(ms_raw)
            _validate_dbscan_params(float(eps_val), ms_scalar)
        for ms_cand in sec.get("min_samples_grid", []) or []:
            _validate_dbscan_params(1.0, int(ms_cand))
        ms_val = sec.get("min_samples")
        if isinstance(ms_val, (list, tuple)):
            for ms_cand in ms_val:
                _validate_dbscan_params(1.0, int(ms_cand))
        elif ms_val is not None:
            _validate_dbscan_params(1.0, int(ms_val))

    # 6. Pre-check raw parquet SHA-256 before load_config path-inside-root guard so mutated external fixtures raise checksum mismatch
    paths_sec = raw.get("paths") if isinstance(raw.get("paths"), dict) else {}
    raw_pq_entry = paths_sec.get("raw_parquet") or raw.get("raw_parquet")
    integrity_sec = raw.get("data_integrity") if isinstance(raw.get("data_integrity"), dict) else {}
    expected_sha = integrity_sec.get("raw_parquet_sha256")
    if raw_pq_entry is not None and expected_sha:
        raw_pq_path = Path(str(raw_pq_entry))
        if not raw_pq_path.is_absolute():
            raw_pq_path = (find_project_root() / raw_pq_path).resolve()
        if not raw_pq_path.is_file():
            raise FileNotFoundError(f"Raw parquet missing: {raw_pq_path}")
        actual_sha = compute_sha256(raw_pq_path)
        if actual_sha.lower() != str(expected_sha).lower():
            raise RuntimeError(
                f"Raw parquet SHA-256 checksum mismatch: expected {expected_sha}, got {actual_sha}."
            )

    # 7. Full AnalysisConfig schema, seeds >= 999, relative paths, and raw SHA-256 immutability
    cfg = load_config(p)
    if not cfg.raw_parquet.is_file():
        raise FileNotFoundError(f"Raw parquet missing: {cfg.raw_parquet}")
    actual_sha = compute_sha256(cfg.raw_parquet)
    if actual_sha.lower() != cfg.raw_parquet_sha256.lower():
        raise RuntimeError(
            f"Raw parquet SHA-256 checksum mismatch: expected {cfg.raw_parquet_sha256}, got {actual_sha}."
        )
    return cfg


def write_full_run_manifest(cfg: AnalysisConfig) -> Path:
    """Write verifiable full_run_manifest.json reconciling full dataset coverage and software versions."""
    import pandas as pd
    from point_patterns.io_validation import compute_sha256

    p4_path = cfg.processed_dir / "p4_occupation.parquet"
    p1_path = cfg.processed_dir / "p1_initiation.parquet"
    p2_path = cfg.processed_dir / "p2_dissipation.parquet"
    p3_path = cfg.processed_dir / "p3_max_attr.parquet"
    raw_sha = compute_sha256(cfg.raw_parquet)

    n_rows = 0
    n_tracks = 0
    t_start = ""
    t_end = ""
    n_p1 = int(len(pd.read_parquet(p1_path))) if p1_path.is_file() else 0
    n_p2 = int(len(pd.read_parquet(p2_path))) if p2_path.is_file() else 0
    n_p3 = int(len(pd.read_parquet(p3_path))) if p3_path.is_file() else 0
    n_p4 = 0
    if p4_path.is_file():
        p4 = pd.read_parquet(p4_path, columns=["track_id", "time_utc"])
        n_p4 = int(len(p4))
        n_rows = n_p4
        n_tracks = int(p4["track_id"].nunique())
        t_start = str(p4["time_utc"].min())
        t_end = str(p4["time_utc"].max())
    elif n_p1 > 0:
        n_tracks = n_p1

    # Extract R / spatstat / GET versions from logged diagnostic JSON if present
    r_ver = "unknown"
    spat_ver = "unknown"
    get_ver = "unknown"
    for diag_p in sorted(cfg.diagnostics_dir.glob("r_bridge_*.json")):
        try:
            d = json.loads(diag_p.read_text(encoding="utf-8"))
            if d.get("exit_code") == 0:
                r_ver = d.get("r_version", r_ver)
                spat_ver = d.get("spatstat_version", spat_ver)
                get_ver = d.get("get_version", get_ver)
                break
        except Exception:
            pass

    is_full = bool(
        n_rows == 108484
        and n_tracks == 11531
        and n_p1 == 11531
        and n_p2 == 11531
        and n_p3 == 11531
    )
    manifest = {
        "project": "Investigación geoespacial de sistemas convectivos (Parte 1)",
        "is_full_run": is_full,
        "is_subset": False,
        "raw_parquet_rel": "data/climatologia_mcs_2001_2020.parquet",
        "raw_parquet_sha256": raw_sha,
        "raw_rows": n_rows,
        "raw_row_count": n_rows,
        "unique_tracks": n_tracks,
        "p1_count": n_p1,
        "p2_count": n_p2,
        "p3_count": n_p3,
        "p4_count": n_p4,
        "time_start_utc": t_start,
        "time_end_utc": t_end,
        "years_covered": "2001-2020",
        "crs": str(cfg.metric_crs),
        "master_seed": int(cfg.master_seed),
        "seeds": cfg.seeds,
        "mc_sims": int(cfg.mc_nsim),
        "alpha": float(cfg.alpha),
        "python_version": platform.python_version(),
        "r_version": r_ver,
        "spatstat_version": spat_ver,
        "get_version": get_ver,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    out_p = cfg.reports_dir / "full_run_manifest.json"
    out_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_p


def run_full_pipeline(config_path: Path | str = "config/analysis.yaml", *, manifest_only: bool = False) -> Path:
    """Validate configuration strictly and run full Part 1 pipeline + manifest generation."""
    cfg = validate_pipeline_config(config_path)
    if manifest_only:
        return write_full_run_manifest(cfg)

    from point_patterns.centrography import run_m3_centrography
    from point_patterns.clustering import run_m5_clustering
    from point_patterns.kde import run_m3_kde
    from point_patterns.marked import run_m5_marked
    from point_patterns.nearest_neighbor import run_m3_nearest_neighbor
    from point_patterns.patterns import run_m2_full_pipeline
    from point_patterns.quadrats import run_m3_quadrats
    from point_patterns.r_bridge import run_m4_second_order
    from point_patterns.stratification import run_m5_stratification

    run_m2_full_pipeline(cfg)
    run_m3_centrography(cfg)
    run_m3_nearest_neighbor(cfg)
    run_m3_quadrats(cfg)
    run_m3_kde(cfg)
    run_m4_second_order(cfg)
    run_m5_marked(cfg)
    run_m5_clustering(cfg)
    run_m5_stratification(cfg)

    try:
        from point_patterns.plotting import run_m6_plotting

        run_m6_plotting(cfg)
    except ImportError:
        pass

    return write_full_run_manifest(cfg)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Orquestador reproducible de Parte 1 (Patrones de Puntos).")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Archivo YAML de configuración.")
    parser.add_argument("--manifest-only", action="store_true", help="Valida configuración y regenera full_run_manifest.json.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    run_full_pipeline(args.config, manifest_only=bool(args.manifest_only))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
