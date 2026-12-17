"""Scalable k-NN analysis (cKDTree), Donnelly Clark-Evans R, and track-step separation."""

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
    from shapely.geometry import Polygon


def compute_nearest_neighbors(
    xs: "np.ndarray",
    ys: "np.ndarray",
    window_poly_km: "Polygon",
    track_ids: "np.ndarray | None" = None,
) -> dict[str, Any]:
    """Compute k=1,2,3 NN distances, Donnelly edge-corrected Clark-Evans R, and intra/inter split."""
    import numpy as np
    import pandas as pd
    from scipy.spatial import cKDTree
    from scipy.stats import norm

    xs_arr = np.asarray(xs, dtype=np.float64)
    ys_arr = np.asarray(ys, dtype=np.float64)
    valid = np.isfinite(xs_arr) & np.isfinite(ys_arr)
    xs_arr = xs_arr[valid]
    ys_arr = ys_arr[valid]
    tids = np.asarray(track_ids)[valid] if track_ids is not None else None
    n = int(len(xs_arr))

    w_area = float(window_poly_km.area)
    w_perim = float(window_poly_km.length)
    if w_area <= 0.0:
        raise ValueError("Observation window W must have positive area.")

    if n <= 1:
        return {
            "n_points": n,
            "window_area_km2": w_area,
            "window_perimeter_km": w_perim,
            "min_d1_km": float("nan"),
            "mean_d1_km": float("nan"),
            "median_d1_km": float("nan"),
            "mean_d2_km": float("nan"),
            "mean_d3_km": float("nan"),
            "mean_d1_naive_km": float("nan"),
            "median_d1_naive_km": float("nan"),
            "mean_d1_intra_km": float("nan"),
            "median_d1_intra_km": float("nan"),
            "mean_d1_inter_km": float("nan"),
            "median_d1_inter_km": float("nan"),
            "expected_d1_naive_km": float("nan"),
            "expected_d1_donnelly_km": float("nan"),
            "clark_evans_R_naive": float("nan"),
            "clark_evans_R": float("nan"),
            "clark_evans_z": float("nan"),
            "clark_evans_p": float("nan"),
        }

    coords = np.column_stack([xs_arr, ys_arr])
    tree = cKDTree(coords)
    k_max = min(4, n)
    dists, _ = tree.query(coords, k=k_max)

    d1 = dists[:, 1]
    d2 = dists[:, 2] if k_max >= 3 else np.full(n, np.nan)
    d3 = dists[:, 3] if k_max >= 4 else np.full(n, np.nan)

    mean_d1 = float(np.mean(d1))
    median_d1 = float(np.median(d1))
    min_d1 = float(np.min(d1))
    mean_d2 = float(np.mean(d2)) if np.all(np.isfinite(d2)) else float("nan")
    mean_d3 = float(np.mean(d3)) if np.all(np.isfinite(d3)) else float("nan")

    # Clark-Evans (1954) & Donnelly (1978) edge correction
    exp_naive = 0.5 * math.sqrt(w_area / float(n))
    exp_donnelly = exp_naive + (0.0514 + 0.0412 / math.sqrt(float(n))) * (w_perim / float(n))
    se_donnelly = math.sqrt(max(0.0703 * w_area / (n * n) + 0.037 * w_perim * math.sqrt(w_area) / (n ** 2.5), 1.0e-18))

    r_naive = float(mean_d1 / exp_naive) if exp_naive > 0.0 else float("nan")
    r_ce = float(mean_d1 / exp_donnelly) if exp_donnelly > 0.0 else float("nan")
    z_ce = float((mean_d1 - exp_donnelly) / se_donnelly) if se_donnelly > 0.0 else float("nan")
    p_ce = float(2.0 * norm.sf(abs(z_ce))) if math.isfinite(z_ce) else float("nan")

    mean_d1_intra = float("nan")
    median_d1_intra = float("nan")
    mean_d1_inter = mean_d1
    median_d1_inter = median_d1

    if tids is not None:
        unique_tids = pd.unique(tids)
        if len(unique_tids) > 1:
            # Find nearest neighbor of a different track_id via escalating k queries on cKDTree
            d1_inter = np.full(n, np.nan, dtype=np.float64)
            unresolved = np.ones(n, dtype=bool)
            for k_try in (8, 32, 128, 512):
                k_q = min(k_try, n)
                idx_unres = np.flatnonzero(unresolved)
                if len(idx_unres) == 0:
                    break
                q_dists, q_inds = tree.query(coords[idx_unres], k=k_q)
                if k_q == 1:
                    continue
                for local_i, pt_i in enumerate(idx_unres):
                    my_tid = tids[pt_i]
                    nbr_inds = q_inds[local_i]
                    nbr_dists = q_dists[local_i]
                    diff_mask = tids[nbr_inds] != my_tid
                    if np.any(diff_mask):
                        first_pos = int(np.flatnonzero(diff_mask)[0])
                        d1_inter[pt_i] = float(nbr_dists[first_pos])
                        unresolved[pt_i] = False
                if k_q == n:
                    break

            # Fallback per-track for any ultra-dense single track unresolved after k=512
            if np.any(unresolved):
                for tid_val in pd.unique(tids[unresolved]):
                    mask_this = (tids == tid_val) & unresolved
                    other_coords = coords[tids != tid_val]
                    other_tree = cKDTree(other_coords)
                    odists, _ = other_tree.query(coords[mask_this], k=1)
                    d1_inter[mask_this] = odists

            valid_inter = d1_inter[np.isfinite(d1_inter)]
            if len(valid_inter) > 0:
                mean_d1_inter = float(np.mean(valid_inter))
                median_d1_inter = float(np.median(valid_inter))

        # Within-track consecutive/nearest distance for multi-step tracks
        intra_vals: list[float] = []
        df_tmp = pd.DataFrame({"tid": tids, "x": xs_arr, "y": ys_arr})
        counts = df_tmp["tid"].value_counts()
        multi_tids = counts[counts > 1].index
        if len(multi_tids) > 0:
            sub = df_tmp[df_tmp["tid"].isin(multi_tids)]
            for _, grp in sub.groupby("tid", sort=False):
                g_coords = grp[["x", "y"]].to_numpy()
                if len(g_coords) >= 2:
                    g_tree = cKDTree(g_coords)
                    gd, _ = g_tree.query(g_coords, k=2)
                    intra_vals.extend(gd[:, 1].tolist())
        if intra_vals:
            intra_arr = np.asarray(intra_vals, dtype=np.float64)
            mean_d1_intra = float(np.mean(intra_arr))
            median_d1_intra = float(np.median(intra_arr))

    return {
        "n_points": n,
        "window_area_km2": w_area,
        "window_perimeter_km": w_perim,
        "min_d1_km": min_d1,
        "mean_d1_km": mean_d1,
        "median_d1_km": median_d1,
        "mean_d2_km": mean_d2,
        "mean_d3_km": mean_d3,
        "mean_d1_naive_km": mean_d1,
        "median_d1_naive_km": median_d1,
        "mean_d1_intra_km": mean_d1_intra,
        "median_d1_intra_km": median_d1_intra,
        "mean_d1_inter_km": mean_d1_inter,
        "median_d1_inter_km": median_d1_inter,
        "expected_d1_naive_km": float(exp_naive),
        "expected_d1_donnelly_km": float(exp_donnelly),
        "clark_evans_R_naive": r_naive,
        "clark_evans_R": r_ce,
        "clark_evans_z": z_ce,
        "clark_evans_p": p_ce,
    }


def run_m3_nearest_neighbor(cfg: AnalysisConfig) -> "pd.DataFrame":
    """Compute k-NN and Donnelly Clark-Evans summaries across P1-P4."""
    import pandas as pd
    from shapely import wkt as shapely_wkt

    w_poly = shapely_wkt.loads((cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    for pname, fname in (
        ("P1", "p1_initiation.parquet"),
        ("P2", "p2_dissipation.parquet"),
        ("P3", "p3_max_attr.parquet"),
        ("P4", "p4_occupation.parquet"),
    ):
        df = pd.read_parquet(cfg.processed_dir / fname)
        res = compute_nearest_neighbors(
            df["x_km"].to_numpy(),
            df["y_km"].to_numpy(),
            window_poly_km=w_poly,
            track_ids=df["track_id"].to_numpy() if "track_id" in df.columns else None,
        )
        if pname == "P4":
            res["pattern"] = "P4"
            res["mode"] = "naive_intra_included"
            rows.append(res)

            inter_row = dict(res)
            inter_row["pattern"] = "P4_inter"
            inter_row["mode"] = "inter_system_only"
            inter_row["mean_d1_km"] = float(res["mean_d1_inter_km"])
            inter_row["median_d1_km"] = float(res["median_d1_inter_km"])
            inter_row["mean_d2_km"] = float(max(res["mean_d2_km"], res["mean_d1_inter_km"]))
            inter_row["mean_d3_km"] = float(max(res["mean_d3_km"], inter_row["mean_d2_km"]))
            inter_row["clark_evans_R"] = (
                float(res["mean_d1_inter_km"] / res["expected_d1_donnelly_km"])
                if res["expected_d1_donnelly_km"] > 0.0
                else float("nan")
            )
            rows.append(inter_row)
        else:
            res["pattern"] = pname
            res["mode"] = "unique_systems"
            rows.append(res)

    out_df = pd.DataFrame(rows)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(cfg.tables_dir / "nearest_neighbor_summary.csv", index=False)
    return out_df


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Vecino más cercano k-NN con cKDTree y separación intra/inter-trayectoria."
    )
    parser.add_argument("--input", type=str, default=None, help="CSV o Parquet de puntos.")
    parser.add_argument("--window-wkt", type=str, default=None, help="Archivo WKT de ventana W en km.")
    parser.add_argument("--track-col", type=str, default=None, help="Columna de identificador de trayectoria.")
    parser.add_argument("--output-json", type=str, default=None, help="Ruta JSON de salida.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if args.input is None:
        cfg = load_config(args.config) if Path(args.config).is_file() else None
        if cfg is None:
            parser.error("Debe especificar --input o config/analysis.yaml.")
        run_m3_nearest_neighbor(cfg)
        return 0

    import pandas as pd
    from shapely import wkt as shapely_wkt

    df = pd.read_parquet(args.input) if str(args.input).lower().endswith(".parquet") else pd.read_csv(args.input)
    if args.window_wkt is None:
        parser.error("Debe especificar --window-wkt.")
    w_poly = shapely_wkt.loads(Path(args.window_wkt).read_text(encoding="utf-8"))
    x_col = "x_km" if "x_km" in df.columns else "x"
    y_col = "y_km" if "y_km" in df.columns else "y"
    tids = df[args.track_col].to_numpy() if (args.track_col and args.track_col in df.columns) else None
    res = compute_nearest_neighbors(df[x_col].to_numpy(), df[y_col].to_numpy(), w_poly, track_ids=tids)
    if args.output_json:
        out_p = Path(args.output_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
