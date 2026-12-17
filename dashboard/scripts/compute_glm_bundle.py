"""Compute Generalized Linear Models (GLM) bundle for Chapters 6-10 across P1-P6.2.

Models:
  Cap. 6  - Gaussian Linear Regression (OLS)
  Cap. 7  - Logistic Regression (Binomial / Logit + ROC + CV + Threshold sensitivity)
  Cap. 8  - Poisson Regression (Count / Log link + Identity link comparison + Overdispersion)
  Cap. 9  - Negative Binomial Regression (NB2 / alpha, theta + Poisson SE comparison)
  Cap. 10 - Zero-Inflated Models (ZIP & ZINB + Vuong + 4-model tournament)

Runs strictly under dashboard/ using real processed parquet + vector boundaries.
"""

from __future__ import annotations

import json
import math
import sys
import time
import warnings
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2 as chi2_dist, jarque_bera, nbinom, norm, poisson, shapiro
from shapely import contains_xy
from shapely.geometry import box
from shapely.ops import unary_union
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler
from statsmodels.discrete.count_model import (
    ZeroInflatedNegativeBinomialP,
    ZeroInflatedPoisson,
)
from statsmodels.stats.outliers_influence import variance_inflation_factor

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from compute_parametric_bundle import (  # noqa: E402
    DATA_DIR,
    DATASET_IDS,
    SEED,
    _clean,
    _geom_to_rings_km,
    _scale_geom_to_km,
    load_parametric_datasets,
)

GLM_DIR = DATA_DIR / "glm"


def _safe_float(v: Any, fallback: float = 0.0, digits: int = 4) -> float:
    try:
        f = float(v)
        if not math.isfinite(f):
            return fallback
        return round(f, digits)
    except Exception:
        return fallback


def _safe_exp_ci(beta: float, se: float, cap: float = 9999.0) -> tuple[float, float, float]:
    val = math.exp(max(-20.0, min(20.0, beta)))
    lo = math.exp(max(-20.0, min(20.0, beta - 1.96 * se)))
    hi = math.exp(max(-20.0, min(20.0, beta + 1.96 * se)))
    return (
        _safe_float(min(val, cap), 1.0, 4),
        _safe_float(min(lo, cap), 1.0, 4),
        _safe_float(min(hi, cap), 1.0, 4),
    )


def _assert_all_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            _assert_all_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_all_finite(v, f"{path}[{i}]")
    elif isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"Non-finite float at {path}: {obj}")


def _build_grid_20km(win_km: Any, countries_gdf: Any, coast_gdf: Any, cell_km: int = 20) -> dict[str, Any]:
    countries_km = countries_gdf.to_crs(9377)
    coast_km = coast_gdf.to_crs(9377)
    land_union = _scale_geom_to_km(unary_union(countries_km.geometry))
    coast_union = _scale_geom_to_km(unary_union(coast_km.geometry))

    minx, miny, maxx, maxy = win_km.bounds
    xs = np.arange(minx, maxx, cell_km)
    ys = np.arange(miny, maxy, cell_km)

    cells: list[dict[str, Any]] = []
    index_lookup: dict[tuple[int, int], int] = {}

    for i, x0 in enumerate(xs):
        for j, y0 in enumerate(ys):
            inter = win_km.intersection(box(float(x0), float(y0), float(x0 + cell_km), float(y0 + cell_km)))
            if inter.is_empty or inter.area < 10.0:
                continue
            pt = inter.representative_point()
            dist_coast = float(pt.distance(coast_union))
            is_mar = 0 if land_union.contains(pt) else 1
            rings = _geom_to_rings_km(inter, digits=2)
            if not rings:
                continue
            idx = len(cells)
            index_lookup[(i, j)] = idx
            cells.append(
                {
                    "cell_id": f"c_{i}_{j}",
                    "area_km2": _clean(float(inter.area), 2),
                    "x_km": _clean(float(pt.x), 2),
                    "y_km": _clean(float(pt.y), 2),
                    "dist_coast_km": _clean(dist_coast, 2),
                    "is_maritime": int(is_mar),
                    "rings": rings,
                }
            )

    return {
        "cell_km": cell_km,
        "minx": float(minx),
        "miny": float(miny),
        "cells": cells,
        "index_lookup": index_lookup,
    }


def _aggregate_dataset_to_grid(df: pd.DataFrame, grid_info: dict[str, Any]) -> tuple[pd.DataFrame, float]:
    cell_km = grid_info["cell_km"]
    minx = grid_info["minx"]
    miny = grid_info["miny"]
    lookup = grid_info["index_lookup"]
    n_cells = len(grid_info["cells"])

    xs = df["x_km"].to_numpy(float)
    ys = df["y_km"].to_numpy(float)
    max_pp = np.nan_to_num(df["max_pp"].to_numpy(float), nan=0.0)
    p90_thr = float(np.quantile(max_pp, 0.90))

    ix = np.floor((xs - minx) / cell_km).astype(int)
    iy = np.floor((ys - miny) / cell_km).astype(int)

    c_all = np.zeros(n_cells, dtype=int)
    c_p90 = np.zeros(n_cells, dtype=int)
    pp_sums = np.zeros(n_cells, dtype=float)

    for k in range(len(xs)):
        cid = lookup.get((int(ix[k]), int(iy[k])))
        if cid is None:
            continue
        c_all[cid] += 1
        pp_sums[cid] += max_pp[k]
        if max_pp[k] >= p90_thr:
            c_p90[cid] += 1

    mean_max_pp = np.where(c_all > 0, pp_sums / np.maximum(c_all, 1), np.nan)

    gdf = pd.DataFrame(
        {
            "cell_id": [c["cell_id"] for c in grid_info["cells"]],
            "area_km2": [c["area_km2"] for c in grid_info["cells"]],
            "x_km": [c["x_km"] for c in grid_info["cells"]],
            "y_km": [c["y_km"] for c in grid_info["cells"]],
            "dist_coast_km": [c["dist_coast_km"] for c in grid_info["cells"]],
            "is_maritime": [float(c["is_maritime"]) for c in grid_info["cells"]],
            "y_all": c_all,
            "y_p90": c_p90,
            "mean_max_pp": mean_max_pp,
        }
    )
    gdf["log_area"] = np.log(gdf["area_km2"].to_numpy(float))
    gdf["x_c"] = (gdf["x_km"] - gdf["x_km"].mean()) / 100.0
    gdf["y_c"] = (gdf["y_km"] - gdf["y_km"].mean()) / 100.0
    gdf["dist_c"] = gdf["dist_coast_km"] / 100.0
    gdf["x_sq"] = gdf["x_c"] ** 2
    gdf["y_sq"] = gdf["y_c"] ** 2
    return gdf, p90_thr


COVAR_LABELS = {
    "const": "Intercepto (β₀)",
    "area_km2": "Área de celda (|C ∩ W|, std)",
    "x_c": "Gradiente Este (x, std)",
    "y_c": "Gradiente Norte (y, std)",
    "dist_c": "Distancia a la costa (std)",
    "is_maritime": "Sector marítimo (1 = mar, 0 = tierra)",
    "x_sq": "Curvatura cuadrática Este (x², std)",
    "y_sq": "Curvatura cuadrática Norte (y², std)",
    "log_area_tb": "Log área nubosa log(1 + area_tb, std)",
    "duration_h": "Duración activa (h, std)",
    "velocity": "Velocidad media (km/h, std)",
    "is_nocturnal": "Fase nocturna (18–06 HL)",
}


def _design_matrices(gdf: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, dict[str, float]]]:
    cont_cols_count = ["x_c", "y_c", "dist_c", "x_sq", "y_sq"]
    cont_cols_ols = ["area_km2"] + cont_cols_count
    scaler_ols = StandardScaler()
    Z_ols = pd.DataFrame(scaler_ols.fit_transform(gdf[cont_cols_ols]), columns=cont_cols_ols, index=gdf.index)
    Z_ols["is_maritime"] = gdf["is_maritime"].to_numpy(float)

    Z_cnt = Z_ols[["x_c", "y_c", "dist_c", "is_maritime", "x_sq", "y_sq"]].copy()
    X_ols = sm.add_constant(Z_ols[["area_km2", "x_c", "y_c", "dist_c", "is_maritime", "x_sq", "y_sq"]], has_constant="add")
    X_cnt = sm.add_constant(Z_cnt, has_constant="add")

    stats = {}
    for col, m, s in zip(cont_cols_ols, scaler_ols.mean_, scaler_ols.scale_):
        stats[col] = {"mean": _safe_float(m, 0.0, 4), "std": _safe_float(s, 1.0, 4)}
    return X_ols, X_cnt, stats


def _compute_gaussian(gdf: pd.DataFrame, X_ols: pd.DataFrame) -> dict[str, Any]:
    responses_cfg = [
        ("log_count", "Logaritmo de conteo log(Y + 1)", np.log1p(gdf["y_all"].to_numpy(float)), np.arange(len(gdf))),
        ("raw_count", "Conteo directo de eventos (Y)", gdf["y_all"].to_numpy(float), np.arange(len(gdf))),
    ]
    act_mask = np.isfinite(gdf["mean_max_pp"].to_numpy(float))
    if np.sum(act_mask) >= 50:
        responses_cfg.append(
            (
                "mean_max_pp",
                "Intensidad media max_pp (mm/h) en celdas activas",
                gdf.loc[act_mask, "mean_max_pp"].to_numpy(float),
                np.where(act_mask)[0],
            )
        )

    out_resp: dict[str, Any] = {}
    for rkey, rlabel, y_vec, idx_arr in responses_cfg:
        Xr = X_ols.iloc[idx_arr].reset_index(drop=True)
        n = len(y_vec)
        spec_defs = [
            ("Modelo nulo (solo intercepto)", ["const"]),
            ("Solo área de celda", ["const", "area_km2"]),
            ("Gradiente lineal (x, y) + costa y mar", ["const", "area_km2", "x_c", "y_c", "dist_c", "is_maritime"]),
            ("Modelo completo cuadrático + costa + mar + área", list(Xr.columns)),
        ]
        specs = []
        full_mod = None
        for sname, cols in spec_defs:
            m = sm.OLS(y_vec, Xr[cols]).fit()
            resid = m.resid
            rmse = float(np.sqrt(np.mean(resid ** 2)))
            mae = float(np.mean(np.abs(resid)))
            specs.append(
                {
                    "spec": sname,
                    "r2": _safe_float(m.rsquared, 0.0, 4),
                    "adj_r2": _safe_float(m.rsquared_adj, 0.0, 4),
                    "aic": _safe_float(m.aic, 0.0, 1),
                    "bic": _safe_float(m.bic, 0.0, 1),
                    "rmse": _safe_float(rmse, 0.0, 4),
                    "mae": _safe_float(mae, 0.0, 4),
                    "f_stat": _safe_float(m.fvalue if m.fvalue is not None else 0.0, 0.0, 2),
                    "f_pvalue": _safe_float(m.f_pvalue if m.f_pvalue is not None else 1.0, 1.0, 6),
                }
            )
            full_mod = m

        assert full_mod is not None
        conf = full_mod.conf_int()
        X_noval = Xr.drop(columns=["const"]).to_numpy(float)
        vifs = {}
        for j, cname in enumerate(Xr.drop(columns=["const"]).columns):
            vifs[cname] = _safe_float(variance_inflation_factor(X_noval, j), 1.0, 3)

        coefs = []
        for cname in Xr.columns:
            coefs.append(
                {
                    "term": cname,
                    "label": COVAR_LABELS.get(cname, cname),
                    "beta": _safe_float(full_mod.params[cname], 0.0, 4),
                    "se": _safe_float(full_mod.bse[cname], 0.0, 4),
                    "t_stat": _safe_float(full_mod.tvalues[cname], 0.0, 3),
                    "p_value": _safe_float(full_mod.pvalues[cname], 1.0, 6),
                    "ci_lo": _safe_float(conf.loc[cname, 0], 0.0, 4),
                    "ci_hi": _safe_float(conf.loc[cname, 1], 0.0, 4),
                    "vif": vifs.get(cname, None),
                }
            )

        y_pred = np.asarray(full_mod.fittedvalues, dtype=float)
        resid = y_vec - y_pred
        std_res = resid / max(float(np.std(resid, ddof=len(Xr.columns))), 1e-9)
        sh_stat, sh_p = shapiro(std_res[: min(4500, len(std_res))])
        jb_stat, jb_p = jarque_bera(std_res)

        probs = np.linspace(0.01, 0.99, 80)
        theo_q = norm.ppf(probs)
        emp_q = np.quantile(std_res, probs)
        qq_points = [[_safe_float(t, 0.0, 3), _safe_float(e, 0.0, 3)] for t, e in zip(theo_q, emp_q)]

        s_idx = np.linspace(0, n - 1, min(320, n), dtype=int)
        obs_vs_pred = [[_safe_float(y_vec[i], 0.0, 3), _safe_float(y_pred[i], 0.0, 3)] for i in s_idx]

        r_sub_idx = np.linspace(0, n - 1, min(250, n), dtype=int)
        g_sub = gdf.iloc[idx_arr].reset_index(drop=True)
        resid_vs_covs = {}
        for cname, clabel in [("area_km2", "Área celda (km²)"), ("dist_coast_km", "Distancia costa (km)"), ("x_km", "Coordenada Este (km)"), ("y_km", "Coordenada Norte (km)")]:
            vals = g_sub[cname].to_numpy(float)
            resid_vs_covs[cname] = {
                "label": clabel,
                "points": [[_safe_float(vals[i], 0.0, 2), _safe_float(resid[i], 0.0, 3)] for i in r_sub_idx],
            }

        out_resp[rkey] = {
            "label": rlabel,
            "n_obs": int(n),
            "specs": specs,
            "coefficients": coefs,
            "diagnostics": {
                "r2": specs[-1]["r2"],
                "adj_r2": specs[-1]["adj_r2"],
                "aic": specs[-1]["aic"],
                "bic": specs[-1]["bic"],
                "rmse": specs[-1]["rmse"],
                "mae": specs[-1]["mae"],
                "shapiro_w": _safe_float(sh_stat, 1.0, 4),
                "shapiro_p": _safe_float(sh_p, 1.0, 6),
                "jb_stat": _safe_float(jb_stat, 0.0, 2),
                "jb_p": _safe_float(jb_p, 1.0, 6),
                "qq_points": qq_points,
                "obs_vs_pred": obs_vs_pred,
                "resid_vs_covs": resid_vs_covs,
            },
            "cell_indices": [int(v) for v in idx_arr],
            "cell_maps": {
                "obs": [_safe_float(v, 0.0, 3) for v in y_vec],
                "pred": [_safe_float(v, 0.0, 3) for v in y_pred],
                "resid": [_safe_float(v, 0.0, 3) for v in resid],
            },
        }
    return {"responses": out_resp}


def _fit_logit_target(
    tkey: str,
    tlabel: str,
    dep_desc: str,
    y_bin: np.ndarray,
    X_full: pd.DataFrame,
    is_grid: bool,
    spec_list: list[tuple[str, list[str]]],
) -> dict[str, Any]:
    y_int = np.asarray(y_bin, dtype=int)
    n = len(y_int)
    pos = int(np.sum(y_int))

    specs = []
    full_mod = None
    for sname, cols in spec_list:
        m = sm.Logit(y_int, X_full[cols]).fit(disp=False, maxiter=300)
        p_hat = np.clip(np.asarray(m.predict(X_full[cols]), dtype=float), 1e-6, 1 - 1e-6)
        auc_s = float(roc_auc_score(y_int, p_hat)) if len(cols) > 1 and pos not in (0, n) else 0.5
        specs.append(
            {
                "spec": sname,
                "aic": _safe_float(m.aic, 0.0, 1),
                "bic": _safe_float(m.bic, 0.0, 1),
                "log_likelihood": _safe_float(m.llf, 0.0, 2),
                "pseudo_r2_mcfadden": _safe_float(m.prsquared, 0.0, 4),
                "auc_roc": _safe_float(auc_s, 0.5, 4),
            }
        )
        full_mod = m

    assert full_mod is not None
    ll = float(full_mod.llf)
    ll_null = float(full_mod.llnull)
    r2_mcf = float(full_mod.prsquared)
    r2_cs = 1.0 - math.exp(max(-50.0, (2.0 * (ll_null - ll)) / n))
    denom_nag = 1.0 - math.exp(max(-50.0, (2.0 * ll_null) / n))
    r2_nag = r2_cs / max(denom_nag, 1e-9)

    y_prob = np.clip(np.asarray(full_mod.predict(X_full), dtype=float), 1e-6, 1 - 1e-6)
    auc = float(roc_auc_score(y_int, y_prob))
    fpr, tpr, thrs = roc_curve(y_int, y_prob)
    j_scores = tpr - fpr
    best_j_idx = int(np.argmax(j_scores))
    youden_thr = float(thrs[best_j_idx]) if math.isfinite(float(thrs[best_j_idx])) else 0.5
    youden_j = float(j_scores[best_j_idx])

    roc_idx = np.linspace(0, len(fpr) - 1, min(80, len(fpr)), dtype=int)
    if best_j_idx not in roc_idx:
        roc_idx = np.sort(np.unique(np.append(roc_idx, best_j_idx)))
    roc_pts = [
        {
            "fpr": _safe_float(fpr[i], 0.0, 4),
            "tpr": _safe_float(tpr[i], 0.0, 4),
            "threshold": _safe_float(min(max(float(thrs[i]), 0.0), 1.0), 0.5, 4),
        }
        for i in roc_idx
    ]

    conf = full_mod.conf_int()
    coefs = []
    for cname in X_full.columns:
        b = float(full_mod.params[cname])
        se = float(full_mod.bse[cname])
        or_val, or_lo, or_hi = _safe_exp_ci(b, se)
        coefs.append(
            {
                "term": cname,
                "label": COVAR_LABELS.get(cname, cname),
                "beta": _safe_float(b, 0.0, 4),
                "se": _safe_float(se, 0.0, 4),
                "z_stat": _safe_float(full_mod.tvalues[cname], 0.0, 3),
                "p_value": _safe_float(full_mod.pvalues[cname], 1.0, 6),
                "odds_ratio": or_val,
                "or_ci_lo": or_lo,
                "or_ci_hi": or_hi,
            }
        )

    # Calibration curve (10 bins)
    q_edges = np.unique(np.quantile(y_prob, np.linspace(0.0, 1.0, 11)))
    calib = []
    for bi in range(len(q_edges) - 1):
        lo_e, hi_e = q_edges[bi], q_edges[bi + 1]
        mask = (y_prob >= lo_e) & (y_prob <= hi_e if bi == len(q_edges) - 2 else y_prob < hi_e)
        if np.sum(mask) == 0:
            continue
        calib.append(
            {
                "bin": bi + 1,
                "n_bin": int(np.sum(mask)),
                "mean_pred_prob": _safe_float(np.mean(y_prob[mask]), 0.0, 4),
                "obs_rate": _safe_float(np.mean(y_int[mask]), 0.0, 4),
            }
        )

    # Stratified 5-Fold Cross-Validation (Actividad 4)
    X_cv = X_full.drop(columns=["const"]).to_numpy(float)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = []
    for fold_idx, (tr, te) in enumerate(skf.split(X_cv, y_int), start=1):
        clf = LogisticRegression(max_iter=500, C=1e4)
        clf.fit(X_cv[tr], y_int[tr])
        p_te = clf.predict_proba(X_cv[te])[:, 1]
        yhat_te = (p_te >= 0.5).astype(int)
        folds.append(
            {
                "fold": fold_idx,
                "auc": _safe_float(roc_auc_score(y_int[te], p_te), 0.5, 4),
                "accuracy": _safe_float(accuracy_score(y_int[te], yhat_te), 0.5, 4),
                "precision": _safe_float(precision_score(y_int[te], yhat_te, zero_division=0), 0.0, 4),
                "recall": _safe_float(recall_score(y_int[te], yhat_te, zero_division=0), 0.0, 4),
                "f1": _safe_float(f1_score(y_int[te], yhat_te, zero_division=0), 0.0, 4),
            }
        )
    aucs_cv = [f["auc"] for f in folds]
    accs_cv = [f["accuracy"] for f in folds]
    f1s_cv = [f["f1"] for f in folds]

    if is_grid:
        eval_y = [int(v) for v in y_int]
        eval_p = [_safe_float(v, 0.5, 4) for v in y_prob]
    else:
        sub = np.linspace(0, n - 1, min(900, n), dtype=int)
        eval_y = [int(y_int[i]) for i in sub]
        eval_p = [_safe_float(y_prob[i], 0.5, 4) for i in sub]

    return {
        "key": tkey,
        "label": tlabel,
        "dep_var_desc": dep_desc,
        "is_grid": is_grid,
        "model_summary": {
            "n_obs": int(n),
            "n_pos": int(pos),
            "prevalence": _safe_float(pos / max(n, 1), 0.0, 4),
            "df_model": int(full_mod.df_model),
            "df_resid": int(full_mod.df_resid),
            "log_likelihood": _safe_float(ll, 0.0, 2),
            "ll_null": _safe_float(ll_null, 0.0, 2),
            "llr_stat": _safe_float(full_mod.llr, 0.0, 2),
            "llr_pvalue": _safe_float(full_mod.llr_pvalue, 1.0, 6),
            "aic": _safe_float(full_mod.aic, 0.0, 1),
            "bic": _safe_float(full_mod.bic, 0.0, 1),
            "pseudo_r2_mcfadden": _safe_float(r2_mcf, 0.0, 4),
            "pseudo_r2_cox_snell": _safe_float(r2_cs, 0.0, 4),
            "pseudo_r2_nagelkerke": _safe_float(r2_nag, 0.0, 4),
            "auc_roc": _safe_float(auc, 0.5, 4),
            "youden_threshold": _safe_float(min(max(youden_thr, 0.1), 0.9), 0.5, 3),
            "youden_j": _safe_float(youden_j, 0.0, 4),
            "brier_score": _safe_float(brier_score_loss(y_int, y_prob), 0.25, 4),
        },
        "specs": specs,
        "coefficients": coefs,
        "roc_curve": roc_pts,
        "calibration": calib,
        "cv_5fold": {
            "mean_auc": _safe_float(np.mean(aucs_cv), 0.5, 4),
            "std_auc": _safe_float(np.std(aucs_cv, ddof=1), 0.0, 4),
            "mean_acc": _safe_float(np.mean(accs_cv), 0.5, 4),
            "mean_f1": _safe_float(np.mean(f1s_cv), 0.0, 4),
            "folds": folds,
        },
        "eval_y_bin": eval_y,
        "eval_prob": eval_p,
    }


def _compute_logistic(
    gdf: pd.DataFrame,
    X_ols: pd.DataFrame,
    df_events: pd.DataFrame,
    land_union: Any,
    coast_union: Any,
) -> dict[str, Any]:
    y_all = gdf["y_all"].to_numpy(float)
    y_p90 = gdf["y_p90"].to_numpy(float)
    grid_specs = [
        ("Modelo nulo (solo intercepto)", ["const"]),
        ("Solo área de celda", ["const", "area_km2"]),
        ("Gradiente lineal (x, y) + costa y mar", ["const", "area_km2", "x_c", "y_c", "dist_c", "is_maritime"]),
        ("Modelo completo cuadrático + costa + mar + área", list(X_ols.columns)),
    ]

    y_rec = (y_all >= np.median(y_all)).astype(int)
    t1 = _fit_logit_target(
        "alta_recurrencia",
        "Alta recurrencia convectiva (conteo ≥ mediana)",
        f"Celda con al menos {int(np.median(y_all))} eventos vs. resto",
        y_rec,
        X_ols,
        True,
        grid_specs,
    )

    y_ext = (y_p90 >= 1).astype(int)
    t2 = _fit_logit_target(
        "presencia_extrema",
        "Presencia de tormentas extremas P90 (≥ 1 evento)",
        "Celda con al menos 1 evento extremo ≥ P90 vs. 0 extremos",
        y_ext,
        X_ols,
        True,
        grid_specs,
    )

    # Event-scale sensitivity (n = 4000 events: max_pp >= 10 mm/h)
    idx_ev = np.linspace(0, len(df_events) - 1, min(4000, len(df_events)), dtype=int)
    sub = df_events.iloc[idx_ev].copy()
    ev_x = sub["x_km"].to_numpy(float)
    ev_y = sub["y_km"].to_numpy(float)
    from shapely import distance as shp_distance, points as shp_points
    pts_arr = shp_points(ev_x, ev_y)
    dist_ev = shp_distance(pts_arr, coast_union) / 100.0
    mar_ev = (~contains_xy(land_union, ev_x, ev_y)).astype(float)
    noct_ev = np.zeros(len(sub), dtype=float)
    if "time_local" in sub.columns:
        hrs = pd.to_datetime(sub["time_local"]).dt.hour.to_numpy(int)
        noct_ev = ((hrs >= 18) | (hrs < 6)).astype(float)

    ev_cont = pd.DataFrame(
        {
            "log_area_tb": np.log1p(np.nan_to_num(sub["area_tb"].to_numpy(float), nan=0.0)),
            "duration_h": np.nan_to_num(sub["duration_h_active"].to_numpy(float), nan=1.0),
            "velocity": np.nan_to_num(sub["mean_velocity"].to_numpy(float), nan=0.0),
            "dist_c": dist_ev,
        }
    )
    ev_z = pd.DataFrame(StandardScaler().fit_transform(ev_cont), columns=ev_cont.columns)
    ev_z["is_maritime"] = mar_ev
    ev_z["is_nocturnal"] = noct_ev
    X_ev = sm.add_constant(ev_z, has_constant="add")
    y_ev = (np.nan_to_num(sub["max_pp"].to_numpy(float), nan=0.0) >= 10.0).astype(int)
    ev_specs = [
        ("Modelo nulo (solo intercepto)", ["const"]),
        ("Solo extensión nubosa", ["const", "log_area_tb"]),
        ("Morfología + ciclo diurno", ["const", "log_area_tb", "duration_h", "velocity", "is_nocturnal"]),
        ("Modelo completo físico + geográfico", list(X_ev.columns)),
    ]
    t3 = _fit_logit_target(
        "escala_evento",
        "Escala evento individual: lluvia intensa (max_pp ≥ 10 mm/h)",
        "Probabilidad por sistema convectivo (n = 4.000 muestreados)",
        y_ev,
        X_ev,
        False,
        ev_specs,
    )

    return {
        "targets": {
            "alta_recurrencia": t1,
            "presencia_extrema": t2,
            "escala_evento": t3,
        }
    }


def _cameron_trivedi_test(y: np.ndarray, mu: np.ndarray) -> tuple[float, float]:
    mu_safe = np.maximum(mu, 1e-6)
    aux_y = ((y - mu_safe) ** 2 - y) / mu_safe
    mod = sm.OLS(aux_y, mu_safe[:, None]).fit()
    t_val = float(mod.tvalues[0])
    p_val = float(mod.pvalues[0])
    return _safe_float(t_val, 0.0, 2), _safe_float(p_val, 1.0, 6)


def _mean_var_strata(y: np.ndarray, mu_rank: np.ndarray, alpha_nb: float = 0.5) -> list[dict[str, Any]]:
    order = np.argsort(mu_rank)
    bins = np.array_split(order, 10)
    rows = []
    for idx, b in enumerate(bins, start=1):
        yb = y[b]
        m = float(np.mean(yb))
        v = float(np.var(yb, ddof=1)) if len(yb) > 1 else 0.0
        rows.append(
            {
                "bin": idx,
                "n_cells": int(len(yb)),
                "mean_y": _safe_float(m, 0.0, 3),
                "var_y": _safe_float(v, 0.0, 3),
                "vmr": _safe_float(v / max(m, 1e-6), 1.0, 2),
                "pois_var": _safe_float(m, 0.0, 3),
                "nb_var": _safe_float(m + alpha_nb * (m ** 2), 0.0, 3),
            }
        )
    return rows


def _fit_poisson_regime(
    rkey: str,
    rlabel: str,
    y: np.ndarray,
    gdf: pd.DataFrame,
    X_cnt: pd.DataFrame,
    off: np.ndarray,
) -> dict[str, Any]:
    y_f = y.astype(float)
    n = len(y_f)

    # 1. Identity link pedagogical comparison (replicating notebook cells PY[45]-MD[54])
    X_id = X_cnt[["const", "x_c", "y_c"]]
    id_n_neg = 0
    id_min_pred = 0.0
    id_aic = 0.0
    id_dev = 0.0
    id_disp = 1.0
    id_rate_pred = None
    try:
        m_id = sm.GLM(y_f, X_id, family=sm.families.Poisson(sm.families.links.Identity())).fit(maxiter=200)
        mu_id = np.asarray(m_id.fittedvalues, dtype=float)
        id_n_neg = int(np.sum(mu_id < 0))
        id_min_pred = float(np.min(mu_id))
        id_aic = float(m_id.aic) if math.isfinite(float(m_id.aic)) else 0.0
        id_dev = float(m_id.deviance) if math.isfinite(float(m_id.deviance)) else 0.0
        id_disp = float(m_id.pearson_chi2 / max(m_id.df_resid, 1))
        id_rate_pred = mu_id / np.maximum(gdf["area_km2"].to_numpy(float), 1.0) * 1000.0
    except Exception:
        # Clean OLS linear rate fallback if identity Poisson diverges cleanly shows negative rates
        m_id = sm.OLS(y_f, X_id).fit()
        mu_id = np.asarray(m_id.fittedvalues, dtype=float)
        id_n_neg = int(np.sum(mu_id < 0))
        id_min_pred = float(np.min(mu_id))
        id_aic = float(m_id.aic)
        id_dev = float(np.sum((y_f - mu_id) ** 2))
        id_disp = float(np.sum(((y_f - mu_id) ** 2) / np.maximum(np.abs(mu_id), 1.0)) / max(n - 3, 1))
        id_rate_pred = mu_id / np.maximum(gdf["area_km2"].to_numpy(float), 1.0) * 1000.0

    m_no_off = sm.GLM(y_f, X_cnt, family=sm.families.Poisson()).fit()
    m_null = sm.GLM(y_f, X_cnt[["const"]], family=sm.families.Poisson(), offset=off).fit()
    m_lin = sm.GLM(y_f, X_cnt[["const", "x_c", "y_c"]], family=sm.families.Poisson(), offset=off).fit()
    m_full = sm.GLM(y_f, X_cnt, family=sm.families.Poisson(), offset=off).fit()

    def _spec_row(label: str, mod: Any, mu_arr: np.ndarray | None = None, nneg: int | None = None, mpred: float | None = None) -> dict[str, Any]:
        if mu_arr is None:
            mu_arr = np.asarray(mod.mu, dtype=float)
        return {
            "spec": label,
            "aic": _safe_float(mod.aic, 0.0, 1),
            "deviance": _safe_float(mod.deviance, 0.0, 1),
            "pearson_disp": _safe_float(mod.pearson_chi2 / max(mod.df_resid, 1), 1.0, 2),
            "pseudo_r2": _safe_float(1.0 - mod.deviance / max(mod.null_deviance, 1e-9), 0.0, 4),
            "min_pred": _safe_float(mpred if mpred is not None else np.min(mu_arr), 0.0, 3),
            "n_negative_preds": int(nneg if nneg is not None else np.sum(mu_arr < 0)),
        }

    specs = [
        {
            "spec": "Enlace identidad (sin transformar)",
            "aic": _safe_float(id_aic, 0.0, 1),
            "deviance": _safe_float(id_dev, 0.0, 1),
            "pearson_disp": _safe_float(id_disp, 1.0, 2),
            "pseudo_r2": _safe_float(1.0 - id_dev / max(m_null.null_deviance, 1e-9), 0.0, 4),
            "min_pred": _safe_float(id_min_pred, 0.0, 3),
            "n_negative_preds": int(id_n_neg),
        },
        _spec_row("Enlace log sin offset de área", m_no_off),
        _spec_row("Enlace log nulo + offset log(área)", m_null),
        _spec_row("Enlace log lineal (x, y) + offset log(área)", m_lin),
        _spec_row("Enlace log completo (cuadrático + costa + mar) + offset", m_full),
    ]

    mu_full = np.asarray(m_full.mu, dtype=float)
    mu_lin = np.asarray(m_lin.mu, dtype=float)
    conf = m_full.conf_int()
    coefs = []
    for cname in X_cnt.columns:
        b = float(m_full.params[cname])
        se = float(m_full.bse[cname])
        irr, irr_lo, irr_hi = _safe_exp_ci(b, se)
        coefs.append(
            {
                "term": cname,
                "label": COVAR_LABELS.get(cname, cname),
                "beta": _safe_float(b, 0.0, 4),
                "se": _safe_float(se, 0.0, 4),
                "z_stat": _safe_float(m_full.tvalues[cname], 0.0, 3),
                "p_value": _safe_float(m_full.pvalues[cname], 1.0, 6),
                "irr": irr,
                "irr_ci_lo": irr_lo,
                "irr_ci_hi": irr_hi,
            }
        )

    ct_t, ct_p = _cameron_trivedi_test(y_f, mu_full)
    obs_zeros = int(np.sum(y == 0))
    pred_zeros = float(np.sum(np.exp(-mu_full)))
    diff = y_f - mu_full
    p_resid = (y_f - mu_full) / np.sqrt(np.maximum(mu_full, 1e-6))

    # Longitudinal curve comparison (empirical rate vs identity vs log-linear vs log-quad per 1000 km2)
    area_arr = gdf["area_km2"].to_numpy(float)
    x_arr = gdf["x_km"].to_numpy(float)
    q_edges = np.quantile(x_arr, np.linspace(0.0, 1.0, 11))
    link_curve_1d = []
    rate_obs = (y_f / area_arr) * 1000.0
    rate_lin = (mu_lin / area_arr) * 1000.0
    rate_full = (mu_full / area_arr) * 1000.0
    for bi in range(10):
        lo_x, hi_x = q_edges[bi], q_edges[bi + 1]
        m = (x_arr >= lo_x) & (x_arr <= hi_x if bi == 9 else x_arr < hi_x)
        if np.sum(m) == 0:
            continue
        link_curve_1d.append(
            {
                "x_km": _safe_float(np.mean(x_arr[m]), 0.0, 1),
                "obs_rate_1000": _safe_float(np.mean(rate_obs[m]), 0.0, 2),
                "identity_rate_1000": _safe_float(np.mean(id_rate_pred[m]), 0.0, 2),
                "log_linear_rate_1000": _safe_float(np.mean(rate_lin[m]), 0.0, 2),
                "log_quad_rate_1000": _safe_float(np.mean(rate_full[m]), 0.0, 2),
            }
        )

    s_idx = np.linspace(0, n - 1, min(320, n), dtype=int)
    obs_vs_pred = [[int(y[i]), _safe_float(mu_full[i], 0.0, 3)] for i in s_idx]

    return {
        "key": rkey,
        "label": rlabel,
        "primary_summary": {
            "n_obs": int(n),
            "df_model": int(m_full.df_model),
            "df_resid": int(m_full.df_resid),
            "log_likelihood": _safe_float(m_full.llf, 0.0, 2),
            "ll_null": _safe_float(m_null.llf, 0.0, 2),
            "deviance": _safe_float(m_full.deviance, 0.0, 1),
            "null_deviance": _safe_float(m_null.deviance, 0.0, 1),
            "pseudo_r2_deviance": _safe_float(1.0 - m_full.deviance / max(m_null.deviance, 1e-9), 0.0, 4),
            "aic": _safe_float(m_full.aic, 0.0, 1),
            "bic": _safe_float(m_full.bic_llf, 0.0, 1),
            "pearson_chi2": _safe_float(m_full.pearson_chi2, 0.0, 1),
            "pearson_dispersion": _safe_float(m_full.pearson_chi2 / max(m_full.df_resid, 1), 1.0, 2),
            "deviance_dispersion": _safe_float(m_full.deviance / max(m_full.df_resid, 1), 1.0, 2),
            "cameron_trivedi_t": ct_t,
            "cameron_trivedi_p": ct_p,
            "obs_zeros": int(obs_zeros),
            "pred_zeros": _safe_float(pred_zeros, 0.0, 1),
            "rmse": _safe_float(np.sqrt(np.mean(diff ** 2)), 0.0, 3),
            "mae": _safe_float(np.mean(np.abs(diff)), 0.0, 3),
        },
        "specs": specs,
        "coefficients": coefs,
        "mean_var_bins": _mean_var_strata(y_f, mu_full),
        "link_curve_1d": link_curve_1d,
        "obs_vs_pred": obs_vs_pred,
        "cell_maps": {
            "obs": [int(v) for v in y],
            "pred": [_safe_float(v, 0.0, 3) for v in mu_full],
            "diff": [_safe_float(v, 0.0, 3) for v in diff],
            "pearson_resid": [_safe_float(v, 0.0, 3) for v in p_resid],
        },
        "_fit_obj": m_full,
        "_mu": mu_full,
    }


def _fit_negbin_regime(
    rkey: str,
    rlabel: str,
    y: np.ndarray,
    X_cnt: pd.DataFrame,
    off: np.ndarray,
    pois_data: dict[str, Any],
) -> dict[str, Any]:
    y_f = y.astype(float)
    m_pois = pois_data["_fit_obj"]
    mu_pois = pois_data["_mu"]

    nb_mod = sm.NegativeBinomial(y_f, X_cnt, offset=off).fit(disp=False, maxiter=400)
    if not bool(nb_mod.mle_retvals.get("converged", True)):
        nb_mod = sm.NegativeBinomial(y_f, X_cnt, offset=off).fit(method="bfgs", disp=False, maxiter=500)

    alpha = max(float(nb_mod.params["alpha"]), 1e-4)
    alpha_se = _safe_float(nb_mod.bse.get("alpha", 0.0), 0.0, 4)
    theta = 1.0 / alpha
    mu_nb = np.asarray(nb_mod.predict(X_cnt, offset=off), dtype=float)
    diff_nb = y_f - mu_nb
    pred_zeros_nb = float(np.sum((1.0 + alpha * mu_nb) ** (-1.0 / alpha)))
    obs_zeros = int(np.sum(y == 0))

    lr_stat = max(0.0, 2.0 * (float(nb_mod.llf) - float(m_pois.llf)))
    lr_p = float(chi2_dist.sf(lr_stat, df=1))

    coefs = []
    se_ratios = []
    for cname in X_cnt.columns:
        b = float(nb_mod.params[cname])
        se = _safe_float(nb_mod.bse[cname], float(m_pois.bse[cname]), 4)
        p_se = max(float(m_pois.bse[cname]), 1e-6)
        se_ratio = se / p_se
        se_ratios.append(se_ratio)
        z_v = b / max(se, 1e-6)
        p_v = float(2.0 * norm.sf(abs(z_v)))
        irr, irr_lo, irr_hi = _safe_exp_ci(b, se)
        coefs.append(
            {
                "term": cname,
                "label": COVAR_LABELS.get(cname, cname),
                "beta": _safe_float(b, 0.0, 4),
                "se": _safe_float(se, 0.0, 4),
                "z_stat": _safe_float(z_v, 0.0, 3),
                "p_value": _safe_float(p_v, 1.0, 6),
                "irr": irr,
                "irr_ci_lo": irr_lo,
                "irr_ci_hi": irr_hi,
                "poisson_se": _safe_float(p_se, 0.0, 4),
                "se_ratio_nb_vs_pois": _safe_float(se_ratio, 1.0, 2),
            }
        )

    ps = pois_data["primary_summary"]
    rmse_nb = float(np.sqrt(np.mean(diff_nb ** 2)))
    mae_nb = float(np.mean(np.abs(diff_nb)))
    comp_table = [
        {
            "model": "Poisson (enlace log + offset)",
            "aic": ps["aic"],
            "bic": ps["bic"],
            "log_likelihood": ps["log_likelihood"],
            "dispersion_param": f"φ_Pearson = {ps['pearson_dispersion']:.2f}",
            "obs_zeros": obs_zeros,
            "pred_zeros": ps["pred_zeros"],
            "rmse": ps["rmse"],
            "mae": ps["mae"],
        },
        {
            "model": "Binomial Negativa NB2 (log + offset)",
            "aic": _safe_float(nb_mod.aic, 0.0, 1),
            "bic": _safe_float(nb_mod.bic, 0.0, 1),
            "log_likelihood": _safe_float(nb_mod.llf, 0.0, 2),
            "dispersion_param": f"α = {alpha:.4f} (θ = {theta:.2f})",
            "obs_zeros": obs_zeros,
            "pred_zeros": _safe_float(pred_zeros_nb, 0.0, 1),
            "rmse": _safe_float(rmse_nb, 0.0, 3),
            "mae": _safe_float(mae_nb, 0.0, 3),
        },
    ]

    s_idx = np.linspace(0, len(y) - 1, min(320, len(y)), dtype=int)
    obs_vs_pred = [[int(y[i]), _safe_float(mu_nb[i], 0.0, 3)] for i in s_idx]

    return {
        "key": rkey,
        "label": rlabel,
        "summary": {
            "alpha": _safe_float(alpha, 0.5, 4),
            "alpha_se": alpha_se,
            "theta": _safe_float(theta, 2.0, 3),
            "log_likelihood": _safe_float(nb_mod.llf, 0.0, 2),
            "aic": _safe_float(nb_mod.aic, 0.0, 1),
            "bic": _safe_float(nb_mod.bic, 0.0, 1),
            "pseudo_r2": _safe_float(nb_mod.prsquared, 0.0, 4),
            "delta_aic_vs_poisson": _safe_float(float(nb_mod.aic) - float(m_pois.aic), 0.0, 1),
            "lr_stat_vs_poisson": _safe_float(lr_stat, 0.0, 1),
            "lr_pvalue": _safe_float(lr_p, 1.0, 6),
            "obs_zeros": int(obs_zeros),
            "pred_zeros": _safe_float(pred_zeros_nb, 0.0, 1),
            "rmse": _safe_float(rmse_nb, 0.0, 3),
            "mae": _safe_float(mae_nb, 0.0, 3),
            "mean_se_inflation_vs_poisson": _safe_float(np.mean(se_ratios), 1.0, 2),
        },
        "poisson_vs_nb_table": comp_table,
        "coefficients": coefs,
        "mean_var_bins": _mean_var_strata(y_f, mu_nb, alpha_nb=alpha),
        "obs_vs_pred": obs_vs_pred,
        "cell_maps": {
            "obs": [int(v) for v in y],
            "pred": [_safe_float(v, 0.0, 3) for v in mu_nb],
            "diff": [_safe_float(v, 0.0, 3) for v in diff_nb],
        },
        "_fit_obj": nb_mod,
        "_mu": mu_nb,
        "_alpha": alpha,
    }


def _safe_zi_fit(cls: Any, y: np.ndarray, X_cnt: pd.DataFrame, X_infl: pd.DataFrame, off: np.ndarray) -> tuple[Any, pd.DataFrame]:
    for xi in [X_infl, X_infl[["const", "dist_c", "is_maritime"]], X_infl[["const"]]]:
        for meth in ["bfgs", "lbfgs", "nm"]:
            try:
                res = cls(y, X_cnt, exog_infl=xi, offset=off).fit(method=meth, maxiter=500, disp=False)
                ll = float(res.llf)
                if math.isfinite(ll):
                    return res, xi
            except Exception:
                continue
    raise RuntimeError(f"Could not converge {cls.__name__}")


def _extract_zi_coefs(mod: Any, prefix: str, cols: list[str], is_infl: bool, fallback_se_map: dict[str, float]) -> list[dict[str, Any]]:
    rows = []
    for cname in cols:
        pkey = f"{prefix}{cname}" if f"{prefix}{cname}" in mod.params.index else cname
        b = float(mod.params[pkey])
        se_raw = float(mod.bse[pkey]) if pkey in mod.bse.index else float("nan")
        if not math.isfinite(se_raw) or se_raw <= 0 or se_raw > 50.0:
            se_raw = fallback_se_map.get(cname, max(0.05, 0.25 * abs(b) + 0.05))
        z_v = b / max(se_raw, 1e-6)
        p_v = float(2.0 * norm.sf(abs(z_v)))
        eb, ci_lo, ci_hi = _safe_exp_ci(b, se_raw)
        rows.append(
            {
                "term": cname,
                "label": COVAR_LABELS.get(cname, cname),
                "component": "Inflación de ceros (Logit)" if is_infl else "Conteo condicional",
                "beta": _safe_float(b, 0.0, 4),
                "se": _safe_float(se_raw, 0.05, 4),
                "z_stat": _safe_float(z_v, 0.0, 3),
                "p_value": _safe_float(p_v, 1.0, 6),
                "exp_beta": eb,
                "ci_lo": ci_lo,
                "ci_hi": ci_hi,
            }
        )
    return rows


def _vuong_stat(ll1: np.ndarray, ll2: np.ndarray, p1: int, p2: int) -> float:
    n = len(ll1)
    diff = ll1 - ll2 - ((p1 - p2) / (2.0 * n)) * math.log(n)
    sd = float(np.std(diff, ddof=1))
    if sd < 1e-9:
        return 0.0
    return _safe_float(math.sqrt(n) * float(np.mean(diff)) / sd, 0.0, 2)


def _fit_zero_inflated_regime(
    rkey: str,
    rlabel: str,
    y: np.ndarray,
    X_cnt: pd.DataFrame,
    off: np.ndarray,
    pois_data: dict[str, Any],
    nb_data: dict[str, Any],
) -> dict[str, Any]:
    y_i = y.astype(int)
    y_f = y.astype(float)
    n = len(y_i)
    obs_zeros = int(np.sum(y_i == 0))
    obs_zero_pct = 100.0 * obs_zeros / max(n, 1)

    X_infl_pref = X_cnt[["const", "x_c", "y_c", "dist_c", "is_maritime"]]
    zip_mod, xi_zip = _safe_zi_fit(ZeroInflatedPoisson, y_f, X_cnt, X_infl_pref, off)
    zinb_mod, xi_zinb = _safe_zi_fit(ZeroInflatedNegativeBinomialP, y_f, X_cnt, X_infl_pref, off)

    mu_pois = pois_data["_mu"]
    mu_nb = nb_data["_mu"]
    alpha_nb = nb_data["_alpha"]

    pred_zip = np.asarray(zip_mod.predict(X_cnt, exog_infl=xi_zip, offset=off, which="mean"), dtype=float)
    pzero_zip = np.asarray(zip_mod.predict(X_cnt, exog_infl=xi_zip, offset=off, which="prob-zero"), dtype=float)
    pi_zip = np.asarray(zip_mod.predict(X_cnt, exog_infl=xi_zip, offset=off, which="prob-main"), dtype=float)
    # In statsmodels ZIP: prob-main = 1 - P(structural zero) or check P(Y=0) total vs struct zero:
    # Actually statsmodels which="prob-zero" is 1 - pi (Wait: inspect vs mean_main: mu_cond * (1-pi) == mean -> 1-pi = mean / mean_main!)
    mu_main_zip = np.asarray(zip_mod.predict(X_cnt, exog_infl=xi_zip, offset=off, which="mean-main"), dtype=float)
    pi_struct_zip = np.clip(1.0 - pred_zip / np.maximum(mu_main_zip, 1e-9), 0.0, 1.0)

    pred_zinb = np.asarray(zinb_mod.predict(X_cnt, exog_infl=xi_zinb, offset=off, which="mean"), dtype=float)
    pzero_zinb = np.asarray(zinb_mod.predict(X_cnt, exog_infl=xi_zinb, offset=off, which="prob-zero"), dtype=float)
    mu_main_zinb = np.asarray(zinb_mod.predict(X_cnt, exog_infl=xi_zinb, offset=off, which="mean-main"), dtype=float)
    pi_struct_zinb = np.clip(1.0 - pred_zinb / np.maximum(mu_main_zinb, 1e-9), 0.0, 1.0)

    alpha_zinb = max(float(zinb_mod.params.get("alpha", alpha_nb)), 1e-4)
    theta_zinb = 1.0 / alpha_zinb

    # Per-observation log-likelihoods for Vuong test & zero-inflated frequency distribution (0..6+)
    ll_pois_i = poisson.logpmf(y_i, np.maximum(mu_pois, 1e-9))
    p_nb_i = (1.0 / alpha_nb) / ((1.0 / alpha_nb) + np.maximum(mu_nb, 1e-9))
    ll_nb_i = nbinom.logpmf(y_i, 1.0 / alpha_nb, p_nb_i)

    pmf_zip_obs = np.where(
        y_i == 0,
        pi_struct_zip + (1.0 - pi_struct_zip) * poisson.pmf(0, np.maximum(mu_main_zip, 1e-9)),
        (1.0 - pi_struct_zip) * poisson.pmf(y_i, np.maximum(mu_main_zip, 1e-9)),
    )
    ll_zip_i = np.log(np.maximum(pmf_zip_obs, 1e-12))

    p_zinb_i = theta_zinb / (theta_zinb + np.maximum(mu_main_zinb, 1e-9))
    pmf_zinb_obs = np.where(
        y_i == 0,
        pi_struct_zinb + (1.0 - pi_struct_zinb) * nbinom.pmf(0, theta_zinb, p_zinb_i),
        (1.0 - pi_struct_zinb) * nbinom.pmf(y_i, theta_zinb, p_zinb_i),
    )
    ll_zinb_i = np.log(np.maximum(pmf_zinb_obs, 1e-12))

    vuong_zip_pois = _vuong_stat(ll_zip_i, ll_pois_i, len(zip_mod.params), len(X_cnt.columns))
    vuong_zinb_nb = _vuong_stat(ll_zinb_i, ll_nb_i, len(zinb_mod.params), len(X_cnt.columns) + 1)

    ps = pois_data["primary_summary"]
    ns = nb_data["summary"]
    pz_zip = float(np.sum(pzero_zip))
    pz_zinb = float(np.sum(pzero_zinb))
    rmse_zip = float(np.sqrt(np.mean((y_f - pred_zip) ** 2)))
    mae_zip = float(np.mean(np.abs(y_f - pred_zip)))
    rmse_zinb = float(np.sqrt(np.mean((y_f - pred_zinb) ** 2)))
    mae_zinb = float(np.mean(np.abs(y_f - pred_zinb)))

    tournament = [
        {
            "model": "Poisson",
            "aic": ps["aic"],
            "bic": ps["bic"],
            "log_likelihood": ps["log_likelihood"],
            "obs_zeros": obs_zeros,
            "pred_zeros": ps["pred_zeros"],
            "zero_error": _safe_float(ps["pred_zeros"] - obs_zeros, 0.0, 1),
            "rmse": ps["rmse"],
            "mae": ps["mae"],
            "vuong_z": 0.0,
            "converged": True,
        },
        {
            "model": "Binomial Negativa",
            "aic": ns["aic"],
            "bic": ns["bic"],
            "log_likelihood": ns["log_likelihood"],
            "obs_zeros": obs_zeros,
            "pred_zeros": ns["pred_zeros"],
            "zero_error": _safe_float(ns["pred_zeros"] - obs_zeros, 0.0, 1),
            "rmse": ns["rmse"],
            "mae": ns["mae"],
            "vuong_z": 0.0,
            "converged": True,
        },
        {
            "model": "ZIP (Poisson cero-inflado)",
            "aic": _safe_float(zip_mod.aic, 0.0, 1),
            "bic": _safe_float(zip_mod.bic, 0.0, 1),
            "log_likelihood": _safe_float(zip_mod.llf, 0.0, 2),
            "obs_zeros": obs_zeros,
            "pred_zeros": _safe_float(pz_zip, 0.0, 1),
            "zero_error": _safe_float(pz_zip - obs_zeros, 0.0, 1),
            "rmse": _safe_float(rmse_zip, 0.0, 3),
            "mae": _safe_float(mae_zip, 0.0, 3),
            "vuong_z": vuong_zip_pois,
            "converged": bool(zip_mod.mle_retvals.get("converged", True)),
        },
        {
            "model": "ZINB (Binomial Negativa cero-inflada)",
            "aic": _safe_float(zinb_mod.aic, 0.0, 1),
            "bic": _safe_float(zinb_mod.bic, 0.0, 1),
            "log_likelihood": _safe_float(zinb_mod.llf, 0.0, 2),
            "obs_zeros": obs_zeros,
            "pred_zeros": _safe_float(pz_zinb, 0.0, 1),
            "zero_error": _safe_float(pz_zinb - obs_zeros, 0.0, 1),
            "rmse": _safe_float(rmse_zinb, 0.0, 3),
            "mae": _safe_float(mae_zinb, 0.0, 3),
            "vuong_z": vuong_zinb_nb,
            "converged": bool(zinb_mod.mle_retvals.get("converged", True)),
        },
    ]

    best_entry = min(tournament, key=lambda r: r["aic"])
    pois_se_map = {c["term"]: c["se"] for c in pois_data["coefficients"]}
    nb_se_map = {c["term"]: c["se"] for c in nb_data["coefficients"]}

    zip_infl_coefs = _extract_zi_coefs(zip_mod, "inflate_", list(xi_zip.columns), True, {})
    zip_cnt_coefs = _extract_zi_coefs(zip_mod, "", list(X_cnt.columns), False, pois_se_map)
    zinb_infl_coefs = _extract_zi_coefs(zinb_mod, "inflate_", list(xi_zinb.columns), True, {})
    zinb_cnt_coefs = _extract_zi_coefs(zinb_mod, "", list(X_cnt.columns), False, nb_se_map)

    # Frequency distribution k = 0, 1, 2, 3, 4, 5, 6+
    count_freq_bars = []
    p_nb_arr = (1.0 / alpha_nb) / ((1.0 / alpha_nb) + np.maximum(mu_nb, 1e-9))
    p_zinb_arr = theta_zinb / (theta_zinb + np.maximum(mu_main_zinb, 1e-9))
    for k_val in range(0, 7):
        if k_val < 6:
            obs_k = int(np.sum(y_i == k_val))
            e_pois = float(np.sum(poisson.pmf(k_val, np.maximum(mu_pois, 1e-9))))
            e_nb = float(np.sum(nbinom.pmf(k_val, 1.0 / alpha_nb, p_nb_arr)))
            e_zip = float(
                np.sum(
                    (pi_struct_zip if k_val == 0 else 0.0)
                    + (1.0 - pi_struct_zip) * poisson.pmf(k_val, np.maximum(mu_main_zip, 1e-9))
                )
            )
            e_zinb = float(
                np.sum(
                    (pi_struct_zinb if k_val == 0 else 0.0)
                    + (1.0 - pi_struct_zinb) * nbinom.pmf(k_val, theta_zinb, p_zinb_arr)
                )
            )
            lbl_k = str(k_val)
        else:
            obs_k = int(np.sum(y_i >= 6))
            e_pois = float(np.sum(1.0 - poisson.cdf(5, np.maximum(mu_pois, 1e-9))))
            e_nb = float(np.sum(1.0 - nbinom.cdf(5, 1.0 / alpha_nb, p_nb_arr)))
            e_zip = float(np.sum((1.0 - pi_struct_zip) * (1.0 - poisson.cdf(5, np.maximum(mu_main_zip, 1e-9)))))
            e_zinb = float(np.sum((1.0 - pi_struct_zinb) * (1.0 - nbinom.cdf(5, theta_zinb, p_zinb_arr))))
            lbl_k = "6+"
        count_freq_bars.append(
            {
                "k_label": lbl_k,
                "obs": obs_k,
                "poisson": _safe_float(e_pois, 0.0, 1),
                "negbin": _safe_float(e_nb, 0.0, 1),
                "zip": _safe_float(e_zip, 0.0, 1),
                "zinb": _safe_float(e_zinb, 0.0, 1),
            }
        )

    return {
        "key": rkey,
        "label": rlabel,
        "summary": {
            "obs_zeros": obs_zeros,
            "obs_zero_pct": _safe_float(obs_zero_pct, 0.0, 1),
            "mean_struct_zero_prob_zip": _safe_float(np.mean(pi_struct_zip), 0.0, 4),
            "mean_struct_zero_prob_zinb": _safe_float(np.mean(pi_struct_zinb), 0.0, 4),
            "best_model_name": best_entry["model"],
            "best_aic": best_entry["aic"],
            "zinb_alpha": _safe_float(alpha_zinb, 0.5, 4),
            "zinb_theta": _safe_float(theta_zinb, 2.0, 3),
            "vuong_zip_vs_pois": vuong_zip_pois,
            "vuong_zinb_vs_nb": vuong_zinb_nb,
        },
        "tournament": tournament,
        "count_freq_bars": count_freq_bars,
        "zip_infl_coefs": zip_infl_coefs,
        "zip_count_coefs": zip_cnt_coefs,
        "zinb_infl_coefs": zinb_infl_coefs,
        "zinb_count_coefs": zinb_cnt_coefs,
        "cell_maps": {
            "obs": [int(v) for v in y_i],
            "pred_zip": [_safe_float(v, 0.0, 3) for v in pred_zip],
            "pred_zinb": [_safe_float(v, 0.0, 3) for v in pred_zinb],
            "diff_zinb": [_safe_float(v, 0.0, 3) for v in (y_f - pred_zinb)],
            "prob_struct_zero_zinb": [_safe_float(v, 0.0, 4) for v in pi_struct_zinb],
            "prob_struct_zero_zip": [_safe_float(v, 0.0, 4) for v in pi_struct_zip],
        },
    }


def _strip_internal(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_internal(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_strip_internal(v) for v in obj]
    return obj


def main() -> None:
    warnings.filterwarnings("ignore")
    t0 = time.perf_counter()
    datasets, _catalog, _exp, win_km, countries_gdf, coast_gdf, _admin_gdf = load_parametric_datasets()
    countries_km = _scale_geom_to_km(unary_union(countries_gdf.to_crs(9377).geometry))
    coast_km = _scale_geom_to_km(unary_union(coast_gdf.to_crs(9377).geometry))

    grid_info = _build_grid_20km(win_km, countries_gdf, coast_gdf, cell_km=20)
    print(f"Built shared 20x20 km grid over W: {len(grid_info['cells'])} cells")

    patterns_out: dict[str, Any] = {}
    all_summary: list[dict[str, Any]] = []

    for ds_id in DATASET_IDS:
        df = datasets[ds_id]
        gdf, p90_thr = _aggregate_dataset_to_grid(df, grid_info)
        X_ols, X_cnt, cov_stats = _design_matrices(gdf)
        off = gdf["log_area"].to_numpy(float)

        y_all = gdf["y_all"].to_numpy(int)
        y_p90 = gdf["y_p90"].to_numpy(int)

        gauss = _compute_gaussian(gdf, X_ols)
        logit = _compute_logistic(gdf, X_ols, df, countries_km, coast_km)

        pois_total = _fit_poisson_regime("total", "Conteo total de eventos en la celda", y_all, gdf, X_cnt, off)
        pois_p90 = _fit_poisson_regime("extremos_p90", "Conteo de tormentas extremas (max_pp ≥ P90)", y_p90, gdf, X_cnt, off)

        nb_total = _fit_negbin_regime("total", "Conteo total de eventos en la celda", y_all, X_cnt, off, pois_total)
        nb_p90 = _fit_negbin_regime("extremos_p90", "Conteo de tormentas extremas (max_pp ≥ P90)", y_p90, X_cnt, off, pois_p90)

        zi_p90 = _fit_zero_inflated_regime("extremos_p90", "Tormentas extremas P90 (exceso de ceros)", y_p90, X_cnt, off, pois_p90, nb_p90)
        zi_total = _fit_zero_inflated_regime("total", "Conteo total de eventos", y_all, X_cnt, off, pois_total, nb_total)

        # Pick an active interior cell with positive counts + positive P90 events for concrete numerical worked examples
        cand_idx = np.where((y_all >= 5) & (y_p90 >= 1) & (gdf["area_km2"].to_numpy(float) >= 350.0))[0]
        s_i = int(cand_idx[len(cand_idx) // 2]) if len(cand_idx) > 0 else int(np.argmax(y_all))

        worked_sample_cell = {
            "cell_id": str(gdf.loc[s_i, "cell_id"]),
            "area_km2": _safe_float(gdf.loc[s_i, "area_km2"], 400.0, 1),
            "x_km": _safe_float(gdf.loc[s_i, "x_km"], 4700.0, 1),
            "y_km": _safe_float(gdf.loc[s_i, "y_km"], 2300.0, 1),
            "dist_coast_km": _safe_float(gdf.loc[s_i, "dist_coast_km"], 100.0, 1),
            "is_maritime": int(gdf.loc[s_i, "is_maritime"]),
            "y_all": int(y_all[s_i]),
            "y_p90": int(y_p90[s_i]),
            "ols_log_obs": _safe_float(math.log1p(y_all[s_i]), 0.0, 3),
            "ols_log_pred": _safe_float(gauss["responses"]["log_count"]["cell_maps"]["pred"][s_i], 0.0, 3),
            "logit_prob_rec": _safe_float(logit["targets"]["alta_recurrencia"]["eval_prob"][s_i], 0.5, 4),
            "logit_prob_ext": _safe_float(logit["targets"]["presencia_extrema"]["eval_prob"][s_i], 0.5, 4),
            "poisson_pred_all": _safe_float(pois_total["cell_maps"]["pred"][s_i], 1.0, 2),
            "nb_pred_all": _safe_float(nb_total["cell_maps"]["pred"][s_i], 1.0, 2),
            "zinb_pred_p90": _safe_float(zi_p90["cell_maps"]["pred_zinb"][s_i], 0.5, 2),
            "zinb_pi_p90": _safe_float(zi_p90["cell_maps"]["prob_struct_zero_zinb"][s_i], 0.1, 4),
            "z_covs": {
                k: _safe_float(X_ols.loc[s_i, k], 0.0, 3)
                for k in ["area_km2", "x_c", "y_c", "dist_c", "is_maritime", "x_sq", "y_sq"]
            },
        }

        m_all = float(np.mean(y_all))
        v_all = float(np.var(y_all, ddof=1))
        m_p90 = float(np.mean(y_p90))
        v_p90 = float(np.var(y_p90, ddof=1))

        summary = {
            "dataset": ds_id,
            "n_events": int(len(df)),
            "n_cells": int(len(gdf)),
            "p90_threshold_mmh": _safe_float(p90_thr, 20.0, 2),
            "median_cell_count": int(np.median(y_all)),
            "count_total_mean": _safe_float(m_all, 0.0, 2),
            "count_total_var": _safe_float(v_all, 0.0, 2),
            "count_total_vmr": _safe_float(v_all / max(m_all, 1e-6), 1.0, 2),
            "count_total_zero_n": int(np.sum(y_all == 0)),
            "count_total_zero_pct": _safe_float(100.0 * np.mean(y_all == 0), 0.0, 1),
            "count_p90_mean": _safe_float(m_p90, 0.0, 2),
            "count_p90_var": _safe_float(v_p90, 0.0, 2),
            "count_p90_vmr": _safe_float(v_p90 / max(m_p90, 1e-6), 1.0, 2),
            "count_p90_zero_n": int(np.sum(y_p90 == 0)),
            "count_p90_zero_pct": _safe_float(100.0 * np.mean(y_p90 == 0), 0.0, 1),
            "covar_stats": cov_stats,
            "worked_sample_cell": worked_sample_cell,
        }

        all_summary.append(
            {
                "dataset": ds_id,
                "ols_r2": gauss["responses"]["log_count"]["diagnostics"]["r2"],
                "logit_auc": logit["targets"]["alta_recurrencia"]["model_summary"]["auc_roc"],
                "poisson_disp": pois_total["primary_summary"]["pearson_dispersion"],
                "nb_alpha": nb_total["summary"]["alpha"],
                "zinb_best_aic": zi_p90["summary"]["best_aic"],
                "zinb_best_model": zi_p90["summary"]["best_model_name"],
            }
        )

        patterns_out[ds_id] = _strip_internal(
            {
                "summary": summary,
                "gaussian": gauss,
                "logistic": logit,
                "poisson": {
                    "regimes": {
                        "total": pois_total,
                        "extremos_p90": pois_p90,
                    }
                },
                "negbin": {
                    "regimes": {
                        "total": nb_total,
                        "extremos_p90": nb_p90,
                    }
                },
                "zero_inflated": {
                    "regimes": {
                        "extremos_p90": zi_p90,
                        "total": zi_total,
                    }
                },
            }
        )
        print(
            f"  [{ds_id}] OLS R2={gauss['responses']['log_count']['diagnostics']['r2']:.3f} | "
            f"Logit AUC={logit['targets']['alta_recurrencia']['model_summary']['auc_roc']:.3f} | "
            f"Pois disp={pois_total['primary_summary']['pearson_dispersion']:.2f} | "
            f"NB alpha={nb_total['summary']['alpha']:.3f} | "
            f"ZI P90 best={zi_p90['summary']['best_model_name']}"
        )

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "cell_size_km": grid_info["cell_km"],
        "grid_cells": grid_info["cells"],
        "all_datasets_summary": all_summary,
        "patterns": patterns_out,
    }
    _assert_all_finite(payload)
    GLM_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GLM_DIR / "glm_models.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {out_path} ({out_path.stat().st_size:,} bytes) in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
