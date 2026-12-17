"""Square and hexagonal quadrat grids clipped to window W with partial-cell correction."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import chi2 as scipy_chi2
from shapely import affinity, wkt as shapely_wkt
from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

from point_patterns.config import AnalysisConfig, load_config


def _build_grid_polygons(
    window_poly: Polygon,
    cell_size_km: float,
    grid_type: str = "square",
    origin_shift_frac: tuple[float, float] = (0.0, 0.0),
    rotation_deg: float = 0.0,
) -> list[Polygon]:
    """Generate square or regular-hexagonal cells clipped strictly to window W."""
    if not math.isfinite(cell_size_km) or cell_size_km <= 0.0:
        raise ValueError(f"cell_size_km must be strictly positive and finite (got {cell_size_km!r})")

    work_w = window_poly
    if abs(rotation_deg) > 1.0e-12:
        work_w = affinity.rotate(window_poly, -rotation_deg, origin=window_poly.centroid)

    minx, miny, maxx, maxy = work_w.bounds
    sx = float(origin_shift_frac[0]) * cell_size_km
    sy = float(origin_shift_frac[1]) * cell_size_km
    pad = cell_size_km * 1.5

    raw_cells: list[Polygon] = []
    if grid_type == "square":
        if abs(rotation_deg) <= 1.0e-12:
            x_start = minx + sx - (cell_size_km if sx > 1.0e-12 else 0.0)
            y_start = miny + sy - (cell_size_km if sy > 1.0e-12 else 0.0)
            xs = np.arange(x_start, maxx - 1.0e-9, cell_size_km)
            ys = np.arange(y_start, maxy - 1.0e-9, cell_size_km)
        else:
            xs = np.arange(minx - pad + sx, maxx + pad, cell_size_km)
            ys = np.arange(miny - pad + sy, maxy + pad, cell_size_km)
        for x0 in xs:
            for y0 in ys:
                raw_cells.append(
                    Polygon(
                        [
                            (float(x0), float(y0)),
                            (float(x0 + cell_size_km), float(y0)),
                            (float(x0 + cell_size_km), float(y0 + cell_size_km)),
                            (float(x0), float(y0 + cell_size_km)),
                        ]
                    )
                )
    elif grid_type == "hex":
        # Regular flat-top hexagon with flat-to-flat spacing == cell_size_km (or radius R = cell_size_km / sqrt(3))
        r = cell_size_km / math.sqrt(3.0)
        dx = 1.5 * r
        dy = math.sqrt(3.0) * r
        nx = int(math.ceil((maxx - minx + 2 * pad) / dx)) + 2
        ny = int(math.ceil((maxy - miny + 2 * pad) / dy)) + 2
        x_start = minx - pad + sx
        y_start = miny - pad + sy
        angles = [math.radians(60.0 * k) for k in range(6)]
        for col in range(nx):
            cx = x_start + col * dx
            y_off = (0.5 * dy) if (col % 2 == 1) else 0.0
            for row in range(ny):
                cy = y_start + row * dy + y_off
                verts = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]
                raw_cells.append(Polygon(verts))
    else:
        raise ValueError(f"Unsupported grid_type '{grid_type}'. Use 'square' or 'hex'.")

    if abs(rotation_deg) > 1.0e-12:
        raw_cells = [
            affinity.rotate(c, rotation_deg, origin=window_poly.centroid) for c in raw_cells
        ]

    tree = STRtree(raw_cells)
    cand_indices = tree.query(window_poly, predicate="intersects")
    clipped: list[Polygon] = []
    full_area = cell_size_km**2 if grid_type == "square" else (3.0 * math.sqrt(3.0) / 2.0) * (cell_size_km / math.sqrt(3.0)) ** 2
    min_keep = 1.0e-6 * full_area

    for idx in sorted(cand_indices):
        inter = raw_cells[int(idx)].intersection(window_poly)
        if not inter.is_empty and inter.area > min_keep:
            clipped.append(inter)
    return clipped


def evaluate_quadrats(
    xs: np.ndarray,
    ys: np.ndarray,
    window_poly_km: Polygon,
    cell_size_km: float,
    grid_type: str = "square",
    mc_sims: int = 999,
    seed: int = 42,
    marks: np.ndarray | None = None,
    origin_shift_frac: tuple[float, float] = (0.0, 0.0),
    rotation_deg: float = 0.0,
) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Compute clipped quadrat counts, area-weighted chi2, VMR, Morisita, and Monte Carlo test."""
    if not math.isfinite(cell_size_km) or cell_size_km <= 0.0:
        raise ValueError(f"cell_size_km must be positive and finite (got {cell_size_km!r})")
    if mc_sims < 1:
        raise ValueError(f"mc_sims must be >= 1 (got {mc_sims})")

    cells = _build_grid_polygons(
        window_poly_km,
        cell_size_km=cell_size_km,
        grid_type=grid_type,
        origin_shift_frac=origin_shift_frac,
        rotation_deg=rotation_deg,
    )
    areas = np.array([float(c.area) for c in cells], dtype=np.float64)
    total_area = float(np.sum(areas))
    k_cells = len(cells)

    xs_arr = np.asarray(xs, dtype=np.float64)
    ys_arr = np.asarray(ys, dtype=np.float64)
    valid = np.isfinite(xs_arr) & np.isfinite(ys_arr)
    xs_arr = xs_arr[valid]
    ys_arr = ys_arr[valid]
    m_arr = np.asarray(marks, dtype=np.float64)[valid] if marks is not None else None

    obs = np.zeros(k_cells, dtype=np.int64)
    point_cell = np.full(len(xs_arr), -1, dtype=np.int64)

    if len(xs_arr) > 0 and k_cells > 0:
        import shapely

        pts_geom = shapely.points(xs_arr, ys_arr)
        tree = STRtree(cells)
        hit_pt, hit_cell = tree.query(pts_geom, predicate="covered_by")
        if len(hit_pt) > 0:
            order = np.lexsort((hit_cell, hit_pt))
            hit_pt = hit_pt[order]
            hit_cell = hit_cell[order]
            first_mask = np.concatenate(([True], hit_pt[1:] != hit_pt[:-1]))
            chosen_pts = hit_pt[first_mask]
            chosen_cells = hit_cell[first_mask]
            point_cell[chosen_pts] = chosen_cells
            obs[:] = np.bincount(chosen_cells, minlength=k_cells)

    n_in_w = int(np.sum(obs))
    if k_cells == 0 or total_area <= 0.0:
        raise ValueError("Clipped quadrat grid is empty inside observation window W.")

    probs = areas / total_area
    exp = float(n_in_w) * probs

    if n_in_w == 0:
        chi2_obs = 0.0
        p_chi2 = 1.0
        p_mc = 1.0
        vmr = 0.0
        morisita = 1.0
        pct_lt_5 = 100.0
        chi2_violated = True
    else:
        chi2_obs = float(np.sum(((obs.astype(np.float64) - exp) ** 2) / np.maximum(exp, 1.0e-12)))
        df_chi2 = max(k_cells - 1, 1)
        p_chi2 = float(scipy_chi2.sf(chi2_obs, df=df_chi2))
        pct_lt_5 = float(np.mean(exp < 5.0) * 100.0)
        chi2_violated = bool(np.mean(exp < 5.0) > 0.20)

        mean_o = float(np.mean(obs))
        var_o = float(np.var(obs, ddof=1)) if k_cells > 1 else 0.0
        vmr = float(var_o / mean_o) if mean_o > 0.0 else 0.0

        # Area-corrected Morisita index: reduces to K * sum O_k(O_k-1) / (N(N-1)) when areas are equal
        if n_in_w > 1:
            morisita = float(total_area * np.sum(obs * (obs - 1.0) / areas) / (n_in_w * (n_in_w - 1.0)))
        else:
            morisita = 1.0

        rng = np.random.default_rng(int(seed))
        sim_counts = rng.multinomial(n_in_w, probs, size=int(mc_sims)).astype(np.float64)
        sim_chi2 = np.sum(((sim_counts - exp[None, :]) ** 2) / np.maximum(exp[None, :], 1.0e-12), axis=1)
        exceed = int(np.sum(sim_chi2 >= chi2_obs - 1.0e-12))
        p_mc = float((1 + exceed) / (int(mc_sims) + 1))

    mark_mean = np.full(k_cells, np.nan, dtype=np.float64)
    mark_median = np.full(k_cells, np.nan, dtype=np.float64)
    if m_arr is not None:
        for cid in range(k_cells):
            vals = m_arr[point_cell == cid]
            vals = vals[np.isfinite(vals)]
            if len(vals) > 0:
                mark_mean[cid] = float(np.mean(vals))
                mark_median[cid] = float(np.median(vals))

    cell_records = {
        "cell_id": np.arange(k_cells, dtype=np.int64),
        "area_km2": areas,
        "O_k": obs,
        "E_k": exp,
        "intensity_km2": obs.astype(np.float64) / areas,
        "pearson_resid": (obs.astype(np.float64) - exp) / np.sqrt(np.maximum(exp, 1.0e-12)),
    }
    if m_arr is not None:
        cell_records["mark_mean"] = mark_mean
        cell_records["mark_median"] = mark_median

    cells_gdf = gpd.GeoDataFrame(cell_records, geometry=cells)

    summary = {
        "grid_type": grid_type,
        "cell_size_km": float(cell_size_km),
        "n_cells": int(k_cells),
        "n_points_total": int(len(xs_arr)),
        "n_points_in_W": int(n_in_w),
        "sum_area_km2": float(total_area),
        "window_area_km2": float(window_poly_km.area),
        "chi2": float(chi2_obs),
        "df": int(max(k_cells - 1, 1)),
        "p_chi2": float(p_chi2),
        "p_mc": float(p_mc),
        "M_sims": int(mc_sims),
        "seed": int(seed),
        "vmr": float(vmr),
        "morisita": float(morisita),
        "pct_expected_lt_5": float(pct_lt_5),
        "chi2_assumption_violated": bool(chi2_violated),
        "sparse_warning": bool(chi2_violated),
    }
    return cells_gdf, summary


def run_m3_quadrats(cfg: AnalysisConfig) -> dict[str, pd.DataFrame]:
    """Run square and hexagonal quadrat analyses plus MAUP sensitivity on P1-P4."""
    wkt_km = (cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8")
    window_poly_km = shapely_wkt.loads(wkt_km)
    gdf_w_m = gpd.read_file(cfg.processed_dir / "window_w.gpkg")
    metric_crs = gdf_w_m.crs

    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")

    seed = cfg.get_r_seed("quadrats_mc")
    summary_rows: list[dict[str, Any]] = []
    maup_rows: list[dict[str, Any]] = []

    for pname, df in (("P1", p1), ("P2", p2), ("P3", p3), ("P4", p4)):
        xs = df["x_km"].to_numpy()
        ys = df["y_km"].to_numpy()
        marks = df["max_pp"].to_numpy() if "max_pp" in df.columns else None

        for gtype, sizes in (
            ("square", cfg.quadrats["square_sizes_km"]),
            ("hex", cfg.quadrats["hex_spacings_km"]),
        ):
            for idx_s, csize in enumerate(sizes):
                cells_gdf, summ = evaluate_quadrats(
                    xs,
                    ys,
                    window_poly_km=window_poly_km,
                    cell_size_km=float(csize),
                    grid_type=gtype,
                    mc_sims=cfg.mc_nsim,
                    seed=seed + idx_s,
                    marks=marks,
                )
                summ["pattern"] = pname
                summ["occupation_note"] = (
                    "Conteo de pasos de permanencia (no independiente)"
                    if pname == "P4"
                    else "Sistemas únicos por track_id"
                )
                summary_rows.append(summ)

                # Save canonical P1 50 km square & hex geometries and cells table
                if pname == "P1" and abs(float(csize) - 50.0) < 1.0e-6:
                    cells_m = cells_gdf.copy()
                    cells_m["geometry"] = [
                        affinity.scale(g, xfact=1000.0, yfact=1000.0, origin=(0.0, 0.0))
                        for g in cells_m.geometry
                    ]
                    cells_m = cells_m.set_crs(metric_crs)
                    cfg.geospatial_dir.mkdir(parents=True, exist_ok=True)
                    cells_m.to_file(
                        cfg.geospatial_dir / f"quadrat_p1_{gtype}_50km.gpkg",
                        driver="GPKG",
                    )
                    if gtype == "square":
                        cells_gdf.drop(columns=["geometry"]).to_csv(
                            cfg.tables_dir / "quadrat_cells_p1_square_50km.csv",
                            index=False,
                        )

        # MAUP origin shift and rotation sensitivity on P1 (50 km square & hex)
        if pname == "P1":
            for variant_id, gtype, csize, shift, rot in (
                ("sq_25km", "square", 25.0, (0.0, 0.0), 0.0),
                ("sq_50km_baseline", "square", 50.0, (0.0, 0.0), 0.0),
                ("sq_50km_shift_half", "square", 50.0, (0.5, 0.5), 0.0),
                ("sq_50km_rot_15deg", "square", 50.0, (0.0, 0.0), 15.0),
                ("sq_100km", "square", 100.0, (0.0, 0.0), 0.0),
                ("hex_50km", "hex", 50.0, (0.0, 0.0), 0.0),
                ("hex_50km_shift", "hex", 50.0, (0.5, 0.25), 0.0),
            ):
                _, m_summ = evaluate_quadrats(
                    xs,
                    ys,
                    window_poly_km=window_poly_km,
                    cell_size_km=csize,
                    grid_type=gtype,
                    mc_sims=cfg.mc_nsim,
                    seed=seed,
                    origin_shift_frac=shift,
                    rotation_deg=rot,
                )
                m_summ["pattern"] = pname
                m_summ["variant_id"] = variant_id
                m_summ["origin_shift"] = str(shift)
                m_summ["rotation_deg"] = rot
                maup_rows.append(m_summ)

    summary_df = pd.DataFrame(summary_rows)
    maup_df = pd.DataFrame(maup_rows)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(cfg.tables_dir / "quadrat_summary.csv", index=False)
    maup_df.to_csv(cfg.tables_dir / "quadrat_maup_sensitivity.csv", index=False)
    return {"summary": summary_df, "maup": maup_df}


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Análisis por cuadrantes cuadrados/hexagonales recortados a W.")
    parser.add_argument("--input", type=str, default=None, help="CSV o Parquet de puntos (x_km, y_km).")
    parser.add_argument("--window-wkt", type=str, default=None, help="Ruta al archivo WKT de la ventana W.")
    parser.add_argument("--cell-size-km", type=float, default=50.0, help="Tamaño de celda en km (> 0).")
    parser.add_argument("--grid-type", type=str, default="square", choices=["square", "hex"])
    parser.add_argument("--mc-sims", type=int, default=999, help="Número de simulaciones Monte Carlo.")
    parser.add_argument("--seed", type=int, default=None, help="Semilla determinística.")
    parser.add_argument("--output-json", type=str, default=None, help="Ruta de salida JSON.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config) if Path(args.config).is_file() else None

    if args.input is None:
        if cfg is None:
            parser.error("Debe especificar --input o config/analysis.yaml.")
        run_m3_quadrats(cfg)
        return 0

    df = pd.read_parquet(args.input) if str(args.input).lower().endswith(".parquet") else pd.read_csv(args.input)
    if args.window_wkt is None:
        parser.error("Debe especificar --window-wkt.")
    w_poly = shapely_wkt.loads(Path(args.window_wkt).read_text(encoding="utf-8"))
    x_col = "x_km" if "x_km" in df.columns else "x"
    y_col = "y_km" if "y_km" in df.columns else "y"
    seed = args.seed if args.seed is not None else (cfg.get_r_seed("quadrats_mc") if cfg else 42)
    _, summ = evaluate_quadrats(
        df[x_col].to_numpy() if len(df) else np.empty(0),
        df[y_col].to_numpy() if len(df) else np.empty(0),
        window_poly_km=w_poly,
        cell_size_km=float(args.cell_size_km),
        grid_type=args.grid_type,
        mc_sims=int(args.mc_sims),
        seed=int(seed),
    )
    if args.output_json:
        out_p = Path(args.output_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(summ, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
