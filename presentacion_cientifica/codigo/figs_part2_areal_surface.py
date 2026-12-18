"""Generador modular de figuras científicas (Parte 2: Tema 2 Areales, Tema 3 Kriging/GP y Sensibilidad)."""
from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
from matplotlib.ticker import NullFormatter

from data_loader import (
    PALETTE,
    PATTERNS,
    P_IDX,
    SHORT_1L,
    add_grid_choropleth,
    add_scale_bar,
    draw_basemap,
    load_grid_patches,
    load_json,
    load_sensitivity_csv,
    raster_array,
    raster_extent,
    save_dual,
)


def gen_part2_figures() -> list[str]:
    generated: list[str] = []
    ae = load_json("areal/areal_exploratory.json")
    ah = load_json("areal/areal_heterogeneity.json")
    ad = load_json("areal/areal_dependence.json")
    sk = load_json("surface/surface_kriging.json")
    sg = load_json("surface/surface_gp.json")

    # fig19: Coropleta P5 CCS, 9 clasificadores GADF y Top 10 GADM
    p5_v = ae["patterns"]["P5"]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]
    p5_d = ae["patterns"]["P5"]["choropleth"]["supports"]["departments"]["variables"]["mask_cov_equiv"]
    depts = ae["dept_polygons"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, p5_v["values"], cmap="YlGnBu", label="Cob. equiv. C_i (P5)")
    add_scale_bar(ax)
    ax.set_title("(a) Cobertura equivalente CCS (775 celdas)")

    ax = axes[1]
    rk = p5_v["classifier_ranking"]
    yk = np.arange(len(rk))
    ax.barh(yk, [float(r["gadf"]) for r in rk], color=[PALETTE["teal"] if float(r["gadf"]) >= 0.79 else "#94A3B8" for r in rk])
    ax.set_yticks(yk); ax.set_yticklabels([r["label"] for r in rk], fontsize=6.6)
    ax.invert_yaxis(); ax.set_xlim(0.4, 0.90); ax.set_xlabel("GADF (bondad de ajuste de varianza)")
    ax.set_title("(b) Comparativa 9 clasificadores mapclassify")

    ax = axes[2]
    d_pairs = sorted(zip([d["department"] for d in depts], p5_d["values"]), key=lambda x: -x[1])[:10]
    yd = np.arange(len(d_pairs))
    ax.barh(yd, [v for _, v in d_pairs], color=PALETTE["navy"], alpha=0.86)
    ax.set_yticks(yd); ax.set_yticklabels([k for k, _ in d_pairs], fontsize=6.8)
    ax.invert_yaxis(); ax.set_xlabel("Cobertura equivalente CCS C_u (P5)")
    ax.set_title("(c) Top 10 unidades GADM 4.1 (P5)")
    fig.suptitle("Figura 5.13. Geovisualización coroplética sobre envolventes CCS y evaluación GADF (Cap. 11)", fontweight="bold", y=0.98)
    save_dual(fig, "fig19_areal_choropleth_gadm", footer="Fuente: areal_exploratory.json (Fisher-Jenks GADF = 0.8023 en P5 sobre 775 celdas de 20x20 km).")
    generated.append("fig19_areal_choropleth_gadm")

    # fig20: 6 matrices W, diagrama de Moran + permutaciones y correlograma
    wg = ae["patterns"]["P1"]["weights_gisa"]
    sch = wg["supports"]["grid"]["schemes"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    w_keys = ["queen", "rook", "knn4", "knn8", "dist", "kernel"]
    w_lbls = [sch[k]["label"].split(" (")[0] for k in w_keys]
    i_vals = [float(sch[k]["moran"]["I"]) for k in w_keys]
    yw = np.arange(len(w_keys))
    bars_w = ax.barh(yw, i_vals, color=PALETTE["blue"], alpha=0.88)
    ax.set_yticks(yw); ax.set_yticklabels(w_lbls, fontsize=7.0)
    ax.invert_yaxis(); ax.set_xlim(0.75, 1.03); ax.set_xlabel("I de Moran global (P1)")
    for b, v in zip(bars_w, i_vals):
        ax.text(v + 0.004, b.get_y() + b.get_height() / 2, f"{v:.4f}", va="center", fontsize=6.6)
    ax.set_title("(a) Sensibilidad a 6 especificaciones de W")

    ax = axes[1]
    ms = sch["queen"]["moran_scatter"]
    zx, wz = np.asarray(ms["z"], dtype=float), np.asarray(ms["wz"], dtype=float)
    ax.scatter(zx, wz, s=6, color=PALETTE["cyan"], alpha=0.55)
    xs_l = np.linspace(zx.min(), zx.max(), 40)
    ax.plot(xs_l, float(ms["slope"]) * xs_l, color=PALETTE["red"], lw=1.8, label=f"I = {ms['slope']:.4f} (p=0.001)")
    ax.axhline(0, color="#64748B", lw=0.8); ax.axvline(0, color="#64748B", lw=0.8)
    ax.set_xlabel("z (log_cov estandarizado)"); ax.set_ylabel("Rezago espacial Wz")
    ax.set_title("(b) Diagrama de dispersión de Moran (Queen)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[2]
    cg_l = wg["correlogram"]
    ax.plot([r["lag_km"] for r in cg_l], [r["moran_i"] for r in cg_l], marker="o", lw=1.9, color=PALETTE["navy"])
    ax.axhline(0.0, color=PALETTE["red"], ls="--", lw=1.2)
    ax.set_xlabel("Distancia entre centroides (km)"); ax.set_ylabel("I de Moran por banda")
    ax.set_title("(c) Correlograma espacial cada 50 km (P1)")
    ax.grid(True, linestyle=":", alpha=0.45)
    fig.suptitle("Figura 5.14. Matrices de pesos espaciales W, autocorrelación global y alcance espacial (Cap. 12)", fontweight="bold", y=0.98)
    save_dual(fig, "fig20_weights_moran_correlogram", footer="Fuente: areal_exploratory.json (999 permutaciones Monte Carlo; I ∈ [0.9327, 0.9750] en malla Queen).")
    generated.append("fig20_weights_moran_correlogram")

    # fig21: LISA 2x2 clásico (FDR) y colapso MAUP en 24 GADM
    lg = ae["patterns"]["P1"]["lisa"]["supports"]["grid"]["by_weight"]["queen"]
    ld = ae["patterns"]["P1"]["lisa"]["supports"]["departments"]["by_weight"]["queen"]
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.4))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, lg["local_i"], cmap="RdBu_r", label="I_i local (Queen, P1)")
    add_scale_bar(ax)
    ax.set_title("(a) I_i local LISA (775 celdas)", fontsize=8.8)

    lisa_cols = {"HH": "#DC2626", "LL": "#2563EB", "HL": "#F59E0B", "LH": "#06B6D4", "NS": "#E2E8F0"}
    patches = load_grid_patches()
    for ax_c, cats, tt in [
        (axes[1], lg["cat_fdr"], f"(b) LISA FDR 775 celdas (HH={lg['counts_fdr']['HH']}, LL={lg['counts_fdr']['LL']})"),
        (axes[2], ld["cat_fdr"], f"(c) LISA FDR 24 GADM (HH={ld['counts_fdr']['HH']}, LL={ld['counts_fdr']['LL']})"),
    ]:
        draw_basemap(ax_c, lw_w=0.95)
        polys_use = patches if len(cats) == len(patches) else [Polygon(dp["rings"][0], closed=True) for dp in depts]
        for cat, col in lisa_cols.items():
            sub = [p for p, c in zip(polys_use, cats) if c == cat]
            if sub:
                ax_c.add_collection(PatchCollection(sub, facecolor=col, edgecolor="#FFFFFF" if len(cats) > 30 else "#334155", lw=0.15 if len(cats) > 30 else 0.5, zorder=3, label=cat))
        for c_k in ["HH", "LL", "NS"]:
            ax_c.scatter([], [], color=lisa_cols[c_k], s=40, label=c_k)
        add_scale_bar(ax_c)
        ax_c.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.4)
        ax_c.set_title(tt)
    fig.suptitle("Figura 5.15. Detección local LISA bajo control Benjamini-Hochberg (FDR) y colapso por escala MAUP (Cap. 13)", fontweight="bold", y=0.98)
    save_dual(fig, "fig21_lisa_fdr_maup_collapse", footer="Fuente: areal_exploratory.json (en 775 celdas hay 170–288 HH bajo FDR; en 24 GADM cae a 0 HH por pérdida de potencia).")
    generated.append("fig21_lisa_fdr_maup_collapse")

    # fig22: OLS base + residuales + árbol de Anselin LM
    ah_p1 = ah["patterns"]["P1"]["responses"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, ah_p1["log_cov"]["cap14_ols"]["cell_maps"]["resid"], cmap="RdBu_r", label="Residual OLS log_cov")
    add_scale_bar(ax)
    ax.set_title(f"(a) Residuales OLS log_cov (I = {ah_p1['log_cov']['cap14_ols']['diagnostics']['moran_resid']['I']:.3f})")

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, ah_p1["mean_max_pp"]["cap14_ols"]["cell_maps"]["resid"], cmap="RdBu_r", label="Residual OLS max_pp (mm/h)")
    add_scale_bar(ax)
    ax.set_title(f"(b) Residuales OLS mean_max_pp (I = {ah_p1['mean_max_pp']['cap14_ols']['diagnostics']['moran_resid']['I']:.3f})")

    ax = axes[2]
    lms = ah_p1["log_cov"]["cap14_ols"]["diagnostics"]["lm_tests"][:4]
    ylm = np.arange(len(lms))
    stats_lm = [float(t["stat"]) for t in lms]
    bars_lm = ax.barh(ylm, stats_lm, color=[PALETTE["navy"], PALETTE["cyan"], PALETTE["red"], PALETTE["amber"]])
    ax.set_yticks(ylm); ax.set_yticklabels([t["label"].split(" (")[0] for t in lms], fontsize=7.0)
    ax.invert_yaxis(); ax.set_xscale("log"); ax.set_xlabel("Estadístico Multiplicador de Lagrange (escala log)")
    for b, v in zip(bars_lm, stats_lm):
        ax.text(v * 1.12, b.get_y() + b.get_height() / 2, f"{v:.1f}", va="center", fontsize=6.6)
    ax.set_xlim(1, max(stats_lm) * 3.5)
    ax.set_title(f"(c) Árbol de Anselin ({ah_p1['log_cov']['cap14_ols']['diagnostics']['decision']['branch']})")
    fig.suptitle("Figura 5.16. Ruptura de independencia en OLS base y diagnósticos de Multiplicadores de Lagrange (Cap. 14)", fontweight="bold", y=0.98)
    save_dual(fig, "fig22_ols_resid_anselin_lm", footer="Fuente: areal_heterogeneity.json (en las 7 fases Moran OLS ∈ [0.875, 0.956]; LM exige especificación espacial explícita).")
    generated.append("fig22_ols_resid_anselin_lm")

    # fig23: Regímenes, Chow y Multinivel (ICC)
    cm15 = ah_p1["log_cov"]["cap15_regimes_multilevel"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    for ln in cm15["simpson"]["lines"]:
        xs_s = np.array([ln["x_min"], ln["x_max"]])
        ys_s = ln["intercept"] + ln["slope"] * xs_s
        lw_s = 2.4 if "Global" in ln["group"] else 1.5
        ls_s = "--" if "Global" in ln["group"] else "-"
        ax.plot(xs_s, ys_s, lw=lw_s, ls=ls_s, label=f"{ln['group'].split(' (')[0]} (β={ln['slope']:+.4f})")
    ax.set_xlabel("Distancia a la costa (km)"); ax.set_ylabel("log(1 + C_i)")
    ax.set_title("(a) Paradoja de Simpson por regímenes")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=5.9)

    ax = axes[1]
    ris = sorted(cm15["multilevel"]["random_intercepts"], key=lambda x: x["random_intercept"])
    yi = np.arange(len(ris))
    vals_ri = [float(r["random_intercept"]) for r in ris]
    errs_ri = [1.96 * float(r["se"]) for r in ris]
    ax.errorbar(vals_ri, yi, xerr=errs_ri, fmt="o", ms=3.0, color=PALETTE["teal"], ecolor="#94A3B8", lw=1.0)
    ax.axvline(0.0, color=PALETTE["red"], ls="--", lw=1.1)
    ax.set_yticks(yi[::2]); ax.set_yticklabels([ris[i]["department"] for i in range(0, len(ris), 2)], fontsize=6.2)
    ax.set_xlabel("Intercepto aleatorio û_j (±1.96 EE)"); ax.set_title("(b) Gráfico oruga multinivel (24 GADM)")

    ax = axes[2]
    x_h = np.arange(len(PATTERNS))
    icc_n = [float(r["icc_null"]) * 100.0 for r in ah["all_datasets_summary"]]
    icc_c = [float(ah["patterns"][p]["responses"]["log_cov"]["cap15_regimes_multilevel"]["multilevel"]["icc_cond"]) * 100.0 for p in PATTERNS]
    ax.bar(x_h - 0.18, icc_n, width=0.35, color=PALETTE["navy"], label="ICC nulo (%)")
    ax.bar(x_h + 0.18, icc_c, width=0.35, color=PALETTE["cyan"], label="ICC condicional (%)")
    ax.set_xticks(x_h); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 100); ax.set_ylabel("Varianza inter-departamental (%)")
    ax.set_title("(c) ICC multinivel y Chow F ≤ 6,948.7")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)
    fig.suptitle("Figura 5.17. Regímenes fisiográficos (Chow), paradoja de Simpson y modelos jerárquicos multinivel (Cap. 15)", fontweight="bold", y=0.98)
    save_dual(fig, "fig23_regimes_chow_multilevel", footer="Fuente: areal_heterogeneity.json (ICC nulo: 69.9%–86.0%; todas las fases rechazan homogeneidad con p < 0.0001).")
    generated.append("fig23_regimes_chow_multilevel")

    # fig24: GWR vs MGWR mapas locales y R2_adj
    cm16 = ah_p1["log_cov"]["cap16_gwr_mgwr"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, cm16["cell_maps"]["gwr_betas"]["dist_coast_std"], cmap="RdBu_r", label="β̂_GWR dist. costa (P1)")
    add_scale_bar(ax)
    ax.set_title("(a) Heterogeneidad local GWR (β̂ dist. costa)")

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, cm16["cell_maps"]["local_r2"], cmap="viridis", label="R² local GWR", vmin=0.4, vmax=1.0)
    add_scale_bar(ax)
    ax.set_title("(b) Ajuste local GWR adaptativo (P1)")

    ax = axes[2]
    x_m = np.arange(len(PATTERNS))
    ax.plot(x_m, [float(r["ols_r2"]) for r in ah["all_datasets_summary"]], marker="^", lw=1.6, color="#64748B", label="OLS global")
    ax.plot(x_m, [float(r["mgwr_r2_adj"]) for r in ah["all_datasets_summary"]], marker="s", lw=1.8, color=PALETTE["teal"], label="MGWR multiescala")
    ax.plot(x_m, [float(r["gwr_r2_adj"]) for r in ah["all_datasets_summary"]], marker="o", lw=1.9, color=PALETTE["blue"], label="GWR bisquare adapt.")
    ax.set_xticks(x_m); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.3, 1.03); ax.set_ylabel("R² ajustado")
    ax.set_title("(c) OLS vs MGWR vs GWR en P1..P6.2")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)
    fig.suptitle("Figura 5.18. Regresión Geográficamente Ponderada (GWR) y Multiescala (MGWR) en Soporte II (Cap. 16)", fontweight="bold", y=0.98)
    save_dual(fig, "fig24_gwr_mgwr_local_betas", footer="Fuente: areal_heterogeneity.json (GWR R²_adj ∈ [0.970, 0.993] con k ≈ 36–38; MGWR reduce Moran residual hasta 0.517–0.770).")
    generated.append("fig24_gwr_mgwr_local_betas")

    # fig25: Torneo 8 modelos SAR/SDM, impactos LeSage-Pace y propagación de shock
    cm17 = ad["patterns"]["P1"]["responses"]["log_cov"]["cap17_sar"]
    t8 = cm17["tournament"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    ax = axes[0]
    m_keys = [r["key"] for r in t8]
    aics = [float(r["aic"]) for r in t8]
    ax.barh(np.arange(len(m_keys)), aics, color=[PALETTE["teal"] if k in {"SDM", "SAR"} else (PALETTE["amber"] if k == "GNS" else PALETTE["navy"]) for k in m_keys])
    ax.set_yticks(np.arange(len(m_keys))); ax.set_yticklabels(m_keys, fontsize=7.0)
    ax.invert_yaxis(); ax.set_xlabel("AIC (P1 log_cov; menor = mejor)")
    ax.set_title("(a) Jerarquía 8 modelos SAR (GNS: id. débil)")

    ax = axes[1]
    imps = cm17["models"]["SDM"]["impacts"]
    xi = np.arange(len(imps))
    ax.bar(xi - 0.22, [float(r["direct"]) for r in imps], width=0.22, color=PALETTE["blue"], label="Directo")
    ax.bar(xi, [float(r["indirect"]) for r in imps], width=0.22, color=PALETTE["red"], label="Indirecto (spillover)")
    ax.bar(xi + 0.22, [float(r["total"]) for r in imps], width=0.22, color=PALETTE["navy"], label="Total")
    ax.axhline(0, color="#64748B", lw=0.8)
    ax.set_xticks(xi); ax.set_xticklabels([r["name"].replace("_std", "") for r in imps], rotation=15, fontsize=6.6)
    ax.set_ylabel("Impacto marginal (SDM)"); ax.set_title("(b) Descomposición LeSage–Pace")
    ax.legend(loc="best", frameon=True, facecolor="white", fontsize=6.2)

    ax = axes[2]
    draw_basemap(ax, lw_w=0.95)
    shk = cm17["shock_maps"]["choco"]
    add_grid_choropleth(fig, ax, shk["sar_global"], cmap="YlOrRd", label="Propagación global SAR (Chocó)")
    add_scale_bar(ax)
    ax.set_title("(c) Propagación (I − ρW)⁻¹ desde Chocó")
    fig.suptitle("Figura 5.19. Modelos autorregresivos SAR/SDM, derrames espaciales LeSage-Pace y multiplicador global (Cap. 17)", fontweight="bold", y=0.98)
    save_dual(fig, "fig25_sar_sdm_impacts_shock", footer="Fuente: areal_dependence.json (en P1 OLS AIC=840.3 cae a SDM -1,907.3; ρ̂ ∈ [0.998, 1.000] por solapamiento CCS).")
    generated.append("fig25_sar_sdm_impacts_shock")

    # fig26: CAR/BYM Q dispersa vs SAR Sigma, campo latente y log_cov vs mean_max_pp
    cm18 = ad["patterns"]["P1"]["responses"]["log_cov"]["cap18_car"]
    mstruct = ad["matrix_structure"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    ax = axes[0]
    q_mat = np.asarray(mstruct["q_car_precision"], dtype=float)
    ax.imshow(q_mat != 0, cmap="Blues", aspect="auto")
    ax.set_xlabel("24 unidades GADM"); ax.set_ylabel("24 unidades GADM")
    ax.set_title(f"(a) Precisión dispersa Q=D−W ({mstruct['car_pct_nonzero']:.1f}% ≠ 0 vs Σ 100%)")

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    add_grid_choropleth(fig, ax, cm18["models"]["BYM"]["latent_u"], cmap="RdBu_r", label="Campo latente estructurado u_i (BYM)")
    add_scale_bar(ax)
    ax.set_title(f"(b) Campo BYM P1 ({cm18['bym_struct_share_pct']:.0f}% estructurado)")

    ax = axes[2]
    x_c = np.arange(len(PATTERNS))
    m_cov = [float(ad["patterns"][p]["responses"]["log_cov"]["cap17_sar"]["models"]["SDM"]["moran_resid_i"]) for p in PATTERNS]
    m_pp = [float(ad["patterns"][p]["responses"]["mean_max_pp"]["cap17_sar"]["models"]["SDM"]["moran_resid_i"]) for p in PATTERNS]
    ax.bar(x_c - 0.18, m_cov, width=0.35, color=PALETTE["amber"], label="SDM residual · log_cov")
    ax.bar(x_c + 0.18, m_pp, width=0.35, color=PALETTE["teal"], label="SDM residual · mean_max_pp")
    ax.set_xticks(x_c); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("I de Moran residual (Queen)")
    ax.set_title("(c) Limpieza residual: cobertura vs lluvia pico")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.4)
    fig.suptitle("Figura 5.20. Modelos condicionales CAR/ICAR/Leroux/BYM y contraste entre cobertura CCS y severidad pluvial (Cap. 18)", fontweight="bold", y=0.98)
    save_dual(fig, "fig26_car_bym_sparse_q_contrast", footer="Fuente: areal_dependence.json (en mean_max_pp SDM reduce I residual hasta 0.0616 en P5 y 0.0952 en P4).")
    generated.append("fig26_car_bym_sparse_q_contrast")

    # fig27: Soporte III A2.2 P_max píxeles, ciclo mensual A10 e IDW sensibilidad
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    pts4 = np.asarray(sk["patterns"]["P4"]["kriging"]["cv_points"], dtype=float)
    sc4 = ax.scatter(pts4[:, 0], pts4[:, 1], c=pts4[:, 2], s=5.0, cmap="viridis", vmin=pts4[:, 2].min(), vmax=np.percentile(pts4[:, 2], 98), alpha=0.88, lw=0, zorder=4)
    fig.colorbar(sc4, ax=ax, shrink=0.78, pad=0.02).set_label("P_max P4 (mm/h)")
    add_scale_bar(ax)
    ax.set_title("(a) Píxeles físicos id_xmax (P4 n=2,254)")

    ax = axes[1]
    cols_m = ["#0F766E", "#1D4ED8", "#B45309", "#DC2626", "#7C3AED"]
    for j, reg in enumerate(sk["patterns"]["P4"]["monthly_regional_a10"]):
        ax.plot(reg["months"], reg["medians_mmh"], marker="o", ms=3.2, lw=1.6, color=cols_m[j % len(cols_m)], label=reg["macroregion"])
    ax.set_xticks(range(1, 13)); ax.set_xlabel("Mes"); ax.set_ylabel("Mediana C_Pmax (mm/h)")
    ax.set_title("(b) Ciclo mensual regional Ec. A10 (P4)")
    ax.grid(True, linestyle=":", alpha=0.45); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=5.8)

    ax = axes[2]
    sens = sk["patterns"]["P1"]["deterministic"]["idw_sensitivity"]
    p_vals = sorted({float(r["power_p"]) for r in sens})
    k_vals = sorted({int(r["k_neighbors"]) for r in sens})
    mat_idw = np.full((len(p_vals), len(k_vals)), np.nan)
    for r in sens:
        mat_idw[p_vals.index(float(r["power_p"])), k_vals.index(int(r["k_neighbors"]))] = float(r["rmse"])
    im_i = ax.imshow(mat_idw, cmap="magma_r", aspect="auto")
    ax.set_xticks(range(len(k_vals))); ax.set_xticklabels([str(k) for k in k_vals])
    ax.set_yticks(range(len(p_vals))); ax.set_yticklabels([f"{p:g}" for p in p_vals])
    for i in range(len(p_vals)):
        for j in range(len(k_vals)):
            ax.text(j, i, f"{mat_idw[i, j]:.2f}", ha="center", va="center", fontsize=6.6, color="#0F172A" if mat_idw[i, j] < np.nanmedian(mat_idw) else "white")
    fig.colorbar(im_i, ax=ax, shrink=0.80, pad=0.02).set_label("RMSE LOOCV (mm/h)")
    ax.set_xlabel("Vecinos k"); ax.set_ylabel("Potencia p"); ax.set_title("(c) Sensibilidad IDW (P1 opt p=0.5, k=24)")
    fig.suptitle("Figura 5.21. Localización física de P_max (Ecs. A7-A10) e interpolación determinística IDW (Cap. 19)", fontweight="bold", y=0.98)
    save_dual(fig, "fig27_pmax_pixels_monthly_det", footer="Fuente: surface_kriging.json (2,254–2,466 píxeles activos sobre 2,520 posibles en W; empates preservados sin prorrateo).")
    generated.append("fig27_pmax_pixels_monthly_det")

    # fig28: Variografía (estimadores, 5 modelos WLS y anisotropía)
    vp = sk["patterns"]["P1"]["variography"]
    lags = vp["base_experimental"]["lag_centers_km"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    for e, col in zip(vp["estimator_sensitivity"], ["#0F172A", "#0284C7", "#D97706", "#7C3AED"]):
        ax.plot(e["lag_centers_km"], e["semivariance"], marker="o", ms=2.8, lw=1.5, color=col, label=f"{e['estimator'].capitalize()} (R²={e['fit_best']['r2_vario']:.2f})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza γ(h)")
    ax.set_title("(a) Matheron vs. estimadores robustos")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.2)

    ax = axes[1]
    ax.scatter(lags, vp["base_experimental"]["semivariance"], color="#0F172A", s=20, zorder=5, label="Experimental")
    for mk, col in [("spherical", "#2563EB"), ("exponential", "#DC2626"), ("gaussian", "#16A34A"), ("cubic", "#9333EA"), ("matern", "#EA580C")]:
        md = vp["models_raw"][mk]
        ax.plot(lags, md["curve_semivariance"], lw=1.5, color=col, label=f"{md['label']} ({md['r2_vario']:.2f})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza ajustada")
    ax.set_title("(b) 5 modelos teóricos WLS (P1)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.0)

    ax = axes[2]
    for d, col in zip(vp["anisotropy"]["directions"], ["#0F766E", "#2563EB", "#DC2626", "#9333EA"]):
        ax.plot(d["lag_centers_km"], d["semivariance"], marker="o", ms=2.6, lw=1.4, color=col, label=f"{d['label']} (a={d['range_km']:.0f})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza direccional")
    ax.set_title(f"(c) Anisotropía direccional ({vp['anisotropy']['anisotropy_ratio']:.2f}×)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.0)
    fig.suptitle("Figura 5.22. Variografía empírica, ajuste por mínimos cuadrados ponderados y anisotropía (Cap. 20)", fontweight="bold", y=0.98)
    save_dual(fig, "fig28_variography_models_anis", footer="Fuente: surface_kriging.json (razón pepita C0/(C0+C1) ∈ [0.470 en P3, 0.861 en P1]).")
    generated.append("fig28_variography_models_anis")

    # fig29: Kriging SK, OK, UK_phys medias y desviación estándar sigma_K
    kg = sk["patterns"]["P1"]["kriging"]["grids"]
    fig, axes = plt.subplots(2, 3, figsize=(11.8, 7.6))
    for j, (key, title_b) in enumerate([("SK", "Kriging Simple (KS)"), ("OK", "Kriging Ordinario (KO)"), ("UK_phys", "Kriging Universal fisio.")]):
        ax_p = axes[0, j]
        draw_basemap(ax_p, lw_w=0.9, xlabel=False)
        im_p = ax_p.imshow(raster_array(kg[key]["pred"]), extent=raster_extent(kg[key]["pred"]), origin="upper", cmap="viridis", vmin=6.5, vmax=23.5, alpha=0.9, zorder=3)
        fig.colorbar(im_p, ax=ax_p, shrink=0.78, pad=0.02).set_label("P_max est. (mm/h)")
        add_scale_bar(ax_p); ax_p.set_title(f"({chr(97+j)}) {title_b} (P1)")

        ax_s = axes[1, j]
        draw_basemap(ax_s, lw_w=0.9)
        im_s = ax_s.imshow(raster_array(kg[key]["std"]), extent=raster_extent(kg[key]["std"]), origin="upper", cmap="magma", alpha=0.9, zorder=3)
        fig.colorbar(im_s, ax=ax_s, shrink=0.78, pad=0.02).set_label("σ_K (mm/h)")
        add_scale_bar(ax_s); ax_s.set_title(f"({chr(100+j)}) Desv. estándar σ_K ({key})")
    fig.suptitle("Figura 5.23. Superficies continuas Kriging (KS, KO, KU) y mapas de incertidumbre geométrica σ_K (Cap. 21)", fontweight="bold", y=0.98)
    save_dual(fig, "fig29_kriging_sk_ok_uk_sigma", footer="Fuente: surface_kriging.json (grilla 50×62 en EPSG:9377; σ_K crece donde se rarifican píxeles observados).")
    generated.append("fig29_kriging_sk_ok_uk_sigma")

    # fig30: Validación cruzada Kriging (LOOCV vs Block5), residuales z_i y MSDR
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    xk = np.arange(len(PATTERNS))
    k_sum = sk["all_datasets_summary"]
    ax.bar(xk - 0.24, [r["rmse_idw"] for r in k_sum], width=0.24, color="#94A3B8", label="IDW LOOCV")
    ax.bar(xk, [r["best_loocv_rmse"] for r in k_sum], width=0.24, color=PALETTE["cyan"], label="Mejor Kriging LOOCV")
    ax.bar(xk + 0.24, [r["best_block5_rmse"] for r in k_sum], width=0.24, color=PALETTE["orange"], label="Mejor Kriging Block5")
    ax.set_xticks(xk); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("RMSE (mm/h)")
    ax.set_title("(a) Torneo CV Kriging en P1..P6.2")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.2)

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    pts1 = np.asarray(sk["patterns"]["P1"]["kriging"]["cv_points"], dtype=float)
    z_col = sk["patterns"]["P1"]["kriging"]["cv_columns"].index("z_ok_lo")
    sc_z = ax.scatter(pts1[:, 0], pts1[:, 1], c=np.clip(pts1[:, z_col], -3, 3), s=5.0, cmap="RdBu_r", vmin=-3, vmax=3, alpha=0.88, lw=0, zorder=4)
    fig.colorbar(sc_z, ax=ax, shrink=0.78, pad=0.02).set_label("z_i = (y - ŷ)/σ_K")
    add_scale_bar(ax); ax.set_title("(b) Residuales estandarizados OK (P1)")

    ax = axes[2]
    ax.bar(xk, [r["msdr_ok"] for r in k_sum], color=PALETTE["teal"], alpha=0.86, label="MSDR OK observado")
    ax.axhline(1.0, color=PALETTE["red"], ls="--", lw=1.5, label="Ideal (MSDR = 1.0)")
    ax.set_xticks(xk); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.75, 1.22); ax.set_ylabel("MSDR")
    ax.set_title("(c) Calibración de incertidumbre MSDR")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    fig.suptitle("Figura 5.24. Validación cruzada LOOCV frente a Spatial Block 5-Fold y calibración MSDR (Cap. 21)", fontweight="bold", y=0.98)
    save_dual(fig, "fig30_kriging_cv_msdr_resid", footer="Fuente: surface_kriging.json (MSDR ∈ [0.981, 1.109]; en Block5 dominan UK_linear, UK_quad o UK_phys).")
    generated.append("fig30_kriging_cv_msdr_resid")

    # fig31: Procesos Gaussianos: transecto Cholesky, navaja de Occam LML y ARD 4D
    gf1 = sg["patterns"]["P1"]["foundations"]
    tr = gf1["transects"][gf1["best_lml_kernel"]]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    xs_t = np.asarray(tr["x_km"], dtype=float)
    ax.fill_between(xs_t, tr["ci95_lo"], tr["ci95_hi"], color="#93C5FD", alpha=0.38, label="Banda ±2σ_pred")
    for idx_s, smp in enumerate(tr["samples"][:6]):
        ax.plot(xs_t, smp, color=PALETTE["cyan"], lw=0.85, alpha=0.45, label="Muestras Cholesky" if idx_s == 0 else None)
    ax.plot(xs_t, tr["mean"], color=PALETTE["navy"], lw=2.0, label="Media posterior μ_*")
    obs_b = np.asarray(tr["observed_band"], dtype=float)
    if len(obs_b) > 0:
        ax.scatter(obs_b[:, 0], obs_b[:, 1], s=12, color=PALETTE["red"], alpha=0.72, zorder=5, label="Píxeles ±30 km")
    ax.set_xlabel("Este EPSG:9377 (km)"); ax.set_ylabel("P_max (mm/h)")
    ax.set_title(f"(a) Transecto Pacífico-Andes ({gf1['best_lml_kernel']})")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.0)

    ax = axes[1]
    prof = gf1["lml_profile"]
    ls_k = [float(r["length_scale_km"]) for r in prof]
    ax.plot(ls_k, [float(r["lml"]) for r in prof], marker="o", ms=2.8, lw=1.8, color=PALETTE["navy"], label="LML total")
    ax.plot(ls_k, [float(r["data_fit"]) for r in prof], ls="--", lw=1.4, color=PALETTE["cyan"], label="Ajuste datos")
    ax.plot(ls_k, [float(r["complexity_penalty"]) for r in prof], ls=":", lw=1.5, color=PALETTE["red"], label="-½ log|K|")
    ax.set_xscale("log"); ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Escala ℓ (km)"); ax.set_ylabel("Log-verosimilitud")
    ax.set_title("(b) Navaja de Occam bayesiana (LML)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.2)

    ax = axes[2]
    ard = gf1["ard_relevance"]
    ya = np.arange(len(ard))
    shs = [float(a["share_pct"]) for a in ard]
    ax.barh(ya, shs, color=[PALETTE["blue"], PALETTE["teal"], PALETTE["amber"], PALETTE["purple"]])
    ax.set_yticks(ya); ax.set_yticklabels([a["feature"] for a in ard], fontsize=7.0)
    ax.invert_yaxis(); ax.set_xlim(0, max(shs) * 1.28); ax.set_xlabel("Relevancia inversa ARD (%)")
    for idx_a, (v, row) in enumerate(zip(shs, ard)):
        ax.text(v + 1.0, idx_a, f"{v:.1f}% (ℓ={row['length_scale_std']:.2f})", va="center", fontsize=6.4)
    ax.set_title("(c) Ponderación ARD 4D (P1)")
    fig.suptitle("Figura 5.25. Procesos Gaussianos exactos: muestreo Cholesky, LML y relevancia fisiográfica ARD (Cap. 22)", fontweight="bold", y=0.98)
    save_dual(fig, "fig31_gp_cholesky_occam_ard", footer="Fuente: surface_gp.json (gradiente LML analítico exacto; posición espacial retiene 87.8% de relevancia en P1).")
    generated.append("fig31_gp_cholesky_occam_ard")

    # fig32: Equivalencia GP <-> Kriging (mapa operacional + torneo NLPD)
    ee1 = sg["patterns"]["P1"]["equivalence_and_extensions"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    dg = ee1["equivalence"]["diff_grid"]
    im_d = ax.imshow(raster_array(dg), extent=raster_extent(dg), origin="upper", cmap="RdBu_r", vmin=-2.0, vmax=2.0, alpha=0.9, zorder=3)
    fig.colorbar(im_d, ax=ax, shrink=0.78, pad=0.02).set_label("GP(LML) − OK(WLS) (mm/h)")
    add_scale_bar(ax)
    ax.set_title(f"(a) Diferencia operacional (r={ee1['equivalence']['operational_contrast']['grid_pearson_r']:.4f})")

    ax = axes[1]
    cvt_lo = ee1["cv_tournament"]["loocv"]
    cvt_b5 = ee1["cv_tournament"]["spatial_block5"]
    ms_nm = [r["method"] for r in cvt_lo]
    ym2 = np.arange(len(ms_nm))
    ax.barh(ym2 - 0.18, [float(r["rmse"]) for r in cvt_lo], height=0.35, color=PALETTE["cyan"], label="LOOCV")
    ax.barh(ym2 + 0.18, [float(r["rmse"]) for r in cvt_b5], height=0.35, color=PALETTE["orange"], label="Block 5-Fold")
    ax.set_yticks(ym2); ax.set_yticklabels(ms_nm, fontsize=6.4)
    ax.invert_yaxis(); ax.set_xlim(left=6.2); ax.set_xlabel("RMSE (mm/h)")
    ax.set_title("(b) Torneo unificado Kriging vs GP (P1)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.2)

    ax = axes[2]
    nlpd_r = [r for r in cvt_lo if r.get("nlpd") is not None]
    yn = np.arange(len(nlpd_r))
    ax.barh(yn, [float(r["nlpd"]) for r in nlpd_r], color=PALETTE["teal"], alpha=0.88)
    ax.set_yticks(yn); ax.set_yticklabels([r["method"] for r in nlpd_r], fontsize=6.4)
    ax.invert_yaxis(); ax.set_xlim(left=3.24); ax.set_xlabel("NLPD (menor = mejor calibración)")
    ax.set_title("(c) Pérdida probabilística NLPD (LOOCV)")
    fig.suptitle("Figura 5.26. Equivalencia GP↔KO (Δ ≤ 1.56×10⁻⁷ mm/h) y torneo emparejado RMSE/NLPD (Cap. 23)", fontweight="bold", y=0.98)
    save_dual(fig, "fig32_gp_kriging_equiv_nlpd", footer="Fuente: surface_gp.json (diccionario exacto a_Exp=3ℓ, a_Gauss=√6·ℓ; GP gana LOOCV en P2, P3, P4 y P6.1).")
    generated.append("fig32_gp_kriging_equiv_nlpd")

    # fig33: GPC Laplace (>= P75) y LGCP Laplace sobre 775 celdas
    ee3 = sg["patterns"]["P3"]["equivalence_and_extensions"]
    g_sum = sg["all_datasets_summary"]
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 7.6))
    ax = axes[0, 0]
    draw_basemap(ax, lw_w=0.9, xlabel=False)
    pg3 = ee3["gpc"]["prob_grid"]
    im_gp = ax.imshow(raster_array(pg3), extent=raster_extent(pg3), origin="upper", cmap="YlOrRd", vmin=0, vmax=1, alpha=0.9, zorder=3)
    fig.colorbar(im_gp, ax=ax, shrink=0.78, pad=0.02).set_label("P(P_max ≥ P75)")
    add_scale_bar(ax); ax.set_title(f"(a) Probabilidad GPC Laplace P3 (AUC = {sg['patterns']['P3']['summary']['gpc_auc']:.4f})")

    ax = axes[0, 1]
    bins3 = ee3["gpc"]["calibration_bins"]
    ax.plot([0, 1], [0, 1], ls="--", color="#64748B", lw=1.2, label="Calibración ideal")
    ax.plot([b["pred_mean"] for b in bins3], [b["obs_freq"] for b in bins3], marker="o", lw=1.8, color=PALETTE["blue"], label="GPC Laplace (AUC=0.858)")
    ax.plot([b["pred_mean"] for b in bins3], [b["logit_mean"] for b in bins3], marker="s", ls=":", lw=1.5, color=PALETTE["red"], label="GLM Logit lineal (0.803)")
    ax.set_xlabel("Probabilidad predicha"); ax.set_ylabel("Frecuencia empírica"); ax.set_title("(b) Calibración GPC vs Logit lineal (P3)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.4)

    ax = axes[1, 0]
    draw_basemap(ax, lw_w=0.9)
    z3 = np.asarray(ee3["lgcp"]["z_latent"], dtype=float)
    zm = max(0.5, float(np.max(np.abs(z3))))
    add_grid_choropleth(fig, ax, z3, cmap="RdBu_r", label="Campo latente z(s) en log λ", vmin=-zm, vmax=zm)
    add_scale_bar(ax); ax.set_title("(c) Campo latente LGCP en 775 celdas (P3)")

    ax = axes[1, 1]
    xg2 = np.arange(len(PATTERNS))
    ax.bar(xg2 - 0.18, [float(r["lgcp_moran_ppm"]) for r in g_sum], width=0.35, color=PALETTE["red"], alpha=0.85, label="Residual Poisson PPM")
    ax.bar(xg2 + 0.18, [float(r["lgcp_moran_gp"]) for r in g_sum], width=0.35, color=PALETTE["teal"], alpha=0.9, label="Residual LGCP Laplace")
    ax.axhline(0.0, color="#0F172A", lw=0.9)
    ax.set_xticks(xg2); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("I de Moran residual (Queen)")
    ax.set_title("(d) Eliminación de autocorrelación residual: PPM → LGCP")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.4)
    fig.suptitle("Figura 5.27. Clasificación no gaussiana GPC (>= P75) y Proceso de Cox Log-Gaussiano LGCP (Cap. 23)", fontweight="bold", y=0.98)
    save_dual(fig, "fig33_gpc_lgcp_laplace", footer="Fuente: surface_gp.json (LGCP reduce φ̂ en P3 de 60.94 a 1.93 y eleva pseudo-R² en P1 de 8.0% a 90.1%).")
    generated.append("fig33_gpc_lgcp_laplace")

    # fig34: Sensibilidad de 77 corridas sobre 11 ejes (Anexo A)
    sm = load_sensitivity_csv()
    axis_labels = {
        "eje1_window_w": "Eje 1 · Ventana W",
        "eje2_quadrat_maup": "Eje 2 · Cuadrante MAUP",
        "eje3_kde_bandwidth": "Eje 3 · Banda KDE h",
        "eje4_dbscan_params": "Eje 4 · Parám. DBSCAN",
        "eje5_temporal_exposure": "Eje 5 · Exposición temp.",
        "eje6_trajectory_dependence_p4": "Eje 6 · Dep. trayectoria P4",
        "eje7_censoring_truncation": "Eje 7 · Censura/trunc.",
        "eje8_qc_anomalies": "Eje 8 · QC anomalías",
        "eje9_null_model_hom_vs_inhom": "Eje 9 · Nulo hom. vs inhom.",
        "eje10_distance_edge_correction": "Eje 10 · Corrección borde",
        "eje11_tie_break_censoring": "Eje 11 · Empates P5–P6",
    }
    ax_grp = sm.groupby("axis_name").agg(n=("variant_id", "count"), max_abs_pct=("delta_pct", lambda s: float(np.nanmax(np.abs(s))))).reset_index().sort_values("max_abs_pct", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))
    ax = axes[0]
    ys = np.arange(len(ax_grp))
    ax.barh(ys, ax_grp["max_abs_pct"], color=PALETTE["navy"], alpha=0.86)
    ax.set_yticks(ys); ax.set_yticklabels([axis_labels.get(a, a.replace("_", " ")) for a in ax_grp["axis_name"]], fontsize=7.6)
    ax.set_xlabel("Máxima variación relativa absoluta (|Δ%|)"); ax.set_title("(a) Impacto máximo en los 11 ejes (77 corridas)")
    for idx_y, (v, cnt) in enumerate(zip(ax_grp["max_abs_pct"], ax_grp["n"])):
        ax.text(v + 2.5, idx_y, f"{v:.1f}% (n={cnt})", va="center", fontsize=6.9)
    ax.set_xlim(0, max(ax_grp["max_abs_pct"]) * 1.30)

    ax = axes[1]
    stab_cnt = sm["stability"].value_counts()
    ax.bar(range(len(stab_cnt)), stab_cnt.values, color=[PALETTE["teal"], PALETTE["amber"], PALETTE["red"], PALETTE["cyan"]][: len(stab_cnt)])
    ax.set_xticks(range(len(stab_cnt))); ax.set_xticklabels(stab_cnt.index, rotation=15, fontsize=7.2)
    ax.set_ylabel("Número de variantes evaluadas"); ax.set_title("(b) Distribución de estabilidad metrológica")
    for idx_b, v in enumerate(stab_cnt.values):
        ax.text(idx_b, v + 0.6, str(v), ha="center", fontsize=7.4, fontweight="bold")
    fig.suptitle("Figura A.1. Síntesis de la matriz de sensibilidad metodológica (77 corridas sobre 11 ejes)", fontweight="bold", y=0.98)
    save_dual(fig, "fig34_sensitivity_11_axes", footer="Fuente: outputs/part_01/tables/sensitivity_matrix.csv (auditoría cuantitativa de robustez ante perturbaciones de diseño).")
    generated.append("fig34_sensitivity_11_axes")

    return generated
