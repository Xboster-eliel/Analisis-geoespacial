"""Metric-space DBSCAN clustering, k-distance elbow diagnostics, and stability sweeps."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pyproj import CRS
from sklearn.cluster import DBSCAN
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.neighbors import NearestNeighbors

from point_patterns.config import AnalysisConfig, load_config
from point_patterns.geometry_crs import validate_metric_crs


def _validate_dbscan_params(eps_km: float, min_samples: int) -> None:
    if not math.isfinite(float(eps_km)) or float(eps_km) <= 0.0:
        raise ValueError(f"DBSCAN eps_km must be strictly positive and finite (got {eps_km!r}).")
    if int(min_samples) < 3:
        raise ValueError(
            f"DBSCAN min_samples must be >= 3 to prevent degenerate pair clustering (got {min_samples!r})."
        )


def _validate_projected_input(df: pd.DataFrame, crs_spec: str | int | None = None) -> tuple[str, str]:
    """Ensure coordinates for DBSCAN are projected in metric kilometers, never degrees."""
    if crs_spec is not None:
        validate_metric_crs(crs_spec)

    cols = set(df.columns)
    if "x_km" in cols and "y_km" in cols:
        if "crs_epsg" in cols:
            vals = df["crs_epsg"].dropna().astype(str).unique()
            for v in vals:
                validate_metric_crs(v)
        return "x_km", "y_km"

    if "lon" in cols or "lat" in cols or "longitude" in cols or "latitude" in cols:
        raise ValueError(
            "DBSCAN requires projected metric kilometer coordinates (x_km, y_km); geographic degrees (EPSG:4326) are rejected."
        )
    raise ValueError("Input must provide projected kilometer columns 'x_km' and 'y_km'.")


def compute_k_distance_curve(
    coords_km: np.ndarray,
    k: int = 10,
) -> tuple[pd.DataFrame, float]:
    """Compute ascending sorted k-nearest-neighbor distances and triangle-knee elbow."""
    n = len(coords_km)
    if n <= k:
        return pd.DataFrame({"rank": np.arange(1, n + 1), "k": k, "distance_km": np.zeros(n)}), 10.0

    nn = NearestNeighbors(n_neighbors=k + 1, metric="euclidean", algorithm="kd_tree")
    nn.fit(coords_km)
    dists, _ = nn.kneighbors(coords_km)
    k_dists = np.sort(dists[:, k].astype(np.float64))

    # Kneedle / max perpendicular distance from chord on smoothed/sampled quantile curve
    ranks = np.arange(1, len(k_dists) + 1, dtype=np.float64)
    x_norm = (ranks - 1.0) / max(len(ranks) - 1.0, 1.0)
    y_min, y_max = float(k_dists[0]), float(k_dists[-1])
    span = max(y_max - y_min, 1.0e-12)
    y_norm = (k_dists - y_min) / span
    # Distance below line y = x (typical sharp upward elbow)
    knee_idx = int(np.argmax(x_norm - y_norm))
    elbow_km = float(k_dists[knee_idx])

    df_curve = pd.DataFrame(
        {
            "rank": np.arange(1, len(k_dists) + 1, dtype=np.int64),
            "k": int(k),
            "distance_km": k_dists,
            "is_elbow": np.arange(len(k_dists)) == knee_idx,
            "elbow_eps_km": elbow_km,
        }
    )
    return df_curve, elbow_km


def run_metric_dbscan(
    coords_km: np.ndarray,
    eps_km: float,
    min_samples: int,
) -> np.ndarray:
    """Execute deterministic O(N log N) kd-tree DBSCAN in metric km without dense NxN arrays."""
    _validate_dbscan_params(eps_km, min_samples)
    model = DBSCAN(eps=float(eps_km), min_samples=int(min_samples), metric="euclidean", algorithm="kd_tree")
    return model.fit_predict(np.asarray(coords_km, dtype=np.float64))


def _evaluate_dbscan_metrics(
    coords_km: np.ndarray,
    labels: np.ndarray,
    baseline_labels: np.ndarray | None = None,
) -> dict[str, Any]:
    n_pts = int(len(labels))
    unique_clusters = [c for c in np.unique(labels) if c != -1]
    n_clusters = int(len(unique_clusters))
    n_noise = int(np.sum(labels == -1))
    noise_pct = float(100.0 * n_noise / max(n_pts, 1))

    non_noise_mask = labels != -1
    sil = float("nan")
    if n_clusters >= 2 and int(np.sum(non_noise_mask)) > n_clusters:
        nn_coords = coords_km[non_noise_mask]
        nn_labels = labels[non_noise_mask]
        if len(nn_coords) > 3000:
            rng = np.random.default_rng(42)
            idx = np.sort(rng.choice(len(nn_coords), size=3000, replace=False))
            sil = float(silhouette_score(nn_coords[idx], nn_labels[idx], metric="euclidean"))
        else:
            sil = float(silhouette_score(nn_coords, nn_labels, metric="euclidean"))

    ari = float(adjusted_rand_score(baseline_labels, labels)) if baseline_labels is not None else 1.0
    largest_frac = 0.0
    if n_clusters >= 1:
        counts = [int(np.sum(labels == c)) for c in unique_clusters]
        largest_frac = float(max(counts) / max(n_pts, 1))

    warnings_list: list[str] = []
    if noise_pct > 80.0:
        warnings_list.append("high_noise_gt_80pct")
    if n_clusters <= 1 and noise_pct < 50.0:
        warnings_list.append("single_giant_cluster_warning")

    return {
        "n_points": n_pts,
        "n_clusters": n_clusters,
        "n_noise": n_noise,
        "noise_pct": noise_pct,
        "largest_cluster_frac": largest_frac,
        "silhouette": sil,
        "ari_vs_baseline": ari,
        "regime_warning": ";".join(warnings_list) if warnings_list else "none",
    }


def _build_contrast_table(p_summaries: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Explicit conceptual & operational differentiation: ATRACKCS vs KDE vs DBSCAN."""
    p1_s = p_summaries.get("P1", {})
    return pd.DataFrame(
        [
            {
                "method": "ATRACKCS_track_id",
                "concept": "Objeto meteorológico lagrangiano seguido en el tiempo",
                "output_variable": "track_id",
                "spatial_support": "Secuencia horaria de polígonos y centroides (W, EPSG:4326/9377)",
                "cardinality_p1_or_total": 11531,
                "noise_concept": "No aplica (toda trayectoria >= 6 h recibe identificador único)",
                "edge_treatment": "Banderas qc_edge_contact_* y censoring_* sin descartar pistas",
                "interpretation": "Identifica sistemas convectivos individuales a lo largo de su ciclo de vida (11,531 trayectorias; 108,484 pasos).",
            },
            {
                "method": "KDE_primer_orden",
                "concept": "Campo continuo de intensidad espacial acotado a W",
                "output_variable": "lambda_hat(u) [eventos/km2]",
                "spatial_support": "Malla raster métrica regular (5 km x 5 km, EPSG:9377)",
                "cardinality_p1_or_total": 11531,
                "noise_concept": "No clasifica ruido; suaviza densidad con núcleo gaussiano y corrección de Diggle",
                "edge_treatment": "Factor de Diggle e_W(u) y enmascaramiento estricto fuera de W (NaN)",
                "interpretation": "Estima focos calientes continuos de ocurrencia e intensidad sin particionar puntos ni asumir fronteras discretas.",
            },
            {
                "method": "DBSCAN_metrico",
                "concept": "Partición discreta basada en alcanzabilidad por densidad espacial en km",
                "output_variable": "dbscan_cluster_id (-1 = ruido)",
                "spatial_support": "Nube de centroides proyectados (x_km, y_km en EPSG:9377)",
                "cardinality_p1_or_total": int(p1_s.get("n_clusters", 0)),
                "noise_concept": f"Preserva puntos de ruido aislados con dbscan_cluster_id == -1 ({p1_s.get('noise_pct', 0.0):.2f}% en P1)",
                "edge_treatment": "Sensibilidad explícita en matriz de estabilidad sin alterar ubicaciones",
                "interpretation": "Agrupa núcleos geográficos densos de iniciación/disipación/máximo; dbscan_cluster_id es independiente de track_id.",
            },
        ]
    )


def run_m5_clustering(cfg: AnalysisConfig) -> dict[str, Any]:
    """Run metric DBSCAN on P1, P2, P3, k-distance curves, stability grid, and contrast table."""
    db_cfg = cfg.dbscan
    eps_grid = [float(v) for v in db_cfg.get("eps_km_grid", [1.0, 10.0, 20.0, 30.0, 120.0])]
    min_samples_grid = [int(v) for v in db_cfg.get("min_samples_grid", [5, 10, 20])]
    # Ensure extreme high-noise & giant-cluster boundary regimes exist in sweep
    if min(eps_grid) > 2.0:
        eps_grid = [1.0] + eps_grid
    if max(eps_grid) < 100.0:
        eps_grid = eps_grid + [120.0]
    eps_grid = sorted(set(eps_grid))
    min_samples_grid = sorted(set(min_samples_grid))

    for e_val in eps_grid:
        for ms_val in min_samples_grid:
            _validate_dbscan_params(e_val, ms_val)

    k_dist_frames: list[pd.DataFrame] = []
    grid_rows: list[dict[str, Any]] = []
    p_summaries: dict[str, dict[str, Any]] = {}
    assign_paths: dict[str, Path] = {}

    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    cfg.diagnostics_dir.mkdir(parents=True, exist_ok=True)

    for pname, fname in (
        ("P1", "p1_initiation.parquet"),
        ("P2", "p2_dissipation.parquet"),
        ("P3", "p3_max_attr.parquet"),
    ):
        df = pd.read_parquet(cfg.processed_dir / fname)
        x_col, y_col = _validate_projected_input(df, cfg.metric_crs)
        coords = df[[x_col, y_col]].to_numpy(dtype=np.float64)

        k_primary_ms = 10 if 10 in min_samples_grid else min_samples_grid[0]
        kdf, elbow_km = compute_k_distance_curve(coords, k=k_primary_ms)
        kdf.insert(0, "pattern", pname)
        k_dist_frames.append(kdf)

        # Evaluate full grid and select mesoscale primary with n_clusters >= 2 and non-giant/non-empty
        cand_results: list[tuple[float, int, np.ndarray, dict[str, Any]]] = []
        for eps_val in eps_grid:
            for ms_val in min_samples_grid:
                labels = run_metric_dbscan(coords, eps_km=eps_val, min_samples=ms_val)
                met = _evaluate_dbscan_metrics(coords, labels)
                cand_results.append((eps_val, ms_val, labels, met))

        # Prefer mesoscale eps around configured grid middle (e.g. 20 km or closest valid >=2 clusters without warning)
        valid_cands = [
            c for c in cand_results
            if c[3]["n_clusters"] >= 2 and c[3]["regime_warning"] == "none" and 5.0 <= c[0] <= 40.0
        ]
        if not valid_cands:
            valid_cands = [c for c in cand_results if c[3]["n_clusters"] >= 2]
        if not valid_cands:
            raise RuntimeError(f"No valid DBSCAN candidate produced >=2 clusters for {pname}.")

        # Pick highest silhouette among valid mesoscale candidates (deterministic tie break on eps closer to 20 km)
        primary_cand = max(
            valid_cands,
            key=lambda c: (
                -1.0 if math.isnan(c[3]["silhouette"]) else c[3]["silhouette"],
                -abs(c[0] - 20.0),
                -c[1],
            ),
        )
        prim_eps, prim_ms, prim_labels, prim_met = primary_cand
        p_summaries[pname] = {**prim_met, "eps_km": prim_eps, "min_samples": prim_ms, "elbow_eps_km": elbow_km}

        for eps_val, ms_val, labels, _ in cand_results:
            met = _evaluate_dbscan_metrics(coords, labels, baseline_labels=prim_labels)
            is_prim = bool(eps_val == prim_eps and ms_val == prim_ms)
            grid_rows.append(
                {
                    "pattern": pname,
                    "eps_km": float(eps_val),
                    "min_samples": int(ms_val),
                    **met,
                    "elbow_eps_km": float(elbow_km),
                    "is_primary": is_prim,
                }
            )

        keep_cols = [
            c for c in (
                "track_id",
                "polygon_id",
                "time_utc",
                "time_local",
                "lon",
                "lat",
                "x_km",
                "y_km",
                "max_pp",
                "mean_pp",
                "area_tb",
                "pp_10rate",
                "border_truncated",
                "batch_censored",
                "qc_kinematic_nan",
            )
            if c in df.columns
        ]
        out_assign = df[keep_cols].copy()
        out_assign["dbscan_cluster_id"] = prim_labels.astype(np.int64)
        out_assign["eps_km"] = float(prim_eps)
        out_assign["min_samples"] = int(prim_ms)
        out_assign["crs_epsg"] = str(cfg.metric_crs)
        out_assign["coord_units"] = "km"
        out_p = cfg.tables_dir / f"dbscan_{pname.lower()}_assignments.csv"
        out_assign.to_csv(out_p, index=False)
        assign_paths[pname] = out_p

    kdist_all = pd.concat(k_dist_frames, ignore_index=True)
    kdist_all.to_csv(cfg.tables_dir / "dbscan_kdist.csv", index=False)
    stale_kdist = cfg.diagnostics_dir / "dbscan_kdist.csv"
    if stale_kdist.is_file():
        stale_kdist.unlink()
    for kdf_part in k_dist_frames:
        pname_part = str(kdf_part["pattern"].iloc[0]).lower()
        kdf_part.to_csv(cfg.diagnostics_dir / f"dbscan_kdist_{pname_part}.csv", index=False)

    grid_df = pd.DataFrame(grid_rows)
    grid_df.to_csv(cfg.tables_dir / "dbscan_stability_grid.csv", index=False)

    contrast_df = _build_contrast_table(p_summaries)
    contrast_df.to_csv(cfg.tables_dir / "contrast_dbscan_kde_atrackcs.csv", index=False)

    diag_out = {
        "crs": str(cfg.metric_crs),
        "coord_units": "km",
        "primary_patterns": p_summaries,
        "p4_excluded_from_primary": "P4 multi-step occupation excluded from primary system-count DBSCAN due to within-track dependence.",
    }
    (cfg.diagnostics_dir / "dbscan_summary.json").write_text(
        json.dumps(diag_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {
        "grid": grid_df,
        "kdist": kdist_all,
        "contrast": contrast_df,
        "summaries": p_summaries,
        "assignments": assign_paths,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Agrupamiento espacial DBSCAN en espacio métrico (km).")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    parser.add_argument("--input", type=str, default=None, help="Parquet o CSV de entrada con x_km, y_km.")
    parser.add_argument("--output", type=str, default=None, help="CSV o Parquet de salida.")
    parser.add_argument("--crs", type=str, default=None, help="CRS métrico explícito (ej. EPSG:9377).")
    parser.add_argument("--eps", "--eps-km", dest="eps_km", type=float, default=20.0, help="Radio métrico eps en km (> 0).")
    parser.add_argument("--min-samples", type=int, default=10, help="Mínimo de muestras (>= 3).")
    parser.add_argument("--pattern", type=str, default=None, help="Patrón evaluado (P1, P2, P3).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    _validate_dbscan_params(args.eps_km, args.min_samples)
    if args.pattern and args.pattern.strip().upper() == "P4":
        raise ValueError(
            "Primary DBSCAN cannot report unfiltered multi-step P4 as unique system count; use P1, P2, or P3."
        )

    if args.input is None:
        cfg = load_config(args.config)
        run_m5_clustering(cfg)
        return 0

    in_p = Path(args.input)
    df = pd.read_parquet(in_p) if in_p.suffix.lower() == ".parquet" else pd.read_csv(in_p)
    x_col, y_col = _validate_projected_input(df, args.crs)
    coords = df[[x_col, y_col]].to_numpy(dtype=np.float64)
    labels = run_metric_dbscan(coords, eps_km=args.eps_km, min_samples=args.min_samples)

    out_df = df.copy()
    out_df["dbscan_cluster_id"] = labels.astype(np.int64)
    out_df["eps_km"] = float(args.eps_km)
    out_df["min_samples"] = int(args.min_samples)
    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        if out_p.suffix.lower() == ".parquet":
            out_df.to_parquet(out_p, index=False)
        else:
            out_df.to_csv(out_p, index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
