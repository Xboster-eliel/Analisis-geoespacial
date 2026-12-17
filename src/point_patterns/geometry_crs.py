"""Metric CRS validation, distortion audit, observation window W, and exposure tables."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import pyproj
from shapely import make_valid, wkt as shapely_wkt
from shapely.geometry import Point, Polygon
from shapely.ops import transform as shapely_transform
from shapely.prepared import prep

from point_patterns.config import AnalysisConfig, load_config


def validate_metric_crs(crs_spec: str | int) -> pyproj.CRS:
    """Validate that a CRS is projected with linear metric units (rejecting 4326 and Web Mercator)."""
    raw_str = str(crs_spec).strip()
    if not raw_str:
        raise ValueError("Metric CRS specification cannot be empty.")

    normalized = f"EPSG:{raw_str}" if raw_str.isdigit() else raw_str
    crs = pyproj.CRS.from_user_input(normalized)
    epsg = crs.to_epsg()

    if crs.is_geographic or epsg == 4326:
        raise ValueError(
            f"Geographic degree CRS ({raw_str}) is prohibited for metric point-pattern analysis."
        )
    if epsg == 3857 or "3857" in raw_str or "pseudo-mercator" in crs.name.lower():
        raise ValueError(
            f"Web Mercator projection ({raw_str}) introduces severe distortion and is prohibited."
        )
    if not crs.is_projected:
        raise ValueError(f"CRS '{raw_str}' must be a projected metric coordinate reference system.")
    return crs


def audit_crs_distortion(cfg: AnalysisConfig) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Audit linear and areal scale distortions across candidate projections over domain W."""
    bounds = cfg.domain_bounds_deg
    lons = np.linspace(float(bounds["lon_min"]), float(bounds["lon_max"]), 25)
    lats = np.linspace(float(bounds["lat_min"]), float(bounds["lat_max"]), 30)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    lon_flat = lon_grid.ravel()
    lat_flat = lat_grid.ravel()

    records: list[dict[str, Any]] = []
    for name, crs_def in cfg.candidate_crs.items():
        crs_obj = validate_metric_crs(crs_def)
        proj = pyproj.Proj(crs_obj)
        factors = proj.get_factors(lon_flat, lat_flat)
        lin_dev = np.maximum(
            np.abs(np.asarray(factors.tissot_semimajor) - 1.0),
            np.abs(np.asarray(factors.tissot_semiminor) - 1.0),
        )
        area_dev = np.abs(np.asarray(factors.areal_scale) - 1.0)
        lin_pct = float(np.nanmax(lin_dev) * 100.0)
        area_pct = float(np.nanmax(area_dev) * 100.0)
        records.append(
            {
                "candidate_id": name,
                "crs_spec": crs_def,
                "crs_name": crs_obj.name,
                "is_selected": crs_def == cfg.metric_crs,
                "linear_distortion_pct": round(lin_pct, 6),
                "area_distortion_pct": round(area_pct, 6),
                "mean_area_distortion_pct": round(float(np.nanmean(area_dev) * 100.0), 6),
            }
        )

    df_audit = pd.DataFrame(records)
    selected_rows = [r for r in records if r["is_selected"]]
    if not selected_rows:
        sel_crs = validate_metric_crs(cfg.metric_crs)
        factors = pyproj.Proj(sel_crs).get_factors(lon_flat, lat_flat)
        lin_pct = float(
            np.nanmax(
                np.maximum(
                    np.abs(np.asarray(factors.tissot_semimajor) - 1.0),
                    np.abs(np.asarray(factors.tissot_semiminor) - 1.0),
                )
            )
            * 100.0
        )
        area_pct = float(np.nanmax(np.abs(np.asarray(factors.areal_scale) - 1.0)) * 100.0)
    else:
        lin_pct = float(selected_rows[0]["linear_distortion_pct"])
        area_pct = float(selected_rows[0]["area_distortion_pct"])

    payload: dict[str, Any] = {
        "selected_crs": cfg.metric_crs,
        "units": cfg.crs_units,
        "max_linear_distortion_pct": lin_pct,
        "max_area_distortion_pct": area_pct,
        "n_sample_nodes": int(len(lon_flat)),
        "domain_bounds_deg": dict(bounds),
        "candidates": records,
    }
    return df_audit, payload


def _densified_domain_polygon_deg(bounds: dict[str, float], step_deg: float = 0.1, pad_deg: float = 1e-4) -> Polygon:
    """Create a densified geographic boundary polygon matching the effective 0.1 deg grid domain."""
    x0 = float(bounds["lon_min"]) - pad_deg
    x1 = float(bounds["lon_max"]) + pad_deg
    y0 = float(bounds["lat_min"]) - pad_deg
    y1 = float(bounds["lat_max"]) + pad_deg

    nx = max(10, int(round((x1 - x0) / step_deg)))
    ny = max(10, int(round((y1 - y0) / step_deg)))

    xs_bot = np.linspace(x0, x1, nx + 1)[:-1]
    ys_right = np.linspace(y0, y1, ny + 1)[:-1]
    xs_top = np.linspace(x1, x0, nx + 1)[:-1]
    ys_left = np.linspace(y1, y0, ny + 1)[:-1]

    coords = (
        [(float(x), y0) for x in xs_bot]
        + [(x1, float(y)) for y in ys_right]
        + [(float(x), y1) for x in xs_top]
        + [(x0, float(y)) for y in ys_left]
        + [(x0, y0)]
    )
    return Polygon(coords)


def build_observation_window_w(
    cfg: AnalysisConfig,
    output_gpkg: Path | str | None = None,
    output_wkt_km: Path | str | None = None,
) -> tuple[gpd.GeoDataFrame, str]:
    """Construct the formal non-convex-hull observation window W in metric CRS."""
    metric_crs = validate_metric_crs(cfg.metric_crs)
    source_crs = pyproj.CRS.from_user_input(cfg.source_crs)
    transformer = pyproj.Transformer.from_crs(source_crs, metric_crs, always_xy=True)

    poly_deg = _densified_domain_polygon_deg(
        cfg.window["domain_bounds_deg"],
        step_deg=float(cfg.window.get("grid_resolution_deg", 0.1)),
        pad_deg=1.0e-4,
    )
    poly_m = shapely_transform(transformer.transform, poly_deg)
    if not poly_m.is_valid:
        poly_m = make_valid(poly_m)

    area_km2 = float(poly_m.area / 1.0e6)
    perimeter_km = float(poly_m.length / 1.0e3)

    gdf_w = gpd.GeoDataFrame(
        [
            {
                "window_id": "W_effective_atrackcs_domain",
                "method": str(cfg.window["method"]),
                "crs_epsg": str(cfg.metric_crs),
                "area_km2": area_km2,
                "perimeter_km": perimeter_km,
            }
        ],
        geometry=[poly_m],
        crs=metric_crs,
    )

    poly_km = shapely_transform(lambda x, y, z=None: (x / 1000.0, y / 1000.0), poly_m)
    wkt_km = poly_km.wkt

    if output_gpkg is not None:
        gpkg_p = Path(output_gpkg)
        gpkg_p.parent.mkdir(parents=True, exist_ok=True)
        gdf_w.to_file(gpkg_p, driver="GPKG")

    if output_wkt_km is not None:
        wkt_p = Path(output_wkt_km)
        wkt_p.parent.mkdir(parents=True, exist_ok=True)
        wkt_p.write_text(wkt_km, encoding="utf-8")

    return gdf_w, wkt_km


def project_lon_lat_to_km(
    lon: np.ndarray, lat: np.ndarray, metric_crs: str | int, source_crs: str = "EPSG:4326"
) -> tuple[np.ndarray, np.ndarray]:
    """Transform geographic lon/lat arrays into metric kilometers."""
    target = validate_metric_crs(metric_crs)
    src = pyproj.CRS.from_user_input(source_crs)
    transformer = pyproj.Transformer.from_crs(src, target, always_xy=True)
    x_m, y_m = transformer.transform(lon, lat)
    return np.asarray(x_m, dtype=np.float64) / 1000.0, np.asarray(y_m, dtype=np.float64) / 1000.0


def build_exposure_summary(
    df_p1: pd.DataFrame,
    df_p4: pd.DataFrame,
    w_area_km2: float,
    output_path: Path | str | None = None,
) -> pd.DataFrame:
    """Compute observational exposure denominators and normalized rates across temporal strata."""
    p1_loc = pd.to_datetime(df_p1["time_local"])
    p4_loc = pd.to_datetime(df_p4["time_local"])
    p4_utc = pd.to_datetime(df_p4["time_utc"], utc=True)

    # Deduplicate observed satellite hourly timestamps across P4 to compute T_valid
    ts_unique = pd.DataFrame({"time_utc": p4_utc, "time_local": p4_loc}).drop_duplicates(
        subset=["time_utc"]
    )
    ts_unique["year"] = ts_unique["time_local"].dt.year
    ts_unique["month"] = ts_unique["time_local"].dt.month
    ts_unique["hour"] = ts_unique["time_local"].dt.hour

    def _season_label(months: pd.Series) -> pd.Series:
        return np.select(
            [
                months.isin([12, 1, 2]),
                months.isin([3, 4, 5]),
                months.isin([6, 7, 8]),
                months.isin([9, 10, 11]),
            ],
            ["DEF (Dic-Feb)", "MAM (Mar-May)", "JJA (Jun-Ago)", "SON (Sep-Nov)"],
            default="Desconocido",
        )

    ts_unique["season"] = _season_label(ts_unique["month"])
    ts_unique["day_night"] = np.where(
        (ts_unique["hour"] >= 6) & (ts_unique["hour"] <= 17),
        "Día (06-17 HL)",
        "Noche (18-05 HL)",
    )

    p1_meta = pd.DataFrame(
        {
            "year": p1_loc.dt.year,
            "season": _season_label(p1_loc.dt.month),
            "hour": p1_loc.dt.hour,
            "day_night": np.where(
                (p1_loc.dt.hour >= 6) & (p1_loc.dt.hour <= 17),
                "Día (06-17 HL)",
                "Noche (18-05 HL)",
            ),
        }
    )
    p4_meta = pd.DataFrame(
        {
            "year": p4_loc.dt.year,
            "season": _season_label(p4_loc.dt.month),
            "hour": p4_loc.dt.hour,
            "day_night": np.where(
                (p4_loc.dt.hour >= 6) & (p4_loc.dt.hour <= 17),
                "Día (06-17 HL)",
                "Noche (18-05 HL)",
            ),
        }
    )

    rows: list[dict[str, Any]] = []

    def _add_strata(stratum_type: str, keys: list[Any], col: str) -> None:
        t_counts = ts_unique.groupby(col).size().to_dict()
        p1_counts = p1_meta.groupby(col).size().to_dict()
        p4_counts = p4_meta.groupby(col).size().to_dict()
        for k in keys:
            t_valid = int(t_counts.get(k, 0))
            ev_cnt = int(p1_counts.get(k, 0))
            occ_cnt = int(p4_counts.get(k, 0))
            rate = (
                float(ev_cnt) / (float(t_valid) * float(w_area_km2))
                if (t_valid > 0 and w_area_km2 > 0.0)
                else np.nan
            )
            occ_rate = (
                float(occ_cnt) / (float(t_valid) * float(w_area_km2))
                if (t_valid > 0 and w_area_km2 > 0.0)
                else np.nan
            )
            rows.append(
                {
                    "stratum_type": stratum_type,
                    "stratum_value": str(k),
                    "valid_timesteps": t_valid,
                    "valid_area_km2": float(w_area_km2),
                    "event_count": ev_cnt,
                    "p4_count": occ_cnt,
                    "events_per_km2_per_valid_step": rate,
                    "occupation_per_km2_per_valid_step": occ_rate,
                }
            )

    years_full = list(range(2001, 2021))
    _add_strata("annual", years_full, "year")
    _add_strata(
        "seasonal",
        ["DEF (Dic-Feb)", "MAM (Mar-May)", "JJA (Jun-Ago)", "SON (Sep-Nov)"],
        "season",
    )
    _add_strata("diurnal", list(range(24)), "hour")
    _add_strata("day_night", ["Día (06-17 HL)", "Noche (18-05 HL)"], "day_night")

    exp_df = pd.DataFrame(rows)
    if output_path is not None:
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        exp_df.to_parquet(out_p, index=False)
    return exp_df


def _extract_lon_lat_from_df(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    if "lon" in df.columns and "lat" in df.columns:
        return df["lon"].to_numpy(dtype=np.float64), df["lat"].to_numpy(dtype=np.float64)
    if "centroids" in df.columns:
        lons = np.empty(len(df), dtype=np.float64)
        lats = np.empty(len(df), dtype=np.float64)
        for i, raw_wkt in enumerate(df["centroids"].tolist()):
            pt = shapely_wkt.loads(raw_wkt)
            lons[i] = float(pt.x)
            lats[i] = float(pt.y)
        return lons, lats
    raise ValueError("Input dataset must contain 'lon'/'lat' or 'centroids' WKT column.")


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validación de CRS métrico, auditoría de distorsión y verificación de ventana W."
    )
    parser.add_argument("--input", type=str, required=True, help="Parquet de entrada.")
    parser.add_argument("--crs-epsg", type=str, default=None, help="CRS métrico objetivo (p. ej., 9377).")
    parser.add_argument("--window", type=str, default=None, help="GeoPackage de ventana W para verificación de pertenencia.")
    parser.add_argument("--output", type=str, default=None, help="Parquet de salida con x_km, y_km e in_window.")
    parser.add_argument("--output-json", type=str, default=None, help="JSON de salida con área y perímetro métricos.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config) if Path(args.config).is_file() else None

    target_crs_spec = args.crs_epsg if args.crs_epsg else (cfg.metric_crs if cfg else "EPSG:9377")
    target_crs = validate_metric_crs(target_crs_spec)

    df = pd.read_parquet(args.input)

    if args.window:
        gdf_w = gpd.read_file(args.window)
        win_crs = validate_metric_crs(gdf_w.crs.to_string())
        transformer = pyproj.Transformer.from_crs(
            pyproj.CRS.from_user_input("EPSG:4326"), win_crs, always_xy=True
        )
        lons, lats = _extract_lon_lat_from_df(df)
        xs_m, ys_m = transformer.transform(lons, lats)
        w_geom = gdf_w.geometry.union_all()
        w_bounds = w_geom.bounds
        is_meters = (w_bounds[2] - w_bounds[0]) > 5000.0
        scale = 1.0 if is_meters else 0.001
        prepared_w = prep(w_geom.buffer(1.0e-6))
        in_win = np.array(
            [prepared_w.contains(Point(float(x) * scale, float(y) * scale)) for x, y in zip(xs_m, ys_m)],
            dtype=bool,
        )
        out_df = df.copy()
        out_df["x_km"] = np.asarray(xs_m, dtype=np.float64) / 1000.0
        out_df["y_km"] = np.asarray(ys_m, dtype=np.float64) / 1000.0
        out_df["in_window"] = in_win
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_df.to_parquet(out_p, index=False)

    if args.output_json:
        geoms = []
        for raw_wkt in df["geometry"].tolist():
            g = shapely_wkt.loads(raw_wkt)
            if not g.is_valid:
                g = make_valid(g)
            geoms.append(g)
        gdf = gpd.GeoDataFrame(df.copy(), geometry=geoms, crs="EPSG:4326").to_crs(target_crs)
        area_km2 = float(gdf.geometry.area.sum() / 1.0e6)
        perim_km = float(gdf.geometry.length.sum() / 1.0e3)
        payload = {
            "crs": target_crs.to_string(),
            "area_km2": area_km2,
            "perimeter_km": perim_km,
            "feature_count": int(len(gdf)),
        }
        out_j = Path(args.output_json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
