"""Compute reproducible mentor curriculum analyses (03_PointPattern & slides #/10) on Part 1 MCS data."""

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
from pointpats import centrography
from pyproj import Transformer
from scipy.cluster.hierarchy import cophenet, dendrogram, linkage
from scipy.spatial import cKDTree
from scipy.spatial.distance import pdist
from scipy.special import gammaln
from shapely import ops as shapely_ops
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.prepared import prep
from sklearn.cluster import AgglomerativeClustering, HDBSCAN, KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "dashboard" / "data" / "mentor"
SEED = 42


def _clean_num(v: float, digits: int = 4) -> float:
    f = float(v)
    if not math.isfinite(f):
        raise ValueError(f"Non-finite number encountered: {v}")
    return round(f, digits)


def _sig_num(v: float, sig: int = 6) -> float:
    f = float(v)
    if not math.isfinite(f):
        raise ValueError(f"Non-finite number encountered: {v}")
    return float(f"{f:.{sig}g}")


def _geom_to_rings_km(geom: Any, digits: int = 2) -> list[list[list[float]]]:
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        coords = [[round(float(x), digits), round(float(y), digits)] for x, y in geom.exterior.coords]
        return [coords] if len(coords) >= 3 else []
    if geom.geom_type == "MultiPolygon":
        out: list[list[list[float]]] = []
        for g in geom.geoms:
            out.extend(_geom_to_rings_km(g, digits=digits))
        return out
    if geom.geom_type == "GeometryCollection":
        out = []
        for g in geom.geoms:
            out.extend(_geom_to_rings_km(g, digits=digits))
        return out
    return []


def _scale_geom_to_km(geom: Any) -> Any:
    return shapely_ops.transform(lambda x, y, z=None: (x / 1000.0, y / 1000.0), geom)


def _save_json(name: str, payload: Any) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / name
    path.write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"Wrote {path.relative_to(REPO_ROOT)} ({path.stat().st_size} bytes)")


def _five_num(arr: np.ndarray) -> dict[str, float]:
    clean = arr[np.isfinite(arr)]
    q25, med, q75 = np.percentile(clean, [25, 50, 75])
    return {
        "min": _clean_num(float(np.min(clean)), 3),
        "q25": _clean_num(float(q25), 3),
        "median": _clean_num(float(med), 3),
        "q75": _clean_num(float(q75), 3),
        "max": _clean_num(float(np.max(clean)), 3),
        "mean": _clean_num(float(np.mean(clean)), 3),
    }


def load_inputs() -> tuple[dict[str, pd.DataFrame], Any, gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame]:
    patterns = {
        "P1": pd.read_parquet(REPO_ROOT / "data/processed/p1_initiation.parquet"),
        "P2": pd.read_parquet(REPO_ROOT / "data/processed/p2_dissipation.parquet"),
        "P3": pd.read_parquet(REPO_ROOT / "data/processed/p3_max_attr.parquet"),
    }
    win_gdf = gpd.read_file(REPO_ROOT / "data/processed/window_w.gpkg", layer="window_w")
    win_km = _scale_geom_to_km(win_gdf.geometry.iloc[0])

    basemap_path = REPO_ROOT / "data/processed/basemap_nwsa.gpkg"
    countries_gdf = gpd.read_file(basemap_path, layer="countries")
    countries_gdf["geometry"] = countries_gdf.geometry.apply(lambda g: _scale_geom_to_km(g) if g is not None else None)

    coast_gdf = gpd.read_file(basemap_path, layer="coastline")
    coast_gdf["geometry"] = coast_gdf.geometry.apply(lambda g: _scale_geom_to_km(g) if g is not None else None)

    admin_gdf = gpd.read_file(basemap_path, layer="admin1_lines")
    admin_gdf["geometry"] = admin_gdf.geometry.apply(lambda g: _scale_geom_to_km(g) if g is not None else None)
    return patterns, win_km, countries_gdf, coast_gdf, admin_gdf


def compute_marginals(patterns: dict[str, pd.DataFrame]) -> None:
    rng = np.random.default_rng(SEED)
    out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "patterns": {}}
    for pat, df in patterns.items():
        xs = df["x_km"].to_numpy(dtype=np.float64)
        ys = df["y_km"].to_numpy(dtype=np.float64)
        pp = df["max_pp"].to_numpy(dtype=np.float64)
        x_counts, x_edges = np.histogram(xs, bins=40)
        y_counts, y_edges = np.histogram(ys, bins=40)

        idx = np.sort(rng.choice(len(df), size=min(3000, len(df)), replace=False))
        pts = [[round(float(xs[i]), 2), round(float(ys[i]), 2), round(float(pp[i]), 2)] for i in idx]

        out["patterns"][pat] = {
            "n_total": int(len(df)),
            "x_hist": {
                "edges_km": [round(float(v), 2) for v in x_edges],
                "counts": [int(c) for c in x_counts],
                "mean_km": round(float(np.mean(xs)), 2),
                "median_km": round(float(np.median(xs)), 2),
                "std_km": round(float(np.std(xs)), 2),
            },
            "y_hist": {
                "edges_km": [round(float(v), 2) for v in y_edges],
                "counts": [int(c) for c in y_counts],
                "mean_km": round(float(np.mean(ys)), 2),
                "median_km": round(float(np.median(ys)), 2),
                "std_km": round(float(np.std(ys)), 2),
            },
            "sample_points": pts,
        }
    _save_json("marginals.json", out)


def compute_irregular_polygons(
    patterns: dict[str, pd.DataFrame],
    win_km: Any,
    countries_gdf: gpd.GeoDataFrame,
    admin_gdf: gpd.GeoDataFrame,
) -> list[Any]:
    lines = (
        [g for g in admin_gdf.geometry if g is not None and not g.is_empty]
        + [g.boundary for g in countries_gdf.geometry if g is not None and not g.is_empty]
        + [win_km.boundary]
    )
    merged = shapely_ops.unary_union(lines)
    raw_polys = [p.intersection(win_km) for p in shapely_ops.polygonize(merged)]
    polys = [p for p in raw_polys if not p.is_empty and p.area > 50.0]

    transformer = Transformer.from_crs("EPSG:9377", "EPSG:4326", always_xy=True)

    zone_map = {"COL": "Colombia", "PAN": "Panamá", "VEN": "Venezuela"}
    records = []
    for p in polys:
        rep = p.representative_point()
        zone = "Sector marítimo"
        for _, crow in countries_gdf.iterrows():
            if crow.geometry is not None and crow.geometry.contains(rep):
                iso = str(crow.get("ISO_A3", ""))
                zone = zone_map.get(iso, str(crow.get("ADMIN", "Territorio continental")))
                break
        lon, lat = transformer.transform(rep.x * 1000.0, rep.y * 1000.0)
        records.append((zone, -rep.y, rep.x, lon, lat, p))

    records.sort(key=lambda t: (t[0], t[1], t[2]))
    reg_gdf = gpd.GeoDataFrame(
        {
            "region_id": [f"SR_{i+1:02d}" for i in range(len(records))],
            "label": [f"Subregión {i+1:02d}" for i in range(len(records))],
            "zone": [r[0] for r in records],
            "lon_deg": [round(float(r[3]), 2) for r in records],
            "lat_deg": [round(float(r[4]), 2) for r in records],
            "area_km2": [round(float(r[5].area), 2) for r in records],
            "geometry": [r[5] for r in records],
        },
        crs="EPSG:9377",
    )

    counts_by_pat: dict[str, pd.Series] = {}
    mean_pp_p1: pd.Series | None = None
    for pat, df in patterns.items():
        pts_gdf = gpd.GeoDataFrame(
            df[["max_pp"]].copy(),
            geometry=[Point(xy) for xy in zip(df["x_km"], df["y_km"])],
            crs="EPSG:9377",
        )
        joined = gpd.sjoin(pts_gdf, reg_gdf[["region_id", "geometry"]], how="left", predicate="intersects")
        joined = joined[~joined.index.duplicated(keep="first")]
        counts_by_pat[pat] = joined.groupby("region_id").size()
        if pat == "P1":
            mean_pp_p1 = joined.groupby("region_id")["max_pp"].mean()

    regions_out = []
    for _, row in reg_gdf.iterrows():
        rid = str(row["region_id"])
        area = float(row["area_km2"])
        n1 = int(counts_by_pat["P1"].get(rid, 0))
        n2 = int(counts_by_pat["P2"].get(rid, 0))
        n3 = int(counts_by_pat["P3"].get(rid, 0))
        mpp = float(mean_pp_p1.get(rid, 0.0)) if mean_pp_p1 is not None else 0.0
        simplified = row.geometry.simplify(1.5, preserve_topology=True)
        rings = _geom_to_rings_km(simplified, digits=2)
        regions_out.append({
            "region_id": rid,
            "label": str(row["label"]),
            "zone": str(row["zone"]),
            "lon_deg": float(row["lon_deg"]),
            "lat_deg": float(row["lat_deg"]),
            "area_km2": area,
            "n_p1": n1,
            "density_p1_km2": _sig_num(n1 / area, 5),
            "n_p2": n2,
            "density_p2_km2": _sig_num(n2 / area, 5),
            "n_p3": n3,
            "density_p3_km2": _sig_num(n3 / area, 5),
            "mean_max_pp_p1": round(mpp, 2),
            "rings": rings,
        })

    _save_json(
        "irregular_polygons.json",
        {
            "crs": "EPSG:9377",
            "units": "km",
            "n_regions": len(regions_out),
            "total_area_km2": round(float(reg_gdf["area_km2"].sum()), 2),
            "regions": regions_out,
        },
    )
    return [r[5] for r in records]


def compute_poisson_ppm(
    patterns: dict[str, pd.DataFrame],
    win_km: Any,
    coast_gdf: gpd.GeoDataFrame,
) -> None:
    xmin, ymin, xmax, ymax = win_km.bounds
    res = 10.0
    xs_edges = np.arange(xmin, xmax + res, res)
    ys_edges = np.arange(ymin, ymax + res, res)
    nx = len(xs_edges) - 1
    ny = len(ys_edges) - 1

    coast_union = shapely_ops.unary_union([g for g in coast_gdf.geometry if g is not None and not g.is_empty])

    cells = []
    for r in range(ny):
        y_top = ymax - r * res
        y_bot = y_top - res
        for c in range(nx):
            x_left = xmin + c * res
            x_right = x_left + res
            inter = box(x_left, y_bot, x_right, y_top).intersection(win_km)
            if inter.is_empty or inter.area <= 0.1:
                continue
            cent = inter.centroid
            cells.append({
                "grid_idx": r * nx + c,
                "r": r,
                "c": c,
                "area_km2": float(inter.area),
                "x_km": float(cent.x),
                "y_km": float(cent.y),
                "dist_coast_km": float(cent.distance(coast_union)),
                "geometry": inter,
            })

    quad_gdf = gpd.GeoDataFrame(cells, crs="EPSG:9377")
    mean_x = float(quad_gdf["x_km"].mean())
    mean_y = float(quad_gdf["y_km"].mean())
    quad_gdf["x_std"] = (quad_gdf["x_km"] - mean_x) / 100.0
    quad_gdf["y_std"] = (quad_gdf["y_km"] - mean_y) / 100.0
    quad_gdf["dist_coast_100km"] = quad_gdf["dist_coast_km"] / 100.0

    term_labels = {
        "const": "Intercepto α (intensidad base en el centroide)",
        "x_std": "Gradiente zonal Este–Oeste (por 100 km)",
        "y_std": "Gradiente meridional Sur–Norte (por 100 km)",
        "dist_coast_100km": "Distancia a la línea de costa (por 100 km)",
    }

    ppm_out: dict[str, Any] = {
        "crs": "EPSG:9377",
        "units": "eventos/km²",
        "quadrature_cell_km": res,
        "n_quadrature_cells": int(len(quad_gdf)),
        "center_km": [round(mean_x, 2), round(mean_y, 2)],
        "patterns": {},
    }

    for pat, df in patterns.items():
        pts_gdf = gpd.GeoDataFrame(
            {"idx": np.arange(len(df))},
            geometry=[Point(xy) for xy in zip(df["x_km"], df["y_km"])],
            crs="EPSG:9377",
        )
        joined = gpd.sjoin(pts_gdf, quad_gdf[["grid_idx", "geometry"]], how="left", predicate="intersects")
        joined = joined[~joined.index.duplicated(keep="first")]
        cnt_series = joined.groupby("grid_idx").size()
        counts = quad_gdf["grid_idx"].map(cnt_series).fillna(0.0).to_numpy(dtype=np.float64)
        offset = np.log(quad_gdf["area_km2"].to_numpy(dtype=np.float64))

        models_spec = [
            ("M0_homogeneo", "Modelo nulo homogéneo (CSR: log λ = α)", []),
            ("M1_gradiente_xy", "Gradiente cartesiano (log λ = α + β₁x + β₂y)", ["x_std", "y_std"]),
            ("M2_gradiente_costa", "Gradiente espacial + distancia a costa", ["x_std", "y_std", "dist_coast_100km"]),
        ]

        fitted_list = []
        dev_null = None
        m2_pred_rates = None

        for mid, mlabel, cols in models_spec:
            X = sm.add_constant(quad_gdf[cols], has_constant="add") if cols else pd.DataFrame({"const": np.ones(len(quad_gdf))})
            glm = sm.GLM(counts, X, family=sm.families.Poisson(), offset=offset).fit()
            if dev_null is None:
                dev_null = float(glm.deviance)
            pseudo_r2 = max(0.0, 1.0 - float(glm.deviance) / dev_null) if dev_null and dev_null > 0 else 0.0
            coefs = []
            for name in X.columns:
                est = float(glm.params[name])
                coefs.append({
                    "term": str(name),
                    "label": term_labels.get(str(name), str(name)),
                    "estimate": _clean_num(est, 4),
                    "exp_estimate": _clean_num(math.exp(est), 4),
                    "std_err": _clean_num(float(glm.bse[name]), 4),
                    "z": _clean_num(float(glm.tvalues[name]), 2),
                    "p_value": _sig_num(float(glm.pvalues[name]), 4),
                })
            fitted_list.append({
                "model_id": mid,
                "label": mlabel,
                "aic": round(float(glm.aic), 2),
                "deviance": round(float(glm.deviance), 2),
                "log_likelihood": round(float(glm.llf), 2),
                "pseudo_r2_deviance": round(pseudo_r2, 4),
                "coefficients": coefs,
            })
            if mid == "M2_gradiente_costa":
                # Intensity per km2 = exp(eta without offset) = mu / area_km2
                m2_pred_rates = np.asarray(glm.mu, dtype=np.float64) / quad_gdf["area_km2"].to_numpy(dtype=np.float64)

        values: list[float | None] = [None] * (nx * ny)
        assert m2_pred_rates is not None
        for idx_val, rate in zip(quad_gdf["grid_idx"].tolist(), m2_pred_rates.tolist()):
            values[idx_val] = _sig_num(rate, 5)

        valid_vals = m2_pred_rates[np.isfinite(m2_pred_rates)]
        ppm_out["patterns"][pat] = {
            "models": fitted_list,
            "predicted_grid": {
                "layer_id": f"ppm_{pat}",
                "label": f"{pat} · Intensidad predicha Poisson log-lineal",
                "units": "eventos/km²",
                "crs": "EPSG:9377",
                "nx": int(nx),
                "ny": int(ny),
                "row_order": "top_to_bottom",
                "bounds_km": [
                    round(float(xmin), 3),
                    round(float(ymax - ny * res), 3),
                    round(float(xmin + nx * res), 3),
                    round(float(ymax), 3),
                ],
                "min_val": _sig_num(float(np.min(valid_vals)), 5),
                "max_val": _sig_num(float(np.max(valid_vals)), 5),
                "mean_val": _sig_num(float(np.mean(valid_vals)), 5),
                "values": values,
            },
        }
    _save_json("poisson_ppm.json", ppm_out)


def _circle_ring_km(cx: float, cy: float, r: float, n_pts: int = 72) -> list[list[float]]:
    ang = np.linspace(0.0, 2.0 * math.pi, n_pts, endpoint=False)
    coords = [[round(cx + r * math.cos(a), 2), round(cy + r * math.sin(a), 2)] for a in ang]
    coords.append(coords[0])
    return coords


def compute_extent_envelopes(patterns: dict[str, pd.DataFrame], win_km: Any) -> dict[str, Any]:
    w_area = float(win_km.area)
    p1 = patterns["P1"]
    p3 = patterns["P3"]
    q90_p1 = float(np.quantile(p1["max_pp"], 0.9))
    q90_p3 = float(np.quantile(p3["max_pp"], 0.9))

    subsets = [
        ("P1_completo", "P1 · Catálogo completo (n = 11.531)", p1),
        ("P1_extremos_p90", f"P1 · Sistemas extremos max_pp ≥ P90 ({q90_p1:.2f} mm/h)", p1[p1["max_pp"] >= q90_p1]),
        ("P1_anio_2010", "P1 · Año La Niña 2010 (n = 637)", p1[p1["year_source"] == 2010]),
        ("P3_extremos_p90", f"P3 · Máxima precipitación ≥ P90 ({q90_p3:.2f} mm/h)", p3[p3["max_pp"] >= q90_p3]),
    ]

    rng = np.random.default_rng(SEED)
    out: dict[str, Any] = {
        "crs": "EPSG:9377",
        "units": "km",
        "window_area_km2": round(w_area, 2),
        "subsets": {},
    }

    p1_p90_alpha_geom = None
    for sid, label, sub_df in subsets:
        coords_raw = sub_df[["x_km", "y_km"]].to_numpy(dtype=np.float64)
        # Deduplicate exact 0.1 deg grid repeats so Delaunay alpha_shape_auto succeeds cleanly
        uniq_df = sub_df[["x_km", "y_km"]].round(4).drop_duplicates()
        coords_uniq = uniq_df.to_numpy(dtype=np.float64)

        hull_pts = centrography.hull(coords_uniq)
        hull_poly = Polygon(hull_pts)

        alpha_geom, alpha_val, _ = libpysal.cg.alpha_shape_auto(coords_uniq, return_circles=True)
        if sid == "P1_extremos_p90":
            p1_p90_alpha_geom = alpha_geom

        mrr_pts = centrography.minimum_rotated_rectangle(coords_uniq)
        mrr_poly = Polygon(mrr_pts)

        xmin, ymin, xmax, ymax = centrography.minimum_bounding_rectangle(coords_uniq)
        mbr_poly = box(float(xmin), float(ymin), float(xmax), float(ymax))

        (cx, cy), radius = centrography.minimum_bounding_circle(coords_uniq)
        mbc_area = math.pi * float(radius) ** 2
        mbc_ring = [_circle_ring_km(float(cx), float(cy), float(radius))]

        envelopes = [
            {
                "id": "alpha_shape",
                "label": f"Forma alfa (α = {float(alpha_val):.4f})",
                "area_km2": round(float(alpha_geom.area), 2),
                "area_pct_of_w": round(100.0 * float(alpha_geom.area) / w_area, 2),
                "rings": _geom_to_rings_km(alpha_geom, digits=2),
            },
            {
                "id": "convex_hull",
                "label": "Envolvente convexa (Convex Hull)",
                "area_km2": round(float(hull_poly.area), 2),
                "area_pct_of_w": round(100.0 * float(hull_poly.area) / w_area, 2),
                "rings": _geom_to_rings_km(hull_poly, digits=2),
            },
            {
                "id": "mrr",
                "label": "Rectángulo mínimo rotado (MRR)",
                "area_km2": round(float(mrr_poly.area), 2),
                "area_pct_of_w": round(100.0 * float(mrr_poly.area) / w_area, 2),
                "rings": _geom_to_rings_km(mrr_poly, digits=2),
            },
            {
                "id": "mbr",
                "label": "Rectángulo delimitador mínimo (MBR)",
                "area_km2": round(float(mbr_poly.area), 2),
                "area_pct_of_w": round(100.0 * float(mbr_poly.area) / w_area, 2),
                "rings": _geom_to_rings_km(mbr_poly, digits=2),
            },
            {
                "id": "mbc",
                "label": f"Círculo delimitador mínimo (r = {float(radius):.1f} km)",
                "area_km2": round(mbc_area, 2),
                "area_pct_of_w": round(100.0 * mbc_area / w_area, 2),
                "rings": mbc_ring,
            },
        ]

        if len(coords_raw) > 2000:
            sidx = np.sort(rng.choice(len(coords_raw), size=2000, replace=False))
            pts_sample = [[round(float(coords_raw[i, 0]), 2), round(float(coords_raw[i, 1]), 2)] for i in sidx]
        else:
            pts_sample = [[round(float(x), 2), round(float(y), 2)] for x, y in coords_raw]

        out["subsets"][sid] = {
            "subset_id": sid,
            "label": label,
            "n_points": int(len(sub_df)),
            "n_unique_locations": int(len(coords_uniq)),
            "envelopes": envelopes,
            "sample_points": pts_sample,
        }

    _save_json("extent_envelopes.json", out)
    return {"p1_p90_alpha_geom": p1_p90_alpha_geom}


def _sample_csr_in_geom(geom: Any, n: int, rng: np.random.Generator) -> np.ndarray:
    xmin, ymin, xmax, ymax = geom.bounds
    prepped = prep(geom)
    pts = []
    while len(pts) < n:
        need = int((n - len(pts)) * 1.45) + 64
        xs = rng.uniform(xmin, xmax, size=need)
        ys = rng.uniform(ymin, ymax, size=need)
        for x, y in zip(xs, ys):
            if prepped.contains(Point(x, y)):
                pts.append((float(x), float(y)))
                if len(pts) >= n:
                    break
    return np.asarray(pts[:n], dtype=np.float64)


def compute_csr_ann_gf(patterns: dict[str, pd.DataFrame], win_km: Any, extra: dict[str, Any]) -> None:
    rng = np.random.default_rng(SEED)
    w_area = float(win_km.area)

    # 1. CSR simulation vs Observed (P1 inside W & P1_extremos_p90 inside alpha_shape)
    p1_coords = patterns["P1"][["x_km", "y_km"]].to_numpy(dtype=np.float64)
    csr_w = _sample_csr_in_geom(win_km, len(p1_coords), rng)

    # 50 km clipped square quadrats chi2 on observed vs CSR
    xmin, ymin, xmax, ymax = win_km.bounds
    res = 50.0
    xs_e = np.arange(xmin, xmax + res, res)
    ys_e = np.arange(ymin, ymax + res, res)
    q_polys = []
    for r in range(len(ys_e) - 1):
        for c in range(len(xs_e) - 1):
            inter = box(xs_e[c], ys_e[r], xs_e[c + 1], ys_e[r + 1]).intersection(win_km)
            if not inter.is_empty and inter.area > 0.01:
                q_polys.append(inter)
    q_gdf = gpd.GeoDataFrame({"cid": np.arange(len(q_polys)), "area": [g.area for g in q_polys], "geometry": q_polys}, crs="EPSG:9377")

    def quadrat_chi2(coords: np.ndarray) -> dict[str, float]:
        pg = gpd.GeoDataFrame(geometry=[Point(xy) for xy in coords], crs="EPSG:9377")
        j = gpd.sjoin(pg, q_gdf[["cid", "geometry"]], how="left", predicate="intersects")
        j = j[~j.index.duplicated(keep="first")]
        o = q_gdf["cid"].map(j.groupby("cid").size()).fillna(0.0).to_numpy(dtype=np.float64)
        e = len(coords) * (q_gdf["area"].to_numpy(dtype=np.float64) / w_area)
        chi2 = float(np.sum(((o - e) ** 2) / e))
        from scipy.stats import chi2 as chi2_dist
        pval = float(1.0 - chi2_dist.cdf(chi2, df=len(o) - 1))
        vmr = float(np.var(o, ddof=1) / np.mean(o))
        return {"n_cells": int(len(o)), "chi2": round(chi2, 2), "df": int(len(o) - 1), "p_chi2": _sig_num(pval, 4), "vmr": round(vmr, 3)}

    obs_q = quadrat_chi2(p1_coords)
    csr_q = quadrat_chi2(csr_w)

    sidx = np.sort(rng.choice(len(p1_coords), size=2000, replace=False))
    obs_sample = [[round(float(p1_coords[i, 0]), 2), round(float(p1_coords[i, 1]), 2)] for i in sidx]
    csr_sample = [[round(float(csr_w[i, 0]), 2), round(float(csr_w[i, 1]), 2)] for i in sidx]

    alpha_geom = extra.get("p1_p90_alpha_geom")
    csr_alpha_sample = []
    if alpha_geom is not None:
        csr_a = _sample_csr_in_geom(alpha_geom, 1155, rng)
        csr_alpha_sample = [[round(float(x), 2), round(float(y), 2)] for x, y in csr_a[:1155]]

    # 2. Multi-order ANN (k = 1..20) for P1, P2, P3, P4
    p4_df = pd.read_parquet(REPO_ROOT / "data/processed/p4_occupation.parquet", columns=["x_km", "y_km"])
    ann_series = {}
    ks = list(range(1, 21))
    all_sets = {**patterns, "P4": p4_df}
    for pat, df in all_sets.items():
        coords = df[["x_km", "y_km"]].to_numpy(dtype=np.float64)
        tree = cKDTree(coords)
        dists, _ = tree.query(coords, k=21, workers=-1)
        lam = len(coords) / w_area
        rows = []
        for k in ks:
            obs_mean = float(np.mean(dists[:, k]))
            # Theoretical CSR expected distance to k-th neighbor: Gamma(k + 0.5) / ((k-1)! * sqrt(pi * lam))
            theo_mean = float(math.exp(gammaln(k + 0.5) - gammaln(k)) / math.sqrt(math.pi * lam))
            rows.append({
                "k": k,
                "obs_km": round(obs_mean, 4),
                "theo_csr_km": round(theo_mean, 4),
                "ratio": round(obs_mean / theo_mean, 4),
            })
        ann_series[pat] = rows

    # 3. Simulated G(r) and F(r) envelopes (99 CSR realizations inside W)
    r_g = np.round(np.linspace(0.0, 15.0, 46), 3)
    r_f = np.round(np.linspace(0.0, 25.0, 46), 3)
    probe_f = _sample_csr_in_geom(win_km, 4000, rng)

    n_sim = 99
    g_sims = np.zeros((n_sim, len(r_g)), dtype=np.float64)
    f_sims = np.zeros((n_sim, len(r_f)), dtype=np.float64)
    for m in range(n_sim):
        sim_pts = _sample_csr_in_geom(win_km, len(p1_coords), rng)
        stree = cKDTree(sim_pts)
        gd, _ = stree.query(sim_pts, k=2, workers=-1)
        g_sims[m, :] = np.mean(gd[:, 1:2] <= r_g[None, :], axis=0)
        fd, _ = stree.query(probe_f, k=1, workers=-1)
        f_sims[m, :] = np.mean(fd[:, None] <= r_f[None, :], axis=0)

    gf_curves: dict[str, Any] = {}
    for pat, df in patterns.items():
        coords = df[["x_km", "y_km"]].to_numpy(dtype=np.float64)
        tree = cKDTree(coords)
        gd, _ = tree.query(coords, k=2, workers=-1)
        g_obs = np.mean(gd[:, 1:2] <= r_g[None, :], axis=0)
        fd, _ = tree.query(probe_f, k=1, workers=-1)
        f_obs = np.mean(fd[:, None] <= r_f[None, :], axis=0)

        gf_curves[pat] = {
            "G": [
                {
                    "r_km": float(r_g[i]),
                    "obs": round(float(g_obs[i]), 4),
                    "theo": round(float(np.median(g_sims[:, i])), 4),
                    "lo": round(float(np.percentile(g_sims[:, i], 2.5)), 4),
                    "hi": round(float(np.percentile(g_sims[:, i], 97.5)), 4),
                }
                for i in range(len(r_g))
            ],
            "F": [
                {
                    "r_km": float(r_f[i]),
                    "obs": round(float(f_obs[i]), 4),
                    "theo": round(float(np.median(f_sims[:, i])), 4),
                    "lo": round(float(np.percentile(f_sims[:, i], 2.5)), 4),
                    "hi": round(float(np.percentile(f_sims[:, i], 97.5)), 4),
                }
                for i in range(len(r_f))
            ],
        }

    _save_json(
        "csr_ann_gf.json",
        {
            "crs": "EPSG:9377",
            "units": "km",
            "csr_comparison": {
                "quadrat_50km_obs": obs_q,
                "quadrat_50km_csr": csr_q,
                "obs_sample_points": obs_sample,
                "csr_w_sample_points": csr_sample,
                "csr_alpha_p90_points": csr_alpha_sample,
            },
            "ann_multiorder": ann_series,
            "gf_envelopes": gf_curves,
        },
    )


def compute_hdbscan(patterns: dict[str, pd.DataFrame]) -> None:
    out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "min_samples": 15, "patterns": {}}
    for pat, df in patterns.items():
        coords = df[["x_km", "y_km"]].to_numpy(dtype=np.float64)
        max_pp = df["max_pp"].to_numpy(dtype=np.float64)
        area_tb = df["area_tb"].to_numpy(dtype=np.float64)

        runs = {}
        primary_points = []
        for mcs in (50, 100, 200):
            labels = HDBSCAN(min_cluster_size=mcs, min_samples=15).fit_predict(coords)
            unique_c = sorted([int(c) for c in np.unique(labels) if c >= 0])
            n_noise = int(np.sum(labels == -1))
            clusters = []
            for cid in unique_c:
                mask = labels == cid
                c_pts = coords[mask]
                hull = MultiPoint(c_pts).convex_hull
                clusters.append({
                    "cluster_id": cid,
                    "n_points": int(np.sum(mask)),
                    "hull_area_km2": round(float(hull.area), 1),
                    "hull_rings": _geom_to_rings_km(hull, digits=2),
                    "max_pp_stats": _five_num(max_pp[mask]),
                    "area_tb_stats": _five_num(area_tb[mask]),
                })
            runs[str(mcs)] = {
                "min_cluster_size": mcs,
                "n_clusters": len(unique_c),
                "n_noise": n_noise,
                "noise_pct": round(100.0 * n_noise / len(df), 2),
                "clusters": clusters,
            }
            if mcs == 100:
                primary_points = [
                    [round(float(coords[i, 0]), 2), round(float(coords[i, 1]), 2), int(labels[i]), round(float(max_pp[i]), 2)]
                    for i in range(len(df))
                ]

        out["patterns"][pat] = {
            "runs": runs,
            "primary_mcs": 100,
            "primary_points": primary_points,
        }
    _save_json("hdbscan_results.json", out)


def compute_marked_clustering(patterns: dict[str, pd.DataFrame]) -> None:
    rng = np.random.default_rng(SEED)
    out: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "patterns": {}}

    for pat, df in patterns.items():
        coords = df[["x_km", "y_km"]].to_numpy(dtype=np.float64)
        max_pp = df["max_pp"].to_numpy(dtype=np.float64)
        mean_pp = df["mean_pp"].to_numpy(dtype=np.float64)
        area_tb = df["area_tb"].to_numpy(dtype=np.float64)
        dur = df["total_duration"].to_numpy(dtype=np.float64)
        hvy = np.clip(np.nan_to_num(df["hvy_prec_frac"].to_numpy(dtype=np.float64), nan=0.0), 0.0, 1.0)

        # Space + Marks standardized (Ward & KMeans)
        X_full = StandardScaler().fit_transform(
            np.column_stack([coords[:, 0], coords[:, 1], np.log1p(max_pp), np.log1p(area_tb)])
        )
        sub_idx = np.sort(rng.choice(len(df), size=2500, replace=False))
        X_sub = X_full[sub_idx]
        dmat_sub = pdist(X_sub)

        coph = []
        Z_ward_sub = None
        for method in ("single", "complete", "average", "ward"):
            Z = linkage(X_sub, method=method)
            if method == "ward":
                Z_ward_sub = Z
            c, _ = cophenet(Z, dmat_sub)
            coph.append({"method": method, "cophenetic_r": round(float(c), 4)})

        assert Z_ward_sub is not None
        dend = dendrogram(Z_ward_sub, truncate_mode="lastp", p=30, no_plot=True)
        cut_k4_height = float((Z_ward_sub[-4, 2] + Z_ward_sub[-3, 2]) / 2.0)

        ward_sil = []
        ward_labels_k4 = None
        for k in range(2, 9):
            lbls = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X_full)
            sil = silhouette_score(X_full, lbls, sample_size=4000, random_state=SEED)
            ward_sil.append({"k": k, "silhouette": round(float(sil), 4)})
            if k == 4:
                ward_labels_k4 = lbls
        assert ward_labels_k4 is not None

        ward_profiles = []
        for cid in sorted(np.unique(ward_labels_k4).tolist()):
            m = ward_labels_k4 == cid
            ward_profiles.append({
                "cluster_id": int(cid),
                "n_points": int(np.sum(m)),
                "mean_x_km": round(float(np.mean(coords[m, 0])), 1),
                "mean_y_km": round(float(np.mean(coords[m, 1])), 1),
                "mean_max_pp": round(float(np.mean(max_pp[m])), 2),
                "median_area_tb": round(float(np.median(area_tb[m])), 1),
                "mean_duration_h": round(float(np.mean(dur[m])), 2),
            })

        # K-Means sweep k = 2..10
        km_sweep = []
        km_labels_k5 = None
        for k in range(2, 11):
            km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(X_full)
            sil = silhouette_score(X_full, km.labels_, sample_size=4000, random_state=SEED)
            km_sweep.append({"k": k, "inertia": round(float(km.inertia_), 1), "silhouette": round(float(sil), 4)})
            if k == 5:
                km_labels_k5 = km.labels_
        assert km_labels_k5 is not None

        km_profiles = []
        for cid in sorted(np.unique(km_labels_k5).tolist()):
            m = km_labels_k5 == cid
            km_profiles.append({
                "cluster_id": int(cid),
                "n_points": int(np.sum(m)),
                "mean_x_km": round(float(np.mean(coords[m, 0])), 1),
                "mean_y_km": round(float(np.mean(coords[m, 1])), 1),
                "mean_max_pp": round(float(np.mean(max_pp[m])), 2),
                "median_area_tb": round(float(np.median(area_tb[m])), 1),
                "mean_duration_h": round(float(np.mean(dur[m])), 2),
            })

        # Regionalization: marks only + KNN(k=15) spatial constraint
        X_marks = StandardScaler().fit_transform(
            np.column_stack([np.log1p(max_pp), np.log1p(mean_pp), np.log1p(area_tb), dur, hvy])
        )
        w_knn = libpysal.weights.KNN.from_array(coords, k=15)
        reg_nsp = AgglomerativeClustering(n_clusters=6, linkage="ward").fit_predict(X_marks)
        reg_sp = AgglomerativeClustering(n_clusters=6, linkage="ward", connectivity=w_knn.sparse).fit_predict(X_marks)

        def reg_metrics(lbls: np.ndarray) -> dict[str, Any]:
            sil_m = float(silhouette_score(X_marks, lbls, sample_size=4000, random_state=SEED))
            sil_xy = float(silhouette_score(coords, lbls, sample_size=4000, random_state=SEED))
            within_rs = []
            profiles = []
            for cid in sorted(np.unique(lbls).tolist()):
                m = lbls == cid
                cpts = coords[m]
                cx, cy = float(np.mean(cpts[:, 0])), float(np.mean(cpts[:, 1]))
                rs = float(math.sqrt(np.mean((cpts[:, 0] - cx) ** 2 + (cpts[:, 1] - cy) ** 2)))
                within_rs.append(rs)
                profiles.append({
                    "cluster_id": int(cid),
                    "n_points": int(np.sum(m)),
                    "spatial_rs_km": round(rs, 1),
                    "mean_max_pp": round(float(np.mean(max_pp[m])), 2),
                    "median_area_tb": round(float(np.median(area_tb[m])), 1),
                    "mean_duration_h": round(float(np.mean(dur[m])), 2),
                })
            return {
                "silhouette_marks": round(sil_m, 4),
                "silhouette_space": round(sil_xy, 4),
                "mean_spatial_rs_km": round(float(np.mean(within_rs)), 1),
                "profiles": profiles,
            }

        # Points format: [x_km, y_km, ward_k4, km_k5, reg_nsp, reg_sp]
        pts = [
            [
                round(float(coords[i, 0]), 2),
                round(float(coords[i, 1]), 2),
                int(ward_labels_k4[i]),
                int(km_labels_k5[i]),
                int(reg_nsp[i]),
                int(reg_sp[i]),
            ]
            for i in range(len(df))
        ]

        out["patterns"][pat] = {
            "cophenetic": coph,
            "dendrogram": {
                "n_subsample": int(len(X_sub)),
                "p_leaves": 30,
                "cut_height_k4": round(cut_k4_height, 2),
                "icoord": [[round(float(v), 2) for v in seg] for seg in dend["icoord"]],
                "dcoord": [[round(float(v), 2) for v in seg] for seg in dend["dcoord"]],
            },
            "ward_silhouette": ward_sil,
            "ward_profiles_k4": ward_profiles,
            "kmeans_sweep": km_sweep,
            "kmeans_profiles_k5": km_profiles,
            "regionalization": {
                "k_regions": 6,
                "knn_neighbors": 15,
                "unconstrained": reg_metrics(reg_nsp),
                "spatially_constrained": reg_metrics(reg_sp),
            },
            "points": pts,
        }

    _save_json("marked_clustering.json", out)


def main() -> None:
    t0 = time.perf_counter()
    patterns, win_km, countries_gdf, coast_gdf, admin_gdf = load_inputs()
    compute_marginals(patterns)
    compute_irregular_polygons(patterns, win_km, countries_gdf, admin_gdf)
    compute_poisson_ppm(patterns, win_km, coast_gdf)
    extra = compute_extent_envelopes(patterns, win_km)
    compute_csr_ann_gf(patterns, win_km, extra)
    compute_hdbscan(patterns)
    compute_marked_clustering(patterns)
    print(f"Completed mentor extensions in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
