"""Bounded 2D Kernel Density Estimation (count, intensity, weighted, Nadaraya-Watson) in W."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter
from shapely import wkt as shapely_wkt
from shapely.geometry import Polygon

from point_patterns.config import AnalysisConfig, load_config
from point_patterns.geometry_crs import validate_metric_crs
from point_patterns.r_bridge import invoke_r_script


def _choose_grid_spec(
    window_poly: Polygon,
    bandwidth_km: float,
    grid_res_km: float | None = None,
) -> tuple[float, float, float, float, float, int, int]:
    minx, miny, maxx, maxy = window_poly.bounds
    span = max(maxx - minx, maxy - miny)
    if grid_res_km is None or grid_res_km <= 0.0:
        res = max(min(bandwidth_km / 5.0, span / 80.0, 5.0), 0.25)
    else:
        res = min(float(grid_res_km), max(bandwidth_km / 3.0, 0.25))
    pad = res
    x0 = float(minx - pad)
    y1 = float(maxy + pad)
    nx = max(int(math.ceil((maxx - minx + 2.0 * pad) / res)), 16)
    ny = max(int(math.ceil((maxy - miny + 2.0 * pad) / res)), 16)
    return x0, y1, res, float(x0 + nx * res), float(y1 - ny * res), nx, ny


def estimate_kde_surface(
    xs: np.ndarray,
    ys: np.ndarray,
    window_poly_km: Polygon,
    bandwidth_km: float,
    estimator: str = "intensity",
    marks: np.ndarray | None = None,
    grid_res_km: float = 5.0,
    tau_min_quantile: float = 0.01,
    exposure_hours: float = 1.0,
) -> tuple[np.ndarray, rasterio.Affine, dict[str, Any]]:
    """Estimate KDE strictly inside W with Diggle edge correction and zero exterior extrapolation."""
    bw = float(bandwidth_km)
    if not math.isfinite(bw) or bw <= 0.0:
        raise ValueError(f"KDE bandwidth_km must be finite and strictly positive (got {bandwidth_km!r})")

    est = estimator.strip().lower()
    if est not in {"count", "intensity", "weighted", "nadaraya_watson", "nw", "occupation"}:
        raise ValueError(f"Unsupported KDE estimator: '{estimator}'")

    xs_arr = np.asarray(xs, dtype=np.float64)
    ys_arr = np.asarray(ys, dtype=np.float64)
    valid_xy = np.isfinite(xs_arr) & np.isfinite(ys_arr)

    if est in {"weighted", "nadaraya_watson", "nw"}:
        if marks is None:
            raise ValueError(f"Estimator '{est}' requires a valid mark array.")
        m_arr = np.asarray(marks, dtype=np.float64)
        valid = valid_xy & np.isfinite(m_arr)
        m_arr = m_arr[valid]
    else:
        valid = valid_xy
        m_arr = None

    xs_arr = xs_arr[valid]
    ys_arr = ys_arr[valid]
    n_pts = int(len(xs_arr))

    x0, y1, res, _, _, nx, ny = _choose_grid_spec(
        window_poly_km, bandwidth_km=bw, grid_res_km=grid_res_km
    )
    transform_km = from_origin(x0, y1, res, res)

    # Boolean mask: True where pixel center lies inside observation window W
    inside_mask = ~geometry_mask(
        [window_poly_km],
        out_shape=(ny, nx),
        transform=transform_km,
        invert=False,
        all_touched=False,
    )
    # Ensure at least center pixels inside small windows are captured
    if not np.any(inside_mask):
        inside_mask = ~geometry_mask(
            [window_poly_km],
            out_shape=(ny, nx),
            transform=transform_km,
            invert=False,
            all_touched=True,
        )

    surface = np.full((ny, nx), np.nan, dtype=np.float64)
    if n_pts == 0:
        return surface, transform_km, {
            "estimator": est,
            "bandwidth_km": bw,
            "n_points": 0,
            "grid_res_km": res,
            "integral_over_W": 0.0,
        }

    # Exact Gaussian evaluation for small/medium sample sizes (n <= 2000) for analytic precision (NW constant mark, void masking)
    if n_pts <= 2000:
        cols_idx = np.arange(nx, dtype=np.float64) + 0.5
        rows_idx = np.arange(ny, dtype=np.float64) + 0.5
        gx = x0 + cols_idx * res
        gy = y1 - rows_idx * res
        gxx, gyy = np.meshgrid(gx, gy)
        in_x = gxx[inside_mask]
        in_y = gyy[inside_mask]

        inv_2h2 = 1.0 / (2.0 * bw * bw)
        norm_const = 1.0 / (2.0 * math.pi * bw * bw)
        dx = in_x[:, None] - xs_arr[None, :]
        dy = in_y[:, None] - ys_arr[None, :]
        kern = norm_const * np.exp(-(dx * dx + dy * dy) * inv_2h2)

        # Diggle edge correction e_W(u) = int_W K_h(u - v) dv via Riemann sum over inside_mask pixels
        pix_area = res * res
        # Use binned Gaussian filter of inside_mask for exact Diggle mass inside W
        sigma_px = bw / res
        edge_full = gaussian_filter(inside_mask.astype(np.float64), sigma=sigma_px, mode="constant", cval=0.0, truncate=6.0)
        edge_in = np.clip(edge_full[inside_mask], 1.0e-3, 1.0)

        lam_raw = np.sum(kern, axis=1)
        if est == "intensity":
            vals = lam_raw / edge_in
        elif est == "count":
            vals = (lam_raw / edge_in) * pix_area
        elif est == "occupation":
            vals = (lam_raw / edge_in) / max(float(exposure_hours), 1.0)
        elif est == "weighted":
            assert m_arr is not None
            vals = np.sum(kern * m_arr[None, :], axis=1) / edge_in
        else:  # nadaraya_watson
            assert m_arr is not None
            # Direct Gaussian ratio; mask far void where kernel support is negligible
            peak_lam = float(np.max(lam_raw)) if len(lam_raw) else 0.0
            tau_min = max(peak_lam * 1.0e-6, 1.0e-12)
            num = np.sum(kern * m_arr[None, :], axis=1)
            vals = np.where(lam_raw > tau_min, num / np.maximum(lam_raw, 1.0e-300), np.nan)

        surface[inside_mask] = vals
    else:
        # Scalable binned histogram + FFT/separable Gaussian filter for N=11,531..108,484
        col_f = np.floor((xs_arr - x0) / res).astype(np.int64)
        row_f = np.floor((y1 - ys_arr) / res).astype(np.int64)
        in_grid = (col_f >= 0) & (col_f < nx) & (row_f >= 0) & (row_f < ny)
        col_f = col_f[in_grid]
        row_f = row_f[in_grid]

        count_grid = np.zeros((ny, nx), dtype=np.float64)
        np.add.at(count_grid, (row_f, col_f), 1.0)

        sigma_px = bw / res
        pix_area = res * res
        smooth_cnt = gaussian_filter(count_grid, sigma=sigma_px, mode="constant", cval=0.0, truncate=5.0)
        edge_w = gaussian_filter(inside_mask.astype(np.float64), sigma=sigma_px, mode="constant", cval=0.0, truncate=5.0)

        valid_edge = inside_mask & (edge_w > 0.05)
        edge_safe = np.where(valid_edge, edge_w, 1.0)

        if est == "count":
            vals_2d = np.where(inside_mask, smooth_cnt / np.maximum(edge_safe, 0.05), np.nan)
        elif est == "intensity":
            vals_2d = np.where(inside_mask, (smooth_cnt / pix_area) / np.maximum(edge_safe, 0.05), np.nan)
        elif est == "occupation":
            vals_2d = np.where(
                inside_mask,
                ((smooth_cnt / pix_area) / np.maximum(edge_safe, 0.05)) / max(float(exposure_hours), 1.0),
                np.nan,
            )
        elif est == "weighted":
            assert m_arr is not None
            w_grid = np.zeros((ny, nx), dtype=np.float64)
            np.add.at(w_grid, (row_f, col_f), m_arr[in_grid])
            smooth_w = gaussian_filter(w_grid, sigma=sigma_px, mode="constant", cval=0.0, truncate=5.0)
            vals_2d = np.where(inside_mask, (smooth_w / pix_area) / np.maximum(edge_safe, 0.05), np.nan)
        else:  # nadaraya_watson
            assert m_arr is not None
            w_grid = np.zeros((ny, nx), dtype=np.float64)
            np.add.at(w_grid, (row_f, col_f), m_arr[in_grid])
            smooth_w = gaussian_filter(w_grid, sigma=sigma_px, mode="constant", cval=0.0, truncate=5.0)
            lam_est = (smooth_cnt / pix_area) / np.maximum(edge_safe, 0.05)
            in_lam = lam_est[inside_mask]
            pos_lam = in_lam[in_lam > 0.0]
            tau_min = float(np.quantile(pos_lam, tau_min_quantile)) if len(pos_lam) > 0 else 1.0e-12
            tau_min = max(tau_min, 1.0e-12)
            vals_2d = np.where(
                inside_mask & (lam_est > tau_min),
                smooth_w / np.maximum(smooth_cnt, 1.0e-300),
                np.nan,
            )
        surface = vals_2d

    pix_area = res * res
    integral = float(np.nansum(surface) * pix_area)
    meta = {
        "estimator": est,
        "bandwidth_km": bw,
        "n_points": n_pts,
        "grid_res_km": res,
        "nx": nx,
        "ny": ny,
        "n_valid_pixels": int(np.sum(np.isfinite(surface))),
        "integral_over_W": integral,
        "min_val": float(np.nanmin(surface)) if np.any(np.isfinite(surface)) else float("nan"),
        "max_val": float(np.nanmax(surface)) if np.any(np.isfinite(surface)) else float("nan"),
        "mean_val": float(np.nanmean(surface)) if np.any(np.isfinite(surface)) else float("nan"),
    }
    return surface, transform_km, meta


def write_geotiff(
    out_path: Path | str,
    array: np.ndarray,
    transform: rasterio.Affine,
    crs_str: str | None = None,
    scale_to_meters: bool = False,
) -> Path:
    """Write float64 GeoTIFF surface with NaN nodata."""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if scale_to_meters:
        tr = rasterio.Affine(
            transform.a * 1000.0,
            transform.b,
            transform.c * 1000.0,
            transform.d,
            transform.e * 1000.0,
            transform.f * 1000.0,
        )
    else:
        tr = transform
    with rasterio.open(
        p,
        "w",
        driver="GTiff",
        height=array.shape[0],
        width=array.shape[1],
        count=1,
        dtype="float64",
        crs=crs_str,
        transform=tr,
        nodata=np.nan,
        compress="lzw",
    ) as dst:
        dst.write(array.astype(np.float64), 1)
    return p


def _silverman_scott_bandwidths(xs: np.ndarray, ys: np.ndarray) -> tuple[float, float]:
    n = max(len(xs), 2)
    sx = float(np.std(xs, ddof=1))
    sy = float(np.std(ys, ddof=1))
    s_iso = math.sqrt(0.5 * (sx * sx + sy * sy))
    iqr_x = float(np.percentile(xs, 75) - np.percentile(xs, 25)) / 1.34
    iqr_y = float(np.percentile(ys, 75) - np.percentile(ys, 25)) / 1.34
    s_rob = math.sqrt(0.5 * (min(sx, iqr_x or sx) ** 2 + min(sy, iqr_y or sy) ** 2))
    # 2D Scott's rule h = sigma * n^(-1/6) and Silverman's 2D rule using robust scale
    h_scott = s_iso * (n ** (-1.0 / 6.0))
    h_silverman = 0.9 * s_rob * (n ** (-1.0 / 6.0))
    return float(h_scott), float(h_silverman)


def run_m3_kde(cfg: AnalysisConfig) -> dict[str, Any]:
    """Run bounded KDE surfaces, R bandwidth diagnostics, and integral audit across P1-P4."""
    wkt_km = (cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8")
    window_poly_km = shapely_wkt.loads(wkt_km)

    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")

    total_hours = float(p4["time_utc"].nunique())
    res_km = float(cfg.kde["grid_resolution_km"])
    tau_q = float(cfg.kde.get("nw_tau_min_quantile", 0.01))

    # 1. Bandwidth diagnostics (Scott, Silverman, Diggle, CvL, and {0.5, 1.0, 2.0} h*)
    bw_rows: list[dict[str, Any]] = []
    seed_r = cfg.get_r_seed("r_bridge_default")
    r_bw_values: dict[str, dict[str, float]] = {}

    for pname, df in (("P1", p1), ("P2", p2), ("P3", p3)):
        xs = df["x_km"].to_numpy()
        ys = df["y_km"].to_numpy()
        h_scott, h_silv = _silverman_scott_bandwidths(xs, ys)

        tmp_in = cfg.diagnostics_dir / f"tmp_kde_bw_{pname.lower()}" / "in"
        tmp_out = cfg.diagnostics_dir / f"tmp_kde_bw_{pname.lower()}" / "out"
        tmp_in.mkdir(parents=True, exist_ok=True)
        tmp_out.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"x_km": xs, "y_km": ys}).to_csv(tmp_in / "points.csv", index=False)
        (tmp_in / "window.wkt").write_text(wkt_km, encoding="utf-8")
        (tmp_in / "config.json").write_text(json.dumps({"pattern": pname}), encoding="utf-8")

        invoke_r_script(
            cfg.r_scripts_dir / "kde_bandwidths.R",
            input_dir=tmp_in,
            output_dir=tmp_out,
            seed=seed_r,
            diag_path=cfg.diagnostics_dir / f"r_bridge_kde_bw_{pname.lower()}.json",
        )
        r_res = json.loads((tmp_out / "bandwidths.json").read_text(encoding="utf-8"))
        h_dig = float(r_res.get("bw_diggle_km") or h_silv)
        h_cvl = float(r_res.get("bw_cvl_km") or h_scott)
        h_star = float(h_dig) if math.isfinite(h_dig) and h_dig > 0 else float(h_scott)
        r_bw_values[pname] = {"scott": h_scott, "silverman": h_silv, "diggle": h_dig, "cvl": h_cvl, "h_star": h_star}

        for mname, hval in (
            ("scott", h_scott),
            ("silverman", h_silv),
            ("diggle", h_dig),
            ("cvl", h_cvl),
            ("0.5_h_star", 0.5 * h_star),
            ("1.0_h_star", 1.0 * h_star),
            ("2.0_h_star", 2.0 * h_star),
        ):
            bw_rows.append(
                {
                    "pattern": pname,
                    "method": mname,
                    "bandwidth_km": float(hval),
                    "n_points": int(len(df)),
                }
            )

    bw_df = pd.DataFrame(bw_rows)
    cfg.diagnostics_dir.mkdir(parents=True, exist_ok=True)
    bw_df.to_csv(cfg.diagnostics_dir / "kde_bandwidths.csv", index=False)

    # Primary physical mesoscale smoothing bandwidth = 25.0 km (matches config kde.bandwidths_km & Robledo grid scale)
    h_primary = 25.0

    surface_specs = [
        ("kde_count_p1.tif", "P1", p1, "count", None, "eventos / celda", 1.0),
        ("kde_intensity_p1.tif", "P1", p1, "intensity", None, "eventos / km2", 1.0),
        ("kde_intensity_p2.tif", "P2", p2, "intensity", None, "eventos / km2", 1.0),
        ("kde_intensity_p3.tif", "P3", p3, "intensity", None, "eventos / km2", 1.0),
        ("kde_count_p4.tif", "P4", p4, "count", None, "observaciones / celda", 1.0),
        ("kde_intensity_p4_occupation.tif", "P4", p4, "occupation", None, "observaciones / (km2 * h_obs)", total_hours),
        ("kde_weighted_max_pp_p3.tif", "P3", p3, "weighted", "max_pp", "(mm/h) / km2", 1.0),
        ("kde_nw_max_pp_p3.tif", "P3", p3, "nadaraya_watson", "max_pp", "mm/h (media suavizada)", 1.0),
        ("kde_nw_area_tb_p3.tif", "P3", p3, "nadaraya_watson", "area_tb", "km2 (media suavizada)", 1.0),
    ]

    summary_rows: list[dict[str, Any]] = []
    integral_audit: dict[str, Any] = {}
    for fname, pname, df, est, mcol, unit_label, exp_h in surface_specs:
        marks_arr = df[mcol].to_numpy() if mcol is not None else None
        arr, tr_km, meta = estimate_kde_surface(
            df["x_km"].to_numpy(),
            df["y_km"].to_numpy(),
            window_poly_km=window_poly_km,
            bandwidth_km=h_primary,
            estimator=est,
            marks=marks_arr,
            grid_res_km=res_km,
            tau_min_quantile=tau_q,
            exposure_hours=exp_h,
        )
        write_geotiff(
            cfg.geospatial_dir / fname,
            arr,
            transform=tr_km,
            crs_str=cfg.metric_crs,
            scale_to_meters=True,
        )
        meta["file"] = fname
        meta["pattern"] = pname
        meta["mark_col"] = mcol or "none"
        meta["units"] = unit_label
        meta["denominator"] = (
            f"T_valid = {int(exp_h)} h * km2"
            if est == "occupation"
            else ("suma de kernel sin dividir por marca" if est == "nadaraya_watson" else "e_W(u) * km2")
        )
        summary_rows.append(meta)
        if est == "intensity" and pname in ("P1", "P2", "P3"):
            integral_audit[fname] = {
                "n_points": int(len(df)),
                "integral_over_W": float(meta["integral_over_W"]),
                "rel_error_pct": abs(float(meta["integral_over_W"]) - len(df)) / len(df) * 100.0,
                "diggle_edge_correction": True,
            }

    # Bandwidth sensitivity summary on P1
    for bw_val in cfg.kde_bandwidths_km:
        arr_bw, _, meta_bw = estimate_kde_surface(
            p1["x_km"].to_numpy(),
            p1["y_km"].to_numpy(),
            window_poly_km=window_poly_km,
            bandwidth_km=float(bw_val),
            estimator="intensity",
            grid_res_km=res_km,
        )
        meta_bw["file"] = f"sensitivity_p1_bw_{int(bw_val)}km"
        meta_bw["pattern"] = "P1"
        meta_bw["mark_col"] = "none"
        meta_bw["units"] = "eventos / km2"
        meta_bw["denominator"] = "e_W(u) * km2"
        summary_rows.append(meta_bw)

    summary_df = pd.DataFrame(summary_rows)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(cfg.tables_dir / "kde_summary.csv", index=False)
    (cfg.diagnostics_dir / "kde_integral_audit.json").write_text(
        json.dumps(integral_audit, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"summary": summary_df, "bandwidths": bw_df, "integral_audit": integral_audit}


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Estimación de densidad por kernel (KDE) acotada a W.")
    parser.add_argument("--input", type=str, default=None, help="CSV o Parquet de puntos.")
    parser.add_argument("--window-wkt", type=str, default=None, help="WKT de la ventana W en km.")
    parser.add_argument("--mark-col", type=str, default=None, help="Columna de marca física.")
    parser.add_argument("--bandwidth-km", type=float, default=25.0, help="Ancho de banda en km (> 0).")
    parser.add_argument("--estimator", type=str, default="intensity")
    parser.add_argument("--crs-epsg", type=str, default=None, help="CRS métrico del archivo de entrada.")
    parser.add_argument("--grid-res-km", type=float, default=5.0, help="Resolución de malla en km.")
    parser.add_argument("--output-tif", type=str, default=None, help="Archivo GeoTIFF de salida.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config) if Path(args.config).is_file() else None

    if args.input is None:
        if cfg is None:
            parser.error("Debe especificar --input o config/analysis.yaml.")
        run_m3_kde(cfg)
        return 0

    if args.crs_epsg:
        validate_metric_crs(args.crs_epsg)

    df = pd.read_parquet(args.input) if str(args.input).lower().endswith(".parquet") else pd.read_csv(args.input)
    if args.window_wkt is None:
        parser.error("Debe especificar --window-wkt.")
    w_poly = shapely_wkt.loads(Path(args.window_wkt).read_text(encoding="utf-8"))

    x_col = "x_km" if "x_km" in df.columns else "x"
    y_col = "y_km" if "y_km" in df.columns else "y"
    marks = df[args.mark_col].to_numpy() if args.mark_col and args.mark_col in df.columns else None

    arr, tr_km, _ = estimate_kde_surface(
        df[x_col].to_numpy(),
        df[y_col].to_numpy(),
        window_poly_km=w_poly,
        bandwidth_km=float(args.bandwidth_km),
        estimator=args.estimator,
        marks=marks,
        grid_res_km=float(args.grid_res_km),
    )
    if args.output_tif:
        write_geotiff(
            args.output_tif,
            arr,
            transform=tr_km,
            crs_str=args.crs_epsg,
            scale_to_meters=False,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
