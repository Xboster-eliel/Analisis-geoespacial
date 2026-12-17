"""Compute Tema 3 Gaussian Processes bundle (Chapters 22-23: Foundations, Kernels, Equivalence, GPC & LGCP).

Implements exact float64 Cholesky GP regression with analytical LML gradients across 8 kernels,
posterior Cholesky transect sampling, Rasmussen-Williams exact LOO, length-scale/noise diagnostics,
exact algebraic GP <-> Kriging equivalence, unified CV tournament (paired with Chapter 21 folds),
Laplace GP Classification (GPC), and Laplace Log-Gaussian Cox Process (LGCP) on the 775-cell grid.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import linalg, optimize, stats
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
import shapely
from shapely import contains_xy
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from sklearn.metrics import brier_score_loss, log_loss, r2_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import compute_surface_kriging as csk

REPO_ROOT = csk.REPO_ROOT
DATA_DIR = csk.DATA_DIR
SURFACE_DIR = csk.SURFACE_DIR
BOUNDARIES_DIR = csk.BOUNDARIES_DIR
DATASET_IDS = csk.DATASET_IDS
SEED = csk.SEED
TARGET_BOUNDS_KM = csk.TARGET_BOUNDS_KM
GRID_NX = csk.GRID_NX
GRID_NY = csk.GRID_NY

KERNEL_SPECS = [
    ("rbf", "RBF (Gaussiano / Squared Exp.)", "isotropico_2d"),
    ("matern05", "Matérn ν=0.5 (Exponencial)", "isotropico_2d"),
    ("matern15", "Matérn ν=1.5", "isotropico_2d"),
    ("matern25", "Matérn ν=2.5", "isotropico_2d"),
    ("rq", "Rational Quadratic (multiescala)", "isotropico_2d"),
    ("rbf_linear", "RBF + Lineal (DotProduct)", "compuesto_2d"),
    ("matern15_ard", "Matérn ν=1.5 ARD (ℓx, ℓy)", "ard_2d"),
    ("matern15_phys_ard", "Matérn ν=1.5 Espacio + Fisiografía ARD", "ard_4d"),
]


def _cholesky_psd(K: np.ndarray, base_jitter: float = 1e-7) -> tuple[np.ndarray, bool]:
    """Cholesky factorization returning lower-triangular L with adaptive jitter only if needed."""
    n = K.shape[0]
    try:
        return linalg.cholesky(K, lower=True, check_finite=False), True
    except linalg.LinAlgError:
        pass
    for mult in (base_jitter, base_jitter * 100.0, base_jitter * 1e4, base_jitter * 1e6):
        try:
            K_reg = K.copy()
            K_reg[np.diag_indices(n)] += mult
            return linalg.cholesky(K_reg, lower=True, check_finite=False), True
        except linalg.LinAlgError:
            continue
    vals, vecs = linalg.eigh(K, check_finite=False)
    vals_clipped = np.maximum(vals, 1e-6)
    K_psd = (vecs * vals_clipped) @ vecs.T
    return linalg.cholesky(K_psd, lower=True, check_finite=False), False


def _prepare_kernel_cache(
    coords_km: np.ndarray,
    phys_std: np.ndarray,
    coords_std: np.ndarray,
) -> dict[str, Any]:
    """Precompute pairwise distance blocks once per training set for fast exact optimization."""
    dx = coords_km[:, 0:1] - coords_km[:, 0:1].T
    dy = coords_km[:, 1:2] - coords_km[:, 1:2].T
    dx2 = dx * dx
    dy2 = dy * dy
    d2 = dx2 + dy2
    dist = np.sqrt(d2)
    phys_d2 = [
        (phys_std[:, m : m + 1] - phys_std[:, m : m + 1].T) ** 2
        for m in range(phys_std.shape[1])
    ]
    lin_dot = coords_std @ coords_std.T
    return {
        "n": coords_km.shape[0],
        "dist": dist,
        "d2": d2,
        "dx2": dx2,
        "dy2": dy2,
        "phys_d2": phys_d2,
        "lin_dot": lin_dot,
    }


def _eval_kernel_and_grads(
    spec: str,
    cache: dict[str, Any],
    log_theta: np.ndarray,
    compute_grad: bool = True,
) -> tuple[np.ndarray, float, list[np.ndarray]]:
    """Evaluate K_f (noise-free), noise_var, and analytical derivatives wrt log_theta."""
    n = cache["n"]
    sf2 = float(np.exp(log_theta[0]))

    if spec == "rbf":
        ell = float(np.exp(log_theta[1]))
        sn2 = float(np.exp(log_theta[2]))
        scaled_d2 = cache["d2"] / (ell * ell)
        K_f = sf2 * np.exp(-0.5 * scaled_d2)
        if not compute_grad:
            return K_f, sn2, []
        return K_f, sn2, [K_f, K_f * scaled_d2]

    if spec == "matern05":
        ell = float(np.exp(log_theta[1]))
        sn2 = float(np.exp(log_theta[2]))
        u = cache["dist"] / ell
        K_f = sf2 * np.exp(-u)
        if not compute_grad:
            return K_f, sn2, []
        return K_f, sn2, [K_f, K_f * u]

    if spec == "matern15":
        ell = float(np.exp(log_theta[1]))
        sn2 = float(np.exp(log_theta[2]))
        u = math.sqrt(3.0) * cache["dist"] / ell
        e_u = np.exp(-u)
        K_f = sf2 * (1.0 + u) * e_u
        if not compute_grad:
            return K_f, sn2, []
        return K_f, sn2, [K_f, sf2 * (u * u) * e_u]

    if spec == "matern25":
        ell = float(np.exp(log_theta[1]))
        sn2 = float(np.exp(log_theta[2]))
        u = math.sqrt(5.0) * cache["dist"] / ell
        e_u = np.exp(-u)
        K_f = sf2 * (1.0 + u + (1.0 / 3.0) * (u * u)) * e_u
        if not compute_grad:
            return K_f, sn2, []
        return K_f, sn2, [K_f, sf2 * (1.0 / 3.0) * (u * u) * (1.0 + u) * e_u]

    if spec == "rq":
        ell = float(np.exp(log_theta[1]))
        alpha = float(np.exp(log_theta[2]))
        sn2 = float(np.exp(log_theta[3]))
        r2_l2 = cache["d2"] / (ell * ell)
        base = 1.0 + r2_l2 / (2.0 * alpha)
        K_f = sf2 * np.power(base, -alpha)
        if not compute_grad:
            return K_f, sn2, []
        d_ell = K_f * (r2_l2 / base)
        d_alpha = K_f * (-alpha * np.log(base) + r2_l2 / (2.0 * base))
        return K_f, sn2, [K_f, d_ell, d_alpha]

    if spec == "rbf_linear":
        ell = float(np.exp(log_theta[1]))
        slin2 = float(np.exp(log_theta[2]))
        s0_sq = float(np.exp(log_theta[3]))
        sn2 = float(np.exp(log_theta[4]))
        scaled_d2 = cache["d2"] / (ell * ell)
        K_rbf = sf2 * np.exp(-0.5 * scaled_d2)
        K_lin = slin2 * (cache["lin_dot"] + s0_sq)
        K_f = K_rbf + K_lin
        if not compute_grad:
            return K_f, sn2, []
        d_s0 = np.full((n, n), slin2 * s0_sq, dtype=float)
        return K_f, sn2, [K_rbf, K_rbf * scaled_d2, K_lin, d_s0]

    if spec == "matern15_ard":
        lx = float(np.exp(log_theta[1]))
        ly = float(np.exp(log_theta[2]))
        sn2 = float(np.exp(log_theta[3]))
        sx = cache["dx2"] / (lx * lx)
        sy = cache["dy2"] / (ly * ly)
        u = np.sqrt(3.0 * (sx + sy))
        e_u = np.exp(-u)
        K_f = sf2 * (1.0 + u) * e_u
        if not compute_grad:
            return K_f, sn2, []
        common = sf2 * 3.0 * e_u
        return K_f, sn2, [K_f, common * sx, common * sy]

    if spec == "matern15_phys_ard":
        ls = np.exp(log_theta[1:5])
        sn2 = float(np.exp(log_theta[5]))
        scaled_terms = [cache["phys_d2"][m] / (ls[m] * ls[m]) for m in range(4)]
        u = np.sqrt(3.0 * sum(scaled_terms))
        e_u = np.exp(-u)
        K_f = sf2 * (1.0 + u) * e_u
        if not compute_grad:
            return K_f, sn2, []
        common = sf2 * 3.0 * e_u
        return K_f, sn2, [K_f] + [common * st for st in scaled_terms]

    raise ValueError(f"Unknown GP kernel spec: {spec}")


def _eval_kernel_cross(
    spec: str,
    X_tr_km: np.ndarray,
    X_q_km: np.ndarray,
    X_tr_phys: np.ndarray,
    X_q_phys: np.ndarray,
    X_tr_std: np.ndarray,
    X_q_std: np.ndarray,
    log_theta: np.ndarray,
) -> np.ndarray:
    """Evaluate exact cross-covariance matrix K(X_train, X_query)."""
    sf2 = float(np.exp(log_theta[0]))

    if spec in ("rbf", "matern05", "matern15", "matern25", "rq", "rbf_linear"):
        dist = cdist(X_tr_km, X_q_km)
        ell = float(np.exp(log_theta[1]))
        if spec == "rbf":
            return sf2 * np.exp(-0.5 * (dist / ell) ** 2)
        if spec == "matern05":
            return sf2 * np.exp(-dist / ell)
        if spec == "matern15":
            u = math.sqrt(3.0) * dist / ell
            return sf2 * (1.0 + u) * np.exp(-u)
        if spec == "matern25":
            u = math.sqrt(5.0) * dist / ell
            return sf2 * (1.0 + u + (1.0 / 3.0) * u * u) * np.exp(-u)
        if spec == "rq":
            alpha = float(np.exp(log_theta[2]))
            return sf2 * np.power(1.0 + (dist * dist) / (2.0 * alpha * ell * ell), -alpha)
        slin2 = float(np.exp(log_theta[2]))
        s0_sq = float(np.exp(log_theta[3]))
        return sf2 * np.exp(-0.5 * (dist / ell) ** 2) + slin2 * ((X_tr_std @ X_q_std.T) + s0_sq)

    if spec == "matern15_ard":
        lx, ly = float(np.exp(log_theta[1])), float(np.exp(log_theta[2]))
        u = math.sqrt(3.0) * cdist(X_tr_km / np.array([lx, ly]), X_q_km / np.array([lx, ly]))
        return sf2 * (1.0 + u) * np.exp(-u)

    if spec == "matern15_phys_ard":
        ls = np.exp(log_theta[1:5])
        u = math.sqrt(3.0) * cdist(X_tr_phys / ls[None, :], X_q_phys / ls[None, :])
        return sf2 * (1.0 + u) * np.exp(-u)

    raise ValueError(f"Unknown GP kernel spec: {spec}")


def _eval_kernel_diag(spec: str, n_q: int, X_q_std: np.ndarray, log_theta: np.ndarray) -> np.ndarray:
    """Evaluate exact prior marginal variance diag(K(X_q, X_q)) without building dense K_**."""
    sf2 = float(np.exp(log_theta[0]))
    if spec == "rbf_linear":
        slin2 = float(np.exp(log_theta[2]))
        s0_sq = float(np.exp(log_theta[3]))
        return sf2 + slin2 * (np.sum(X_q_std * X_q_std, axis=1) + s0_sq)
    return np.full(n_q, sf2, dtype=float)


def _initial_and_bounds(
    spec: str,
    sample_var: float,
    vario_range_km: float,
    nugget_hint: float,
) -> tuple[list[np.ndarray], list[tuple[float, float]]]:
    """Return sensible multi-start initial log_theta guesses and L-BFGS-B bounds."""
    s_var = max(sample_var, 1e-2)
    sig0 = max(s_var * 0.65, 1e-2)
    sn0 = max(min(nugget_hint, s_var * 0.85), s_var * 0.10, 1e-2)
    ell0 = float(np.clip(vario_range_km * 0.45, 25.0, 220.0))

    b_sf = (math.log(max(s_var * 0.02, 1e-4)), math.log(s_var * 6.0))
    b_sn = (math.log(max(s_var * 0.005, 1e-4)), math.log(s_var * 3.0))
    b_lkm = (math.log(5.0), math.log(650.0))
    b_lstd = (math.log(0.08), math.log(12.0))

    if spec in ("rbf", "matern05", "matern15", "matern25"):
        starts = [
            np.log([sig0, ell0, sn0]),
            np.log([s_var * 0.35, max(20.0, ell0 * 0.4), max(s_var * 0.55, 0.05)]),
        ]
        return starts, [b_sf, b_lkm, b_sn]

    if spec == "rq":
        starts = [
            np.log([sig0, ell0, 1.5, sn0]),
            np.log([s_var * 0.4, max(25.0, ell0 * 0.5), 0.35, max(s_var * 0.5, 0.05)]),
        ]
        return starts, [b_sf, b_lkm, (math.log(0.05), math.log(50.0)), b_sn]

    if spec == "rbf_linear":
        starts = [
            np.log([sig0, ell0, max(s_var * 0.15, 1e-2), 1.0, sn0]),
        ]
        b_lin = (math.log(1e-4), math.log(s_var * 4.0))
        b_s0 = (math.log(1e-3), math.log(20.0))
        return starts, [b_sf, b_lkm, b_lin, b_s0, b_sn]

    if spec == "matern15_ard":
        starts = [
            np.log([sig0, ell0, ell0, sn0]),
            np.log([s_var * 0.4, 40.0, 90.0, max(s_var * 0.5, 0.05)]),
        ]
        return starts, [b_sf, b_lkm, b_lkm, b_sn]

    if spec == "matern15_phys_ard":
        starts = [
            np.log([sig0, 0.7, 0.7, 0.9, 1.5, sn0]),
            np.log([s_var * 0.4, 0.35, 0.45, 0.6, 1.0, max(s_var * 0.5, 0.05)]),
        ]
        return starts, [b_sf, b_lstd, b_lstd, b_lstd, b_lstd, b_sn]

    raise ValueError(spec)


def _lml_and_grad(
    spec: str,
    cache: dict[str, Any],
    y_c: np.ndarray,
    log_theta: np.ndarray,
    need_grad: bool = True,
) -> tuple[float, float, float, float, np.ndarray, np.ndarray]:
    """Compute exact GP marginal log-likelihood decomposition and analytical gradient."""
    n = cache["n"]
    K_f, sn2, dK_list = _eval_kernel_and_grads(spec, cache, log_theta, compute_grad=need_grad)
    K_y = K_f.copy()
    K_y[np.diag_indices(n)] += sn2
    L, _ = _cholesky_psd(K_y)
    alpha = linalg.cho_solve((L, True), y_c, check_finite=False)
    data_fit = -0.5 * float(np.dot(y_c, alpha))
    complexity = -float(np.sum(np.log(np.diag(L))))
    const_term = -0.5 * n * math.log(2.0 * math.pi)
    lml = data_fit + complexity + const_term

    if not need_grad:
        return lml, data_fit, complexity, const_term, L, np.empty(0)

    K_inv, info = linalg.lapack.dpotri(L, lower=1)
    if info == 0:
        K_inv = np.tril(K_inv) + np.tril(K_inv, -1).T
    else:
        K_inv = linalg.cho_solve((L, True), np.eye(n, dtype=float), check_finite=False)
    W_mat = np.outer(alpha, alpha) - K_inv
    grads = [0.5 * float(np.dot(W_mat.ravel(), dK.ravel())) for dK in dK_list]
    grad_sn2 = 0.5 * sn2 * float(np.trace(W_mat))
    grads.append(grad_sn2)
    return lml, data_fit, complexity, const_term, L, np.asarray(grads, dtype=float)


def fit_exact_gp(
    spec: str,
    cache: dict[str, Any],
    y: np.ndarray,
    sample_var: float,
    vario_range_km: float,
    nugget_hint: float,
    starts_override: list[np.ndarray] | None = None,
    sub_cache: dict[str, Any] | None = None,
    y_sub: np.ndarray | None = None,
    maxiter: int = 12,
    compute_loo: bool = True,
) -> dict[str, Any]:
    """Optimize GP hyperparameters via exact L-BFGS-B on LML + Rasmussen-Williams LOO."""
    y_mean = float(np.mean(y))
    y_c = y - y_mean
    starts, bounds = _initial_and_bounds(spec, sample_var, vario_range_km, nugget_hint)
    if starts_override is not None:
        starts = [np.clip(s, [b[0] for b in bounds], [b[1] for b in bounds]) for s in starts_override]
    elif sub_cache is not None and y_sub is not None:
        y_sub_c = y_sub - float(np.mean(y_sub))
        best_sub_lml = -1e18
        best_sub_th = starts[0]
        for s0 in starts:
            def sub_obj(th: np.ndarray) -> tuple[float, np.ndarray]:
                lml, _, _, _, _, gr = _lml_and_grad(spec, sub_cache, y_sub_c, th, need_grad=True)
                return -lml, -gr

            res_s = optimize.minimize(
                sub_obj, s0, method="L-BFGS-B", jac=True, bounds=bounds,
                options={"maxiter": 25, "ftol": 1e-6},
            )
            val_s = -float(res_s.fun)
            if np.isfinite(val_s) and val_s > best_sub_lml:
                best_sub_lml = val_s
                best_sub_th = res_s.x.copy()
        starts = [np.clip(best_sub_th, [b[0] for b in bounds], [b[1] for b in bounds])]

    best_lml = -1e18
    best_theta = starts[0]

    for s0 in starts:
        def obj(th: np.ndarray) -> tuple[float, np.ndarray]:
            lml, _, _, _, _, gr = _lml_and_grad(spec, cache, y_c, th, need_grad=True)
            return -lml, -gr

        res = optimize.minimize(
            obj,
            s0,
            method="L-BFGS-B",
            jac=True,
            bounds=bounds,
            options={"maxiter": maxiter, "ftol": 1e-4},
        )
        val_lml = -float(res.fun)
        if np.isfinite(val_lml) and val_lml > best_lml:
            best_lml = val_lml
            best_theta = res.x.copy()

    lml, data_fit, comp_pen, const_t, L, _ = _lml_and_grad(spec, cache, y_c, best_theta, need_grad=False)
    alpha = linalg.cho_solve((L, True), y_c, check_finite=False)
    mu_loo = np.empty(0, dtype=float)
    var_loo = np.empty(0, dtype=float)
    if compute_loo:
        # Exact LOO predictive mean and variance (Rasmussen & Williams Eq. 5.12) via fast LAPACK dpotri
        n = cache["n"]
        Kinv, info = linalg.lapack.dpotri(L, lower=1)
        if info == 0:
            diag_Kinv = np.maximum(np.diag(Kinv), 1e-12)
        else:
            L_inv = linalg.solve_triangular(L, np.eye(n, dtype=float), lower=True, check_finite=False)
            diag_Kinv = np.maximum(np.sum(L_inv * L_inv, axis=0), 1e-12)
        var_loo = 1.0 / diag_Kinv
        mu_loo = y - (alpha / diag_Kinv)

    return {
        "spec": spec,
        "log_theta": best_theta,
        "y_mean": y_mean,
        "y_c": y_c,
        "L": L,
        "alpha": alpha,
        "lml": lml,
        "data_fit": data_fit,
        "complexity_penalty": comp_pen,
        "const_term": const_t,
        "mu_loo": mu_loo,
        "var_loo": var_loo,
    }


def predict_exact_gp(
    spec: str,
    fit_obj: dict[str, Any],
    X_tr_km: np.ndarray,
    X_q_km: np.ndarray,
    X_tr_phys: np.ndarray,
    X_q_phys: np.ndarray,
    X_tr_std: np.ndarray,
    X_q_std: np.ndarray,
    include_obs_noise: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Predict posterior mean and predictive variance at query coordinates."""
    log_theta = fit_obj["log_theta"]
    L = fit_obj["L"]
    alpha = fit_obj["alpha"]
    y_mean = fit_obj["y_mean"]

    K_s = _eval_kernel_cross(spec, X_tr_km, X_q_km, X_tr_phys, X_q_phys, X_tr_std, X_q_std, log_theta)
    mu_q = y_mean + (K_s.T @ alpha)

    V = linalg.solve_triangular(L, K_s, lower=True, check_finite=False)
    prior_diag = _eval_kernel_diag(spec, len(X_q_km), X_q_std, log_theta)
    var_f = np.maximum(0.0, prior_diag - np.sum(V * V, axis=0))
    sn2 = float(np.exp(log_theta[-1])) if include_obs_noise else 0.0
    var_q = np.maximum(1e-9, var_f + sn2)
    return mu_q, var_q


def eval_gp_cv_metrics(
    obs: np.ndarray,
    pred: np.ndarray,
    pred_var: np.ndarray | None = None,
) -> dict[str, Any]:
    """Compute unified Cap. 21 + GP probabilistic (NLPD) cross-validation metrics."""
    base = csk.eval_cv_metrics(obs, pred, pred_var)
    if pred_var is not None:
        v_safe = np.maximum(pred_var, 1e-6)
        nlpd = float(np.mean(0.5 * (np.log(2.0 * np.pi * v_safe) + ((obs - pred) ** 2) / v_safe)))
        base["nlpd"] = round(nlpd, 4)
    else:
        base["nlpd"] = None
    return base


def _extract_hyperparam_summary(spec: str, label: str, fit_obj: dict[str, Any], n: int) -> dict[str, Any]:
    th = np.exp(fit_obj["log_theta"])
    sf2 = float(th[0])
    sn2 = float(th[-1])
    k_p = len(th) + 1  # +1 for constant mean
    lml = float(fit_obj["lml"])
    aic_gp = 2.0 * k_p - 2.0 * lml
    bic_gp = k_p * math.log(max(n, 2)) - 2.0 * lml

    if spec in ("rbf", "matern05", "matern15", "matern25"):
        ls_vals = [float(th[1])]
        ls_label = f"{th[1]:.1f} km"
    elif spec == "rq":
        ls_vals = [float(th[1])]
        ls_label = f"{th[1]:.1f} km (α={th[2]:.2f})"
    elif spec == "rbf_linear":
        ls_vals = [float(th[1])]
        ls_label = f"{th[1]:.1f} km (+lin σ²={th[2]:.2f})"
    elif spec == "matern15_ard":
        ls_vals = [float(th[1]), float(th[2])]
        ls_label = f"ℓx={th[1]:.1f}, ℓy={th[2]:.1f} km"
    else:
        ls_vals = [float(v) for v in th[1:5]]
        ls_label = f"[{th[1]:.2f}, {th[2]:.2f}, {th[3]:.2f}, {th[4]:.2f}] std"

    return {
        "spec": spec,
        "label": label,
        "k_params": int(k_p),
        "signal_var": round(sf2, 4),
        "noise_var": round(sn2, 4),
        "snr": round(sf2 / max(sn2, 1e-9), 3),
        "length_scales": [round(v, 3) for v in ls_vals],
        "length_scale_summary": ls_label,
        "lml": round(lml, 2),
        "data_fit": round(float(fit_obj["data_fit"]), 2),
        "complexity_penalty": round(float(fit_obj["complexity_penalty"]), 2),
        "aic_gp": round(aic_gp, 2),
        "bic_gp": round(bic_gp, 2),
    }


def _compute_transect_with_train(
    win_km: Any,
    coords: np.ndarray,
    vals: np.ndarray,
    X_phys: np.ndarray,
    X_std: np.ndarray,
    phys_stats: dict[str, np.ndarray],
    std_stats: dict[str, np.ndarray],
    coast_union: Any,
    assign_mar_fn: Any,
    spec: str,
    fit_obj: dict[str, Any],
    seed: int,
) -> dict[str, Any]:
    """Compute exact full-covariance posterior mean, 95% band, and 10 Cholesky draws on W transect."""
    y_mid = float(np.median(coords[:, 1]))
    minx, _, maxx, _ = win_km.bounds
    xs_cand = np.linspace(minx + 12.0, maxx - 12.0, 100)
    inside = [float(x) for x in xs_cand if win_km.contains(Point(float(x), y_mid))]
    if len(inside) > 60:
        idx_k = np.linspace(0, len(inside) - 1, 60, dtype=int)
        xs_tr = np.array([inside[int(i)] for i in idx_k], dtype=float)
    else:
        xs_tr = np.array(inside, dtype=float)
    ys_tr = np.full_like(xs_tr, y_mid)
    q_km = np.column_stack([xs_tr, ys_tr])

    q_dcoast = np.array([Point(float(x), float(y)).distance(coast_union) for x, y in q_km], dtype=float)
    q_mar = np.array([assign_mar_fn(float(x), float(y))[1] for x, y in q_km], dtype=float)
    q_phys = (np.column_stack([q_km[:, 0], q_km[:, 1], q_dcoast, q_mar]) - phys_stats["mean"]) / phys_stats["std"]
    q_std = (q_km - std_stats["mean"]) / std_stats["std"]

    th = fit_obj["log_theta"]
    L = fit_obj["L"]
    alpha = fit_obj["alpha"]
    y_mean = fit_obj["y_mean"]

    K_tr_q = _eval_kernel_cross(spec, coords, q_km, X_phys, q_phys, X_std, q_std, th)
    K_qq = _eval_kernel_cross(spec, q_km, q_km, q_phys, q_phys, q_std, q_std, th)
    V = linalg.solve_triangular(L, K_tr_q, lower=True, check_finite=False)
    mu_star = y_mean + (K_tr_q.T @ alpha)
    Sigma_f = 0.5 * ((K_qq - V.T @ V) + (K_qq - V.T @ V).T)
    sn2 = float(np.exp(th[-1]))
    std_f = np.sqrt(np.maximum(np.diag(Sigma_f), 1e-8))
    std_y = np.sqrt(np.maximum(np.diag(Sigma_f) + sn2, 1e-8))

    L_post, _ = _cholesky_psd(Sigma_f + 1e-6 * np.eye(len(xs_tr)))
    rng_t = np.random.default_rng(seed)
    draws = mu_star[:, None] + L_post @ rng_t.normal(0.0, 1.0, size=(len(xs_tr), 10))

    band_mask = np.abs(coords[:, 1] - y_mid) <= 22.0
    obs_pts = [
        [round(float(coords[i, 0]), 2), round(float(vals[i]), 3)]
        for i in np.flatnonzero(band_mask)
    ]

    return {
        "y_mid_km": round(y_mid, 2),
        "kernel_spec": spec,
        "x_km": [round(float(x), 2) for x in xs_tr],
        "mean": [round(float(m), 3) for m in mu_star],
        "std_latent": [round(float(s), 3) for s in std_f],
        "std_pred": [round(float(s), 3) for s in std_y],
        "ci95_lo": [round(float(m - 1.96 * s), 3) for m, s in zip(mu_star, std_y)],
        "ci95_hi": [round(float(m + 1.96 * s), 3) for m, s in zip(mu_star, std_y)],
        "samples": [[round(float(v), 3) for v in draws[:, j]] for j in range(10)],
        "observed_band": obs_pts,
    }


def _compute_lml_and_noise_profiles(
    coords: np.ndarray,
    vals: np.ndarray,
    X_phys: np.ndarray,
    X_std: np.ndarray,
    matern15_fit: dict[str, Any],
    seed: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Replicate 15_GP pre[42-43] length-scale profile (LML vs train/test RMSE) + noise sweep."""
    n = len(vals)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    n_tr = int(0.8 * n)
    tr_idx, te_idx = perm[:n_tr], perm[n_tr:]
    y_tr, y_te = vals[tr_idx], vals[te_idx]
    m_tr = float(np.mean(y_tr))
    y_tr_c = y_tr - m_tr

    cache_tr = _prepare_kernel_cache(coords[tr_idx], X_phys[tr_idx], X_std[tr_idx])
    sf2_opt = float(np.exp(matern15_fit["log_theta"][0]))
    sn2_opt = float(np.exp(matern15_fit["log_theta"][2]))
    ell_opt = float(np.exp(matern15_fit["log_theta"][1]))

    grid_ells = np.geomspace(15.0, 350.0, 18)
    lml_profile = []
    for lv in grid_ells:
        th = np.log([sf2_opt, float(lv), sn2_opt])
        K_f_tr, sn_tr, _ = _eval_kernel_and_grads("matern15", cache_tr, th, compute_grad=False)
        K_y_tr = K_f_tr.copy()
        K_y_tr[np.diag_indices(n_tr)] += sn_tr
        L_sub, _ = _cholesky_psd(K_y_tr)
        alpha_s = linalg.cho_solve((L_sub, True), y_tr_c, check_finite=False)
        df = -0.5 * float(np.dot(y_tr_c, alpha_s))
        cp = -float(np.sum(np.log(np.diag(L_sub))))
        lml = df + cp - 0.5 * n_tr * math.log(2.0 * math.pi)
        p_tr = m_tr + (K_f_tr @ alpha_s)
        K_te_cross = _eval_kernel_cross(
            "matern15", coords[tr_idx], coords[te_idx],
            X_phys[tr_idx], X_phys[te_idx], X_std[tr_idx], X_std[te_idx], th,
        )
        p_te = m_tr + (K_te_cross.T @ alpha_s)
        lml_profile.append({
            "length_scale_km": round(float(lv), 2),
            "lml": round(float(lml), 2),
            "data_fit": round(float(df), 2),
            "complexity_penalty": round(float(cp), 2),
            "rmse_train": round(float(np.sqrt(np.mean((y_tr - p_tr) ** 2))), 4),
            "rmse_test": round(float(np.sqrt(np.mean((y_te - p_te) ** 2))), 4),
        })

    # Noise variance sweep on full Matérn 1.5 with exact LOO via fast dpotri
    cache_full = _prepare_kernel_cache(coords, X_phys, X_std)
    y_full_c = vals - float(np.mean(vals))
    noise_sweep = []
    for mult in (0.05, 0.25, 0.5, 1.0, 2.0, 4.0):
        sn_use = max(sn2_opt * mult, 1e-4)
        th_n = np.log([sf2_opt, ell_opt, sn_use])
        lml_n, _, _, _, L_n, _ = _lml_and_grad("matern15", cache_full, y_full_c, th_n, need_grad=False)
        al_n = linalg.cho_solve((L_n, True), y_full_c, check_finite=False)
        Kinv_n, info_n = linalg.lapack.dpotri(L_n, lower=1)
        if info_n == 0:
            dk = np.maximum(np.diag(Kinv_n), 1e-12)
        else:
            Linv = linalg.solve_triangular(L_n, np.eye(n, dtype=float), lower=True, check_finite=False)
            dk = np.maximum(np.sum(Linv * Linv, axis=0), 1e-12)
        v_loo = 1.0 / dk
        mu_loo = vals - (al_n / dk)
        mets = eval_gp_cv_metrics(vals, mu_loo, v_loo)
        noise_sweep.append({
            "noise_mult": mult,
            "noise_var": round(sn_use, 4),
            "lml": round(float(lml_n), 2),
            **mets,
        })

    return lml_profile, noise_sweep


def _gp_ok_fixed_params_loo(
    K_y: np.ndarray,
    vals: np.ndarray,
    prior_diag_total: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Exact GP with unknown constant mean (equivalent to Ordinary Kriging) LOO via augmented block matrix."""
    n = len(vals)
    # Solve block inverse on [K_y, 1; 1^T, 0] via Schur complement using K_y^-1: exact & O(n^3) once!
    L, _ = _cholesky_psd(K_y)
    K_inv = linalg.cho_solve((L, True), np.eye(n, dtype=float), check_finite=False)
    k_1 = np.sum(K_inv, axis=1)
    s_11 = float(np.sum(k_1))
    # Block inverse top-left B = K_inv - (k_1 k_1^T) / s_11  (exact!)
    B = K_inv - np.outer(k_1, k_1) / s_11
    b_y = B @ vals
    diag_b = np.maximum(np.diag(B), 1e-12)
    mu_loo = vals - (b_y / diag_b)
    # Note Kriging variance equals prior_diag_total - sigma_pred_sq; LOO precision formula: 1 / B_ii is exact!
    var_loo = 1.0 / diag_b
    return mu_loo, var_loo


def _compute_gp_kriging_equivalence(
    coords: np.ndarray,
    vals: np.ndarray,
    X_phys: np.ndarray,
    X_std: np.ndarray,
    grid_xy: np.ndarray,
    grid_mask_w: np.ndarray,
    krig_pat: dict[str, Any],
    best_gp_spec: str,
    best_gp_fit: dict[str, Any],
    grid_pred_gp_best: np.ndarray,
) -> dict[str, Any]:
    """Prove exact GP <-> Kriging algebraic identity at fixed parameters + contrast LML vs WLS."""
    vario_models = krig_pat["variography"]["models_raw"]
    g_fit = vario_models["gaussian"]
    e_fit = vario_models["exponential"]
    ok_best_fit = vario_models[krig_pat["variography"]["best_raw_model"]]

    n_pix = len(vals)
    rng_eq = np.random.default_rng(SEED + 77)
    perm_eq = rng_eq.permutation(n_pix)
    n_tr_eq = int(0.8 * n_pix)
    tr_eq, te_eq = perm_eq[:n_tr_eq], perm_eq[n_tr_eq:]
    c_tr, v_tr = coords[tr_eq], vals[tr_eq]
    c_te = coords[te_eq]
    d_tr = cdist(c_tr, c_tr)
    d_cr = cdist(c_tr, c_te)
    mu_tr = float(np.mean(v_tr))

    # 1. Exact single-factorization SK & OK vs GP on 80/20 real split + cross-check with csk batch (120 pts)
    # Note: csk uses practical range a where exp(-3*(r/a)^2) -> l = a / sqrt(6); and exp(-3*r/a) -> l = a / 3.
    c0_g, c1_g, a_g = float(g_fit["nugget"]), max(float(g_fit["partial_sill"]), 1e-3), float(g_fit["range_km"])
    ell_g = a_g / math.sqrt(6.0)

    def _equiv_pair_check(c0: float, c1: float, a_km: float, ell_km: float, is_exp: bool) -> dict[str, tuple[float, float, float]]:
        C_tr_f = c1 * (np.exp(-d_tr / ell_km) if is_exp else np.exp(-0.5 * (d_tr / ell_km) ** 2))
        C_cr = c1 * (np.exp(-d_cr / ell_km) if is_exp else np.exp(-0.5 * (d_cr / ell_km) ** 2))
        C_tr = C_tr_f.copy()
        C_tr[np.diag_indices(n_tr_eq)] += max(c0, 1e-7)
        L_eq, _ = _cholesky_psd(C_tr)
        # GP (fixed mean mu_tr) == SK(sk_mean=mu_tr)
        w_sk = linalg.cho_solve((L_eq, True), C_cr, check_finite=False)
        gp_sk_p = mu_tr + w_sk.T @ (v_tr - mu_tr)
        gp_sk_v = np.maximum(0.0, (c0 + c1) - np.sum(w_sk * C_cr, axis=0))
        # Direct SK covariance solve (explicit covariance C(0)=c0+c1 at diag)
        sk_p = mu_tr + C_cr.T @ linalg.cho_solve((L_eq, True), v_tr - mu_tr, check_finite=False)
        V_sk = linalg.solve_triangular(L_eq, C_cr, lower=True, check_finite=False)
        sk_v = np.maximum(0.0, (c0 + c1) - np.sum(V_sk * V_sk, axis=0))

        # GP (unknown constant mean via augmented [C_y, 1; 1^T, 0]) vs OK ([Gamma, 1; 1^T, 0])
        ones_tr = np.ones((n_tr_eq, 1), dtype=float)
        ones_te = np.ones((1, len(te_eq)), dtype=float)
        A_gp = np.block([[C_tr, ones_tr], [ones_tr.T, np.zeros((1, 1))]])
        rhs_gp = np.vstack([C_cr, ones_te])
        sol_gp = linalg.solve(A_gp, rhs_gp, check_finite=False)
        w_gok = sol_gp[:n_tr_eq, :]
        nu_gok = sol_gp[n_tr_eq, :]
        gp_ok_p = w_gok.T @ v_tr
        gp_ok_v = np.maximum(0.0, (c0 + c1) - np.sum(w_gok * C_cr, axis=0) - nu_gok)

        gam_tr = (c0 + c1) - C_tr_f
        gam_tr[np.diag_indices(n_tr_eq)] = -min(1e-7, max(1e-9, c0 * 1e-6))
        gam_cr = (c0 + c1) - C_cr
        A_ok = np.block([[gam_tr, ones_tr], [ones_tr.T, np.zeros((1, 1))]])
        rhs_ok = np.vstack([gam_cr, ones_te])
        sol_ok = linalg.solve(A_ok, rhs_ok, check_finite=False)
        w_ok = sol_ok[:n_tr_eq, :]
        mu_lag = sol_ok[n_tr_eq, :]
        ok_p = w_ok.T @ v_tr
        ok_v = np.maximum(0.0, np.sum(w_ok * gam_cr, axis=0) + mu_lag)

        # Cross-verify against csk.kriging_predict_batch on first 120 real pixels (exact 120-pt subset, k=120)
        k_chk = min(120, n_pix)
        c120, v120 = coords[:k_chk], vals[:k_chk]
        mod_nm = "exponential" if is_exp else "gaussian"
        csk_p, csk_v = csk.kriging_predict_batch(
            c120, v120, c120, "ok", mod_nm, c0, c1, a_km, k_max=k_chk - 1, exclude_self=True,
        )
        d120 = cdist(c120, c120)
        K120 = c1 * (np.exp(-d120 / ell_km) if is_exp else np.exp(-0.5 * (d120 / ell_km) ** 2)) + c0 * np.eye(k_chk)
        gp120_p, gp120_v = _gp_ok_fixed_params_loo(K120, v120, c0 + c1)

        return {
            "sk": (
                float(np.max(np.abs(sk_p - gp_sk_p))),
                float(np.max(np.abs(np.sqrt(sk_v) - np.sqrt(gp_sk_v)))),
                round(float(np.corrcoef(sk_p, gp_sk_p)[0, 1]), 7),
            ),
            "ok": (
                max(float(np.max(np.abs(ok_p - gp_ok_p))), float(np.max(np.abs(csk_p - gp120_p)))),
                max(float(np.max(np.abs(np.sqrt(ok_v) - np.sqrt(gp_ok_v)))), float(np.max(np.abs(np.sqrt(csk_v) - np.sqrt(gp120_v))))),
                round(float(np.corrcoef(ok_p, gp_ok_p)[0, 1]), 7),
            ),
        }

    chk_g = _equiv_pair_check(c0_g, c1_g, a_g, ell_g, is_exp=False)
    sk_diff_pred, sk_diff_std, sk_corr = chk_g["sk"]
    ok_diff_pred, ok_diff_std, ok_corr = chk_g["ok"]

    # 2. Fixed-param Exponential Kriging (OK) vs Matérn 0.5 GP (exp(-3r/a) -> l = a/3)
    c0_e, c1_e, a_e = float(e_fit["nugget"]), max(float(e_fit["partial_sill"]), 1e-3), float(e_fit["range_km"])
    ell_e = a_e / 3.0
    chk_e = _equiv_pair_check(c0_e, c1_e, a_e, ell_e, is_exp=True)
    exp_diff_pred, exp_diff_std, exp_corr = chk_e["ok"]

    # 3. Operational comparison: Best LML GP vs Cap. 21 WLS OK on 50x62 grid
    # Note: KdeGridData values are stored top_to_bottom while grid_xy is bottom_to_top; align via reshape!
    nx, ny = GRID_NX, GRID_NY
    ok_full_2d = np.array(
        [np.nan if v is None else float(v) for v in krig_pat["kriging"]["grids"]["OK"]["pred"]["values"]],
        dtype=float,
    ).reshape(ny, nx)[::-1, :].ravel()
    ok_inside = ok_full_2d[grid_mask_w]
    diff_inside = grid_pred_gp_best - ok_inside

    ok_lo_row = [r for r in krig_pat["kriging"]["cv_tournament"]["loocv"] if r["method"] == "OK"][0]
    gp_lo_mets = eval_gp_cv_metrics(vals, best_gp_fit["mu_loo"], best_gp_fit["var_loo"])
    th_b = np.exp(best_gp_fit["log_theta"])

    return {
        "fixed_param_checks": [
            {
                "pair": "RBF GP vs. Kriging Simple (Gaussiano)",
                "max_abs_diff_pred": float(f"{sk_diff_pred:.2e}"),
                "max_abs_diff_std": float(f"{sk_diff_std:.2e}"),
                "pearson_r": sk_corr,
                "params_used": f"C0={c0_g:.2f}, C1={c1_g:.2f}, a={a_g:.1f} km (ℓ={ell_g:.1f} km)",
            },
            {
                "pair": "RBF GP (media desc.) vs. Kriging Ordinario (Gaussiano)",
                "max_abs_diff_pred": float(f"{ok_diff_pred:.2e}"),
                "max_abs_diff_std": float(f"{ok_diff_std:.2e}"),
                "pearson_r": ok_corr,
                "params_used": f"C0={c0_g:.2f}, C1={c1_g:.2f}, a={a_g:.1f} km (ℓ={ell_g:.1f} km)",
            },
            {
                "pair": "Matérn ν=0.5 GP (media desc.) vs. Kriging Ordinario (Exponencial)",
                "max_abs_diff_pred": float(f"{exp_diff_pred:.2e}"),
                "max_abs_diff_std": float(f"{exp_diff_std:.2e}"),
                "pearson_r": exp_corr,
                "params_used": f"C0={c0_e:.2f}, C1={c1_e:.2f}, a={a_e:.1f} km (ℓ={ell_e:.1f} km)",
            },
        ],
        "operational_contrast": {
            "gp_best_spec": best_gp_spec,
            "gp_signal_var": round(float(th_b[0]), 3),
            "gp_noise_var": round(float(th_b[-1]), 3),
            "gp_rmse_loocv": gp_lo_mets["rmse"],
            "gp_nlpd_loocv": gp_lo_mets["nlpd"],
            "gp_msdr_loocv": gp_lo_mets["msdr"],
            "ok_vario_model": ok_best_fit["model"],
            "ok_partial_sill": round(float(ok_best_fit["partial_sill"]), 3),
            "ok_nugget": round(float(ok_best_fit["nugget"]), 3),
            "ok_range_km": round(float(ok_best_fit["range_km"]), 2),
            "ok_rmse_loocv": ok_lo_row["rmse"],
            "ok_msdr_loocv": ok_lo_row["msdr"],
            "grid_mean_abs_diff": round(float(np.mean(np.abs(diff_inside))), 3),
            "grid_max_abs_diff": round(float(np.max(np.abs(diff_inside))), 3),
            "grid_pearson_r": round(float(np.corrcoef(grid_pred_gp_best, ok_inside)[0, 1]), 4),
        },
        "diff_grid": csk.grid_payload(
            "gp_minus_ok",
            "Diferencia operacional GP (LML) − OK (WLS)",
            "mm/h",
            diff_inside,
            grid_mask_w,
        ),
    }


def _fit_and_eval_gpc_laplace(
    X_phys: np.ndarray,
    vals: np.ndarray,
    grid_phys: np.ndarray,
    grid_mask_w: np.ndarray,
    phys_stats: dict[str, np.ndarray],
    seed: int,
) -> dict[str, Any]:
    """Laplace-approximated Gaussian Process Classification (Bernoulli logit) on extreme events >= P75."""
    p75_thr = float(np.percentile(vals, 75.0))
    y_bin = (vals >= p75_thr).astype(float)
    base_rate = float(np.mean(y_bin))

    # Standardized covariates [x_s, y_s, d_costa_s, mar_s] already in X_phys
    # Optimize isotropic Matérn 1.5 amplitude & scale over standardized 4D features via Laplace LML
    dist_4d = cdist(X_phys, X_phys)

    def _laplace_gpc_solve(K: np.ndarray, y: np.ndarray, max_newton: int = 12) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
        n_c = len(y)
        f = np.zeros(n_c, dtype=float)
        L_b = np.eye(n_c)
        W_sqrt = np.zeros(n_c)
        for _ in range(max_newton):
            pi_vec = 1.0 / (1.0 + np.exp(-np.clip(f, -20.0, 20.0)))
            W = np.maximum(pi_vec * (1.0 - pi_vec), 1e-8)
            W_sqrt = np.sqrt(W)
            B = (W_sqrt[:, None] * K) * W_sqrt[None, :]
            B[np.diag_indices(n_c)] += 1.0
            L_b, _ = _cholesky_psd(B)
            b_vec = W * f + (y - pi_vec)
            # Standard Rasmussen Alg 3.1 updates
            Kb = K @ b_vec
            w_kb = W_sqrt * Kb
            temp = linalg.cho_solve((L_b, True), w_kb, check_finite=False)
            a_vec = b_vec - W_sqrt * temp
            f_new = K @ a_vec
            if np.max(np.abs(f_new - f)) < 1e-5:
                f = f_new
                break
            f = f_new
        pi_vec = 1.0 / (1.0 + np.exp(-np.clip(f, -20.0, 20.0)))
        W = np.maximum(pi_vec * (1.0 - pi_vec), 1e-8)
        W_sqrt = np.sqrt(W)
        B = (W_sqrt[:, None] * K) * W_sqrt[None, :]
        B[np.diag_indices(n_c)] += 1.0
        L_b, _ = _cholesky_psd(B)
        ll_lik = float(np.sum(y * np.log(np.clip(pi_vec, 1e-12, 1.0)) + (1.0 - y) * np.log(np.clip(1.0 - pi_vec, 1e-12, 1.0))))
        # f^T K^-1 f = a^T f because K^-1 f = a at stationary point
        grad_log_lik = y - pi_vec
        a_final = grad_log_lik  # K a = f -> a^T f = (y - pi)^T f
        log_q = -0.5 * float(np.dot(a_final, f)) + ll_lik - float(np.sum(np.log(np.diag(L_b))))
        return f, W_sqrt, L_b, log_q

    def _laplace_gpc_predict(
        X_tr: np.ndarray,
        y_tr: np.ndarray,
        f_tr: np.ndarray,
        W_sqrt: np.ndarray,
        L_b: np.ndarray,
        X_te: np.ndarray,
        sf2: float,
        ell_gpc: float,
    ) -> np.ndarray:
        u_cross = math.sqrt(3.0) * cdist(X_tr, X_te) / ell_gpc
        K_s = sf2 * (1.0 + u_cross) * np.exp(-u_cross)
        pi_tr = 1.0 / (1.0 + np.exp(-np.clip(f_tr, -20.0, 20.0)))
        mu_s = K_s.T @ (y_tr - pi_tr)
        V_s = linalg.solve_triangular(L_b, W_sqrt[:, None] * K_s, lower=True, check_finite=False)
        var_s = np.maximum(1e-7, sf2 - np.sum(V_s * V_s, axis=0))
        kappa = 1.0 / np.sqrt(1.0 + math.pi * var_s / 8.0)
        return np.clip(1.0 / (1.0 + np.exp(-np.clip(kappa * mu_s, -20.0, 20.0))), 1e-6, 1.0 - 1e-6)

    # Tune GPC hyperparameters cleanly on a stratified 450-pixel subsample (<0.4s), then run full-n Laplace
    rng_gpc = np.random.default_rng(seed + 11)
    idx_pos = np.flatnonzero(y_bin > 0.5)
    idx_neg = np.flatnonzero(y_bin <= 0.5)
    n_p_sub = min(len(idx_pos), int(round(450 * len(idx_pos) / len(vals))))
    n_n_sub = min(len(idx_neg), 450 - n_p_sub)
    sub_gpc = np.concatenate([
        rng_gpc.choice(idx_pos, size=n_p_sub, replace=False),
        rng_gpc.choice(idx_neg, size=n_n_sub, replace=False),
    ])
    dist_sub_4d = dist_4d[np.ix_(sub_gpc, sub_gpc)]
    y_sub_gpc = y_bin[sub_gpc]

    best_lml_q = -1e18
    best_sf2, best_ell = 1.8, 0.75
    for sf_c in (1.0, 2.5, 5.0):
        for el_c in (0.4, 0.75, 1.25):
            u_m = math.sqrt(3.0) * dist_sub_4d / el_c
            K_c = sf_c * (1.0 + u_m) * np.exp(-u_m) + 1e-5 * np.eye(len(sub_gpc))
            _, _, _, lq = _laplace_gpc_solve(K_c, y_sub_gpc, max_newton=8)
            if np.isfinite(lq) and lq > best_lml_q:
                best_lml_q = lq
                best_sf2, best_ell = sf_c, el_c

    u_full = math.sqrt(3.0) * dist_4d / best_ell
    K_full = best_sf2 * (1.0 + u_full) * np.exp(-u_full) + 1e-5 * np.eye(len(vals))
    f_full, Wsq_full, Lb_full, lml_full = _laplace_gpc_solve(K_full, y_bin, max_newton=8)

    # Predict continuous probability + binary entropy on 50x62 target grid
    p_grid = _laplace_gpc_predict(X_phys, y_bin, f_full, Wsq_full, Lb_full, grid_phys, best_sf2, best_ell)
    h_grid = -(p_grid * np.log2(p_grid) + (1.0 - p_grid) * np.log2(1.0 - p_grid))

    # Stratified 5-Fold CV comparing GPC vs Logistic GLM on the exact same 4 covariates
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    p_cv_gpc = np.zeros(len(vals), dtype=float)
    p_cv_logit = np.zeros(len(vals), dtype=float)
    from sklearn.linear_model import LogisticRegression

    for tr_i, te_i in skf.split(X_phys, y_bin):
        # GPC fold
        d_sub = dist_4d[np.ix_(tr_i, tr_i)]
        u_sub = math.sqrt(3.0) * d_sub / best_ell
        K_sub = best_sf2 * (1.0 + u_sub) * np.exp(-u_sub) + 1e-5 * np.eye(len(tr_i))
        f_s, Wsq_s, Lb_s, _ = _laplace_gpc_solve(K_sub, y_bin[tr_i], max_newton=7)
        p_cv_gpc[te_i] = _laplace_gpc_predict(X_phys[tr_i], y_bin[tr_i], f_s, Wsq_s, Lb_s, X_phys[te_i], best_sf2, best_ell)
        # Logistic baseline
        lr = LogisticRegression(C=1e4, max_iter=500)
        lr.fit(X_phys[tr_i], y_bin[tr_i])
        p_cv_logit[te_i] = np.clip(lr.predict_proba(X_phys[te_i])[:, 1], 1e-6, 1.0 - 1e-6)

    def _clf_metrics(prob: np.ndarray) -> dict[str, float]:
        return {
            "auc_roc": round(float(roc_auc_score(y_bin, prob)), 4),
            "brier_score": round(float(brier_score_loss(y_bin, prob)), 4),
            "log_loss": round(float(log_loss(y_bin, prob)), 4),
            "accuracy": round(float(np.mean((prob >= 0.5) == (y_bin >= 0.5))), 4),
        }

    # 8-bin quantile calibration reliability diagram
    qs = np.quantile(p_cv_gpc, np.linspace(0.0, 1.0, 9))
    cal_bins = []
    for b in range(8):
        lo_q, hi_q = qs[b], qs[b + 1]
        m = (p_cv_gpc >= lo_q) & (p_cv_gpc <= hi_q if b == 7 else p_cv_gpc < hi_q)
        if np.any(m):
            cal_bins.append({
                "bin": b + 1,
                "pred_mean": round(float(np.mean(p_cv_gpc[m])), 4),
                "obs_freq": round(float(np.mean(y_bin[m])), 4),
                "logit_mean": round(float(np.mean(p_cv_logit[m])), 4),
                "count": int(np.sum(m)),
            })

    return {
        "p75_threshold_mmh": round(p75_thr, 2),
        "positive_rate": round(base_rate, 4),
        "signal_var": round(best_sf2, 3),
        "length_scale_std": round(best_ell, 3),
        "laplace_lml": round(float(lml_full), 2),
        "cv_comparison": [
            {"model": "GPC (Laplace Matérn ν=1.5)", **_clf_metrics(p_cv_gpc)},
            {"model": "GLM Logístico lineal (base)", **_clf_metrics(p_cv_logit)},
        ],
        "calibration_bins": cal_bins,
        "prob_grid": csk.grid_payload("gpc_prob", "Probabilidad posterior P(P_max ≥ P75)", "prob", p_grid, grid_mask_w),
        "entropy_grid": csk.grid_payload("gpc_ent", "Entropía predictiva GPC H(p̂)", "bits", h_grid, grid_mask_w),
    }


def _fit_and_eval_lgcp_laplace(
    cells_meta: list[dict[str, Any]],
    W_queen: np.ndarray,
    y_counts: np.ndarray,
) -> dict[str, Any]:
    """Exact Laplace Log-Gaussian Cox Process on the 775 regular 20x20 km cells vs Poisson PPM."""
    n_c = len(y_counts)
    areas = np.array([float(c["area_km2"]) for c in cells_meta], dtype=float)
    log_off = np.log(np.maximum(areas, 1.0))
    cx = np.array([float(c["x_km"]) for c in cells_meta], dtype=float)
    cy = np.array([float(c["y_km"]) for c in cells_meta], dtype=float)
    cdc = np.array([float(c["dist_coast_km"]) for c in cells_meta], dtype=float)
    cmar = np.array([float(c["is_maritime"]) for c in cells_meta], dtype=float)

    xs = (cx - np.mean(cx)) / max(np.std(cx), 1e-6)
    ys = (cy - np.mean(cy)) / max(np.std(cy), 1e-6)
    dcs = (cdc - np.mean(cdc)) / max(np.std(cdc), 1e-6)
    X_des = np.column_stack([np.ones(n_c), xs, ys, dcs, cmar])
    coords_c = np.column_stack([cx, cy])
    dist_c = cdist(coords_c, coords_c)

    # 1. Fit deterministic Poisson PPM baseline (with log(area_km2) offset)
    beta = np.zeros(X_des.shape[1], dtype=float)
    beta[0] = math.log(max(float(np.sum(y_counts)) / float(np.sum(areas)), 1e-6))
    for _ in range(20):
        eta = np.clip(log_off + X_des @ beta, -15.0, 15.0)
        mu = np.exp(eta)
        grad = X_des.T @ (y_counts - mu)
        H = X_des.T @ (mu[:, None] * X_des)
        step = linalg.solve(H + 1e-8 * np.eye(X_des.shape[1]), grad, assume_a="pos")
        beta += step
        if np.max(np.abs(step)) < 1e-7:
            break
    eta_ppm = log_off + X_des @ beta
    lam_ppm = np.exp(eta_ppm)

    # Null Poisson (intercept only + offset) for pseudo-R2 deviance
    lam_null = areas * (float(np.sum(y_counts)) / float(np.sum(areas)))

    def _poisson_diag(lam_hat: np.ndarray, df_eff: float) -> dict[str, float]:
        y_safe = np.maximum(y_counts, 1e-12)
        l_safe = np.maximum(lam_hat, 1e-12)
        term = np.where(y_counts > 0, y_counts * np.log(y_safe / l_safe) - (y_counts - l_safe), l_safe - y_counts)
        dev = 2.0 * float(np.sum(term))
        t_null = np.where(y_counts > 0, y_counts * np.log(y_safe / lam_null) - (y_counts - lam_null), lam_null - y_counts)
        dev_null = 2.0 * float(np.sum(t_null))
        pr = (y_counts - lam_hat) / np.sqrt(l_safe)
        p_chi2 = float(np.sum(pr * pr))
        disp = p_chi2 / max(n_c - df_eff, 1.0)
        # Moran's I on Pearson residuals with row-standardized Queen W
        z_pr = pr - np.mean(pr)
        denom_pr = float(np.dot(z_pr, z_pr))
        moran = float((z_pr @ (W_queen @ z_pr)) / denom_pr) if denom_pr > 1e-12 else 0.0
        ll_val = float(np.sum(y_counts * np.log(l_safe) - l_safe - np.array([math.lgamma(int(yv) + 1) for yv in y_counts])))
        return {
            "deviance": round(dev, 2),
            "pseudo_r2": round(max(0.0, 1.0 - dev / max(dev_null, 1e-6)), 4),
            "pearson_dispersion": round(disp, 3),
            "moran_i_resid": round(moran, 4),
            "log_lik": round(ll_val, 2),
            "rmse_count": round(float(np.sqrt(np.mean((y_counts - lam_hat) ** 2))), 3),
        }

    # 2. Laplace LGCP: y_i | Z_i ~ Poisson(lam_ppm_i * exp(Z_i)), Z ~ GP(0, k_{Matern 1.5}(sf2, ell))
    def _laplace_lgcp_solve(sf2: float, ell_km: float, max_newton: int = 14) -> tuple[np.ndarray, np.ndarray, float, float]:
        u = math.sqrt(3.0) * dist_c / ell_km
        K = sf2 * (1.0 + u) * np.exp(-u) + 1e-5 * np.eye(n_c)
        z = np.zeros(n_c, dtype=float)
        L_b = np.eye(n_c)
        W_sqrt = np.zeros(n_c)
        for _ in range(max_newton):
            lam = lam_ppm * np.exp(np.clip(z, -10.0, 10.0))
            W = np.maximum(lam, 1e-8)
            W_sqrt = np.sqrt(W)
            B = (W_sqrt[:, None] * K) * W_sqrt[None, :]
            B[np.diag_indices(n_c)] += 1.0
            L_b, _ = _cholesky_psd(B)
            grad_log = y_counts - lam
            b_vec = W * z + grad_log
            Kb = K @ b_vec
            temp = linalg.cho_solve((L_b, True), W_sqrt * Kb, check_finite=False)
            a_vec = b_vec - W_sqrt * temp
            z_new = K @ a_vec
            if np.max(np.abs(z_new - z)) < 1e-5:
                z = z_new
                break
            z = z_new
        lam = lam_ppm * np.exp(np.clip(z, -10.0, 10.0))
        W = np.maximum(lam, 1e-8)
        W_sqrt = np.sqrt(W)
        B = (W_sqrt[:, None] * K) * W_sqrt[None, :]
        B[np.diag_indices(n_c)] += 1.0
        L_b, _ = _cholesky_psd(B)
        ll_pois = float(np.sum(y_counts * np.log(np.maximum(lam, 1e-12)) - lam - np.array([math.lgamma(int(yv) + 1) for yv in y_counts])))
        grad_log = y_counts - lam
        # z^T K^-1 z = (y - lam)^T z at Laplace mode
        log_q = -0.5 * float(np.dot(grad_log, z)) + ll_pois - float(np.sum(np.log(np.diag(L_b))))
        # Posterior marginal variance of Z: diag(K - K W^{1/2} B^-1 W^{1/2} K)
        KW = K * W_sqrt[None, :]
        V_z = linalg.solve_triangular(L_b, KW.T, lower=True, check_finite=False)
        z_var = np.maximum(1e-6, np.diag(K) - np.sum(V_z * V_z, axis=0))
        # Effective degrees of freedom tr(I - B^-1) = tr(K W (I + K W)^-1)
        B_inv = linalg.cho_solve((L_b, True), np.eye(n_c, dtype=float), check_finite=False)
        df_latent = float(n_c - np.trace(B_inv))
        return z, np.sqrt(z_var), float(log_q), df_latent

    def obj_lgcp(th_log: np.ndarray) -> float:
        sf_v, ell_v = float(np.exp(th_log[0])), float(np.exp(th_log[1]))
        _, _, lq, _ = _laplace_lgcp_solve(sf_v, ell_v, max_newton=10)
        return -lq

    best_s0 = np.log([0.6, 80.0])
    res_l = optimize.minimize(
        obj_lgcp,
        best_s0,
        method="L-BFGS-B",
        bounds=[(math.log(0.02), math.log(4.5)), (math.log(20.0), math.log(350.0))],
        options={"maxiter": 14, "ftol": 1e-4},
    )
    sf_opt, ell_opt = float(np.exp(res_l.x[0])), float(np.exp(res_l.x[1]))
    z_hat, z_std, log_q_lgcp, df_lat = _laplace_lgcp_solve(sf_opt, ell_opt, max_newton=16)
    lam_lgcp = lam_ppm * np.exp(z_hat)

    ppm_diag = _poisson_diag(lam_ppm, float(X_des.shape[1]))
    lgcp_diag = _poisson_diag(lam_lgcp, float(X_des.shape[1]) + min(df_lat, n_c - 10.0))

    return {
        "n_cells": n_c,
        "signal_var_z": round(sf_opt, 4),
        "length_scale_km": round(ell_opt, 2),
        "laplace_lml": round(log_q_lgcp, 2),
        "effective_df_z": round(df_lat, 1),
        "comparison": [
            {"model": "Poisson PPM determinístico (sin Z)", **ppm_diag},
            {"model": "LGCP Laplace (Matérn ν=1.5 latente Z)", **lgcp_diag},
        ],
        "cell_ids": [str(c["cell_id"]) for c in cells_meta],
        "obs_count": [int(v) for v in y_counts],
        "lambda_ppm": [round(float(v), 3) for v in lam_ppm],
        "lambda_lgcp": [round(float(v), 3) for v in lam_lgcp],
        "z_latent": [round(float(v), 4) for v in z_hat],
        "z_std": [round(float(v), 4) for v in z_std],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Tema 3 Exact Gaussian Processes bundle.")
    parser.add_argument("--cache-dir", type=Path, default=None, help="Optional per-dataset checkpoint cache directory.")
    args = parser.parse_args()
    cache_dir: Path | None = args.cache_dir
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    print("Loading Tema 3 datasets, Kriging folds, and 775-cell GLM counts for Exact Gaussian Processes...")

    datasets, win_km, countries_gdf, coast_gdf = csk.load_surface_source_datasets()
    deps_raw = gpd.read_file(BOUNDARIES_DIR / "departments_w_9377.geojson")
    deps_geoms_km = [csk._scale_geom_to_km(g) for g in deps_raw.geometry]
    deps_macros = [csk.MACROREGION_BY_DEPT.get(str(d), "Andes Occidentales") for d in deps_raw["department"]]
    dept_pts = np.array([[g.representative_point().x, g.representative_point().y] for g in deps_geoms_km], dtype=float)

    coast_union = csk._scale_geom_to_km(unary_union(coast_gdf.to_crs(9377).geometry))
    transformer_km = Transformer.from_crs("EPSG:4326", "EPSG:9377", always_xy=True)

    # Target interpolation grid coordinates (exact alignment with compute_surface_kriging.py)
    minx, miny, maxx, maxy = TARGET_BOUNDS_KM
    dx = (maxx - minx) / GRID_NX
    dy = (maxy - miny) / GRID_NY
    gx = minx + (np.arange(GRID_NX) + 0.5) * dx
    gy = miny + (np.arange(GRID_NY) + 0.5) * dy
    XX, YY = np.meshgrid(gx, gy)
    grid_all_xy = np.column_stack([XX.ravel(), YY.ravel()])
    grid_mask_w = contains_xy(win_km, grid_all_xy[:, 0], grid_all_xy[:, 1])
    grid_xy = grid_all_xy[grid_mask_w]

    def _assign_macro_and_maritime(xk: float, yk: float) -> tuple[str, int]:
        pt = Point(xk, yk)
        for dg, dm in zip(deps_geoms_km, deps_macros):
            if dg.contains(pt):
                return dm, (1 if dm == "Sector Marítimo" else 0)
        idx_near = int(np.argmin(np.linalg.norm(dept_pts - np.array([xk, yk]), axis=1)))
        dm_near = deps_macros[idx_near]
        return dm_near, (1 if dm_near == "Sector Marítimo" else 0)

    grid_is_mar = np.array([_assign_macro_and_maritime(float(x), float(y))[1] for x, y in grid_xy], dtype=float)
    grid_dist_coast = np.array([Point(x, y).distance(coast_union) for x, y in grid_xy], dtype=float)

    krig_bundle = json.loads((SURFACE_DIR / "surface_kriging.json").read_text(encoding="utf-8"))
    glm_bundle = json.loads((DATA_DIR / "glm" / "glm_models.json").read_text(encoding="utf-8"))

    # Build exact row-standardized Queen contiguity matrix for the 775 regular cells
    cells_meta = glm_bundle["grid_cells"]
    cell_polys = [Polygon(c["rings"][0]) for c in cells_meta]
    tree_cells = STRtree(cell_polys)
    n_cells = len(cells_meta)
    W_queen = np.zeros((n_cells, n_cells), dtype=float)
    for i, poly_i in enumerate(cell_polys):
        for j in tree_cells.query(poly_i, predicate="intersects"):
            if j != i:
                W_queen[i, int(j)] = 1.0
    row_sums = np.maximum(np.sum(W_queen, axis=1, keepdims=True), 1.0)
    W_queen = W_queen / row_sums

    pixel_cov_cache: dict[tuple[float, float], tuple[float, float, float, int]] = {}
    all_datasets_summary: list[dict[str, Any]] = []
    patterns_out: dict[str, Any] = {}

    for ds_idx, pid in enumerate(DATASET_IDS):
        cache_file = (cache_dir / f"{pid}.json") if cache_dir is not None else None
        if cache_file is not None and cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            all_datasets_summary.append(cached["summary_ds"])
            patterns_out[pid] = cached["pattern_out"]
            s_ds = cached["summary_ds"]
            print(
                f"  {pid}: [CACHED] winLO={s_ds['tournament_win_loocv']}({s_ds['tournament_win_loocv_rmse']}), "
                f"equivOK={s_ds['equiv_ok_max_diff']:.2e}, GPC_AUC={s_ds['gpc_auc']}",
                flush=True,
            )
            continue
        t_p = time.perf_counter()
        df_sub = datasets[pid][["time_utc", "max_pp", "n_xmax_pixels", "id_xmax"]].copy()
        df_sub["year"] = df_sub["time_utc"].dt.year
        df_pos = df_sub[df_sub["max_pp"] > 0.0].copy()
        df_pos["pix"] = df_pos["id_xmax"].astype(str).str.split("|")
        ex = df_pos.explode("pix").reset_index(drop=True)
        xy_deg = ex["pix"].str.split(",", expand=True).astype(float)
        ex["lon"] = xy_deg[0].round(3)
        ex["lat"] = xy_deg[1].round(3)

        uniq_deg = ex[["lon", "lat"]].drop_duplicates().reset_index(drop=True)
        missing_pts = [
            (float(r.lon), float(r.lat))
            for r in uniq_deg.itertuples(index=False)
            if (float(r.lon), float(r.lat)) not in pixel_cov_cache
        ]
        if missing_pts:
            lons_m = np.array([p[0] for p in missing_pts])
            lats_m = np.array([p[1] for p in missing_pts])
            xm, ym = transformer_km.transform(lons_m, lats_m)
            for lon_v, lat_v, xk, yk in zip(lons_m, lats_m, xm / 1000.0, ym / 1000.0):
                dc = float(Point(float(xk), float(yk)).distance(coast_union))
                _, imar = _assign_macro_and_maritime(float(xk), float(yk))
                pixel_cov_cache[(float(lon_v), float(lat_v))] = (float(xk), float(yk), dc, int(imar))

        ann = ex.groupby(["lon", "lat", "year"], as_index=False)["max_pp"].mean()
        clim = ann.groupby(["lon", "lat"], as_index=False).agg(pmax_clim=("max_pp", "mean"))
        cov_tuples = [pixel_cov_cache[(float(lo), float(la))] for lo, la in zip(clim["lon"], clim["lat"])]
        clim["x_km"] = [t[0] for t in cov_tuples]
        clim["y_km"] = [t[1] for t in cov_tuples]
        clim["dist_coast_km"] = [t[2] for t in cov_tuples]
        clim["is_maritime"] = [t[3] for t in cov_tuples]
        clim = clim.sort_values(["x_km", "y_km"]).reset_index(drop=True)

        coords = clim[["x_km", "y_km"]].to_numpy(dtype=float)
        vals = clim["pmax_clim"].to_numpy(dtype=float)
        n_pix = len(vals)
        sample_var = float(np.var(vals, ddof=1))

        # Exact paired folds from surface_kriging.json
        krig_pat = krig_bundle["patterns"][pid]
        k_cv_pts = np.asarray(krig_pat["kriging"]["cv_points"], dtype=float)
        assert k_cv_pts.shape[0] == n_pix, f"{pid} pixel count mismatch: {n_pix} vs {k_cv_pts.shape[0]}"
        assert float(np.max(np.abs(coords - k_cv_pts[:, :2]))) < 0.05, f"{pid} coord mismatch"
        folds_10 = k_cv_pts[:, 17].astype(int)
        folds_blk5 = k_cv_pts[:, 18].astype(int)

        # Standardize 4D physical features & 2D spatial coords cleanly from training stats
        raw_phys = clim[["x_km", "y_km", "dist_coast_km", "is_maritime"]].to_numpy(dtype=float)
        phys_mean = np.mean(raw_phys, axis=0)
        phys_std_s = np.maximum(np.std(raw_phys, axis=0), 1e-6)
        X_phys = (raw_phys - phys_mean) / phys_std_s
        phys_stats = {"mean": phys_mean, "std": phys_std_s}

        std_mean = np.mean(coords, axis=0)
        std_sd = np.maximum(np.std(coords, axis=0), 1e-6)
        X_std = (coords - std_mean) / std_sd
        std_stats = {"mean": std_mean, "std": std_sd}

        grid_phys_raw = np.column_stack([grid_xy[:, 0], grid_xy[:, 1], grid_dist_coast, grid_is_mar])
        grid_phys = (grid_phys_raw - phys_mean) / phys_std_s
        grid_std = (grid_xy - std_mean) / std_sd

        vario_hint_rng = float(krig_pat["summary"]["range_km"])
        nugget_hint = float(krig_pat["summary"]["nugget"])

        cache = _prepare_kernel_cache(coords, X_phys, X_std)
        sub_idx = np.linspace(0, n_pix - 1, min(450, n_pix), dtype=int)
        sub_cache = _prepare_kernel_cache(coords[sub_idx], X_phys[sub_idx], X_std[sub_idx])
        y_sub_gp = vals[sub_idx]

        kernel_fits: dict[str, dict[str, Any]] = {}
        kernel_rows: list[dict[str, Any]] = []
        grids_out: dict[str, dict[str, Any]] = {}

        for spec, label, family in KERNEL_SPECS:
            fit = fit_exact_gp(
                spec, cache, vals, sample_var, vario_hint_rng, nugget_hint,
                sub_cache=sub_cache, y_sub=y_sub_gp, maxiter=6,
            )
            kernel_fits[spec] = fit
            hp = _extract_hyperparam_summary(spec, label, fit, n_pix)
            mets = eval_gp_cv_metrics(vals, fit["mu_loo"], fit["var_loo"])
            kernel_rows.append({"family": family, **hp, **mets})

            g_pred, g_var = predict_exact_gp(
                spec, fit, coords, grid_xy, X_phys, grid_phys, X_std, grid_std, include_obs_noise=True,
            )
            grids_out[spec] = {
                "pred": csk.grid_payload(f"gp_{spec}_pred", f"GP {label} · Media μ*(s₀)", "mm/h", g_pred, grid_mask_w),
                "std": csk.grid_payload(f"gp_{spec}_std", f"GP {label} · Desv. est. σ*(s₀)", "mm/h", np.sqrt(g_var), grid_mask_w),
                "pred_array": g_pred,
            }

        best_row = max(kernel_rows, key=lambda r: r["lml"])
        best_spec = best_row["spec"]
        best_rmse_row = min(kernel_rows, key=lambda r: r["rmse"])

        # Posterior transect with 10 Cholesky draws (best kernel + RBF contrast)
        transect_best = _compute_transect_with_train(
            win_km, coords, vals, X_phys, X_std, phys_stats, std_stats,
            coast_union, _assign_macro_and_maritime, best_spec, kernel_fits[best_spec], SEED + 100 + ds_idx,
        )
        transect_rbf = _compute_transect_with_train(
            win_km, coords, vals, X_phys, X_std, phys_stats, std_stats,
            coast_union, _assign_macro_and_maritime, "rbf", kernel_fits["rbf"], SEED + 200 + ds_idx,
        )

        # Length-scale LML vs Train/Test RMSE + Noise sweep
        lml_profile, noise_sweep = _compute_lml_and_noise_profiles(
            coords, vals, X_phys, X_std, kernel_fits["matern15"], SEED + 300 + ds_idx,
        )

        # ARD importance metrics for matern15_phys_ard & matern15_ard
        th_phys = np.exp(kernel_fits["matern15_phys_ard"]["log_theta"])
        ard_names = ["Coordenada Este (x)", "Coordenada Norte (y)", "Distancia a costa", "Sector marítimo"]
        ard_relevance = []
        inv_l = 1.0 / np.maximum(th_phys[1:5], 1e-6)
        inv_sum = float(np.sum(inv_l))
        for m_name, lv, iv in zip(ard_names, th_phys[1:5], inv_l):
            ard_relevance.append({
                "feature": m_name,
                "length_scale_std": round(float(lv), 4),
                "relevance_inv": round(float(iv), 4),
                "share_pct": round(float(100.0 * iv / inv_sum), 1),
            })

        # Exact GP <-> Kriging equivalence
        equivalence = _compute_gp_kriging_equivalence(
            coords, vals, X_phys, X_std, grid_xy, grid_mask_w,
            krig_pat, best_spec, kernel_fits[best_spec], grids_out[best_spec]["pred_array"],
        )

        # Drop raw numpy array from grids_out before serialization
        grids_serial = {sp: {"pred": gv["pred"], "std": gv["std"]} for sp, gv in grids_out.items()}

        # Unified Cross-Validation Tournament (IDW, SK, OK, UK_linear, UK_phys + 6 GP kernels)
        gp_cv_specs = [
            ("GP_rbf", "rbf"),
            ("GP_matern05", "matern05"),
            ("GP_matern15", "matern15"),
            ("GP_matern25", "matern25"),
            ("GP_ard", "matern15_ard"),
            ("GP_phys_ard", "matern15_phys_ard"),
        ]
        # Store per-pixel arrays for k10 & blk5 for GP_matern15 and GP_phys_ard
        gp_fold_arrays: dict[str, dict[str, tuple[np.ndarray, np.ndarray]]] = {"kfold10": {}, "spatial_block5": {}}
        gp_loocv_arrays = {
            "GP_matern15": (kernel_fits["matern15"]["mu_loo"], kernel_fits["matern15"]["var_loo"]),
            "GP_phys_ard": (kernel_fits["matern15_phys_ard"]["mu_loo"], kernel_fits["matern15_phys_ard"]["var_loo"]),
        }

        cv_tournament: dict[str, list[dict[str, Any]]] = {}
        for prot_key, f_vec, refit_fold in [("loocv", None, False), ("kfold10", folds_10, False), ("spatial_block5", folds_blk5, True)]:
            rows_p: list[dict[str, Any]] = []
            # Cap. 21 reference rows with NLPD computed from cv_points where available (OK & UK_phys)
            for row_k in krig_pat["kriging"]["cv_tournament"][prot_key]:
                if row_k["method"] in ("IDW", "SK", "OK", "UK_linear", "UK_phys"):
                    rc = dict(row_k)
                    if rc["method"] in ("OK", "UK_phys"):
                        col_z = 6 if (prot_key == "loocv" and rc["method"] == "OK") else (
                            8 if (prot_key == "loocv") else (
                            10 if (prot_key == "kfold10" and rc["method"] == "OK") else (
                            12 if (prot_key == "kfold10") else (
                            14 if rc["method"] == "OK" else 16))))
                        col_p = col_z - 1
                        z_arr = k_cv_pts[:, col_z]
                        e_arr = np.abs(k_cv_pts[:, 2] - k_cv_pts[:, col_p])
                        # Recover exact predictive std = |obs - pred| / |z| where |z| > 1e-4, else median std
                        valid_z = np.abs(z_arr) > 1e-4
                        sig_est = np.empty(n_pix, dtype=float)
                        sig_est[valid_z] = e_arr[valid_z] / np.abs(z_arr[valid_z])
                        med_sig = float(np.median(sig_est[valid_z])) if np.any(valid_z) else float(np.std(vals))
                        sig_est[~valid_z] = med_sig
                        rc["nlpd"] = round(float(np.mean(0.5 * (np.log(2.0 * np.pi * (sig_est ** 2)) + (z_arr ** 2)))), 4)
                    else:
                        rc["nlpd"] = None
                    rows_p.append(rc)

            if prot_key == "loocv":
                for gp_name, sp_key in gp_cv_specs:
                    fit_g = kernel_fits[sp_key]
                    rows_p.append({"method": gp_name, **eval_gp_cv_metrics(vals, fit_g["mu_loo"], fit_g["var_loo"])})
            else:
                assert f_vec is not None
                uniq_folds = np.unique(f_vec)
                fold_caches = {
                    int(fid): _prepare_kernel_cache(coords[f_vec != fid], X_phys[f_vec != fid], X_std[f_vec != fid])
                    for fid in uniq_folds
                }
                fold_sub_caches = {}
                if refit_fold:
                    for fid in uniq_folds:
                        tr_m = f_vec != fid
                        sub_f = np.linspace(0, int(np.sum(tr_m)) - 1, min(420, int(np.sum(tr_m))), dtype=int)
                        fold_sub_caches[int(fid)] = (
                            _prepare_kernel_cache(coords[tr_m][sub_f], X_phys[tr_m][sub_f], X_std[tr_m][sub_f]),
                            vals[tr_m][sub_f],
                        )
                for gp_name, sp_key in gp_cv_specs:
                    pred_vec = np.empty(n_pix, dtype=float)
                    var_vec = np.empty(n_pix, dtype=float)
                    base_fit = kernel_fits[sp_key]
                    for fid in uniq_folds:
                        te_m = f_vec == fid
                        tr_m = ~te_m
                        y_tr_f = vals[tr_m]
                        cache_f = fold_caches[int(fid)]
                        if refit_fold:
                            cf_sub, ys_f = fold_sub_caches[int(fid)]
                            _, bounds_f = _initial_and_bounds(sp_key, float(np.var(ys_f, ddof=1)), vario_hint_rng, nugget_hint)
                            ys_c = ys_f - float(np.mean(ys_f))
                            s0_f = np.clip(base_fit["log_theta"], [b[0] for b in bounds_f], [b[1] for b in bounds_f])
                            def sub_obj_f(th_v: np.ndarray) -> tuple[float, np.ndarray]:
                                lmv, _, _, _, _, grv = _lml_and_grad(sp_key, cf_sub, ys_c, th_v, need_grad=True)
                                return -lmv, -grv
                            res_f = optimize.minimize(
                                sub_obj_f, s0_f, method="L-BFGS-B", jac=True, bounds=bounds_f,
                                options={"maxiter": 20, "ftol": 1e-5},
                            )
                            th_f = res_f.x.copy()
                            ym_f = float(np.mean(y_tr_f))
                            yc_f = y_tr_f - ym_f
                            _, _, _, _, L_f, _ = _lml_and_grad(sp_key, cache_f, yc_f, th_f, need_grad=False)
                            al_f = linalg.cho_solve((L_f, True), yc_f, check_finite=False)
                            fit_f = {"log_theta": th_f, "L": L_f, "alpha": al_f, "y_mean": ym_f}
                        else:
                            th_f = base_fit["log_theta"]
                            ym_f = float(np.mean(y_tr_f))
                            yc_f = y_tr_f - ym_f
                            _, _, _, _, L_f, _ = _lml_and_grad(sp_key, cache_f, yc_f, th_f, need_grad=False)
                            al_f = linalg.cho_solve((L_f, True), yc_f, check_finite=False)
                            fit_f = {"log_theta": th_f, "L": L_f, "alpha": al_f, "y_mean": ym_f}
                        pf, vf = predict_exact_gp(
                            sp_key, fit_f, coords[tr_m], coords[te_m],
                            X_phys[tr_m], X_phys[te_m], X_std[tr_m], X_std[te_m], include_obs_noise=True,
                        )
                        pred_vec[te_m] = pf
                        var_vec[te_m] = vf
                    rows_p.append({"method": gp_name, **eval_gp_cv_metrics(vals, pred_vec, var_vec)})
                    if gp_name in ("GP_matern15", "GP_phys_ard"):
                        gp_fold_arrays[prot_key][gp_name] = (pred_vec, var_vec)
            cv_tournament[prot_key] = rows_p

        # Compact 19-col cv_points for GP_matern15 and GP_phys_ard across all 3 protocols
        def _z(p_arr: np.ndarray, v_arr: np.ndarray) -> np.ndarray:
            return (vals - p_arr) / np.sqrt(np.maximum(v_arr, 1e-6))

        p_m15_lo, v_m15_lo = gp_loocv_arrays["GP_matern15"]
        p_pa_lo, v_pa_lo = gp_loocv_arrays["GP_phys_ard"]
        p_m15_k10, v_m15_k10 = gp_fold_arrays["kfold10"]["GP_matern15"]
        p_pa_k10, v_pa_k10 = gp_fold_arrays["kfold10"]["GP_phys_ard"]
        p_m15_b5, v_m15_b5 = gp_fold_arrays["spatial_block5"]["GP_matern15"]
        p_pa_b5, v_pa_b5 = gp_fold_arrays["spatial_block5"]["GP_phys_ard"]

        z_m15_lo, z_pa_lo = _z(p_m15_lo, v_m15_lo), _z(p_pa_lo, v_pa_lo)
        z_m15_k10, z_pa_k10 = _z(p_m15_k10, v_m15_k10), _z(p_pa_k10, v_pa_k10)
        z_m15_b5, z_pa_b5 = _z(p_m15_b5, v_m15_b5), _z(p_pa_b5, v_pa_b5)

        cv_pts_19 = []
        for i in range(n_pix):
            cv_pts_19.append([
                round(float(coords[i, 0]), 2),
                round(float(coords[i, 1]), 2),
                round(float(vals[i]), 3),
                int(k_cv_pts[i, 3]),
                int(k_cv_pts[i, 4]),
                round(float(p_m15_lo[i]), 3), round(float(z_m15_lo[i]), 3),
                round(float(p_pa_lo[i]), 3), round(float(z_pa_lo[i]), 3),
                round(float(p_m15_k10[i]), 3), round(float(z_m15_k10[i]), 3),
                round(float(p_pa_k10[i]), 3), round(float(z_pa_k10[i]), 3),
                round(float(p_m15_b5[i]), 3), round(float(z_m15_b5[i]), 3),
                round(float(p_pa_b5[i]), 3), round(float(z_pa_b5[i]), 3),
                int(folds_10[i]),
                int(folds_blk5[i]),
            ])

        # Extensions: GPC & LGCP (Laplace)
        gpc_out = _fit_and_eval_gpc_laplace(X_phys, vals, grid_phys, grid_mask_w, phys_stats, SEED + 400 + ds_idx)
        y_cell_obs = np.asarray(glm_bundle["patterns"][pid]["poisson"]["regimes"]["total"]["cell_maps"]["obs"], dtype=float)
        lgcp_out = _fit_and_eval_lgcp_laplace(cells_meta, W_queen, y_cell_obs)

        win_b5_row = min(cv_tournament["spatial_block5"], key=lambda r: r["rmse"])
        win_lo_row = min(cv_tournament["loocv"], key=lambda r: r["rmse"])
        m15_lo_row = [r for r in cv_tournament["loocv"] if r["method"] == "GP_matern15"][0]

        summary_ds = {
            "dataset": pid,
            "n_pixels": n_pix,
            "best_lml_kernel": best_spec,
            "best_lml_val": best_row["lml"],
            "best_loocv_kernel": best_rmse_row["spec"],
            "best_loocv_gp_rmse": best_rmse_row["rmse"],
            "matern15_rmse": m15_lo_row["rmse"],
            "matern15_msdr": m15_lo_row["msdr"],
            "matern15_nlpd": m15_lo_row["nlpd"],
            "equiv_ok_max_diff": equivalence["fixed_param_checks"][1]["max_abs_diff_pred"],
            "tournament_win_loocv": win_lo_row["method"],
            "tournament_win_loocv_rmse": win_lo_row["rmse"],
            "tournament_win_block5": win_b5_row["method"],
            "tournament_win_block5_rmse": win_b5_row["rmse"],
            "gpc_auc": gpc_out["cv_comparison"][0]["auc_roc"],
            "lgcp_disp_ppm": lgcp_out["comparison"][0]["pearson_dispersion"],
            "lgcp_disp_gp": lgcp_out["comparison"][1]["pearson_dispersion"],
            "lgcp_moran_ppm": lgcp_out["comparison"][0]["moran_i_resid"],
            "lgcp_moran_gp": lgcp_out["comparison"][1]["moran_i_resid"],
        }
        all_datasets_summary.append(summary_ds)

        patterns_out[pid] = {
            "summary": summary_ds,
            "foundations": {
                "sample_variance": round(sample_var, 4),
                "mean_mmh": round(float(np.mean(vals)), 3),
                "best_lml_kernel": best_spec,
                "kernel_comparison": kernel_rows,
                "grids": grids_serial,
                "transects": {
                    best_spec: transect_best,
                    "rbf": transect_rbf,
                },
                "lml_profile": lml_profile,
                "noise_sweep": noise_sweep,
                "ard_relevance": ard_relevance,
            },
            "equivalence_and_extensions": {
                "equivalence": equivalence,
                "cv_tournament": cv_tournament,
                "cv_points": cv_pts_19,
                "cv_columns": [
                    "x_km", "y_km", "obs", "n_events", "n_tied",
                    "pred_m15_lo", "z_m15_lo", "pred_pa_lo", "z_pa_lo",
                    "pred_m15_k10", "z_m15_k10", "pred_pa_k10", "z_pa_k10",
                    "pred_m15_b5", "z_m15_b5", "pred_pa_b5", "z_pa_b5",
                    "fold10", "block5",
                ],
                "gpc": gpc_out,
                "lgcp": lgcp_out,
            },
        }

        if cache_file is not None:
            cache_payload = {"summary_ds": summary_ds, "pattern_out": patterns_out[pid]}
            csk.assert_all_finite(cache_payload)
            cache_file.write_text(json.dumps(cache_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

        print(
            f"  {pid}: n={n_pix}, best_LML={best_spec}({best_row['lml']}), "
            f"winLO={win_lo_row['method']}({win_lo_row['rmse']}), winB5={win_b5_row['method']}({win_b5_row['rmse']}), "
            f"equivOK={summary_ds['equiv_ok_max_diff']:.2e}, GPC_AUC={summary_ds['gpc_auc']}, "
            f"LGCP_phi={summary_ds['lgcp_disp_ppm']}->{summary_ds['lgcp_disp_gp']} "
            f"(Moran {summary_ds['lgcp_moran_ppm']}->{summary_ds['lgcp_moran_gp']}), "
            f"time={time.perf_counter()-t_p:.1f}s",
            flush=True,
        )

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "target_unit": "mm/h",
        "grid_meta": krig_bundle["grid_meta"],
        "all_datasets_summary": all_datasets_summary,
        "patterns": patterns_out,
    }
    csk.assert_all_finite(payload)
    out_path = SURFACE_DIR / "surface_gp.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out_path} ({out_path.stat().st_size / 1e6:.2f} MB) in {time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
