"""Centrography metrics: mean/median/weighted centers, SD, SDE, anisotropy, and hulls."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

from point_patterns.config import AnalysisConfig, load_config

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd


def _read_points_table(path: Path | str) -> "pd.DataFrame":
    import pandas as pd

    p = Path(path)
    if p.suffix.lower() == ".parquet":
        return pd.read_parquet(p)
    return pd.read_csv(p)


def compute_centrography(
    xs: "np.ndarray",
    ys: "np.ndarray",
    weights: "np.ndarray | None" = None,
) -> dict[str, Any]:
    """Compute central tendency, dispersion, standard deviational ellipse, and descriptive hulls."""
    import numpy as np
    from pointpats import centrography as pp_cent
    from shapely import minimum_rotated_rectangle
    from shapely.geometry import MultiPoint

    xs_arr = np.asarray(xs, dtype=np.float64)
    ys_arr = np.asarray(ys, dtype=np.float64)
    valid = np.isfinite(xs_arr) & np.isfinite(ys_arr)
    xs_arr = xs_arr[valid]
    ys_arr = ys_arr[valid]
    n = int(len(xs_arr))

    if weights is not None:
        w_arr = np.asarray(weights, dtype=np.float64)[valid]
        if len(w_arr) == 0 or not np.all(np.isfinite(w_arr)) or np.any(w_arr < 0.0) or float(np.sum(w_arr)) <= 0.0:
            raise ValueError(
                "Centrography weights must be finite, non-negative, and have a strictly positive sum."
            )
    else:
        w_arr = None

    if n == 0:
        return {
            "n_points": 0,
            "mean_x_km": float("nan"),
            "mean_y_km": float("nan"),
            "median_x_km": float("nan"),
            "median_y_km": float("nan"),
            "manhattan_x_km": float("nan"),
            "manhattan_y_km": float("nan"),
            "weighted_mean_x_km": None,
            "weighted_mean_y_km": None,
            "std_distance_km": float("nan"),
            "sde_major_km": float("nan"),
            "sde_minor_km": float("nan"),
            "sde_angle_deg": float("nan"),
            "anisotropy": float("nan"),
            "hull_area_km2": 0.0,
            "mrr_area_km2": 0.0,
        }

    coords = np.column_stack([xs_arr, ys_arr])
    mean_xy = pp_cent.mean_center(coords)
    mean_x, mean_y = float(mean_xy[0]), float(mean_xy[1])

    if n == 1:
        med_x, med_y = mean_x, mean_y
        man_x, man_y = mean_x, mean_y
        std_dist = 0.0
        sde_major = 0.0
        sde_minor = 0.0
        sde_angle = 0.0
        anisotropy = 0.0
        hull_area = 0.0
        mrr_area = 0.0
    else:
        med_xy = pp_cent.euclidean_median(coords)
        man_xy = pp_cent.manhattan_median(coords)
        med_x, med_y = float(med_xy[0]), float(med_xy[1])
        man_x, man_y = float(man_xy[0]), float(man_xy[1])
        std_dist = float(pp_cent.std_distance(coords))

        dx = xs_arr - mean_x
        dy = ys_arr - mean_y
        # Yuill (1971) / pointpats.centrography.ellipse semi-axes convention: sqrt(2) * std along principal axes
        cov = np.array(
            [
                [float(np.mean(dx * dx)), float(np.mean(dx * dy))],
                [float(np.mean(dx * dy)), float(np.mean(dy * dy))],
            ],
            dtype=np.float64,
        )
        eigvals, eigvecs = np.linalg.eigh(cov)
        order = np.argsort(eigvals)[::-1]
        eigvals = np.maximum(eigvals[order], 0.0)
        eigvecs = eigvecs[:, order]
        sde_major = float(math.sqrt(2.0 * float(eigvals[0])))
        sde_minor = float(math.sqrt(2.0 * float(eigvals[1])))
        if sde_minor <= 1.0e-12:
            sde_minor = 0.0
        sde_angle = float(math.degrees(math.atan2(float(eigvecs[1, 0]), float(eigvecs[0, 0]))) % 180.0)
        anisotropy = float(1.0 - sde_minor / sde_major) if sde_major > 0.0 else 0.0

        mp = MultiPoint(coords)
        hull_area = float(mp.convex_hull.area)
        mrr_area = float(minimum_rotated_rectangle(mp).area)

    if w_arr is not None:
        w_xy = pp_cent.weighted_mean_center(coords, w_arr)
        w_x: float | None = float(w_xy[0])
        w_y: float | None = float(w_xy[1])
    else:
        w_x = None
        w_y = None

    return {
        "n_points": n,
        "mean_x_km": mean_x,
        "mean_y_km": mean_y,
        "median_x_km": med_x,
        "median_y_km": med_y,
        "manhattan_x_km": man_x,
        "manhattan_y_km": man_y,
        "weighted_mean_x_km": w_x,
        "weighted_mean_y_km": w_y,
        "std_distance_km": std_dist,
        "sde_major_km": sde_major,
        "sde_minor_km": sde_minor,
        "sde_angle_deg": sde_angle,
        "anisotropy": anisotropy,
        "hull_area_km2": hull_area,
        "mrr_area_km2": mrr_area,
    }


def run_m3_centrography(cfg: AnalysisConfig) -> dict[str, "pd.DataFrame"]:
    """Compute and persist centrography summary and temporal period shifts for P1-P4."""
    import pandas as pd

    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")

    summary_rows: list[dict[str, Any]] = []
    specs = [
        ("P1", p1, "max_pp", "Un sistema único por trayectoria (iniciación observada)"),
        ("P2", p2, "max_pp", "Un sistema único por trayectoria (disipación observada)"),
        ("P3", p3, "max_pp", "Un sistema único por trayectoria (máximo max_pp)"),
        ("P4", p4, "max_pp", "Ocupación espacio-temporal ponderada por permanencia (no independiente entre pasos de un mismo track_id)"),
    ]
    for pname, df, wcol, note in specs:
        res = compute_centrography(
            df["x_km"].to_numpy(),
            df["y_km"].to_numpy(),
            weights=df[wcol].clip(lower=0.0).to_numpy() if wcol in df.columns else None,
        )
        res_area = compute_centrography(
            df["x_km"].to_numpy(),
            df["y_km"].to_numpy(),
            weights=df["area_tb"].clip(lower=0.0).to_numpy() if "area_tb" in df.columns else None,
        )
        res["pattern"] = pname
        res["weight_col"] = wcol
        res["weighted_area_x_km"] = res_area["weighted_mean_x_km"]
        res["weighted_area_y_km"] = res_area["weighted_mean_y_km"]
        res["occupation_note"] = note
        summary_rows.append(res)

    summary_df = pd.DataFrame(summary_rows)

    # Period, seasonal, and day/night centrography shifts
    shift_rows: list[dict[str, Any]] = []
    for pname, df in (("P1", p1), ("P2", p2), ("P3", p3)):
        loc = pd.to_datetime(df["time_local"])
        decades = [
            ("periodo_2001_2010", (loc.dt.year >= 2001) & (loc.dt.year <= 2010)),
            ("periodo_2011_2020", (loc.dt.year >= 2011) & (loc.dt.year <= 2020)),
            ("estacion_DEF", loc.dt.month.isin([12, 1, 2])),
            ("estacion_MAM", loc.dt.month.isin([3, 4, 5])),
            ("estacion_JJA", loc.dt.month.isin([6, 7, 8])),
            ("estacion_SON", loc.dt.month.isin([9, 10, 11])),
            ("diurno_dia_06_17", (loc.dt.hour >= 6) & (loc.dt.hour <= 17)),
            ("diurno_noche_18_05", (loc.dt.hour < 6) | (loc.dt.hour > 17)),
        ]
        for label, mask in decades:
            sub = df[mask]
            res = compute_centrography(
                sub["x_km"].to_numpy(),
                sub["y_km"].to_numpy(),
                weights=sub["max_pp"].clip(lower=0.0).to_numpy(),
            )
            res["pattern"] = pname
            res["stratum"] = label
            shift_rows.append(res)

    # P1 -> P2 propagation vector summary
    r1 = summary_df[summary_df["pattern"] == "P1"].iloc[0]
    r2 = summary_df[summary_df["pattern"] == "P2"].iloc[0]
    dx_12 = float(r2["mean_x_km"] - r1["mean_x_km"])
    dy_12 = float(r2["mean_y_km"] - r1["mean_y_km"])
    shift_rows.append(
        {
            "pattern": "P1_a_P2_desplazamiento",
            "stratum": "ciclo_vida_global",
            "n_points": int(r1["n_points"]),
            "mean_x_km": dx_12,
            "mean_y_km": dy_12,
            "median_x_km": float(r2["median_x_km"] - r1["median_x_km"]),
            "median_y_km": float(r2["median_y_km"] - r1["median_y_km"]),
            "manhattan_x_km": float(r2["manhattan_x_km"] - r1["manhattan_x_km"]),
            "manhattan_y_km": float(r2["manhattan_y_km"] - r1["manhattan_y_km"]),
            "weighted_mean_x_km": None,
            "weighted_mean_y_km": None,
            "std_distance_km": float(math.hypot(dx_12, dy_12)),
            "sde_major_km": float("nan"),
            "sde_minor_km": float("nan"),
            "sde_angle_deg": float(math.degrees(math.atan2(dy_12, dx_12)) % 360.0),
            "anisotropy": float("nan"),
            "hull_area_km2": float("nan"),
            "mrr_area_km2": float("nan"),
        }
    )

    shifts_df = pd.DataFrame(shift_rows)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(cfg.tables_dir / "centrography_summary.csv", index=False)
    shifts_df.to_csv(cfg.tables_dir / "centrography_temporal_shifts.csv", index=False)
    return {"summary": summary_df, "shifts": shifts_df}


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Análisis centrográfico métrico (Frente C).")
    parser.add_argument("--input", type=str, default=None, help="CSV o Parquet de puntos proyectados.")
    parser.add_argument("--weight-col", type=str, default=None, help="Columna de peso positivo.")
    parser.add_argument("--output-json", type=str, default=None, help="Salida JSON de métricas centrográficas.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if args.input is None:
        cfg = load_config(args.config)
        run_m3_centrography(cfg)
        return 0

    df = _read_points_table(args.input)
    x_col = "x_km" if "x_km" in df.columns else "x"
    y_col = "y_km" if "y_km" in df.columns else "y"
    weights = df[args.weight_col].to_numpy() if args.weight_col else None
    res = compute_centrography(df[x_col].to_numpy(), df[y_col].to_numpy(), weights=weights)
    if args.output_json:
        out_p = Path(args.output_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
