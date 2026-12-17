"""Compute Tema 2 Part 2.1 (Areal Exploratory: Cap. 11 Choropleths, Cap. 12 W & GISA, Cap. 13 LISA)
across P1-P6.2 on both 24 real GADM departments and 775 20x20 km cells in W.
"""

from __future__ import annotations

import json
import math
import sys
import time
import warnings
from pathlib import Path
from typing import Any

import esda
import libpysal
import mapclassify
import numpy as np
from scipy.spatial.distance import pdist, squareform
from scipy.stats import gaussian_kde

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from areal_common import (  # noqa: E402
    AREAL_DIR,
    DATASET_IDS,
    SEED,
    _bridge_islands,
    assert_all_finite,
    build_areal_base,
    compute_normalized_lifecycle_spatial,
    extract_unique_edges,
    load_mcs_masks_km,
    load_or_build_mask_aggregations,
    row_std_lag,
    safe_float,
)


def _benjamini_hochberg(p_vals: np.ndarray) -> np.ndarray:
    p = np.asarray(p_vals, dtype=float)
    n = len(p)
    if n == 0:
        return p
    order = np.argsort(p)
    ranked = p[order]
    adj = np.empty(n, dtype=float)
    min_val = 1.0
    for rank_idx in range(n - 1, -1, -1):
        val = ranked[rank_idx] * n / float(rank_idx + 1)
        min_val = min(min_val, val)
        adj[rank_idx] = min_val
    out = np.empty(n, dtype=float)
    out[order] = np.clip(adj, 0.0, 1.0)
    return out


def _classify_series(values: np.ndarray) -> dict[str, Any]:
    y = np.nan_to_num(np.asarray(values, dtype=float), nan=0.0)
    k_target = 5 if len(y) >= 12 else 4

    specs = [
        ("EqualInterval", "Intervalos iguales", lambda v: mapclassify.EqualInterval(v, k=k_target)),
        ("Quantiles", "Cuantiles", lambda v: mapclassify.Quantiles(v, k=k_target)),
        ("StdMean", "Media–Desviación estándar", lambda v: mapclassify.StdMean(v)),
        ("NaturalBreaks", "Rupturas naturales (Jenks)", lambda v: mapclassify.NaturalBreaks(v, k=k_target)),
        ("FisherJenks", "Fisher–Jenks óptimo", lambda v: mapclassify.FisherJenks(v, k=k_target)),
        ("JenksCaspall", "Jenks–Caspall", lambda v: mapclassify.JenksCaspall(v, k=k_target)),
        ("BoxPlot", "Diagrama de caja (Box-Plot)", lambda v: mapclassify.BoxPlot(v)),
        ("HeadTailBreaks", "Head–Tail Breaks (cola pesada)", lambda v: mapclassify.HeadTailBreaks(v)),
        ("MaximumBreaks", "Máximas rupturas (Max Breaks)", lambda v: mapclassify.MaximumBreaks(v, k=k_target)),
    ]

    schemes: dict[str, Any] = {}
    for key, label, fn in specs:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                clf = fn(y)
            bins = [safe_float(b, 0.0, 3) for b in np.asarray(clf.bins, dtype=float).tolist()]
            counts = [int(c) for c in np.asarray(clf.counts, dtype=int).tolist()]
            yb = [int(c) for c in np.asarray(clf.yb, dtype=int).tolist()]
            adcm = safe_float(getattr(clf, "adcm", 0.0), 0.0, 3)
            gadf = safe_float(getattr(clf, "gadf", 0.0), 0.0, 4)
            schemes[key] = {
                "key": key,
                "label": label,
                "k_classes": int(len(counts)),
                "bins": bins,
                "counts": counts,
                "class_idx": yb,
                "adcm": adcm,
                "gadf": gadf,
            }
        except Exception:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                clf = mapclassify.EqualInterval(y, k=k_target)
            schemes[key] = {
                "key": key,
                "label": f"{label} (respaldo lineal)",
                "k_classes": int(len(clf.counts)),
                "bins": [safe_float(b, 0.0, 3) for b in np.asarray(clf.bins, dtype=float).tolist()],
                "counts": [int(c) for c in np.asarray(clf.counts, dtype=int).tolist()],
                "class_idx": [int(c) for c in np.asarray(clf.yb, dtype=int).tolist()],
                "adcm": safe_float(getattr(clf, "adcm", 0.0), 0.0, 3),
                "gadf": safe_float(getattr(clf, "gadf", 0.0), 0.0, 4),
            }

    # Distribution histogram (16 bins), smooth KDE curve, and decimated rug ticks (06_Coropleta)
    h_counts, h_edges = np.histogram(y, bins=min(16, max(6, len(y) // 3)))
    histogram = [
        {
            "x0": safe_float(h_edges[i], 0.0, 3),
            "x1": safe_float(h_edges[i + 1], 0.0, 3),
            "count": int(h_counts[i]),
        }
        for i in range(len(h_counts))
    ]
    y_sorted = np.sort(y)
    min_y_val, max_y_val = float(h_edges[0]), max(float(h_edges[-1]), float(h_edges[0]) + 1e-6)
    xs_kde = np.linspace(min_y_val, max_y_val, 48)
    try:
        if np.std(y) > 1e-6 and len(y) >= 4:
            kde_dens = gaussian_kde(y)(xs_kde)
        else:
            kde_dens = np.zeros_like(xs_kde)
    except Exception:
        kde_dens = np.zeros_like(xs_kde)
    kde_curve = [{"x": safe_float(xv, 0.0, 3), "density": safe_float(dv, 0.0, 6)} for xv, dv in zip(xs_kde, kde_dens)]
    rug_step = max(1, len(y_sorted) // 140)
    rug_values = [safe_float(v, 0.0, 3) for v in y_sorted[::rug_step].tolist()]

    classifier_ranking = sorted(
        [
            {
                "key": s["key"],
                "label": s["label"],
                "k_classes": s["k_classes"],
                "adcm": s["adcm"],
                "gadf": s["gadf"],
            }
            for s in schemes.values()
        ],
        key=lambda r: (r["adcm"], -r["gadf"]),
    )

    return {
        "values": [safe_float(v, 0.0, 3) for v in y.tolist()],
        "min": safe_float(np.min(y), 0.0, 3),
        "median": safe_float(np.median(y), 0.0, 3),
        "mean": safe_float(np.mean(y), 0.0, 3),
        "std": safe_float(np.std(y), 0.0, 3),
        "max": safe_float(np.max(y), 0.0, 3),
        "histogram": histogram,
        "kde_curve": kde_curve,
        "rug_values": rug_values,
        "classifier_ranking": classifier_ranking,
        "schemes": schemes,
    }


def _compute_choropleth_block(agg: dict[str, Any]) -> dict[str, Any]:
    cell_df = agg["cell_df"]
    dept_df = agg["dept_df"]

    var_defs = [
        ("mask_cov_equiv", "Cobertura areal equivalente de máscaras (intensiva)", "cob. eq."),
        ("mask_area_km2", "Área acumulada cubierta por máscaras (extensiva)", "km²"),
        ("mean_max_pp", "Intensidad max_pp ponderada por área de máscara", "mm/h"),
    ]

    supports: dict[str, Any] = {}
    for sup_key, df_sup in [("grid", cell_df), ("departments", dept_df)]:
        variables: dict[str, Any] = {}
        for vkey, vlabel, vunit in var_defs:
            cls = _classify_series(df_sup[vkey].to_numpy(float))
            cls["label"] = vlabel
            cls["unit"] = vunit
            variables[vkey] = cls
        supports[sup_key] = {"variables": variables}

    return {
        "supports": supports,
        "mask_stats": agg["mask_stats"],
        "sample_masks": agg["sample_masks"],
    }


def _compute_moran_correlogram(y: np.ndarray, coords: np.ndarray) -> list[dict[str, Any]]:
    """Moran's I across consecutive 50 km distance rings (0-50, 50-100, ..., 450-500 km)."""
    dmat = squareform(pdist(coords))
    y_c = y - np.mean(y)
    denom = float(np.sum(y_c ** 2))
    n = len(y)
    out = []
    rng = np.random.default_rng(SEED)

    for b in range(10):
        r_lo = b * 50.0
        r_hi = (b + 1) * 50.0
        mask = (dmat > r_lo) & (dmat <= r_hi)
        row_sums = mask.sum(axis=1)
        valid = row_sums > 0
        n_pairs = int(mask.sum() // 2)
        if denom <= 0 or np.sum(valid) < 20 or n_pairs == 0:
            out.append(
                {
                    "lag_km": int((r_lo + r_hi) * 0.5),
                    "range_label": f"{int(r_lo)}–{int(r_hi)} km",
                    "n_pairs": 0,
                    "moran_i": 0.0,
                    "p_val": 1.0,
                    "significant": False,
                }
            )
            continue
        W_ring = np.zeros_like(dmat, dtype=float)
        W_ring[valid] = mask[valid] / row_sums[valid, None]
        S0 = float(W_ring.sum())
        num = float(y_c @ (W_ring @ y_c))
        moran_i = (n / S0) * (num / denom) if S0 > 0 else 0.0

        # Quick permutation test (199 draws)
        sims = np.empty(199, dtype=float)
        for s in range(199):
            perm = rng.permutation(y_c)
            sims[s] = (n / S0) * (float(perm @ (W_ring @ perm)) / denom)
        ei = -1.0 / max(1, n - 1)
        p_val = (1.0 + float(np.sum(np.abs(sims - ei) >= abs(moran_i - ei)))) / 200.0
        out.append(
            {
                "lag_km": int((r_lo + r_hi) * 0.5),
                "range_label": f"{int(r_lo)}–{int(r_hi)} km",
                "n_pairs": n_pairs,
                "moran_i": safe_float(moran_i, 0.0, 4),
                "p_val": safe_float(p_val, 1.0, 4),
                "significant": bool(p_val <= 0.05),
            }
        )
    return out


def _compute_weights_gisa_block(agg: dict[str, Any], base: dict[str, Any]) -> dict[str, Any]:
    cell_df = agg["cell_df"]
    dept_df = agg["dept_df"]
    coords_grid = base["grid_weights"]["coords"]

    weight_labels = {
        "queen": "Contigüidad Queen (lados + vértices)",
        "rook": "Contigüidad Rook (solo lados compartidos)",
        "knn4": "Vecinos más cercanos KNN (k = 4)",
        "knn8": "Vecinos más cercanos KNN (k = 8)",
        "dist": "Banda de distancia fija",
        "kernel": "Kernel adaptativo triangular (k = 8)",
    }

    supports_gisa: dict[str, Any] = {}
    for sup_key, df_sup, w_pack in [
        ("grid", cell_df, base["grid_weights"]["suite"]),
        ("departments", dept_df, base["dept_weights"]["suite"]),
    ]:
        y_cov = df_sup["mask_cov_equiv"].to_numpy(float)
        y_log = df_sup["log_cov"].to_numpy(float)
        y_std = (y_log - np.mean(y_log)) / (np.std(y_log) or 1.0)
        y_bin = (y_cov >= float(np.median(y_cov))).astype(int)

        schemes_out: dict[str, Any] = {}
        for wkey, (w_obj, raw_islands) in w_pack.items():
            w_obj.transform = "r"
            card = np.array(list(w_obj.cardinalities.values()), dtype=int)
            u_vals, u_cnts = np.unique(card, return_counts=True)
            card_hist = [{"k": int(k), "count": int(c)} for k, c in zip(u_vals, u_cnts)]

            # Spatial lag Wy and standardized Wz strictly under row-standardized W
            wy_log = row_std_lag(w_obj, y_log)
            wy_cov = row_std_lag(w_obj, y_cov)
            wz_std = row_std_lag(w_obj, y_std)

            # Moran Global & Binary Join Counts (999 permutations)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                np.random.seed(SEED)
                mi = esda.Moran(y_log, w_obj, permutations=999)
                w_bin = (w_obj.full()[0] > 0).astype(float)
                wb_obj = libpysal.weights.full2W(w_bin)
                jc = esda.Join_Counts(y_bin, wb_obj, permutations=999)

            if float(np.max(np.abs(wz_std))) > float(np.max(np.abs(y_std))) + 1e-3:
                raise AssertionError(f"Row standardization violated for {sup_key}:{wkey}: max|wz|={np.max(np.abs(wz_std)):.3f} > max|z|={np.max(np.abs(y_std)):.3f}")

            sim_arr = np.asarray(mi.sim, dtype=float)
            s_cnts, s_edges = np.histogram(sim_arr, bins=22)
            perm_hist = [
                {"x0": safe_float(s_edges[i], 0.0, 4), "x1": safe_float(s_edges[i + 1], 0.0, 4), "count": int(s_cnts[i])}
                for i in range(len(s_cnts))
            ]

            schemes_out[wkey] = {
                "key": wkey,
                "label": weight_labels[wkey],
                "summary": {
                    "n_units": int(w_obj.n),
                    "raw_islands_bridged": int(raw_islands),
                    "mean_neighbors": safe_float(np.mean(card), 0.0, 2),
                    "min_neighbors": int(np.min(card)),
                    "max_neighbors": int(np.max(card)),
                    "pct_nonzero": safe_float(w_obj.pct_nonzero, 0.0, 2),
                },
                "cardinality_hist": card_hist,
                "wy_log_cov": [safe_float(v, 0.0, 4) for v in wy_log.tolist()],
                "wy_cov": [safe_float(v, 0.0, 2) for v in wy_cov.tolist()],
                "moran": {
                    "I": safe_float(mi.I, 0.0, 4),
                    "EI": safe_float(mi.EI, 0.0, 4),
                    "z_sim": safe_float(mi.z_sim, 0.0, 3),
                    "p_sim": safe_float(mi.p_sim, 1.0, 4),
                    "perm_hist": perm_hist,
                },
                "moran_scatter": {
                    "z": [safe_float(v, 0.0, 3) for v in y_std.tolist()],
                    "wz": [safe_float(v, 0.0, 3) for v in wz_std.tolist()],
                    "slope": safe_float(mi.I, 0.0, 4),
                },
                "join_counts": {
                    "bb": safe_float(jc.bb, 0.0, 1),
                    "ww": safe_float(jc.ww, 0.0, 1),
                    "bw": safe_float(jc.bw, 0.0, 1),
                    "mean_bb": safe_float(jc.mean_bb, 0.0, 2),
                    "mean_ww": safe_float(getattr(jc, "mean_ww", 0.0), 0.0, 2),
                    "mean_bw": safe_float(jc.mean_bw, 0.0, 2),
                    "p_sim_bb": safe_float(jc.p_sim_bb, 1.0, 4),
                    "p_sim_ww": safe_float(getattr(jc, "p_sim_ww", 1.0), 1.0, 4),
                    "p_sim_bw": safe_float(jc.p_sim_bw, 1.0, 4),
                },
            }
        supports_gisa[sup_key] = {
            "y_bin_median": [int(v) for v in y_bin.tolist()],
            "schemes": schemes_out,
        }

    correlogram = _compute_moran_correlogram(cell_df["log_cov"].to_numpy(float), coords_grid)
    return {"supports": supports_gisa, "correlogram": correlogram}


def _compute_lisa_block(agg: dict[str, Any], base: dict[str, Any]) -> dict[str, Any]:
    cell_df = agg["cell_df"]
    dept_df = agg["dept_df"]
    q_names = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}

    supports_out: dict[str, Any] = {}
    for sup_key, df_sup, w_pack in [
        ("grid", cell_df, base["grid_weights"]["suite"]),
        ("departments", dept_df, base["dept_weights"]["suite"]),
    ]:
        y_log = df_sup["log_cov"].to_numpy(float)
        y_std = (y_log - np.mean(y_log)) / (np.std(y_log) or 1.0)
        y_cov = np.maximum(df_sup["mask_cov_equiv"].to_numpy(float), 0.01)

        by_weight: dict[str, Any] = {}
        for wkey in ["queen", "knn8"]:
            w_obj, _ = w_pack[wkey]
            w_obj.transform = "r"
            wz = row_std_lag(w_obj, y_std)

            if float(np.max(np.abs(wz))) > float(np.max(np.abs(y_std))) + 1e-3:
                raise AssertionError(f"LISA wz overflow in {sup_key}:{wkey}: max|wz|={np.max(np.abs(wz)):.3f}")

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                lisa = esda.Moran_Local(y_log, w_obj, permutations=999, seed=SEED)

            p_raw = np.asarray(lisa.p_sim, dtype=float)
            p_fdr = _benjamini_hochberg(p_raw)
            n_u = len(p_raw)
            bonf_thr = 0.05 / max(1, n_u)
            qs = np.asarray(lisa.q, dtype=int)

            def _cats(mask_sig: np.ndarray) -> list[str]:
                return [q_names.get(int(qs[i]), "NS") if mask_sig[i] else "NS" for i in range(n_u)]

            cat_raw = _cats(p_raw < 0.05)
            cat_fdr = _cats(p_fdr < 0.05)
            cat_bonf = _cats(p_raw < bonf_thr)

            def _counts(cats: list[str]) -> dict[str, int]:
                c = {lbl: 0 for lbl in ["HH", "LL", "HL", "LH", "NS"]}
                for x in cats:
                    c[x] = c.get(x, 0) + 1
                return c

            by_weight[wkey] = {
                "moran_i": safe_float(np.mean(lisa.Is), 0.0, 4),
                "z": [safe_float(v, 0.0, 3) for v in y_std.tolist()],
                "wz": [safe_float(v, 0.0, 3) for v in wz.tolist()],
                "local_i": [safe_float(v, 0.0, 3) for v in lisa.Is.tolist()],
                "q_quadrant": [q_names.get(int(q), "HH") for q in qs.tolist()],
                "p_raw": [safe_float(v, 1.0, 4) for v in p_raw.tolist()],
                "p_fdr": [safe_float(v, 1.0, 4) for v in p_fdr.tolist()],
                "cat_raw": cat_raw,
                "cat_fdr": cat_fdr,
                "cat_bonf": cat_bonf,
                "counts_raw": _counts(cat_raw),
                "counts_fdr": _counts(cat_fdr),
                "counts_bonf": _counts(cat_bonf),
            }

        supports_out[sup_key] = {"by_weight": by_weight}

    # Multiscale LISA distance-band sensitivity on the 775-cell grid (07_MatrizCorrelacion)
    coords_grid = base["grid_weights"]["coords"]
    y_grid_log = cell_df["log_cov"].to_numpy(float)
    distance_sensitivity: list[dict[str, Any]] = []
    for band_km in [25, 50, 100, 150]:
        w_d_raw = libpysal.weights.DistanceBand.from_array(
            coords_grid, threshold=float(band_km), binary=True, silence_warnings=True
        )
        w_d, n_br = _bridge_islands(w_d_raw, coords_grid)
        w_d.transform = "r"
        card_d = np.array(list(w_d.cardinalities.values()), dtype=float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mi_d = esda.Moran(y_grid_log, w_d, permutations=499)
            lisa_d = esda.Moran_Local(y_grid_log, w_d, permutations=499, seed=SEED)
        pr_d = np.asarray(lisa_d.p_sim, dtype=float)
        pf_d = _benjamini_hochberg(pr_d)
        qs_d = np.asarray(lisa_d.q, dtype=int)
        cat_f_d = [q_names.get(int(qs_d[i]), "NS") if pf_d[i] < 0.05 else "NS" for i in range(len(pr_d))]
        cat_r_d = [q_names.get(int(qs_d[i]), "NS") if pr_d[i] < 0.05 else "NS" for i in range(len(pr_d))]
        distance_sensitivity.append(
            {
                "band_km": int(band_km),
                "n_bridges": int(n_br),
                "mean_neighbors": safe_float(np.mean(card_d), 0.0, 2),
                "moran_i": safe_float(mi_d.I, 0.0, 4),
                "moran_p": safe_float(mi_d.p_sim, 1.0, 4),
                "hh_raw": sum(1 for x in cat_r_d if x == "HH"),
                "ll_raw": sum(1 for x in cat_r_d if x == "LL"),
                "hl_raw": sum(1 for x in cat_r_d if x == "HL"),
                "lh_raw": sum(1 for x in cat_r_d if x == "LH"),
                "hh_fdr": sum(1 for x in cat_f_d if x == "HH"),
                "ll_fdr": sum(1 for x in cat_f_d if x == "LL"),
                "cat_fdr": cat_f_d,
            }
        )

    # Department summary of LISA cells under Queen raw & FDR
    grid_queen = supports_out["grid"]["by_weight"]["queen"]
    dept_col = cell_df["department"].tolist()
    dept_ids = cell_df["dept_id"].tolist()
    macros = cell_df["macroregion"].tolist()
    dept_summary: list[dict[str, Any]] = []
    seen = set()
    for did, dname, mname in zip(dept_ids, dept_col, macros):
        if did in seen:
            continue
        seen.add(did)
        idxs = [i for i, x in enumerate(dept_ids) if x == did]
        n_c = len(idxs)
        hh = sum(1 for i in idxs if grid_queen["cat_raw"][i] == "HH")
        ll = sum(1 for i in idxs if grid_queen["cat_raw"][i] == "LL")
        hl = sum(1 for i in idxs if grid_queen["cat_raw"][i] == "HL")
        lh = sum(1 for i in idxs if grid_queen["cat_raw"][i] == "LH")
        hh_fdr = sum(1 for i in idxs if grid_queen["cat_fdr"][i] == "HH")
        mean_is = float(np.mean([grid_queen["local_i"][i] for i in idxs]))
        dept_summary.append(
            {
                "dept_id": did,
                "department": dname,
                "macroregion": mname,
                "n_cells": n_c,
                "hh": hh,
                "ll": ll,
                "hl": hl,
                "lh": lh,
                "hh_fdr": hh_fdr,
                "mean_local_i": safe_float(mean_is, 0.0, 3),
            }
        )
    dept_summary.sort(key=lambda r: (-r["hh"], -r["mean_local_i"]))

    return {"supports": supports_out, "distance_sensitivity": distance_sensitivity, "dept_lisa_summary": dept_summary}


def _build_focal_neighbors(base: dict[str, Any]) -> dict[str, Any]:
    """Precompute focal polygon + neighbor + raw island IDs for interactive W inspection (07_MatrizCorrelacion)."""
    deps_rows = base["deps_rows"]
    grid_rows = base["grid_rows"]
    deps_gdf = base["deps_gdf"]
    grid_gdf = base["grid_gdf"]

    raw_dept_islands: dict[str, list[str]] = {}
    for wname, cls in [
        ("queen", libpysal.weights.Queen),
        ("rook", libpysal.weights.Rook),
    ]:
        rw = cls.from_dataframe(deps_gdf, use_index=False, silence_warnings=True)
        raw_dept_islands[wname] = [str(deps_rows[i]["dept_id"]) for i in rw.islands]
    rw_dist_d = libpysal.weights.DistanceBand.from_array(
        base["dept_weights"]["coords"], threshold=180.0, binary=True, silence_warnings=True
    )
    raw_dept_islands["dist"] = [str(deps_rows[i]["dept_id"]) for i in rw_dist_d.islands]

    dept_items = []
    dept_suite = base["dept_weights"]["suite"]
    for idx, r in enumerate(deps_rows):
        nbrs_by_w = {
            wkey: [str(deps_rows[int(j)]["dept_id"]) for j in w_obj.neighbors.get(idx, [])]
            for wkey, (w_obj, _) in dept_suite.items()
        }
        dept_items.append(
            {
                "id": str(r["dept_id"]),
                "label": str(r["department"]),
                "neighbors": nbrs_by_w,
            }
        )

    raw_grid_islands: dict[str, list[str]] = {}
    for wname, cls in [
        ("queen", libpysal.weights.Queen),
        ("rook", libpysal.weights.Rook),
    ]:
        rw_g = cls.from_dataframe(grid_gdf, use_index=False, silence_warnings=True)
        raw_grid_islands[wname] = [str(grid_rows[i]["cell_id"]) for i in rw_g.islands]
    rw_dist_g = libpysal.weights.DistanceBand.from_array(
        base["grid_weights"]["coords"], threshold=60.0, binary=True, silence_warnings=True
    )
    raw_grid_islands["dist"] = [str(grid_rows[i]["cell_id"]) for i in rw_dist_g.islands]

    targets = [
        ("Pacífico–Chocó (Quibdó)", 4605.0, 2180.0),
        ("Antioquia (Valle de Aburrá)", 4715.0, 2245.0),
        ("Urabá–Córdoba (Montería)", 4675.0, 2495.0),
        ("Magdalena Medio (Barrancabermeja)", 4905.0, 2335.0),
        ("Altiplano (Cundinamarca)", 4885.0, 2110.0),
        ("Eje Cafetero (Caldas/Risaralda)", 4710.0, 2115.0),
    ]
    grid_suite = base["grid_weights"]["suite"]
    grid_items = []
    seen_cells = set()
    for lbl, tx, ty in targets:
        best_i = min(range(len(grid_rows)), key=lambda i: (grid_rows[i]["x_km"] - tx) ** 2 + (grid_rows[i]["y_km"] - ty) ** 2)
        cid = str(grid_rows[best_i]["cell_id"])
        if cid in seen_cells:
            continue
        seen_cells.add(cid)
        nbrs_by_w = {
            wkey: [str(grid_rows[int(j)]["cell_id"]) for j in w_obj.neighbors.get(best_i, [])]
            for wkey, (w_obj, _) in grid_suite.items()
        }
        grid_items.append({"id": cid, "label": f"{lbl} ({cid})", "neighbors": nbrs_by_w})

    return {
        "departments": {"items": dept_items, "raw_islands": raw_dept_islands},
        "grid": {"items": grid_items, "raw_islands": raw_grid_islands},
    }


def main() -> int:
    t0 = time.perf_counter()
    print("[areal_exploratory] Building shared areal base (24 depts + 775 20x20 km cells)...")
    base = build_areal_base(cell_km=20)
    aggs_by_ds = load_or_build_mask_aggregations(base, force=True)

    # Build static base geometries & weight edges once
    grid_cells_public = base["grid_rows"]
    dept_polygons_public = base["deps_rows"]

    grid_edges = {
        k: extract_unique_edges(w_obj, base["grid_weights"]["coords"], max_edges=3200)
        for k, (w_obj, _) in base["grid_weights"]["suite"].items()
    }
    dept_edges = {
        k: extract_unique_edges(w_obj, base["dept_weights"]["coords"], max_edges=600)
        for k, (w_obj, _) in base["dept_weights"]["suite"].items()
    }
    focal_neighbors = _build_focal_neighbors(base)

    dept_w_matrices = {}
    for wkey, (w_obj, _) in base["dept_weights"]["suite"].items():
        w_obj.transform = "r"
        mat = w_obj.full()[0]
        dept_w_matrices[wkey] = [[safe_float(v, 0.0, 3) for v in row] for row in mat.tolist()]

    patterns_out: dict[str, Any] = {}
    summary_rows: list[dict[str, Any]] = []

    for ds_id in DATASET_IDS:
        t_ds = time.perf_counter()
        agg = aggs_by_ds[ds_id]
        choro = _compute_choropleth_block(agg)
        gisa = _compute_weights_gisa_block(agg, base)
        lisa = _compute_lisa_block(agg, base)

        q_grid = gisa["supports"]["grid"]["schemes"]["queen"]
        q_lisa = lisa["supports"]["grid"]["by_weight"]["queen"]
        summary_rows.append(
            {
                "dataset": ds_id,
                "n_masks": agg["n_masks"],
                "n_active_cells": agg["n_active_cells"],
                "moran_i_queen": q_grid["moran"]["I"],
                "moran_p_queen": q_grid["moran"]["p_sim"],
                "hh_raw": q_lisa["counts_raw"]["HH"],
                "ll_raw": q_lisa["counts_raw"]["LL"],
                "hh_fdr": q_lisa["counts_fdr"]["HH"],
                "gadf_fisher_grid": choro["supports"]["grid"]["variables"]["mask_cov_equiv"]["schemes"]["FisherJenks"]["gadf"],
                "median_mask_area_km2": agg["mask_stats"]["median_area_km2"],
            }
        )
        patterns_out[ds_id] = {
            "meta": {
                "n_masks": agg["n_masks"],
                "n_cells": agg["n_cells"],
                "n_depts": agg["n_depts"],
                "n_active_cells": agg["n_active_cells"],
                "p90_thr": agg["p90_thr"],
            },
            "choropleth": choro,
            "weights_gisa": gisa,
            "lisa": lisa,
        }
        print(
            f"  [areal_exploratory] {ds_id}: Moran I={q_grid['moran']['I']:.4f} "
            f"(p={q_grid['moran']['p_sim']:.4f}), HH={q_lisa['counts_raw']['HH']} "
            f"(FDR={q_lisa['counts_fdr']['HH']}) ({time.perf_counter()-t_ds:.2f}s)"
        )

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "cell_size_km": 20,
        "grid_cells": grid_cells_public,
        "dept_polygons": dept_polygons_public,
        "weights_edges": {"grid": grid_edges, "departments": dept_edges},
        "focal_neighbors": focal_neighbors,
        "dept_w_matrices": dept_w_matrices,
        "all_datasets_summary": summary_rows,
        "patterns": patterns_out,
    }
    assert_all_finite(payload)

    AREAL_DIR.mkdir(parents=True, exist_ok=True)
    out_path = AREAL_DIR / "areal_exploratory.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[areal_exploratory] Wrote {out_path} ({out_path.stat().st_size:,} bytes) in {time.perf_counter()-t0:.2f}s")

    nlc_payload = compute_normalized_lifecycle_spatial(base, mask_bank=load_mcs_masks_km())
    assert_all_finite(nlc_payload)
    nlc_path = AREAL_DIR / "normalized_lifecycle.json"
    nlc_path.write_text(json.dumps(nlc_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[areal_exploratory] Wrote {nlc_path} ({nlc_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
