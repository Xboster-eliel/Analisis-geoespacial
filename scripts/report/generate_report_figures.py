#!/usr/bin/env python
"""Generate offline publication-grade synthesis and annex figures for the final report.

All maps use EPSG:9377 metric coordinates (km), GADM 24-department boundaries,
explicit CRS annotation, north arrow, 100 km graphical scale bar, and colorblind-safe
palettes. Zero online tile dependencies.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MplPolygon
import numpy as np
from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_FIG_DIR = ROOT / "outputs" / "informe_final" / "figures"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.0,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "axes.edgecolor": "#475569",
    "axes.linewidth": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "#F8FAFC",
})

LISA_COLORS = {
    "HH": "#D7191C",
    "LL": "#2C7BB6",
    "HL": "#FDAE61",
    "LH": "#ABD9E9",
    "NS": "#E2E8F0",
}

REGIME_COLORS = {
    "Andes Occidentales": "#1B9E77",
    "Andes Orientales": "#D95F02",
    "Caribe–Bajo Magdalena": "#7570B3",
    "Pacífico–Chocó": "#E7298A",
    "Sector Marítimo": "#66A61E",
}

DATASET_LABELS = {
    "P1": "P1 (Iniciación)",
    "P2": "P2 (Disipación)",
    "P3": "P3 (Ocupación)",
    "P4": "P4 (Máx. max_pp)",
    "P5": "P5 (Máx. area_tb)",
    "P6_1": "P6.1 (Centroide)",
    "P6_2": "P6.2 (Larga dur.)",
}


def load_json(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def build_polygon_patches(rings_list: list[list[list[list[float]]]]) -> tuple[list[MplPolygon], list[int]]:
    patches: list[MplPolygon] = []
    owners: list[int] = []
    for idx, rings in enumerate(rings_list):
        for ring in rings:
            if len(ring) >= 3:
                patches.append(MplPolygon(ring, closed=True))
                owners.append(idx)
    return patches, owners


def add_carto_chrome(
    ax: plt.Axes,
    dept_rings: list[list[list[list[float]]]],
    w_bounds: tuple[float, float, float, float],
    show_ylabel: bool = True,
    scale_km: float = 100.0,
) -> None:
    xmin, xmax, ymin, ymax = w_bounds
    # GADM borders overlay
    d_patches, _ = build_polygon_patches(dept_rings)
    pc = PatchCollection(
        d_patches,
        facecolor="none",
        edgecolor="#0F172A",
        linewidth=0.55,
        alpha=0.65,
        zorder=4,
    )
    ax.add_collection(pc)

    # Window W boundary
    w_rect = mpatches.Rectangle(
        (xmin, ymin),
        xmax - xmin,
        ymax - ymin,
        fill=False,
        edgecolor="#0F172A",
        linestyle="--",
        linewidth=0.9,
        zorder=5,
    )
    ax.add_patch(w_rect)

    pad_x = (xmax - xmin) * 0.04
    pad_y = (ymax - ymin) * 0.04
    ax.set_xlim(xmin - pad_x, xmax + pad_x)
    ax.set_ylim(ymin - pad_y, ymax + pad_y)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("Este EPSG:9377 (km)")
    if show_ylabel:
        ax.set_ylabel("Norte EPSG:9377 (km)")
    else:
        ax.set_yticklabels([])

    # Graphical scale bar (bottom-left inside W)
    sx0 = xmin + (xmax - xmin) * 0.05
    sy0 = ymin + (ymax - ymin) * 0.05
    ax.plot([sx0, sx0 + scale_km], [sy0, sy0], color="#0F172A", lw=2.2, zorder=7)
    ax.plot([sx0, sx0], [sy0 - 6, sy0 + 6], color="#0F172A", lw=1.2, zorder=7)
    ax.plot([sx0 + scale_km, sx0 + scale_km], [sy0 - 6, sy0 + 6], color="#0F172A", lw=1.2, zorder=7)
    ax.text(
        sx0 + scale_km / 2.0,
        sy0 + 11,
        f"{int(scale_km)} km",
        ha="center",
        va="bottom",
        fontsize=6.5,
        fontweight="bold",
        color="#0F172A",
        bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.75),
        zorder=8,
    )

    # North arrow (top-right inside frame)
    nx = xmax - (xmax - xmin) * 0.06
    ny_bot = ymax - (ymax - ymin) * 0.14
    ny_top = ymax - (ymax - ymin) * 0.05
    ax.annotate(
        "N",
        xy=(nx, ny_top),
        xytext=(nx, ny_bot),
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color="#0F172A",
        arrowprops=dict(arrowstyle="-|>", color="#0F172A", lw=1.2),
        zorder=8,
    )


def plot_cell_choropleth(
    ax: plt.Axes,
    cells: list[dict[str, Any]],
    values: list[float],
    dept_rings: list[list[list[list[float]]]],
    w_bounds: tuple[float, float, float, float],
    cmap: str = "viridis",
    vmin: float | None = None,
    vmax: float | None = None,
    cbar_label: str = "",
    title: str = "",
    show_ylabel: bool = True,
) -> None:
    patches, owners = build_polygon_patches([c["rings"] for c in cells])
    vals = np.array([values[i] for i in owners], dtype=float)
    pc = PatchCollection(patches, cmap=cmap, edgecolor="#CBD5E1", linewidth=0.15, zorder=2)
    pc.set_array(vals)
    if vmin is not None and vmax is not None:
        pc.set_clim(vmin, vmax)
    ax.add_collection(pc)
    add_carto_chrome(ax, dept_rings, w_bounds, show_ylabel=show_ylabel)
    ax.set_title(title, pad=6)
    cbar = plt.colorbar(pc, ax=ax, fraction=0.044, pad=0.025, shrink=0.88)
    cbar.ax.tick_params(labelsize=6.8)
    if cbar_label:
        cbar.set_label(cbar_label, fontsize=7.2)


def plot_cell_categorical(
    ax: plt.Axes,
    cells: list[dict[str, Any]],
    cats: list[str],
    color_map: dict[str, str],
    dept_rings: list[list[list[list[float]]]],
    w_bounds: tuple[float, float, float, float],
    title: str,
    show_ylabel: bool = True,
    legend_counts: bool = True,
) -> None:
    patches, owners = build_polygon_patches([c["rings"] for c in cells])
    facecolors = [color_map.get(cats[i], "#CBD5E1") for i in owners]
    pc = PatchCollection(patches, facecolor=facecolors, edgecolor="#94A3B8", linewidth=0.15, zorder=2)
    ax.add_collection(pc)
    add_carto_chrome(ax, dept_rings, w_bounds, show_ylabel=show_ylabel)
    ax.set_title(title, pad=6)
    handles = []
    for k, col in color_map.items():
        cnt = sum(1 for c in cats if c == k)
        lbl = f"{k} ({cnt})" if legend_counts else k
        handles.append(mpatches.Patch(facecolor=col, edgecolor="#334155", linewidth=0.4, label=lbl))
    ax.legend(
        handles=handles,
        loc="upper left",
        fontsize=6.4,
        framealpha=0.9,
        edgecolor="#CBD5E1",
        handlelength=1.1,
    )


def save_png(fig: plt.Figure, filename: str, dpi: int) -> dict[str, Any]:
    out_path = OUT_FIG_DIR / filename
    fig.savefig(out_path, dpi=dpi, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    with Image.open(out_path) as im:
        im.verify()
    with Image.open(out_path) as im:
        w_px, h_px = im.size
    return {
        "file": filename,
        "width_px": w_px,
        "height_px": h_px,
        "dpi": dpi,
        "size_kb": round(out_path.stat().st_size / 1024, 1),
    }


def main() -> None:
    OUT_FIG_DIR.mkdir(parents=True, exist_ok=True)
    glm = load_json("dashboard/data/glm/glm_models.json")
    ae = load_json("dashboard/data/areal/areal_exploratory.json")
    ah = load_json("dashboard/data/areal/areal_heterogeneity.json")
    ad = load_json("dashboard/data/areal/areal_dependence.json")
    hb = load_json("dashboard/data/mentor/hdbscan_results.json")
    mc = load_json("dashboard/data/mentor/marked_clustering.json")
    ip = load_json("dashboard/data/mentor/irregular_polygons.json")

    grid_cells = ae["grid_cells"]
    dept_polys = ae["dept_polygons"]
    dept_rings = [d["rings"] for d in dept_polys]

    # Exact bounds of W grid in EPSG:9377 km
    all_pts = [pt for c in grid_cells for ring in c["rings"] for pt in ring]
    xs = [p[0] for p in all_pts]
    ys = [p[1] for p in all_pts]
    w_bounds = (min(xs), max(xs), min(ys), max(ys))

    manifest: list[dict[str, Any]] = []
    ds_order = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]
    ds_short = [DATASET_LABELS[k] for k in ds_order]

    # ------------------------------------------------------------------
    # Fig 10: GLM Synthesis across P1..P6.2 (2 x 2)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.2))
    g_sum = {row["dataset"]: row for row in glm["all_datasets_summary"]}
    x = np.arange(len(ds_order))

    # (a) OLS R2
    ax = axes[0, 0]
    r2_vals = [g_sum[d]["ols_r2"] for d in ds_order]
    bars = ax.bar(x, r2_vals, color="#0072B2", edgecolor="#0F172A", linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(ds_short, rotation=22, ha="right")
    ax.set_ylim(0, 0.95)
    ax.set_ylabel("Coeficiente R² (adimensional)")
    ax.set_title("(a) Ajuste lineal Gaussiano sobre log(conteo + 1)")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    for b, val in zip(bars, r2_vals):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.015, f"{val:.3f}", ha="center", va="bottom", fontsize=7.0)

    # (b) Logistic AUC
    ax = axes[0, 1]
    auc_vals = [g_sum[d]["logit_auc"] for d in ds_order]
    bars = ax.bar(x, auc_vals, color="#009E73", edgecolor="#0F172A", linewidth=0.5)
    ax.axhline(0.80, color="#D55E00", linestyle="--", linewidth=0.9, label="Umbral AUC = 0.80")
    ax.set_xticks(x)
    ax.set_xticklabels(ds_short, rotation=22, ha="right")
    ax.set_ylim(0.5, 1.0)
    ax.set_ylabel("AUC ROC (adimensional)")
    ax.set_title("(b) Discriminación logística (alta recurrencia)")
    ax.legend(loc="lower right", fontsize=7.0)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    for b, val in zip(bars, auc_vals):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.01, f"{val:.3f}", ha="center", va="bottom", fontsize=7.0)

    # (c) Poisson dispersion phi vs NB alpha
    ax = axes[1, 0]
    phi_vals = [g_sum[d]["poisson_disp"] for d in ds_order]
    alpha_vals = [g_sum[d]["nb_alpha"] for d in ds_order]
    ax.bar(x, phi_vals, color="#D55E00", alpha=0.85, edgecolor="#0F172A", linewidth=0.5, label="Dispersión Poisson φ̂")
    ax.axhline(1.0, color="#0F172A", linestyle="--", linewidth=0.9, label="Equidispersión Poisson (φ = 1)")
    ax.set_xticks(x)
    ax.set_xticklabels(ds_short, rotation=22, ha="right")
    ax.set_ylim(0, max(phi_vals) * 1.18)
    ax.set_ylabel("Dispersión de Pearson φ̂ (adimensional)")
    ax.set_title("(c) Sobredispersión Poisson (φ̂) vs. heterogeneidad NB (α̂)")
    ax2 = ax.twinx()
    ax2.plot(x, alpha_vals, color="#0072B2", marker="o", linewidth=1.6, label="Parámetro NB α̂")
    ax2.set_ylabel("Parámetro NB α̂ (adimensional)", color="#0072B2")
    ax2.set_ylim(0, 1.15)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=6.7)

    # (d) Zero-inflated / Count AIC tournament on extremos_p90
    ax = axes[1, 1]
    models_zi = ["Poisson", "Binomial Negativa", "ZIP (Poisson cero-inflado)", "ZINB (Binomial Negativa cero-inflada)"]
    short_zi = ["Poisson", "NB", "ZIP", "ZINB"]
    colors_zi = ["#94A3B8", "#56B4E9", "#E69F00", "#009E73"]
    width = 0.19
    for idx, (m_full, m_short, col) in enumerate(zip(models_zi, short_zi, colors_zi)):
        aics = []
        for d in ds_order:
            tourn = {r["model"]: r["aic"] for r in glm["patterns"][d]["zero_inflated"]["regimes"]["extremos_p90"]["tournament"]}
            aics.append(tourn[m_full])
        ax.bar(x + (idx - 1.5) * width, aics, width=width, color=col, edgecolor="#0F172A", linewidth=0.4, label=m_short)
    ax.set_xticks(x)
    ax.set_xticklabels(ds_short, rotation=22, ha="right")
    ax.set_ylabel("Criterio AIC (menor = mejor ajuste)")
    ax.set_title("(d) Torneo AIC en extremos P90 (conteos con exceso de ceros)")
    ax.legend(loc="upper left", fontsize=6.8, ncol=2)
    ax.grid(axis="y", linestyle=":", alpha=0.6)

    fig.suptitle("Síntesis comparativa de Modelos Lineales Generalizados (Tema 1.2 · Malla 20×20 km, n = 775)", fontweight="bold", fontsize=10.8, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    manifest.append(save_png(fig, "fig10_glm_sintesis_comparativa.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig 11: GLM Spatial Maps for P1 (1 x 3)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.4))
    p1_g_pred = glm["patterns"]["P1"]["gaussian"]["responses"]["log_count"]["cell_maps"]["pred"]
    p1_l_prob = glm["patterns"]["P1"]["logistic"]["targets"]["alta_recurrencia"]["eval_prob"]
    p1_z_pred = glm["patterns"]["P1"]["zero_inflated"]["regimes"]["extremos_p90"]["cell_maps"]["pred_zinb"]

    plot_cell_choropleth(
        axes[0], grid_cells, p1_g_pred, dept_rings, w_bounds,
        cmap="viridis", cbar_label="log(conteo + 1) predicho",
        title="(a) Gaussiano OLS: log(conteo + 1)", show_ylabel=True,
    )
    plot_cell_choropleth(
        axes[1], grid_cells, p1_l_prob, dept_rings, w_bounds,
        cmap="cividis", vmin=0.0, vmax=1.0, cbar_label="Probabilidad P(alta recurrencia)",
        title="(b) Logístico: P(recurrencia ≥ mediana)", show_ylabel=False,
    )
    plot_cell_choropleth(
        axes[2], grid_cells, p1_z_pred, dept_rings, w_bounds,
        cmap="magma_r", cbar_label="Conteo esperado extremos P90",
        title="(c) ZINB: eventos extremos ≥ P90 (24.68 mm/h)", show_ylabel=False,
    )
    fig.suptitle("Predicciones espaciales GLM en iniciación convectiva P1 (EPSG:9377 · n = 775 celdas)", fontweight="bold", fontsize=10.5, y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    manifest.append(save_png(fig, "fig11_glm_mapas_p1.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig 12: Areal Choropleths Cap. 11 (1 x 3)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 5.3))
    cov_grid = ae["patterns"]["P1"]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]["values"]
    cov_dept = ae["patterns"]["P1"]["choropleth"]["supports"]["departments"]["variables"]["mask_cov_equiv"]["values"]
    plot_cell_choropleth(
        axes[0], grid_cells, cov_grid, dept_rings, w_bounds,
        cmap="viridis", cbar_label="Cobertura equivalente (máscaras)",
        title="(a) Malla 20×20 km (775 celdas · P1)", show_ylabel=True,
    )
    # Departments choropleth
    d_patches, d_owners = build_polygon_patches(dept_rings)
    d_vals = np.array([cov_dept[i] for i in d_owners], dtype=float)
    pc_d = PatchCollection(d_patches, cmap="viridis", edgecolor="#0F172A", linewidth=0.55, zorder=3)
    pc_d.set_array(d_vals)
    axes[1].add_collection(pc_d)
    add_carto_chrome(axes[1], dept_rings, w_bounds, show_ylabel=False)
    axes[1].set_title("(b) 24 polígonos GADM reales (P1)", pad=6)
    cbar_d = plt.colorbar(pc_d, ax=axes[1], fraction=0.044, pad=0.025, shrink=0.88)
    cbar_d.ax.tick_params(labelsize=6.8)
    cbar_d.set_label("Cobertura media equivalente", fontsize=7.2)

    # GADF bar chart
    schemes = ae["patterns"]["P1"]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]["schemes"]
    sch_names = list(schemes.keys())
    gadf_vals = [schemes[s]["gadf"] for s in sch_names]
    order_idx = np.argsort(gadf_vals)
    y_pos = np.arange(len(sch_names))
    cols = ["#009E73" if sch_names[i] in ("FisherJenks", "NaturalBreaks") else "#0072B2" for i in order_idx]
    axes[2].barh(y_pos, [gadf_vals[i] for i in order_idx], color=cols, edgecolor="#0F172A", linewidth=0.4)
    axes[2].set_yticks(y_pos)
    axes[2].set_yticklabels([sch_names[i] for i in order_idx], fontsize=7.3)
    axes[2].set_xlim(0, 0.88)
    axes[2].set_xlabel("GADF (ajuste intraclase, 5 clases)")
    axes[2].set_title("(c) Eficiencia de clasificación (GADF)")
    axes[2].grid(axis="x", linestyle=":", alpha=0.6)
    for yp, idx_s in zip(y_pos, order_idx):
        axes[2].text(gadf_vals[idx_s] + 0.012, yp, f"{gadf_vals[idx_s]:.3f}", va="center", fontsize=6.9)

    fig.suptitle("Geovisualización areal de máscaras poligonales (Cap. 11 · P1 · EPSG:9377)", fontweight="bold", fontsize=10.5, y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    manifest.append(save_png(fig, "fig12_areal_coropletas_cap11.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig 13: Moran & LISA Cap. 12-13 (2 x 2)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 9.4))
    q_lisa = ae["patterns"]["P1"]["lisa"]["supports"]["grid"]["by_weight"]["queen"]
    z = np.array(q_lisa["z"], dtype=float)
    wz = np.array(q_lisa["wz"], dtype=float)
    cats_fdr = q_lisa["cat_fdr"]

    # (a) Moran scatter
    ax = axes[0, 0]
    for cat, col in LISA_COLORS.items():
        mask = np.array([c == cat for c in cats_fdr])
        if np.any(mask):
            ax.scatter(z[mask], wz[mask], s=14 if cat != "NS" else 9, color=col, alpha=0.82, label=f"{cat} ({int(mask.sum())})", edgecolors="none")
    slope = q_lisa["moran_i"]
    xr = np.linspace(float(z.min()), float(z.max()), 50)
    ax.plot(xr, slope * xr, color="#0F172A", linewidth=1.3, label=f"Pendiente I = {slope:.4f}")
    ax.axhline(0, color="#64748B", linewidth=0.7, linestyle="--")
    ax.axvline(0, color="#64748B", linewidth=0.7, linestyle="--")
    ax.set_xlabel("Valor estandarizado z (cobertura de máscaras)")
    ax.set_ylabel("Rezago espacial Wz (W Queen por fila)")
    ax.set_title("(a) Diagrama de dispersión de Moran (P1 · FDR)")
    ax.legend(loc="upper left", fontsize=6.6, ncol=2)
    ax.grid(linestyle=":", alpha=0.5)

    # (b) Correlogram 50 km
    ax = axes[0, 1]
    corr = ae["patterns"]["P1"]["weights_gisa"]["correlogram"]
    lags = [c["lag_km"] for c in corr]
    mi_corr = [c["moran_i"] for c in corr]
    ax.plot(lags, mi_corr, marker="o", color="#0072B2", linewidth=1.8)
    ax.axhline(0, color="#D55E00", linestyle="--", linewidth=0.9, label="Independencia espacial (I = 0)")
    ax.set_xticks(lags)
    ax.set_xticklabels([c["range_label"] for c in corr], rotation=22, ha="right", fontsize=6.8)
    ax.set_ylabel("I de Moran en anillo de distancia")
    ax.set_title("(b) Correlograma espacial en bandas de 50 km (P1)")
    ax.legend(loc="upper right", fontsize=7.0)
    ax.grid(linestyle=":", alpha=0.5)
    for lx, ly in zip(lags, mi_corr):
        ax.text(lx, ly + 0.03, f"{ly:.3f}", ha="center", fontsize=6.7)

    # (c) LISA FDR Map
    plot_cell_categorical(
        axes[1, 0], grid_cells, cats_fdr, LISA_COLORS, dept_rings, w_bounds,
        title="(c) Mapa LISA de significancia FDR (P1 · Queen)", show_ylabel=True,
    )

    # (d) HH comparison across datasets
    ax = axes[1, 1]
    hh_raw = [ae["patterns"][d]["lisa"]["supports"]["grid"]["by_weight"]["queen"]["counts_raw"]["HH"] for d in ds_order]
    hh_fdr = [ae["patterns"][d]["lisa"]["supports"]["grid"]["by_weight"]["queen"]["counts_fdr"]["HH"] for d in ds_order]
    hh_bonf = [ae["patterns"][d]["lisa"]["supports"]["grid"]["by_weight"]["queen"]["counts_bonf"]["HH"] for d in ds_order]
    w_bar = 0.25
    ax.bar(x - w_bar, hh_raw, width=w_bar, color="#E69F00", edgecolor="#0F172A", linewidth=0.4, label="Sin ajuste (crudo)")
    ax.bar(x, hh_fdr, width=w_bar, color="#D7191C", edgecolor="#0F172A", linewidth=0.4, label="FDR Benjamini-Hochberg")
    ax.bar(x + w_bar, hh_bonf, width=w_bar, color="#2C7BB6", edgecolor="#0F172A", linewidth=0.4, label="Bonferroni")
    ax.set_xticks(x)
    ax.set_xticklabels(ds_short, rotation=22, ha="right")
    ax.set_ylim(0, max(max(hh_raw), max(hh_fdr)) * 1.24)
    ax.set_ylabel("Celdas en núcleo cálido HH (de 775)")
    ax.set_title("(d) Sensibilidad al control múltiple en núcleos HH")
    ax.legend(loc="upper left", fontsize=6.6, ncol=2)
    ax.grid(axis="y", linestyle=":", alpha=0.5)

    fig.suptitle("Autocorrelación espacial global (GISA) y local (LISA · Cap. 12–13)", fontweight="bold", fontsize=10.8, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    manifest.append(save_png(fig, "fig13_areal_moran_lisa_cap12_13.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig 14: Heterogeneity Cap. 14-16 (2 x 2)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 9.6))
    r1h = ah["patterns"]["P1"]["responses"]["log_cov"]

    # (a) OLS residuals map
    plot_cell_choropleth(
        axes[0, 0], grid_cells, r1h["cap14_ols"]["cell_maps"]["resid"], dept_rings, w_bounds,
        cmap="RdBu_r", vmin=-1.3, vmax=1.3, cbar_label="Residuo OLS sobre ln(C_i + 1)",
        title="(a) Residuos OLS globales (Moran I = 0.8918)", show_ylabel=True,
    )

    # (b) 5 physiographic regimes map
    cell_regs = [c["macroregion"] for c in grid_cells]
    plot_cell_categorical(
        axes[0, 1], grid_cells, cell_regs, REGIME_COLORS, dept_rings, w_bounds,
        title="(b) Cinco regímenes fisiográficos (Chow = 1,708.08)", show_ylabel=False,
    )

    # (c) 6-model ML ladder (AIC & Moran resid)
    ax = axes[1, 0]
    ladder = r1h["cap15_regimes_multilevel"]["ladder"]
    lad_names = ["OLS", "FE Región", "Regímenes", "MLM Nulo", "MLM RI", "MLM RI+RS"]
    lad_aic = [row["aic"] for row in ladder]
    lad_mor = [row["moran_resid"] for row in ladder]
    lx = np.arange(len(ladder))
    ax.bar(lx, lad_aic, color="#0072B2", alpha=0.85, edgecolor="#0F172A", linewidth=0.4, label="AIC (menor = mejor)")
    ax.axhline(0, color="#475569", linewidth=0.7)
    ax.set_xticks(lx)
    ax.set_xticklabels(lad_names, rotation=20, ha="right")
    ax.set_ylabel("AIC ML (adimensional)")
    ax.set_title("(c) Escalera ML de heterogeneidad (P1 · log_cov)")
    ax2 = ax.twinx()
    ax2.plot(lx, lad_mor, color="#D55E00", marker="s", linewidth=1.6, label="Moran I residual")
    ax2.set_ylabel("I de Moran residual", color="#D55E00")
    ax2.set_ylim(0, 1.05)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=6.6)

    # (d) MGWR local beta dist_coast_std
    beta_coast = r1h["cap16_gwr_mgwr"]["cell_maps"]["mgwr_betas"]["dist_coast_std"]
    vlim = float(np.max(np.abs(beta_coast)))
    plot_cell_choropleth(
        axes[1, 1], grid_cells, beta_coast, dept_rings, w_bounds,
        cmap="RdBu_r", vmin=-vlim, vmax=vlim, cbar_label="β̂_i(dist_coast_std)",
        title="(d) Pendiente local MGWR distancia a la costa (R²_adj = 0.9574)", show_ylabel=False,
    )

    fig.suptitle("Heterogeneidad espacial: OLS, Regímenes, Multinivel y MGWR (Cap. 14–16 · P1)", fontweight="bold", fontsize=10.8, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    manifest.append(save_png(fig, "fig14_areal_heterogeneidad_cap14_16.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig 15: Dependence SAR & CAR Cap. 17-18 (2 x 2)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 9.6))
    r1d = ad["patterns"]["P1"]["responses"]["log_cov"]
    sar_t = r1d["cap17_sar"]["tournament"]
    car_b = r1d["cap18_car"]

    # (a) 8-model SAR taxonomy AIC + Moran
    ax = axes[0, 0]
    s_keys = [m["key"] for m in sar_t]
    s_aic = [m["aic"] for m in sar_t]
    s_mor = [m["moran_resid_i"] for m in sar_t]
    sx = np.arange(len(s_keys))
    s_cols = ["#94A3B8" if k == "GNS" else "#0072B2" for k in s_keys]
    ax.bar(sx, s_aic, color=s_cols, edgecolor="#0F172A", linewidth=0.4, label="AIC (gris = GNS identif. débil)")
    ax.axhline(0, color="#475569", linewidth=0.7)
    ax.set_xticks(sx)
    ax.set_xticklabels(s_keys, rotation=15, ha="right")
    ax.set_ylabel("AIC (menor = mejor)")
    ax.set_title("(a) Taxonomía autorregresiva de 8 modelos (Cap. 17 · P1)")
    ax2 = ax.twinx()
    ax2.plot(sx, s_mor, color="#D55E00", marker="o", linewidth=1.6, label="Moran I residual")
    ax2.set_ylabel("I de Moran residual", color="#D55E00")
    ax2.set_ylim(0, 1.05)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=6.4)

    # (b) Sigma SAR (100% dense) vs Q CAR (20.8% sparse) over 24 depts
    ax = axes[0, 1]
    sig_mat = np.array(ad["matrix_structure"]["sigma_sar_corr"], dtype=float)
    q_mat = np.array(ad["matrix_structure"]["q_car_precision"], dtype=float)
    n_u = sig_mat.shape[0]
    comb = np.zeros_like(sig_mat)
    # Upper triangle: |Sigma_SAR|; Lower triangle: |Q_CAR| normalized
    q_norm = np.abs(q_mat) / np.max(np.abs(q_mat))
    for i in range(n_u):
        for j in range(n_u):
            if j > i:
                comb[i, j] = sig_mat[i, j]
            elif i > j:
                comb[i, j] = -q_norm[i, j]
            else:
                comb[i, j] = 0.0
    im_m = ax.imshow(comb, cmap="RdBu_r", vmin=-1.0, vmax=1.0, aspect="auto")
    ax.plot([-0.5, n_u - 0.5], [-0.5, n_u - 0.5], color="#0F172A", linewidth=1.1)
    ax.set_xlabel("Departamento índice (1–24) · Triáng. sup.: Σ SAR (100 % densa)")
    ax.set_ylabel("Departamento índice (1–24) · Triáng. inf.: Q CAR (20.8 % no ceros)")
    ax.set_title("(b) Estructura densa Σ_SAR vs. dispersa Q = D − W")
    cbar_m = plt.colorbar(im_m, ax=ax, fraction=0.044, pad=0.025)
    cbar_m.set_label("−|Q_CAR|/max (inf.) · +Σ_SAR (sup.)", fontsize=6.8)

    # (c) CAR residual Moran decay
    ax = axes[1, 0]
    mseq = car_b["moran_sequence"]
    ck = [m["key"] for m in mseq]
    cmor = [m["moran_i"] for m in mseq]
    cx = np.arange(len(ck))
    bars = ax.bar(cx, cmor, color=["#94A3B8", "#56B4E9", "#009E73", "#E69F00", "#0072B2"], edgecolor="#0F172A", linewidth=0.5)
    ax.set_xticks(cx)
    ax.set_xticklabels(["IID", "CAR Propio", "ICAR", "Leroux", "BYM"], rotation=15, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("I de Moran residual")
    ax.set_title("(c) Reducción de autocorrelación residual CAR/BYM (P1)")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for b, val in zip(bars, cmor):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.02, f"{val:.4f}", ha="center", fontsize=7.0)

    # (d) BYM/ICAR latent u_i map
    u_bym = car_b["models"]["BYM"]["latent_u"]
    ulim = float(np.max(np.abs(u_bym)))
    plot_cell_choropleth(
        axes[1, 1], grid_cells, u_bym, dept_rings, w_bounds,
        cmap="RdBu_r", vmin=-ulim, vmax=ulim, cbar_label="Campo latente estructurado û_i",
        title="(d) Efecto espacial estructurado BYM (φ_struct = 100.0 %)", show_ylabel=False,
    )

    fig.suptitle("Dependencia espacial: Modelos SAR y Campos Markovianos CAR/BYM (Cap. 17–18 · P1)", fontweight="bold", fontsize=10.8, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    manifest.append(save_png(fig, "fig15_areal_dependencia_sar_car_cap17_18.png", dpi=250))

    # ------------------------------------------------------------------
    # Fig Clustering Complement: HDBSCAN + KMeans Silhouette + 24 Depts (1 x 3)
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.9))

    # (a) HDBSCAN sweep across min_cluster_size in P1
    ax = axes[0]
    runs_p1 = sorted(hb["patterns"]["P1"]["runs"].values(), key=lambda r: r["min_cluster_size"])
    eps_vals = [r["min_cluster_size"] for r in runs_p1]
    n_cl = [r["n_clusters"] for r in runs_p1]
    noise_pct = [r["noise_pct"] for r in runs_p1]
    ax.plot(eps_vals, n_cl, marker="o", color="#0072B2", linewidth=1.6, label="N.º clústeres")
    ax.set_xlabel("min_cluster_size (HDBSCAN · P1)")
    ax.set_ylabel("Número de clústeres", color="#0072B2")
    ax.set_title("(a) Estabilidad multi-escala HDBSCAN (P1)")
    ax2 = ax.twinx()
    ax2.plot(eps_vals, noise_pct, marker="s", linestyle="--", color="#D55E00", linewidth=1.4, label="% ruido")
    ax2.set_ylabel("Porcentaje de ruido (%)", color="#D55E00")
    ax.grid(linestyle=":", alpha=0.5)
    l1, lb1 = ax.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=6.8)

    # (b) KMeans silhouette sweep
    ax = axes[1]
    ksweep = mc["patterns"]["P1"]["kmeans_sweep"]
    ks = [r["k"] for r in ksweep]
    sils = [r["silhouette"] for r in ksweep]
    ax.plot(ks, sils, marker="D", color="#009E73", linewidth=1.7)
    ax.set_xticks(ks)
    ax.set_xlabel("Número de clústeres k (espacio de marcas)")
    ax.set_ylabel("Índice de silueta promedio")
    ax.set_title("(b) Perfil K-Means multivariado en marcas (P1)")
    ax.grid(linestyle=":", alpha=0.5)
    for kv, sv in zip(ks, sils):
        ax.text(kv, sv + 0.008, f"{sv:.3f}", ha="center", fontsize=6.9)

    # (c) Top 10 irregular departments by P1 density
    ax = axes[2]
    regs_sorted = sorted(ip["regions"], key=lambda r: r["density_p1_km2"], reverse=True)[:10]
    regs_sorted = list(reversed(regs_sorted))
    y_r = np.arange(len(regs_sorted))
    dens_r = [r["density_p1_km2"] * 100.0 for r in regs_sorted]
    ax.barh(y_r, dens_r, color="#7570B3", edgecolor="#0F172A", linewidth=0.4)
    ax.set_yticks(y_r)
    ax.set_yticklabels([r["department"] for r in regs_sorted], fontsize=7.2)
    ax.set_xlabel("Densidad P1 (sistemas / 100 km²)")
    ax.set_title("(c) Top-10 polígonos irregulares GADM (P1)")
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    for yp, dv in zip(y_r, dens_r):
        ax.text(dv + 0.12, yp, f"{dv:.2f}", va="center", fontsize=6.8)

    fig.suptitle("Extensiones de agrupamiento (HDBSCAN, K-Means) y densidad departamental (Tema 1.1)", fontweight="bold", fontsize=10.5, y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    manifest.append(save_png(fig, "fig_clustering_hdbscan_kmeans.png", dpi=250))

    # ------------------------------------------------------------------
    # Annex B Plates (7 landscape plates: P1..P6_2)
    # ------------------------------------------------------------------
    for ds in ds_order:
        fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.6))
        # (a) Choropleth mask_cov_equiv
        vals_ds = ae["patterns"][ds]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]["values"]
        plot_cell_choropleth(
            axes[0, 0], grid_cells, vals_ds, dept_rings, w_bounds,
            cmap="viridis", cbar_label="Cobertura equivalente",
            title=f"(a) Coropleta cobertura equivalente ({ds})", show_ylabel=True,
        )

        # (b) LISA FDR map
        cats_ds = ae["patterns"][ds]["lisa"]["supports"]["grid"]["by_weight"]["queen"]["cat_fdr"]
        plot_cell_categorical(
            axes[0, 1], grid_cells, cats_ds, LISA_COLORS, dept_rings, w_bounds,
            title=f"(b) LISA Queen con control FDR ({ds})", show_ylabel=False,
        )

        # (c) GLM count AIC tournament
        ax = axes[1, 0]
        tourn = glm["patterns"][ds]["zero_inflated"]["regimes"]["extremos_p90"]["tournament"]
        m_names = ["Poisson", "NB", "ZIP", "ZINB"]
        m_aics = [r["aic"] for r in tourn]
        mx = np.arange(len(m_names))
        bars = ax.bar(mx, m_aics, color=["#94A3B8", "#56B4E9", "#E69F00", "#009E73"], edgecolor="#0F172A", linewidth=0.45)
        ax.set_xticks(mx)
        ax.set_xticklabels(m_names)
        ax.set_ylim(0, max(m_aics) * 1.28)
        ax.set_ylabel("AIC en extremos P90")
        ax.set_title(f"(c) Torneo GLM de conteos extremos ({ds})")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        for b, av in zip(bars, m_aics):
            ax.text(b.get_x() + b.get_width() / 2, av + max(m_aics) * 0.015, f"{av:.1f}", ha="center", fontsize=6.9)
        gs = g_sum[ds]
        ax.text(
            0.98, 0.97,
            f"OLS R²={gs['ols_r2']:.3f} · Logit AUC={gs['logit_auc']:.3f}\nφ Poisson={gs['poisson_disp']:.2f} · α NB={gs['nb_alpha']:.3f}",
            transform=ax.transAxes, ha="right", va="top", fontsize=6.7,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#94A3B8"),
        )

        # (d) Spatial models AIC & residual Moran
        ax = axes[1, 1]
        lad = ah["patterns"][ds]["responses"]["log_cov"]["cap15_regimes_multilevel"]["ladder"]
        gwr_cmp = {r["model"]: r for r in ah["patterns"][ds]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"]}
        sar_cmp = {r["key"]: r for r in ad["patterns"][ds]["responses"]["log_cov"]["cap17_sar"]["tournament"]}
        car_cmp = {r["key"]: r for r in ad["patterns"][ds]["responses"]["log_cov"]["cap18_car"]["tournament"]}

        sp_labels = ["OLS", "Regímenes", "MLM RI+RS", "GWR", "MGWR", "SDM", "SAC", "BYM"]
        sp_aic = [
            lad[0]["aic"], lad[2]["aic"], lad[5]["aic"],
            gwr_cmp["GWR adaptativo Bisquare"]["aicc"],
            gwr_cmp["MGWR multiescala Bisquare"]["aicc"],
            sar_cmp["SDM"]["aic"], sar_cmp["SAC"]["aic"], car_cmp["BYM"]["aic"],
        ]
        sp_mor = [
            lad[0]["moran_resid"], lad[2]["moran_resid"], lad[5]["moran_resid"],
            gwr_cmp["GWR adaptativo Bisquare"]["moran_resid_i"],
            gwr_cmp["MGWR multiescala Bisquare"]["moran_resid_i"],
            sar_cmp["SDM"]["moran_resid_i"], sar_cmp["SAC"]["moran_resid_i"], car_cmp["BYM"]["moran_resid_i"],
        ]
        spx = np.arange(len(sp_labels))
        ax.bar(spx, sp_aic, color="#0072B2", alpha=0.85, edgecolor="#0F172A", linewidth=0.4, label="AIC / AICc")
        ax.axhline(0, color="#475569", linewidth=0.7)
        ax.set_xticks(spx)
        ax.set_xticklabels(sp_labels, rotation=20, ha="right", fontsize=7.2)
        ax.set_ylabel("AIC / AICc (menor = mejor)")
        ax.set_title(f"(d) Comparación espacial Tema 2 ({ds} · log_cov)")
        ax2 = ax.twinx()
        ax2.plot(spx, sp_mor, color="#D55E00", marker="o", linewidth=1.5, label="Moran I residual")
        ax2.set_ylabel("I de Moran residual", color="#D55E00")
        ax2.set_ylim(0, 1.05)
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        l1, lb1 = ax.get_legend_handles_labels()
        l2, lb2 = ax2.get_legend_handles_labels()
        ax.legend(l1 + l2, lb1 + lb2, loc="upper right", fontsize=6.5)

        fig.suptitle(f"Anexo B · Placa diagnóstica integral: {DATASET_LABELS[ds]} (Malla 20×20 km · EPSG:9377)", fontweight="bold", fontsize=11.0, y=0.99)
        fig.tight_layout(rect=[0, 0, 1, 0.955])
        manifest.append(save_png(fig, f"annex_b_plate_{ds}.png", dpi=160))

    # ------------------------------------------------------------------
    # Annex C Plate: 24 GADM Departments Comprehensive Plate
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.8))
    dept_ids = [d["dept_id"] for d in dept_polys]

    # (a) Departmental P1 mask coverage
    ax = axes[0, 0]
    d_patches, d_owners = build_polygon_patches(dept_rings)
    d_vals = np.array([cov_dept[i] for i in d_owners], dtype=float)
    pc = PatchCollection(d_patches, cmap="viridis", edgecolor="#0F172A", linewidth=0.55, zorder=3)
    pc.set_array(d_vals)
    ax.add_collection(pc)
    add_carto_chrome(ax, dept_rings, w_bounds, show_ylabel=True)
    ax.set_title("(a) Cobertura equivalente de máscaras (24 deptos · P1)")
    cbar = plt.colorbar(pc, ax=ax, fraction=0.044, pad=0.025, shrink=0.88)
    cbar.set_label("Cobertura media equivalente", fontsize=7.0)

    # (b) Multilevel random intercepts u_j
    ax = axes[0, 1]
    ri_map = {r["dept_id"]: r["random_intercept"] for r in ah["patterns"]["P1"]["responses"]["log_cov"]["cap15_regimes_multilevel"]["multilevel"]["random_intercepts"]}
    ri_vals = [ri_map.get(did, 0.0) for did in dept_ids]
    d_patches2, d_owners2 = build_polygon_patches(dept_rings)
    ri_arr = np.array([ri_vals[i] for i in d_owners2], dtype=float)
    rlim = float(np.max(np.abs(ri_arr)))
    pc2 = PatchCollection(d_patches2, cmap="RdBu_r", edgecolor="#0F172A", linewidth=0.55, zorder=3)
    pc2.set_array(ri_arr)
    pc2.set_clim(-rlim, rlim)
    ax.add_collection(pc2)
    add_carto_chrome(ax, dept_rings, w_bounds, show_ylabel=False)
    ax.set_title("(b) Interceptos aleatorios multinivel û_j (P1 · log_cov)")
    cbar2 = plt.colorbar(pc2, ax=ax, fraction=0.044, pad=0.025, shrink=0.88)
    cbar2.set_label("Efecto aleatorio û_j", fontsize=7.0)

    # (c) Degree k_i in Queen precision Q = D - W across 24 depts
    ax = axes[1, 0]
    q_diag = np.diag(np.array(ad["matrix_structure"]["q_car_precision"], dtype=float))
    d_patches3, d_owners3 = build_polygon_patches(dept_rings)
    k_arr = np.array([q_diag[i] for i in d_owners3], dtype=float)
    pc3 = PatchCollection(d_patches3, cmap="cividis", edgecolor="#0F172A", linewidth=0.55, zorder=3)
    pc3.set_array(k_arr)
    ax.add_collection(pc3)
    add_carto_chrome(ax, dept_rings, w_bounds, show_ylabel=True)
    ax.set_title("(c) Grado vecinal k_i en matriz de precisión Q = D − W")
    cbar3 = plt.colorbar(pc3, ax=ax, fraction=0.044, pad=0.025, shrink=0.88)
    cbar3.set_label("N.º de vecinos Queen (k_i)", fontsize=7.0)

    # (d) All 24 departments ranked by P1 mask coverage vs point density
    ax = axes[1, 1]
    ip_by_id = {r["dept_id"]: r for r in ip["regions"]}
    rows_24 = []
    for idx_d, dp in enumerate(dept_polys):
        did = dp["dept_id"]
        rows_24.append({
            "name": dp["department"],
            "cov": cov_dept[idx_d],
            "n_p1": ip_by_id.get(did, {}).get("n_p1", 0),
        })
    rows_24.sort(key=lambda r: r["cov"])
    yy = np.arange(len(rows_24))
    ax.barh(yy, [r["cov"] for r in rows_24], color="#0072B2", edgecolor="#0F172A", linewidth=0.35, label="Cobertura máscaras (P1)")
    ax.set_yticks(yy)
    ax.set_yticklabels([r["name"] for r in rows_24], fontsize=6.4)
    ax.set_xlim(0, max(r["cov"] for r in rows_24) * 1.28)
    ax.set_xlabel("Cobertura media equivalente de máscaras (P1)")
    ax.set_title("(d) Ranking completo de las 24 unidades GADM en W")
    ax.grid(axis="x", linestyle=":", alpha=0.5)
    for yp, rw in zip(yy, rows_24):
        ax.text(rw["cov"] + 6, yp, f"{rw['cov']:.1f} (n={rw['n_p1']})", va="center", fontsize=5.9)

    fig.suptitle("Anexo C · Diagnóstico integrado sobre las 24 unidades político-administrativas GADM en W (EPSG:9377)", fontweight="bold", fontsize=11.0, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    manifest.append(save_png(fig, "annex_c_departments_24.png", dpi=160))

    # Verify all 9 Part 1 figures too
    part1_figs = []
    for i in range(1, 10):
        matches = list((ROOT / "outputs/part_01/figures").glob(f"fig0{i}_*.png"))
        for mp in matches:
            with Image.open(mp) as im:
                im.verify()
            with Image.open(mp) as im:
                part1_figs.append({
                    "file": mp.name,
                    "width_px": im.size[0],
                    "height_px": im.size[1],
                    "size_kb": round(mp.stat().st_size / 1024, 1),
                })

    full_manifest = {
        "new_figures_count": len(manifest),
        "part1_figures_count": len(part1_figs),
        "total_figures_embedded": len(manifest) + len(part1_figs),
        "new_figures": manifest,
        "part1_figures": part1_figs,
    }
    (OUT_FIG_DIR / "figure_manifest.json").write_text(json.dumps(full_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Generated", len(manifest), "new figures; verified", len(part1_figs), "Part 1 figures. Total =", full_manifest["total_figures_embedded"])


if __name__ == "__main__":
    main()
