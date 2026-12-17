"""Compute Tema 3 Surface & Geostatistics bundle (Chapters 19-21: Deterministic, Variography, SK/OK/UK, Sensitivity & CV).

Follows Eq. (A7)-(A10) on physical IMERG maximum-precipitation locations (id_xmax, n_xmax_pixels)
across all 7 parametric datasets (P1..P6_2) in EPSG:9377 (km), replicating and deepening 14_Kriging.html.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import linalg
from scipy.optimize import curve_fit
from scipy.spatial import Delaunay, Voronoi, cKDTree
import shapely
from shapely import contains_xy
from shapely.geometry import Point, box
from shapely.ops import unary_union
from sklearn.cluster import KMeans
from sklearn.metrics import r2_score

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
DATA_DIR = REPO_ROOT / "dashboard" / "data"
SURFACE_DIR = DATA_DIR / "surface"
BOUNDARIES_DIR = DATA_DIR / "boundaries"
DATASET_IDS = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]
SEED = 42
TARGET_BOUNDS_KM = (4478.422, 1985.655, 4978.422, 2610.655)  # Matches kde_grids.json
GRID_NX = 50
GRID_NY = 62

MACROREGION_BY_DEPT: dict[str, str] = {
    "Chocó": "Pacífico–Chocó",
    "Valle del Cauca": "Pacífico–Chocó",
    "Panamá (Darién)": "Pacífico–Chocó",
    "Panamá (Emberá)": "Pacífico–Chocó",
    "Panamá (Kuna Yala)": "Pacífico–Chocó",
    "Córdoba": "Caribe–Bajo Magdalena",
    "Sucre": "Caribe–Bajo Magdalena",
    "Bolívar": "Caribe–Bajo Magdalena",
    "Cesar": "Caribe–Bajo Magdalena",
    "Magdalena": "Caribe–Bajo Magdalena",
    "Venezuela (Zulia)": "Caribe–Bajo Magdalena",
    "Antioquia": "Andes Occidentales",
    "Caldas": "Andes Occidentales",
    "Risaralda": "Andes Occidentales",
    "Quindío": "Andes Occidentales",
    "Santander": "Andes Orientales",
    "Norte de Santander": "Andes Orientales",
    "Boyacá": "Andes Orientales",
    "Cundinamarca": "Andes Orientales",
    "Bogotá D.C.": "Andes Orientales",
    "Tolima": "Andes Orientales",
    "Meta": "Andes Orientales",
    "Mar Caribe": "Sector Marítimo",
    "Océano Pacífico": "Sector Marítimo",
}


def _scale_geom_to_km(geom: Any) -> Any:
    return shapely.transform(geom, lambda xy: xy / 1000.0)


def assert_all_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_all_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_all_finite(v, f"{path}[{i}]")
    elif isinstance(obj, float) and not np.isfinite(obj):
        raise ValueError(f"Non-finite float at {path}: {obj}")


def load_surface_source_datasets() -> tuple[dict[str, pd.DataFrame], Any, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    p1 = pd.read_parquet(REPO_ROOT / "data/processed/p1_initiation.parquet", columns=["track_id", "polygon_id", "time_utc", "max_pp", "n_xmax_pixels", "id_xmax"]).copy()
    p2 = pd.read_parquet(REPO_ROOT / "data/processed/p2_dissipation.parquet", columns=["track_id", "polygon_id", "time_utc", "max_pp", "n_xmax_pixels", "id_xmax"]).copy()
    p4_occ = pd.read_parquet(REPO_ROOT / "data/processed/p4_occupation.parquet", columns=["track_id", "polygon_id", "time_utc", "area_tb", "max_pp", "n_xmax_pixels", "id_xmax", "total_duration"]).copy()
    p3_maxpp = pd.read_parquet(REPO_ROOT / "data/processed/p3_max_attr.parquet", columns=["track_id", "polygon_id", "time_utc", "max_pp", "n_xmax_pixels", "id_xmax"]).copy()

    p5_area = (
        p4_occ.sort_values(["track_id", "area_tb", "time_utc", "polygon_id"], ascending=[True, False, True, True])
        .drop_duplicates(subset=["track_id"], keep="first")
        .reset_index(drop=True)
    )
    p4_sorted = p4_occ.sort_values(["track_id", "time_utc", "polygon_id"]).reset_index(drop=True)
    t_sec = p4_sorted["time_utc"].astype("int64") // 10**9
    t1 = p4_sorted.groupby("track_id")["time_utc"].transform("min").astype("int64") // 10**9
    tn = p4_sorted.groupby("track_id")["time_utc"].transform("max").astype("int64") // 10**9
    denom = tn - t1
    p4_sorted["p_norm"] = np.where(denom > 0, (t_sec - t1) / denom, 0.0)
    p6_1 = p4_sorted[(p4_sorted["p_norm"] >= 1.0 / 3.0) & (p4_sorted["p_norm"] < 2.0 / 3.0)].reset_index(drop=True)
    p6_2 = p4_sorted[p4_sorted["total_duration"] >= 15].reset_index(drop=True)

    win_gdf = gpd.read_file(REPO_ROOT / "data/processed/window_w.gpkg", layer="window_w")
    win_km = _scale_geom_to_km(win_gdf.geometry.iloc[0])
    basemap_path = REPO_ROOT / "data/processed/basemap_nwsa.gpkg"
    countries_gdf = gpd.read_file(basemap_path, layer="countries")
    coast_gdf = gpd.read_file(basemap_path, layer="coastline")

    datasets = {"P1": p1, "P2": p2, "P3": p4_sorted, "P4": p3_maxpp, "P5": p5_area, "P6_1": p6_1, "P6_2": p6_2}
    return datasets, win_km, countries_gdf, coast_gdf

MONTH_NAMES_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MACROREGIONS_ORDER = [
    "Pacífico–Chocó",
    "Caribe–Bajo Magdalena",
    "Andes Occidentales",
    "Andes Orientales",
    "Sector Marítimo",
]

MODEL_NAMES_ES = {
    "spherical": "Esférico",
    "exponential": "Exponencial",
    "gaussian": "Gaussiano",
    "cubic": "Cúbico",
    "matern": "Matérn (ν=1.5)",
}


def semivariogram_model(h: np.ndarray, model: str, c0: float, c1: float, a: float) -> np.ndarray:
    """Evaluate theoretical semivariogram gamma(h) with effective range a (km)."""
    h_arr = np.asarray(h, dtype=float)
    g = np.zeros_like(h_arr, dtype=float)
    pos = h_arr > 0.0
    hp = h_arr[pos]
    a_safe = max(float(a), 1e-6)
    if model == "spherical":
        u = np.minimum(hp / a_safe, 1.0)
        g[pos] = c0 + c1 * (1.5 * u - 0.5 * u**3)
    elif model == "exponential":
        g[pos] = c0 + c1 * (1.0 - np.exp(-3.0 * hp / a_safe))
    elif model == "gaussian":
        g[pos] = c0 + c1 * (1.0 - np.exp(-3.0 * (hp / a_safe) ** 2))
    elif model == "cubic":
        u = np.minimum(hp / a_safe, 1.0)
        g[pos] = c0 + c1 * (7.0 * u**2 - 8.75 * u**3 + 3.5 * u**5 - 0.75 * u**7)
    elif model == "matern":
        # Matern nu=1.5: gamma(a) = c0 + 0.95*c1 when kappa*a = 4.74386
        kh = 4.74386 * hp / a_safe
        g[pos] = c0 + c1 * (1.0 - (1.0 + kh) * np.exp(-kh))
    else:
        raise ValueError(f"Unknown variogram model: {model}")
    return g


def compute_binned_variogram(
    dist_mat: np.ndarray,
    values: np.ndarray,
    n_lags: int = 20,
    maxlag_km: float = 200.0,
    estimator: str = "matheron",
) -> dict[str, Any]:
    """Compute isotropic binned experimental variogram on pairwise distance matrix."""
    n = len(values)
    iu, ju = np.triu_indices(n, k=1)
    d = dist_mat[iu, ju]
    diff = values[iu] - values[ju]
    mask = d <= maxlag_km
    d_m = d[mask]
    diff_m = diff[mask]
    edges = np.linspace(0.0, maxlag_km, n_lags + 1)
    bin_idx = np.digitize(d_m, edges) - 1
    bin_idx = np.clip(bin_idx, 0, n_lags - 1)

    lags: list[float] = []
    gamma_vals: list[float] = []
    counts: list[int] = []
    rng = np.random.default_rng(SEED)

    for b in range(n_lags):
        m = bin_idx == b
        cnt = int(np.sum(m))
        if cnt < 5:
            continue
        lag_c = 0.5 * (edges[b] + edges[b + 1])
        df_b = diff_m[m]
        if estimator == "matheron":
            gval = 0.5 * float(np.mean(df_b**2))
        elif estimator == "cressie":
            mean_sqrt = float(np.mean(np.sqrt(np.abs(df_b))))
            denom = 0.457 + 0.494 / cnt + 0.045 / (cnt**2)
            gval = 0.5 * (mean_sqrt**4) / denom
        elif estimator == "dowd":
            med_abs = float(np.median(np.abs(df_b)))
            gval = 0.5 * (med_abs / 0.6745) ** 2
        elif estimator == "genton":
            sub = rng.choice(df_b, size=min(len(df_b), 800), replace=False) if len(df_b) > 800 else df_b
            # Randomize pair orientation before Qn so directional mean drift is not stripped by coordinate sort
            sub = sub * rng.choice([-1.0, 1.0], size=len(sub))
            pdiffs = np.abs(sub[:, None] - sub[None, :])
            pdiffs = pdiffs[np.triu_indices(len(sub), k=1)]
            # Rousseeuw-Croux Qn quantile at 0.25 of pairwise absolute differences
            qn = 2.21914 * float(np.quantile(pdiffs, 0.25)) if len(pdiffs) else 0.0
            gval = 0.5 * (qn**2)
        else:
            raise ValueError(f"Unknown estimator: {estimator}")
        lags.append(round(lag_c, 2))
        gamma_vals.append(round(float(gval), 4))
        counts.append(cnt)

    return {
        "estimator": estimator,
        "n_lags": n_lags,
        "maxlag_km": float(maxlag_km),
        "lag_centers_km": lags,
        "semivariance": gamma_vals,
        "pair_counts": counts,
    }


def compute_directional_anisotropy(
    coords: np.ndarray,
    values: np.ndarray,
    n_lags: int = 15,
    maxlag_km: float = 200.0,
) -> dict[str, Any]:
    """Compute directional variograms at 0, 45, 90, 135 deg (+-22.5 deg tolerance)."""
    dx = coords[:, 0:1] - coords[:, 0:1].T
    dy = coords[:, 1:2] - coords[:, 1:2].T
    d = np.hypot(dx, dy)
    n = len(values)
    iu, ju = np.triu_indices(n, k=1)
    d_v = d[iu, ju]
    dx_v = dx[iu, ju]
    dy_v = dy[iu, ju]
    diff_v = values[iu] - values[ju]
    mask_dist = (d_v > 0.0) & (d_v <= maxlag_km)
    d_v = d_v[mask_dist]
    # Geographic azimuth in [0, 180) deg (0=N-S, 90=E-W -> map to standard polar math angle [0,180))
    ang_deg = np.degrees(np.arctan2(dy_v[mask_dist], dx_v[mask_dist])) % 180.0
    sq_v = 0.5 * (diff_v[mask_dist] ** 2)

    edges = np.linspace(0.0, maxlag_km, n_lags + 1)
    dirs = [
        ("0", "0° (E–O)", 0.0),
        ("45", "45° (SO–NE)", 45.0),
        ("90", "90° (N–S)", 90.0),
        ("135", "135° (NO–SE)", 135.0),
    ]
    sample_var = float(np.var(values, ddof=1))
    out_dirs = []
    ranges = []
    for key, label, az in dirs:
        delta = np.abs(ang_deg - az)
        delta = np.minimum(delta, 180.0 - delta)
        m_dir = delta <= 22.5
        d_sub = d_v[m_dir]
        sq_sub = sq_v[m_dir]
        bin_idx = np.clip(np.digitize(d_sub, edges) - 1, 0, n_lags - 1)
        lags_d, gam_d, cnt_d = [], [], []
        for b in range(n_lags):
            mb = bin_idx == b
            cnt = int(np.sum(mb))
            if cnt >= 5:
                lags_d.append(round(float(0.5 * (edges[b] + edges[b + 1])), 2))
                gam_d.append(round(float(np.mean(sq_sub[mb])), 4))
                cnt_d.append(cnt)
        fit = fit_variogram_model(
            np.array(lags_d), np.array(gam_d), np.array(cnt_d), "spherical", sample_var, maxlag_km=maxlag_km
        )
        ranges.append(fit["range_km"])
        out_dirs.append(
            {
                "angle_key": key,
                "label": label,
                "lag_centers_km": lags_d,
                "semivariance": gam_d,
                "pair_counts": cnt_d,
                "sill": fit["total_sill"],
                "nugget": fit["nugget"],
                "range_km": fit["range_km"],
            }
        )
    r_min = max(min(ranges), 1e-3) if ranges else 1.0
    r_max = max(ranges) if ranges else 1.0
    max_dir = out_dirs[int(np.argmax(ranges))] if out_dirs else {"label": "0°"}
    return {
        "directions": out_dirs,
        "anisotropy_ratio": round(float(r_max / r_min), 3),
        "major_direction": max_dir["label"],
        "min_range_km": round(float(r_min), 2),
        "max_range_km": round(float(r_max), 2),
    }


def fit_variogram_model(
    lags: np.ndarray,
    semivars: np.ndarray,
    counts: np.ndarray,
    model: str,
    sample_var: float,
    maxlag_km: float | None = None,
) -> dict[str, Any]:
    """Fit theoretical variogram via pair-weighted nonlinear least squares (unified Cressie WLS weights)."""
    v_ref = max(float(sample_var), float(np.max(semivars)) if len(semivars) else 1.0, 1e-4)
    if len(lags) < 4:
        c0, c1, a = round(0.15 * v_ref, 4), round(0.85 * v_ref, 4), 100.0
        return {
            "model": model,
            "label": MODEL_NAMES_ES[model],
            "nugget": c0,
            "partial_sill": c1,
            "total_sill": round(c0 + c1, 4),
            "range_km": a,
            "nugget_ratio": round(c0 / (c0 + c1), 4),
            "weighted_sse": 0.0,
            "r2_vario": 0.0,
            "curve_semivariance": [],
        }

    eff_maxlag = float(maxlag_km) if maxlag_km is not None else float(np.max(lags)) * 1.15
    max_rng = max(min(1.25 * eff_maxlag, 250.0), 40.0)
    p0 = [max(0.1 * v_ref, 1e-4), max(0.85 * v_ref, 1e-4), min(max(float(np.median(lags)), 30.0), 0.85 * max_rng)]
    bounds = ([0.0, 1e-4, 20.0], [0.9 * v_ref, 3.0 * v_ref, max_rng])
    # Unified Cressie-like WLS weights used identically in curve_fit and model-selection SSE
    w = np.maximum(counts, 1.0) / np.maximum(semivars, 0.05 * v_ref) ** 2
    sigma = 1.0 / np.sqrt(w)

    def _fn(h, c0, c1, a):
        return semivariogram_model(h, model, c0, c1, a)

    try:
        popt, _ = curve_fit(_fn, lags, semivars, p0=p0, sigma=sigma, bounds=bounds, maxfev=5000)
        c0, c1, a = float(popt[0]), float(popt[1]), float(popt[2])
    except Exception:
        c0, c1, a = float(p0[0]), float(p0[1]), float(p0[2])

    pred = _fn(lags, c0, c1, a)
    resid = semivars - pred
    wsse = float(np.sum(w * resid**2))
    r2_v = float(r2_score(semivars, pred)) if len(semivars) >= 2 and np.var(semivars) > 0 else 0.0
    return {
        "model": model,
        "label": MODEL_NAMES_ES[model],
        "nugget": round(c0, 4),
        "partial_sill": round(c1, 4),
        "total_sill": round(c0 + c1, 4),
        "range_km": round(a, 2),
        "nugget_ratio": round(c0 / max(c0 + c1, 1e-9), 4),
        "weighted_sse": round(wsse, 2),
        "r2_vario": round(r2_v, 4),
        "curve_semivariance": [round(float(x), 4) for x in pred],
    }


def _build_drift_matrix(
    x_km: np.ndarray,
    y_km: np.ndarray,
    dist_coast_km: np.ndarray,
    is_maritime: np.ndarray,
    drift_spec: str,
    norm_stats: dict[str, tuple[float, float]] | None = None,
) -> tuple[np.ndarray, dict[str, tuple[float, float]]]:
    """Construct standardized trend design matrix F for UK numerical stability."""
    if norm_stats is None:
        mx, sx = float(np.mean(x_km)), max(float(np.std(x_km)), 1e-6)
        my, sy = float(np.mean(y_km)), max(float(np.std(y_km)), 1e-6)
        md, sd = float(np.mean(dist_coast_km)), max(float(np.std(dist_coast_km)), 1e-6)
        norm_stats = {"x": (mx, sx), "y": (my, sy), "d": (md, sd)}
    mx, sx = norm_stats["x"]
    my, sy = norm_stats["y"]
    md, sd = norm_stats["d"]
    xs = (x_km - mx) / sx
    ys = (y_km - my) / sy
    ds = (dist_coast_km - md) / sd
    ones = np.ones_like(xs)
    if drift_spec == "linear":
        F = np.column_stack([ones, xs, ys])
    elif drift_spec == "quad":
        F = np.column_stack([ones, xs, ys, xs**2, xs * ys, ys**2])
    elif drift_spec == "phys":
        F = np.column_stack([ones, xs, ys, ds, is_maritime.astype(float)])
    else:
        raise ValueError(f"Unknown drift_spec: {drift_spec}")
    return F, norm_stats


def _solve_kriging_chunk(A: np.ndarray, rhs: np.ndarray, k: int) -> np.ndarray:
    """Vectorized batched linear solver with lstsq fallback ONLY for singular/unstable rows."""
    try:
        sol = np.linalg.solve(A, rhs[..., None])[..., 0]
    except np.linalg.LinAlgError:
        sol = np.full((A.shape[0], A.shape[1]), np.nan, dtype=float)
        for i in range(A.shape[0]):
            try:
                sol[i] = np.linalg.solve(A[i], rhs[i])
            except np.linalg.LinAlgError:
                sol[i] = np.linalg.lstsq(A[i], rhs[i], rcond=1e-7)[0]

    bad = ~np.all(np.isfinite(sol), axis=1) | (np.max(np.abs(sol[:, :k]), axis=1) > 50.0)
    if np.any(bad):
        for i in np.flatnonzero(bad):
            sol[i] = np.linalg.lstsq(A[i], rhs[i], rcond=1e-6)[0]
    return sol


def _build_local_uk_design(
    c_sub: np.ndarray,
    q_sub: np.ndarray,
    nbr_d: np.ndarray,
    drift_spec: str,
    train_drift_sub: np.ndarray | None = None,
    query_drift_sub: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Construct locally centered/scaled drift design matrices (F_loc, f0_loc, subset_mask)."""
    b_sz, k, _ = c_sub.shape
    s_loc = np.maximum(np.median(nbr_d, axis=1), 1.0)[:, None]
    u = (c_sub[:, :, 0] - q_sub[:, 0:1]) / s_loc
    v = (c_sub[:, :, 1] - q_sub[:, 1:2]) / s_loc
    ones = np.ones((b_sz, k), dtype=float)

    if drift_spec == "linear":
        F_loc = np.stack([ones, u, v], axis=2)
        f0_loc = np.zeros((b_sz, 3), dtype=float)
        f0_loc[:, 0] = 1.0
        return F_loc, f0_loc, np.ones(b_sz, dtype=bool)

    if drift_spec == "quad":
        F_loc = np.stack([ones, u, v, u * u, u * v, v * v], axis=2)
        f0_loc = np.zeros((b_sz, 6), dtype=float)
        f0_loc[:, 0] = 1.0
        return F_loc, f0_loc, np.ones(b_sz, dtype=bool)

    if drift_spec == "phys":
        assert train_drift_sub is not None and query_drift_sub is not None
        d_sub = train_drift_sub[:, :, 3]
        d0 = query_drift_sub[:, 3:4]
        s_d = np.maximum(np.std(d_sub, axis=1, keepdims=True), 1e-3)
        d_loc = (d_sub - d0) / s_d
        mar_sub = train_drift_sub[:, :, 4]
        mar0 = query_drift_sub[:, 4]
        mar_sum = np.sum(mar_sub > 0.5, axis=1)
        is_mixed = (mar_sum > 0) & (mar_sum < k)
        # We return 5-col mixed design by default; caller handles same_const (4-col) & mismatch separately
        F_loc = np.stack([ones, u, v, d_loc, mar_sub], axis=2)
        f0_loc = np.zeros((b_sz, 5), dtype=float)
        f0_loc[:, 0] = 1.0
        f0_loc[:, 4] = mar0
        return F_loc, f0_loc, is_mixed

    raise ValueError(f"Unknown drift_spec: {drift_spec}")


def kriging_predict_batch(
    train_coords: np.ndarray,
    train_vals: np.ndarray,
    query_coords: np.ndarray,
    mode: str,
    model: str,
    c0: float,
    c1: float,
    a: float,
    k_max: int = 16,
    sk_mean: float | None = None,
    train_drift: np.ndarray | None = None,
    query_drift: np.ndarray | None = None,
    exclude_self: bool = False,
    drift_spec: str | None = None,
    beta_global: np.ndarray | None = None,
    uk_strategy: str = "global_rk",
) -> tuple[np.ndarray, np.ndarray]:
    """Vectorized batched local-neighborhood Exact Simple, Ordinary, or Universal Kriging."""
    n_train = len(train_coords)
    k_eff = min(k_max + (1 if exclude_self else 0), n_train)
    tree = cKDTree(train_coords)
    dists_all, idxs_all = tree.query(query_coords, k=k_eff)
    if k_eff == 1:
        dists_all = dists_all[:, None]
        idxs_all = idxs_all[:, None]

    n_q = len(query_coords)
    k = min(k_max, n_train - (1 if exclude_self else 0))
    if exclude_self:
        nbr_idx_all = np.empty((n_q, k), dtype=int)
        nbr_d_all = np.empty((n_q, k), dtype=float)
        row_arange = np.arange(n_q)
        same_mask = idxs_all == row_arange[:, None]
        if np.all(np.sum(same_mask, axis=1) == 1):
            keep_mask = ~same_mask
            nbr_idx_all = idxs_all[keep_mask].reshape(n_q, k_eff - 1)[:, :k]
            nbr_d_all = dists_all[keep_mask].reshape(n_q, k_eff - 1)[:, :k]
        else:
            for m in range(n_q):
                km = idxs_all[m] != m
                nbr_idx_all[m] = idxs_all[m, km][:k]
                nbr_d_all[m] = dists_all[m, km][:k]
    else:
        nbr_idx_all = idxs_all[:, :k]
        nbr_d_all = dists_all[:, :k]

    total_sill = c0 + c1
    mu_sk_arr: np.ndarray | None = None
    if sk_mean is None:
        if exclude_self and n_train > 1:
            mu_sk_arr = (float(np.sum(train_vals)) - train_vals) / float(n_train - 1)
            mu_sk = float(np.mean(train_vals))
        else:
            mu_sk = float(np.mean(train_vals))
    elif isinstance(sk_mean, np.ndarray):
        mu_sk_arr = sk_mean
        mu_sk = float(np.mean(sk_mean))
    else:
        mu_sk = float(sk_mean)
    preds = np.empty(n_q, dtype=float)
    variances = np.empty(n_q, dtype=float)
    jitter = max(1e-7 * total_sill, 1e-9)
    diag_k = np.arange(k)

    # Precompute global drift OLS + spatial sandwich Cov(beta_OLS) for global_rk
    resids_global: np.ndarray | None = None
    Q_inv_rk: np.ndarray | None = None
    cov_beta_rk: np.ndarray | None = None
    beta_rk: np.ndarray | None = None
    loo_adj_rk: np.ndarray | None = None
    if mode == "uk" and train_drift is not None:
        p_dr = train_drift.shape[1]
        XtX = train_drift.T @ train_drift + 1e-8 * np.eye(p_dr)
        Q_inv_rk = np.linalg.inv(XtX)
        beta_rk = Q_inv_rk @ (train_drift.T @ train_vals) if beta_global is None else beta_global
        resids_global = train_vals - (train_drift @ beta_rk)
        if uk_strategy == "global_rk":
            CF = np.zeros((n_train, p_dr), dtype=float)
            for s_i in range(0, n_train, 512):
                e_i = min(s_i + 512, n_train)
                d_blk = np.hypot(
                    train_coords[s_i:e_i, 0:1] - train_coords[None, :, 0],
                    train_coords[s_i:e_i, 1:2] - train_coords[None, :, 1],
                )
                C_blk = total_sill - semivariogram_model(d_blk, model, c0, c1, a)
                C_blk[np.arange(e_i - s_i), np.arange(s_i, e_i)] = total_sill
                CF[s_i:e_i] = C_blk @ train_drift
            cov_beta_rk = Q_inv_rk @ (train_drift.T @ CF) @ Q_inv_rk
        if exclude_self:
            h_diag = np.sum((train_drift @ Q_inv_rk) * train_drift, axis=1)
            loo_adj_rk = resids_global / np.maximum(1.0 - h_diag, 1e-4)

    chunk_sz = 512
    for start in range(0, n_q, chunk_sz):
        end = min(start + chunk_sz, n_q)
        b_idx = nbr_idx_all[start:end]
        b_d = nbr_d_all[start:end]
        b_sz = end - start
        c_sub = train_coords[b_idx]  # (B, k, 2)
        z_sub = train_vals[b_idx]    # (B, k)
        q_sub = query_coords[start:end]  # (B, 2)

        h_mat = np.hypot(c_sub[:, :, 0:1] - c_sub[:, None, :, 0], c_sub[:, :, 1:2] - c_sub[:, None, :, 1])
        gam_mat = semivariogram_model(h_mat, model, c0, c1, a)
        gam_mat[:, diag_k, diag_k] = 0.0
        gam0 = semivariogram_model(b_d, model, c0, c1, a)

        if mode == "sk":
            C_mat = total_sill - gam_mat
            C_mat[:, diag_k, diag_k] = total_sill + jitter
            c0_vec = np.where(b_d < 1e-10, total_sill, total_sill - gam0)
            w = _solve_kriging_chunk(C_mat, c0_vec, k)
            mu_b = mu_sk_arr[start:end, None] if mu_sk_arr is not None else mu_sk
            b_pred = (mu_b[:, 0] if mu_sk_arr is not None else mu_sk) + np.sum(w * (z_sub - mu_b), axis=1)
            b_var = np.maximum(0.0, total_sill - np.sum(w * c0_vec, axis=1))
        elif mode == "ok":
            A = np.zeros((b_sz, k + 1, k + 1), dtype=float)
            A[:, :k, :k] = gam_mat
            A[:, diag_k, diag_k] = -jitter
            A[:, :k, k] = 1.0
            A[:, k, :k] = 1.0
            rhs = np.empty((b_sz, k + 1), dtype=float)
            rhs[:, :k] = gam0
            rhs[:, k] = 1.0
            sol = _solve_kriging_chunk(A, rhs, k)
            w = sol[:, :k]
            mu_lag = sol[:, k]
            b_pred = np.sum(w * z_sub, axis=1)
            b_var = np.maximum(0.0, np.sum(w * gam0, axis=1) + mu_lag)
        elif mode == "uk" and uk_strategy == "global_rk":
            assert train_drift is not None and query_drift is not None
            assert Q_inv_rk is not None and cov_beta_rk is not None and beta_rk is not None and resids_global is not None
            qd_sub = query_drift[start:end]
            tr_sub = train_drift[b_idx]
            if exclude_self:
                assert loo_adj_rk is not None
                delta_b = (Q_inv_rk @ qd_sub.T).T * loo_adj_rk[start:end, None]
                beta_loo = beta_rk[None, :] - delta_b
                m_q = np.sum(qd_sub * beta_loo, axis=1)
                e_sub = z_sub - np.einsum("bkp,bp->bk", tr_sub, beta_loo)
            else:
                m_q = qd_sub @ beta_rk
                e_sub = resids_global[b_idx]

            C_mat = total_sill - gam_mat
            C_mat[:, diag_k, diag_k] = total_sill + jitter
            c0_vec = np.where(b_d < 1e-10, total_sill, total_sill - gam0)
            w_rk = _solve_kriging_chunk(C_mat, c0_vec, k)
            b_pred = m_q + np.sum(w_rk * e_sub, axis=1)
            s2_sk = np.maximum(0.0, total_sill - np.sum(w_rk * c0_vec, axis=1))
            d0 = qd_sub - np.einsum("bk,bkp->bp", w_rk, tr_sub)
            drift_var = np.maximum(0.0, np.sum((d0 @ cov_beta_rk) * d0, axis=1))
            b_var = np.maximum(0.0, s2_sk + drift_var)
        elif mode == "uk":
            assert train_drift is not None and query_drift is not None
            tr_sub = train_drift[b_idx]
            qd_sub = query_drift[start:end]
            spec = drift_spec
            if spec is None:
                p_in = tr_sub.shape[2]
                spec = "linear" if p_in == 3 else ("quad" if p_in == 6 else ("phys" if p_in == 5 else "raw"))

            if spec in ("linear", "quad", "phys"):
                F_loc, f0_loc, mixed_mask = _build_local_uk_design(
                    c_sub, q_sub, b_d, spec, train_drift_sub=tr_sub, query_drift_sub=qd_sub,
                )
            else:
                F_loc, f0_loc = tr_sub, qd_sub
                mixed_mask = np.ones(b_sz, dtype=bool)

            b_pred = np.empty(b_sz, dtype=float)
            b_var = np.empty(b_sz, dtype=float)

            # Group 1: Full-rank batched UK (all linear/quad, and mixed phys)
            if np.any(mixed_mask):
                idx_m = np.flatnonzero(mixed_mask)
                F_m = F_loc[idx_m]
                f0_m = f0_loc[idx_m]
                p_f = F_m.shape[2]
                A_m = np.zeros((len(idx_m), k + p_f, k + p_f), dtype=float)
                A_m[:, :k, :k] = gam_mat[idx_m]
                A_m[:, diag_k, diag_k] = -jitter
                A_m[:, :k, k:] = F_m
                A_m[:, k:, :k] = np.transpose(F_m, (0, 2, 1))
                rhs_m = np.empty((len(idx_m), k + p_f), dtype=float)
                rhs_m[:, :k] = gam0[idx_m]
                rhs_m[:, k:] = f0_m
                sol_m = _solve_kriging_chunk(A_m, rhs_m, k)
                w_m = sol_m[:, :k]
                mu_m = sol_m[:, k:]
                b_pred[idx_m] = np.sum(w_m * z_sub[idx_m], axis=1)
                b_var[idx_m] = np.maximum(0.0, np.sum(w_m * gam0[idx_m], axis=1) + np.sum(mu_m * f0_m, axis=1))

            # Group 2 & 3 (only for phys when all neighbors share one is_maritime flag)
            non_mixed = ~mixed_mask
            if np.any(non_mixed):
                mar0_sub = qd_sub[:, 4]
                mar_first = tr_sub[:, 0, 4]
                same_flag = non_mixed & (np.abs(mar0_sub - mar_first) < 0.5)
                mismatch_flag = non_mixed & ~same_flag

                if np.any(same_flag):
                    idx_s = np.flatnonzero(same_flag)
                    F_s = F_loc[idx_s, :, :4]
                    f0_s = f0_loc[idx_s, :4]
                    A_s = np.zeros((len(idx_s), k + 4, k + 4), dtype=float)
                    A_s[:, :k, :k] = gam_mat[idx_s]
                    A_s[:, diag_k, diag_k] = -jitter
                    A_s[:, :k, k:] = F_s
                    A_s[:, k:, :k] = np.transpose(F_s, (0, 2, 1))
                    rhs_s = np.empty((len(idx_s), k + 4), dtype=float)
                    rhs_s[:, :k] = gam0[idx_s]
                    rhs_s[:, k:] = f0_s
                    sol_s = _solve_kriging_chunk(A_s, rhs_s, k)
                    w_s = sol_s[:, :k]
                    mu_s = sol_s[:, k:]
                    b_pred[idx_s] = np.sum(w_s * z_sub[idx_s], axis=1)
                    b_var[idx_s] = np.maximum(0.0, np.sum(w_s * gam0[idx_s], axis=1) + np.sum(mu_s * f0_s, axis=1))

                if np.any(mismatch_flag):
                    idx_mm = np.flatnonzero(mismatch_flag)
                    A_mm = np.zeros((len(idx_mm), k + 1, k + 1), dtype=float)
                    A_mm[:, :k, :k] = gam_mat[idx_mm]
                    A_mm[:, diag_k, diag_k] = -jitter
                    A_mm[:, :k, k] = 1.0
                    A_mm[:, k, :k] = 1.0
                    rhs_mm = np.empty((len(idx_mm), k + 1), dtype=float)
                    rhs_mm[:, :k] = gam0[idx_mm]
                    rhs_mm[:, k] = 1.0
                    sol_mm = _solve_kriging_chunk(A_mm, rhs_mm, k)
                    w_mm = sol_mm[:, :k]
                    mu_mm = sol_mm[:, k]
                    if resids_global is not None and beta_global is not None:
                        r_sub = resids_global[b_idx[idx_mm]]
                        b_pred[idx_mm] = (qd_sub[idx_mm] @ beta_global) + np.sum(w_mm * r_sub, axis=1)
                    else:
                        b_pred[idx_mm] = np.sum(w_mm * z_sub[idx_mm], axis=1)
                    b_var[idx_mm] = np.maximum(0.0, np.sum(w_mm * gam0[idx_mm], axis=1) + mu_mm)
        else:
            raise ValueError(f"Unknown Kriging mode: {mode}")

        # Exact colocation override when querying grid onto observed pixel with ~0 nugget
        if not exclude_self and c0 <= 1e-8:
            min_idx = np.argmin(b_d, axis=1)
            exact_m = b_d[np.arange(b_sz), min_idx] < 1e-9
            if np.any(exact_m):
                rows_e = np.flatnonzero(exact_m)
                b_pred[rows_e] = z_sub[rows_e, min_idx[rows_e]]
                b_var[rows_e] = 0.0

        preds[start:end] = b_pred
        variances[start:end] = b_var

    return preds, variances


def idw_predict_batch(
    train_coords: np.ndarray,
    train_vals: np.ndarray,
    query_coords: np.ndarray,
    power: float = 2.0,
    k: int = 12,
    exclude_self: bool = False,
) -> np.ndarray:
    k_eff = min(k + (1 if exclude_self else 0), len(train_coords))
    tree = cKDTree(train_coords)
    dists_all, idxs_all = tree.query(query_coords, k=k_eff)
    if k_eff == 1:
        dists_all = dists_all[:, None]
        idxs_all = idxs_all[:, None]
    out = np.empty(len(query_coords), dtype=float)
    for m in range(len(query_coords)):
        nbr_idx = idxs_all[m]
        nbr_d = dists_all[m]
        if exclude_self:
            keep = nbr_idx != m
            nbr_idx = nbr_idx[keep][:k]
            nbr_d = nbr_d[keep][:k]
        else:
            nbr_idx = nbr_idx[:k]
            nbr_d = nbr_d[:k]
        if np.min(nbr_d) < 1e-10:
            out[m] = float(train_vals[nbr_idx[int(np.argmin(nbr_d))]])
        else:
            w = 1.0 / (nbr_d**power)
            out[m] = float(np.sum(w * train_vals[nbr_idx]) / np.sum(w))
    return out


def delaunay_predict_batch(
    train_coords: np.ndarray,
    train_vals: np.ndarray,
    query_coords: np.ndarray,
) -> np.ndarray:
    from scipy.interpolate import LinearNDInterpolator
    interp = LinearNDInterpolator(train_coords, train_vals)
    z = interp(query_coords)
    nan_mask = ~np.isfinite(z)
    if np.any(nan_mask):
        tree = cKDTree(train_coords)
        _, idx = tree.query(query_coords[nan_mask], k=1)
        z[nan_mask] = train_vals[idx]
    return np.asarray(z, dtype=float)


def eval_cv_metrics(
    obs: np.ndarray,
    pred: np.ndarray,
    krig_var: np.ndarray | None = None,
) -> dict[str, Any]:
    # Unified sign convention: error = obs - pred (+ = underprediction, - = overprediction), matching z_i and maps
    err = obs - pred
    me = float(np.mean(err))
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err**2)))
    sst = float(np.sum((obs - np.mean(obs)) ** 2))
    r2_cv = float(1.0 - np.sum(err**2) / sst) if sst > 0 else 0.0
    pr = float(np.corrcoef(obs, pred)[0, 1]) if np.std(pred) > 1e-9 else 0.0
    sr = float(pd.Series(obs).corr(pd.Series(pred), method="spearman")) if np.std(pred) > 1e-9 else 0.0
    msdr = None
    ci95 = None
    if krig_var is not None:
        kv = np.maximum(krig_var, 1e-6)
        z_scores = err / np.sqrt(kv)
        msdr = round(float(np.mean(z_scores**2)), 4)
        ci95 = round(float(np.mean(np.abs(z_scores) <= 1.96) * 100.0), 2)
    return {
        "me": round(me, 4),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2_cv": round(r2_cv, 4),
        "pearson_r": round(pr, 4),
        "spearman_rho": round(sr, 4),
        "msdr": msdr,
        "ci95_coverage": ci95,
    }


def _sk_mu_for_fold(tv: np.ndarray, mu_kind: str) -> float:
    if mu_kind == "median":
        return float(np.median(tv))
    if mu_kind == "low":
        return max(0.0, float(np.mean(tv)) - 0.5 * float(np.std(tv, ddof=1)))
    if mu_kind == "high":
        return float(np.mean(tv)) + 0.5 * float(np.std(tv, ddof=1))
    return float(np.mean(tv))


def run_cv_holdout(
    protocol: str,
    folds: np.ndarray,
    coords: np.ndarray,
    vals: np.ndarray,
    method: str,
    vario_raw: dict[str, Any],
    vario_resids: dict[str, dict[str, Any]],
    drifts: dict[str, np.ndarray],
    k_ok: int = 16,
    idw_p: float = 2.0,
    idw_k: int = 12,
    sk_mu_kind: str = "mean",
    fold_varios: dict[int, dict[str, Any]] | None = None,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Evaluate any of the 8 interpolators turning off known max_pp pixels with zero leakage."""
    n = len(vals)
    preds = np.empty(n, dtype=float)
    variances = np.empty(n, dtype=float) if method in ("SK", "OK", "UK_linear", "UK_quad", "UK_phys") else None

    if protocol == "loocv":
        if method == "NN":
            tree = cKDTree(coords)
            _, idx = tree.query(coords, k=2)
            return vals[idx[:, 1]], None
        if method == "IDW":
            return idw_predict_batch(coords, vals, coords, power=idw_p, k=idw_k, exclude_self=True), None
        if method == "Delaunay":
            # Local k=20 neighborhood Delaunay re-triangulation excluding self
            k_del = min(21, n)
            tree = cKDTree(coords)
            _, idxs_all = tree.query(coords, k=k_del)
            for i in range(n):
                nbrs = [int(j) for j in idxs_all[i] if j != i][:20]
                preds[i] = delaunay_predict_batch(coords[nbrs], vals[nbrs], coords[i : i + 1])[0]
            return preds, None
        if method == "SK":
            mu_arg: float | None = None if sk_mu_kind == "mean" else _sk_mu_for_fold(vals, sk_mu_kind)
            p, v = kriging_predict_batch(
                coords, vals, coords, "sk", vario_raw["model"],
                vario_raw["nugget"], vario_raw["partial_sill"], vario_raw["range_km"],
                k_max=k_ok, sk_mean=mu_arg, exclude_self=True,
            )
            return p, v
        if method == "OK":
            p, v = kriging_predict_batch(
                coords, vals, coords, "ok", vario_raw["model"],
                vario_raw["nugget"], vario_raw["partial_sill"], vario_raw["range_km"],
                k_max=k_ok, exclude_self=True,
            )
            return p, v
        drift_key = method.replace("UK_", "")
        vr = vario_resids[drift_key]
        F = drifts[drift_key]
        beta_g = np.linalg.lstsq(F, vals, rcond=None)[0]
        p, v = kriging_predict_batch(
            coords, vals, coords, "uk", vr["model"],
            vr["nugget"], vr["partial_sill"], vr["range_km"],
            k_max=k_ok, train_drift=F, query_drift=F, exclude_self=True,
            drift_spec=drift_key, beta_global=beta_g,
        )
        return p, v

    # K-Fold or Spatial-Block holdout: hide entire fold at once AND refit variogram inside each training fold!
    for f_id in np.unique(folds):
        f_int = int(f_id)
        test_m = folds == f_int
        train_m = ~test_m
        tc, tv = coords[train_m], vals[train_m]
        qc = coords[test_m]
        fv = fold_varios[f_int] if fold_varios is not None and f_int in fold_varios else None
        if method == "NN":
            tree = cKDTree(tc)
            _, idx = tree.query(qc, k=1)
            preds[test_m] = tv[idx]
        elif method == "Delaunay":
            preds[test_m] = delaunay_predict_batch(tc, tv, qc)
        elif method == "IDW":
            preds[test_m] = idw_predict_batch(tc, tv, qc, power=idw_p, k=idw_k, exclude_self=False)
        elif method == "SK":
            vr_sk = fv["SK"] if fv is not None else vario_raw
            p, v = kriging_predict_batch(
                tc, tv, qc, "sk", vr_sk["model"],
                vr_sk["nugget"], vr_sk["partial_sill"], vr_sk["range_km"],
                k_max=k_ok, sk_mean=_sk_mu_for_fold(tv, sk_mu_kind), exclude_self=False,
            )
            preds[test_m] = p
            assert variances is not None
            variances[test_m] = v
        elif method == "OK":
            vr_ok = fv["OK"] if fv is not None else vario_raw
            p, v = kriging_predict_batch(
                tc, tv, qc, "ok", vr_ok["model"],
                vr_ok["nugget"], vr_ok["partial_sill"], vr_ok["range_km"],
                k_max=k_ok, exclude_self=False,
            )
            preds[test_m] = p
            assert variances is not None
            variances[test_m] = v
        else:
            drift_key = method.replace("UK_", "")
            vr = fv[method] if fv is not None else vario_resids[drift_key]
            F = drifts[drift_key]
            beta_g = np.linalg.lstsq(F[train_m], tv, rcond=None)[0]
            p, v = kriging_predict_batch(
                tc, tv, qc, "uk", vr["model"],
                vr["nugget"], vr["partial_sill"], vr["range_km"],
                k_max=k_ok, train_drift=F[train_m], query_drift=F[test_m], exclude_self=False,
                drift_spec=drift_key, beta_global=beta_g,
            )
            preds[test_m] = p
            assert variances is not None
            variances[test_m] = v

    return preds, variances


def grid_payload(
    layer_id: str,
    label: str,
    units: str,
    vals_inside: np.ndarray,
    mask_inside: np.ndarray,
    nx: int = GRID_NX,
    ny: int = GRID_NY,
    bounds_km: tuple[float, float, float, float] = TARGET_BOUNDS_KM,
) -> dict[str, Any]:
    """Pack continuous prediction/uncertainty array into KdeGridData (row_order='top_to_bottom')."""
    # Compute in bottom-to-top (ny, nx) order then flip rows vertically so top row is ymax!
    full = np.full(nx * ny, np.nan, dtype=float)
    full[mask_inside] = vals_inside
    arr_2d = full.reshape(ny, nx)[::-1, :]  # top_to_bottom!
    flat_list: list[float | None] = [round(float(v), 3) if np.isfinite(v) else None for v in arr_2d.ravel()]
    finite_vals = vals_inside[np.isfinite(vals_inside)]
    return {
        "layer_id": layer_id,
        "label": label,
        "units": units,
        "crs": "EPSG:9377",
        "nx": nx,
        "ny": ny,
        "row_order": "top_to_bottom",
        "bounds_km": [round(float(b), 3) for b in bounds_km],
        "min_val": round(float(np.min(finite_vals)), 3) if len(finite_vals) else 0.0,
        "max_val": round(float(np.max(finite_vals)), 3) if len(finite_vals) else 0.0,
        "mean_val": round(float(np.mean(finite_vals)), 3) if len(finite_vals) else 0.0,
        "values": flat_list,
    }


def _extract_tessellation_edges(coords: np.ndarray, win_km: Any, max_edges: int = 3800) -> dict[str, list[list[float]]]:
    """Extract Delaunay triangle edges and Voronoi ridge segments clipped to W."""
    del_edges: list[list[float]] = []
    vor_edges: list[list[float]] = []
    tri = Delaunay(coords)
    seen_pairs: set[tuple[int, int]] = set()
    for s in tri.simplices:
        for a_i, b_i in ((s[0], s[1]), (s[1], s[2]), (s[2], s[0])):
            p1, p2 = (int(min(a_i, b_i)), int(max(a_i, b_i)))
            if (p1, p2) not in seen_pairs:
                seen_pairs.add((p1, p2))
                del_edges.append([round(float(coords[p1, 0]), 1), round(float(coords[p1, 1]), 1),
                                  round(float(coords[p2, 0]), 1), round(float(coords[p2, 1]), 1)])

    vor = Voronoi(coords)
    minx, miny, maxx, maxy = win_km.bounds
    for vpair in vor.ridge_vertices:
        if -1 in vpair:
            continue
        p0, p1 = vor.vertices[vpair[0]], vor.vertices[vpair[1]]
        if (minx - 10 <= p0[0] <= maxx + 10 and miny - 10 <= p0[1] <= maxy + 10 and
                minx - 10 <= p1[0] <= maxx + 10 and miny - 10 <= p1[1] <= maxy + 10):
            vor_edges.append([round(float(p0[0]), 1), round(float(p0[1]), 1),
                              round(float(p1[0]), 1), round(float(p1[1]), 1)])

    # Uniformly subsample across the full edge list (never slice leading Qhull order!)
    if len(del_edges) > max_edges:
        idx_d = np.linspace(0, len(del_edges) - 1, max_edges, dtype=int)
        del_edges = [del_edges[int(i)] for i in idx_d]
    if len(vor_edges) > max_edges:
        idx_v = np.linspace(0, len(vor_edges) - 1, max_edges, dtype=int)
        vor_edges = [vor_edges[int(i)] for i in idx_v]
    return {"delaunay_edges": del_edges, "voronoi_edges": vor_edges}


def main() -> None:
    t0 = time.perf_counter()
    print("Loading parametric datasets and geospatial masks for Tema 3 Surface & Kriging...")
    datasets, win_km, countries_gdf, coast_gdf = load_surface_source_datasets()
    deps_raw = gpd.read_file(BOUNDARIES_DIR / "departments_w_9377.geojson")
    deps_geoms_km = [_scale_geom_to_km(g) for g in deps_raw.geometry]
    deps_macros = [MACROREGION_BY_DEPT.get(str(d), "Andes Occidentales") for d in deps_raw["department"]]
    dept_pts = np.array([[g.representative_point().x, g.representative_point().y] for g in deps_geoms_km], dtype=float)

    land_union = _scale_geom_to_km(unary_union(countries_gdf.to_crs(9377).geometry))
    coast_union = _scale_geom_to_km(unary_union(coast_gdf.to_crs(9377).geometry))
    transformer_km = Transformer.from_crs("EPSG:4326", "EPSG:9377", always_xy=True)

    # Exact denominator of 0.1 deg IMERG centers falling inside study window W
    imerg_lons = np.round(-77.65 + 0.1 * np.arange(45), 2)
    imerg_lats = np.round(3.95 + 0.1 * np.arange(56), 2)
    ILon, ILat = np.meshgrid(imerg_lons, imerg_lats)
    ix_m, iy_m = transformer_km.transform(ILon.ravel(), ILat.ravel())
    imerg_possible_in_w = int(np.sum(contains_xy(win_km, ix_m / 1000.0, iy_m / 1000.0)))

    # Target interpolation grid coordinates (cell centers, bottom-to-top internally)
    minx, miny, maxx, maxy = TARGET_BOUNDS_KM
    dx = (maxx - minx) / GRID_NX
    dy = (maxy - miny) / GRID_NY
    gx = minx + (np.arange(GRID_NX) + 0.5) * dx
    gy = miny + (np.arange(GRID_NY) + 0.5) * dy
    XX, YY = np.meshgrid(gx, gy)
    grid_all_xy = np.column_stack([XX.ravel(), YY.ravel()])
    grid_mask_w = contains_xy(win_km, grid_all_xy[:, 0], grid_all_xy[:, 1])
    grid_xy = grid_all_xy[grid_mask_w]

    def _assign_macro_and_maritime(xk: float, yk: float) -> tuple[str, int]:
        pt = Point(xk, yk)
        for dg, dm in zip(deps_geoms_km, deps_macros):
            if dg.contains(pt):
                return dm, (1 if dm == "Sector Marítimo" else 0)
        idx_near = int(np.argmin(np.linalg.norm(dept_pts - np.array([xk, yk]), axis=1)))
        dm_near = deps_macros[idx_near]
        return dm_near, (1 if dm_near == "Sector Marítimo" else 0)

    # Offline physiological drift covariates on continuous target grid (100% consistent with Sector Marítimo)
    grid_is_mar = np.array([_assign_macro_and_maritime(float(x), float(y))[1] for x, y in grid_xy], dtype=float)
    grid_dist_coast = np.array([Point(x, y).distance(coast_union) for x, y in grid_xy], dtype=float)

    # Cache unique IMERG physical pixel covariates once across all patterns
    pixel_cov_cache: dict[tuple[float, float], tuple[float, float, float, int, str]] = {}

    all_datasets_summary: list[dict[str, Any]] = []
    patterns_out: dict[str, Any] = {}

    for pid in DATASET_IDS:
        t_p = time.perf_counter()
        df_sub = datasets[pid][["time_utc", "max_pp", "n_xmax_pixels", "id_xmax"]].copy()
        df_sub["year"] = df_sub["time_utc"].dt.year
        df_sub["month"] = df_sub["time_utc"].dt.month
        zero_steps = int((df_sub["max_pp"] <= 0.0).sum())

        # Approved A2.2 H1 filter: exclude zero-rain dry shields (max_pp <= 0.0) BEFORE exploding id_xmax
        # so genuine positive convective ties (2-4 pixels) are preserved without injecting up to 97 dry zeros per step.
        df_pos = df_sub[df_sub["max_pp"] > 0.0].copy()
        df_pos["is_tied"] = (df_pos["n_xmax_pixels"].fillna(1) > 1).astype(int)
        tied_steps = int(df_pos["is_tied"].sum())

        # Eq. (A7)-(A9): Explode id_xmax WITHOUT dividing max_pp across tied pixels!
        df_pos["pix"] = df_pos["id_xmax"].astype(str).str.split("|")
        ex = df_pos.explode("pix").reset_index(drop=True)
        xy_deg = ex["pix"].str.split(",", expand=True).astype(float)
        ex["lon"] = xy_deg[0].round(3)
        ex["lat"] = xy_deg[1].round(3)

        # Project unique (lon, lat) -> EPSG:9377 km + assign consistent macroregion & maritime indicator
        uniq_deg = ex[["lon", "lat"]].drop_duplicates().reset_index(drop=True)
        missing_pts = [
            (float(r.lon), float(r.lat))
            for r in uniq_deg.itertuples(index=False)
            if (float(r.lon), float(r.lat)) not in pixel_cov_cache
        ]
        if missing_pts:
            lons_m = np.array([p[0] for p in missing_pts])
            lats_m = np.array([p[1] for p in missing_pts])
            xm, ym = transformer_km.transform(lons_m, lats_m)
            x_km_arr, y_km_arr = xm / 1000.0, ym / 1000.0
            for lon_v, lat_v, xk, yk in zip(lons_m, lats_m, x_km_arr, y_km_arr):
                pt = Point(float(xk), float(yk))
                dc = float(pt.distance(coast_union))
                macro, imar = _assign_macro_and_maritime(float(xk), float(yk))
                pixel_cov_cache[(float(lon_v), float(lat_v))] = (float(xk), float(yk), dc, int(imar), macro)

        ex["macroregion"] = [pixel_cov_cache[(float(lo), float(la))][4] for lo, la in zip(ex["lon"], ex["lat"])]

        # Eq. (A10): Regional Monthly Median CPmax_{m,g,phi}
        monthly_a10 = []
        for macro in MACROREGIONS_ORDER:
            sub_m = ex[ex["macroregion"] == macro]
            row_vals: list[float | None] = []
            row_cnts: list[int] = []
            for mo in range(1, 13):
                vals_mo = sub_m.loc[sub_m["month"] == mo, "max_pp"]
                row_cnts.append(int(len(vals_mo)))
                row_vals.append(round(float(vals_mo.median()), 2) if len(vals_mo) > 0 else None)
            monthly_a10.append({"macroregion": macro, "months": MONTH_NAMES_ES, "medians_mmh": row_vals, "counts": row_cnts})

        # Eq. (A8): Annual mean per physical pixel, then Eq. (A9): mean over active years
        ann = ex.groupby(["lon", "lat", "year"], as_index=False)["max_pp"].mean()
        clim = ann.groupby(["lon", "lat"], as_index=False).agg(pmax_clim=("max_pp", "mean"), n_years=("year", "count"))
        ev_stats = ex.groupby(["lon", "lat"], as_index=False).agg(
            n_events=("max_pp", "count"),
            n_tied_events=("is_tied", "sum"),
        )
        clim = clim.merge(ev_stats, on=["lon", "lat"], how="left")
        cov_tuples = [pixel_cov_cache[(float(lo), float(la))] for lo, la in zip(clim["lon"], clim["lat"])]
        clim["x_km"] = [t[0] for t in cov_tuples]
        clim["y_km"] = [t[1] for t in cov_tuples]
        clim["dist_coast_km"] = [t[2] for t in cov_tuples]
        clim["is_maritime"] = [t[3] for t in cov_tuples]
        clim["macroregion"] = [t[4] for t in cov_tuples]
        clim = clim.sort_values(["x_km", "y_km"]).reset_index(drop=True)

        coords = clim[["x_km", "y_km"]].to_numpy(dtype=float)
        vals = clim["pmax_clim"].to_numpy(dtype=float)
        n_pix = len(vals)
        sample_var = float(np.var(vals, ddof=1))

        # ------------------------------------------------------------------
        # Cap. 19: Deterministic interpolation & IDW sensitivity
        # ------------------------------------------------------------------
        nn_grid_vals = idw_predict_batch(coords, vals, grid_xy, power=1.0, k=1, exclude_self=False)
        del_grid_vals = delaunay_predict_batch(coords, vals, grid_xy)
        idw_p1_vals = idw_predict_batch(coords, vals, grid_xy, power=1.0, k=12, exclude_self=False)
        idw_p2_vals = idw_predict_batch(coords, vals, grid_xy, power=2.0, k=12, exclude_self=False)
        idw_p4_vals = idw_predict_batch(coords, vals, grid_xy, power=4.0, k=12, exclude_self=False)

        idw_sens = []
        best_idw = {"rmse": 1e12, "p": 2.0, "k": 12}
        for pw in (0.5, 1.0, 2.0, 3.0, 4.0):
            for kv in (4, 8, 12, 16, 24):
                p_hat = idw_predict_batch(coords, vals, coords, power=pw, k=kv, exclude_self=True)
                m = eval_cv_metrics(vals, p_hat)
                row_s = {"power_p": pw, "k_neighbors": kv, **m}
                idw_sens.append(row_s)
                if m["rmse"] < best_idw["rmse"]:
                    best_idw = {"rmse": m["rmse"], "p": pw, "k": kv}
        idw_opt_vals = idw_predict_batch(coords, vals, grid_xy, power=best_idw["p"], k=best_idw["k"], exclude_self=False)
        tess_edges = _extract_tessellation_edges(coords, win_km)

        # ------------------------------------------------------------------
        # Cap. 20: Variography, Estimators, Lags, Cutoff, Anisotropy & Models
        # ------------------------------------------------------------------
        dist_mat = np.hypot(coords[:, 0:1] - coords[:, 0:1].T, coords[:, 1:2] - coords[:, 1:2].T)
        iu, ju = np.triu_indices(n_pix, k=1)
        rng_c = np.random.default_rng(SEED + 7)
        valid_cloud = np.where((dist_mat[iu, ju] > 0) & (dist_mat[iu, ju] <= 240.0))[0]
        cloud_sel = rng_c.choice(valid_cloud, size=min(480, len(valid_cloud)), replace=False)
        cloud_pts = [
            [
                round(float(dist_mat[iu[idx_c], ju[idx_c]]), 2),
                round(float(0.5 * (vals[iu[idx_c]] - vals[ju[idx_c]]) ** 2), 3),
                round(float(abs(vals[iu[idx_c]] - vals[ju[idx_c]])), 3),
            ]
            for idx_c in cloud_sel
        ]

        vario_base = compute_binned_variogram(dist_mat, vals, n_lags=20, maxlag_km=200.0, estimator="matheron")
        lags_b = np.array(vario_base["lag_centers_km"], dtype=float)
        gam_b = np.array(vario_base["semivariance"], dtype=float)
        cnt_b = np.array(vario_base["pair_counts"], dtype=float)

        model_fits_raw: dict[str, dict[str, Any]] = {}
        best_raw_model = "spherical"
        best_raw_sse = 1e18
        for mname in ("spherical", "exponential", "gaussian", "cubic", "matern"):
            fit = fit_variogram_model(lags_b, gam_b, cnt_b, mname, sample_var, maxlag_km=200.0)
            model_fits_raw[mname] = fit
            if fit["weighted_sse"] < best_raw_sse:
                best_raw_sse = fit["weighted_sse"]
                best_raw_model = mname
        best_raw_fit = model_fits_raw[best_raw_model]

        # Estimator sensitivity (Matheron, Cressie, Dowd, Genton) with all 5 theoretical model fits each
        est_sens = []
        for est in ("matheron", "cressie", "dowd", "genton"):
            vb = compute_binned_variogram(dist_mat, vals, n_lags=20, maxlag_km=200.0, estimator=est)
            e_lags = np.array(vb["lag_centers_km"], dtype=float)
            e_gam = np.array(vb["semivariance"], dtype=float)
            e_cnt = np.array(vb["pair_counts"], dtype=float)
            e_models: dict[str, dict[str, Any]] = {}
            e_best_name = best_raw_model
            e_best_sse = 1e18
            for mname in ("spherical", "exponential", "gaussian", "cubic", "matern"):
                fe = fit_variogram_model(e_lags, e_gam, e_cnt, mname, sample_var, maxlag_km=200.0)
                e_models[mname] = fe
                if fe["weighted_sse"] < e_best_sse:
                    e_best_sse = fe["weighted_sse"]
                    e_best_name = mname
            est_sens.append({
                "estimator": est,
                **vb,
                "best_model": e_best_name,
                "fit_best": e_models[e_best_name],
                "models": e_models,
            })

        lag_sens = []
        for nl in (10, 15, 20, 25, 30):
            vb = compute_binned_variogram(dist_mat, vals, n_lags=nl, maxlag_km=200.0, estimator="matheron")
            f_es = fit_variogram_model(np.array(vb["lag_centers_km"]), np.array(vb["semivariance"]), np.array(vb["pair_counts"]), best_raw_model, sample_var, maxlag_km=200.0)
            lag_sens.append({"n_lags": nl, "range_km": f_es["range_km"], "nugget": f_es["nugget"], "total_sill": f_es["total_sill"], "r2_vario": f_es["r2_vario"], "weighted_sse": f_es["weighted_sse"]})

        cutoff_sens = []
        for ml in (100.0, 150.0, 200.0, 250.0, 300.0):
            vb = compute_binned_variogram(dist_mat, vals, n_lags=20, maxlag_km=ml, estimator="matheron")
            f_es = fit_variogram_model(np.array(vb["lag_centers_km"]), np.array(vb["semivariance"]), np.array(vb["pair_counts"]), best_raw_model, sample_var, maxlag_km=ml)
            cutoff_sens.append({"maxlag_km": ml, "range_km": f_es["range_km"], "nugget": f_es["nugget"], "total_sill": f_es["total_sill"], "r2_vario": f_es["r2_vario"], "weighted_sse": f_es["weighted_sse"]})

        anisotropy = compute_directional_anisotropy(coords, vals, n_lags=15, maxlag_km=200.0)

        # Detrended residual variograms for Universal Kriging (linear, quad, phys)
        drifts_train: dict[str, np.ndarray] = {}
        drifts_grid: dict[str, np.ndarray] = {}
        drift_summaries: dict[str, dict[str, Any]] = {}
        vario_resids_best: dict[str, dict[str, Any]] = {}
        vario_resids_all: dict[str, dict[str, Any]] = {}

        for dkey in ("linear", "quad", "phys"):
            F_tr, nstats = _build_drift_matrix(
                clim["x_km"].to_numpy(), clim["y_km"].to_numpy(),
                clim["dist_coast_km"].to_numpy(), clim["is_maritime"].to_numpy(),
                dkey, norm_stats=None,
            )
            F_gr, _ = _build_drift_matrix(
                grid_xy[:, 0], grid_xy[:, 1], grid_dist_coast, grid_is_mar, dkey, norm_stats=nstats,
            )
            drifts_train[dkey] = F_tr
            drifts_grid[dkey] = F_gr
            beta_hat, _, _, _ = np.linalg.lstsq(F_tr, vals, rcond=None)
            m_hat = F_tr @ beta_hat
            resids = vals - m_hat
            r_var = float(np.var(resids, ddof=1))
            r_r2 = float(r2_score(vals, m_hat))
            drift_summaries[dkey] = {
                "r2_trend": round(r_r2, 4),
                "resid_variance": round(r_var, 4),
                "beta_coefs": [round(float(b), 4) for b in beta_hat],
            }
            vb_r = compute_binned_variogram(dist_mat, resids, n_lags=20, maxlag_km=200.0, estimator="matheron")
            best_r_sse = 1e18
            best_r_name = "spherical"
            fits_r: dict[str, dict[str, Any]] = {}
            for mname in ("spherical", "exponential", "gaussian", "cubic", "matern"):
                fr = fit_variogram_model(
                    np.array(vb_r["lag_centers_km"]), np.array(vb_r["semivariance"]), np.array(vb_r["pair_counts"]),
                    mname, r_var,
                )
                fits_r[mname] = fr
                if fr["weighted_sse"] < best_r_sse:
                    best_r_sse = fr["weighted_sse"]
                    best_r_name = mname
            vario_resids_best[dkey] = fits_r[best_r_name]
            vario_resids_all[dkey] = {
                "experimental": vb_r,
                "best_model": best_r_name,
                "models": fits_r,
            }

        # ------------------------------------------------------------------
        # Cap. 21: SK, OK, UK Sensitivity + Cross-Validation + Grid Maps
        # ------------------------------------------------------------------
        # Deterministic spatial block & 10-fold indices for holdout CV
        rng_f = np.random.default_rng(SEED + 101)
        perm = rng_f.permutation(n_pix)
        folds_10 = np.empty(n_pix, dtype=int)
        folds_10[perm] = np.arange(n_pix) % 10
        km_blk = KMeans(n_clusters=5, random_state=SEED, n_init=10)
        folds_blk5 = km_blk.fit_predict(coords).astype(int)

        # SK sensitivity: fixed/LOO mean + k
        mu_mean = float(np.mean(vals))
        mu_med = float(np.median(vals))
        sd_val = float(np.std(vals, ddof=1))
        sk_sens = []
        best_sk: dict[str, Any] = {"rmse": 1e12, "k": 16, "model": best_raw_model, "mu": mu_mean, "mu_kind": "mean"}
        for mu_kind, mu_lbl, mu_v in [
            ("mean", "Media muestral", mu_mean),
            ("median", "Mediana", mu_med),
            ("low", "Media − 0.5σ", max(0.0, mu_mean - 0.5 * sd_val)),
            ("high", "Media + 0.5σ", mu_mean + 0.5 * sd_val),
        ]:
            for kv in (8, 12, 16, 24):
                f_fit = model_fits_raw[best_raw_model]
                p_hat, v_hat = kriging_predict_batch(
                    coords, vals, coords, "sk", best_raw_model,
                    f_fit["nugget"], f_fit["partial_sill"], f_fit["range_km"],
                    k_max=kv, sk_mean=(None if mu_kind == "mean" else mu_v), exclude_self=True,
                )
                m = eval_cv_metrics(vals, p_hat, v_hat)
                sk_sens.append({"param_group": f"mu={mu_lbl}", "mean_val": round(mu_v, 3), "model": best_raw_model, "k_max": kv, **m})
                if m["rmse"] < best_sk["rmse"]:
                    best_sk = {"rmse": m["rmse"], "k": kv, "model": best_raw_model, "mu": mu_v, "mu_kind": mu_kind}

        # OK sensitivity: 5 models × k_max + nugget/range perturbations
        ok_sens_models = []
        best_ok = {"rmse": 1e12, "k": 16, "model": best_raw_model}
        for mname, fit in model_fits_raw.items():
            for kv in (8, 12, 16, 24, 32):
                p_hat, v_hat = kriging_predict_batch(
                    coords, vals, coords, "ok", mname,
                    fit["nugget"], fit["partial_sill"], fit["range_km"],
                    k_max=kv, exclude_self=True,
                )
                m = eval_cv_metrics(vals, p_hat, v_hat)
                ok_sens_models.append({"model": mname, "label": fit["label"], "k_max": kv, "nugget_mult": 1.0, "range_mult": 1.0, **m})
                if m["rmse"] < best_ok["rmse"]:
                    best_ok = {"rmse": m["rmse"], "k": kv, "model": mname}

        ok_sens_nugget_range = []
        bf_ok = model_fits_raw[best_ok["model"]]
        for n_mult in (0.5, 1.0, 1.5):
            for r_mult in (0.75, 1.0, 1.25):
                c0_t = bf_ok["nugget"] * n_mult
                c1_t = max(bf_ok["total_sill"] - c0_t, 0.05 * sample_var)
                a_t = bf_ok["range_km"] * r_mult
                p_hat, v_hat = kriging_predict_batch(
                    coords, vals, coords, "ok", best_ok["model"],
                    c0_t, c1_t, a_t, k_max=best_ok["k"], exclude_self=True,
                )
                m = eval_cv_metrics(vals, p_hat, v_hat)
                ok_sens_nugget_range.append({
                    "model": best_ok["model"], "k_max": best_ok["k"],
                    "nugget_mult": n_mult, "range_mult": r_mult,
                    "nugget_used": round(c0_t, 4), "range_used": round(a_t, 2), **m,
                })

        # UK sensitivity: 3 drifts × 5 residual models × k_max (track winning (model, k) tuple cleanly!)
        uk_sens = []
        best_uk: dict[str, dict[str, Any]] = {}
        for dkey in ("linear", "quad", "phys"):
            F = drifts_train[dkey]
            beta_g = np.linalg.lstsq(F, vals, rcond=None)[0]
            best_m = vario_resids_all[dkey]["best_model"]
            best_uk[dkey] = {"rmse": 1e12, "k": 16, "model": best_m}
            for mname, fit_r in vario_resids_all[dkey]["models"].items():
                for kv in (8, 12, 16, 24, 32):
                    if mname != best_m and kv != 16:
                        continue  # Sweep all 5 models at k=16, and all k_max on best residual model
                    p_hat, v_hat = kriging_predict_batch(
                        coords, vals, coords, "uk", mname,
                        fit_r["nugget"], fit_r["partial_sill"], fit_r["range_km"],
                        k_max=kv, train_drift=F, query_drift=F, exclude_self=True,
                        drift_spec=dkey, beta_global=beta_g,
                    )
                    m = eval_cv_metrics(vals, p_hat, v_hat)
                    uk_sens.append({"drift": dkey, "model": mname, "k_max": kv, **m})
                    if m["rmse"] < best_uk[dkey]["rmse"]:
                        best_uk[dkey] = {"rmse": m["rmse"], "k": kv, "model": mname}

        # Predict target continuous surfaces + uncertainty grids for SK, OK, UK_linear, UK_quad, UK_phys
        krig_grids: dict[str, Any] = {}
        sk_f = model_fits_raw[best_sk["model"]]
        sk_p, sk_v = kriging_predict_batch(
            coords, vals, grid_xy, "sk", best_sk["model"],
            sk_f["nugget"], sk_f["partial_sill"], sk_f["range_km"],
            k_max=best_sk["k"], sk_mean=best_sk["mu"], exclude_self=False,
        )
        krig_grids["SK"] = {
            "pred": grid_payload("sk_pred", "Kriging Simple · Predicción P_max", "mm/h", sk_p, grid_mask_w),
            "std": grid_payload("sk_std", "Kriging Simple · Incertidumbre σ_K", "mm/h", np.sqrt(sk_v), grid_mask_w),
            "params": {"model": best_sk["model"], "k_max": best_sk["k"], "mu": round(best_sk["mu"], 3)},
        }

        ok_f = model_fits_raw[best_ok["model"]]
        ok_p, ok_v = kriging_predict_batch(
            coords, vals, grid_xy, "ok", best_ok["model"],
            ok_f["nugget"], ok_f["partial_sill"], ok_f["range_km"],
            k_max=best_ok["k"], exclude_self=False,
        )
        krig_grids["OK"] = {
            "pred": grid_payload("ok_pred", "Kriging Ordinario · Predicción P_max", "mm/h", ok_p, grid_mask_w),
            "std": grid_payload("ok_std", "Kriging Ordinario · Incertidumbre σ_K", "mm/h", np.sqrt(ok_v), grid_mask_w),
            "params": {"model": best_ok["model"], "k_max": best_ok["k"]},
        }

        vario_resids_cv: dict[str, dict[str, Any]] = {}
        for dkey, mkey, lbl in [
            ("linear", "UK_linear", "Kriging Universal (Deriva Lineal)"),
            ("quad", "UK_quad", "Kriging Universal (Deriva Cuadrática)"),
            ("phys", "UK_phys", "Kriging Universal (Deriva Fisiográfica)"),
        ]:
            win_uk = best_uk[dkey]
            vr = vario_resids_all[dkey]["models"][win_uk["model"]]
            vario_resids_cv[dkey] = vr
            beta_g = np.linalg.lstsq(drifts_train[dkey], vals, rcond=None)[0]
            uk_p, uk_v = kriging_predict_batch(
                coords, vals, grid_xy, "uk", vr["model"],
                vr["nugget"], vr["partial_sill"], vr["range_km"],
                k_max=win_uk["k"], train_drift=drifts_train[dkey], query_drift=drifts_grid[dkey], exclude_self=False,
                drift_spec=dkey, beta_global=beta_g,
            )
            krig_grids[mkey] = {
                "pred": grid_payload(f"{mkey.lower()}_pred", f"{lbl} · Predicción P_max", "mm/h", uk_p, grid_mask_w),
                "std": grid_payload(f"{mkey.lower()}_std", f"{lbl} · Incertidumbre σ_K", "mm/h", np.sqrt(uk_v), grid_mask_w),
                "params": {"model": vr["model"], "k_max": win_uk["k"], "drift_r2": drift_summaries[dkey]["r2_trend"]},
            }

        # Precompute clean in-fold variogram fits (NO data leakage!) for kfold10 and spatial_block5
        fold_varios_map: dict[str, dict[int, dict[str, Any]]] = {}
        for prot_k, f_vec in [("kfold10", folds_10), ("spatial_block5", folds_blk5)]:
            f_dict: dict[int, dict[str, Any]] = {}
            for f_id in np.unique(f_vec):
                f_int = int(f_id)
                tr_idx = np.flatnonzero(f_vec != f_int)
                d_tr = dist_mat[np.ix_(tr_idx, tr_idx)]
                tv = vals[tr_idx]
                s_tr = float(np.var(tv, ddof=1))
                vb_raw_f = compute_binned_variogram(d_tr, tv, n_lags=20, maxlag_km=200.0, estimator="matheron")
                f_lags = np.array(vb_raw_f["lag_centers_km"], dtype=float)
                f_gam = np.array(vb_raw_f["semivariance"], dtype=float)
                f_cnt = np.array(vb_raw_f["pair_counts"], dtype=float)
                fit_ok_f = fit_variogram_model(f_lags, f_gam, f_cnt, best_ok["model"], s_tr, maxlag_km=200.0)
                fit_sk_f = fit_ok_f if best_sk["model"] == best_ok["model"] else fit_variogram_model(f_lags, f_gam, f_cnt, best_sk["model"], s_tr, maxlag_km=200.0)
                entry: dict[str, Any] = {"OK": fit_ok_f, "SK": fit_sk_f}
                for dkey, mkey in [("linear", "UK_linear"), ("quad", "UK_quad"), ("phys", "UK_phys")]:
                    F_tr = drifts_train[dkey][tr_idx]
                    bg_f = np.linalg.lstsq(F_tr, tv, rcond=None)[0]
                    res_f = tv - (F_tr @ bg_f)
                    rv_f = float(np.var(res_f, ddof=1))
                    vb_rf = compute_binned_variogram(d_tr, res_f, n_lags=20, maxlag_km=200.0, estimator="matheron")
                    entry[mkey] = fit_variogram_model(
                        np.array(vb_rf["lag_centers_km"], dtype=float),
                        np.array(vb_rf["semivariance"], dtype=float),
                        np.array(vb_rf["pair_counts"], dtype=float),
                        best_uk[dkey]["model"],
                        rv_f,
                        maxlag_km=200.0,
                    )
                f_dict[f_int] = entry
            fold_varios_map[prot_k] = f_dict

        # Complete Cross-Validation Tournament ("apagando valores conocidos de max_pp")
        methods_list = ["NN", "Delaunay", "IDW", "SK", "OK", "UK_linear", "UK_quad", "UK_phys"]
        cv_tables: dict[str, list[dict[str, Any]]] = {}
        cv_raw_arrays: dict[str, dict[str, tuple[np.ndarray, np.ndarray | None]]] = {}
        best_ok_fit_map = {"raw": ok_f, "sk": sk_f}

        for prot_key, f_vec in [("loocv", np.arange(n_pix)), ("kfold10", folds_10), ("spatial_block5", folds_blk5)]:
            rows_p = []
            cv_raw_arrays[prot_key] = {}
            f_var_arg = fold_varios_map.get(prot_key)
            for meth in methods_list:
                if meth == "SK":
                    k_use = best_sk["k"]
                elif meth == "OK":
                    k_use = best_ok["k"]
                elif meth.startswith("UK_"):
                    k_use = best_uk[meth.replace("UK_", "")]["k"]
                else:
                    k_use = best_idw["k"]
                f_use = best_ok_fit_map["sk"] if meth == "SK" else best_ok_fit_map["raw"]
                pr_v, kv_v = run_cv_holdout(
                    prot_key, f_vec, coords, vals, meth, f_use, vario_resids_cv, drifts_train,
                    k_ok=k_use, idw_p=best_idw["p"], idw_k=best_idw["k"],
                    sk_mu_kind=best_sk["mu_kind"], fold_varios=f_var_arg,
                )
                cv_raw_arrays[prot_key][meth] = (pr_v, kv_v)
                mets = eval_cv_metrics(vals, pr_v, kv_v)
                rows_p.append({"method": meth, **mets})
            cv_tables[prot_key] = rows_p

        # Compact 19-col per-pixel CV & holdout points across ALL 3 protocols for OK & UK_phys
        def _z(obs_v: np.ndarray, p_v: np.ndarray, v_v: np.ndarray | None) -> np.ndarray:
            assert v_v is not None
            return (obs_v - p_v) / np.sqrt(np.maximum(v_v, 1e-6))

        p_ok_lo, v_ok_lo = cv_raw_arrays["loocv"]["OK"]
        p_ukp_lo, v_ukp_lo = cv_raw_arrays["loocv"]["UK_phys"]
        p_ok_k10, v_ok_k10 = cv_raw_arrays["kfold10"]["OK"]
        p_ukp_k10, v_ukp_k10 = cv_raw_arrays["kfold10"]["UK_phys"]
        p_ok_b5, v_ok_b5 = cv_raw_arrays["spatial_block5"]["OK"]
        p_ukp_b5, v_ukp_b5 = cv_raw_arrays["spatial_block5"]["UK_phys"]

        z_ok_lo = _z(vals, p_ok_lo, v_ok_lo)
        z_ukp_lo = _z(vals, p_ukp_lo, v_ukp_lo)
        z_ok_k10 = _z(vals, p_ok_k10, v_ok_k10)
        z_ukp_k10 = _z(vals, p_ukp_k10, v_ukp_k10)
        z_ok_b5 = _z(vals, p_ok_b5, v_ok_b5)
        z_ukp_b5 = _z(vals, p_ukp_b5, v_ukp_b5)

        cv_points = [
            [
                round(float(coords[i, 0]), 2),
                round(float(coords[i, 1]), 2),
                round(float(vals[i]), 3),
                int(clim.loc[i, "n_events"]),
                int(clim.loc[i, "n_tied_events"]),
                round(float(p_ok_lo[i]), 3),
                round(float(z_ok_lo[i]), 3),
                round(float(p_ukp_lo[i]), 3),
                round(float(z_ukp_lo[i]), 3),
                round(float(p_ok_k10[i]), 3),
                round(float(z_ok_k10[i]), 3),
                round(float(p_ukp_k10[i]), 3),
                round(float(z_ukp_k10[i]), 3),
                round(float(p_ok_b5[i]), 3),
                round(float(z_ok_b5[i]), 3),
                round(float(p_ukp_b5[i]), 3),
                round(float(z_ukp_b5[i]), 3),
                int(folds_10[i]),
                int(folds_blk5[i]),
            ]
            for i in range(n_pix)
        ]

        # Best overall method in LOOCV & Spatial-Block
        best_lo_row = min(cv_tables["loocv"], key=lambda r: r["rmse"])
        best_b5_row = min(cv_tables["spatial_block5"], key=lambda r: r["rmse"])
        ok_lo_row = next(r for r in cv_tables["loocv"] if r["method"] == "OK")
        idw_lo_row = next(r for r in cv_tables["loocv"] if r["method"] == "IDW")

        summary_row = {
            "dataset": pid,
            "n_pixels": n_pix,
            "coverage_pct": round(float(n_pix / float(imerg_possible_in_w) * 100.0), 1),
            "exploded_steps": int(len(ex)),
            "tied_steps": tied_steps,
            "zero_steps": zero_steps,
            "median_active_years": round(float(clim["n_years"].median()), 1),
            "mean_mmh": round(float(np.mean(vals)), 3),
            "median_mmh": round(float(np.median(vals)), 3),
            "sd_mmh": round(float(sd_val), 3),
            "max_mmh": round(float(np.max(vals)), 3),
            "best_vario_model": best_raw_model,
            "best_ok_cv_model": best_ok["model"],
            "nugget": best_raw_fit["nugget"],
            "sill": best_raw_fit["total_sill"],
            "range_km": best_raw_fit["range_km"],
            "nugget_ratio": best_raw_fit["nugget_ratio"],
            "anisotropy_ratio": anisotropy["anisotropy_ratio"],
            "idw_best_p": best_idw["p"],
            "idw_best_k": best_idw["k"],
            "rmse_idw": idw_lo_row["rmse"],
            "rmse_ok": ok_lo_row["rmse"],
            "r2_ok": ok_lo_row["r2_cv"],
            "msdr_ok": ok_lo_row["msdr"],
            "best_loocv_method": best_lo_row["method"],
            "best_loocv_rmse": best_lo_row["rmse"],
            "best_block5_method": best_b5_row["method"],
            "best_block5_rmse": best_b5_row["rmse"],
        }
        all_datasets_summary.append(summary_row)

        patterns_out[pid] = {
            "summary": summary_row,
            "monthly_regional_a10": monthly_a10,
            "deterministic": {
                "grids": {
                    "NN": grid_payload("det_nn", "Vecino más cercano / Thiessen (Voronoi)", "mm/h", nn_grid_vals, grid_mask_w),
                    "Delaunay": grid_payload("det_del", "Triangulación de Delaunay (lineal A2.2)", "mm/h", del_grid_vals, grid_mask_w),
                    "IDW_opt": grid_payload("det_idw_opt", f"IDW óptimo (p={best_idw['p']}, k={best_idw['k']})", "mm/h", idw_opt_vals, grid_mask_w),
                    "IDW_p1": grid_payload("det_idw_p1", "IDW suave (p=1.0, k=12)", "mm/h", idw_p1_vals, grid_mask_w),
                    "IDW_p2": grid_payload("det_idw_p2", "IDW estándar (p=2.0, k=12)", "mm/h", idw_p2_vals, grid_mask_w),
                    "IDW_p4": grid_payload("det_idw_p4", "IDW local agudo (p=4.0, k=12)", "mm/h", idw_p4_vals, grid_mask_w),
                },
                "idw_sensitivity": idw_sens,
                "best_idw": best_idw,
                **tess_edges,
            },
            "variography": {
                "sample_variance": round(sample_var, 4),
                "base_experimental": vario_base,
                "cloud_points": cloud_pts,
                "best_raw_model": best_raw_model,
                "models_raw": model_fits_raw,
                "estimator_sensitivity": est_sens,
                "lag_sensitivity": lag_sens,
                "cutoff_sensitivity": cutoff_sens,
                "anisotropy": anisotropy,
                "drift_summaries": drift_summaries,
                "residual_variograms": vario_resids_all,
            },
            "kriging": {
                "grids": krig_grids,
                "sk_sensitivity": sk_sens,
                "ok_sensitivity_models": ok_sens_models,
                "ok_sensitivity_nugget_range": ok_sens_nugget_range,
                "uk_sensitivity": uk_sens,
                "cv_tournament": cv_tables,
                "cv_points": cv_points,
                "cv_columns": [
                    "x_km", "y_km", "obs", "n_events", "n_tied",
                    "pred_ok_lo", "z_ok_lo", "pred_ukp_lo", "z_ukp_lo",
                    "pred_ok_k10", "z_ok_k10", "pred_ukp_k10", "z_ukp_k10",
                    "pred_ok_b5", "z_ok_b5", "pred_ukp_b5", "z_ukp_b5",
                    "fold10", "block5",
                ],
            },
        }
        print(f"  {pid}: n_pix={n_pix}, zero_excl={zero_steps}, vario={best_raw_model}(a={best_raw_fit['range_km']}km, C0/(C0+C1)={best_raw_fit['nugget_ratio']}), anis={anisotropy['anisotropy_ratio']}, best_LOOCV={best_lo_row['method']}(RMSE={best_lo_row['rmse']}), time={time.perf_counter()-t_p:.1f}s")

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "target_unit": "mm/h",
        "grid_meta": {
            "nx": GRID_NX,
            "ny": GRID_NY,
            "dx_km": round(dx, 2),
            "dy_km": round(dy, 2),
            "n_grid_in_w": int(np.sum(grid_mask_w)),
            "bounds_km": [round(float(b), 3) for b in TARGET_BOUNDS_KM],
            "imerg_possible_pixels_in_w": imerg_possible_in_w,
        },
        "all_datasets_summary": all_datasets_summary,
        "patterns": patterns_out,
    }
    assert_all_finite(payload)

    SURFACE_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SURFACE_DIR / "surface_kriging.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out_path.relative_to(REPO_ROOT)} ({out_path.stat().st_size / (1024*1024):.2f} MB) in {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
