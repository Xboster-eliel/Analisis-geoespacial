"""Tablas y figuras para Modelos Lineales Generalizados (GLM) en Soporte I y Soporte II."""
from __future__ import annotations

import math

import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
import numpy as np
import pandas as pd

from .book_core import (
    PATTERNS,
    P_IDX,
    SHORT_1L,
    _add_scale_bar,
    _draw_basemap,
    _grid_patches,
    _show,
    load_json,
)


def _glm_src(domain: str) -> dict:
    return load_json("glm/glm_models.json" if domain == "point" else "areal/areal_glm_models.json")


def _domain_lbl(domain: str) -> str:
    return "Soporte I · Centroide" if domain == "point" else "Soporte II · Envolvente CCS"


# ==============================================================================
# TABLAS SINTÉTICAS Y PARAMÉTRICAS POR FAMILIA GLM
# ==============================================================================

def table_glm_summary_domain(domain: str = "point") -> pd.DataFrame:
    """Resumen de cinco familias GLM sobre conteos o coberturas en 775 celdas."""
    glm = _glm_src(domain)
    s_by = {r["dataset"]: r for r in glm["all_datasets_summary"]}
    rows = []
    for p in PATTERNS:
        pt = glm["patterns"][p]
        sm = s_by[p]
        ps = pt["poisson"]["regimes"]["total"]["primary_summary"]
        obs_arr = np.asarray(pt["poisson"]["regimes"]["total"]["cell_maps"]["obs"], dtype=float)
        vmr = float(np.var(obs_arr, ddof=1) / max(np.mean(obs_arr), 1e-12))
        zero_pct = 100.0 * float(ps["obs_zeros"]) / float(ps["n_obs"])
        zi = pt["zero_inflated"]["regimes"]["extremos_p90"]["summary"]
        vz = float(zi["vuong_zinb_vs_nb"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "OLS R²": round(float(sm["ols_r2"]), 4),
                "AUC med.": round(float(sm["logit_auc"]), 4),
                "AUC P90": round(float(pt["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"]), 4),
                "Ceros brutos (%)": round(zero_pct, 1),
                "VMR": round(vmr, 2),
                "Poisson φ̂": round(float(sm["poisson_disp"]), 2),
                "NB2 α": round(float(sm["nb_alpha"]), 4),
                "Vuong z (P90)": round(vz, 2),
                "Interpretación": (
                    f"Sobredispersión φ̂={sm['poisson_disp']:.1f}; ZINB superior a NB (Vuong={vz:+.2f})."
                    if vz > 1.96
                    else f"Sobredispersión φ̂={sm['poisson_disp']:.1f}; NB2 suficiente sin inflación extra."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_glm_point() -> pd.DataFrame:
    return table_glm_summary_domain("point")


def table_glm_dual() -> pd.DataFrame:
    """Contraste paralelo de cinco familias GLM entre Soporte I (centroide) y Soporte II (CCS)."""
    glm = load_json("glm/glm_models.json")
    aglm = load_json("areal/areal_glm_models.json")
    ps = {r["dataset"]: r for r in glm["all_datasets_summary"]}
    ars = {r["dataset"]: r for r in aglm["all_datasets_summary"]}
    rows = []
    for p in PATTERNS:
        pt_zi = glm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]
        ar_zi = aglm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]
        phi_1, phi_2 = float(ps[p]["poisson_disp"]), float(ars[p]["poisson_disp"])
        vz_2 = float(ar_zi["vuong_zinb_vs_nb"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "OLS R² (Cen.)": round(float(ps[p]["ols_r2"]), 4),
                "OLS R² (Env.)": round(float(ars[p]["ols_r2"]), 4),
                "AUC P90 (Cen.)": round(float(glm["patterns"][p]["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"]), 4),
                "AUC P90/Q75 (Env.)": round(float(aglm["patterns"][p]["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"]), 4),
                "Poisson φ̂ (Cen.)": round(phi_1, 2),
                "Poisson φ̂ (Env.)": round(phi_2, 2),
                "NB2 α (Cen.)": round(float(ps[p]["nb_alpha"]), 4),
                "NB2 α (Env.)": round(float(ars[p]["nb_alpha"]), 4),
                "Vuong z (Cen.)": round(float(pt_zi["vuong_zinb_vs_nb"]), 2),
                "Vuong z (Env.)": round(vz_2, 2),
                "Interpretación": f"El cambio de soporte multiplica φ̂ {phi_2 / phi_1:.1f}× y consolida ZINB (Vuong={vz_2:.2f}).",
            }
        )
    return pd.DataFrame(rows)


def table_glm_gauss_details(domain: str = "point", pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Especificaciones progresivas OLS y tabla de coeficientes con VIF."""
    g = _glm_src(domain)["patterns"][pid]["gaussian"]["responses"]["log_count"]
    s_rows = [
        {
            "Especificación": r["spec"],
            "R²": round(float(r["r2"]), 4),
            "R² aj.": round(float(r["adj_r2"]), 4),
            "AIC": round(float(r["aic"]), 1),
            "RMSE": round(float(r["rmse"]), 4),
            "Interpretación": f"Explica {r['r2'] * 100:.1f}% de varianza con AIC = {r['aic']:.1f}.",
        }
        for r in g["specs"]
    ]
    c_rows = []
    for c in g["coefficients"]:
        vif = "N/A" if c.get("vif") is None else f"{float(c['vif']):.2f}"
        sig = "Significativo" if float(c["p_value"]) < 0.05 else "No significativo"
        signo = "incrementa" if float(c["beta"]) >= 0 else "reduce"
        c_rows.append(
            {
                "Predictor": c["label"],
                "β": round(float(c["beta"]), 4),
                "EE": round(float(c["se"]), 4),
                "t": round(float(c["t_stat"]), 2),
                "p-valor": round(float(c["p_value"]), 4),
                "VIF": vif,
                "Interpretación": f"{sig}; cada DE adicional {signo} ln(conteo+1) en {abs(float(c['beta'])):.3f}.",
            }
        )
    return pd.DataFrame(s_rows), pd.DataFrame(c_rows)


def table_glm_logit_details(domain: str = "point", pid: str = "P1", target: str = "presencia_extrema") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Resumen por objetivos logísticos, coeficientes/OR y validación cruzada 5-Fold."""
    lg = _glm_src(domain)["patterns"][pid]["logistic"]["targets"]
    t_rows = []
    for k in ["alta_recurrencia", "presencia_extrema", "escala_evento"]:
        t = lg[k]
        ms = t["model_summary"]
        t_rows.append(
            {
                "Objetivo binario": t["label"],
                "Prevalencia": round(float(ms["prevalence"]), 4),
                "AUC-ROC": round(float(ms["auc_roc"]), 4),
                "R² Nagelkerke": round(float(ms["pseudo_r2_nagelkerke"]), 4),
                "Brier": round(float(ms["brier_score"]), 4),
                "Umbral Youden τ*": round(float(ms["youden_threshold"]), 3),
                "AUC CV 5-Fold": f"{t['cv_5fold']['mean_auc']:.4f} ± {t['cv_5fold']['std_auc']:.4f}",
                "Interpretación": f"Discriminación {'muy alta' if ms['auc_roc'] >= 0.90 else 'moderada-alta'} fuera de muestra.",
            }
        )
    tgt = lg[target]
    c_rows = [
        {
            "Covariable": c["label"],
            "β": round(float(c["beta"]), 4),
            "z": round(float(c["z_stat"]), 2),
            "p-valor": round(float(c["p_value"]), 4),
            "Odds Ratio (OR)": round(float(c["odds_ratio"]), 4),
            "IC 95% OR": f"[{c['or_ci_lo']:.3f}, {c['or_ci_hi']:.3f}]",
            "Interpretación": (
                f"OR={c['odds_ratio']:.3f} ({'eleva' if c['odds_ratio'] > 1 else 'reduce'} momios de evento extremo)."
            ),
        }
        for c in tgt["coefficients"]
    ]
    cv_rows = [
        {
            "Pliegue": int(f["fold"]),
            "AUC-ROC": round(float(f["auc"]), 4),
            "Exactitud": round(float(f["accuracy"]), 4),
            "Precisión": round(float(f["precision"]), 4),
            "Sensibilidad": round(float(f["recall"]), 4),
            "F1": round(float(f["f1"]), 4),
            "Interpretación": f"Desempeño estable en pliegue de validación {int(f['fold'])}/5.",
        }
        for f in tgt["cv_5fold"]["folds"]
    ]
    return pd.DataFrame(t_rows), pd.DataFrame(c_rows), pd.DataFrame(cv_rows)


def table_glm_poisson_nb_zi(domain: str = "point", pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Tablas completas para Poisson (enlaces), NB2 (vs Poisson y SE-inflation) y ZINB (torneo y γ/β)."""
    pt = _glm_src(domain)["patterns"][pid]
    po = pt["poisson"]["regimes"]["total"]
    nb = pt["negbin"]["regimes"]["total"]
    zi = pt["zero_inflated"]["regimes"]["extremos_p90"]

    po_specs = [
        {
            "Especificación": r["spec"],
            "AIC": round(float(r["aic"]), 1),
            "Devianza": round(float(r["deviance"]), 1),
            "Dispersión φ̂": round(float(r["pearson_disp"]), 2),
            "Mín. pred.": round(float(r["min_pred"]), 2),
            "Pred. negativas": int(r["n_negative_preds"]),
            "Interpretación": (
                "Enlace identidad viola no-negatividad o escala lineal."
                if int(r["n_negative_preds"]) > 0 or "identidad" in r["spec"].lower()
                else f"Enlace log garantiza μ > 0; dispersión residual φ̂={r['pearson_disp']:.2f}."
            ),
        }
        for r in po["specs"]
    ]
    nb_cmp = [
        {
            "Modelo": r["model"],
            "AIC": round(float(r["aic"]), 1),
            "BIC": round(float(r["bic"]), 1),
            "Dispersión": r["dispersion_param"],
            "Ceros obs. / pred.": f"{int(r['obs_zeros'])} / {r['pred_zeros']:.1f}",
            "RMSE": round(float(r["rmse"]), 3),
            "Interpretación": (
                "Subestima severamente la varianza y los ceros cuando hay sobredispersión."
                if "Poisson" in r["model"]
                else f"Absorbe heterogeneidad latente cuadrática y reduce sustancialmente el AIC."
            ),
        }
        for r in nb["poisson_vs_nb_table"]
    ]
    nb_coefs = [
        {
            "Predictor": c["label"],
            "β (NB2)": round(float(c["beta"]), 4),
            "EE (Poisson)": round(float(c["poisson_se"]), 4),
            "EE (NB2)": round(float(c["se"]), 4),
            "Razón EE (NB/Pois)": round(float(c["se_ratio_nb_vs_pois"]), 2),
            "IRR = exp(β)": round(float(c["irr"]), 4),
            "Interpretación": f"Poisson subestima el error estándar en factor {c['se_ratio_nb_vs_pois']:.2f}× frente a NB2.",
        }
        for c in nb["coefficients"]
    ]
    zi_tourn = [
        {
            "Modelo (P90)": r["model"],
            "AIC": round(float(r["aic"]), 1),
            "Ceros obs. / pred.": f"{int(r['obs_zeros'])} / {r['pred_zeros']:.1f}",
            "Error ceros": round(float(r["zero_error"]), 1),
            "RMSE": round(float(r["rmse"]), 3),
            "Vuong z": round(float(r["vuong_z"]), 2),
            "Interpretación": (
                "Ganador estadístico en exceso de ceros e intensidad extrema (Vuong significativo)."
                if r["model"] == "ZINB" and float(r["vuong_z"]) > 1.96
                else "Referencia dentro del torneo de modelos discretos."
            ),
        }
        for r in zi["tournament"]
    ]
    zi_coefs = []
    for comp_name, arr in [("Inflación ceros (γ, Logit)", zi["zinb_infl_coefs"]), ("Conteo condicional (β, NB2)", zi["zinb_count_coefs"])]:
        for c in arr:
            zi_coefs.append(
                {
                    "Componente ZINB": comp_name,
                    "Covariable": c["label"],
                    "Coeficiente": round(float(c["beta"]), 4),
                    "z": round(float(c["z_stat"]), 2),
                    "p-valor": round(float(c["p_value"]), 4),
                    "exp(coef)": round(float(c["exp_beta"]), 4),
                    "Interpretación": f"{'Significativo' if c['p_value'] < 0.05 else 'No significativo'} en el proceso {comp_name.split()[0].lower()}.",
                }
            )
    return (
        pd.DataFrame(po_specs),
        pd.DataFrame(nb_cmp),
        pd.DataFrame(nb_coefs),
        pd.DataFrame(zi_tourn),
        pd.DataFrame(zi_coefs),
    )


# ==============================================================================
# FIGURAS DETALLADAS POR FAMILIA Y SÍNTESIS COMBINADA
# ==============================================================================

def fig_glm_gauss_spatial_and_diag(domain: str = "point", pid: str = "P1") -> None:
    """OLS en 775 celdas: mapas de predicción y residuales, Q-Q y residual vs. costa."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    g = _glm_src(domain)["patterns"][pid]["gaussian"]["responses"]["log_count"]
    cm = g["cell_maps"]
    diag = g["diagnostics"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    for ax, vals, cmap, sym, lbl, tt in [
        (axes[0, 0], cm["pred"], "viridis", False, "Ŷ = ln(conteo+1)", f"(a) Predicción Gaussiana OLS ({_domain_lbl(domain)}, {SHORT_1L[P_IDX[pid]]})"),
        (axes[0, 1], cm["resid"], "RdBu_r", True, "Residual Y − Ŷ", "(b) Mapa espacial de residuales OLS (estructura remanente)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        arr = np.asarray(vals, dtype=float)
        pc = PatchCollection(patches, cmap=cmap, edgecolor="#ffffff", linewidth=0.10, zorder=3)
        pc.set_array(arr)
        if sym:
            vlim = max(abs(np.percentile(arr, 3)), abs(np.percentile(arr, 97)))
            pc.set_clim(-vlim, vlim)
        ax.add_collection(pc)
        fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label(lbl)
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax = axes[1, 0]
    qq = np.asarray(diag["qq_points"], dtype=float)
    ax.scatter(qq[:, 0], qq[:, 1], s=14, color="#1d4ed8", alpha=0.68, label=f"Cuantiles muestrales (JB p={diag['jb_p']:.3g})")
    ax.plot([-3, 3], [-3, 3], "r--", lw=1.3, label="Normalidad teórica y = x")
    ax.set_xlabel("Cuantiles teóricos N(0, 1)"); ax.set_ylabel("Residuales estandarizados")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title(f"(c) Diagrama Q-Q de normalidad (Shapiro W = {diag['shapiro_w']:.4f})")

    ax = axes[1, 1]
    rvc = np.asarray(diag["resid_vs_covs"]["dist_coast_km"]["points"], dtype=float)
    ax.scatter(rvc[:, 0], rvc[:, 1], s=10, color="#0f766e", alpha=0.42, label="Celdas (n=775)")
    ax.axhline(0.0, color="#0f172a", ls="--", lw=1.1)
    # smoothed decile trend
    ord_idx = np.argsort(rvc[:, 0])
    xs_s, ys_s = rvc[ord_idx, 0], rvc[ord_idx, 1]
    bins = np.array_split(np.arange(len(xs_s)), 10)
    ax.plot([xs_s[b].mean() for b in bins], [ys_s[b].mean() for b in bins], "o-", color="#dc2626", lw=1.8, label="Media móvil decílica")
    ax.set_xlabel("Distancia a la costa (km)"); ax.set_ylabel("Residual OLS (Y − Ŷ)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(d) Residuales OLS frente al gradiente costero")
    _show(fig)


def fig_glm_logit_spatial_and_eval(domain: str = "point", pid: str = "P1") -> None:
    """Logístico P90: probabilidad espacial, clasificación Youden TP/TN/FP/FN, ROC y CV 5-Fold."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    tgt = _glm_src(domain)["patterns"][pid]["logistic"]["targets"]["presencia_extrema"]
    ms = tgt["model_summary"]
    tau = float(ms["youden_threshold"])
    y_true = np.asarray(tgt["eval_y_bin"], dtype=int)
    y_prob = np.asarray(tgt["eval_prob"], dtype=float)
    y_pred = (y_prob >= tau).astype(int)
    # codes: 0=TN, 1=TP, 2=FP, 3=FN
    cls_code = np.where((y_true == 1) & (y_pred == 1), 1, np.where((y_true == 0) & (y_pred == 0), 0, np.where(y_pred == 1, 2, 3)))
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    pc = PatchCollection(patches, cmap="OrRd", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(y_prob); pc.set_clim(0, 1)
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Probabilidad estimada P(Y=1)")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Probabilidad logística P90 ({_domain_lbl(domain)}, {SHORT_1L[P_IDX[pid]]})")

    ax = axes[0, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    col_map = {0: "#cbd5e1", 1: "#0f766e", 2: "#f59e0b", 3: "#dc2626"}
    for code, lbl in [(1, "VP (Acierto ext.)"), (0, "VN (Acierto no-ext.)"), (2, "FP (Falsa alarma)"), (3, "FN (Omisión)")]:
        sub_p = [patches[i] for i in range(len(patches)) if cls_code[i] == code]
        if sub_p:
            ax.add_collection(PatchCollection(sub_p, facecolor=col_map[code], edgecolor="#ffffff", linewidth=0.10, alpha=0.88, zorder=3))
        ax.scatter([], [], marker="s", s=40, color=col_map[code], label=f"{lbl}: {int((cls_code == code).sum())}")
    _add_scale_bar(ax)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.2)
    ax.set_title(f"(b) Clasificación espacial bajo umbral Youden τ* = {tau:.3f}")

    ax = axes[1, 0]
    rc = tgt["roc_curve"]
    ax.plot([0, 1], [0, 1], "k--", lw=1.0, label="Azar (AUC = 0.50)")
    ax.plot([r["fpr"] for r in rc], [r["tpr"] for r in rc], color="#1d4ed8", lw=2.1, label=f"ROC (AUC = {ms['auc_roc']:.4f})")
    cal = tgt["calibration"]
    ax.plot([r["mean_pred_prob"] for r in cal], [r["obs_rate"] for r in cal], "o--", color="#0f766e", lw=1.5, markersize=4.2, label="Calibración decílica obs.")
    ax.set_xlabel("Tasa falsos positivos / Prob. predicha"); ax.set_ylabel("Sensibilidad / Tasa observada")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title(f"(c) Curva ROC y calibración empírica (Brier = {ms['brier_score']:.4f})")

    ax = axes[1, 1]
    folds = tgt["cv_5fold"]["folds"]
    fx = np.arange(len(folds))
    ax.bar(fx - 0.16, [f["auc"] for f in folds], width=0.32, color="#2563eb", label=f"AUC-ROC (med. {tgt['cv_5fold']['mean_auc']:.3f})")
    ax.bar(fx + 0.16, [f["f1"] for f in folds], width=0.32, color="#d97706", label="F1-Score")
    ax.axhline(tgt["cv_5fold"]["mean_auc"], color="#1e3a8a", ls="--", lw=1.1)
    ax.set_xticks(fx); ax.set_xticklabels([f"Pliegue {f['fold']}" for f in folds])
    ax.set_ylim(0.45, 1.05); ax.set_ylabel("Desempeño de clasificación")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.7); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(d) Estabilidad fuera de muestra (CV estratificada 5-Fold)")
    _show(fig)


def fig_glm_poisson_nb_zi_detail(domain: str = "point", pid: str = "P1") -> None:
    """Transecto 1D de enlaces Poisson, media-varianza NB2, frecuencia ZINB P90 y mapa π̂ cero estructural."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    pt = _glm_src(domain)["patterns"][pid]
    po = pt["poisson"]["regimes"]["total"]
    nb = pt["negbin"]["regimes"]["total"]
    zi = pt["zero_inflated"]["regimes"]["extremos_p90"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    lc = po["link_curve_1d"]
    xs = [r["x_km"] for r in lc]
    ax.plot(xs, [r["obs_rate_1000"] for r in lc], "ko-", lw=1.8, markersize=4.2, label="Observado")
    ax.plot(xs, [r["identity_rate_1000"] for r in lc], "s--", color="#dc2626", lw=1.5, label="Enlace identidad")
    ax.plot(xs, [r["log_linear_rate_1000"] for r in lc], "^-", color="#0f766e", lw=1.7, label="Log-lineal + offset")
    ax.plot(xs, [r["log_quad_rate_1000"] for r in lc], "d-", color="#1d4ed8", lw=1.7, label="Log-cuadrático + offset")
    ax.set_xlabel("Coordenada Este EPSG:9377 (km)"); ax.set_ylabel("Tasa por 1,000 km²")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title(f"(a) Comparación de enlaces en transecto zonal ({_domain_lbl(domain)}, {SHORT_1L[P_IDX[pid]]})")

    ax = axes[0, 1]
    mv = sorted(nb["mean_var_bins"], key=lambda r: r["mean_y"])
    my, vy, pv, nv = [r["mean_y"] for r in mv], [r["var_y"] for r in mv], [r["pois_var"] for r in mv], [r["nb_var"] for r in mv]
    ax.scatter(my, vy, s=42, color="#0f172a", zorder=5, label="Varianza observada por decil")
    ax.plot(my, pv, "k--", lw=1.4, label="Equidispersión Poisson (Var = μ)")
    ax.plot(my, nv, color="#dc2626", lw=2.0, label=f"Ajuste NB2 cuadrático (α = {nb['summary']['alpha']:.4f})")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Media condicional μ (log)"); ax.set_ylabel("Varianza (log)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title(f"(b) Sobredispersión Poisson (φ̂ = {po['primary_summary']['pearson_dispersion']:.2f}) vs. NB2")

    ax = axes[1, 0]
    zb = zi["count_freq_bars"]
    kx, w = np.arange(len(zb)), 0.20
    ax.bar(kx - 1.5 * w, [r["obs"] for r in zb], w, color="#0f172a", label="Observado")
    ax.bar(kx - 0.5 * w, [r["poisson"] for r in zb], w, color="#94a3b8", label="Poisson")
    ax.bar(kx + 0.5 * w, [r["negbin"] for r in zb], w, color="#d97706", label="NB2")
    ax.bar(kx + 1.5 * w, [r["zinb"] for r in zb], w, color="#0f766e", label=f"ZINB (Vuong={zi['summary']['vuong_zinb_vs_nb']:.2f})")
    ax.set_xticks(kx); ax.set_xticklabels([r["k_label"] for r in zb])
    ax.set_xlabel("Excedencias P90 por celda"); ax.set_ylabel("Frecuencia de celdas (de 775)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(c) Ajuste de frecuencias en ceros y conteos bajos (P90)")

    ax = axes[1, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    pc = PatchCollection(patches, cmap="OrRd", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(np.asarray(zi["cell_maps"]["prob_struct_zero_zinb"], dtype=float))
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Prob. cero estructural π̂ (ZINB)")
    _add_scale_bar(ax)
    ax.set_title("(d) Probabilidad espacial de cero estructural ZINB (π̂)")
    _show(fig)


def fig_glm_point_diagnostics() -> None:
    """Diagnóstico integral de las cinco familias GLM en Soporte I (P1–P6.2)."""
    glm = load_json("glm/glm_models.json")
    s_by = {r["dataset"]: r for r in glm["all_datasets_summary"]}
    x = np.arange(len(PATTERNS))
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    r2s = [s_by[p]["ols_r2"] for p in PATTERNS]
    auc_m = [s_by[p]["logit_auc"] for p in PATTERNS]
    auc_e = [glm["patterns"][p]["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"] for p in PATTERNS]
    ax.plot(x, r2s, "o-", color="#334155", lw=1.9, label="OLS R² (ln[conteo+1])")
    ax.plot(x, auc_m, "s--", color="#1d4ed8", lw=1.8, label="Logit AUC (≥ mediana)")
    ax.plot(x, auc_e, "^:", color="#0f766e", lw=1.9, label="Logit AUC (≥ P90)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.45, 1.02)
    ax.set_ylabel("Ajuste R² / Discriminación AUC-ROC"); ax.grid(alpha=0.25, ls=":")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.9)
    ax.set_title("(a) Regresión Gaussiana OLS y Logística binaria (Soporte I)")

    ax = axes[0, 1]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P3", "#dc2626", "P3 Ocupación"), ("P5", "#d97706", "P5 Máx. área"), ("P6_1", "#7c3aed", "P6.1 Madura")]:
        mv = glm["patterns"][pid]["poisson"]["regimes"]["total"]["mean_var_bins"]
        ax.scatter([r["mean_y"] for r in mv], [r["var_y"] for r in mv], s=26, color=col, alpha=0.82, label=nm)
    m_line = np.logspace(0.4, 2.5, 100)
    ax.plot(m_line, m_line, "k--", lw=1.2, label="Poisson teórica (Var = μ)")
    s_p3 = sorted(glm["patterns"]["P3"]["poisson"]["regimes"]["total"]["mean_var_bins"], key=lambda r: r["mean_y"])
    ax.plot([r["mean_y"] for r in s_p3], [r["nb_var"] for r in s_p3], color="#dc2626", lw=1.6, ls="-", label="Ajuste cuadrático NB2 (P3)")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Media condicional μ (log)"); ax.set_ylabel("Varianza muestral (log)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)
    ax.set_title("(b) Sobredispersión empírica media–varianza (centroides)")

    ax = axes[1, 0]
    phi = [s_by[p]["poisson_disp"] for p in PATTERNS]
    vmr = [
        float(np.var(np.asarray(glm["patterns"][p]["poisson"]["regimes"]["total"]["cell_maps"]["obs"], dtype=float), ddof=1)
              / max(np.mean(glm["patterns"][p]["poisson"]["regimes"]["total"]["cell_maps"]["obs"]), 1e-12))
        for p in PATTERNS
    ]
    w = 0.36
    ax.bar(x - w / 2, phi, w, color="#2563eb", label="Dispersión Poisson (φ̂)")
    ax.bar(x + w / 2, vmr, w, color="#94a3b8", label="Razón varianza–media (VMR)")
    ax.axhline(1.0, color="#0f172a", ls="--", lw=1.0, label="Equidispersión (φ = 1)")
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.7, 150)
    ax.set_ylabel("Magnitud de dispersión (escala log)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(c) Dispersión Poisson φ̂ y VMR por fase (Soporte I)")

    ax = axes[1, 1]
    z0_tot = [100.0 * glm["patterns"][p]["poisson"]["regimes"]["total"]["primary_summary"]["obs_zeros"] / glm["patterns"][p]["poisson"]["regimes"]["total"]["primary_summary"]["n_obs"] for p in PATTERNS]
    z0_p90 = [glm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["obs_zero_pct"] for p in PATTERNS]
    vuong = [glm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["vuong_zinb_vs_nb"] for p in PATTERNS]
    ax.bar(x - w / 2, z0_tot, w, color="#64748b", label="Celdas vacías conteo total (%)")
    ax.bar(x + w / 2, z0_p90, w, color="#f59e0b", label="Ceros en excedencias P90 (%)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("Porcentaje de ceros (%)"); ax.set_ylim(0, 62)
    ax_v = ax.twinx(); ax_v.spines["top"].set_visible(False)
    ax_v.plot(x, vuong, "o-", color="#0f766e", lw=2.0, label="Vuong z (ZINB vs. NB, P90)")
    ax_v.axhline(1.96, color="#dc2626", ls="--", lw=1.0, label="Umbral z = +1.96")
    ax_v.set_ylabel("Estadístico z de Vuong", color="#0f766e"); ax_v.tick_params(axis="y", labelcolor="#0f766e"); ax_v.set_ylim(-4.5, 8.5)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_v.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", fontsize=6.4, ncol=2)
    ax.set_title("(d) Inflación de ceros y prueba de Vuong (Soporte I)")
    _show(fig)


def fig_glm_dual_comparison() -> None:
    glm, aglm = load_json("glm/glm_models.json"), load_json("areal/areal_glm_models.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    x, w = np.arange(len(PATTERNS)), 0.36
    pt_s = {r["dataset"]: r for r in glm["all_datasets_summary"]}
    ar_s = {r["dataset"]: r for r in aglm["all_datasets_summary"]}

    ax = axes[0, 0]
    y1, y2 = [pt_s[p]["ols_r2"] for p in PATTERNS], [ar_s[p]["ols_r2"] for p in PATTERNS]
    ax.bar(x - w / 2, y1, w, color="#64748b", label="Soporte I · Centroide geométrico")
    ax.bar(x + w / 2, y2, w, color="#1d4ed8", label="Soporte II · Envolvente convexa CCS")
    for xi, a, b in zip(x, y1, y2):
        ax.text(xi - w / 2, a + 0.015, f"{a:.2f}", ha="center", va="bottom", fontsize=6.5, color="#334155")
        ax.text(xi + w / 2, b + 0.015, f"{b:.2f}", ha="center", va="bottom", fontsize=6.5, color="#1e3a8a", fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 1.05); ax.set_ylabel("R² Gaussiano OLS")
    ax.legend(loc="lower right", frameon=True, facecolor="white"); ax.set_title("(a) Ajuste lineal Gaussiano por soporte")

    ax = axes[0, 1]
    ax.plot(x, [pt_s[p]["logit_auc"] for p in PATTERNS], "o--", color="#64748b", lw=1.6, label="Centroide · ≥ Mediana")
    ax.plot(x, [ar_s[p]["logit_auc"] for p in PATTERNS], "o-", color="#1d4ed8", lw=2.0, label="Envolvente CCS · ≥ Mediana")
    ax.plot(x, [glm["patterns"][p]["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"] for p in PATTERNS], "s--", color="#d97706", lw=1.6, label="Centroide · P90")
    ax.plot(x, [aglm["patterns"][p]["logistic"]["targets"]["presencia_extrema"]["model_summary"]["auc_roc"] for p in PATTERNS], "s-", color="#0f766e", lw=2.0, label="Envolvente CCS · P90/Q75")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.70, 1.02); ax.set_ylabel("AUC-ROC (logística)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", ncol=2, fontsize=6.6); ax.grid(alpha=0.25, ls=":")
    ax.set_title("(b) Discriminación logística binaria (AUC-ROC)")

    ax = axes[1, 0]
    p1_v, p2_v = [pt_s[p]["poisson_disp"] for p in PATTERNS], [ar_s[p]["poisson_disp"] for p in PATTERNS]
    ax.bar(x - w / 2, p1_v, w, color="#94a3b8", label="Centroide (φ̂)")
    ax.bar(x + w / 2, p2_v, w, color="#dc2626", label="Envolvente CCS (φ̂)")
    ax.set_yscale("log"); ax.axhline(1.0, color="#0f172a", ls="--", lw=1.0, label="Equidispersión (φ = 1)")
    for xi, a, b in zip(x, p1_v, p2_v):
        ax.text(xi - w / 2, a * 1.15, f"{a:.1f}", ha="center", va="bottom", fontsize=6.4, color="#334155")
        ax.text(xi + w / 2, b * 1.15, f"{b:.0f}", ha="center", va="bottom", fontsize=6.4, color="#991b1b", fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.6, 1600); ax.set_ylabel("Dispersión Pearson φ̂ (log)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8); ax.set_title("(c) Salto de sobredispersión Poisson")

    ax = axes[1, 1]
    z_pt = [glm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["vuong_zinb_vs_nb"] for p in PATTERNS]
    z_ar = [aglm["patterns"][p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["vuong_zinb_vs_nb"] for p in PATTERNS]
    ax.bar(x - w / 2, z_pt, w, color="#64748b", label="Vuong ZINB vs. NB · Centroide (P90)")
    ax.bar(x + w / 2, z_ar, w, color="#0f766e", label="Vuong ZINB vs. NB · Envolvente CCS (exc. P90)")
    ax.axhline(1.96, color="#dc2626", ls="--", lw=1.1, label="Umbral z = +1.96 (α = 0.05)")
    ax.axhline(0.0, color="#334155", lw=0.8)
    for xi, b in zip(x, z_ar):
        ax.text(xi + w / 2, b + 0.35, f"{b:.1f}", ha="center", va="bottom", fontsize=6.7, color="#115e59", fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(-4.0, 15.2); ax.set_ylabel("Estadístico z de Vuong")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8); ax.set_title("(d) Evidencia ZINB en eventos extremos y excedencias")
    _show(fig)


def fig_glm_dual_diagnostics() -> None:
    glm, aglm = load_json("glm/glm_models.json"), load_json("areal/areal_glm_models.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    qq_pt = np.array(glm["patterns"]["P1"]["gaussian"]["responses"]["log_count"]["diagnostics"]["qq_points"])
    qq_ar = np.array(aglm["patterns"]["P1"]["gaussian"]["responses"]["log_count"]["diagnostics"]["qq_points"])
    ax.scatter(qq_pt[:, 0], qq_pt[:, 1], s=14, color="#64748b", alpha=0.65, label="Soporte I · Centroide")
    ax.scatter(qq_ar[:, 0], qq_ar[:, 1], s=14, color="#1d4ed8", alpha=0.65, label="Soporte II · Envolvente CCS")
    ax.plot([-3, 3], [-3, 3], "r--", lw=1.2, label="Normalidad y = x")
    ax.set_xlabel("Cuantiles teóricos N(0, 1)"); ax.set_ylabel("Cuantiles muestrales de residuales")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(a) Diagrama Q-Q OLS (ln[conteo+1], P1)")

    ax = axes[0, 1]
    ax.plot([0, 1], [0, 1], "k--", lw=1.0, label="Azar (AUC = 0.50)")
    for src, pid, nm, col, ls in [
        (glm, "P1", "Centroide P1 (0.732)", "#64748b", "--"),
        (glm, "P5", "Centroide P5 (0.884)", "#d97706", "--"),
        (aglm, "P1", "Envolvente CCS P1 (0.961)", "#1d4ed8", "-"),
        (aglm, "P5", "Envolvente CCS P5 (0.992)", "#0f766e", "-"),
    ]:
        rc = src["patterns"][pid]["logistic"]["targets"]["presencia_extrema"]["roc_curve"]
        ax.plot([r["fpr"] for r in rc], [r["tpr"] for r in rc], color=col, ls=ls, lw=1.8, label=nm)
    ax.set_xlabel("Tasa de falsos positivos"); ax.set_ylabel("Sensibilidad")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(b) Curvas ROC de presencia extrema (P90 / Q75)")

    ax = axes[1, 0]
    mv_pt = glm["patterns"]["P1"]["poisson"]["regimes"]["total"]["mean_var_bins"]
    mv_ar = aglm["patterns"]["P1"]["poisson"]["regimes"]["total"]["mean_var_bins"]
    ax.scatter([r["mean_y"] for r in mv_pt], [r["var_y"] for r in mv_pt], s=30, marker="o", color="#64748b", label="Observado · Centroide (P1)")
    ax.scatter([r["mean_y"] for r in mv_ar], [r["var_y"] for r in mv_ar], s=34, marker="s", color="#dc2626", label="Observado · Envolvente CCS (P1)")
    m_line = np.logspace(0.3, 3.0, 100)
    ax.plot(m_line, m_line, "k--", lw=1.2, label="Poisson (Var = μ)")
    s_ar = sorted(mv_ar, key=lambda r: r["mean_y"])
    ax.plot([r["mean_y"] for r in s_ar], [r["nb_var"] for r in s_ar], color="#1d4ed8", lw=1.8, label="NB2 (Var = μ + αμ²)")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Media por decil μ (log)"); ax.set_ylabel("Varianza (log)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(c) Media–varianza: equidispersión vs. NB2 (P1)")

    ax = axes[1, 1]
    zb = aglm["patterns"]["P1"]["zero_inflated"]["regimes"]["extremos_p90"]["count_freq_bars"]
    kx, w = np.arange(len(zb)), 0.20
    ax.bar(kx - 1.5 * w, [r["obs"] for r in zb], w, color="#0f172a", label="Observado (Envol. CCS)")
    ax.bar(kx - 0.5 * w, [r["poisson"] for r in zb], w, color="#94a3b8", label="Poisson")
    ax.bar(kx + 0.5 * w, [r["negbin"] for r in zb], w, color="#d97706", label="NB2")
    ax.bar(kx + 1.5 * w, [r["zinb"] for r in zb], w, color="#0f766e", label="ZINB (Vuong z = 12.14)")
    ax.set_xticks(kx); ax.set_xticklabels([r["k_label"] for r in zb]); ax.set_xlabel("Excedencias P90 por celda"); ax.set_ylabel("Celdas (de 775)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(d) Frecuencia de ceros y conteos bajos en P1 (CCS)")
    _show(fig)
