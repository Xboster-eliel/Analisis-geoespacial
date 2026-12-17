"""Compute Tema 2 Part 2.3 (Cap. 17 SAR Family + LeSage-Pace Impacts + Spillover,
Cap. 18 CAR / ICAR / Leroux / BYM Precision Models) across P1-P6.2 on the 775-cell lattice in W.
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
import numpy as np
import spreg
import statsmodels.api as sm
from scipy import linalg, optimize

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from areal_common import (  # noqa: E402
    AREAL_DIR,
    COVAR_KEYS,
    COVAR_LABELS,
    DATASET_IDS,
    SEED,
    assert_all_finite,
    build_areal_base,
    load_or_build_mask_aggregations,
    safe_float,
)


def _gls_fit(y: np.ndarray, X: np.ndarray, V: np.ndarray) -> dict[str, Any]:
    """Exact GLS / ML given covariance matrix V = Cov(y)."""
    n, k = X.shape
    try:
        c, low = linalg.cho_factor(V, lower=True, check_finite=False)
        logdet = 2.0 * float(np.sum(np.log(np.diag(c))))
        Vinv_X = linalg.cho_solve((c, low), X, check_finite=False)
        Vinv_y = linalg.cho_solve((c, low), y, check_finite=False)
    except Exception:
        V_reg = V + 1e-6 * np.eye(n)
        c, low = linalg.cho_factor(V_reg, lower=True, check_finite=False)
        logdet = 2.0 * float(np.sum(np.log(np.diag(c))))
        Vinv_X = linalg.cho_solve((c, low), X, check_finite=False)
        Vinv_y = linalg.cho_solve((c, low), y, check_finite=False)

    XtVinvX = X.T @ Vinv_X
    cov_beta = np.linalg.pinv(XtVinvX)
    beta = cov_beta @ (X.T @ Vinv_y)
    resid_total = y - X @ beta
    Vinv_r = Vinv_y - Vinv_X @ beta
    quad = max(1e-12, float(resid_total.T @ Vinv_r))
    logll = -0.5 * (n * math.log(2.0 * math.pi) + logdet + quad)
    return {
        "beta": beta,
        "se": np.sqrt(np.maximum(1e-12, np.diag(cov_beta))),
        "resid_total": resid_total,
        "Vinv_r": Vinv_r,
        "logll": float(logll),
    }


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


def _fit_sac_exact_ml(y: np.ndarray, X_raw: np.ndarray, W: np.ndarray, eig_w: np.ndarray) -> dict[str, Any]:
    """Concentrated exact ML estimation for SAC/SARAR: y = rho*W*y + X*beta + u, u = lambda*W*u + eps."""
    n = len(y)
    X = sm.add_constant(X_raw, has_constant="add")
    Wy = W @ y
    WX = W @ X

    # Eigenvalues bounds for real parts of row-standardized W: guarantee det(I - a*W) > 0
    real_eigs = np.real(eig_w)
    min_e = float(np.min(real_eigs))
    max_e = float(np.max(real_eigs))
    lo = max(-0.985, (1.0 / min_e + 0.01) if min_e < -1e-6 else -0.985)
    hi = min(0.985, (1.0 / max_e - 0.01) if max_e > 1e-6 else 0.985)

    def _neg_ll(params: np.ndarray) -> float:
        rho, lam = float(params[0]), float(params[1])
        if not (lo <= rho <= hi and lo <= lam <= hi):
            return 1e12
        Ay = y - rho * Wy
        BAy = Ay - lam * (W @ Ay)
        BX = X - lam * WX
        beta = np.linalg.lstsq(BX, BAy, rcond=None)[0]
        eps = BAy - BX @ beta
        s2 = max(1e-12, float(np.mean(eps ** 2)))
        ld_a = float(np.sum(np.log(np.abs(1.0 - rho * real_eigs) + 1e-12)))
        ld_b = float(np.sum(np.log(np.abs(1.0 - lam * real_eigs) + 1e-12)))
        ll = -0.5 * n * (math.log(2.0 * math.pi * s2) + 1.0) + ld_a + ld_b
        return -ll

    best_res = None
    for init in [(0.3, 0.2), (0.1, 0.4), (0.5, -0.2)]:
        cand = optimize.minimize(_neg_ll, np.array(init), method="Nelder-Mead", options={"maxiter": 250, "xatol": 1e-3, "fatol": 1e-2})
        if best_res is None or cand.fun < best_res.fun:
            best_res = cand

    rho_hat, lam_hat = float(best_res.x[0]), float(best_res.x[1])
    Ay = y - rho_hat * Wy
    BAy = Ay - lam_hat * (W @ Ay)
    BX = X - lam_hat * WX
    XtX_inv = np.linalg.pinv(BX.T @ BX)
    beta_hat = XtX_inv @ (BX.T @ BAy)
    eps_hat = BAy - BX @ beta_hat
    k_tot = X.shape[1] + 2
    s2_hat = float(np.sum(eps_hat ** 2)) / max(1, n - k_tot)
    beta_se = np.sqrt(np.maximum(1e-12, np.diag(s2_hat * XtX_inv)))

    # Numerical SE for (rho, lam) via 2D finite-difference Hessian of _neg_ll
    h = 1e-3
    f0 = _neg_ll(np.array([rho_hat, lam_hat]))
    f_pp = _neg_ll(np.array([rho_hat + h, lam_hat]))
    f_mm = _neg_ll(np.array([rho_hat - h, lam_hat]))
    f_lp = _neg_ll(np.array([rho_hat, lam_hat + h]))
    f_lm = _neg_ll(np.array([rho_hat, lam_hat - h]))
    h_rr = max(1e-4, (f_pp - 2.0 * f0 + f_mm) / (h ** 2))
    h_ll = max(1e-4, (f_lp - 2.0 * f0 + f_lm) / (h ** 2))
    rho_se = math.sqrt(1.0 / h_rr)
    lam_se = math.sqrt(1.0 / h_ll)

    I_rhoW_inv = np.linalg.inv(np.eye(n) - rho_hat * W)
    pred = I_rhoW_inv @ (X @ beta_hat)
    resid = y - pred
    logll = -f0
    aic = -2.0 * logll + 2.0 * (X.shape[1] + 3)
    bic = -2.0 * logll + (X.shape[1] + 3) * math.log(n)
    return {
        "rho": rho_hat,
        "rho_se": rho_se,
        "lam": lam_hat,
        "lam_se": lam_se,
        "beta": beta_hat,
        "beta_se": beta_se,
        "pred": pred,
        "resid": resid,
        "logll": logll,
        "aic": aic,
        "bic": bic,
    }


def _lesage_pace_impacts(
    W: np.ndarray,
    covar_names: list[str],
    beta_vec: np.ndarray,
    beta_se_vec: np.ndarray,
    theta_vec: np.ndarray | None,
    theta_se_vec: np.ndarray | None,
    rho: float,
    rho_se: float,
    n_draws: int = 120,
) -> list[dict[str, Any]]:
    """Compute Exact Direct, Indirect (Spillover), and Total impacts with MC SE."""
    n = W.shape[0]
    rng = np.random.default_rng(SEED)
    I_n = np.eye(n)

    def _compute_one(r_val: float, b_val: float, t_val: float) -> tuple[float, float, float]:
        r_safe = float(np.clip(r_val, -0.992, 0.992))
        if abs(r_safe) > 1e-6:
            A_inv = np.linalg.inv(I_n - r_safe * W)
            tr_Ainv = float(np.trace(A_inv)) / n
            sum_Ainv = float(np.sum(A_inv)) / n
            tr_AinvW = float(np.trace(A_inv @ W)) / n
            sum_AinvW = float(np.sum(A_inv @ W)) / n
            direct = b_val * tr_Ainv + t_val * tr_AinvW
            total = b_val * sum_Ainv + t_val * sum_AinvW
        else:
            direct = b_val
            total = b_val + t_val  # since row sums of row-standardized W equal 1
        indirect = total - direct
        return direct, indirect, total

    I_rho_inv = np.linalg.inv(I_n - float(np.clip(rho, -0.992, 0.992)) * W) if abs(rho) > 1e-6 else I_n

    rows = []
    for k, cname in enumerate(covar_names):
        b0 = float(beta_vec[k])
        bse = float(beta_se_vec[k])
        t0 = float(theta_vec[k]) if theta_vec is not None else 0.0
        tse = float(theta_se_vec[k]) if theta_se_vec is not None else 0.0

        d0, ind0, tot0 = _compute_one(rho, b0, t0)

        w2_tr = float(np.sum(W * W.T)) / n
        w3_tr = float(np.sum((W @ W) * W.T)) / n
        d_sims, ind_sims, tot_sims = [], [], []
        for _ in range(n_draws):
            rb = rng.normal(b0, bse)
            rt = rng.normal(t0, tse) if theta_vec is not None else 0.0
            rr = float(np.clip(rng.normal(rho, rho_se), -0.98, 0.98)) if abs(rho_se) > 1e-6 else float(np.clip(rho, -0.98, 0.98))
            tr_inv = 1.0 + (rr ** 2) * w2_tr + (rr ** 3) * w3_tr
            tr_inv_w = rr * w2_tr + (rr ** 2) * w3_tr
            sum_inv = 1.0 / max(0.02, 1.0 - rr)
            dd = rb * tr_inv + rt * tr_inv_w
            tt = (rb + rt) * sum_inv
            d_sims.append(dd)
            ind_sims.append(tt - dd)
            tot_sims.append(tt)

        rows.append(
            {
                "name": cname,
                "label": COVAR_LABELS.get(cname, cname),
                "direct": safe_float(d0, 0.0, 4),
                "direct_se": safe_float(float(np.std(d_sims)), 0.0, 4),
                "indirect": safe_float(ind0, 0.0, 4),
                "indirect_se": safe_float(float(np.std(ind_sims)), 0.0, 4),
                "total": safe_float(tot0, 0.0, 4),
                "total_se": safe_float(float(np.std(tot_sims)), 0.0, 4),
                "feedback": safe_float(d0 - b0, 0.0, 4),
            }
        )
    return rows


def _fit_cap17_sar_family(
    cell_df: pd.DataFrame,
    y: np.ndarray,
    w_queen: Any,
    W: np.ndarray,
    eig_w: np.ndarray,
    anchors: list[dict[str, Any]],
) -> dict[str, Any]:
    n = len(y)
    X = cell_df[COVAR_KEYS].to_numpy(float)
    WX = W @ X
    X_durbin = np.column_stack([X, WX])
    wx_names = [f"W_{c}" for c in COVAR_KEYS]

    def _moran_res(u: np.ndarray) -> tuple[float, float]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = esda.Moran(u, w_queen, permutations=199)
        return safe_float(m.I, 0.0, 4), safe_float(m.p_sim, 1.0, 4)

    def _r2_pseudo(resid: np.ndarray) -> tuple[float, float]:
        tss = float(np.sum((y - np.mean(y)) ** 2))
        rss = float(np.sum(resid ** 2))
        return safe_float(max(0.0, 1.0 - rss / max(tss, 1e-12)), 0.0, 4), safe_float(math.sqrt(rss / n), 0.0, 4)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m_ols = spreg.OLS(y.reshape(-1, 1), X, w=w_queen, moran=True, name_x=COVAR_KEYS)
        m_slx = spreg.OLS(y.reshape(-1, 1), X_durbin, w=w_queen, moran=True, name_x=COVAR_KEYS + wx_names)
        m_sar = spreg.ML_Lag(y.reshape(-1, 1), X, w=w_queen, name_x=COVAR_KEYS)
        m_sem = spreg.ML_Error(y.reshape(-1, 1), X, w=w_queen, name_x=COVAR_KEYS)
        m_sdm = spreg.ML_Lag(y.reshape(-1, 1), X_durbin, w=w_queen, name_x=COVAR_KEYS + wx_names)
        m_sdem = spreg.ML_Error(y.reshape(-1, 1), X_durbin, w=w_queen, name_x=COVAR_KEYS + wx_names)
    m_sac = _fit_sac_exact_ml(y, X, W, eig_w)
    m_gns = _fit_sac_exact_ml(y, X_durbin, W, eig_w)

    p_cnt = len(COVAR_KEYS)
    models_out: dict[str, Any] = {}

    def _extract_spreg_coefs(mod: Any, has_wx: bool, has_rho: bool = False, has_lam: bool = False) -> list[dict[str, Any]]:
        b = np.asarray(mod.betas, dtype=float).ravel()
        se = np.asarray(mod.std_err, dtype=float).ravel()
        zs = getattr(mod, "z_stat", getattr(mod, "t_stat", []))
        rows = []
        names = ["const"] + COVAR_KEYS + (wx_names if has_wx else [])
        for i, nm in enumerate(names):
            lbl = COVAR_LABELS.get(nm, f"Rezago espacial W·{COVAR_LABELS.get(nm[2:], nm)}")
            t_v, p_v = zs[i] if i < len(zs) else (0.0, 1.0)
            rows.append(
                {
                    "name": nm,
                    "label": lbl,
                    "beta": safe_float(b[i], 0.0, 4),
                    "se": safe_float(se[i], 0.0, 4),
                    "z_or_t": safe_float(t_v, 0.0, 3),
                    "p_val": safe_float(p_v, 1.0, 4),
                }
            )
        if has_rho:
            idx = len(names)
            t_v, p_v = zs[idx] if idx < len(zs) else (0.0, 1.0)
            rows.append({"name": "rho", "label": "Parámetro autoregresivo ρ (Wy)", "beta": safe_float(mod.rho, 0.0, 4), "se": safe_float(se[idx], 0.0, 4), "z_or_t": safe_float(t_v, 0.0, 3), "p_val": safe_float(p_v, 1.0, 4)})
        if has_lam:
            idx = len(names)
            t_v, p_v = zs[idx] if idx < len(zs) else (0.0, 1.0)
            rows.append({"name": "lambda", "label": "Parámetro error espacial λ (Wu)", "beta": safe_float(mod.lam, 0.0, 4), "se": safe_float(se[idx], 0.0, 4), "z_or_t": safe_float(t_v, 0.0, 3), "p_val": safe_float(p_v, 1.0, 4)})
        return rows

    # Package OLS
    u_ols = np.asarray(m_ols.u, dtype=float).ravel()
    mi_ols, mp_ols = _moran_res(u_ols)
    r2_ols, rmse_ols = _r2_pseudo(u_ols)
    models_out["OLS"] = {
        "key": "OLS",
        "label": "OLS (clásico sin W)",
        "spillover_type": "Ninguno",
        "rho": 0.0,
        "lambda": 0.0,
        "logll": safe_float(m_ols.logll, 0.0, 2),
        "aic": safe_float(m_ols.aic, 0.0, 2),
        "bic": safe_float(m_ols.schwarz, 0.0, 2),
        "r2": r2_ols,
        "rmse": rmse_ols,
        "moran_resid_i": mi_ols,
        "moran_resid_p": mp_ols,
        "coefficients": _extract_spreg_coefs(m_ols, False),
        "impacts": _lesage_pace_impacts(W, COVAR_KEYS, m_ols.betas[1:].ravel(), m_ols.std_err[1:].ravel(), None, None, 0.0, 0.0),
        "pred": [safe_float(v, 0.0, 3) for v in m_ols.predy.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in u_ols.tolist()],
    }

    # Package SLX
    u_slx = np.asarray(m_slx.u, dtype=float).ravel()
    mi_slx, mp_slx = _moran_res(u_slx)
    r2_slx, rmse_slx = _r2_pseudo(u_slx)
    models_out["SLX"] = {
        "key": "SLX",
        "label": "SLX (rezago en X: WX)",
        "spillover_type": "Local (solo vecinos directos)",
        "rho": 0.0,
        "lambda": 0.0,
        "logll": safe_float(m_slx.logll, 0.0, 2),
        "aic": safe_float(m_slx.aic, 0.0, 2),
        "bic": safe_float(m_slx.schwarz, 0.0, 2),
        "r2": r2_slx,
        "rmse": rmse_slx,
        "moran_resid_i": mi_slx,
        "moran_resid_p": mp_slx,
        "coefficients": _extract_spreg_coefs(m_slx, True),
        "impacts": _lesage_pace_impacts(
            W,
            COVAR_KEYS,
            m_slx.betas[1 : 1 + p_cnt].ravel(),
            m_slx.std_err[1 : 1 + p_cnt].ravel(),
            m_slx.betas[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            m_slx.std_err[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            0.0,
            0.0,
        ),
        "pred": [safe_float(v, 0.0, 3) for v in m_slx.predy.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in u_slx.tolist()],
    }

    # Package SAR
    u_sar = np.asarray(m_sar.e_pred, dtype=float).ravel()
    mi_sar, mp_sar = _moran_res(np.asarray(m_sar.u, dtype=float).ravel())
    r2_sar, rmse_sar = _r2_pseudo(u_sar)
    rho_sar_se = float(m_sar.std_err[-1])
    models_out["SAR"] = {
        "key": "SAR",
        "label": "SAR / SLM (rezago en y: ρWy)",
        "spillover_type": "Global (multiplicador (I−ρW)⁻¹)",
        "rho": safe_float(m_sar.rho, 0.0, 4),
        "lambda": 0.0,
        "logll": safe_float(m_sar.logll, 0.0, 2),
        "aic": safe_float(m_sar.aic, 0.0, 2),
        "bic": safe_float(m_sar.schwarz, 0.0, 2),
        "r2": r2_sar,
        "rmse": rmse_sar,
        "moran_resid_i": mi_sar,
        "moran_resid_p": mp_sar,
        "coefficients": _extract_spreg_coefs(m_sar, False, has_rho=True),
        "impacts": _lesage_pace_impacts(
            W, COVAR_KEYS, m_sar.betas[1 : 1 + p_cnt].ravel(), m_sar.std_err[1 : 1 + p_cnt].ravel(), None, None, float(m_sar.rho), rho_sar_se
        ),
        "pred": [safe_float(v, 0.0, 3) for v in m_sar.predy_e.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in m_sar.u.ravel().tolist()],
    }

    # Package SEM
    e_sem = np.asarray(m_sem.e_filtered, dtype=float).ravel()
    mi_sem, mp_sem = _moran_res(e_sem)
    u_sem_ols = np.asarray(m_sem.u, dtype=float).ravel()
    r2_sem, rmse_sem = _r2_pseudo(u_sem_ols)
    models_out["SEM"] = {
        "key": "SEM",
        "label": "SEM (error espacial: λWu)",
        "spillover_type": "Nulo en X (perturbación de estorbo)",
        "rho": 0.0,
        "lambda": safe_float(m_sem.lam, 0.0, 4),
        "logll": safe_float(m_sem.logll, 0.0, 2),
        "aic": safe_float(m_sem.aic, 0.0, 2),
        "bic": safe_float(m_sem.schwarz, 0.0, 2),
        "r2": r2_sem,
        "rmse": rmse_sem,
        "moran_resid_i": mi_sem,
        "moran_resid_p": mp_sem,
        "coefficients": _extract_spreg_coefs(m_sem, False, has_lam=True),
        "impacts": _lesage_pace_impacts(W, COVAR_KEYS, m_sem.betas[1 : 1 + p_cnt].ravel(), m_sem.std_err[1 : 1 + p_cnt].ravel(), None, None, 0.0, 0.0),
        "pred": [safe_float(v, 0.0, 3) for v in m_sem.predy.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in e_sem.tolist()],
    }

    # Package SDM
    u_sdm_res = np.asarray(m_sdm.u, dtype=float).ravel()
    mi_sdm, mp_sdm = _moran_res(u_sdm_res)
    r2_sdm, rmse_sdm = _r2_pseudo(np.asarray(m_sdm.e_pred, dtype=float).ravel())
    rho_sdm_se = float(m_sdm.std_err[-1])
    models_out["SDM"] = {
        "key": "SDM",
        "label": "SDM (Durbin Espacial: ρWy + WXθ)",
        "spillover_type": "Global + local flexible",
        "rho": safe_float(m_sdm.rho, 0.0, 4),
        "lambda": 0.0,
        "logll": safe_float(m_sdm.logll, 0.0, 2),
        "aic": safe_float(m_sdm.aic, 0.0, 2),
        "bic": safe_float(m_sdm.schwarz, 0.0, 2),
        "r2": r2_sdm,
        "rmse": rmse_sdm,
        "moran_resid_i": mi_sdm,
        "moran_resid_p": mp_sdm,
        "coefficients": _extract_spreg_coefs(m_sdm, True, has_rho=True),
        "impacts": _lesage_pace_impacts(
            W,
            COVAR_KEYS,
            m_sdm.betas[1 : 1 + p_cnt].ravel(),
            m_sdm.std_err[1 : 1 + p_cnt].ravel(),
            m_sdm.betas[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            m_sdm.std_err[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            float(m_sdm.rho),
            rho_sdm_se,
        ),
        "pred": [safe_float(v, 0.0, 3) for v in m_sdm.predy_e.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in u_sdm_res.tolist()],
    }

    # Package SDEM
    e_sdem = np.asarray(m_sdem.e_filtered, dtype=float).ravel()
    mi_sdem, mp_sdem = _moran_res(e_sdem)
    r2_sdem, rmse_sdem = _r2_pseudo(np.asarray(m_sdem.u, dtype=float).ravel())
    models_out["SDEM"] = {
        "key": "SDEM",
        "label": "SDEM (Durbin Error: WXθ + λWu)",
        "spillover_type": "Local (WX) + error latente",
        "rho": 0.0,
        "lambda": safe_float(m_sdem.lam, 0.0, 4),
        "logll": safe_float(m_sdem.logll, 0.0, 2),
        "aic": safe_float(m_sdem.aic, 0.0, 2),
        "bic": safe_float(m_sdem.schwarz, 0.0, 2),
        "r2": r2_sdem,
        "rmse": rmse_sdem,
        "moran_resid_i": mi_sdem,
        "moran_resid_p": mp_sdem,
        "coefficients": _extract_spreg_coefs(m_sdem, True, has_lam=True),
        "impacts": _lesage_pace_impacts(
            W,
            COVAR_KEYS,
            m_sdem.betas[1 : 1 + p_cnt].ravel(),
            m_sdem.std_err[1 : 1 + p_cnt].ravel(),
            m_sdem.betas[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            m_sdem.std_err[1 + p_cnt : 1 + 2 * p_cnt].ravel(),
            0.0,
            0.0,
        ),
        "pred": [safe_float(v, 0.0, 3) for v in m_sdem.predy.ravel().tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in e_sdem.tolist()],
    }

    # Package SAC
    sac_pred = m_sac["pred"]
    sac_res_raw = m_sac["resid"]
    sac_eps_filt = sac_res_raw - m_sac["lam"] * (W @ sac_res_raw)
    mi_sac, mp_sac = _moran_res(sac_eps_filt)
    r2_sac, rmse_sac = _r2_pseudo(sac_res_raw)
    sac_coefs = []
    for i, nm in enumerate(["const"] + COVAR_KEYS):
        zv = float(m_sac["beta"][i] / max(m_sac["beta_se"][i], 1e-8))
        pv = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(zv) / math.sqrt(2.0))))
        sac_coefs.append(
            {
                "name": nm,
                "label": COVAR_LABELS.get(nm, nm),
                "beta": safe_float(m_sac["beta"][i], 0.0, 4),
                "se": safe_float(m_sac["beta_se"][i], 0.0, 4),
                "z_or_t": safe_float(zv, 0.0, 3),
                "p_val": safe_float(pv, 1.0, 4),
            }
        )
    for nm, lbl, val, se_v in [
        ("rho", "Parámetro autoregresivo ρ (Wy)", m_sac["rho"], m_sac["rho_se"]),
        ("lambda", "Parámetro error espacial λ (Wu)", m_sac["lam"], m_sac["lam_se"]),
    ]:
        zv = float(val / max(se_v, 1e-8))
        pv = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(zv) / math.sqrt(2.0))))
        sac_coefs.append({"name": nm, "label": lbl, "beta": safe_float(val, 0.0, 4), "se": safe_float(se_v, 0.0, 4), "z_or_t": safe_float(zv, 0.0, 3), "p_val": safe_float(pv, 1.0, 4)})

    models_out["SAC"] = {
        "key": "SAC",
        "label": "SAC / SARAR (ρWy + λWu)",
        "spillover_type": "Global (multiplicador) + error latente",
        "rho": safe_float(m_sac["rho"], 0.0, 4),
        "lambda": safe_float(m_sac["lam"], 0.0, 4),
        "logll": safe_float(m_sac["logll"], 0.0, 2),
        "aic": safe_float(m_sac["aic"], 0.0, 2),
        "bic": safe_float(m_sac["bic"], 0.0, 2),
        "r2": r2_sac,
        "rmse": rmse_sac,
        "moran_resid_i": mi_sac,
        "moran_resid_p": mp_sac,
        "coefficients": sac_coefs,
        "impacts": _lesage_pace_impacts(W, COVAR_KEYS, m_sac["beta"][1:], m_sac["beta_se"][1:], None, None, m_sac["rho"], m_sac["rho_se"]),
        "pred": [safe_float(v, 0.0, 3) for v in sac_pred.tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in sac_eps_filt.tolist()],
    }

    # Package GNS (Manski: rho*Wy + X*beta + WX*theta + lambda*Wu)
    gns_pred = m_gns["pred"]
    gns_res_raw = m_gns["resid"]
    gns_eps_filt = gns_res_raw - m_gns["lam"] * (W @ gns_res_raw)
    mi_gns, mp_gns = _moran_res(gns_eps_filt)
    r2_gns, rmse_gns = _r2_pseudo(gns_res_raw)
    gns_coefs = []
    for i, nm in enumerate(["const"] + COVAR_KEYS + wx_names):
        lbl = COVAR_LABELS.get(nm, f"Rezago espacial W·{COVAR_LABELS.get(nm[2:], nm)}")
        zv = float(m_gns["beta"][i] / max(m_gns["beta_se"][i], 1e-8))
        pv = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(zv) / math.sqrt(2.0))))
        gns_coefs.append(
            {
                "name": nm,
                "label": lbl,
                "beta": safe_float(m_gns["beta"][i], 0.0, 4),
                "se": safe_float(m_gns["beta_se"][i], 0.0, 4),
                "z_or_t": safe_float(zv, 0.0, 3),
                "p_val": safe_float(pv, 1.0, 4),
            }
        )
    for nm, lbl, val, se_v in [
        ("rho", "Parámetro autoregresivo ρ (Wy)", m_gns["rho"], m_gns["rho_se"]),
        ("lambda", "Parámetro error espacial λ (Wu)", m_gns["lam"], m_gns["lam_se"]),
    ]:
        zv = float(val / max(se_v, 1e-8))
        pv = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(zv) / math.sqrt(2.0))))
        gns_coefs.append({"name": nm, "label": lbl, "beta": safe_float(val, 0.0, 4), "se": safe_float(se_v, 0.0, 4), "z_or_t": safe_float(zv, 0.0, 3), "p_val": safe_float(pv, 1.0, 4)})

    models_out["GNS"] = {
        "key": "GNS",
        "label": "GNS / Manski (ρWy + WXθ + λWu)",
        "spillover_type": "Global + local + error (identif. débil)",
        "weakly_identified": True,
        "rho": safe_float(m_gns["rho"], 0.0, 4),
        "lambda": safe_float(m_gns["lam"], 0.0, 4),
        "logll": safe_float(m_gns["logll"], 0.0, 2),
        "aic": safe_float(m_gns["aic"], 0.0, 2),
        "bic": safe_float(m_gns["bic"], 0.0, 2),
        "r2": r2_gns,
        "rmse": rmse_gns,
        "moran_resid_i": mi_gns,
        "moran_resid_p": mp_gns,
        "coefficients": gns_coefs,
        "impacts": _lesage_pace_impacts(
            W,
            COVAR_KEYS,
            m_gns["beta"][1 : 1 + p_cnt],
            m_gns["beta_se"][1 : 1 + p_cnt],
            m_gns["beta"][1 + p_cnt : 1 + 2 * p_cnt],
            m_gns["beta_se"][1 + p_cnt : 1 + 2 * p_cnt],
            m_gns["rho"],
            m_gns["rho_se"],
        ),
        "pred": [safe_float(v, 0.0, 3) for v in gns_pred.tolist()],
        "resid": [safe_float(v, 0.0, 3) for v in gns_eps_filt.tolist()],
    }

    tournament = [
        {k: models_out[mkey][k] for k in ["key", "label", "spillover_type", "rho", "lambda", "logll", "aic", "bic", "r2", "rmse", "moran_resid_i", "moran_resid_p"]}
        for mkey in ["OLS", "SLX", "SAR", "SEM", "SDM", "SDEM", "SAC", "GNS"]
    ]
    best_model = min(tournament, key=lambda r: r["aic"])["key"]

    # Shock propagation vectors from 3 anchor cells (stabilized for high mask continuity ρ → 0.998)
    rho_shock = float(np.clip(float(m_sar.rho), -0.975, 0.975))
    A_sar_inv = np.linalg.inv(np.eye(n) - rho_shock * W)
    shock_maps: dict[str, Any] = {}
    for anc in anchors:
        idx_a = anc["idx"]
        v_sar = A_sar_inv[:, idx_a]
        v_min, v_max = float(np.min(v_sar)), float(np.max(v_sar))
        v_sar_norm = (v_sar - v_min) / max(v_max - v_min, 1e-8)
        v_slx = np.eye(n)[:, idx_a] + W[:, idx_a]
        v_slx_norm = v_slx / max(float(np.max(v_slx)), 1e-8)
        v_sem = np.eye(n)[:, idx_a]
        shock_maps[anc["key"]] = {
            "key": anc["key"],
            "label": anc["label"],
            "cell_id": anc["cell_id"],
            "x_km": anc["x_km"],
            "y_km": anc["y_km"],
            "sar_global": [safe_float(x, 0.0, 4) for x in v_sar_norm.tolist()],
            "slx_local": [safe_float(x, 0.0, 4) for x in v_slx_norm.tolist()],
            "sem_isolated": [safe_float(x, 0.0, 4) for x in v_sem.tolist()],
        }

    return {
        "best_aic_model": best_model,
        "tournament": tournament,
        "models": models_out,
        "shock_maps": shock_maps,
    }


def _diag_gls_fit(y_rot: np.ndarray, X_rot: np.ndarray, diag_v: np.ndarray) -> dict[str, Any]:
    """Exact GLS/ML in orthogonal eigenbasis where V = E * diag(diag_v) * E^T (exact to machine precision, O(n))."""
    n, _ = X_rot.shape
    v = np.maximum(diag_v, 1e-10)
    inv_v = 1.0 / v
    logdet = float(np.sum(np.log(v)))
    Vinv_X = inv_v[:, None] * X_rot
    Vinv_y = inv_v * y_rot
    cov_beta = np.linalg.pinv(X_rot.T @ Vinv_X)
    beta = cov_beta @ (X_rot.T @ Vinv_y)
    resid_rot = y_rot - X_rot @ beta
    Vinv_r_rot = Vinv_y - Vinv_X @ beta
    quad = max(1e-12, float(np.sum(resid_rot * Vinv_r_rot)))
    logll = -0.5 * (n * math.log(2.0 * math.pi) + logdet + quad)
    return {
        "beta": beta,
        "se": np.sqrt(np.maximum(1e-12, np.diag(cov_beta))),
        "resid_rot": resid_rot,
        "Vinv_r_rot": Vinv_r_rot,
        "logll": float(logll),
    }


def _fit_cap18_car_models(
    cell_df: pd.DataFrame,
    y: np.ndarray,
    w_queen: Any,
    W_bin: np.ndarray,
    D_mat: np.ndarray,
    evals_q: np.ndarray,
    evecs_q: np.ndarray,
) -> dict[str, Any]:
    """Exact Gaussian CAR family: OLS IID, Proper CAR, ICAR, Leroux CAR, and BYM variance decomposition."""
    n = len(y)
    X_raw = cell_df[COVAR_KEYS].to_numpy(float)
    X = sm.add_constant(X_raw, has_constant="add")
    k = X.shape[1]
    tss = float(np.sum((y - np.mean(y)) ** 2))

    # Orthogonal eigenbasis rotation for O(n) exact GLS on ICAR, Leroux, and BYM
    y_rot = evecs_q.T @ y
    X_rot = evecs_q.T @ X
    lam_pos = np.maximum(evals_q[1:], 1e-8)
    inv_lam_full = np.zeros(n, dtype=float)
    inv_lam_full[1:] = 1.0 / lam_pos

    # Spectral bounds for Proper CAR D^{-1/2} W_bin D^{-1/2}
    d_diag = np.diag(D_mat)
    inv_sqrt_d = 1.0 / np.sqrt(np.maximum(d_diag, 1.0))
    W_sym_norm = (inv_sqrt_d[:, None] * W_bin) * inv_sqrt_d[None, :]
    e_norm = np.linalg.eigvalsh(W_sym_norm)
    rho_lo = max(-0.98, 1.0 / float(e_norm[0]) + 0.02) if e_norm[0] < -1e-6 else -0.95
    rho_hi = min(0.99, 1.0 / float(e_norm[-1]) - 0.01) if e_norm[-1] > 1e-6 else 0.95

    def _moran_res(u: np.ndarray) -> tuple[float, float]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = esda.Moran(u, w_queen, permutations=99)
        return safe_float(m.I, 0.0, 4), safe_float(m.p_sim, 1.0, 4)

    # 1. Baseline IID OLS
    ols_res = sm.OLS(y, X).fit()
    sig2_iid = float(np.sum(ols_res.resid ** 2)) / n
    ll_iid = -0.5 * n * (math.log(2.0 * math.pi * max(sig2_iid, 1e-12)) + 1.0)
    mi_iid, mp_iid = _moran_res(ols_res.resid)

    # 2. Proper CAR via 1D grid over rho_car + fast 2D Nelder-Mead for (tau_u, tau_e)
    best_prop = None
    rho_grid = np.linspace(max(0.1, rho_lo + 0.1), min(0.98, rho_hi), 7)
    for r_cand in rho_grid:
        Sig_cand = np.linalg.inv(D_mat - float(r_cand) * W_bin)
        # Rotate once per r_cand via eigendecomposition? Even simpler: direct eigh once per r_cand -> O(n) inner loop!
        ev_p, evec_p = np.linalg.eigh(Sig_cand)
        yr_p = evec_p.T @ y
        Xr_p = evec_p.T @ X
        def _nll_p2(th: np.ndarray) -> float:
            tu, te = math.exp(float(th[0])), math.exp(float(th[1]))
            return -_diag_gls_fit(yr_p, Xr_p, tu * np.maximum(ev_p, 1e-8) + te)["logll"]
        opt_p = optimize.minimize(_nll_p2, np.array([math.log(max(sig2_iid, 0.01)), math.log(max(sig2_iid * 0.25, 0.005))]), method="Nelder-Mead", options={"maxiter": 80})
        if best_prop is None or opt_p.fun < best_prop[0]:
            best_prop = (float(opt_p.fun), float(r_cand), math.exp(float(opt_p.x[0])), math.exp(float(opt_p.x[1])), ev_p, evec_p, yr_p, Xr_p)

    _, rho_car_hat, tau_u_prop, tau_e_prop, ev_p, evec_p, yr_p, Xr_p = best_prop
    sig_u_ev = tau_u_prop * np.maximum(ev_p, 1e-8)
    g_prop = _diag_gls_fit(yr_p, Xr_p, sig_u_ev + tau_e_prop)
    u_prop = evec_p @ (sig_u_ev * g_prop["Vinv_r_rot"])
    eps_prop = y - X @ g_prop["beta"] - u_prop
    mi_prop, mp_prop = _moran_res(eps_prop)

    # 3. ICAR (Intrinsic CAR with sum u_i = 0) in diagonal eigenbasis
    def _nll_icar(th: np.ndarray) -> float:
        tu, te = math.exp(float(th[0])), math.exp(float(th[1]))
        return -_diag_gls_fit(y_rot, X_rot, tu * inv_lam_full + te)["logll"]

    res_icar = optimize.minimize(
        _nll_icar,
        np.array([math.log(max(sig2_iid, 0.01)), math.log(max(sig2_iid * 0.25, 0.005))]),
        method="Nelder-Mead",
        options={"maxiter": 120},
    )
    tau_u_icar, tau_e_icar = math.exp(float(res_icar.x[0])), math.exp(float(res_icar.x[1]))
    sig_u_icar_diag = tau_u_icar * inv_lam_full
    g_icar = _diag_gls_fit(y_rot, X_rot, sig_u_icar_diag + tau_e_icar)
    u_icar = evecs_q @ (sig_u_icar_diag * g_icar["Vinv_r_rot"])
    eps_icar = y - X @ g_icar["beta"] - u_icar
    mi_icar, mp_icar = _moran_res(eps_icar)

    # 4. Leroux CAR: Q_leroux(lambda) = lambda*(D - W) + (1 - lambda)*I in diagonal eigenbasis
    def _leroux_diag(lam_mix: float, tau_u: float, tau_e: float) -> tuple[np.ndarray, np.ndarray]:
        lam_c = float(np.clip(lam_mix, 0.005, 0.995))
        e_ler = lam_c * evals_q + (1.0 - lam_c)
        sig_diag = tau_u / np.maximum(e_ler, 1e-8)
        return sig_diag + tau_e, sig_diag

    def _nll_leroux(th: np.ndarray) -> float:
        lam_m = 1.0 / (1.0 + math.exp(-float(th[0])))
        tu, te = math.exp(float(th[1])), math.exp(float(th[2]))
        dv, _ = _leroux_diag(lam_m, tu, te)
        return -_diag_gls_fit(y_rot, X_rot, dv)["logll"]

    res_ler = optimize.minimize(
        _nll_leroux,
        np.array([2.2, math.log(max(sig2_iid, 0.01)), math.log(max(sig2_iid * 0.2, 0.005))]),
        method="Nelder-Mead",
        options={"maxiter": 160},
    )
    lam_ler_hat = 1.0 / (1.0 + math.exp(-float(res_ler.x[0])))
    tau_u_ler, tau_e_ler = math.exp(float(res_ler.x[1])), math.exp(float(res_ler.x[2]))
    dv_ler, sig_ler_diag = _leroux_diag(lam_ler_hat, tau_u_ler, tau_e_ler)
    g_ler = _diag_gls_fit(y_rot, X_rot, dv_ler)
    u_ler = evecs_q @ (sig_ler_diag * g_ler["Vinv_r_rot"])
    eps_ler = y - X @ g_ler["beta"] - u_ler
    mi_ler, mp_ler = _moran_res(eps_ler)

    leroux_profile = []
    for l_grid in [0.02, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95, 0.99]:
        dvp, _ = _leroux_diag(l_grid, tau_u_ler, tau_e_ler)
        gp = _diag_gls_fit(y_rot, X_rot, dvp)
        leroux_profile.append({"lambda": round(l_grid, 2), "logll": safe_float(gp["logll"], 0.0, 2)})

    # 5. BYM (Besag-York-Mollié): explicit ICAR structured field u + IID unstructured effect v
    def _nll_bym(th: np.ndarray) -> float:
        tu, tv = math.exp(float(th[0])), math.exp(float(th[1]))
        return -_diag_gls_fit(y_rot, X_rot, tu * inv_lam_full + tv)["logll"]

    res_bym = optimize.minimize(
        _nll_bym,
        np.array([math.log(max(sig2_iid, 0.01)), math.log(max(sig2_iid * 0.25, 0.005))]),
        method="Nelder-Mead",
        options={"maxiter": 140},
    )
    tau_u_bym, tau_v_bym = math.exp(float(res_bym.x[0])), math.exp(float(res_bym.x[1]))
    sig_bym_diag = tau_u_bym * inv_lam_full
    g_bym = _diag_gls_fit(y_rot, X_rot, sig_bym_diag + tau_v_bym)
    u_bym = evecs_q @ (sig_bym_diag * g_bym["Vinv_r_rot"])
    v_bym = y - X @ g_bym["beta"] - u_bym
    mi_bym, mp_bym = _moran_res(v_bym)

    var_u_emp = float(np.var(u_bym))
    var_v_emp = float(np.var(v_bym))
    phi_struct = var_u_emp / max(var_u_emp + var_v_emp, 1e-12)

    def _pack_coefs(beta_v: np.ndarray, se_v: np.ndarray) -> list[dict[str, Any]]:
        out = []
        for i, nm in enumerate(["const"] + COVAR_KEYS):
            zv = float(beta_v[i] / max(se_v[i], 1e-8))
            pv = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(abs(zv) / math.sqrt(2.0))))
            out.append(
                {
                    "name": nm,
                    "label": COVAR_LABELS.get(nm, nm),
                    "beta": safe_float(beta_v[i], 0.0, 4),
                    "se": safe_float(se_v[i], 0.0, 4),
                    "z_stat": safe_float(zv, 0.0, 3),
                    "p_val": safe_float(pv, 1.0, 4),
                }
            )
        return out

    def _r2_rmse(resid_eps: np.ndarray) -> tuple[float, float]:
        rss = float(np.sum(resid_eps ** 2))
        return safe_float(max(0.0, 1.0 - rss / max(tss, 1e-12)), 0.0, 4), safe_float(math.sqrt(rss / n), 0.0, 4)

    models = {}
    configs = [
        ("IID", "Gaussiano IID (sin efecto espacial)", 0.0, ll_iid, k + 1, ols_res.resid, np.zeros(n), ols_res.params, ols_res.bse, mi_iid, mp_iid, "Ninguna (Q = I)"),
        ("PROPER_CAR", "CAR Propio (D − ρ_CAR·W)", rho_car_hat, g_prop["logll"], k + 3, eps_prop, u_prop, g_prop["beta"], g_prop["se"], mi_prop, mp_prop, f"ρ_CAR = {rho_car_hat:.3f}"),
        ("ICAR", "ICAR Intrínseco (∑ uᵢ = 0, Q = D − W)", 1.0, g_icar["logll"], k + 2, eps_icar, u_icar, g_icar["beta"], g_icar["se"], mi_icar, mp_icar, "Singular (∑ uᵢ = 0)"),
        ("LEROUX", "Leroux CAR (λ(D − W) + (1 − λ)I)", lam_ler_hat, g_ler["logll"], k + 3, eps_ler, u_ler, g_ler["beta"], g_ler["se"], mi_ler, mp_ler, f"λ = {lam_ler_hat:.3f}"),
        ("BYM", "BYM (ICAR estructurado + IID)", phi_struct, g_bym["logll"], k + 3, v_bym, u_bym, g_bym["beta"], g_bym["se"], mi_bym, mp_bym, f"φ_struct = {phi_struct * 100:.1f} %"),
    ]
    for mkey, mlbl, param_v, ll_v, df_p, res_eps, u_lat, b_v, se_v, mi_v, mp_v, desc_p in configs:
        aic_v = -2.0 * ll_v + 2.0 * df_p
        bic_v = -2.0 * ll_v + df_p * math.log(n)
        r2_v, rmse_v = _r2_rmse(res_eps)
        pred_v = y - res_eps
        models[mkey] = {
            "key": mkey,
            "label": mlbl,
            "spatial_param": safe_float(param_v, 0.0, 4),
            "param_desc": desc_p,
            "logll": safe_float(ll_v, 0.0, 2),
            "aic": safe_float(aic_v, 0.0, 2),
            "bic": safe_float(bic_v, 0.0, 2),
            "r2_fit": r2_v,
            "rmse_fit": rmse_v,
            "moran_resid_i": mi_v,
            "moran_resid_p": mp_v,
            "coefficients": _pack_coefs(b_v, se_v),
            "pred": [safe_float(v, 0.0, 3) for v in pred_v.tolist()],
            "latent_u": [safe_float(v, 0.0, 4) for v in u_lat.tolist()],
            "resid_unstruct": [safe_float(v, 0.0, 4) for v in res_eps.tolist()],
        }

    tournament = [
        {k_f: models[mk][k_f] for k_f in ["key", "label", "param_desc", "logll", "aic", "bic", "r2_fit", "rmse_fit", "moran_resid_i", "moran_resid_p"]}
        for mk in ["IID", "PROPER_CAR", "ICAR", "LEROUX", "BYM"]
    ]
    best_car = min(tournament, key=lambda r: r["aic"])["key"]

    moran_sequence = [
        {
            "key": mk,
            "label": models[mk]["label"],
            "moran_i": models[mk]["moran_resid_i"],
            "p_val": models[mk]["moran_resid_p"],
        }
        for mk in ["IID", "PROPER_CAR", "ICAR", "LEROUX", "BYM"]
    ]

    macros = cell_df["macroregion"].to_numpy()
    macro_order = sorted(np.unique(macros).tolist())
    resid_boxplots_by_macro = {
        "iid": [_box_stats(ols_res.resid[macros == m], str(m)) for m in macro_order if np.sum(macros == m) >= 3],
        "bym": [_box_stats(v_bym[macros == m], str(m)) for m in macro_order if np.sum(macros == m) >= 3],
    }

    return {
        "best_aic_model": best_car,
        "rho_car": safe_float(rho_car_hat, 0.0, 4),
        "leroux_lambda": safe_float(lam_ler_hat, 0.0, 4),
        "leroux_profile": leroux_profile,
        "bym_var_structured": safe_float(var_u_emp, 0.0, 4),
        "bym_var_unstructured": safe_float(var_v_emp, 0.0, 4),
        "bym_struct_share_pct": safe_float(100.0 * phi_struct, 0.0, 1),
        "moran_sequence": moran_sequence,
        "resid_boxplots_by_macro": resid_boxplots_by_macro,
        "tournament": tournament,
        "models": models,
    }


def _compute_matrix_structure(base: dict[str, Any]) -> dict[str, Any]:
    """Compare dense SAR covariance Sigma = (I - rho W)^-1 (I - rho W)^-T vs sparse CAR precision Q = D - W on 24 departments."""
    w_q_dep, _ = base["dept_weights"]["suite"]["queen"]
    W_dep = w_q_dep.full()[0]
    W_bin_dep = (W_dep > 0).astype(float)
    D_dep = np.diag(W_bin_dep.sum(axis=1))
    Q_dep = D_dep - W_bin_dep

    rho_ex = 0.60
    A_inv = np.linalg.inv(np.eye(len(W_dep)) - rho_ex * W_dep)
    Sigma_sar = A_inv @ A_inv.T
    # Normalize diagonal to 1 for clear heatmap visual
    d_sig = np.sqrt(np.maximum(np.diag(Sigma_sar), 1e-8))
    Corr_sar = (Sigma_sar / d_sig[:, None]) / d_sig[None, :]

    n_sq = len(W_dep) * len(W_dep)
    sar_pct_nz = 100.0 * float(np.sum(np.abs(Corr_sar) > 1e-4)) / n_sq
    car_pct_nz = 100.0 * float(np.sum(np.abs(Q_dep) > 1e-4)) / n_sq

    return {
        "n_units": len(W_dep),
        "labels": [str(r["department"]) for r in base["deps_rows"]],
        "sar_pct_nonzero": safe_float(sar_pct_nz, 100.0, 1),
        "car_pct_nonzero": safe_float(car_pct_nz, 20.0, 1),
        "sigma_sar_corr": [[safe_float(v, 0.0, 3) for v in row] for row in Corr_sar.tolist()],
        "q_car_precision": [[safe_float(v, 0.0, 1) for v in row] for row in Q_dep.tolist()],
    }


def main() -> int:
    t0 = time.perf_counter()
    print("[areal_dependence] Building shared areal base...")
    base = build_areal_base(cell_km=20)
    aggs = load_or_build_mask_aggregations(base, force=False)
    w_queen, _ = base["grid_weights"]["suite"]["queen"]
    w_queen.transform = "r"
    W = w_queen.full()[0]
    W_bin = (W > 0).astype(float)
    np.fill_diagonal(W_bin, 0.0)
    W_bin = np.maximum(W_bin, W_bin.T)  # guarantee exact symmetry for Q = D - W
    D_mat = np.diag(W_bin.sum(axis=1))
    Q_lap = D_mat - W_bin

    print("[areal_dependence] Precomputing eigendecompositions of W and Q = D - W (n=775)...")
    eig_w = np.linalg.eigvals(W)
    evals_q, evecs_q = np.linalg.eigh(Q_lap)

    # Identify 3 fixed geographic anchor cells for shock propagation simulation
    grid_rows = base["grid_rows"]
    targets = [
        ("choco", "Pacífico–Chocó (Quibdó)", 4605.0, 2180.0),
        ("uraba", "Urabá–Córdoba (Montería)", 4675.0, 2495.0),
        ("aburra", "Andes–Valle de Aburrá (Medellín)", 4715.0, 2245.0),
    ]
    anchors = []
    for key, lbl, tx, ty in targets:
        best_i = min(range(len(grid_rows)), key=lambda i: (grid_rows[i]["x_km"] - tx) ** 2 + (grid_rows[i]["y_km"] - ty) ** 2)
        anchors.append(
            {
                "key": key,
                "label": lbl,
                "idx": best_i,
                "cell_id": grid_rows[best_i]["cell_id"],
                "x_km": grid_rows[best_i]["x_km"],
                "y_km": grid_rows[best_i]["y_km"],
            }
        )

    matrix_structure = _compute_matrix_structure(base)
    patterns_out: dict[str, Any] = {}
    summary_rows: list[dict[str, Any]] = []

    for ds_id in DATASET_IDS:
        t_ds = time.perf_counter()
        agg = aggs[ds_id]
        cell_df = agg["cell_df"]

        resp_map: dict[str, Any] = {}
        for rkey, rlabel, rcol in [
            ("log_cov", "Cobertura logarítmica de máscaras ln(C_i + 1)", "log_cov"),
            ("mean_max_pp", "Intensidad max_pp ponderada por área de máscara (mm/h)", "mean_max_pp"),
        ]:
            y = cell_df[rcol].to_numpy(float)
            cap17 = _fit_cap17_sar_family(cell_df, y, w_queen, W, eig_w, anchors)
            cap18 = _fit_cap18_car_models(cell_df, y, w_queen, W_bin, D_mat, evals_q, evecs_q)
            resp_map[rkey] = {
                "key": rkey,
                "label": rlabel,
                "cap17_sar": cap17,
                "cap18_car": cap18,
            }

        p_lr = resp_map["log_cov"]
        sar_m = p_lr["cap17_sar"]["models"]["SAR"]
        sdm_m = p_lr["cap17_sar"]["models"]["SDM"]
        bym_m = p_lr["cap18_car"]["models"]["BYM"]
        summary_rows.append(
            {
                "dataset": ds_id,
                "sar_rho": sar_m["rho"],
                "sar_aic": sar_m["aic"],
                "sdm_aic": sdm_m["aic"],
                "best_sar_model": p_lr["cap17_sar"]["best_aic_model"],
                "car_rho": p_lr["cap18_car"]["rho_car"],
                "leroux_lambda": p_lr["cap18_car"]["leroux_lambda"],
                "bym_aic": bym_m["aic"],
                "bym_struct_pct": p_lr["cap18_car"]["bym_struct_share_pct"],
                "best_car_model": p_lr["cap18_car"]["best_aic_model"],
            }
        )
        patterns_out[ds_id] = {"responses": resp_map}
        print(
            f"  [areal_dependence] {ds_id}: SAR rho={sar_m['rho']:.3f} (best={p_lr['cap17_sar']['best_aic_model']}), "
            f"Leroux λ={p_lr['cap18_car']['leroux_lambda']:.3f}, BYM struct={p_lr['cap18_car']['bym_struct_share_pct']:.1f}% "
            f"({time.perf_counter()-t_ds:.2f}s)"
        )

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "cell_size_km": 20,
        "matrix_structure": matrix_structure,
        "anchors": anchors,
        "all_datasets_summary": summary_rows,
        "patterns": patterns_out,
    }
    assert_all_finite(payload)

    AREAL_DIR.mkdir(parents=True, exist_ok=True)
    out_path = AREAL_DIR / "areal_dependence.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[areal_dependence] Wrote {out_path} ({out_path.stat().st_size:,} bytes) in {time.perf_counter()-t0:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
