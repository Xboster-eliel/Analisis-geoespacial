"""Compute Tema 2 Part 2.2 (Cap. 14 Spatial OLS/Anselin LM, Cap. 15 Regimes & Multilevel/ICC,
Cap. 16 GWR & MGWR) across P1-P6.2 on the 775-cell areal lattice in W.
"""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "LOKY_MAX_CPU_COUNT"):
    os.environ.setdefault(_var, "1")

import json
import math
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import esda
import numpy as np
import pandas as pd
import spreg
import statsmodels.api as sm
from mgwr.gwr import GWR, MGWR
from mgwr.sel_bw import Sel_BW
from scipy.stats import chi2 as chi2_dist, linregress
from statsmodels.regression.mixed_linear_model import MixedLM
from statsmodels.stats.outliers_influence import variance_inflation_factor

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from areal_common import (  # noqa: E402
    AREAL_DIR,
    COVAR_KEYS,
    COVAR_LABELS,
    DATASET_IDS,
    MASK_CACHE_PATH,
    SEED,
    assert_all_finite,
    build_areal_base,
    load_or_build_mask_aggregations,
    row_std_lag,
    safe_float,
)


def _gauss_ll_aic(u: np.ndarray, k_params: int) -> tuple[float, float]:
    """Consistent Gaussian ML log-likelihood and AIC = -2*logll + 2*k."""
    n = max(1, len(u))
    rss = max(1e-12, float(np.sum(np.asarray(u, dtype=float) ** 2)))
    ll = -0.5 * n * (1.0 + math.log(2.0 * math.pi) + math.log(rss / n))
    aic = -2.0 * ll + 2.0 * k_params
    return safe_float(ll, 0.0, 2), safe_float(aic, 0.0, 2)


def _box_stats(vals: np.ndarray, group_name: str) -> dict[str, Any]:
    arr = np.asarray(vals, dtype=float)
    q1, med, q3 = np.quantile(arr, [0.25, 0.50, 0.75])
    return {
        "group": str(group_name),
        "n": int(len(arr)),
        "min": safe_float(np.min(arr), 0.0, 3),
        "q1": safe_float(q1, 0.0, 3),
        "median": safe_float(med, 0.0, 3),
        "q3": safe_float(q3, 0.0, 3),
        "max": safe_float(np.max(arr), 0.0, 3),
        "mean": safe_float(np.mean(arr), 0.0, 3),
    }


def _pair_to_stat_p(val: Any) -> tuple[float, float]:
    if isinstance(val, dict):
        keys = [k for k in val.keys() if "p" not in str(k).lower()]
        stat = val.get(keys[0], 0.0) if keys else 0.0
        pv = val.get("pvalue", val.get("p_val", 1.0))
        return safe_float(stat, 0.0, 4), safe_float(pv, 1.0, 4)
    if isinstance(val, (list, tuple)) and len(val) >= 2:
        return safe_float(val[0], 0.0, 4), safe_float(val[1], 1.0, 4)
    return 0.0, 1.0


def _anselin_decision(lm_lag_p: float, lm_err_p: float, rlm_lag_p: float, rlm_err_p: float) -> dict[str, str]:
    if lm_lag_p >= 0.05 and lm_err_p >= 0.05:
        return {
            "branch": "OLS_OK",
            "recommended": "OLS (sin dependencia espacial residual)",
            "explanation": "Ni LM-Lag ni LM-Error rechazan H₀ (p ≥ 0,05); OLS clásico es suficiente.",
        }
    if lm_lag_p < 0.05 and lm_err_p >= 0.05:
        return {
            "branch": "LM_LAG",
            "recommended": "SAR / Modelo de Rezago Espacial (ML_Lag)",
            "explanation": "Solo LM-Lag es significativo (p < 0,05): la dependencia actúa directamente vía ρ·Wy.",
        }
    if lm_err_p < 0.05 and lm_lag_p >= 0.05:
        return {
            "branch": "LM_ERR",
            "recommended": "SEM / Modelo de Error Espacial (ML_Error)",
            "explanation": "Solo LM-Error es significativo (p < 0,05): la autocorrelación reside en perturbaciones latentes λ·Wu.",
        }
    if rlm_lag_p < rlm_err_p and rlm_err_p >= 0.05:
        return {
            "branch": "RLM_LAG",
            "recommended": "SAR o SDM (RLM-Lag significativo tras controlar por error)",
            "explanation": "Ambos LM clásicos rechazan H₀, pero RLM-Lag domina claramente al controlar por error espacial.",
        }
    if rlm_err_p < rlm_lag_p and rlm_lag_p >= 0.05:
        return {
            "branch": "RLM_ERR",
            "recommended": "SEM o SDEM (RLM-Error significativo tras controlar por rezago)",
            "explanation": "Ambos LM clásicos rechazan H₀, pero RLM-Error domina al controlar por rezago de y.",
        }
    return {
        "branch": "BOTH_RLM",
        "recommended": "SDM / SAC (dependencia dual en rezago y error)",
        "explanation": "Tanto RLM-Lag como RLM-Error permanecen significativos; se recomienda evaluar SDM y SAC en el Cap. 17.",
    }


def _compute_cap14_ols(cell_df: pd.DataFrame, y: np.ndarray, X_raw: np.ndarray, w_queen: Any, n_params_names: list[str]) -> dict[str, Any]:
    w_queen.transform = "r"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ols = spreg.OLS(y.reshape(-1, 1), X_raw, w=w_queen, spat_diag=True, moran=True, white_test=True, name_x=n_params_names)
        lisa_res = esda.Moran_Local(np.asarray(ols.u, dtype=float).ravel(), w_queen, permutations=499, seed=SEED)

    betas = np.asarray(ols.betas, dtype=float).ravel()
    ses = np.asarray(ols.std_err, dtype=float).ravel()
    tstats = ols.t_stat
    u = np.asarray(ols.u, dtype=float).ravel()
    pred = np.asarray(ols.predy, dtype=float).ravel()
    n = len(y)
    k = len(betas)
    rss = float(np.sum(u ** 2))
    ll_ols, aic = _gauss_ll_aic(u, k)
    bic = safe_float(-2.0 * ll_ols + k * math.log(n), 0.0, 2)

    X_with_const = sm.add_constant(X_raw, has_constant="add")
    cond_number = safe_float(float(np.linalg.cond(X_with_const)), 1.0, 2)
    vif_vals = []
    for j in range(1, X_with_const.shape[1]):
        try:
            vif_vals.append(safe_float(variance_inflation_factor(X_with_const, j), 1.0, 2))
        except Exception:
            vif_vals.append(1.0)

    coef_rows = []
    all_names = ["const"] + n_params_names
    for idx, nm in enumerate(all_names):
        ts, pv = tstats[idx]
        coef_rows.append(
            {
                "name": nm,
                "label": COVAR_LABELS.get(nm, nm),
                "beta": safe_float(betas[idx], 0.0, 4),
                "se": safe_float(ses[idx], 0.0, 4),
                "t_stat": safe_float(ts, 0.0, 3),
                "p_val": safe_float(pv, 1.0, 4),
                "vif": None if idx == 0 else vif_vals[idx - 1],
            }
        )

    jb_s, jb_p = _pair_to_stat_p(getattr(ols, "jarque_bera", (0.0, 1.0)))
    bp_s, bp_p = _pair_to_stat_p(getattr(ols, "breusch_pagan", (0.0, 1.0)))
    kb_s, kb_p = _pair_to_stat_p(getattr(ols, "koenker_bassett", (0.0, 1.0)))
    wh_s, wh_p = _pair_to_stat_p(getattr(ols, "white", (0.0, 1.0)))
    mi_raw = getattr(ols, "moran_res", (0.0, 0.0, 1.0))

    lm_lag_s, lm_lag_p = _pair_to_stat_p(getattr(ols, "lm_lag", (0.0, 1.0)))
    lm_err_s, lm_err_p = _pair_to_stat_p(getattr(ols, "lm_error", (0.0, 1.0)))
    rlm_lag_s, rlm_lag_p = _pair_to_stat_p(getattr(ols, "rlm_lag", (0.0, 1.0)))
    rlm_err_s, rlm_err_p = _pair_to_stat_p(getattr(ols, "rlm_error", (0.0, 1.0)))
    sarma_s, sarma_p = _pair_to_stat_p(getattr(ols, "lm_sarma", (0.0, 1.0)))
    f_s, f_p = _pair_to_stat_p(getattr(ols, "f_stat", (0.0, 1.0)))

    u_std = (u - np.mean(u)) / (np.std(u) or 1.0)
    wu_std = row_std_lag(w_queen, u_std)

    # Residual LISA categories (09_SpatialRegression)
    q_names = {1: "HH", 2: "LH", 3: "LL", 4: "HL"}
    p_lisa = np.asarray(lisa_res.p_sim, dtype=float)
    q_lisa = np.asarray(lisa_res.q, dtype=int)
    resid_lisa_cats = [q_names.get(int(q_lisa[i]), "NS") if p_lisa[i] < 0.05 else "NS" for i in range(n)]
    resid_lisa = {
        "cat_raw": resid_lisa_cats,
        "local_i": [safe_float(v, 0.0, 3) for v in np.asarray(lisa_res.Is, dtype=float).tolist()],
        "counts_raw": {lbl: resid_lisa_cats.count(lbl) for lbl in ["HH", "LL", "HL", "LH", "NS"]},
    }

    # Residual boxplots by macroregion & by department sorted by median (09_SpatialRegression)
    macros = cell_df["macroregion"].to_numpy()
    depts = cell_df["department"].to_numpy()
    resid_box_macro = sorted(
        [_box_stats(u[macros == m], str(m)) for m in np.unique(macros) if np.sum(macros == m) >= 3],
        key=lambda r: r["median"],
    )
    resid_box_dept = sorted(
        [_box_stats(u[depts == d], str(d)) for d in np.unique(depts) if np.sum(depts == d) >= 3],
        key=lambda r: r["median"],
    )

    # Comparative Y histogram across Pacific-Maritime vs Andean zones (09_SpatialRegression)
    is_coastal_zone = np.isin(macros, ["Sector Marítimo", "Pacífico–Chocó"])
    is_andean_zone = np.isin(macros, ["Andes Occidentales", "Andes Orientales"])
    h_edges = np.linspace(float(np.min(y)), max(float(np.max(y)), float(np.min(y)) + 1e-3), 13)
    c_cnt, _ = np.histogram(y[is_coastal_zone], bins=h_edges)
    a_cnt, _ = np.histogram(y[is_andean_zone], bins=h_edges)
    bw_h = max(float(h_edges[1] - h_edges[0]), 1e-6)
    c_tot = max(int(np.sum(is_coastal_zone)), 1) * bw_h
    a_tot = max(int(np.sum(is_andean_zone)), 1) * bw_h
    zone_histograms = [
        {
            "x0": safe_float(h_edges[i], 0.0, 3),
            "x1": safe_float(h_edges[i + 1], 0.0, 3),
            "coastal_density": safe_float(c_cnt[i] / c_tot, 0.0, 4),
            "andean_density": safe_float(a_cnt[i] / a_tot, 0.0, 4),
        }
        for i in range(len(c_cnt))
    ]

    decision = _anselin_decision(lm_lag_p, lm_err_p, rlm_lag_p, rlm_err_p)

    return {
        "fit": {
            "n": n,
            "r2": safe_float(ols.r2, 0.0, 4),
            "r2_adj": safe_float(ols.ar2, 0.0, 4),
            "aic": aic,
            "bic": bic,
            "logll": ll_ols,
            "f_stat": f_s,
            "f_pval": f_p,
            "rmse": safe_float(math.sqrt(rss / n), 0.0, 4),
            "cond_number": cond_number,
        },
        "coefficients": coef_rows,
        "diagnostics": {
            "jarque_bera": {"stat": jb_s, "p_val": jb_p},
            "breusch_pagan": {"stat": bp_s, "p_val": bp_p},
            "koenker_bassett": {"stat": kb_s, "p_val": kb_p},
            "white": {"stat": wh_s, "p_val": wh_p},
            "moran_resid": {
                "I": safe_float(mi_raw[0], 0.0, 4),
                "z": safe_float(mi_raw[1], 0.0, 3),
                "p_val": safe_float(mi_raw[2], 1.0, 4),
            },
            "lm_tests": [
                {"key": "lm_lag", "label": "LM-Lag (dependencia en Wy)", "stat": lm_lag_s, "p_val": lm_lag_p, "significant": lm_lag_p < 0.05},
                {"key": "lm_error", "label": "LM-Error (dependencia en Wu)", "stat": lm_err_s, "p_val": lm_err_p, "significant": lm_err_p < 0.05},
                {"key": "rlm_lag", "label": "Robust LM-Lag", "stat": rlm_lag_s, "p_val": rlm_lag_p, "significant": rlm_lag_p < 0.05},
                {"key": "rlm_error", "label": "Robust LM-Error", "stat": rlm_err_s, "p_val": rlm_err_p, "significant": rlm_err_p < 0.05},
                {"key": "lm_sarma", "label": "LM-SARMA (combinado)", "stat": sarma_s, "p_val": sarma_p, "significant": sarma_p < 0.05},
            ],
            "decision": decision,
            "resid_lisa": resid_lisa,
            "resid_boxplots_by_macro": resid_box_macro,
            "resid_boxplots_by_dept": resid_box_dept,
            "zone_histograms": zone_histograms,
        },
        "cell_maps": {
            "obs": [safe_float(v, 0.0, 3) for v in y.tolist()],
            "pred": [safe_float(v, 0.0, 3) for v in pred.tolist()],
            "resid": [safe_float(v, 0.0, 3) for v in u.tolist()],
            "u_std": [safe_float(v, 0.0, 3) for v in u_std.tolist()],
            "wu_std": [safe_float(v, 0.0, 3) for v in wu_std.tolist()],
        },
    }


def _compute_cap15_regimes_multilevel(cell_df: pd.DataFrame, y: np.ndarray, X_raw: np.ndarray, w_queen: Any, ols_fit: dict[str, Any]) -> dict[str, Any]:
    macros = cell_df["macroregion"].tolist()
    macro_names = ["Andes Occidentales", "Andes Orientales", "Caribe–Bajo Magdalena", "Pacífico–Chocó", "Sector Marítimo"]
    x_dist = cell_df["dist_coast_km"].to_numpy(float)

    # 1. Simpson's Paradox demonstration (response vs dist_coast_km globally vs per macroregion)
    g_lr = linregress(x_dist, y)
    simpson_lines = [
        {
            "group": "Global (todas las celdas)",
            "n": len(y),
            "slope": safe_float(g_lr.slope, 0.0, 5),
            "intercept": safe_float(g_lr.intercept, 0.0, 4),
            "r2": safe_float(g_lr.rvalue ** 2, 0.0, 4),
            "p_val": safe_float(g_lr.pvalue, 1.0, 4),
            "x_min": safe_float(np.min(x_dist), 0.0, 1),
            "x_max": safe_float(np.max(x_dist), 0.0, 1),
        }
    ]
    simpson_samples = []
    # Decimate scatter samples to ~320 evenly for compact SVG rendering while keeping regression lines exact
    step = max(1, len(y) // 320)
    for idx in range(0, len(y), step):
        simpson_samples.append(
            {
                "x": safe_float(x_dist[idx], 0.0, 1),
                "y": safe_float(y[idx], 0.0, 3),
                "group": macros[idx],
            }
        )
    for m in macro_names:
        mask = np.array([g == m for g in macros])
        if np.sum(mask) >= 5 and np.std(x_dist[mask]) > 1e-6:
            lr = linregress(x_dist[mask], y[mask])
            simpson_lines.append(
                {
                    "group": m,
                    "n": int(np.sum(mask)),
                    "slope": safe_float(lr.slope, 0.0, 5),
                    "intercept": safe_float(lr.intercept, 0.0, 4),
                    "r2": safe_float(lr.rvalue ** 2, 0.0, 4),
                    "p_val": safe_float(lr.pvalue, 1.0, 4),
                    "x_min": safe_float(np.min(x_dist[mask]), 0.0, 1),
                    "x_max": safe_float(np.max(x_dist[mask]), 0.0, 1),
                }
            )

    # 2. Fixed Effects OLS (macroregion intercepts) on consistent ML AIC scale
    dummies = pd.get_dummies(cell_df["macroregion"], drop_first=True, dtype=float)
    X_fe = np.column_stack([X_raw, dummies.to_numpy(float)])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fe_ols = spreg.OLS(y.reshape(-1, 1), X_fe, w=w_queen, spat_diag=False, moran=True)
    fe_u = np.asarray(fe_ols.u, dtype=float).ravel()
    n = len(y)
    k_fe = len(fe_ols.betas)
    fe_ll, fe_aic = _gauss_ll_aic(fe_u, k_fe)
    fe_mi = esda.Moran(fe_u, w_queen, permutations=199)

    # 3. Spatial Regimes OLS_Regimes (Chow test) on consistent ML AIC scale
    reg_idx = [0, 1, 2, 4, 5]
    reg_cov_names = [COVAR_KEYS[i] for i in reg_idx]
    X_reg = X_raw[:, reg_idx]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ols_reg = spreg.OLS_Regimes(
            y.reshape(-1, 1),
            X_reg,
            macros,
            w=w_queen,
            cols2regi="all",
            regime_err_sep=False,
            moran=True,
            name_x=reg_cov_names,
        )
    reg_u = np.asarray(ols_reg.u, dtype=float).ravel()
    k_reg = len(ols_reg.betas)
    reg_ll, reg_aic = _gauss_ll_aic(reg_u, k_reg)
    reg_mi = esda.Moran(reg_u, w_queen, permutations=199)
    chow_g = getattr(ols_reg, "chow", None)
    chow_global_s, chow_global_p = _pair_to_stat_p(chow_g.joint if chow_g is not None else (0.0, 1.0))

    chow_vars = []
    if chow_g is not None and hasattr(chow_g, "regi"):
        # regi has order: for each variable in ['const'] + reg_cov_names
        vlist = ["const"] + reg_cov_names
        regi_arr = np.asarray(chow_g.regi, dtype=float)
        for vi, vname in enumerate(vlist):
            if vi < len(regi_arr):
                chow_vars.append(
                    {
                        "name": vname,
                        "label": COVAR_LABELS.get(vname, vname),
                        "stat": safe_float(regi_arr[vi, 0], 0.0, 3),
                        "p_val": safe_float(regi_arr[vi, 1], 1.0, 4),
                        "heterogeneous": bool(regi_arr[vi, 1] < 0.05),
                    }
                )

    # Fit simple OLS inside each macroregion for clear clean regime table
    regime_summary_rows = []
    for m in macro_names:
        mask = np.array([g == m for g in macros])
        if np.sum(mask) < 10:
            continue
        ym = y[mask]
        Xm = sm.add_constant(X_reg[mask], has_constant="add")
        res_m = sm.OLS(ym, Xm).fit()
        regime_summary_rows.append(
            {
                "macroregion": m,
                "n_cells": int(np.sum(mask)),
                "mean_y": safe_float(np.mean(ym), 0.0, 3),
                "r2": safe_float(res_m.rsquared, 0.0, 4),
                "beta_const": safe_float(res_m.params[0], 0.0, 3),
                "beta_dist_coast": safe_float(res_m.params[3], 0.0, 3),
                "beta_duration": safe_float(res_m.params[4], 0.0, 3),
                "beta_area_tb": safe_float(res_m.params[5], 0.0, 3),
            }
        )

    # 4. Multilevel / Hierarchical MixedLM grouped by real GADM department (24 clusters)
    groups = cell_df["department"].to_numpy()
    X_mlm = sm.add_constant(X_raw, has_constant="add")

    def _fit_mixed(exog: np.ndarray, re_formula: str | None = None):
        ex_re = (
            np.column_stack([np.ones(len(y)), cell_df["dist_coast_std"].to_numpy(float)])
            if re_formula is not None
            else None
        )
        candidates = []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for meth in ("powell", "nm", "bfgs", "lbfgs"):
                try:
                    mod = MixedLM(y, exog, groups=groups, exog_re=ex_re)
                    res = mod.fit(reml=False, method=meth)
                    llf_val = float(getattr(res, "llf", float("nan")))
                    if math.isfinite(llf_val):
                        candidates.append((llf_val, res))
                except Exception:
                    continue
        if candidates:
            # Prefer highest finite log-likelihood (preserve powell/nm order on exact ties)
            best_llf = max(c[0] for c in candidates)
            for llf_val, res in candidates:
                if abs(llf_val - best_llf) < 1e-6:
                    return res
            return max(candidates, key=lambda c: c[0])[1]
        return MixedLM(y, exog, groups=groups).fit(reml=False, method="powell")

    m_null = _fit_mixed(np.ones((n, 1)))
    m_ri = _fit_mixed(X_mlm)
    m_rs = _fit_mixed(X_mlm, re_formula="dist_coast_std")

    tau0_null = max(0.0, float(np.asarray(m_null.cov_re)[0, 0]))
    sig2_null = max(1e-8, float(m_null.scale))
    icc_null = tau0_null / (tau0_null + sig2_null)

    tau0_ri = max(0.0, float(np.asarray(m_ri.cov_re)[0, 0]))
    sig2_ri = max(1e-8, float(m_ri.scale))
    icc_ri = tau0_ri / (tau0_ri + sig2_ri)

    cov_rs = np.asarray(m_rs.cov_re)
    tau0_rs = max(0.0, float(cov_rs[0, 0]))
    tau1_rs = max(0.0, float(cov_rs[1, 1])) if cov_rs.shape[0] > 1 else 0.0
    sig2_rs = max(1e-8, float(m_rs.scale))
    icc_rs = tau0_rs / (tau0_rs + sig2_rs)

    lrt_ri_vs_ols = safe_float(max(0.0, 2.0 * (float(m_ri.llf) - float(ols_fit["logll"]))), 0.0, 2)
    lrt_ri_p = safe_float(float(chi2_dist.sf(lrt_ri_vs_ols, df=1)), 1.0, 4)

    # Department random intercepts (caterpillar plot & department map)
    re_rows = []
    macro_map = cell_df.groupby("department")["macroregion"].first().to_dict()
    dept_id_map = cell_df.groupby("department")["dept_id"].first().to_dict()
    cnt_map = cell_df.groupby("department").size().to_dict()
    try:
        re_dict = m_ri.random_effects
    except Exception:
        try:
            re_dict = m_null.random_effects
        except Exception:
            re_dict = {}
    if not re_dict:
        ri_res_raw = y - (X_mlm @ np.asarray(m_ri.fe_params, dtype=float))
        for dept in sorted(macro_map.keys()):
            mask_d = (groups == dept)
            re_dict[dept] = np.array([float(np.mean(ri_res_raw[mask_d])) if np.any(mask_d) else 0.0])

    for dept, ser in re_dict.items():
        u_j = float(np.asarray(ser).ravel()[0])
        n_j = int(cnt_map.get(dept, 0))
        post_se = math.sqrt(1.0 / (max(1, n_j) / max(sig2_ri, 1e-6) + 1.0 / max(tau0_ri, 1e-6)))
        re_rows.append(
            {
                "dept_id": str(dept_id_map.get(dept, "")),
                "department": str(dept),
                "macroregion": str(macro_map.get(dept, "")),
                "n_cells": n_j,
                "random_intercept": safe_float(u_j, 0.0, 4),
                "se": safe_float(post_se, 0.02, 4),
            }
        )
    re_rows.sort(key=lambda r: r["random_intercept"], reverse=True)

    # Moran's I on residuals of ALL 3 MixedLM tiers (null, random intercept, random intercept+slope)
    try:
        null_resid = y - np.asarray(m_null.fittedvalues, dtype=float)
    except Exception:
        null_resid = y - float(np.asarray(m_null.fe_params, dtype=float)[0])
    try:
        ri_resid = y - np.asarray(m_ri.fittedvalues, dtype=float)
    except Exception:
        ri_resid = y - (X_mlm @ np.asarray(m_ri.fe_params, dtype=float))
    try:
        rs_resid = y - np.asarray(m_rs.fittedvalues, dtype=float)
    except Exception:
        rs_resid = y - (X_mlm @ np.asarray(m_rs.fe_params, dtype=float))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mi_null = esda.Moran(null_resid, w_queen, permutations=199)
        mi_ri = esda.Moran(ri_resid, w_queen, permutations=199)
        mi_rs = esda.Moran(rs_resid, w_queen, permutations=199)

    # Visual 4-architecture lines on (dist_coast_km, y) across 5 macroregions (#/17/08-14)
    x_min_d = float(np.min(x_dist))
    x_max_d = float(np.max(x_dist))
    X_d1 = sm.add_constant(x_dist, has_constant="add")
    ols_d1 = sm.OLS(y, X_d1).fit()
    d_m_macro = pd.get_dummies(cell_df["macroregion"], drop_first=True, dtype=float)
    X_d_fe = sm.add_constant(np.column_stack([x_dist, d_m_macro.to_numpy(float)]), has_constant="add")
    ols_d_fe = sm.OLS(y, X_d_fe).fit()
    slope_common = float(ols_d_fe.params[1])
    slope_global = float(ols_d1.params[1])
    int_global = float(ols_d1.params[0])

    arch_fixed_int = []
    arch_rand_slope = []
    arch_rand_both = []
    for m in macro_names:
        mask = np.array([g == m for g in macros])
        if np.sum(mask) < 5:
            continue
        xm_min = float(np.min(x_dist[mask]))
        xm_max = float(np.max(x_dist[mask]))
        # Random intercept / fixed slope line
        int_m_fixed = float(np.mean(y[mask] - slope_common * x_dist[mask]))
        arch_fixed_int.append({"group": m, "x1": safe_float(xm_min, 0.0, 1), "x2": safe_float(xm_max, 0.0, 1), "y1": safe_float(int_m_fixed + slope_common * xm_min, 0.0, 3), "y2": safe_float(int_m_fixed + slope_common * xm_max, 0.0, 3)})
        # Random slope around global mean at x_mean
        x_m = x_dist[mask] - float(np.mean(x_dist))
        slope_only_m = float(np.sum(x_m * (y[mask] - int_global - slope_global * float(np.mean(x_dist)))) / max(np.sum(x_m ** 2), 1e-6))
        int_shared = float(np.mean(y) - slope_global * float(np.mean(x_dist)))
        arch_rand_slope.append({"group": m, "x1": safe_float(xm_min, 0.0, 1), "x2": safe_float(xm_max, 0.0, 1), "y1": safe_float(int_shared + slope_only_m * xm_min, 0.0, 3), "y2": safe_float(int_shared + slope_only_m * xm_max, 0.0, 3)})
        # Random intercept + slope (unconstrained OLS per regime)
        lr_m = linregress(x_dist[mask], y[mask])
        arch_rand_both.append({"group": m, "x1": safe_float(xm_min, 0.0, 1), "x2": safe_float(xm_max, 0.0, 1), "y1": safe_float(lr_m.intercept + lr_m.slope * xm_min, 0.0, 3), "y2": safe_float(lr_m.intercept + lr_m.slope * xm_max, 0.0, 3)})

    arch_demo = {
        "x_min": safe_float(x_min_d, 0.0, 1),
        "x_max": safe_float(x_max_d, 0.0, 1),
        "y_min": safe_float(float(np.min(y)), 0.0, 3),
        "y_max": safe_float(float(np.max(y)), 0.0, 3),
        "global_line": {"x1": safe_float(x_min_d, 0.0, 1), "x2": safe_float(x_max_d, 0.0, 1), "y1": safe_float(int_global + slope_global * x_min_d, 0.0, 3), "y2": safe_float(int_global + slope_global * x_max_d, 0.0, 3)},
        "fixed_intercept": arch_fixed_int,
        "random_slope": arch_rand_slope,
        "random_both": arch_rand_both,
    }

    model_ladder = [
        {
            "model": "OLS global",
            "r2_or_icc": ols_fit["r2"],
            "aic": ols_fit["aic"],
            "logll": ols_fit["logll"],
            "moran_resid": ols_fit.get("moran_resid_i", 0.0),
        },
        {
            "model": "Efectos Fijos (dummies región)",
            "r2_or_icc": safe_float(fe_ols.r2, 0.0, 4),
            "aic": fe_aic,
            "logll": fe_ll,
            "moran_resid": safe_float(fe_mi.I, 0.0, 4),
        },
        {
            "model": "Regímenes Espaciales (Chow)",
            "r2_or_icc": safe_float(ols_reg.r2, 0.0, 4),
            "aic": reg_aic,
            "logll": reg_ll,
            "moran_resid": safe_float(reg_mi.I, 0.0, 4),
        },
        {
            "model": "Multinivel Nulo (solo intercepto aleatorio)",
            "r2_or_icc": safe_float(icc_null, 0.0, 4),
            "aic": safe_float(m_null.aic, 0.0, 2),
            "logll": safe_float(m_null.llf, 0.0, 2),
            "moran_resid": safe_float(mi_null.I, 0.0, 4),
        },
        {
            "model": "Multinivel Random Intercept",
            "r2_or_icc": safe_float(icc_ri, 0.0, 4),
            "aic": safe_float(m_ri.aic, 0.0, 2),
            "logll": safe_float(m_ri.llf, 0.0, 2),
            "moran_resid": safe_float(mi_ri.I, 0.0, 4),
        },
        {
            "model": "Multinivel Random Intercept + Slope",
            "r2_or_icc": safe_float(icc_rs, 0.0, 4),
            "aic": safe_float(m_rs.aic, 0.0, 2),
            "logll": safe_float(m_rs.llf, 0.0, 2),
            "moran_resid": safe_float(mi_rs.I, 0.0, 4),
        },
    ]

    return {
        "simpson": {"lines": simpson_lines, "samples": simpson_samples},
        "chow": {
            "global_stat": chow_global_s,
            "global_p": chow_global_p,
            "by_var": chow_vars,
            "regimes": regime_summary_rows,
        },
        "multilevel": {
            "icc_null": safe_float(icc_null, 0.0, 4),
            "tau0_null": safe_float(tau0_null, 0.0, 4),
            "sig2_null": safe_float(sig2_null, 0.0, 4),
            "icc_cond": safe_float(icc_ri, 0.0, 4),
            "tau0_cond": safe_float(tau0_ri, 0.0, 4),
            "sig2_cond": safe_float(sig2_ri, 0.0, 4),
            "tau1_slope": safe_float(tau1_rs, 0.0, 4),
            "lrt_vs_ols": lrt_ri_vs_ols,
            "lrt_p": lrt_ri_p,
            "random_intercepts": re_rows,
            "arch_demo": arch_demo,
        },
        "ladder": model_ladder,
        "fe_moran_resid": safe_float(fe_mi.I, 0.0, 4),
        "reg_moran_resid": safe_float(reg_mi.I, 0.0, 4),
    }


def _compute_cap16_gwr_mgwr(cell_df: pd.DataFrame, y: np.ndarray, coords: np.ndarray, w_queen: Any) -> dict[str, Any]:
    gwr_cov_keys = ["dist_coast_std", "mean_duration_std", "log_area_tb_std"]
    gwr_cov_labels = [
        "Intercepto local β₀(u, v)",
        "Distancia a la costa (std)",
        "Duración convectiva media (std)",
        "Log área nubosa media (std)",
    ]
    X_gwr = cell_df[gwr_cov_keys].to_numpy(float)
    y_col = y.reshape(-1, 1)
    n = len(y)

    # OLS benchmark on exact same 3 predictors for clean comparison
    X_bench = sm.add_constant(X_gwr, has_constant="add")
    ols_b = sm.OLS(y, X_bench).fit()
    rss_ols = float(np.sum(ols_b.resid ** 2))
    k_b = X_bench.shape[1]
    aicc_ols = -2.0 * float(ols_b.llf) + 2.0 * k_b + (2.0 * k_b * (k_b + 1)) / max(1, n - k_b - 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mi_ols = esda.Moran(ols_b.resid, w_queen, permutations=199)

    # Kernel sensitivity in GWR
    specs_gwr = [
        ("adapt_bisq", "Adaptativo · Bisquare (k vecinos)", "bisquare", False),
        ("adapt_gauss", "Adaptativo · Gaussiano (k vecinos)", "gaussian", False),
        ("fixed_bisq", "Fijo · Bisquare (km)", "bisquare", True),
        ("fixed_gauss", "Fijo · Gaussiano (km)", "gaussian", True),
    ]
    kernel_table = []
    primary_gwr = None
    bw_curve = []

    for skey, slabel, kern, is_fixed in specs_gwr:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                sel = Sel_BW(coords, y_col, X_gwr, kernel=kern, fixed=is_fixed)
                bw_opt = sel.search(
                    criterion="AICc",
                    bw_min=35 if not is_fixed else 100.0,
                    bw_max=700 if not is_fixed else 500.0,
                    tol=1.0 if not is_fixed else 5.0,
                    max_iter=20,
                )
                mod = GWR(coords, y_col, X_gwr, bw=bw_opt, kernel=kern, fixed=is_fixed).fit()
                mi_g = esda.Moran(mod.resid_response.ravel(), w_queen, permutations=99)
            row = {
                "key": skey,
                "label": slabel,
                "bw": safe_float(bw_opt, 0.0, 1),
                "bw_unit": "km" if is_fixed else "vecinos k",
                "enp": safe_float(mod.ENP, 0.0, 2),
                "aicc": safe_float(mod.aicc, 0.0, 2),
                "r2": safe_float(mod.R2, 0.0, 4),
                "r2_adj": safe_float(mod.adj_R2, 0.0, 4),
                "rss": safe_float(mod.RSS, 0.0, 2),
                "moran_resid_i": safe_float(mi_g.I, 0.0, 4),
                "moran_resid_p": safe_float(mi_g.p_sim, 1.0, 4),
            }
            kernel_table.append(row)
            if skey == "adapt_bisq":
                primary_gwr = (mod, bw_opt, mi_g)
                # Sample bandwidth curve around k in [40..560]
                for kc in [40, 80, 140, 220, 360, 560]:
                    try:
                        m_k = GWR(coords, y_col, X_gwr, bw=kc, kernel="bisquare", fixed=False).fit()
                        bw_curve.append({"bw": int(kc), "aicc": safe_float(m_k.aicc, 0.0, 2), "r2_adj": safe_float(m_k.adj_R2, 0.0, 4)})
                    except Exception:
                        pass
        except Exception:
            continue

    mod_gwr, bw_gwr, mi_gwr = primary_gwr

    # Adjusted critical t-value (Da Silva & Fotheringham / mgwr critical_tval)
    try:
        t_crit = float(mod_gwr.critical_tval(alpha=0.05)[0])
    except Exception:
        t_crit = 1.96

    params_mat = np.asarray(mod_gwr.params, dtype=float)  # (n, 4)
    tvals_mat = np.asarray(mod_gwr.tvalues, dtype=float)  # (n, 4)
    try:
        gwr_filt_t = np.asarray(mod_gwr.filter_tvals(), dtype=float)
    except Exception:
        gwr_filt_t = np.where(np.abs(tvals_mat) >= t_crit, tvals_mat, 0.0)

    gwr_summary = []
    local_betas = {}
    local_tvals = {}
    gwr_t_sig = {}
    coef_keys = ["const"] + gwr_cov_keys
    for j, ckey in enumerate(coef_keys):
        b_arr = params_mat[:, j]
        t_arr = tvals_mat[:, j]
        sig_mask = gwr_filt_t[:, j] != 0
        gwr_summary.append(
            {
                "key": ckey,
                "label": gwr_cov_labels[j],
                "ols_beta": safe_float(ols_b.params[j], 0.0, 4),
                "min": safe_float(np.min(b_arr), 0.0, 4),
                "q25": safe_float(np.quantile(b_arr, 0.25), 0.0, 4),
                "median": safe_float(np.median(b_arr), 0.0, 4),
                "q75": safe_float(np.quantile(b_arr, 0.75), 0.0, 4),
                "max": safe_float(np.max(b_arr), 0.0, 4),
                "pct_sig": safe_float(100.0 * float(np.mean(sig_mask)), 0.0, 1),
                "pct_pos": safe_float(100.0 * float(np.mean(b_arr > 0)), 0.0, 1),
            }
        )
        local_betas[ckey] = [safe_float(v, 0.0, 4) for v in b_arr.tolist()]
        local_tvals[ckey] = [safe_float(v, 0.0, 3) for v in t_arr.tolist()]
        gwr_t_sig[ckey] = [1 if bool(v) else 0 for v in sig_mask.tolist()]

    # Local multicollinearity condition number (#/18 diagnostic)
    try:
        lc_tuple = mod_gwr.local_collinearity()
        local_cn = np.asarray(lc_tuple[2], dtype=float).ravel()
    except Exception:
        local_cn = np.ones(n, dtype=float)

    # Fit Multiscale GWR (MGWR) on standardized y and X for numerical stability, rescale params back
    y_mean = float(np.mean(y))
    y_sd = float(np.std(y)) or 1.0
    y_z = ((y - y_mean) / y_sd).reshape(-1, 1)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            msel = Sel_BW(coords, y_z, X_gwr, multi=True, kernel="bisquare", fixed=False)
            mbws = msel.search(
                init_multi=bw_gwr,
                multi_bw_min=[45],
                multi_bw_max=[740],
                tol=2.0,
                tol_multi=5e-2,
                max_iter_multi=4,
                bws_same_times=2,
            )
            mmod = MGWR(coords, y_z, X_gwr, selector=msel, kernel="bisquare", fixed=False).fit()
        mgwr_bws = [safe_float(b, 0.0, 1) for b in np.asarray(mbws, dtype=float).tolist()]
        mgwr_enp = safe_float(mmod.ENP, 0.0, 2)
        mgwr_r2 = safe_float(mmod.R2, 0.0, 4)
        mgwr_r2_adj = safe_float(mmod.adj_R2, 0.0, 4)
        mgwr_pred_orig = y_mean + y_sd * np.asarray(mmod.predy, dtype=float).ravel()
        mgwr_resid_orig = y - mgwr_pred_orig
        rss_mgwr = float(np.sum(mgwr_resid_orig ** 2))
        sigma2_mg = rss_mgwr / max(1.0, n - float(mmod.ENP))
        ll_mg = -0.5 * n * (math.log(2 * math.pi * max(rss_mgwr / n, 1e-12)) + 1.0)
        aicc_mgwr = -2.0 * ll_mg + 2.0 * float(mmod.ENP) + (2.0 * float(mmod.ENP) * (float(mmod.ENP) + 1.0)) / max(1.0, n - float(mmod.ENP) - 1.0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mi_mgwr = esda.Moran(mgwr_resid_orig, w_queen, permutations=199)
        mgwr_params_orig = np.asarray(mmod.params, dtype=float) * y_sd
        mgwr_params_orig[:, 0] = mgwr_params_orig[:, 0] + y_mean
        mgwr_local_betas = {
            ckey: [safe_float(v, 0.0, 4) for v in mgwr_params_orig[:, j].tolist()]
            for j, ckey in enumerate(coef_keys)
        }
        mgwr_t_raw = np.asarray(mmod.tvalues, dtype=float)
        try:
            mgwr_filt_t = np.asarray(mmod.filter_tvals(), dtype=float)
        except Exception:
            mgwr_filt_t = np.where(np.abs(mgwr_t_raw) >= 1.96, mgwr_t_raw, 0.0)
        mgwr_t_sig = {
            ckey: [1 if bool(v) else 0 for v in (mgwr_filt_t[:, j] != 0).tolist()]
            for j, ckey in enumerate(coef_keys)
        }
        mgwr_summary = []
        for j, ckey in enumerate(coef_keys):
            b_arr = mgwr_params_orig[:, j]
            enp_j = safe_float(mmod.ENP_j[j], 1.0, 2) if hasattr(mmod, "ENP_j") else 1.0
            mgwr_summary.append(
                {
                    "key": ckey,
                    "label": gwr_cov_labels[j],
                    "bw_opt": mgwr_bws[j] if j < len(mgwr_bws) else safe_float(bw_gwr, 0.0, 1),
                    "scale_regime": "Local (< 120 vec.)" if (mgwr_bws[j] < 120) else ("Regional (120–400)" if mgwr_bws[j] < 400 else "Global (> 400 vec.)"),
                    "enp_j": enp_j,
                    "median": safe_float(np.median(b_arr), 0.0, 4),
                    "iqr": safe_float(np.quantile(b_arr, 0.75) - np.quantile(b_arr, 0.25), 0.0, 4),
                    "pct_sig": safe_float(100.0 * float(np.mean(mgwr_filt_t[:, j] != 0)), 0.0, 1),
                }
            )
    except Exception:
        mgwr_bws = [safe_float(bw_gwr, 0.0, 1)] * 4
        mgwr_enp = safe_float(mod_gwr.ENP, 0.0, 2)
        mgwr_r2 = safe_float(mod_gwr.R2, 0.0, 4)
        mgwr_r2_adj = safe_float(mod_gwr.adj_R2, 0.0, 4)
        mgwr_pred_orig = np.asarray(mod_gwr.predy, dtype=float).ravel()
        mgwr_resid_orig = np.asarray(mod_gwr.resid_response, dtype=float).ravel()
        rss_mgwr = float(mod_gwr.RSS)
        aicc_mgwr = float(mod_gwr.aicc)
        mi_mgwr = mi_gwr
        mgwr_local_betas = local_betas
        mgwr_t_sig = gwr_t_sig
        mgwr_summary = []

    comparison = [
        {
            "model": "OLS global (mismos 3 predictores)",
            "bw": "775 (global)",
            "enp": float(k_b),
            "r2": safe_float(ols_b.rsquared, 0.0, 4),
            "r2_adj": safe_float(ols_b.rsquared_adj, 0.0, 4),
            "aicc": safe_float(aicc_ols, 0.0, 2),
            "rss": safe_float(rss_ols, 0.0, 2),
            "moran_resid_i": safe_float(mi_ols.I, 0.0, 4),
            "moran_resid_p": safe_float(mi_ols.p_sim, 1.0, 4),
        },
        {
            "model": "GWR adaptativo Bisquare",
            "bw": f"k = {int(round(bw_gwr))}",
            "enp": safe_float(mod_gwr.ENP, 0.0, 2),
            "r2": safe_float(mod_gwr.R2, 0.0, 4),
            "r2_adj": safe_float(mod_gwr.adj_R2, 0.0, 4),
            "aicc": safe_float(mod_gwr.aicc, 0.0, 2),
            "rss": safe_float(mod_gwr.RSS, 0.0, 2),
            "moran_resid_i": safe_float(mi_gwr.I, 0.0, 4),
            "moran_resid_p": safe_float(mi_gwr.p_sim, 1.0, 4),
        },
        {
            "model": "MGWR multiescala Bisquare",
            "bw": " / ".join(str(int(round(b))) for b in mgwr_bws),
            "enp": mgwr_enp,
            "r2": mgwr_r2,
            "r2_adj": mgwr_r2_adj,
            "aicc": safe_float(aicc_mgwr, 0.0, 2),
            "rss": safe_float(rss_mgwr, 0.0, 2),
            "moran_resid_i": safe_float(mi_mgwr.I, 0.0, 4),
            "moran_resid_p": safe_float(mi_mgwr.p_sim, 1.0, 4),
        },
    ]

    return {
        "comparison": comparison,
        "kernel_table": kernel_table,
        "bw_curve": bw_curve,
        "t_crit_95": safe_float(t_crit, 1.96, 3),
        "gwr_summary": gwr_summary,
        "mgwr_summary": mgwr_summary,
        "cell_maps": {
            "local_r2": [safe_float(v, 0.0, 4) for v in np.asarray(mod_gwr.localR2, dtype=float).ravel().tolist()],
            "local_cn": [safe_float(v, 1.0, 2) for v in local_cn.tolist()],
            "pred_gwr": [safe_float(v, 0.0, 3) for v in np.asarray(mod_gwr.predy, dtype=float).ravel().tolist()],
            "resid_gwr": [safe_float(v, 0.0, 3) for v in np.asarray(mod_gwr.resid_response, dtype=float).ravel().tolist()],
            "pred_mgwr": [safe_float(v, 0.0, 3) for v in mgwr_pred_orig.tolist()],
            "resid_mgwr": [safe_float(v, 0.0, 3) for v in mgwr_resid_orig.tolist()],
            "gwr_betas": local_betas,
            "gwr_tvals": local_tvals,
            "gwr_t_sig": gwr_t_sig,
            "mgwr_betas": mgwr_local_betas,
            "mgwr_t_sig": mgwr_t_sig,
        },
    }


_WORKER_BASE: dict[str, Any] | None = None
_WORKER_AGGS: dict[str, dict[str, Any]] | None = None


def _init_worker() -> None:
    global _WORKER_BASE, _WORKER_AGGS
    _WORKER_BASE = build_areal_base(cell_km=20)
    _WORKER_AGGS = load_or_build_mask_aggregations(_WORKER_BASE, force=False)


def _process_dataset(ds_id: str) -> tuple[str, dict[str, Any], dict[str, Any]]:
    base = _WORKER_BASE if _WORKER_BASE is not None else build_areal_base(cell_km=20)
    aggs = _WORKER_AGGS if _WORKER_AGGS is not None else load_or_build_mask_aggregations(base, force=False)
    w_queen, _ = base["grid_weights"]["suite"]["queen"]
    coords = base["grid_weights"]["coords"]

    t_ds = time.perf_counter()
    agg = aggs[ds_id]
    cell_df = agg["cell_df"]
    X_raw = cell_df[COVAR_KEYS].to_numpy(float)

    try:
        from joblib import parallel_config
        jl_ctx = parallel_config(backend="threading", n_jobs=1)
    except Exception:
        from contextlib import nullcontext
        jl_ctx = nullcontext()

    resp_map: dict[str, Any] = {}
    with jl_ctx:
        for rkey, rlabel, rcol in [
            ("log_cov", "Cobertura logarítmica de máscaras ln(C_i + 1)", "log_cov"),
            ("mean_max_pp", "Intensidad max_pp ponderada por área de máscara (mm/h)", "mean_max_pp"),
        ]:
            y = cell_df[rcol].to_numpy(float)
            c14 = _compute_cap14_ols(cell_df, y, X_raw, w_queen, COVAR_KEYS)
            ols_meta = {**c14["fit"], "moran_resid_i": c14["diagnostics"]["moran_resid"]["I"]}
            c15 = _compute_cap15_regimes_multilevel(cell_df, y, X_raw, w_queen, ols_meta)
            c16 = _compute_cap16_gwr_mgwr(cell_df, y, coords, w_queen)
            resp_map[rkey] = {
                "key": rkey,
                "label": rlabel,
                "cap14_ols": c14,
                "cap15_regimes_multilevel": c15,
                "cap16_gwr_mgwr": c16,
            }

    p_lr = resp_map["log_cov"]
    summary_row = {
        "dataset": ds_id,
        "ols_r2": p_lr["cap14_ols"]["fit"]["r2"],
        "moran_ols": p_lr["cap14_ols"]["diagnostics"]["moran_resid"]["I"],
        "anselin_branch": p_lr["cap14_ols"]["diagnostics"]["decision"]["branch"],
        "icc_null": p_lr["cap15_regimes_multilevel"]["multilevel"]["icc_null"],
        "chow_stat": p_lr["cap15_regimes_multilevel"]["chow"]["global_stat"],
        "gwr_r2_adj": p_lr["cap16_gwr_mgwr"]["comparison"][1]["r2_adj"],
        "mgwr_r2_adj": p_lr["cap16_gwr_mgwr"]["comparison"][2]["r2_adj"],
    }
    print(
        f"  [areal_heterogeneity] {ds_id}: OLS R2={p_lr['cap14_ols']['fit']['r2']:.3f}, "
        f"ICC={p_lr['cap15_regimes_multilevel']['multilevel']['icc_null']:.3f}, "
        f"GWR R2adj={p_lr['cap16_gwr_mgwr']['comparison'][1]['r2_adj']:.3f}, "
        f"MGWR R2adj={p_lr['cap16_gwr_mgwr']['comparison'][2]['r2_adj']:.3f} ({time.perf_counter()-t_ds:.2f}s)",
        flush=True,
    )
    return ds_id, summary_row, {"responses": resp_map}


def main() -> int:
    t0 = time.perf_counter()
    AREAL_DIR.mkdir(parents=True, exist_ok=True)
    out_path = AREAL_DIR / "areal_heterogeneity.json"

    if "--refresh-cap15" in sys.argv and out_path.exists():
        print("[areal_heterogeneity] Refreshing Cap. 15 multilevel/regimes in existing JSON...", flush=True)
        payload = json.loads(out_path.read_text(encoding="utf-8"))
        base = build_areal_base(cell_km=20)
        aggs = load_or_build_mask_aggregations(base, force=False)
        w_queen, _ = base["grid_weights"]["suite"]["queen"]

        for idx, ds_id in enumerate(DATASET_IDS):
            agg = aggs[ds_id]
            cell_df = agg["cell_df"]
            X_raw = cell_df[COVAR_KEYS].to_numpy(float)
            resp_map = payload["patterns"][ds_id]["responses"]

            for rkey, rcol in [("log_cov", "log_cov"), ("mean_max_pp", "mean_max_pp")]:
                y = cell_df[rcol].to_numpy(float)
                c14 = resp_map[rkey]["cap14_ols"]
                c15 = _compute_cap15_regimes_multilevel(cell_df, y, X_raw, w_queen, c14["fit"])
                c15["ladder"][0]["moran_resid"] = c14["diagnostics"]["moran_resid"]["I"]
                resp_map[rkey]["cap15_regimes_multilevel"] = c15

            p_lr_c15 = resp_map["log_cov"]["cap15_regimes_multilevel"]
            payload["all_datasets_summary"][idx]["icc_null"] = p_lr_c15["multilevel"]["icc_null"]
            payload["all_datasets_summary"][idx]["chow_stat"] = p_lr_c15["chow"]["global_stat"]
            print(
                f"  [refresh-cap15] {ds_id}: icc_null={p_lr_c15['multilevel']['icc_null']:.4f}, "
                f"icc_cond={p_lr_c15['multilevel']['icc_cond']:.4f}, "
                f"chow={p_lr_c15['chow']['global_stat']:.2f}",
                flush=True,
            )

        assert_all_finite(payload)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"[areal_heterogeneity] Refreshed {out_path} ({out_path.stat().st_size:,} bytes) in {time.perf_counter()-t0:.2f}s")
        return 0

    # Ensure shared mask aggregation cache exists before spawning worker processes
    if not MASK_CACHE_PATH.exists():
        base_init = build_areal_base(cell_km=20)
        load_or_build_mask_aggregations(base_init, force=True)

    max_workers = min(4, os.cpu_count() or 2)
    print(f"[areal_heterogeneity] Processing {len(DATASET_IDS)} datasets with {max_workers} workers...", flush=True)

    results_by_ds: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    with ProcessPoolExecutor(max_workers=max_workers, initializer=_init_worker) as executor:
        for ds_id, summary_row, pattern_entry in executor.map(_process_dataset, DATASET_IDS):
            results_by_ds[ds_id] = (summary_row, pattern_entry)

    patterns_out: dict[str, Any] = {}
    summary_rows: list[dict[str, Any]] = []
    for ds_id in DATASET_IDS:
        summary_row, pattern_entry = results_by_ds[ds_id]
        summary_rows.append(summary_row)
        patterns_out[ds_id] = pattern_entry

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "cell_size_km": 20,
        "all_datasets_summary": summary_rows,
        "patterns": patterns_out,
    }
    assert_all_finite(payload)

    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[areal_heterogeneity] Wrote {out_path} ({out_path.stat().st_size:,} bytes) in {time.perf_counter()-t0:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
