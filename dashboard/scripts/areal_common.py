"""Shared spatial areal base geometry, macro-regions, weights W, and aggregations for Chapters 11-18."""

from __future__ import annotations

import math
import pickle
import sys
import time
from pathlib import Path
from typing import Any

import esda
import geopandas as gpd
import libpysal
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import box
from shapely.ops import unary_union
from sklearn.preprocessing import StandardScaler

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from compute_parametric_bundle import (  # noqa: E402
    DATA_DIR,
    DATASET_IDS,
    REPO_ROOT,
    SEED,
    _clean,
    _geom_to_rings_km,
    _scale_geom_to_km,
    load_parametric_datasets,
)

BOUNDARIES_DIR = DATA_DIR / "boundaries"
AREAL_DIR = DATA_DIR / "areal"
MASK_CACHE_PATH = AREAL_DIR / "_mask_agg_cache_v2.pkl"
MCS_QC_PATH = REPO_ROOT / "data" / "interim" / "mcs_qc.parquet"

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

COVAR_KEYS = [
    "x_std",
    "y_std",
    "dist_coast_std",
    "is_maritime",
    "mean_duration_std",
    "log_area_tb_std",
]

COVAR_LABELS: dict[str, str] = {
    "const": "Intercepto (β₀)",
    "x_std": "Gradiente Este (x_km, std)",
    "y_std": "Gradiente Norte (y_km, std)",
    "dist_coast_std": "Distancia a la costa (km, std)",
    "is_maritime": "Sector marítimo (1 = mar, 0 = tierra)",
    "mean_duration_std": "Duración convectiva media (h, std)",
    "log_area_tb_std": "Log área nubosa media log(1 + area_tb, std)",
}


def safe_float(v: Any, fallback: float = 0.0, digits: int = 4) -> float:
    try:
        f = float(v)
        if not math.isfinite(f):
            return fallback
        return round(f, digits)
    except Exception:
        return fallback


def assert_all_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert_all_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            assert_all_finite(v, f"{path}[{i}]")
    elif isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"Non-finite float at {path}: {obj}")


def row_std_lag(w_obj: libpysal.weights.W, vec: np.ndarray) -> np.ndarray:
    """Compute spatial lag W*vec strictly under row-standardized weights (transform='r')."""
    if getattr(w_obj, "transform", None) != "r":
        w_obj.transform = "r"
    return np.asarray(w_obj.full()[0] @ vec, dtype=float)


def _bridge_islands(w: libpysal.weights.W, coords: np.ndarray) -> tuple[libpysal.weights.W, int]:
    """Connect any spatial islands symmetrically to their nearest polygon location so graph is connected."""
    raw_islands = len(w.islands)
    if raw_islands == 0:
        return w, 0
    neighbors = {k: list(v) for k, v in w.neighbors.items()}
    for isl in w.islands:
        dists = np.linalg.norm(coords - coords[isl], axis=1)
        dists[isl] = np.inf
        nearest = int(np.argmin(dists))
        if nearest not in neighbors[isl]:
            neighbors[isl].append(nearest)
        if isl not in neighbors[nearest]:
            neighbors[nearest].append(isl)
    w_new = libpysal.weights.W(neighbors)
    return w_new, raw_islands


def _build_weights_suite(gdf: gpd.GeoDataFrame, dist_band_km: float) -> dict[str, Any]:
    coords = np.column_stack(
        [gdf.geometry.representative_point().x.to_numpy(float), gdf.geometry.representative_point().y.to_numpy(float)]
    )

    w_queen_raw = libpysal.weights.Queen.from_dataframe(gdf, use_index=False, silence_warnings=True)
    w_queen, raw_q_islands = _bridge_islands(w_queen_raw, coords)

    w_rook_raw = libpysal.weights.Rook.from_dataframe(gdf, use_index=False, silence_warnings=True)
    w_rook, raw_r_islands = _bridge_islands(w_rook_raw, coords)

    w_knn4 = libpysal.weights.KNN.from_array(coords, k=4)
    w_knn8 = libpysal.weights.KNN.from_array(coords, k=8)

    w_dist_raw = libpysal.weights.DistanceBand.from_array(
        coords, threshold=dist_band_km, binary=True, silence_warnings=True
    )
    w_dist, raw_d_islands = _bridge_islands(w_dist_raw, coords)

    w_kernel = libpysal.weights.Kernel.from_array(
        coords, k=min(8, len(coords) - 1), fixed=False, function="triangular"
    )

    suite = {
        "queen": (w_queen, raw_q_islands),
        "rook": (w_rook, raw_r_islands),
        "knn4": (w_knn4, 0),
        "knn8": (w_knn8, 0),
        "dist": (w_dist, raw_d_islands),
        "kernel": (w_kernel, 0),
    }
    for _, (w_obj, _) in suite.items():
        w_obj.transform = "r"
    return {"suite": suite, "coords": coords}


def extract_unique_edges(w: libpysal.weights.W, coords: np.ndarray, max_edges: int = 2500) -> list[list[float]]:
    edges: list[list[float]] = []
    for i, nbrs in w.neighbors.items():
        x1, y1 = float(coords[i, 0]), float(coords[i, 1])
        for j in nbrs:
            if int(j) > int(i):
                x2, y2 = float(coords[int(j), 0]), float(coords[int(j), 1])
                edges.append([round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)])
                if len(edges) >= max_edges:
                    return edges
    return edges


def build_areal_base(cell_km: int = 20) -> dict[str, Any]:
    datasets, _catalog, _exp, win_km, countries_gdf, coast_gdf, _admin_gdf = load_parametric_datasets()

    deps_raw = gpd.read_file(BOUNDARIES_DIR / "departments_w_9377.geojson")
    deps_rows: list[dict[str, Any]] = []
    deps_geoms_km = []
    for _, r in deps_raw.iterrows():
        g_km = _scale_geom_to_km(r.geometry)
        pt = g_km.representative_point()
        dept_name = str(r["department"])
        macro = MACROREGION_BY_DEPT.get(dept_name, "Andes Occidentales")
        rings = _geom_to_rings_km(g_km, digits=2)
        deps_geoms_km.append(g_km)
        deps_rows.append(
            {
                "dept_id": str(r["dept_id"]),
                "department": dept_name,
                "country": str(r["country"]),
                "macroregion": macro,
                "area_km2": _clean(float(r["area_km2"]), 2),
                "x_km": _clean(float(pt.x), 2),
                "y_km": _clean(float(pt.y), 2),
                "rings": rings,
            }
        )
    deps_gdf = gpd.GeoDataFrame(deps_rows, geometry=deps_geoms_km)

    land_union = _scale_geom_to_km(unary_union(countries_gdf.to_crs(9377).geometry))
    coast_union = _scale_geom_to_km(unary_union(coast_gdf.to_crs(9377).geometry))

    minx, miny, maxx, maxy = win_km.bounds
    xs = np.arange(minx, maxx, cell_km)
    ys = np.arange(miny, maxy, cell_km)

    grid_rows: list[dict[str, Any]] = []
    grid_geoms = []
    index_lookup: dict[tuple[int, int], int] = {}
    dept_anchors = np.array([[d["x_km"], d["y_km"]] for d in deps_rows], dtype=float)

    for i, x0 in enumerate(xs):
        for j, y0 in enumerate(ys):
            inter = win_km.intersection(box(float(x0), float(y0), float(x0 + cell_km), float(y0 + cell_km)))
            if inter.is_empty or inter.area < 10.0:
                continue
            pt = inter.representative_point()
            rings = _geom_to_rings_km(inter, digits=2)
            if not rings:
                continue

            # Assign containing department / macroregion
            matched_dept_idx = None
            for di, dg in enumerate(deps_geoms_km):
                if dg.contains(pt):
                    matched_dept_idx = di
                    break
            if matched_dept_idx is None:
                # Fallback to largest overlap or nearest interior department coordinate
                best_area = -1.0
                for di, dg in enumerate(deps_geoms_km):
                    ov = inter.intersection(dg).area
                    if ov > best_area:
                        best_area = ov
                        matched_dept_idx = di
                if matched_dept_idx is None or best_area <= 0.0:
                    matched_dept_idx = int(np.argmin(np.linalg.norm(dept_anchors - np.array([pt.x, pt.y]), axis=1)))

            d_meta = deps_rows[matched_dept_idx]
            dist_coast = float(pt.distance(coast_union))
            is_mar = 0 if land_union.contains(pt) else 1

            idx = len(grid_rows)
            index_lookup[(i, j)] = idx
            grid_geoms.append(inter)
            grid_rows.append(
                {
                    "cell_id": f"c_{i}_{j}",
                    "area_km2": _clean(float(inter.area), 2),
                    "x_km": _clean(float(pt.x), 2),
                    "y_km": _clean(float(pt.y), 2),
                    "dist_coast_km": _clean(dist_coast, 2),
                    "is_maritime": int(is_mar),
                    "dept_id": d_meta["dept_id"],
                    "department": d_meta["department"],
                    "macroregion": d_meta["macroregion"],
                    "rings": rings,
                }
            )

    grid_gdf = gpd.GeoDataFrame(grid_rows, geometry=grid_geoms)

    dept_weights = _build_weights_suite(deps_gdf, dist_band_km=180.0)
    grid_weights = _build_weights_suite(grid_gdf, dist_band_km=60.0)

    # Sub-pixel 5x5 km lattice inside W for high-accuracy vectorized polygon-mask overlay
    pix_res_km = 5.0
    pix_area_km2 = pix_res_km * pix_res_km
    px_coords = np.arange(minx + pix_res_km * 0.5, maxx, pix_res_km)
    py_coords = np.arange(miny + pix_res_km * 0.5, maxy, pix_res_km)
    gx, gy = np.meshgrid(px_coords, py_coords)
    raw_pts = shapely.points(gx.ravel(), gy.ravel())

    tree_c = shapely.STRtree(grid_gdf.geometry.to_numpy())
    pi_c, ci_hit = tree_c.query(raw_pts, predicate="within")
    cell_of_raw = np.full(len(raw_pts), -1, dtype=np.int32)
    cell_of_raw[pi_c] = ci_hit
    keep_mask = cell_of_raw >= 0
    pts_w = raw_pts[keep_mask]
    c_pix_map = cell_of_raw[keep_mask]
    pix_xy_w = np.column_stack([gx.ravel()[keep_mask], gy.ravel()[keep_mask]])

    tree_d = shapely.STRtree(deps_gdf.geometry.to_numpy())
    pi_d, di_hit = tree_d.query(pts_w, predicate="within")
    d_pix_map = np.full(len(pts_w), -1, dtype=np.int32)
    d_pix_map[pi_d] = di_hit
    missing_d = np.where(d_pix_map < 0)[0]
    if len(missing_d) > 0:
        # Fallback to cell's assigned department (already matched to polygon overlap / nearest centroid)
        dept_id_to_idx = {str(r["dept_id"]): idx for idx, r in enumerate(deps_rows)}
        for mp in missing_d:
            cell_dept_id = str(grid_rows[int(c_pix_map[mp])]["dept_id"])
            d_pix_map[mp] = dept_id_to_idx.get(cell_dept_id, 0)

    c_pix_cnt = np.bincount(c_pix_map, minlength=len(grid_rows)).astype(float)
    d_pix_cnt = np.bincount(d_pix_map, minlength=len(deps_rows)).astype(float)
    pt_tree = shapely.STRtree(pts_w)

    return {
        "datasets": datasets,
        "cell_km": cell_km,
        "minx": float(minx),
        "miny": float(miny),
        "index_lookup": index_lookup,
        "deps_gdf": deps_gdf,
        "deps_rows": deps_rows,
        "grid_gdf": grid_gdf,
        "grid_rows": grid_rows,
        "dept_weights": dept_weights,
        "grid_weights": grid_weights,
        "pix_res_km": pix_res_km,
        "pix_area_km2": pix_area_km2,
        "pts_w": pts_w,
        "pt_tree": pt_tree,
        "pix_xy_w": pix_xy_w,
        "c_pix_map": c_pix_map,
        "d_pix_map": d_pix_map,
        "c_pix_cnt": c_pix_cnt,
        "d_pix_cnt": d_pix_cnt,
    }


def load_mcs_masks_km() -> dict[str, Any]:
    """Read and project all 108,484 MCS geometry masks from data/interim/mcs_qc.parquet to EPSG:9377 km."""
    t0 = time.perf_counter()
    qc = pd.read_parquet(
        MCS_QC_PATH,
        columns=["track_id", "polygon_id", "geometry", "max_pp", "area_tb", "total_duration"],
    )
    geoms_m = gpd.GeoSeries.from_wkt(qc["geometry"], crs=4326).to_crs(9377).to_numpy()
    geoms_km = shapely.transform(geoms_m, lambda arr: arr / 1000.0)
    areas_km2 = shapely.area(geoms_km).astype(float)
    track_ids = qc["track_id"].astype(str).to_numpy()
    poly_ids = qc["polygon_id"].astype(str).to_numpy()
    key_to_row = {(str(t), str(p)): idx for idx, (t, p) in enumerate(zip(track_ids, poly_ids))}

    track_groups: dict[str, list[int]] = {}
    for idx, t in enumerate(track_ids):
        track_groups.setdefault(str(t), []).append(idx)

    print(
        f"[areal_common] Loaded & projected {len(geoms_km):,} geometry masks from {MCS_QC_PATH.name} "
        f"in {time.perf_counter()-t0:.2f}s",
        flush=True,
    )
    return {
        "geoms_km": geoms_km,
        "areas_km2": areas_km2,
        "track_ids": track_ids,
        "poly_ids": poly_ids,
        "key_to_row": key_to_row,
        "track_groups": track_groups,
        "max_pp": np.nan_to_num(qc["max_pp"].to_numpy(float), nan=0.0),
        "area_tb": np.nan_to_num(qc["area_tb"].to_numpy(float), nan=0.0),
        "total_duration": np.nan_to_num(qc["total_duration"].to_numpy(float), nan=5.0),
    }


_MASK_DEFINITIONS: dict[str, str] = {
    "P1": "Máscara poligonal exacta (columna geometry) del primer paso horario por trayectoria (n = 11.531 polígonos).",
    "P2": "Máscara poligonal exacta (columna geometry) del último paso horario por trayectoria (n = 11.531 polígonos).",
    "P3": "Todas las máscaras poligonales horarias (columna geometry) del catálogo lagrangiano 2001–2020 (n = 108.484 polígonos).",
    "P4": "Máscara poligonal exacta (columna geometry) en el instante de máxima precipitación max_pp por sistema (n = 11.531 polígonos).",
    "P5": "Máscara poligonal exacta (columna geometry) en la hora de máxima extensión nubosa area_tb por sistema (n = 11.531 polígonos).",
    "P6_1": "Envolventes convexas horarias del escudo nuboso frío (columna geometry) en fase madura del ciclo de vida normalizado 1/3 ≤ p < 2/3 (n = 32.720 polígonos).",
    "P6_2": "Máscaras poligonales horarias (columna geometry) de sistemas longevos >= 15 h (n = 21.561 polígonos).",
}


def aggregate_areal_dataset(
    df: pd.DataFrame,
    base: dict[str, Any],
    ds_id: str = "P1",
    mask_bank: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Aggregate MCS polygon masks (`geometry`) onto both 24 GADM departments and 775 20x20 km cells."""
    if mask_bank is None:
        mask_bank = load_mcs_masks_km()

    grid_rows = base["grid_rows"]
    deps_gdf: gpd.GeoDataFrame = base["deps_gdf"]
    n_cells = len(grid_rows)
    n_depts = len(deps_gdf)
    n_pix = len(base["pts_w"])
    pt_tree = base["pt_tree"]
    c_pix_map = base["c_pix_map"]
    d_pix_map = base["d_pix_map"]
    c_pix_cnt = base["c_pix_cnt"]
    d_pix_cnt = base["d_pix_cnt"]
    pix_res_km = float(base["pix_res_km"])
    pix_area_km2 = float(base["pix_area_km2"])
    areas_cell = np.array([r["area_km2"] for r in grid_rows], dtype=float)
    areas_dept = deps_gdf["area_km2"].to_numpy(float)

    max_pp_df = np.nan_to_num(df["max_pp"].to_numpy(float), nan=0.0)
    dur_col = (
        "duration_h_active"
        if "duration_h_active" in df.columns
        else ("total_duration" if "total_duration" in df.columns else ("duration" if "duration" in df.columns else None))
    )
    if dur_col is not None:
        dur_raw = df[dur_col].to_numpy(float)
        dur_df = np.nan_to_num(dur_raw, nan=float(np.nanmedian(dur_raw)))
    else:
        dur_df = np.full(len(df), 5.0, dtype=float)
    atb_raw = np.nan_to_num(df["area_tb"].to_numpy(float), nan=0.0)
    log_atb_df = np.log1p(np.maximum(0.0, atb_raw))
    p90_thr = float(np.quantile(max_pp_df, 0.90))

    pix_hits_cell = np.zeros(n_cells, dtype=float)
    p90_hits_cell = np.zeros(n_cells, dtype=float)
    pp_sum_cell = np.zeros(n_cells, dtype=float)
    dur_sum_cell = np.zeros(n_cells, dtype=float)
    atb_sum_cell = np.zeros(n_cells, dtype=float)
    mask_hits_cell = np.zeros(n_cells, dtype=int)

    pix_hits_dept = np.zeros(n_depts, dtype=float)
    p90_hits_dept = np.zeros(n_depts, dtype=float)
    pp_sum_dept = np.zeros(n_depts, dtype=float)
    dur_sum_dept = np.zeros(n_depts, dtype=float)
    atb_sum_dept = np.zeros(n_depts, dtype=float)
    mask_hits_dept = np.zeros(n_depts, dtype=int)

    total_cell_mask_pairs = 0
    total_dept_mask_pairs = 0
    geoms_all = mask_bank["geoms_km"]

    sample_masks: list[dict[str, Any]] = []
    n_units_total = len(df)

    key_to_row = mask_bank["key_to_row"]
    sel_rows = np.array(
        [key_to_row[(str(t), str(p))] for t, p in zip(df["track_id"], df["polygon_id"])],
        dtype=np.int64,
    )
    geoms_ds = geoms_all[sel_rows]
    mask_areas_arr = mask_bank["areas_km2"][sel_rows]
    chunk_size = 4000
    for start in range(0, n_units_total, chunk_size):
        end = min(n_units_total, start + chunk_size)
        mi_loc, pi = pt_tree.query(geoms_ds[start:end], predicate="contains")
        if len(mi_loc) == 0:
            continue
        mi = mi_loc.astype(np.int64) + start
        is_p90 = (max_pp_df[mi] >= p90_thr).astype(float)

        ci = c_pix_map[pi]
        pix_hits_cell += np.bincount(ci, minlength=n_cells)
        p90_hits_cell += np.bincount(ci, weights=is_p90, minlength=n_cells)
        pp_sum_cell += np.bincount(ci, weights=max_pp_df[mi], minlength=n_cells)
        dur_sum_cell += np.bincount(ci, weights=dur_df[mi], minlength=n_cells)
        atb_sum_cell += np.bincount(ci, weights=log_atb_df[mi], minlength=n_cells)
        pairs_c = np.unique(mi_loc.astype(np.int64) * n_cells + ci.astype(np.int64))
        total_cell_mask_pairs += len(pairs_c)
        mask_hits_cell += np.bincount((pairs_c % n_cells).astype(np.int64), minlength=n_cells)

        di = d_pix_map[pi]
        pix_hits_dept += np.bincount(di, minlength=n_depts)
        p90_hits_dept += np.bincount(di, weights=is_p90, minlength=n_depts)
        pp_sum_dept += np.bincount(di, weights=max_pp_df[mi], minlength=n_depts)
        dur_sum_dept += np.bincount(di, weights=dur_df[mi], minlength=n_depts)
        atb_sum_dept += np.bincount(di, weights=log_atb_df[mi], minlength=n_depts)
        pairs_d = np.unique(mi_loc.astype(np.int64) * n_depts + di.astype(np.int64))
        total_dept_mask_pairs += len(pairs_d)
        mask_hits_dept += np.bincount((pairs_d % n_depts).astype(np.int64), minlength=n_depts)

    # Sample 12 real geometry masks across size tiers
    order = np.argsort(mask_areas_arr)
    pick_quants = [
        ("compact", [0.15, 0.20, 0.25, 0.30]),
        ("median", [0.46, 0.49, 0.52, 0.55]),
        ("large", [0.90, 0.94, 0.97, 0.99]),
    ]
    tids_arr = df["track_id"].astype(str).to_numpy()
    for tier, qs in pick_quants:
        for q in qs:
            row_pos = int(order[min(n_units_total - 1, max(0, int(q * (n_units_total - 1))))])
            simp = geoms_ds[row_pos].simplify(1.5, preserve_topology=True)
            rings = _geom_to_rings_km(simp, digits=1)
            if rings:
                tid_s = str(tids_arr[row_pos])
                sample_masks.append(
                    {
                        "id": f"mask_{tid_s}_{row_pos}",
                        "track_id": tid_s,
                        "tier": tier,
                        "area_km2": safe_float(mask_areas_arr[row_pos], 0.0, 1),
                        "max_pp": safe_float(max_pp_df[row_pos], 0.0, 2),
                        "duration_h": safe_float(dur_df[row_pos], 0.0, 1),
                        "rings": rings,
                    }
                )

    # Cell-level areal variables from polygon-mask overlay
    cov_equiv_cell = pix_hits_cell / np.maximum(c_pix_cnt, 1.0)
    mask_area_cell = cov_equiv_cell * areas_cell
    cov_pct_cell = (100.0 * cov_equiv_cell) / max(n_units_total, 1)
    log_cov_cell = np.log1p(cov_equiv_cell)
    p90_cov_cell = p90_hits_cell / np.maximum(c_pix_cnt, 1.0)

    global_med_pp = float(np.median(max_pp_df)) if len(max_pp_df) else 1.0
    global_mean_dur = float(np.mean(dur_df)) if len(dur_df) else 5.0
    global_mean_latb = float(np.mean(log_atb_df)) if len(log_atb_df) else 7.0

    raw_mean_pp_cell = np.where(pix_hits_cell > 0, pp_sum_cell / np.maximum(pix_hits_cell, 1.0), np.nan)
    imp_mean_pp_cell = np.where(pix_hits_cell > 0, pp_sum_cell / np.maximum(pix_hits_cell, 1.0), global_med_pp)
    imp_dur_cell = np.where(pix_hits_cell > 0, dur_sum_cell / np.maximum(pix_hits_cell, 1.0), global_mean_dur)
    imp_latb_cell = np.where(pix_hits_cell > 0, atb_sum_cell / np.maximum(pix_hits_cell, 1.0), global_mean_latb)

    cell_df = pd.DataFrame(
        {
            "cell_id": [r["cell_id"] for r in grid_rows],
            "area_km2": areas_cell,
            "x_km": [r["x_km"] for r in grid_rows],
            "y_km": [r["y_km"] for r in grid_rows],
            "dist_coast_km": [r["dist_coast_km"] for r in grid_rows],
            "is_maritime": [float(r["is_maritime"]) for r in grid_rows],
            "dept_id": [r["dept_id"] for r in grid_rows],
            "department": [r["department"] for r in grid_rows],
            "macroregion": [r["macroregion"] for r in grid_rows],
            "mask_hits": mask_hits_cell,
            "mask_area_km2": mask_area_cell,
            "mask_cov_equiv": cov_equiv_cell,
            "mask_cov_pct": cov_pct_cell,
            "log_cov": log_cov_cell,
            "extreme_p90_cov": p90_cov_cell,
            "mean_max_pp": imp_mean_pp_cell,
            "mean_max_pp_active": raw_mean_pp_cell,
            "mean_duration_h": imp_dur_cell,
            "log_area_tb": imp_latb_cell,
        }
    )

    raw_cov_map = {
        "x_std": "x_km",
        "y_std": "y_km",
        "dist_coast_std": "dist_coast_km",
        "mean_duration_std": "mean_duration_h",
        "log_area_tb_std": "log_area_tb",
    }
    scaler = StandardScaler()
    scaled_mat = scaler.fit_transform(
        cell_df[[raw_cov_map[k] for k in ["x_std", "y_std", "dist_coast_std", "mean_duration_std", "log_area_tb_std"]]]
    )
    for col_idx, skey in enumerate(["x_std", "y_std", "dist_coast_std", "mean_duration_std", "log_area_tb_std"]):
        cell_df[skey] = scaled_mat[:, col_idx]

    cov_stats = {
        skey: {
            "raw_col": raw_cov_map[skey],
            "mean": safe_float(m, 0.0, 4),
            "std": safe_float(s, 1.0, 4),
        }
        for skey, m, s in zip(
            ["x_std", "y_std", "dist_coast_std", "mean_duration_std", "log_area_tb_std"],
            scaler.mean_,
            scaler.scale_,
        )
    }

    # Department-level areal variables from polygon-mask overlay
    cov_equiv_dept = pix_hits_dept / np.maximum(d_pix_cnt, 1.0)
    mask_area_dept = cov_equiv_dept * areas_dept
    cov_pct_dept = (100.0 * cov_equiv_dept) / max(n_units_total, 1)
    log_cov_dept = np.log1p(cov_equiv_dept)
    mean_pp_dept = np.where(pix_hits_dept > 0, pp_sum_dept / np.maximum(pix_hits_dept, 1.0), global_med_pp)

    dept_df = deps_gdf.drop(columns=["geometry", "rings"]).copy()
    dept_df["mask_hits"] = mask_hits_dept
    dept_df["mask_area_km2"] = mask_area_dept
    dept_df["mask_cov_equiv"] = cov_equiv_dept
    dept_df["mask_cov_pct"] = cov_pct_dept
    dept_df["log_cov"] = log_cov_dept
    dept_df["mean_max_pp"] = mean_pp_dept

    w_q_grid, _ = base["grid_weights"]["suite"]["queen"]
    w_q_grid.transform = "r"
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mi_mask = float(esda.Moran(log_cov_cell, w_q_grid, permutations=0).I)

    rank_mask_order = np.argsort(-cov_equiv_dept)
    dept_ranking = []
    for rk_idx, di in enumerate(rank_mask_order, start=1):
        dept_ranking.append(
            {
                "dept_id": str(dept_df.iloc[di]["dept_id"]),
                "department": str(dept_df.iloc[di]["department"]),
                "macroregion": str(dept_df.iloc[di]["macroregion"]),
                "area_km2": safe_float(dept_df.iloc[di]["area_km2"], 0.0, 1),
                "mask_hits": int(mask_hits_dept[di]),
                "mask_area_km2": safe_float(mask_area_dept[di], 0.0, 1),
                "mask_cov_equiv": safe_float(cov_equiv_dept[di], 0.0, 2),
                "mask_cov_pct": safe_float(cov_pct_dept[di], 0.0, 2),
                "mean_max_pp": safe_float(mean_pp_dept[di], 0.0, 2),
                "rank_mask": int(rk_idx),
            }
        )

    qs_area = np.quantile(mask_areas_arr, [0.0, 0.25, 0.50, 0.75, 1.0]) if len(mask_areas_arr) else np.zeros(5)
    mask_stats = {
        "geometry_source": "data/interim/mcs_qc.parquet (columna geometry, WKT EPSG:4326 → EPSG:9377)",
        "n_masks": int(n_units_total),
        "mask_definition": _MASK_DEFINITIONS.get(ds_id, _MASK_DEFINITIONS["P1"]),
        "subpixel_resolution_km": pix_res_km,
        "min_area_km2": safe_float(qs_area[0], 0.0, 1),
        "q25_area_km2": safe_float(qs_area[1], 0.0, 1),
        "median_area_km2": safe_float(qs_area[2], 0.0, 1),
        "q75_area_km2": safe_float(qs_area[3], 0.0, 1),
        "max_area_km2": safe_float(qs_area[4], 0.0, 1),
        "avg_cells_per_mask": safe_float(total_cell_mask_pairs / max(n_units_total, 1), 0.0, 2),
        "avg_depts_per_mask": safe_float(total_dept_mask_pairs / max(n_units_total, 1), 0.0, 2),
        "moran_mask_cov": safe_float(mi_mask, 0.0, 4),
        "dept_ranking": dept_ranking,
    }

    return {
        "cell_df": cell_df,
        "dept_df": dept_df,
        "cov_stats": cov_stats,
        "p90_thr": safe_float(p90_thr, 0.0, 3),
        "n_masks": int(n_units_total),
        "n_cells": int(n_cells),
        "n_depts": int(n_depts),
        "n_active_cells": int(np.sum(pix_hits_cell > 0)),
        "mask_stats": mask_stats,
        "sample_masks": sample_masks,
    }


def load_or_build_mask_aggregations(base: dict[str, Any], force: bool = False) -> dict[str, dict[str, Any]]:
    """Build or load cached geometry-mask aggregations for all 7 datasets P1–P6.2."""
    if not force and MASK_CACHE_PATH.exists():
        with MASK_CACHE_PATH.open("rb") as fh:
            return pickle.load(fh)

    t0 = time.perf_counter()
    mask_bank = load_mcs_masks_km()
    aggs: dict[str, dict[str, Any]] = {}
    for ds_id in DATASET_IDS:
        t_ds = time.perf_counter()
        aggs[ds_id] = aggregate_areal_dataset(base["datasets"][ds_id], base, ds_id=ds_id, mask_bank=mask_bank)
        ms = aggs[ds_id]["mask_stats"]
        print(
            f"  [mask_overlay] {ds_id}: median_area={ms['median_area_km2']:.0f} km², "
            f"cells/mask={ms['avg_cells_per_mask']:.1f}, "
            f"Moran(mask)={ms['moran_mask_cov']:.3f} ({time.perf_counter()-t_ds:.2f}s)",
            flush=True,
        )

    AREAL_DIR.mkdir(parents=True, exist_ok=True)
    with MASK_CACHE_PATH.open("wb") as fh:
        pickle.dump(aggs, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"[areal_common] Cached 7-dataset mask aggregations in {time.perf_counter()-t0:.2f}s", flush=True)
    return aggs


def compute_normalized_lifecycle_spatial(
    base: dict[str, Any],
    mask_bank: dict[str, Any] | None = None,
    n_years: float = 20.0,
) -> dict[str, Any]:
    """Compute normalized life-cycle progress p_{j,i}, extensive/intensive metrics, and dual-support spatial fields."""
    if mask_bank is None:
        mask_bank = load_mcs_masks_km()

    df = base["datasets"]["P3"].copy()
    p_norm = df["p_norm"].to_numpy(float)
    phase_arr = df["lifecycle_phase"].astype(str).to_numpy()
    phases = ("initial", "mature", "final")
    phase_labels = {
        "initial": "Inicial (0 ≤ p < 1/3)",
        "mature": "Madura (1/3 ≤ p < 2/3; P6.1)",
        "final": "Final (2/3 ≤ p ≤ 1)",
    }

    def _stats_arr(arr: np.ndarray) -> dict[str, float]:
        clean = arr[np.isfinite(arr)]
        if len(clean) == 0:
            return {"q25": 0.0, "median": 0.0, "q75": 0.0, "mean": 0.0}
        q25, med, q75 = np.percentile(clean, [25, 50, 75])
        return {
            "q25": safe_float(q25, 0.0, 2),
            "median": safe_float(med, 0.0, 2),
            "q75": safe_float(q75, 0.0, 2),
            "mean": safe_float(np.mean(clean), 0.0, 2),
        }

    phase_summary: list[dict[str, Any]] = []
    for ph in phases:
        sub = df[phase_arr == ph]
        phase_summary.append(
            {
                "phase": ph,
                "label": phase_labels[ph],
                "n_steps": int(len(sub)),
                "n_tracks": int(sub["track_id"].nunique()),
                "share_pct": safe_float(100.0 * len(sub) / max(len(df), 1), 0.0, 2),
                "area_tb_km2": _stats_arr(sub["area_tb"].to_numpy(float)),
                "volumen_max_pp": _stats_arr(sub["volumen_max_pp"].to_numpy(float)),
                "volumen_mean_pp": _stats_arr(sub["volumen_mean_pp"].to_numpy(float)),
                "max_pp_mmh": _stats_arr(sub["max_pp"].to_numpy(float)),
                "mean_pp_mmh": _stats_arr(sub["mean_pp"].to_numpy(float)),
                "hvy_prec_frac": {
                    k: safe_float(v, 0.0, 4) for k, v in _stats_arr(sub["hvy_prec_frac"].to_numpy(float)).items()
                },
            }
        )

    # Support II: exact hourly convex hull intersections onto 775 cells and 24 GADM units
    grid_rows = base["grid_rows"]
    deps_rows = base["deps_rows"]
    n_cells = len(grid_rows)
    n_depts = len(deps_rows)
    pt_tree = base["pt_tree"]
    c_pix_map = base["c_pix_map"]
    d_pix_map = base["d_pix_map"]
    key_to_row = mask_bank["key_to_row"]
    geoms_all = mask_bank["geoms_km"]

    sel_rows = np.array(
        [key_to_row[(str(t), str(p))] for t, p in zip(df["track_id"], df["polygon_id"])],
        dtype=np.int64,
    )
    geoms_all_ds = geoms_all[sel_rows]

    ph_to_idx = {"initial": 0, "mature": 1, "final": 2}
    ph_idx_arr = np.array([ph_to_idx[x] for x in phase_arr], dtype=np.int64)

    hits_cell_s2 = np.zeros((3, n_cells), dtype=float)
    psum_cell_s2 = np.zeros(n_cells, dtype=float)
    hits_dept_s2 = np.zeros((3, n_depts), dtype=float)
    psum_dept_s2 = np.zeros(n_depts, dtype=float)

    chunk_size = 4000
    n_total = len(df)
    for start in range(0, n_total, chunk_size):
        end = min(n_total, start + chunk_size)
        mi_loc, pi = pt_tree.query(geoms_all_ds[start:end], predicate="contains")
        if len(mi_loc) == 0:
            continue
        mi_loc64 = mi_loc.astype(np.int64)

        pairs_c = np.unique(mi_loc64 * n_cells + c_pix_map[pi].astype(np.int64))
        u_mc = (pairs_c // n_cells).astype(np.int64) + start
        u_c = (pairs_c % n_cells).astype(np.int64)
        psum_cell_s2 += np.bincount(u_c, weights=p_norm[u_mc], minlength=n_cells)
        for p_k in (0, 1, 2):
            msk = ph_idx_arr[u_mc] == p_k
            if np.any(msk):
                hits_cell_s2[p_k] += np.bincount(u_c[msk], minlength=n_cells)

        pairs_d = np.unique(mi_loc64 * n_depts + d_pix_map[pi].astype(np.int64))
        u_md = (pairs_d // n_depts).astype(np.int64) + start
        u_d = (pairs_d % n_depts).astype(np.int64)
        psum_dept_s2 += np.bincount(u_d, weights=p_norm[u_md], minlength=n_depts)
        for p_k in (0, 1, 2):
            msk = ph_idx_arr[u_md] == p_k
            if np.any(msk):
                hits_dept_s2[p_k] += np.bincount(u_d[msk], minlength=n_depts)

    tot_cell_s2 = np.sum(hits_cell_s2, axis=0)
    pbar_cell_s2 = np.where(tot_cell_s2 > 0, psum_cell_s2 / np.maximum(tot_cell_s2, 1.0), 0.5)
    tot_dept_s2 = np.sum(hits_dept_s2, axis=0)
    pbar_dept_s2 = np.where(tot_dept_s2 > 0, psum_dept_s2 / np.maximum(tot_dept_s2, 1.0), 0.5)

    # Support I: centroids mapped to the same 775 20x20 km cells and 24 GADM units
    xs = df["x_km"].to_numpy(float)
    ys = df["y_km"].to_numpy(float)
    ix = np.floor((xs - float(base["minx"])) / float(base["cell_km"])).astype(int)
    iy = np.floor((ys - float(base["miny"])) / float(base["cell_km"])).astype(int)
    lookup = base["index_lookup"]
    cell_of_pt = np.array([lookup.get((int(a), int(b)), -1) for a, b in zip(ix, iy)], dtype=np.int64)

    hits_cell_s1 = np.zeros((3, n_cells), dtype=float)
    psum_cell_s1 = np.zeros(n_cells, dtype=float)
    valid_pt = cell_of_pt >= 0
    if np.any(valid_pt):
        vc = cell_of_pt[valid_pt]
        vp = p_norm[valid_pt]
        vph = ph_idx_arr[valid_pt]
        psum_cell_s1 += np.bincount(vc, weights=vp, minlength=n_cells)
        for p_k in (0, 1, 2):
            msk = vph == p_k
            if np.any(msk):
                hits_cell_s1[p_k] += np.bincount(vc[msk], minlength=n_cells)
    tot_cell_s1 = np.sum(hits_cell_s1, axis=0)

    # Spatial Moran's I on cell-wise mean normalized progress p_bar in Support II
    import warnings
    w_q_grid, _ = base["grid_weights"]["suite"]["queen"]
    w_q_grid.transform = "r"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mi_pbar = esda.Moran(pbar_cell_s2, w_q_grid, permutations=999)

    grid_out: list[dict[str, Any]] = []
    for i, r in enumerate(grid_rows):
        tot2 = float(tot_cell_s2[i])
        dom_idx = int(np.argmax(hits_cell_s2[:, i])) if tot2 > 0 else 1
        pbar1 = float(psum_cell_s1[i] / tot_cell_s1[i]) if tot_cell_s1[i] > 0 else None
        grid_out.append(
            {
                "cell_id": r["cell_id"],
                "macroregion": r["macroregion"],
                "s2_ann_total": safe_float(tot2 / n_years, 0.0, 2),
                "s2_ann_initial": safe_float(hits_cell_s2[0, i] / n_years, 0.0, 2),
                "s2_ann_mature": safe_float(hits_cell_s2[1, i] / n_years, 0.0, 2),
                "s2_ann_final": safe_float(hits_cell_s2[2, i] / n_years, 0.0, 2),
                "s2_p_bar": safe_float(pbar_cell_s2[i], 0.5, 4),
                "s2_dominant": phases[dom_idx],
                "s1_ann_total": safe_float(tot_cell_s1[i] / n_years, 0.0, 2),
                "s1_p_bar": safe_float(pbar1, 0.5, 4) if pbar1 is not None else None,
            }
        )

    dept_out: list[dict[str, Any]] = []
    for di, d in enumerate(deps_rows):
        tot2 = float(tot_dept_s2[di])
        dept_out.append(
            {
                "dept_id": d["dept_id"],
                "department": d["department"],
                "macroregion": d["macroregion"],
                "s2_ann_total": safe_float(tot2 / n_years, 0.0, 2),
                "s2_ann_initial": safe_float(hits_dept_s2[0, di] / n_years, 0.0, 2),
                "s2_ann_mature": safe_float(hits_dept_s2[1, di] / n_years, 0.0, 2),
                "s2_ann_final": safe_float(hits_dept_s2[2, di] / n_years, 0.0, 2),
                "s2_p_bar": safe_float(pbar_dept_s2[di], 0.5, 4),
            }
        )

    # Macroregion comparison Support I vs Support II
    macro_order = ["Pacífico–Chocó", "Caribe–Bajo Magdalena", "Andes Occidentales", "Andes Orientales", "Sector Marítimo"]
    cell_macros = np.array([r["macroregion"] for r in grid_rows], dtype=object)
    macro_summary: list[dict[str, Any]] = []
    for mname in macro_order:
        cmask = cell_macros == mname
        n_m = int(np.sum(cmask))
        s2_h = hits_cell_s2[:, cmask]
        s1_h = hits_cell_s1[:, cmask]
        s2_tot = float(np.sum(s2_h))
        s1_tot = float(np.sum(s1_h))
        s2_pbar_m = float(np.sum(psum_cell_s2[cmask]) / max(s2_tot, 1.0))
        s1_pbar_m = float(np.sum(psum_cell_s1[cmask]) / max(s1_tot, 1.0)) if s1_tot > 0 else 0.5
        macro_summary.append(
            {
                "macroregion": mname,
                "n_cells": n_m,
                "s2_ann_per_cell": safe_float(s2_tot / (max(n_m, 1) * n_years), 0.0, 2),
                "s2_ann_initial_per_cell": safe_float(np.sum(s2_h[0]) / (max(n_m, 1) * n_years), 0.0, 2),
                "s2_ann_mature_per_cell": safe_float(np.sum(s2_h[1]) / (max(n_m, 1) * n_years), 0.0, 2),
                "s2_ann_final_per_cell": safe_float(np.sum(s2_h[2]) / (max(n_m, 1) * n_years), 0.0, 2),
                "s2_p_bar": safe_float(s2_pbar_m, 0.5, 4),
                "s1_ann_per_cell": safe_float(s1_tot / (max(n_m, 1) * n_years), 0.0, 2),
                "s1_p_bar": safe_float(s1_pbar_m, 0.5, 4),
                "s1_empty_cells": int(np.sum(tot_cell_s1[cmask] == 0)),
                "s2_empty_cells": int(np.sum(tot_cell_s2[cmask] == 0)),
            }
        )

    return {
        "crs": "EPSG:9377",
        "n_years": n_years,
        "n_total_steps": int(n_total),
        "n_tracks": int(df["track_id"].nunique()),
        "phase_summary": phase_summary,
        "spatial_pbar_s2": {
            "min": safe_float(np.min(pbar_cell_s2), 0.5, 4),
            "q25": safe_float(np.percentile(pbar_cell_s2, 25), 0.5, 4),
            "median": safe_float(np.median(pbar_cell_s2), 0.5, 4),
            "q75": safe_float(np.percentile(pbar_cell_s2, 75), 0.5, 4),
            "max": safe_float(np.max(pbar_cell_s2), 0.5, 4),
            "moran_i": safe_float(mi_pbar.I, 0.0, 4),
            "moran_p": safe_float(mi_pbar.p_sim, 1.0, 4),
        },
        "macroregion_summary": macro_summary,
        "grid_cells": grid_out,
        "departments": dept_out,
    }
