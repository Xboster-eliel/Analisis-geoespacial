"""Build all parametric datasets (P1, P2, P3, P4, P5, P6_1, P6_2),
KDE Diggle + Nadaraya-Watson layers, and updated mentor extensions.

Runs strictly under dashboard/ without modifying Part 1 inputs or outputs.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import geopandas as gpd
import libpysal
import numpy as np
import pandas as pd
import statsmodels.api as sm
from pyproj import Transformer
from pointpats import distance_statistics
from scipy.cluster.hierarchy import cophenet, dendrogram, fcluster, linkage
from scipy.ndimage import gaussian_filter
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.distance import cdist, pdist
from scipy.special import gammaln
from scipy.stats import chi2 as chi2_dist, pearsonr, spearmanr
from shapely import contains_xy, distance as shapely_distance, ops as shapely_ops, points as shapely_points
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.prepared import prep
from sklearn.cluster import AgglomerativeClustering, DBSCAN, HDBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_samples, silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "dashboard" / "data"
MENTOR_DIR = DATA_DIR / "mentor"
PARAM_DIR = DATA_DIR / "parametric"
SEED = 42

DATASET_IDS = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]


def _clean(v: float, digits: int = 4) -> float:
    f = float(v)
    if not math.isfinite(f):
        raise ValueError(f"Non-finite value encountered: {v}")
    return round(f, digits)


def _sig(v: float, sig: int = 5) -> float:
    f = float(v)
    if not math.isfinite(f):
        raise ValueError(f"Non-finite value encountered: {v}")
    if f == 0.0:
        return 0.0
    return float(f"{f:.{sig}g}")


def _scale_geom_to_km(geom: Any) -> Any:
    return shapely_ops.transform(lambda x, y, z=None: (x / 1000.0, y / 1000.0), geom)


def _geom_to_rings_km(geom: Any, digits: int = 2) -> list[list[list[float]]]:
    if geom is None or geom.is_empty:
        return []
    gtype = geom.geom_type
    if gtype == "Polygon":
        coords = [[round(float(x), digits), round(float(y), digits)] for x, y in geom.exterior.coords]
        return [coords] if len(coords) >= 3 else []
    if gtype in ("MultiPolygon", "GeometryCollection"):
        out: list[list[list[float]]] = []
        for g in geom.geoms:
            out.extend(_geom_to_rings_km(g, digits=digits))
        return out
    return []


def _save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"Wrote {path.relative_to(REPO_ROOT)} ({path.stat().st_size} bytes)")


def _five_num(arr: np.ndarray) -> dict[str, float]:
    clean = arr[np.isfinite(arr)]
    if len(clean) == 0:
        return {"min": 0.0, "q25": 0.0, "median": 0.0, "q75": 0.0, "max": 0.0, "mean": 0.0}
    q25, med, q75 = np.percentile(clean, [25, 50, 75])
    return {
        "min": _clean(float(np.min(clean)), 3),
        "q25": _clean(float(q25), 3),
        "median": _clean(float(med), 3),
        "q75": _clean(float(q75), 3),
        "max": _clean(float(np.max(clean)), 3),
        "mean": _clean(float(np.mean(clean)), 3),
    }


def _subsample_df(df: pd.DataFrame, max_n: int, seed_offset: int = 0) -> pd.DataFrame:
    if len(df) <= max_n:
        return df.reset_index(drop=True)
    rng = np.random.default_rng(SEED + seed_offset)
    idx = np.sort(rng.choice(len(df), size=max_n, replace=False))
    return df.iloc[idx].reset_index(drop=True)


def _uniform_points_in_geom(geom: Any, n: int, rng: np.random.Generator) -> np.ndarray:
    minx, miny, maxx, maxy = geom.bounds
    pts: list[np.ndarray] = []
    collected = 0
    while collected < n:
        batch = max((n - collected) * 3, 1024)
        xs = rng.uniform(minx, maxx, size=batch)
        ys = rng.uniform(miny, maxy, size=batch)
        mask = contains_xy(geom, xs, ys)
        if np.any(mask):
            pts.append(np.column_stack([xs[mask], ys[mask]]))
            collected += int(np.sum(mask))
    return np.vstack(pts)[:n]


def _minimum_bounding_circle(coords: np.ndarray) -> Polygon:
    from shapely import minimum_bounding_circle
    return minimum_bounding_circle(MultiPoint(coords))


def load_parametric_datasets() -> tuple[
    dict[str, pd.DataFrame],
    list[dict[str, Any]],
    pd.DataFrame,
    Any,
    gpd.GeoDataFrame,
    gpd.GeoDataFrame,
    gpd.GeoDataFrame,
]:
    p1 = pd.read_parquet(REPO_ROOT / "data/processed/p1_initiation.parquet").copy()
    p2 = pd.read_parquet(REPO_ROOT / "data/processed/p2_dissipation.parquet").copy()
    p4_occ = pd.read_parquet(REPO_ROOT / "data/processed/p4_occupation.parquet").copy()
    p3_maxpp = pd.read_parquet(REPO_ROOT / "data/processed/p3_max_attr.parquet").copy()
    exposure = pd.read_parquet(REPO_ROOT / "data/processed/exposure_summary.parquet").copy()

    # P5: step of max area_tb per track (tie-break earliest time_utc, lowest polygon_id)
    p5_area = (
        p4_occ.sort_values(["track_id", "area_tb", "time_utc", "polygon_id"], ascending=[True, False, True, True])
        .drop_duplicates(subset=["track_id"], keep="first")
        .reset_index(drop=True)
    )

    # Sort complete Lagrangian trajectories and compute normalized life-cycle progress p_{j,i} in [0, 1]
    p4_sorted = p4_occ.sort_values(["track_id", "time_utc", "polygon_id"]).reset_index(drop=True)
    p4_sorted["duration_cumulative_h"] = p4_sorted.groupby("track_id").cumcount() + 1
    t_sec = p4_sorted["time_utc"].astype("int64") // 10**9
    t1 = p4_sorted.groupby("track_id")["time_utc"].transform("min").astype("int64") // 10**9
    tn = p4_sorted.groupby("track_id")["time_utc"].transform("max").astype("int64") // 10**9
    denom = tn - t1
    p4_sorted["p_norm"] = np.where(denom > 0, (t_sec - t1) / denom, 0.0)
    p4_sorted["lifecycle_phase"] = np.where(
        p4_sorted["p_norm"] < 1.0 / 3.0,
        "initial",
        np.where(p4_sorted["p_norm"] < 2.0 / 3.0, "mature", "final"),
    )

    # P6_1: Normalized life-cycle mature phase (1/3 <= p < 2/3; 32,720 hourly steps, 11,531 tracks)
    p6_1 = p4_sorted[
        (p4_sorted["p_norm"] >= 1.0 / 3.0) & (p4_sorted["p_norm"] < 2.0 / 3.0)
    ].reset_index(drop=True)

    # P6_2: Reconstructed cumulative duration (step 1 + 1 each time step per unique track_id),
    # filtered to long-duration tracks (total_duration >= P90 = 15 h -> 1,212 tracks, 21,561 steps)
    p1["duration_cumulative_h"] = 1
    p2["duration_cumulative_h"] = p2["total_duration"].astype(int)
    p4_sorted_lookup = p4_sorted[["track_id", "polygon_id", "duration_cumulative_h", "p_norm", "lifecycle_phase"]]
    p1 = p1.merge(p4_sorted_lookup[["track_id", "polygon_id", "p_norm", "lifecycle_phase"]], on=["track_id", "polygon_id"], how="left")
    p2 = p2.merge(p4_sorted_lookup[["track_id", "polygon_id", "p_norm", "lifecycle_phase"]], on=["track_id", "polygon_id"], how="left")
    p3_maxpp = p3_maxpp.merge(p4_sorted_lookup, on=["track_id", "polygon_id"], how="left")
    p3_maxpp["duration_cumulative_h"] = p3_maxpp["duration_cumulative_h"].fillna(1).astype(int)
    p5_area = p5_area.merge(p4_sorted_lookup, on=["track_id", "polygon_id"], how="left")
    p5_area["duration_cumulative_h"] = p5_area["duration_cumulative_h"].fillna(1).astype(int)
    p6_2 = p4_sorted[p4_sorted["total_duration"] >= 15].reset_index(drop=True)

    # Enforce unified duration column for parametric functions
    for name, df in [("P1", p1), ("P2", p2), ("P3", p4_sorted), ("P4", p3_maxpp), ("P5", p5_area), ("P6_1", p6_1)]:
        df["duration_h_active"] = df["total_duration"].astype(float)
    p6_2["duration_h_active"] = p6_2["duration_cumulative_h"].astype(float)

    datasets = {
        "P1": p1,
        "P2": p2,
        "P3": p4_sorted,
        "P4": p3_maxpp,
        "P5": p5_area,
        "P6_1": p6_1,
        "P6_2": p6_2,
    }

    catalog = [
        {
            "id": "P1",
            "short_label": "P1 · Iniciación",
            "label": "P1 · Iniciación convectiva",
            "n_points": int(len(p1)),
            "n_tracks": int(p1["track_id"].nunique()),
            "is_lagrangian": False,
            "primary_mark": "max_pp",
            "primary_mark_label": "Precipitación máxima (max_pp)",
            "primary_mark_unit": "mm/h",
            "description": "Primer paso horario observado por trayectoria (n = 11.531 realizaciones independientes).",
        },
        {
            "id": "P2",
            "short_label": "P2 · Disipación",
            "label": "P2 · Disipación convectiva",
            "n_points": int(len(p2)),
            "n_tracks": int(p2["track_id"].nunique()),
            "is_lagrangian": False,
            "primary_mark": "max_pp",
            "primary_mark_label": "Precipitación máxima (max_pp)",
            "primary_mark_unit": "mm/h",
            "description": "Último paso horario observado por trayectoria (n = 11.531 realizaciones independientes).",
        },
        {
            "id": "P3",
            "short_label": "P3 · Ocupación (trayectoria)",
            "label": "P3 · Ocupación horaria completa",
            "n_points": int(len(p4_sorted)),
            "n_tracks": int(p4_sorted["track_id"].nunique()),
            "is_lagrangian": True,
            "primary_mark": "max_pp",
            "primary_mark_label": "Precipitación máxima (max_pp)",
            "primary_mark_unit": "mm/h",
            "description": "Serie lagrangiana completa de pasos horarios por trayectoria (N = 108.484).",
        },
        {
            "id": "P4",
            "short_label": "P4 · Máximo max_pp",
            "label": "P4 · Paso de máxima precipitación (max_pp)",
            "n_points": int(len(p3_maxpp)),
            "n_tracks": int(p3_maxpp["track_id"].nunique()),
            "is_lagrangian": False,
            "primary_mark": "max_pp",
            "primary_mark_label": "Precipitación máxima (max_pp)",
            "primary_mark_unit": "mm/h",
            "description": "Instante horario de máximo max_pp por trayectoria (n = 11.531; pico convectivo).",
        },
        {
            "id": "P5",
            "short_label": "P5 · Máximo area_tb",
            "label": "P5 · Paso de máxima extensión nubosa (area_tb)",
            "n_points": int(len(p5_area)),
            "n_tracks": int(p5_area["track_id"].nunique()),
            "is_lagrangian": False,
            "primary_mark": "area_tb",
            "primary_mark_label": "Área del tope frío (area_tb)",
            "primary_mark_unit": "km²",
            "description": "Instante horario de máxima área fría por trayectoria (n = 11.531; difiere de P4 en 80,8 % de las trayectorias).",
        },
        {
            "id": "P6_1",
            "short_label": "P6.1 · Fase madura norm.",
            "label": "P6.1 · Fase madura del ciclo de vida normalizado (1/3 ≤ p < 2/3)",
            "n_points": int(len(p6_1)),
            "n_tracks": int(p6_1["track_id"].nunique()),
            "is_lagrangian": True,
            "primary_mark": "max_pp",
            "primary_mark_label": "Precipitación máxima (max_pp)",
            "primary_mark_unit": "mm/h",
            "description": "Pasos horarios en fase madura del ciclo de vida normalizado 1/3 ≤ p < 2/3 (n = 32.720 pasos; 11.531 trayectorias).",
        },
        {
            "id": "P6_2",
            "short_label": "P6.2 · Duración acumulada",
            "label": "P6.2 · Larga duración reconstruida (t_acum >= 1 h; D >= P90)",
            "n_points": int(len(p6_2)),
            "n_tracks": int(p6_2["track_id"].nunique()),
            "is_lagrangian": True,
            "primary_mark": "duration_cumulative_h",
            "primary_mark_label": "Edad convectiva acumulada (t + 1 h)",
            "primary_mark_unit": "h",
            "description": "Trayectorias de larga duración (>= 15 h; 1.212 sistemas, 21.561 pasos) con contador horario acumulado paso a paso desde 1 h.",
        },
    ]

    win_gdf = gpd.read_file(REPO_ROOT / "data/processed/window_w.gpkg", layer="window_w")
    win_km = _scale_geom_to_km(win_gdf.geometry.iloc[0])
    basemap_path = REPO_ROOT / "data/processed/basemap_nwsa.gpkg"
    countries_gdf = gpd.read_file(basemap_path, layer="countries")
    coast_gdf = gpd.read_file(basemap_path, layer="coastline")
    admin_gdf = gpd.read_file(basemap_path, layer="admin1_lines")

    return datasets, catalog, exposure, win_km, countries_gdf, coast_gdf, admin_gdf


def compute_kde_all(datasets: dict[str, pd.DataFrame], win_km: Any) -> dict[str, list[dict[str, Any]]]:
    kde_path = DATA_DIR / "kde_grids.json"
    existing = json.loads(kde_path.read_text(encoding="utf-8")) if kde_path.exists() else {"layers": {}}
    # Preserve legacy baseline alias keys if any Rust test references them, and write pure multi-h Diggle KDE layers
    layers = {
        k: v
        for k, v in existing.get("layers", {}).items()
        if not any(k.startswith(f"{ds}_") for ds in DATASET_IDS)
    }

    bounds = [4478.0, 1985.0, 4978.0, 2610.0]
    nx, ny = 100, 125
    dx = (bounds[2] - bounds[0]) / nx  # 5 km
    dy = (bounds[3] - bounds[1]) / ny  # 5 km
    cell_area = dx * dy

    xs = bounds[0] + (np.arange(nx) + 0.5) * dx
    ys = bounds[3] - (np.arange(ny) + 0.5) * dy
    XX, YY = np.meshgrid(xs, ys)
    mask_w = contains_xy(win_km, XX, YY)

    x_edges = np.linspace(bounds[0], bounds[2], nx + 1)
    y_edges_asc = np.linspace(bounds[1], bounds[3], ny + 1)

    bandwidths_km = [15.0, 25.0, 40.0, 60.0]
    kde_summaries: dict[str, list[dict[str, Any]]] = {ds: [] for ds in datasets}

    for h_km in bandwidths_km:
        sigma = h_km / dx
        e_w = gaussian_filter(mask_w.astype(float), sigma=sigma, mode="constant", cval=0.0)
        e_w_safe = np.where((mask_w) & (e_w > 0.05), e_w, np.nan)
        h_int = int(round(h_km))

        for ds_id, df in datasets.items():
            x = df["x_km"].to_numpy(float)
            y = df["y_km"].to_numpy(float)
            cnt_asc, _, _ = np.histogram2d(y, x, bins=[y_edges_asc, x_edges])
            cnt_top = cnt_asc[::-1, :]
            kde_raw = gaussian_filter(cnt_top, sigma=sigma, mode="constant", cval=0.0) / cell_area
            kde_diggle = np.where(mask_w, kde_raw / e_w_safe, np.nan)

            valid = kde_diggle[np.isfinite(kde_diggle)]
            min_v = float(np.min(valid)) if len(valid) else 0.0
            max_v = float(np.max(valid)) if len(valid) else 0.0
            mean_v = float(np.mean(valid)) if len(valid) else 0.0
            integ = float(np.sum(valid) * cell_area)
            layer_id = f"{ds_id}_kde_diggle_h{h_int}"

            layers[layer_id] = {
                "layer_id": layer_id,
                "label": f"{ds_id} · KDE Diggle (h = {h_int} km)",
                "units": "eventos/km²",
                "crs": "EPSG:9377",
                "nx": nx,
                "ny": ny,
                "row_order": "top_to_bottom",
                "bounds_km": bounds,
                "min_val": _sig(min_v, 5),
                "max_val": _sig(max_v, 5),
                "mean_val": _sig(mean_v, 5),
                "values": [_sig(float(v), 5) if np.isfinite(v) else None for v in kde_diggle.ravel()],
            }
            kde_summaries[ds_id].append({
                "layer_id": layer_id,
                "estimator": f"KDE Diggle (h = {h_int} km)",
                "bandwidth_km": h_km,
                "n_points": int(len(df)),
                "grid_res_km": dx,
                "nx": nx,
                "ny": ny,
                "min_val": _sig(min_v, 5),
                "max_val": _sig(max_v, 5),
                "mean_val": _sig(mean_v, 5),
                "integral_over_W": _clean(integ, 1),
                "pattern": ds_id,
                "mark_col": "intensidad",
                "units": "eventos/km²",
            })

    # Nadaraya-Watson conditional mark surfaces at h = 25 km for all 7 parametric datasets
    nw_sigma = 25.0 / dx
    nw_marks = [
        ("nw_max_pp_h25", "max_pp", "max_pp", "mm/h", "Nadaraya–Watson max_pp (h = 25 km)"),
        ("nw_area_tb_h25", "area_tb", "area_tb", "km²", "Nadaraya–Watson area_tb (h = 25 km)"),
        ("nw_duration_h25", "duration_h_active", "duracion", "h", "Nadaraya–Watson duración (h = 25 km)"),
    ]
    for ds_id, df in datasets.items():
        x = df["x_km"].to_numpy(float)
        y = df["y_km"].to_numpy(float)
        cnt_asc, _, _ = np.histogram2d(y, x, bins=[y_edges_asc, x_edges])
        cnt_top = cnt_asc[::-1, :]
        denom_smooth = gaussian_filter(cnt_top, sigma=nw_sigma, mode="constant", cval=0.0)
        support_mask = mask_w & (denom_smooth > 1e-4)

        for suffix, col_name, mark_key, unit_label, est_label in nw_marks:
            w_vals = np.nan_to_num(df[col_name].to_numpy(float), nan=0.0, posinf=0.0, neginf=0.0)
            w_asc, _, _ = np.histogram2d(y, x, bins=[y_edges_asc, x_edges], weights=w_vals)
            w_top = w_asc[::-1, :]
            num_smooth = gaussian_filter(w_top, sigma=nw_sigma, mode="constant", cval=0.0)
            nw_surf = np.where(support_mask, num_smooth / np.where(support_mask, denom_smooth, 1.0), np.nan)

            valid_nw = nw_surf[np.isfinite(nw_surf)]
            min_v = float(np.min(valid_nw)) if len(valid_nw) else 0.0
            max_v = float(np.max(valid_nw)) if len(valid_nw) else 0.0
            mean_v = float(np.mean(valid_nw)) if len(valid_nw) else 0.0
            layer_id = f"{ds_id}_{suffix}"
            disp_est = (
                "Nadaraya–Watson duración acumulada (h = 25 km)"
                if suffix == "nw_duration_h25" and ds_id == "P6_2"
                else est_label
            )

            layers[layer_id] = {
                "layer_id": layer_id,
                "label": f"{ds_id} · {disp_est}",
                "units": unit_label,
                "crs": "EPSG:9377",
                "nx": nx,
                "ny": ny,
                "row_order": "top_to_bottom",
                "bounds_km": bounds,
                "min_val": _sig(min_v, 5),
                "max_val": _sig(max_v, 5),
                "mean_val": _sig(mean_v, 5),
                "values": [_sig(float(v), 5) if np.isfinite(v) else None for v in nw_surf.ravel()],
            }
            kde_summaries[ds_id].append({
                "layer_id": layer_id,
                "estimator": disp_est,
                "bandwidth_km": 25.0,
                "n_points": int(len(df)),
                "grid_res_km": dx,
                "nx": nx,
                "ny": ny,
                "min_val": _sig(min_v, 5),
                "max_val": _sig(max_v, 5),
                "mean_val": _sig(mean_v, 5),
                "integral_over_W": 0.0,
                "pattern": ds_id,
                "mark_col": "duracion_acumulada" if suffix == "nw_duration_h25" and ds_id == "P6_2" else mark_key,
                "units": unit_label,
            })

    _save_json(kde_path, {"layers": layers})
    return kde_summaries


def _centrography_stats(coords: np.ndarray, weights: np.ndarray | None = None, compute_hull: bool = False) -> dict[str, Any]:
    n = len(coords)
    if n < 3:
        raise ValueError("Need >= 3 points for centrography")
    x = coords[:, 0]
    y = coords[:, 1]
    if weights is not None and np.sum(weights) > 0:
        w = np.maximum(weights, 0.0)
        mx = float(np.average(x, weights=w))
        my = float(np.average(y, weights=w))
        cov = np.cov(coords.T, aweights=w, ddof=0)
        rs = math.sqrt(float(np.average((x - mx) ** 2 + (y - my) ** 2, weights=w)))
    else:
        mx = float(np.mean(x))
        my = float(np.mean(y))
        cov = np.cov(coords.T, ddof=0)
        rs = math.sqrt(float(np.mean((x - mx) ** 2 + (y - my) ** 2)))

    vals, vecs = np.linalg.eigh(cov)
    order = np.argsort(vals)[::-1]
    vals = vals[order]
    vecs = vecs[:, order]
    major = math.sqrt(2.0 * max(float(vals[0]), 0.0))
    minor = math.sqrt(2.0 * max(float(vals[1]), 0.0))
    angle = (math.degrees(math.atan2(float(vecs[1, 0]), float(vecs[0, 0]))) + 360.0) % 180.0
    aniso = (1.0 - (minor / major)) if major > 0 else 0.0

    # Manhattan median via coordinate medians (exact spatial L1 coordinate median)
    med_x = float(np.median(x))
    med_y = float(np.median(y))

    hull_area = None
    mrr_area = None
    if compute_hull:
        mp = MultiPoint(coords)
        hull_area = _clean(float(mp.convex_hull.area), 1)
        mrr_area = _clean(float(mp.minimum_rotated_rectangle.area), 1)

    return {
        "n_points": int(n),
        "mean_x_km": _clean(mx, 2),
        "mean_y_km": _clean(my, 2),
        "median_x_km": _clean(med_x, 2),
        "median_y_km": _clean(med_y, 2),
        "std_distance_km": _clean(rs, 2),
        "sde_major_km": _clean(major, 2),
        "sde_minor_km": _clean(minor, 2),
        "sde_angle_deg": _clean(angle, 2),
        "anisotropy": _clean(aniso, 3),
        "hull_area_km2": hull_area,
        "mrr_area_km2": mrr_area,
    }


def _geom_polygon_list_to_shapely(cells: list[dict[str, Any]]) -> list[Any]:
    return [Polygon(c["rings"][0]) for c in cells]


def _build_square_grid_cells(win_km: Any, cell_km: float) -> list[dict[str, Any]]:
    xmin, ymin, xmax, ymax = win_km.bounds
    cells: list[dict[str, Any]] = []
    cid = 0
    x = xmin
    while x < xmax - 1e-6:
        y = ymin
        while y < ymax - 1e-6:
            inter = box(x, y, x + cell_km, y + cell_km).intersection(win_km)
            if not inter.is_empty and inter.area >= 50.0:
                if inter.geom_type in ("MultiPolygon", "GeometryCollection"):
                    inter = max(
                        [g for g in inter.geoms if g.geom_type == "Polygon"],
                        key=lambda g: g.area,
                    )
                rings = _geom_to_rings_km(inter.simplify(0.4, preserve_topology=True), digits=2)
                if rings:
                    cells.append({"cell_id": str(cid), "area_km2": _clean(float(inter.area), 2), "rings": rings, "_geom": inter})
                    cid += 1
            y += cell_km
        x += cell_km
    return cells


def _build_hex_grid_cells(win_km: Any, width_km: float) -> list[dict[str, Any]]:
    # Flat-top regular hexagons matching quadrats_p1.json hex_50km (width = d, R = d / sqrt(3))
    xmin, ymin, xmax, ymax = win_km.bounds
    r = width_km / math.sqrt(3.0)
    dx = 1.5 * r
    dy = width_km
    cells: list[dict[str, Any]] = []
    cid = 0
    col = 0
    cx = xmin + r * 0.5
    while cx - r < xmax + 1e-6:
        y_off = 0.5 * dy if (col % 2 == 1) else 0.0
        cy = ymin + y_off
        while cy - 0.5 * dy < ymax + 1e-6:
            pts = [
                (cx + r * math.cos(math.radians(60 * k)), cy + r * math.sin(math.radians(60 * k)))
                for k in range(6)
            ]
            hex_p = Polygon(pts)
            inter = hex_p.intersection(win_km)
            if not inter.is_empty and inter.area >= 50.0:
                if inter.geom_type in ("MultiPolygon", "GeometryCollection"):
                    inter = max(
                        [g for g in inter.geoms if g.geom_type == "Polygon"],
                        key=lambda g: g.area,
                    )
                rings = _geom_to_rings_km(inter.simplify(0.4, preserve_topology=True), digits=2)
                if rings:
                    cells.append({"cell_id": str(cid), "area_km2": _clean(float(inter.area), 2), "rings": rings, "_geom": inter})
                    cid += 1
            cy += dy
        cx += dx
        col += 1
    return cells


def _build_nx_ny_qstat_cells(win_km: Any, nx: int, ny: int) -> list[dict[str, Any]]:
    xmin, ymin, xmax, ymax = win_km.bounds
    dx = (xmax - xmin) / nx
    dy = (ymax - ymin) / ny
    cells: list[dict[str, Any]] = []
    cid = 0
    for row in range(ny):
        y1 = ymax - row * dy
        y0 = y1 - dy
        for col in range(nx):
            x0 = xmin + col * dx
            x1 = x0 + dx
            inter = box(x0, y0, x1, y1).intersection(win_km)
            if not inter.is_empty and inter.area >= 50.0:
                if inter.geom_type in ("MultiPolygon", "GeometryCollection"):
                    inter = max(
                        [g for g in inter.geoms if g.geom_type == "Polygon"],
                        key=lambda g: g.area,
                    )
                rings = _geom_to_rings_km(inter.simplify(0.4, preserve_topology=True), digits=2)
                if rings:
                    cells.append({"cell_id": f"r{row}c{col}", "area_km2": _clean(float(inter.area), 2), "rings": rings, "_geom": inter})
                    cid += 1
    return cells


def compute_parametric_first_order(
    datasets: dict[str, pd.DataFrame],
    kde_summaries: dict[str, list[dict[str, Any]]],
    win_km: Any,
) -> dict[str, Any]:
    quad_raw = json.loads((DATA_DIR / "quadrats_p1.json").read_text(encoding="utf-8"))
    sq50_cells = [{"cell_id": c["cell_id"], "area_km2": c["area_km2"], "rings": c["rings"], "_geom": Polygon(c["rings"][0])} for c in quad_raw["grids"]["square_50km"]]
    hx50_cells = [{"cell_id": c["cell_id"], "area_km2": c["area_km2"], "rings": c["rings"], "_geom": Polygon(c["rings"][0])} for c in quad_raw["grids"]["hex_50km"]]

    grid_specs: dict[str, tuple[str, float, list[dict[str, Any]]]] = {
        "qstat_2x2": ("Cuadrante QStatistic 2×2", 250.0, _build_nx_ny_qstat_cells(win_km, 2, 2)),
        "qstat_4x4": ("Cuadrante QStatistic 4×4", 125.0, _build_nx_ny_qstat_cells(win_km, 4, 4)),
        "qstat_6x6": ("Cuadrante QStatistic 6×6", 83.0, _build_nx_ny_qstat_cells(win_km, 6, 6)),
        "square_25km": ("Cuadrada 25 km", 25.0, _build_square_grid_cells(win_km, 25.0)),
        "square_50km": ("Cuadrada 50 km", 50.0, sq50_cells),
        "square_100km": ("Cuadrada 100 km", 100.0, _build_square_grid_cells(win_km, 100.0)),
        "hex_25km": ("Hexagonal 25 km", 25.0, _build_hex_grid_cells(win_km, 25.0)),
        "hex_50km": ("Hexagonal 50 km", 50.0, hx50_cells),
        "hex_75km": ("Hexagonal 75 km", 75.0, _build_hex_grid_cells(win_km, 75.0)),
    }
    grid_gdfs = {
        gk: (
            gpd.GeoDataFrame({"idx": np.arange(len(cells))}, geometry=[c["_geom"] for c in cells], crs="EPSG:9377"),
            np.array([c["area_km2"] for c in cells], dtype=float),
        )
        for gk, (_, _, cells) in grid_specs.items()
    }

    area_w = float(win_km.area)
    perim_w = float(win_km.length)

    centrography_all: list[dict[str, Any]] = []
    ds_payloads: dict[str, Any] = {}
    qstat_by_ds: dict[str, Any] = {}
    rng = np.random.default_rng(SEED + 10)

    def _assign_counts(coords: np.ndarray, grid_gdf: gpd.GeoDataFrame, areas: np.ndarray) -> np.ndarray:
        pts_gdf = gpd.GeoDataFrame(geometry=gpd.points_from_xy(coords[:, 0], coords[:, 1]), crs="EPSG:9377")
        joined = gpd.sjoin(pts_gdf, grid_gdf, how="left", predicate="within")
        counts = np.zeros(len(areas), dtype=int)
        vc = joined["idx"].dropna().astype(int).value_counts()
        for idx_k, cnt in vc.items():
            counts[int(idx_k)] = int(cnt)
        return counts

    def _quadrat_stats(ds_id: str, grid_key: str, label: str, cell_size_km: float, cells: list[dict[str, Any]], counts: np.ndarray, areas: np.ndarray) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        n_pts = int(np.sum(counts))
        lam = n_pts / max(float(np.sum(areas)), 1.0)
        exp = lam * areas
        valid_exp = exp > 0
        chi2_val = float(np.sum(((counts[valid_exp] - exp[valid_exp]) ** 2) / exp[valid_exp]))
        df_chi = max(1, int(len(areas) - 1))
        p_chi = float(1.0 - chi2_dist.cdf(chi2_val, df_chi))
        vmr = float(np.var(counts, ddof=1) / max(np.mean(counts), 1e-12)) if len(counts) > 1 else 0.0
        n_cells = len(areas)
        morisita = float(n_cells * np.sum(counts * (counts - 1)) / max(n_pts * (n_pts - 1), 1))

        probs = areas / np.sum(areas)
        sims = rng.multinomial(n_pts, probs, size=499)
        chi2_sims = np.sum(((sims - exp[None, :]) ** 2) / exp[None, :], axis=1)
        p_mc = float((1 + np.sum(chi2_sims >= chi2_val)) / 500.0)

        summary = {
            "pattern": ds_id,
            "grid_type": grid_key,
            "grid_label": label,
            "cell_size_km": cell_size_km,
            "n_cells": int(n_cells),
            "n_points_in_w": int(n_pts),
            "chi2": _clean(chi2_val, 2),
            "df": df_chi,
            "p_chi2": _sig(p_chi, 4),
            "p_mc": _clean(p_mc, 3),
            "vmr": _clean(vmr, 2),
            "morisita": _clean(morisita, 3),
            "pct_expected_lt_5": _clean(100.0 * float(np.mean(exp < 5.0)), 1),
        }
        cell_vals = [
            {
                "cell_id": cells[i]["cell_id"],
                "area_km2": cells[i]["area_km2"],
                "o_k": int(counts[i]),
                "e_k": _clean(float(exp[i]), 2),
                "intensity_km2": _sig(float(counts[i] / areas[i]), 4),
            }
            for i in range(n_cells)
        ]
        return summary, cell_vals

    for ds_id, df in datasets.items():
        coords = df[["x_km", "y_km"]].to_numpy(float)
        base_c = _centrography_stats(coords, compute_hull=True)
        w_pp = _centrography_stats(coords, weights=df["max_pp"].to_numpy(float))
        w_area = _centrography_stats(coords, weights=df["area_tb"].to_numpy(float))
        w_dur = _centrography_stats(coords, weights=df["duration_h_active"].to_numpy(float))

        row_c = {
            "pattern": ds_id,
            **base_c,
            "weighted_mean_x_km": w_pp["mean_x_km"],
            "weighted_mean_y_km": w_pp["mean_y_km"],
            "weighted_area_x_km": w_area["mean_x_km"],
            "weighted_area_y_km": w_area["mean_y_km"],
            "weighted_dur_x_km": w_dur["mean_x_km"],
            "weighted_dur_y_km": w_dur["mean_y_km"],
        }
        centrography_all.append(row_c)

        # Simulate matched uniform CSR realization in W (same n as active dataset) for QStatistic comparison
        csr_coords = _uniform_points_in_geom(win_km, len(coords), rng)

        all_quad_Summaries: list[dict[str, Any]] = []
        cell_values_out: dict[str, list[dict[str, Any]]] = {}
        qstat_ds: dict[str, Any] = {}

        for gk, (g_lbl, csize, cells) in grid_specs.items():
            ggdf, g_areas = grid_gdfs[gk]
            c_obs = _assign_counts(coords, ggdf, g_areas)
            sum_obs, vals_obs = _quadrat_stats(ds_id, gk, g_lbl, csize, cells, c_obs, g_areas)
            all_quad_Summaries.append(sum_obs)
            if gk in ("square_50km", "hex_25km", "hex_50km", "hex_75km", "qstat_2x2", "qstat_4x4", "qstat_6x6"):
                cell_values_out[gk] = vals_obs
            if gk in ("qstat_2x2", "qstat_4x4", "qstat_6x6", "square_50km"):
                c_csr = _assign_counts(csr_coords, ggdf, g_areas)
                sum_csr, vals_csr = _quadrat_stats(f"{ds_id}_CSR", gk, f"{g_lbl} (CSR)", csize, cells, c_csr, g_areas)
                qstat_ds[gk] = {
                    "grid_key": gk,
                    "label": g_lbl,
                    "obs_summary": sum_obs,
                    "csr_summary": sum_csr,
                    "csr_cells": vals_csr,
                }

        qstat_by_ds[ds_id] = qstat_ds

        # Nearest neighbor (Donnelly & Naive sensitivity + intra/inter separation for Lagrangian P3 / P6_2)
        tree = cKDTree(coords)
        dists, _ = tree.query(coords, k=4)
        d1 = dists[:, 1]
        n_pts = len(coords)
        lam = n_pts / area_w
        e_naive = 0.5 / math.sqrt(lam)
        se_naive = 0.26136 / math.sqrt(n_pts * lam)
        e_donnelly = e_naive + (0.0514 + 0.0412 / math.sqrt(n_pts)) * (perim_w / n_pts)
        se_donnelly = math.sqrt(0.0703 * area_w / (n_pts ** 2) + 0.037 * perim_w * math.sqrt(area_w) / (n_pts ** 2.5))
        mean_d1 = float(np.mean(d1))
        r_naive = mean_d1 / e_naive
        z_naive = (mean_d1 - e_naive) / max(se_naive, 1e-12)
        r_idx = mean_d1 / e_donnelly
        z_val = (mean_d1 - e_donnelly) / max(se_donnelly, 1e-12)
        p_don = float(math.erfc(abs(z_val) / math.sqrt(2.0)))
        p_naive = float(math.erfc(abs(z_naive) / math.sqrt(2.0)))

        # Valid 1D bootstrap (B = 1,000) over the precomputed NN distances {d_{i,(1)}}
        # (Coordinate bootstrapping with replacement induces zero-distance duplicates; 1D distance bootstrap avoids that defect.)
        rng_nn = np.random.default_rng(SEED + 71 + len(ds_payloads))
        boot_chunks: list[np.ndarray] = []
        for b_start in range(0, 1000, 100):
            b_k = min(100, 1000 - b_start)
            b_idx = rng_nn.integers(0, n_pts, size=(b_k, n_pts))
            boot_chunks.append(np.mean(d1[b_idx], axis=1))
        boot_means = np.concatenate(boot_chunks)
        boot_ci95_lo = float(np.percentile(boot_means, 2.5))
        boot_ci95_hi = float(np.percentile(boot_means, 97.5))
        boot_se = float(np.std(boot_means, ddof=1))

        # Empirical Monte Carlo CSR null in formal window W (exact M realizations of size n_pts)
        m_mc = 49 if n_pts > 40000 else 199
        mc_means = np.empty(m_mc, dtype=float)
        for m_idx in range(m_mc):
            sp_mc = _uniform_points_in_geom(win_km, n_pts, rng_nn)
            d1_mc = cKDTree(sp_mc).query(sp_mc, k=2)[0][:, 1]
            mc_means[m_idx] = float(np.mean(d1_mc))
        mc_mean = float(np.mean(mc_means))
        mc_sd = float(np.std(mc_means, ddof=1))
        mc_ci95_lo = float(np.percentile(mc_means, 2.5))
        mc_ci95_hi = float(np.percentile(mc_means, 97.5))
        mc_r = mean_d1 / max(mc_mean, 1e-12)
        mc_z = (mean_d1 - mc_mean) / max(mc_sd, 1e-12)
        mc_p = (1.0 + float(np.sum(mc_means <= mean_d1))) / (m_mc + 1.0)

        intra_med = None
        inter_mean = None
        if ds_id in ("P3", "P6_2"):
            sub_nn = _subsample_df(df[["x_km", "y_km", "track_id"]], 15000, seed_offset=2)
            tids = sub_nn["track_id"].to_numpy()
            sc = sub_nn[["x_km", "y_km"]].to_numpy(float)
            intra_dists: list[float] = []
            tr_sub = cKDTree(sc)
            kq = min(40, len(sc))
            dd, ii = tr_sub.query(sc, k=kq)
            inter_list: list[float] = []
            for row_i in range(len(sc)):
                own_t = tids[row_i]
                other_mask = tids[ii[row_i, 1:]] != own_t
                if np.any(other_mask):
                    inter_list.append(float(dd[row_i, 1:][other_mask][0]))
            for _, grp_df in sub_nn.groupby("track_id"):
                if len(grp_df) >= 2:
                    gc = grp_df[["x_km", "y_km"]].to_numpy(float)
                    g_d, _ = cKDTree(gc).query(gc, k=2)
                    intra_dists.extend(g_d[:, 1].tolist())
            intra_med = _clean(float(np.median(intra_dists)), 2) if intra_dists else None
            inter_mean = _clean(float(np.mean(inter_list)), 3) if inter_list else None

        nn_row = {
            "pattern": ds_id,
            "mode": "trayectoria_completa" if ds_id in ("P3", "P6_2") else "1_punto_por_trayectoria",
            "n_points": int(n_pts),
            "mean_d1_km": _clean(mean_d1, 3),
            "median_d1_km": _clean(float(np.median(d1)), 3),
            "mean_d2_km": _clean(float(np.mean(dists[:, 2])), 3),
            "mean_d3_km": _clean(float(np.mean(dists[:, 3])), 3),
            "expected_d1_naive_km": _clean(e_naive, 3),
            "expected_d1_donnelly_km": _clean(e_donnelly, 3),
            "clark_evans_R_naive": _clean(r_naive, 3),
            "clark_evans_z_naive": _clean(z_naive, 2),
            "clark_evans_p_naive": _sig(p_naive, 4),
            "clark_evans_R": _clean(r_idx, 3),
            "clark_evans_z": _clean(z_val, 2),
            "clark_evans_p": _sig(p_don, 4),
            "mc_n_simulations": int(m_mc),
            "mc_mean_d1_km": _clean(mc_mean, 4),
            "mc_sd_d1_km": _clean(mc_sd, 5),
            "mc_ci95_lo_km": _clean(mc_ci95_lo, 4),
            "mc_ci95_hi_km": _clean(mc_ci95_hi, 4),
            "mc_R": _clean(mc_r, 3),
            "mc_z": _clean(mc_z, 2),
            "mc_p_value": _sig(mc_p, 4),
            "mc_d1_samples": [_clean(float(v), 4) for v in mc_means],
            "boot_d1_ci95_lo_km": _clean(boot_ci95_lo, 4),
            "boot_d1_ci95_hi_km": _clean(boot_ci95_hi, 4),
            "boot_d1_se_km": _clean(boot_se, 5),
            "median_d1_intra_km": intra_med,
            "mean_d1_inter_km": inter_mean,
        }

        # Centrographic shifts (estacional, diurno, decada) + mark-weighted shifts
        dt_local = pd.to_datetime(df["time_local"], errors="coerce")
        months = dt_local.dt.month.fillna(-1).astype(int)
        hours = dt_local.dt.hour.fillna(-1).astype(int)
        years = df["year_source"].fillna(-1).astype(int)

        temporal_shifts_rows: list[dict[str, Any]] = []
        shift_groups = [
            (
                "estacional",
                [
                    ("DEF", months.isin([12, 1, 2])),
                    ("MAM", months.isin([3, 4, 5])),
                    ("JJA", months.isin([6, 7, 8])),
                    ("SON", months.isin([9, 10, 11])),
                ],
            ),
            (
                "diurno",
                [
                    ("Día (06–17 HL)", hours.between(6, 17)),
                    ("Noche (18–05 HL)", (hours >= 0) & (~hours.between(6, 17))),
                ],
            ),
            (
                "decada",
                [
                    ("2001–2010", (years >= 2001) & (years <= 2010)),
                    ("2011–2020", years >= 2011),
                ],
            ),
        ]
        for grp_name, strata in shift_groups:
            ref_xy: tuple[float, float] | None = None
            for label_s, mask_s in strata:
                sub_coords = coords[mask_s.to_numpy(bool)]
                if len(sub_coords) < 3:
                    continue
                st = _centrography_stats(sub_coords, compute_hull=False)
                if ref_xy is None:
                    ref_xy = (st["mean_x_km"], st["mean_y_km"])
                shift_km = math.hypot(st["mean_x_km"] - ref_xy[0], st["mean_y_km"] - ref_xy[1])
                temporal_shifts_rows.append({
                    "pattern": ds_id,
                    "group": grp_name,
                    "stratum": label_s,
                    **st,
                    "shift_from_unweighted_km": _clean(shift_km, 2),
                })

        weighted_shifts_rows: list[dict[str, Any]] = [
            {
                "pattern": ds_id,
                "group": "ponderado",
                "stratum": "Sin ponderar",
                **{k: v for k, v in base_c.items() if k not in ("hull_area_km2", "mrr_area_km2")},
                "weighted_mean_x_km": base_c["mean_x_km"],
                "weighted_mean_y_km": base_c["mean_y_km"],
                "shift_from_unweighted_km": 0.0,
            }
        ]
        for w_label, w_col in [
            ("Ponderado max_pp", "max_pp"),
            ("Ponderado area_tb", "area_tb"),
            ("Ponderado duración" if ds_id != "P6_2" else "Ponderado duración acum.", "duration_h_active"),
        ]:
            w_arr = np.clip(np.nan_to_num(df[w_col].to_numpy(float), nan=0.0), 0.0, None)
            w_st = _centrography_stats(coords, weights=w_arr if np.sum(w_arr) > 0 else None, compute_hull=False)
            shift_w = math.hypot(w_st["mean_x_km"] - base_c["mean_x_km"], w_st["mean_y_km"] - base_c["mean_y_km"])
            weighted_shifts_rows.append({
                "pattern": ds_id,
                "group": "ponderado",
                "stratum": w_label,
                **w_st,
                "weighted_mean_x_km": w_st["mean_x_km"],
                "weighted_mean_y_km": w_st["mean_y_km"],
                "shift_from_unweighted_km": _clean(shift_w, 2),
            })

        ds_payloads[ds_id] = {
            "centrography": row_c,
            "temporal_shifts": temporal_shifts_rows,
            "weighted_shifts": weighted_shifts_rows,
            "quadrats_summary": all_quad_Summaries,
            "quadrat_cell_values": cell_values_out,
            "kde_summary": kde_summaries[ds_id],
            "nearest_neighbor": nn_row,
        }

    quad_geometries_out = {
        gk: [{"cell_id": c["cell_id"], "area_km2": c["area_km2"], "rings": c["rings"]} for c in cells]
        for gk, (_, _, cells) in grid_specs.items()
        if gk in ("square_50km", "hex_25km", "hex_50km", "hex_75km", "qstat_2x2", "qstat_4x4", "qstat_6x6")
    }

    _save_json(
        PARAM_DIR / "first_order_all.json",
        {
            "quadrat_geometries": quad_geometries_out,
            "centrography_all": centrography_all,
            "datasets": ds_payloads,
        },
    )
    return qstat_by_ds


def compute_parametric_dbscan(datasets: dict[str, pd.DataFrame]) -> None:
    out_ds: dict[str, Any] = {}
    eps_vals = [5.0, 10.0, 15.0, 20.0, 30.0, 50.0]
    ms_vals = [5, 10, 15, 25]

    for ds_id, df in datasets.items():
        # Evaluate DBSCAN & k-dist on full n=11,531 for single-point sets, deterministic 12,000 cap for multi-step P3/P6_2
        work = _subsample_df(df, 12000, seed_offset=20)
        coords = work[["x_km", "y_km"]].to_numpy(float)

        nn = NearestNeighbors(n_neighbors=10).fit(coords)
        dists, _ = nn.kneighbors(coords)
        k_d = np.sort(dists[:, 9])
        idx_dec = np.linspace(0, len(k_d) - 1, 300, dtype=int)

        # Geometric elbow detection (maximum distance from line joining first and last sorted distance)
        x_norm = np.arange(len(k_d), dtype=float) / max(len(k_d) - 1, 1)
        y_norm = (k_d - k_d[0]) / max(float(k_d[-1] - k_d[0]), 1e-9)
        perp = np.abs(y_norm - x_norm) / math.sqrt(2.0)
        elbow_idx = int(np.argmax(perp))
        elbow_eps = float(k_d[elbow_idx])

        kdist_rows = [
            {
                "pattern": ds_id,
                "rank": int(r_i + 1),
                "k": 10,
                "distance_km": _clean(float(k_d[r_i]), 2),
                "is_elbow": bool(abs(r_i - elbow_idx) <= max(1, len(k_d) // 300)),
                "elbow_eps_km": _clean(elbow_eps, 2),
            }
            for r_i in idx_dec
        ]

        baseline_labels = DBSCAN(eps=20.0, min_samples=15).fit_predict(coords)
        stability = []
        for eps in eps_vals:
            for ms in ms_vals:
                lbls = DBSCAN(eps=eps, min_samples=ms).fit_predict(coords)
                n_cl = len([c for c in np.unique(lbls) if c >= 0])
                n_noise = int(np.sum(lbls < 0))
                noise_pct = 100.0 * n_noise / len(lbls)
                if n_cl > 0:
                    _, counts = np.unique(lbls[lbls >= 0], return_counts=True)
                    largest_frac = float(np.max(counts) / len(lbls))
                else:
                    largest_frac = 0.0
                ari = float(adjusted_rand_score(baseline_labels, lbls))
                sil = None
                if n_cl >= 2:
                    non_noise = lbls >= 0
                    if int(np.sum(non_noise)) >= 50:
                        sil = _clean(float(silhouette_score(coords[non_noise], lbls[non_noise], sample_size=min(3000, int(np.sum(non_noise))), random_state=SEED)), 3)
                stability.append({
                    "pattern": ds_id,
                    "eps_km": eps,
                    "min_samples": ms,
                    "n_points": int(len(lbls)),
                    "n_clusters": int(n_cl),
                    "n_noise": n_noise,
                    "noise_pct": _clean(noise_pct, 1),
                    "largest_cluster_frac": _clean(largest_frac, 3),
                    "silhouette": sil,
                    "ari_vs_baseline": _clean(ari, 3),
                    "regime_warning": "consolidado" if largest_frac > 0.7 else ("fragmentado" if n_cl > 12 else "estable"),
                    "elbow_eps_km": _clean(elbow_eps, 2),
                    "is_primary": bool(eps == 20.0 and ms == 15),
                })

        pts = [
            [_clean(float(coords[i, 0]), 2), _clean(float(coords[i, 1]), 2), int(baseline_labels[i]), _clean(float(work["max_pp"].iloc[i]), 2)]
            for i in range(len(coords))
        ]
        out_ds[ds_id] = {
            "n_total": int(len(df)),
            "n_evaluated": int(len(work)),
            "kdist": kdist_rows,
            "stability_grid": stability,
            "points": pts,
        }

    _save_json(PARAM_DIR / "dbscan_parametric.json", {"datasets": out_ds})


def compute_parametric_marked_temporal(datasets: dict[str, pd.DataFrame], exposure: pd.DataFrame, area_w: float) -> None:
    out_ds: dict[str, Any] = {}
    exp_hourly = exposure[exposure["stratum_type"] == "diurnal_hourly"].set_index("stratum_value")["valid_timesteps"].to_dict()
    exp_season = exposure[exposure["stratum_type"] == "seasonal"].set_index("stratum_value")["valid_timesteps"].to_dict()
    exp_annual = exposure[exposure["stratum_type"] == "annual"].set_index("stratum_value")["valid_timesteps"].to_dict()

    marks_meta = [
        ("area_tb", "km²"),
        ("max_pp", "mm/h"),
        ("mean_pp", "mm/h"),
        ("volumen_mean_pp", "m³/h"),
        ("hvy_prec_frac", "fracción"),
        ("duration_h_active", "h"),
    ]
    corr_cols = ["area_tb", "max_pp", "mean_pp", "volumen_mean_pp", "hvy_prec_frac", "total_duration", "total_distance", "mean_velocity"]

    for ds_id, df in datasets.items():
        summary = []
        for col, unit in marks_meta:
            arr = df[col].dropna().to_numpy(float)
            q25, med, q75, q90 = np.percentile(arr, [25, 50, 75, 90])
            summary.append({
                "pattern": ds_id,
                "mark_col": ("duration_cumulative_h" if (col == "duration_h_active" and ds_id == "P6_2") else ("total_duration" if col == "duration_h_active" else col)),
                "units": unit,
                "n_total": int(len(df)),
                "n_valid": int(len(arr)),
                "n_nan": int(len(df) - len(arr)),
                "mean": _clean(float(np.mean(arr)), 2),
                "std": _clean(float(np.std(arr, ddof=1)), 2),
                "min": _clean(float(np.min(arr)), 2),
                "q25": _clean(float(q25), 2),
                "median": _clean(float(med), 2),
                "q75": _clean(float(q75), 2),
                "q90": _clean(float(q90), 2),
                "max": _clean(float(np.max(arr)), 2),
                "iqr": _clean(float(q75 - q25), 2),
            })

        # Correlations
        corrs = []
        sub_corr = df[corr_cols].dropna()
        for i in range(len(corr_cols)):
            for j in range(i + 1, len(corr_cols)):
                c1, c2 = corr_cols[i], corr_cols[j]
                x, y = sub_corr[c1].to_numpy(float), sub_corr[c2].to_numpy(float)
                sr, sp = spearmanr(x, y)
                pr, pp = pearsonr(x, y)
                corrs.append({
                    "pattern": ds_id,
                    "mark_x": c1,
                    "mark_y": c2,
                    "n_pairs": int(len(sub_corr)),
                    "spearman_rho": _clean(float(sr), 4),
                    "spearman_p": _sig(float(sp), 4),
                    "pearson_r": _clean(float(pr), 4),
                    "pearson_p": _sig(float(pp), 4),
                })

        # Temporal stratification (diurnal, seasonal, annual) normalized by valid exposure hours
        t_loc = pd.to_datetime(df["time_local"])
        hrs = t_loc.dt.hour
        mos = t_loc.dt.month
        yrs = df["year_source"]
        temporal_rows = []

        for h in range(24):
            lbl = f"{h:02d}_HL"
            m = hrs == h
            cnt = int(np.sum(m))
            v_hrs = float(exp_hourly.get(lbl, 3341))
            rate = cnt / (area_w * v_hrs)
            temporal_rows.append({
                "stratum_type": "diurnal_hourly",
                "stratum_label": lbl,
                "n_systems_p1": cnt,
                "n_observations_p4": cnt,
                "valid_timesteps": int(v_hrs),
                "area_km2": _clean(area_w, 2),
                "p1_rate_per_km2_per_h": _sig(rate, 5),
                "p4_rate_per_km2_per_h": _sig(rate, 5),
                "p1_mean_max_pp": _clean(float(df.loc[m, "max_pp"].mean()), 2) if cnt > 0 else 0.0,
                "p1_median_area_tb": _clean(float(df.loc[m, "area_tb"].median()), 1) if cnt > 0 else 0.0,
            })

        for lbl, mlist in [("DEF", [12, 1, 2]), ("MAM", [3, 4, 5]), ("JJA", [6, 7, 8]), ("SON", [9, 10, 11])]:
            m = mos.isin(mlist)
            cnt = int(np.sum(m))
            v_hrs = float(exp_season.get(lbl, 20000))
            rate = cnt / (area_w * v_hrs)
            temporal_rows.append({
                "stratum_type": "seasonal",
                "stratum_label": lbl,
                "n_systems_p1": cnt,
                "n_observations_p4": cnt,
                "valid_timesteps": int(v_hrs),
                "area_km2": _clean(area_w, 2),
                "p1_rate_per_km2_per_h": _sig(rate, 5),
                "p4_rate_per_km2_per_h": _sig(rate, 5),
                "p1_mean_max_pp": _clean(float(df.loc[m, "max_pp"].mean()), 2) if cnt > 0 else 0.0,
                "p1_median_area_tb": _clean(float(df.loc[m, "area_tb"].median()), 1) if cnt > 0 else 0.0,
            })

        for y_val in range(2001, 2021):
            lbl = str(y_val)
            m = yrs == y_val
            cnt = int(np.sum(m))
            v_hrs = float(exp_annual.get(lbl, 4000))
            rate = cnt / (area_w * v_hrs)
            temporal_rows.append({
                "stratum_type": "annual",
                "stratum_label": lbl,
                "n_systems_p1": cnt,
                "n_observations_p4": cnt,
                "valid_timesteps": int(v_hrs),
                "area_km2": _clean(area_w, 2),
                "p1_rate_per_km2_per_h": _sig(rate, 5),
                "p4_rate_per_km2_per_h": _sig(rate, 5),
                "p1_mean_max_pp": _clean(float(df.loc[m, "max_pp"].mean()), 2) if cnt > 0 else 0.0,
                "p1_median_area_tb": _clean(float(df.loc[m, "area_tb"].median()), 1) if cnt > 0 else 0.0,
            })

        cum_profile = []
        if ds_id == "P6_2":
            for h_step in range(1, 25):
                sub_h = df[df["duration_cumulative_h"] == h_step]
                if len(sub_h) < 5:
                    continue
                cum_profile.append({
                    "hour_step": int(h_step),
                    "n_steps": int(len(sub_h)),
                    "mean_max_pp": _clean(float(sub_h["max_pp"].mean()), 2),
                    "median_area_tb": _clean(float(sub_h["area_tb"].median()), 1),
                    "mean_hvy_frac": _clean(float(sub_h["hvy_prec_frac"].mean()), 3),
                })

        out_ds[ds_id] = {
            "summary": summary,
            "correlations": corrs,
            "temporal": temporal_rows,
            "cumulative_age_profile": cum_profile,
        }

    _save_json(PARAM_DIR / "marked_temporal_parametric.json", {"datasets": out_ds})


def compute_mentor_all(
    datasets: dict[str, pd.DataFrame],
    win_km: Any,
    countries_gdf: gpd.GeoDataFrame,
    coast_gdf: gpd.GeoDataFrame,
    admin_gdf: gpd.GeoDataFrame,
    tail_only: bool = False,
    qstat_by_ds: dict[str, Any] | None = None,
) -> None:
    area_w = float(win_km.area)
    bounds = win_km.bounds
    alpha_p90_geom = None

    if tail_only:
        return compute_mentor_tail(datasets, win_km, qstat_by_ds=qstat_by_ds)

    # 1. Marginals (all 7 datasets)
    marginals_out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "patterns": {}}
    rng_m = np.random.default_rng(SEED)
    for ds_id, df in datasets.items():
        x = df["x_km"].to_numpy(float)
        y = df["y_km"].to_numpy(float)
        xc, xe = np.histogram(x, bins=40, range=(bounds[0], bounds[2]))
        yc, ye = np.histogram(y, bins=40, range=(bounds[1], bounds[3]))
        sub = _subsample_df(df, 2500, seed_offset=1)
        marginals_out["patterns"][ds_id] = {
            "n_total": int(len(df)),
            "x_hist": {
                "edges_km": [_clean(float(v), 2) for v in xe],
                "counts": [int(c) for c in xc],
                "mean_km": _clean(float(np.mean(x)), 2),
                "median_km": _clean(float(np.median(x)), 2),
                "std_km": _clean(float(np.std(x, ddof=1)), 2),
            },
            "y_hist": {
                "edges_km": [_clean(float(v), 2) for v in ye],
                "counts": [int(c) for c in yc],
                "mean_km": _clean(float(np.mean(y)), 2),
                "median_km": _clean(float(np.median(y)), 2),
                "std_km": _clean(float(np.std(y, ddof=1)), 2),
            },
            "sample_points": [
                [_clean(float(sub["x_km"].iloc[i]), 2), _clean(float(sub["y_km"].iloc[i]), 2), _clean(float(sub["max_pp"].iloc[i]), 2)]
                for i in range(len(sub))
            ],
        }
    _save_json(MENTOR_DIR / "marginals.json", marginals_out)

    # 2. Real Department / Province / Maritime Polygons in W (GADM 4.1 clipped in EPSG:9377, km)
    dept_path = DATA_DIR / "boundaries" / "departments_w_9377.geojson"
    dept_gdf = gpd.read_file(dept_path).to_crs("EPSG:9377")
    to_wgs = Transformer.from_crs("EPSG:9377", "EPSG:4326", always_xy=True)

    poly_geoms: list[Any] = []
    poly_meta: list[dict[str, Any]] = []
    for _, row in dept_gdf.iterrows():
        geom_km = _scale_geom_to_km(row.geometry)
        rep = geom_km.representative_point()
        lon_deg, lat_deg = to_wgs.transform(rep.x * 1000.0, rep.y * 1000.0)
        dept_name = str(row["department"])
        country_name = str(row["country"])
        did = str(row["dept_id"])
        poly_geoms.append(geom_km)
        poly_meta.append({
            "region_id": did,
            "dept_id": did,
            "label": dept_name,
            "department": dept_name,
            "zone": country_name,
            "country": country_name,
            "lon_deg": round(float(lon_deg), 2),
            "lat_deg": round(float(lat_deg), 2),
            "area_km2": round(float(row["area_km2"]), 2),
        })

    reg_gdf = gpd.GeoDataFrame({"ridx": np.arange(len(poly_meta))}, geometry=poly_geoms, crs="EPSG:9377")
    counts_by_ds: dict[str, np.ndarray] = {}
    pp_by_ds: dict[str, dict[int, float]] = {}
    for ds_id, df in datasets.items():
        pts_g = gpd.GeoDataFrame({"max_pp": df["max_pp"].to_numpy(float)}, geometry=gpd.points_from_xy(df["x_km"], df["y_km"]), crs="EPSG:9377")
        jn = gpd.sjoin(pts_g, reg_gdf, how="inner", predicate="intersects")
        jn = jn[~jn.index.duplicated(keep="first")]
        arr = np.zeros(len(poly_meta), dtype=int)
        pp_map: dict[int, float] = {}
        for ridx, grp in jn.groupby("ridx"):
            ri = int(ridx)
            arr[ri] = int(len(grp))
            pp_map[ri] = _clean(float(grp["max_pp"].mean()), 2)
        counts_by_ds[ds_id] = arr
        pp_by_ds[ds_id] = pp_map

    regions_list: list[dict[str, Any]] = []
    for idx_r, reg in enumerate(poly_meta):
        area_r = float(reg["area_km2"])
        cnts = {ds: int(counts_by_ds[ds][idx_r]) for ds in DATASET_IDS}
        dens = {ds: _sig(float(counts_by_ds[ds][idx_r] / max(area_r, 1.0)), 4) for ds in DATASET_IDS}
        mpp = {ds: pp_by_ds[ds].get(idx_r, 0.0) for ds in DATASET_IDS}
        simplified = poly_geoms[idx_r].simplify(1.0, preserve_topology=True)
        rings = _geom_to_rings_km(simplified, digits=2)
        regions_list.append({
            **reg,
            "n_p1": cnts["P1"],
            "density_p1_km2": dens["P1"],
            "n_p2": cnts["P2"],
            "density_p2_km2": dens["P2"],
            "n_p3": cnts["P3"],
            "density_p3_km2": dens["P3"],
            "mean_max_pp_p1": mpp["P1"],
            "counts": cnts,
            "densities": dens,
            "mean_max_pp": mpp,
            "rings": rings,
        })

    _save_json(
        MENTOR_DIR / "irregular_polygons.json",
        {
            "crs": "EPSG:9377",
            "units": "km",
            "n_regions": len(regions_list),
            "total_area_km2": round(sum(float(r["area_km2"]) for r in regions_list), 2),
            "regions": regions_list,
        },
    )

    # 3. Poisson log-linear PPM (10 km Berman-Turner quadrature for all 7 datasets)
    cell_km = 10.0
    xs_q = np.arange(bounds[0] + 5.0, bounds[2], cell_km)
    ys_q = np.arange(bounds[1] + 5.0, bounds[3], cell_km)
    nx_q, ny_q = len(xs_q), len(ys_q)
    XX_q, YY_q = np.meshgrid(xs_q, ys_q[::-1])  # top_to_bottom
    in_w_flat = contains_xy(win_km, XX_q.ravel(), YY_q.ravel())
    cx_w = XX_q.ravel()[in_w_flat]
    cy_w = YY_q.ravel()[in_w_flat]

    coast_geom = shapely_ops.unary_union([_scale_geom_to_km(g) for g in coast_gdf.geometry if g is not None and not g.is_empty])
    mean_x0, mean_y0 = float(np.mean(cx_w)), float(np.mean(cy_w))
    x_std_w = (cx_w - mean_x0) / 100.0
    y_std_w = (cy_w - mean_y0) / 100.0
    d_coast_w = np.array([Point(x, y).distance(coast_geom) / 100.0 for x, y in zip(cx_w, cy_w)], dtype=float)
    q_tree = cKDTree(np.column_stack([cx_w, cy_w]))
    cell_area_q = cell_km * cell_km
    off_w = np.full(len(cx_w), math.log(cell_area_q))

    X_m0 = np.ones((len(cx_w), 1))
    X_m1 = sm.add_constant(np.column_stack([x_std_w, y_std_w]))
    X_m2 = sm.add_constant(np.column_stack([x_std_w, y_std_w, d_coast_w]))

    ppm_out: dict[str, Any] = {
        "crs": "EPSG:9377",
        "units": "km",
        "quadrature_cell_km": cell_km,
        "n_quadrature_cells": int(len(cx_w)),
        "center_km": [_clean(mean_x0, 2), _clean(mean_y0, 2)],
        "patterns": {},
    }
    term_labels = ["Intercepto", "Este (x / 100 km)", "Norte (y / 100 km)", "Dist. costa (100 km)"]
    term_names = ["const", "x_std", "y_std", "d_coast"]

    for ds_id, df in datasets.items():
        pts_xy = df[["x_km", "y_km"]].to_numpy(float)
        _, nearest_q = q_tree.query(pts_xy, k=1)
        counts_q = np.bincount(nearest_q, minlength=len(cx_w)).astype(float)

        models_meta = []
        pred_full = None
        null_dev = None
        for mid, mlbl, Xmat in [
            ("M0_homogeneo", "M0 · Poisson homogéneo (CSR)", X_m0),
            ("M1_gradiente_xy", "M1 · Gradiente espacial (x, y)", X_m1),
            ("M2_gradiente_costa", "M2 · Gradiente (x, y) + distancia costa", X_m2),
        ]:
            fit = sm.GLM(counts_q, Xmat, family=sm.families.Poisson(), offset=off_w).fit()
            if null_dev is None:
                null_dev = float(fit.deviance)
            pr2 = max(0.0, 1.0 - float(fit.deviance) / max(null_dev, 1e-9))
            coefs = []
            for k_idx in range(len(fit.params)):
                coefs.append({
                    "term": term_names[k_idx],
                    "label": term_labels[k_idx],
                    "estimate": _clean(float(fit.params[k_idx]), 4),
                    "exp_estimate": _clean(float(np.exp(fit.params[k_idx])), 4),
                    "std_err": _clean(float(fit.bse[k_idx]), 4),
                    "z": _clean(float(fit.tvalues[k_idx]), 2),
                    "p_value": _sig(float(fit.pvalues[k_idx]), 4),
                })
            models_meta.append({
                "model_id": mid,
                "label": mlbl,
                "aic": _clean(float(fit.aic), 1),
                "deviance": _clean(float(fit.deviance), 1),
                "log_likelihood": _clean(float(fit.llf), 1),
                "pseudo_r2_deviance": _clean(pr2, 4),
                "coefficients": coefs,
            })
            if mid == "M2_gradiente_costa":
                # Predict intensity per km2 (exclude offset or divide mu by cell_area_q)
                pred_rate = fit.predict(Xmat, offset=np.zeros(len(cx_w)))
                pred_full = np.full(nx_q * ny_q, np.nan)
                pred_full[in_w_flat] = pred_rate

        assert pred_full is not None
        valid_pr = pred_full[np.isfinite(pred_full)]
        ppm_out["patterns"][ds_id] = {
            "models": models_meta,
            "predicted_grid": {
                "layer_id": f"{ds_id}_ppm_m2",
                "label": f"{ds_id} · Intensidad predicha Poisson M2",
                "units": "eventos/km²",
                "crs": "EPSG:9377",
                "nx": int(nx_q),
                "ny": int(ny_q),
                "row_order": "top_to_bottom",
                "bounds_km": [float(bounds[0]), float(bounds[1]), float(bounds[2]), float(bounds[3])],
                "min_val": _sig(float(np.min(valid_pr)), 4),
                "max_val": _sig(float(np.max(valid_pr)), 4),
                "mean_val": _sig(float(np.mean(valid_pr)), 4),
                "values": [_sig(float(v), 4) if np.isfinite(v) else None for v in pred_full],
            },
        }
    _save_json(MENTOR_DIR / "poisson_ppm.json", ppm_out)

    # 4. Extent envelopes (5 geometries across {ds}_completo & {ds}_extremos_p90 + P1_anio_2010)
    subsets_meta: dict[str, tuple[str, pd.DataFrame]] = {}
    for ds_id, df in datasets.items():
        subsets_meta[f"{ds_id}_completo"] = (f"{ds_id} · Completo", df)
        mcol = "area_tb" if ds_id == "P5" else ("duration_h_active" if ds_id == "P6_2" else "max_pp")
        thr = float(df[mcol].quantile(0.90))
        sub90 = df[df[mcol] >= thr].reset_index(drop=True)
        subsets_meta[f"{ds_id}_extremos_p90"] = (f"{ds_id} · Extremos ≥ p90 ({mcol} ≥ {thr:.1f})", sub90)
    subsets_meta["P1_anio_2010"] = ("P1 · Año 2010 (La Niña)", datasets["P1"][datasets["P1"]["year_source"] == 2010].reset_index(drop=True))

    ext_out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "window_area_km2": _clean(area_w, 2), "subsets": {}}
    alpha_p90_geom = None
    alpha_by_ds: dict[str, Any] = {}
    for sid, (slbl, sdf) in subsets_meta.items():
        coords_raw = sdf[["x_km", "y_km"]].to_numpy(float)
        coords_u = np.unique(np.round(coords_raw, 3), axis=0)
        # Fast deterministic cap for alpha_shape_auto while keeping exact hull/mrr/mbr/mbc on coords_u
        if len(coords_u) > 2500:
            rng_s = np.random.default_rng(SEED + 33)
            coords_alpha = coords_u[np.sort(rng_s.choice(len(coords_u), size=2500, replace=False))]
        else:
            coords_alpha = coords_u

        try:
            alpha_g = libpysal.cg.alpha_shape_auto(coords_alpha, step=2)
        except Exception:
            alpha_g = libpysal.cg.alpha_shape(coords_alpha, 45.0)
        if alpha_g is None or alpha_g.is_empty:
            alpha_g = libpysal.cg.alpha_shape(coords_alpha, 60.0)
        if sid == "P1_extremos_p90":
            alpha_p90_geom = alpha_g
        if sid.endswith("_completo"):
            ds_key = sid.replace("_completo", "")
            alpha_by_ds[ds_key] = alpha_g
        mp = MultiPoint(coords_u)
        chull_g = mp.convex_hull
        mrr_g = mp.minimum_rotated_rectangle
        bx0, by0, bx1, by1 = mp.bounds
        mbr_g = box(bx0, by0, bx1, by1)
        mbc_g = _minimum_bounding_circle(coords_u)

        envs = []
        for eid, elbl, eg in [
            ("alpha_shape", "Alpha Shape (automático)", alpha_g),
            ("convex_hull", "Casco Convexo", chull_g),
            ("mrr", "Rectángulo Mínimo Rotado (MRR)", mrr_g),
            ("mbr", "Caja Delimitadora (MBR)", mbr_g),
            ("mbc", "Círculo Mínimo Contenedor (MBC)", mbc_g),
        ]:
            envs.append({
                "id": eid,
                "label": elbl,
                "area_km2": _clean(float(eg.area), 1),
                "area_pct_of_w": _clean(100.0 * float(eg.area) / area_w, 2),
                "rings": _geom_to_rings_km(eg, digits=2),
            })

        samp = _subsample_df(sdf, 1500, seed_offset=4)
        ext_out["subsets"][sid] = {
            "subset_id": sid,
            "label": slbl,
            "n_points": int(len(sdf)),
            "n_unique_locations": int(len(coords_u)),
            "envelopes": envs,
            "sample_points": [[_clean(float(samp["x_km"].iloc[i]), 2), _clean(float(samp["y_km"].iloc[i]), 2)] for i in range(len(samp))],
        }
    _save_json(MENTOR_DIR / "extent_envelopes.json", ext_out)
    compute_mentor_tail(datasets, win_km, alpha_p90_geom, alpha_by_ds=alpha_by_ds, qstat_by_ds=qstat_by_ds)


def compute_mentor_tail(
    datasets: dict[str, pd.DataFrame],
    win_km: Any,
    alpha_p90_geom: Any = None,
    alpha_by_ds: dict[str, Any] | None = None,
    qstat_by_ds: dict[str, Any] | None = None,
) -> None:
    area_w = float(win_km.area)
    # Preserve existing qstat_comparison when running --mentor-tail standalone
    prev_csr_path = MENTOR_DIR / "csr_ann_gf.json"
    prev_csr = json.loads(prev_csr_path.read_text(encoding="utf-8")) if prev_csr_path.is_file() else {}
    prev_by_ds = prev_csr.get("csr_comparison", {}).get("by_dataset", {})

    if alpha_p90_geom is None:
        ext_prev = json.loads((MENTOR_DIR / "extent_envelopes.json").read_text(encoding="utf-8"))
        rings = ext_prev["subsets"]["P1_extremos_p90"]["envelopes"][0]["rings"]
        if rings:
            alpha_p90_geom = shapely_ops.unary_union([Polygon(r) for r in rings])

    rng_csr = np.random.default_rng(SEED + 55)
    ann_out: dict[str, Any] = {}
    gf_out: dict[str, Any] = {}
    sec_curves_out: dict[str, Any] = {}
    ripley_dual_out: dict[str, Any] = {}
    csr_comp_ds: dict[str, Any] = {}

    r_sec = np.linspace(0.0, 120.0, 31)
    q_pts_f = _uniform_points_in_geom(win_km, 1500, rng_csr)
    win_bnd = win_km.boundary
    n_sims_ripley = 99

    def _pack_dual_curve(
        domain_tag: str,
        support_arr: np.ndarray,
        obs_arr: np.ndarray,
        sims_arr: np.ndarray,
        val_digits: int = 3,
    ) -> dict[str, Any]:
        med = np.median(sims_arr, axis=0)
        lo = np.min(sims_arr, axis=0)
        hi = np.max(sims_arr, axis=0)
        return {
            "domain": domain_tag,
            "support_km": [_clean(float(v), 2) for v in support_arr],
            "obs": [_clean(float(v), val_digits) for v in obs_arr],
            "median": [_clean(float(v), val_digits) for v in med],
            "lo": [_clean(float(v), val_digits) for v in lo],
            "hi": [_clean(float(v), val_digits) for v in hi],
            "simulations": [
                [_clean(float(v), val_digits) for v in row]
                for row in sims_arr
            ],
        }

    for ds_id, df in datasets.items():
        # ANN k=1..20 on full pattern (or deterministic 20,000 cap for P3)
        sub_ann = _subsample_df(df, 20000, seed_offset=6)
        c_ann = sub_ann[["x_km", "y_km"]].to_numpy(float)
        lam_ann = len(c_ann) / area_w
        dd, _ = cKDTree(c_ann).query(c_ann, k=21)
        ann_rows = []
        for k in range(1, 21):
            obs_k = float(np.mean(dd[:, k]))
            theo_k = float(math.exp(gammaln(k + 0.5) - gammaln(k)) / math.sqrt(lam_ann * math.pi))
            ann_rows.append({
                "k": k,
                "obs_km": _clean(obs_k, 3),
                "theo_csr_km": _clean(theo_k, 3),
                "ratio": _clean(obs_k / theo_k, 3),
            })
        ann_out[ds_id] = ann_rows

        # Deterministic Pattern sample (n <= 1,500) shared 1:1 between dual Ripley plots & scatter Pattern panel
        n_samp_map = min(1500, len(df))
        sim_pts_map = _uniform_points_in_geom(win_km, n_samp_map, rng_csr)
        obs_pts_map = _subsample_df(df, n_samp_map, seed_offset=8)[["x_km", "y_km"]].to_numpy(float)
        alpha_geom_ds = alpha_by_ds.get(ds_id) if alpha_by_ds else alpha_p90_geom
        if alpha_geom_ds is None:
            alpha_geom_ds = win_km
        alpha_sim_pts = _uniform_points_in_geom(alpha_geom_ds, n_samp_map, rng_csr)
        alpha_rings = _geom_to_rings_km(alpha_geom_ds, digits=2)

        qstat_entry = (qstat_by_ds or {}).get(ds_id)
        if not qstat_entry:
            qstat_entry = prev_by_ds.get(ds_id, {}).get("qstat_comparison", {})

        csr_comp_ds[ds_id] = {
            "obs_sample_points": [[_clean(float(x), 2), _clean(float(y), 2)] for x, y in obs_pts_map],
            "csr_w_sample_points": [[_clean(float(x), 2), _clean(float(y), 2)] for x, y in sim_pts_map],
            "csr_alpha_sample_points": [[_clean(float(x), 2), _clean(float(y), 2)] for x, y in alpha_sim_pts],
            "alpha_shape_rings": alpha_rings,
            "alpha_area_km2": _clean(float(alpha_geom_ds.area), 1),
            "qstat_comparison": qstat_entry,
        }

        c_rip = obs_pts_map
        n_rip = len(c_rip)
        lam_rip = n_rip / area_w
        bx0, by0 = np.min(c_rip, axis=0)
        bx1, by1 = np.max(c_rip, axis=0)

        # 1) Ripley G(d) and F(d) in formal polygon W (adaptive support starting at 0, M = 99 sims)
        d1_obs_w = np.sort(cKDTree(c_rip).query(c_rip, k=2)[0][:, 1])
        df_obs_w = np.sort(cKDTree(c_rip).query(q_pts_f, k=1)[0])
        d_max_g_w = max(float(np.quantile(d1_obs_w, 0.995)), 2.35 / math.sqrt(lam_rip))
        d_max_f_w = max(float(np.quantile(df_obs_w, 0.995)), 2.35 / math.sqrt(lam_rip))
        sup_g_w = np.linspace(0.0, d_max_g_w, 40)
        sup_f_w = np.linspace(0.0, d_max_f_w, 40)

        g_obs_w = np.searchsorted(d1_obs_w, sup_g_w, side="right") / n_rip
        f_obs_w = np.searchsorted(df_obs_w, sup_f_w, side="right") / len(df_obs_w)

        g_sims_w = np.zeros((n_sims_ripley, len(sup_g_w)))
        f_sims_w = np.zeros((n_sims_ripley, len(sup_f_w)))
        l_sims_w = np.zeros((n_sims_ripley, len(r_sec)))
        p_sims_w = np.zeros((n_sims_ripley, len(r_sec)))

        def _border_l_pcf(pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            d_bnd = shapely_distance(shapely_points(pts[:, 0], pts[:, 1]), win_bnd)
            tr = cKDTree(pts)
            sd = tr.sparse_distance_matrix(tr, max_distance=float(r_sec[-1]), output_type="ndarray")
            mask_ne = sd["i"] != sd["j"]
            ii = sd["i"][mask_ne]
            vv = sd["v"][mask_ne]
            r_pos = r_sec[1:]
            bins = np.searchsorted(r_pos, vv, side="left")
            bins = np.clip(bins, 0, len(r_pos) - 1)
            flat_idx = ii * len(r_pos) + bins
            hist_2d = np.bincount(flat_idx, minlength=len(pts) * len(r_pos)).reshape(len(pts), len(r_pos))
            cum_2d = np.cumsum(hist_2d, axis=1)
            lam_p = len(pts) / area_w
            k_vals = np.zeros(len(r_sec))
            for ri_pos, rv in enumerate(r_pos):
                interior = d_bnd >= rv
                if np.sum(interior) < 10:
                    k_vals[ri_pos + 1] = np.pi * rv * rv
                else:
                    k_vals[ri_pos + 1] = float(np.mean(cum_2d[interior, ri_pos])) / lam_p
            l_vals = np.sqrt(np.maximum(k_vals, 0.0) / math.pi)
            dr = float(r_sec[1] - r_sec[0])
            dk = np.gradient(k_vals, dr)
            pcf_vals = np.ones(len(r_sec))
            pcf_vals[1:] = np.maximum(dk[1:] / (2.0 * math.pi * r_pos), 0.0)
            return l_vals, pcf_vals

        l_obs_w, pcf_obs_w = _border_l_pcf(c_rip)
        k_obs_w = math.pi * (l_obs_w ** 2)

        for m_i in range(n_sims_ripley):
            sp = _uniform_points_in_geom(win_km, n_rip, rng_csr)
            tr_s = cKDTree(sp)
            d1_s = np.sort(tr_s.query(sp, k=2)[0][:, 1])
            g_sims_w[m_i] = np.searchsorted(d1_s, sup_g_w, side="right") / len(d1_s)
            df_s = np.sort(tr_s.query(q_pts_f, k=1)[0])
            f_sims_w[m_i] = np.searchsorted(df_s, sup_f_w, side="right") / len(df_s)
            ls, ps = _border_l_pcf(sp)
            l_sims_w[m_i] = ls
            p_sims_w[m_i] = ps

        k_sims_w = math.pi * (l_sims_w ** 2)

        # 2) pointpats native bounding-box sensitivity (g_test & f_test with support=40, keep_simulations=True)
        g_pp = distance_statistics.g_test(
            c_rip, support=40, keep_simulations=True, n_simulations=n_sims_ripley, n_jobs=1
        )
        f_pp = distance_statistics.f_test(
            c_rip, support=40, keep_simulations=True, n_simulations=n_sims_ripley, n_jobs=1
        )

        g_w_dual = _pack_dual_curve("W", sup_g_w, g_obs_w, g_sims_w, val_digits=3)
        f_w_dual = _pack_dual_curve("W", sup_f_w, f_obs_w, f_sims_w, val_digits=3)
        g_bbox_dual = _pack_dual_curve("bbox", g_pp.support, g_pp.statistic, g_pp.simulations, val_digits=3)
        f_bbox_dual = _pack_dual_curve("bbox", f_pp.support, f_pp.statistic, f_pp.simulations, val_digits=3)
        k_w_dual = _pack_dual_curve("W", r_sec, k_obs_w, k_sims_w, val_digits=1)
        l_w_dual = _pack_dual_curve("W", r_sec, l_obs_w, l_sims_w, val_digits=2)

        ripley_dual_out[ds_id] = {
            "n_total": int(len(df)),
            "n_sample": int(n_rip),
            "n_simulations": n_sims_ripley,
            "bbox_km": [_clean(float(bx0), 2), _clean(float(by0), 2), _clean(float(bx1), 2), _clean(float(by1), 2)],
            "G_W": g_w_dual,
            "F_W": f_w_dual,
            "G_bbox": g_bbox_dual,
            "F_bbox": f_bbox_dual,
            "K_W": k_w_dual,
            "L_W": l_w_dual,
        }

        gf_out[ds_id] = {
            "G": [
                {
                    "r_km": g_w_dual["support_km"][i],
                    "obs": g_w_dual["obs"][i],
                    "theo": g_w_dual["median"][i],
                    "lo": g_w_dual["lo"][i],
                    "hi": g_w_dual["hi"][i],
                }
                for i in range(len(sup_g_w))
            ],
            "F": [
                {
                    "r_km": f_w_dual["support_km"][i],
                    "obs": f_w_dual["obs"][i],
                    "theo": f_w_dual["median"][i],
                    "lo": f_w_dual["lo"][i],
                    "hi": f_w_dual["hi"][i],
                }
                for i in range(len(sup_f_w))
            ],
        }
        sec_curves_out[ds_id] = {
            "K": [
                {
                    "pattern": ds_id,
                    "function": "K",
                    "r_km": _clean(float(r_sec[i]), 1),
                    "obs": k_w_dual["obs"][i],
                    "theo": _clean(float(math.pi * r_sec[i] ** 2), 1),
                    "lo": k_w_dual["lo"][i],
                    "hi": k_w_dual["hi"][i],
                    "edge_correction": "border",
                    "null_model": "CSR_homogeneo",
                }
                for i in range(len(r_sec))
            ],
            "L": [
                {
                    "pattern": ds_id,
                    "function": "L",
                    "r_km": _clean(float(r_sec[i]), 1),
                    "obs": l_w_dual["obs"][i],
                    "theo": _clean(float(r_sec[i]), 2),
                    "lo": l_w_dual["lo"][i],
                    "hi": l_w_dual["hi"][i],
                    "edge_correction": "border",
                    "null_model": "CSR_homogeneo",
                }
                for i in range(len(r_sec))
            ],
            "pcf": [
                {
                    "pattern": ds_id,
                    "function": "pcf",
                    "r_km": _clean(float(r_sec[i]), 1),
                    "obs": _clean(float(pcf_obs_w[i]), 3),
                    "theo": 1.0,
                    "lo": _clean(float(np.min(p_sims_w[:, i])), 3),
                    "hi": _clean(float(np.max(p_sims_w[:, i])), 3),
                    "edge_correction": "border",
                    "null_model": "CSR_homogeneo",
                }
                for i in range(len(r_sec))
            ],
        }

    # Global quadrat CSR comparison (50 km) from Part 1 baseline + alpha shape sample
    csr_comp_global = dict(prev_csr["csr_comparison"])
    if alpha_p90_geom is not None:
        alpha_pts = _uniform_points_in_geom(alpha_p90_geom, 1155, rng_csr)
        csr_comp_global["csr_alpha_p90_points"] = [[_clean(float(x), 2), _clean(float(y), 2)] for x, y in alpha_pts]
    csr_comp_global["by_dataset"] = csr_comp_ds

    _save_json(
        MENTOR_DIR / "csr_ann_gf.json",
        {
            "crs": "EPSG:9377",
            "units": "km",
            "csr_comparison": csr_comp_global,
            "ann_multiorder": ann_out,
            "gf_envelopes": gf_out,
            "second_order_curves": sec_curves_out,
            "ripley_dual": ripley_dual_out,
        },
    )

    # 6. HDBSCAN across all 7 datasets (mcs = 50, 100, 200; deterministic 8,000 cap for P3/P6_2)
    hdb_out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "min_samples": 15, "patterns": {}}
    for ds_id, df in datasets.items():
        work = _subsample_df(df, 8000 if len(df) > 12000 else len(df), seed_offset=30)
        coords = work[["x_km", "y_km"]].to_numpy(float)
        pp_arr = work["max_pp"].to_numpy(float)
        area_arr = work["area_tb"].to_numpy(float)
        dur_arr = work["duration_h_active"].to_numpy(float)

        runs: dict[str, Any] = {}
        primary_lbls = None
        for mcs in [50, 100, 200]:
            lbls = HDBSCAN(min_cluster_size=mcs, min_samples=15, copy=False).fit_predict(coords)
            if mcs == 100:
                primary_lbls = lbls
            cids = sorted([int(c) for c in np.unique(lbls) if c >= 0])
            clusters = []
            for cid in cids:
                m = lbls == cid
                cpts = coords[m]
                hull_g = MultiPoint(cpts).convex_hull
                clusters.append({
                    "cluster_id": cid,
                    "n_points": int(np.sum(m)),
                    "hull_area_km2": _clean(float(hull_g.area), 1),
                    "hull_rings": _geom_to_rings_km(hull_g, digits=2),
                    "max_pp_stats": _five_num(pp_arr[m]),
                    "area_tb_stats": _five_num(area_arr[m]),
                    "duration_stats": _five_num(dur_arr[m]),
                })
            n_noise = int(np.sum(lbls < 0))
            runs[str(mcs)] = {
                "min_cluster_size": mcs,
                "n_clusters": len(cids),
                "n_noise": n_noise,
                "noise_pct": _clean(100.0 * n_noise / len(lbls), 2),
                "clusters": clusters,
            }
        assert primary_lbls is not None
        hdb_out["patterns"][ds_id] = {
            "n_total": int(len(df)),
            "n_evaluated": int(len(work)),
            "runs": runs,
            "primary_mcs": 100,
            "primary_points": [
                [_clean(float(coords[i, 0]), 2), _clean(float(coords[i, 1]), 2), int(primary_lbls[i]), _clean(float(pp_arr[i]), 2)]
                for i in range(len(coords))
            ],
        }
    _save_json(MENTOR_DIR / "hdbscan_results.json", hdb_out)

    # 7. Marked Clustering & Spatial Regionalization across all 7 datasets (single linkage + KMeans + KNN(15))
    reg_out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "patterns": {}}
    for ds_id, df in datasets.items():
        # Deterministic subsample n = 3,500 for fast linkage + exact O(n^2) regionalization
        work = _subsample_df(df, 3500, seed_offset=40)
        coords = work[["x_km", "y_km"]].to_numpy(float)
        max_pp = work["max_pp"].to_numpy(float)
        mean_pp = work["mean_pp"].to_numpy(float)
        area_tb = work["area_tb"].to_numpy(float)
        dur = np.nan_to_num(work["duration_h_active"].to_numpy(float), nan=0.0)
        hvy = np.nan_to_num(work["hvy_prec_frac"].to_numpy(float), nan=0.0)

        X_full = StandardScaler().fit_transform(
            np.column_stack([coords[:, 0], coords[:, 1], np.log1p(max_pp), np.log1p(mean_pp), np.log1p(area_tb), dur, hvy])
        )
        pca = PCA(n_components=2, random_state=SEED)
        X_pca = pca.fit_transform(X_full)
        pca_exp_var = [_clean(float(v), 4) for v in pca.explained_variance_ratio_]
        X_sub = X_full[: min(1500, len(X_full))]
        pdist_sub = pdist(X_sub)
        coph = []
        Z_ward_sub = None
        for mname, lbl in [("ward", "Ward"), ("average", "Promedio (UPGMA)"), ("complete", "Completo"), ("single", "Simple")]:
            Z = linkage(X_sub, method=mname)
            r_c, _ = cophenet(Z, pdist_sub)
            coph.append({"method": lbl, "cophenetic_r": _clean(float(r_c), 4)})
            if mname == "ward":
                Z_ward_sub = Z
        assert Z_ward_sub is not None
        dend = dendrogram(Z_ward_sub, truncate_mode="lastp", p=30, no_plot=True)
        cut_k4_height = float(0.5 * (Z_ward_sub[-3, 2] + Z_ward_sub[-4, 2]))

        # Single full Ward linkage matrix -> fcluster for k=2..8!
        Z_full = linkage(X_full, method="ward")
        ward_sil = []
        ward_labels_k4 = None
        for k in range(2, 9):
            lbls = fcluster(Z_full, k, criterion="maxclust") - 1
            sil = float(silhouette_score(X_full, lbls, sample_size=min(3500, len(X_full)), random_state=SEED))
            ward_sil.append({"k": k, "silhouette": _clean(sil, 4)})
            if k == 4:
                ward_labels_k4 = lbls
        assert ward_labels_k4 is not None

        def _profiles(lbls: np.ndarray) -> list[dict[str, Any]]:
            profs = []
            for cid in sorted(np.unique(lbls).tolist()):
                m = lbls == cid
                profs.append({
                    "cluster_id": int(cid),
                    "n_points": int(np.sum(m)),
                    "mean_x_km": _clean(float(np.mean(coords[m, 0])), 1),
                    "mean_y_km": _clean(float(np.mean(coords[m, 1])), 1),
                    "mean_max_pp": _clean(float(np.mean(max_pp[m])), 2),
                    "median_area_tb": _clean(float(np.median(area_tb[m])), 1),
                    "mean_duration_h": _clean(float(np.mean(dur[m])), 2),
                })
            return profs

        km_sweep = []
        km_distortion_curve = []
        km_labels_k5 = None
        km_labels_by_k: dict[int, np.ndarray] = {}
        km_pca_by_k: dict[str, Any] = {}
        for k in range(1, 11):
            km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X_full)
            dist_val = float(np.mean(np.min(cdist(X_full, km.cluster_centers_, "euclidean"), axis=1)))
            if k <= 9:
                km_distortion_curve.append({
                    "k": k,
                    "distortion": _clean(dist_val, 4),
                    "inertia": _clean(float(km.inertia_), 1),
                })
            if k >= 2:
                sil = float(silhouette_score(X_full, km.labels_, sample_size=min(3500, len(X_full)), random_state=SEED))
                km_sweep.append({"k": k, "inertia": _clean(float(km.inertia_), 1), "silhouette": _clean(sil, 4)})
            if k in (3, 4, 5, 6):
                km_labels_by_k[k] = km.labels_
                sil_vals = silhouette_samples(X_full, km.labels_)
                cent_pca = pca.transform(km.cluster_centers_)
                centroids_pca = []
                sil_profiles = []
                for cid in range(k):
                    mask_c = km.labels_ == cid
                    c_sils = np.sort(sil_vals[mask_c])[::-1]
                    mean_c_sil = float(np.mean(c_sils)) if len(c_sils) > 0 else 0.0
                    neg_frac = float(np.mean(c_sils < 0.0)) if len(c_sils) > 0 else 0.0
                    centroids_pca.append({
                        "cluster_id": int(cid),
                        "pc1": _clean(float(cent_pca[cid, 0]), 3),
                        "pc2": _clean(float(cent_pca[cid, 1]), 3),
                        "n_points": int(np.sum(mask_c)),
                        "mean_sil": _clean(mean_c_sil, 4),
                        "neg_frac": _clean(neg_frac, 4),
                    })
                    n_prof = min(60, len(c_sils))
                    idx_p = np.linspace(0, len(c_sils) - 1, n_prof, dtype=int) if len(c_sils) > 0 else np.array([], dtype=int)
                    sil_profiles.append({
                        "cluster_id": int(cid),
                        "n_points": int(np.sum(mask_c)),
                        "mean_sil": _clean(mean_c_sil, 4),
                        "values": [_clean(float(c_sils[ii]), 3) for ii in idx_p],
                    })
                km_pca_by_k[str(k)] = {
                    "k": k,
                    "mean_silhouette": _clean(float(np.mean(sil_vals)), 4),
                    "distortion": _clean(dist_val, 4),
                    "inertia": _clean(float(km.inertia_), 1),
                    "centroids_pca": centroids_pca,
                    "silhouette_profiles": sil_profiles,
                }
            if k == 5:
                km_labels_k5 = km.labels_
        assert km_labels_k5 is not None
        pca_sample_idx = np.linspace(0, len(work) - 1, min(900, len(work)), dtype=int)
        km_pca_points = [
            [
                _clean(float(X_pca[ii, 0]), 3),
                _clean(float(X_pca[ii, 1]), 3),
                int(km_labels_by_k[3][ii]),
                int(km_labels_by_k[4][ii]),
                int(km_labels_by_k[5][ii]),
                int(km_labels_by_k[6][ii]),
            ]
            for ii in pca_sample_idx
        ]

        X_marks = StandardScaler().fit_transform(
            np.column_stack([np.log1p(max_pp), np.log1p(mean_pp), np.log1p(area_tb), dur, hvy])
        )
        reg_nsp = AgglomerativeClustering(n_clusters=6, linkage="ward").fit_predict(X_marks)
        knn_sens: list[dict[str, Any]] = []
        reg_sp = None
        knn_k8 = None
        knn_k25 = None

        def _reg_metrics(lbls: np.ndarray) -> dict[str, Any]:
            sil_m = float(silhouette_score(X_marks, lbls, sample_size=min(3500, len(lbls)), random_state=SEED))
            sil_xy = float(silhouette_score(coords, lbls, sample_size=min(3500, len(lbls)), random_state=SEED))
            within_rs = []
            profs = []
            for cid in sorted(np.unique(lbls).tolist()):
                m = lbls == cid
                cpts = coords[m]
                cx, cy = float(np.mean(cpts[:, 0])), float(np.mean(cpts[:, 1]))
                rs = math.sqrt(float(np.mean((cpts[:, 0] - cx) ** 2 + (cpts[:, 1] - cy) ** 2)))
                within_rs.append(rs)
                profs.append({
                    "cluster_id": int(cid),
                    "n_points": int(np.sum(m)),
                    "spatial_rs_km": _clean(rs, 1),
                    "mean_max_pp": _clean(float(np.mean(max_pp[m])), 2),
                    "median_area_tb": _clean(float(np.median(area_tb[m])), 1),
                    "mean_duration_h": _clean(float(np.mean(dur[m])), 2),
                })
            return {
                "silhouette_marks": _clean(sil_m, 4),
                "silhouette_space": _clean(sil_xy, 4),
                "mean_spatial_rs_km": _clean(float(np.mean(within_rs)), 1),
                "profiles": profs,
            }

        for k_nbr in [8, 15, 25]:
            wk = libpysal.weights.KNN.from_array(coords, k=k_nbr)
            lbl_k = AgglomerativeClustering(n_clusters=6, linkage="ward", connectivity=wk.sparse).fit_predict(X_marks)
            met_k = _reg_metrics(lbl_k)
            knn_sens.append({
                "k": k_nbr,
                "silhouette_marks": met_k["silhouette_marks"],
                "silhouette_space": met_k["silhouette_space"],
                "mean_spatial_rs_km": met_k["mean_spatial_rs_km"],
            })
            if k_nbr == 8:
                knn_k8 = lbl_k
            elif k_nbr == 15:
                reg_sp = lbl_k
            elif k_nbr == 25:
                knn_k25 = lbl_k
        assert reg_sp is not None and knn_k8 is not None and knn_k25 is not None

        reg_out["patterns"][ds_id] = {
            "n_total": int(len(df)),
            "n_evaluated": int(len(work)),
            "cophenetic": coph,
            "dendrogram": {
                "n_subsample": int(len(X_sub)),
                "p_leaves": 30,
                "cut_height_k4": _clean(cut_k4_height, 2),
                "icoord": [[_clean(float(v), 2) for v in seg] for seg in dend["icoord"]],
                "dcoord": [[_clean(float(v), 2) for v in seg] for seg in dend["dcoord"]],
            },
            "ward_silhouette": ward_sil,
            "ward_profiles_k4": _profiles(ward_labels_k4),
            "kmeans_sweep": km_sweep,
            "kmeans_profiles_k5": _profiles(km_labels_k5),
            "pca_explained_variance": pca_exp_var,
            "kmeans_distortion_curve": km_distortion_curve,
            "kmeans_pca_points": km_pca_points,
            "kmeans_pca_by_k": km_pca_by_k,
            "regionalization": {
                "k_regions": 6,
                "knn_neighbors": 15,
                "unconstrained": _reg_metrics(reg_nsp),
                "spatially_constrained": _reg_metrics(reg_sp),
                "knn_sensitivity": knn_sens,
            },
            "points": [
                [
                    _clean(float(coords[i, 0]), 2),
                    _clean(float(coords[i, 1]), 2),
                    int(ward_labels_k4[i]),
                    int(km_labels_k5[i]),
                    int(reg_nsp[i]),
                    int(reg_sp[i]),
                    int(knn_k8[i]),
                    int(knn_k25[i]),
                ]
                for i in range(len(work))
            ],
        }

    _save_json(MENTOR_DIR / "marked_clustering.json", reg_out)


def main() -> None:
    import sys
    tail_only = "--mentor-tail" in sys.argv
    fo_kde_only = "--only-fo-kde" in sys.argv
    t0 = time.perf_counter()
    datasets, catalog, exposure, win_km, countries_gdf, coast_gdf, admin_gdf = load_parametric_datasets()
    if fo_kde_only:
        _save_json(PARAM_DIR / "catalog.json", {"datasets": catalog})
        kde_summaries = compute_kde_all(datasets, win_km)
        compute_parametric_first_order(datasets, kde_summaries, win_km)
        print(f"Completed first-order + KDE/NW bundle in {time.perf_counter() - t0:.2f}s")
        return
    qstat_by_ds: dict[str, Any] | None = None
    if not tail_only:
        _save_json(PARAM_DIR / "catalog.json", {"datasets": catalog})
        kde_summaries = compute_kde_all(datasets, win_km)
        qstat_by_ds = compute_parametric_first_order(datasets, kde_summaries, win_km)
        compute_parametric_dbscan(datasets)
        compute_parametric_marked_temporal(datasets, exposure, float(win_km.area))
    compute_mentor_all(datasets, win_km, countries_gdf, coast_gdf, admin_gdf, tail_only=tail_only, qstat_by_ds=qstat_by_ds)
    print(f"Completed parametric bundle in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
