"""Tablas y figuras del Capítulo 2 (Tema 1.1: Patrones de Puntos en Soporte I + HDBSCAN + Dinámica Temporal)."""
from __future__ import annotations

import math

import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Polygon
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .book_core import (
    PATTERNS,
    PHASE_NAMES,
    P_IDX,
    SHORT_1L,
    _add_scale_bar,
    _draw_basemap,
    _show,
    load_json,
)


def _raster_extent(grid_dict: dict) -> list[float]:
    xmin, ymin, xmax, ymax = grid_dict["bounds_km"]
    return [xmin, xmax, ymin, ymax]


def _raster_array(grid_dict: dict) -> np.ndarray:
    ny, nx = int(grid_dict["ny"]), int(grid_dict["nx"])
    arr = np.array(
        [np.nan if v is None else float(v) for v in grid_dict["values"]],
        dtype=float,
    ).reshape(ny, nx)
    return arr


# ==============================================================================
# CAP. 2.1 — CENTROGRAFÍA Y ENVOLVENTES
# ==============================================================================

def table_point_first_order() -> pd.DataFrame:
    """Métricas centrográficas globales de primer orden en Soporte I (EPSG:9377)."""
    fo = load_json("parametric/first_order_all.json")["datasets"]
    notes = {
        "P1": "Dispersión inicial amplia (R_s = 228.93 km) con foco en centro-oriente.",
        "P2": "Deriva noroeste de 39.14 km frente a P1 hacia corredores Pacífico–Caribe.",
        "P3": "Alta concentración horaria (R_s = 211.21 km) por persistencia en trayectorias.",
        "P4": "Máximo de lluvia pico ubicado en núcleo occidental (4,696.06; 2,304.20 km).",
        "P5": "Menor dispersión de fases unipunto (R_s = 193.48 km) en llanuras húmedas.",
        "P6_1": "Etapa madura elongada (θ = 60.11°, anis. 0.282) alineada con los Andes.",
        "P6_2": "Máxima anisotropía del catálogo (0.318) y compacidad (R_s = 192.33 km).",
    }
    rows = []
    for p in PATTERNS:
        cg = fo[p]["centrography"]
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "n puntos": int(cg["n_points"]),
                "Centro medio (X, Y) km": f"({cg['mean_x_km']:.2f}, {cg['mean_y_km']:.2f})",
                "R_s (km)": round(float(cg["std_distance_km"]), 2),
                "Elipse SDE (a × b km)": f"{cg['sde_major_km']:.2f} × {cg['sde_minor_km']:.2f}",
                "Ángulo (°)": round(float(cg["sde_angle_deg"]), 2),
                "Anisotropía": round(float(cg["anisotropy"]), 3),
                "Casco convexo (km²)": round(float(cg["hull_area_km2"]), 1),
                "Interpretación": notes[p],
            }
        )
    return pd.DataFrame(rows)


def table_centrography_shifts(pid: str = "P1") -> pd.DataFrame:
    """Desplazamientos centrográficos estacionales, diurnos, decadales y ponderados."""
    fo = load_json("parametric/first_order_all.json")["datasets"][pid]
    base_x = float(fo["centrography"]["mean_x_km"])
    base_y = float(fo["centrography"]["mean_y_km"])
    rows = []
    for s in fo["temporal_shifts"] + fo["weighted_shifts"][1:]:
        sx = float(s.get("weighted_mean_x_km", s["mean_x_km"]))
        sy = float(s.get("weighted_mean_y_km", s["mean_y_km"]))
        dx, dy = sx - base_x, sy - base_y
        dist = math.hypot(dx, dy)
        dir_e = "E" if dx >= 0 else "O"
        dir_n = "N" if dy >= 0 else "S"
        rows.append(
            {
                "Dimensión": s["group"].capitalize(),
                "Estrato": s["stratum"],
                "n": int(s["n_points"]),
                "Centro (X, Y) km": f"({sx:.1f}, {sy:.1f})",
                "R_s (km)": round(float(s["std_distance_km"]), 2),
                "θ SDE (°)": round(float(s["sde_angle_deg"]), 1),
                "Desplaz. Δ (km)": round(dist, 2),
                "Interpretación": f"Se desplaza {dist:.1f} km al {dir_n}{dir_e} respecto a la media global {SHORT_1L[P_IDX[pid]]}.",
            }
        )
    return pd.DataFrame(rows)


def table_extent_envelopes(pid: str = "P1") -> pd.DataFrame:
    """Comparación de las cinco envolventes geométricas en Soporte I."""
    env = load_json("mentor/extent_envelopes.json")["subsets"]
    scopes = [
        (f"{pid}_completo", "Catálogo completo"),
        (f"{pid}_extremos_p90", "Extremos P90"),
        ("P1_anio_2010", "Cohorte 2010 (P1)"),
    ]
    rows = []
    for key, scope_lbl in scopes:
        if key not in env:
            continue
        for e in env[key]["envelopes"]:
            pct = float(e["area_pct_of_w"])
            if pct > 102.0:
                interp = "Sobreestima el dominio W al incluir esquinas vacías externas."
            elif pct >= 90.0:
                interp = "Cubre casi la totalidad del polígono de observación W."
            else:
                interp = "Contorno cóncavo/compacto que recorta zonas periféricas vacías."
            rows.append(
                {
                    "Subconjunto": scope_lbl,
                    "Envolvente": e["label"],
                    "Área (km²)": round(float(e["area_km2"]), 1),
                    "% de W": round(pct, 2),
                    "Interpretación": interp,
                }
            )
    return pd.DataFrame(rows)


def fig_centrography_marginals() -> None:
    bm = load_json("basemap_w.json")
    ae = load_json("areal/areal_exploratory.json")
    fo = load_json("parametric/first_order_all.json")
    mrg = load_json("mentor/marginals.json")
    env = load_json("mentor/extent_envelopes.json")
    fig = plt.figure(figsize=(12.6, 4.7))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.08, 1.04, 1.08], wspace=0.34)

    ax = fig.add_subplot(gs[0, 0])
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    pts = np.array(mrg["patterns"]["P1"]["sample_points"])
    ax.scatter(pts[:, 0], pts[:, 1], s=3.5, color="#1d4ed8", alpha=0.28, edgecolors="none", zorder=3, label="Centroides P1 (muestra n=2,500)")
    cg = fo["datasets"]["P1"]["centrography"]
    ax.scatter(cg["mean_x_km"], cg["mean_y_km"], s=65, marker="*", color="#dc2626", edgecolor="white", lw=0.7, zorder=8, label="Centroide medio")
    ax.scatter(cg["median_x_km"], cg["median_y_km"], s=45, marker="D", color="#d97706", edgecolor="white", lw=0.7, zorder=8, label="Mediana espacial")
    xh, yh = mrg["patterns"]["P1"]["x_hist"], mrg["patterns"]["P1"]["y_hist"]
    _, xmax = ax.get_xlim()
    _, ymax = ax.get_ylim()
    xe, xc = np.array(xh["edges_km"]), np.array(xh["counts"], dtype=float)
    ax.bar(xe[:-1], (xc / xc.max()) * 80.0, width=np.diff(xe), bottom=ymax - 88, align="edge", color="#2563eb", alpha=0.38, edgecolor="#1e3a8a", lw=0.35, zorder=6)
    ye, yc = np.array(yh["edges_km"]), np.array(yh["counts"], dtype=float)
    ax.barh(ye[:-1], (yc / yc.max()) * 72.0, height=np.diff(ye), left=xmax - 76, align="edge", color="#0f766e", alpha=0.38, edgecolor="#115e59", lw=0.35, zorder=6)
    _add_scale_bar(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=True, facecolor="white", fontsize=6.4, ncol=2)
    ax.set_title("(a) Distribución y marginales X/Y (P1)", fontsize=8.4)

    ax2 = fig.add_subplot(gs[0, 1])
    shifts = fo["datasets"]["P1"]["temporal_shifts"] + fo["datasets"]["P1"]["weighted_shifts"][1:]
    grp_cols = {"estacional": "#1d4ed8", "diurno": "#d97706", "decada": "#7c3aed", "ponderado": "#0f766e"}
    grp_mrk = {"estacional": "o", "diurno": "s", "decada": "P", "ponderado": "^"}
    ax2.scatter(cg["mean_x_km"], cg["mean_y_km"], s=95, marker="*", color="#dc2626", zorder=9, label="Media global P1")
    offsets = {
        "DEF": (6, 4), "MAM": (-4, 8), "JJA": (-14, 6), "SON": (6, -3),
        "Día (06–17 HL)": (-18, 8), "Noche (18–05 HL)": (8, -14),
        "2001–2010": (14, 12), "2011–2020": (-42, 10),
        "Pond. max_pp": (6, 4), "Pond. area_tb": (-54, -10), "Pond. duración": (-12, -22),
    }
    for s in shifts:
        g = s["group"]
        ax2.plot([cg["mean_x_km"], s["mean_x_km"]], [cg["mean_y_km"], s["mean_y_km"]], color=grp_cols.get(g, "#64748b"), lw=0.9, alpha=0.55)
        ax2.scatter(s["mean_x_km"], s["mean_y_km"], s=36, marker=grp_mrk.get(g, "o"), color=grp_cols.get(g, "#64748b"), edgecolor="white", lw=0.6, zorder=7)
        lbl = s["stratum"].replace("Ponderado ", "Pond. ")
        dx, dy = offsets.get(lbl, (3, 3))
        ax2.annotate(lbl, xy=(s["mean_x_km"], s["mean_y_km"]), xytext=(dx, dy), textcoords="offset points", fontsize=5.8, color="#1e293b",
                     arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.45, shrinkA=2, shrinkB=2))
    for g, nm in [("estacional", "Estacional (DEF–SON)"), ("diurno", "Diurno (Día/Noche)"), ("decada", "Decadal"), ("ponderado", "Ponderado (marcas)")]:
        ax2.scatter([], [], s=32, marker=grp_mrk[g], color=grp_cols[g], label=nm)
    ax2.set_xlim(4650, 4732); ax2.set_ylim(2232, 2342)
    ax2.set_xlabel("Este EPSG:9377 (km)"); ax2.set_ylabel("Norte EPSG:9377 (km)")
    ax2.grid(alpha=0.25, ls=":")
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.0)
    ax2.set_title("(b) Desplazamientos centrográficos P1", fontsize=8.4)

    ax3 = fig.add_subplot(gs[0, 2])
    _draw_basemap(ax3, bm, ae["dept_polygons"], lw_w=0.9)
    sub = env["subsets"]["P1_extremos_p90"]
    ep_s = np.array(sub["sample_points"])
    ax3.scatter(ep_s[:, 0], ep_s[:, 1], s=3.5, color="#475569", alpha=0.35, edgecolors="none", zorder=3, label="Centroides P90 (P1)")
    style_env = {"convex_hull": ("#dc2626", "-", 1.7, "Casco convexo"), "alpha_shape": ("#1d4ed8", "-", 1.6, "Forma alfa"), "mrr": ("#d97706", ":", 1.3, "Rect. mín. rotado")}
    for e in sub["envelopes"]:
        if e["id"] not in style_env:
            continue
        col, ls, lw, nm = style_env[e["id"]]
        for j, ring in enumerate(e["rings"]):
            arr = np.asarray(ring)
            ax3.plot(arr[:, 0], arr[:, 1], color=col, ls=ls, lw=lw, zorder=6, label=f"{nm} ({e['area_pct_of_w']:.1f}% W)" if j == 0 else None)
    _add_scale_bar(ax3)
    ax3.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=True, facecolor="white", fontsize=6.3, ncol=2)
    ax3.set_title("(c) Envolventes en extremos P90 (P1)", fontsize=8.4)
    _show(fig)


def fig_centrography_sde_drift() -> None:
    """Comparación ciclo-vital de elipses SDE, deriva neta P1→P2 y compacidad R_s vs. anisotropía."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fo = load_json("parametric/first_order_all.json")["datasets"]
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.0), gridspec_kw={"width_ratios": [1.08, 1.0]})

    ax = axes[0]
    _draw_basemap(ax, bm, ae["dept_polygons"])
    cols = {"P1": "#1d4ed8", "P2": "#dc2626", "P4": "#0f766e", "P5": "#d97706", "P6_2": "#7c3aed"}
    lbls = {"P1": "P1 Iniciación", "P2": "P2 Disipación", "P4": "P4 Máx. lluvia", "P5": "P5 Máx. área", "P6_2": "P6.2 Larga dur."}
    for pid, col in cols.items():
        cg = fo[pid]["centrography"]
        ax.scatter(cg["mean_x_km"], cg["mean_y_km"], s=42, color=col, zorder=7)
        ax.add_patch(
            Ellipse(
                (cg["mean_x_km"], cg["mean_y_km"]),
                width=2 * cg["sde_major_km"],
                height=2 * cg["sde_minor_km"],
                angle=cg["sde_angle_deg"],
                facecolor="none",
                edgecolor=col,
                lw=1.7,
                label=lbls[pid],
                zorder=6,
            )
        )
    p1c, p2c = fo["P1"]["centrography"], fo["P2"]["centrography"]
    ax.annotate("", xy=(p2c["mean_x_km"], p2c["mean_y_km"]), xytext=(p1c["mean_x_km"], p1c["mean_y_km"]),
                arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=2.0), zorder=8)
    ax.text(4678, 2348, "Deriva neta P1→P2\n39.14 km NO", fontsize=7.0, fontweight="bold", color="#0f172a",
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#cbd5e1", alpha=0.92), zorder=9)
    _add_scale_bar(ax)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(a) Elipses de desviación estándar (1σ SDE) por fase")

    ax2 = axes[1]
    x = np.arange(len(PATTERNS))
    rs = [fo[p]["centrography"]["std_distance_km"] for p in PATTERNS]
    an = [fo[p]["centrography"]["anisotropy"] for p in PATTERNS]
    ax2.bar(x, rs, width=0.52, color="#2563eb", alpha=0.80, label="Distancia estándar R_s (km)")
    for xi, v in zip(x, rs):
        ax2.text(xi, v - 14, f"{v:.1f}", ha="center", va="top", color="white", fontsize=6.8, fontweight="bold")
    ax2.set_xticks(x); ax2.set_xticklabels(SHORT_1L)
    ax2.set_ylabel("Distancia estándar R_s (km)")
    ax2.set_ylim(140, 245)
    ax2_r = ax2.twinx(); ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(x, an, "o-", color="#dc2626", lw=2.0, markersize=5.5, label="Anisotropía SDE (1 − b/a)")
    ax2_r.set_ylabel("Anisotropía SDE", color="#dc2626")
    ax2_r.tick_params(axis="y", labelcolor="#dc2626")
    ax2_r.set_ylim(0.20, 0.35)
    h1, l1 = ax2.get_legend_handles_labels(); h2, l2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    ax2.set_title("(b) Compacidad territorial y elongación andino-caribeña")
    _show(fig)


# ==============================================================================
# CAP. 2.2 — CSR, CUADRANTES, HEX-BINNING, KDE, NADARAYA-WATSON Y PPM
# ==============================================================================

def table_quadrats_maup(pid: str = "P1") -> pd.DataFrame:
    """Sensibilidad MAUP de conteo por cuadrantes regulares y hexagonales."""
    qs = load_json("parametric/first_order_all.json")["datasets"][pid]["quadrats_summary"]
    rows = []
    for r in qs:
        rows.append(
            {
                "Partición": r["grid_label"],
                "Celdas": int(r["n_cells"]),
                "χ²": round(float(r["chi2"]), 1),
                "VMR": round(float(r["vmr"]), 2),
                "Morisita I_d": round(float(r["morisita"]), 4),
                "p_MC": round(float(r["p_mc"]), 3),
                "Interpretación": (
                    "Rechazo severo de CSR (VMR > 1 y I_d > 1); la escala altera la magnitud de χ² por efecto MAUP."
                    if r["vmr"] > 1.0
                    else "Cercano a dispersión Poisson aleatoria."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_irregular_departments_point(pid: str = "P1") -> pd.DataFrame:
    """Densidad puntual por unidad GADM 4.1 dentro de W (Soporte I)."""
    ip = load_json("mentor/irregular_polygons.json")["regions"]
    ranked = sorted(ip, key=lambda r: float(r["densities"].get(pid, 0.0)), reverse=True)[:10]
    rows = []
    for r in ranked:
        cnt = int(r["counts"].get(pid, 0))
        dens = float(r["densities"].get(pid, 0.0)) * 1000.0
        mpp = float(r["mean_max_pp"].get(pid, 0.0))
        rows.append(
            {
                "Unidad (GADM 4.1)": r["label"],
                "País / Zona": r["country"],
                "Área en W (km²)": round(float(r["area_km2"]), 1),
                f"Puntos {SHORT_1L[P_IDX[pid]]}": cnt,
                "Dens. (ev / 10³ km²)": round(dens, 2),
                "max_pp med. (mm/h)": round(mpp, 2),
                "Interpretación": f"Concentra {dens:.1f} eventos/10³ km²; severidad puntual media de {mpp:.1f} mm/h.",
            }
        )
    return pd.DataFrame(rows)


def table_kde_sensitivity(pid: str = "P1") -> pd.DataFrame:
    """Sensibilidad de la densidad KDE de Diggle respecto al ancho de banda h."""
    ks = load_json("parametric/first_order_all.json")["datasets"][pid]["kde_summary"]
    rows = []
    for r in ks:
        h = float(r["bandwidth_km"])
        if h <= 15:
            interp = "Resuelve focos locales finos, pero conserva alta varianza muestral."
        elif h == 25:
            interp = "Compromiso sesgo–varianza de referencia entre corredores y focos."
        elif h == 40:
            interp = "Suavizado intermedio; fusiona subcorredores andinos y del Bajo Magdalena."
        else:
            interp = "Sobresuavizado regional; atenúa el pico máximo de intensidad."
        rows.append(
            {
                "Estimador KDE": r["estimator"],
                "h (km)": int(h),
                "Mín. (ev/km²)": round(float(r["min_val"]), 5),
                "Media (ev/km²)": round(float(r["mean_val"]), 5),
                "Pico máx. (ev/km²)": round(float(r["max_val"]), 5),
                "Integral en W": round(float(r["integral_over_W"]), 1),
                "Interpretación": interp,
            }
        )
    return pd.DataFrame(rows)


def table_ppm_models_and_coefs(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Comparación de modelos PPM (M0, M1, M2) y coeficientes del modelo completo M2."""
    ppm = load_json("mentor/poisson_ppm.json")["patterns"][pid]["models"]
    m_rows = []
    for m in ppm:
        if m["model_id"].startswith("M0"):
            interp = "Modelo nulo homogéneo (CSR); referencia base sin gradiente."
        elif m["model_id"].startswith("M1"):
            interp = "Gradiente cartesiano puro (x, y); captura tendencia macroespacial."
        else:
            interp = "Incorpora distancia a la costa y reduce al mínimo el criterio AIC."
        m_rows.append(
            {
                "Modelo PPM": m["label"],
                "AIC": round(float(m["aic"]), 1),
                "Devianza": round(float(m["deviance"]), 1),
                "Log-Verosim.": round(float(m["log_likelihood"]), 1),
                "Pseudo-R²": round(float(m["pseudo_r2_deviance"]), 4),
                "Interpretación": interp,
            }
        )
    m2 = ppm[-1]["coefficients"]
    c_rows = []
    for c in m2:
        eff = "incrementa" if float(c["estimate"]) > 0 else "reduce"
        sig = "estadísticamente significativo" if float(c["p_value"]) < 0.05 else "no significativo"
        c_rows.append(
            {
                "Término": c["label"],
                "β estimado": round(float(c["estimate"]), 4),
                "exp(β)": round(float(c["exp_estimate"]), 4),
                "EE": round(float(c["std_err"]), 4),
                "z": round(float(c["z"]), 2),
                "p-valor": round(float(c["p_value"]), 4),
                "Interpretación": f"Efecto {sig}; cada unidad {eff} la intensidad esperada por factor {c['exp_estimate']:.3f}.",
            }
        )
    return pd.DataFrame(m_rows), pd.DataFrame(c_rows)


def fig_density_kde_ppm() -> None:
    """Visión unificada de 6 métodos de primer orden en P1 sobre W."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fo = load_json("parametric/first_order_all.json")
    csr = load_json("mentor/csr_ann_gf.json")["csr_comparison"]
    ip, kde, ppm = load_json("mentor/irregular_polygons.json"), load_json("kde_grids.json")["layers"], load_json("mentor/poisson_ppm.json")["patterns"]["P1"]
    from matplotlib.collections import PatchCollection

    fig, axes = plt.subplots(2, 3, figsize=(12.6, 8.1))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    obs, sim = np.array(csr["obs_sample_points"]), np.array(csr["csr_w_sample_points"])
    ax.scatter(sim[:, 0], sim[:, 1], s=4.0, color="#0d9488", alpha=0.45, edgecolors="none", label="Simulación CSR uniforme", zorder=3)
    ax.scatter(obs[:, 0], obs[:, 1], s=4.0, color="#dc2626", alpha=0.45, edgecolors="none", label="Centroides observados P1", zorder=4)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
    ax.set_title("(a) Observado P1 vs. realización CSR")

    ax = axes[0, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    qg = fo["quadrat_geometries"]["square_50km"]
    qv = {r["cell_id"]: r["intensity_km2"] * 1000.0 for r in fo["datasets"]["P1"]["quadrat_cell_values"]["square_50km"]}
    pc = PatchCollection([Polygon(c["rings"][0], closed=True) for c in qg], cmap="YlOrRd", edgecolor="#ffffff", linewidth=0.3, zorder=3)
    pc.set_array(np.array([qv[c["cell_id"]] for c in qg])); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.78, pad=0.02).set_label("Densidad (ev/10³ km²)")
    ax.set_title("(b) Cuadrantes regulares 50×50 km (P1)")

    ax = axes[0, 2]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    regs = ip["regions"]
    pc2 = PatchCollection([Polygon(r["rings"][0], closed=True) for r in regs], cmap="PuBuGn", edgecolor="#334155", linewidth=0.35, zorder=3)
    pc2.set_array(np.array([r["density_p1_km2"] * 1000.0 for r in regs])); ax.add_collection(pc2)
    fig.colorbar(pc2, ax=ax, shrink=0.78, pad=0.02).set_label("Densidad GADM (ev/10³ km²)")
    ax.set_title("(c) Unidades irregulares GADM 4.1 (P1)")

    for ax_t, arr, ext, cmap, lbl, tt in [
        (axes[1, 0], _raster_array(kde["P1_kde_diggle_h25"]) * 1000.0, _raster_extent(kde["P1_kde_diggle_h25"]), "magma", "KDE Diggle (ev/10³ km²)", "(d) KDE Diggle corregido (h=25 km, P1)"),
        (axes[1, 1], _raster_array(kde["P1_nw_max_pp_h25"]), _raster_extent(kde["P1_nw_max_pp_h25"]), "plasma", "max_pp cond. (mm/h)", "(e) Nadaraya–Watson max_pp (h=25 km, P1)"),
        (axes[1, 2], _raster_array(ppm["predicted_grid"]) * 1000.0, _raster_extent(ppm["predicted_grid"]), "viridis", "λ̂(s) PPM (ev/10³ km²)", "(f) Intensidad Poisson PPM M2 (P1)"),
    ]:
        _draw_basemap(ax_t, bm, ae["dept_polygons"], lw_w=0.95)
        im = ax_t.imshow(arr, extent=ext, origin="upper", cmap=cmap, alpha=0.88, zorder=3)
        fig.colorbar(im, ax=ax_t, shrink=0.78, pad=0.02).set_label(lbl)
        _add_scale_bar(ax_t)
        ax_t.set_title(tt)
    _show(fig)


def fig_csr_and_quadrats_hex() -> None:
    """Contraste MAUP de teselaciones: QStat 4×4, Hex-binning 25/50/75 km y soporte Alfa."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fo = load_json("parametric/first_order_all.json")
    csr = load_json("mentor/csr_ann_gf.json")["csr_comparison"]["by_dataset"]["P1"]
    from matplotlib.collections import PatchCollection

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    for ring in csr["alpha_shape_rings"]:
        arr = np.asarray(ring)
        ax.plot(arr[:, 0], arr[:, 1], color="#1d4ed8", lw=1.6, zorder=6, label="Envolvente Alfa")
    c_al = np.asarray(csr["csr_alpha_sample_points"])
    ax.scatter(c_al[:, 0], c_al[:, 1], s=4.0, color="#0f766e", alpha=0.45, label="CSR en soporte Alfa", zorder=4)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(a) Control de soporte geométrico: CSR dentro de Forma Alfa")

    for ax_t, gkey, tt in [
        (axes[0, 1], "qstat_4x4", "(b) Cuadrantes QStatistic 4×4 (P1)"),
        (axes[1, 0], "hex_50km", "(c) Teselación hexagonal 50 km (P1)"),
        (axes[1, 1], "hex_25km", "(d) Teselación hexagonal fina 25 km (P1 · MAUP)"),
    ]:
        _draw_basemap(ax_t, bm, ae["dept_polygons"], lw_w=0.95)
        qg = fo["quadrat_geometries"][gkey]
        qv = {r["cell_id"]: r["intensity_km2"] * 1000.0 for r in fo["datasets"]["P1"]["quadrat_cell_values"][gkey]}
        pc = PatchCollection([Polygon(c["rings"][0], closed=True) for c in qg], cmap="YlGnBu", edgecolor="#ffffff", linewidth=0.25, zorder=3)
        pc.set_array(np.array([qv.get(c["cell_id"], 0.0) for c in qg]))
        ax_t.add_collection(pc)
        fig.colorbar(pc, ax=ax_t, shrink=0.82, pad=0.02).set_label("ev / 10³ km²")
        _add_scale_bar(ax_t)
        ax_t.set_title(tt)
    _show(fig)


def fig_kde_multibandwidth_and_nw() -> None:
    """Sensibilidad KDE a h=15 vs h=60 km y superficies Nadaraya-Watson de area_tb y duración."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    kde = load_json("kde_grids.json")["layers"]
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    specs = [
        (axes[0, 0], _raster_array(kde["P1_kde_diggle_h15"]) * 1000.0, _raster_extent(kde["P1_kde_diggle_h15"]), "magma", "ev/10³ km²", "(a) KDE Diggle h = 15 km (focos finos, P1)"),
        (axes[0, 1], _raster_array(kde["P1_kde_diggle_h60"]) * 1000.0, _raster_extent(kde["P1_kde_diggle_h60"]), "magma", "ev/10³ km²", "(b) KDE Diggle h = 60 km (suavizado regional, P1)"),
        (axes[1, 0], _raster_array(kde["P1_nw_area_tb_h25"]) / 1000.0, _raster_extent(kde["P1_nw_area_tb_h25"]), "cividis", "×10³ km²", "(c) Nadaraya–Watson área nubosa CCS (h = 25 km)"),
        (axes[1, 1], _raster_array(kde["P1_nw_duration_h25"]), _raster_extent(kde["P1_nw_duration_h25"]), "viridis", "Horas (h)", "(d) Nadaraya–Watson duración total D (h = 25 km)"),
    ]
    for ax, arr, ext, cmap, lbl, tt in specs:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        im = ax.imshow(arr, extent=ext, origin="upper", cmap=cmap, alpha=0.88, zorder=3)
        fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02).set_label(lbl)
        _add_scale_bar(ax)
        ax.set_title(tt)
    _show(fig)


# ==============================================================================
# CAP. 2.3 — SEGUNDO ORDEN, CLARK-EVANS, ANN, RIPLEY K/L/PCF Y G/F
# ==============================================================================

def table_point_second_order() -> pd.DataFrame:
    """Estadísticos de vecindad más cercana, DBSCAN base y agrupamiento marcado."""
    fo = load_json("parametric/first_order_all.json")["datasets"]
    db = load_json("parametric/dbscan_parametric.json")["datasets"]
    mk = load_json("mentor/marked_clustering.json")["patterns"]
    rows = []
    for p in PATTERNS:
        nn = fo[p]["nearest_neighbor"]
        elb = db[p]["kdist"][0]["elbow_eps_km"]
        prim = next(r for r in db[p]["stability_grid"] if r.get("is_primary"))
        w_best = max(mk[p]["ward_silhouette"], key=lambda x: x["silhouette"])
        k_best = max(mk[p]["kmeans_sweep"], key=lambda x: x["silhouette"])
        r_val = float(nn["clark_evans_R"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "d1 obs. (km)": round(float(nn["mean_d1_km"]), 3),
                "R (Clark–Evans)": round(r_val, 3),
                "z (Clark–Evans)": round(float(nn["clark_evans_z"]), 2),
                "p_MC": round(float(nn["mc_p_value"]), 3),
                "ε codo (km)": round(float(elb), 2),
                "DBSCAN base (ruido %)": f"{int(prim['n_clusters'])} cl. ({prim['noise_pct']:.1f}%)",
                "Sil. Ward (k)": f"{w_best['silhouette']:.4f} (k={int(w_best['k'])})",
                "Sil. K-Medias (k)": f"{k_best['silhouette']:.4f} (k={int(k_best['k'])})",
                "Interpretación": f"Fuerte agrupamiento espacial (R = {r_val:.3f} < 1); percolación en ε=20 km, minPts=15.",
            }
        )
    return pd.DataFrame(rows)


def table_nn_sensitivity() -> pd.DataFrame:
    """Sensibilidad de Clark–Evans (Donnelly, Naive, MC, Bootstrap y control intra/inter trayectorias)."""
    fo = load_json("parametric/first_order_all.json")["datasets"]
    rows = []
    for p in PATTERNS:
        nn = fo[p]["nearest_neighbor"]
        intra = nn.get("median_d1_intra_km")
        inter = nn.get("mean_d1_inter_km")
        ctrl = f"intra={intra:.2f} / inter={inter:.2f} km" if intra is not None and inter is not None else "1 punto/trayectoria"
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "d1 obs. (km)": round(float(nn["mean_d1_km"]), 3),
                "IC 95% Boot (km)": f"[{nn['boot_d1_ci95_lo_km']:.3f}, {nn['boot_d1_ci95_hi_km']:.3f}]",
                "R Donnelly": round(float(nn["clark_evans_R"]), 3),
                "R Naive": round(float(nn["clark_evans_R_naive"]), 3),
                "Media MC CSR (km)": round(float(nn["mc_mean_d1_km"]), 3),
                "Control trayectorias": ctrl,
                "Interpretación": "La corrección de borde de Donnelly coincide con la media nula Monte Carlo (199 réplicas).",
            }
        )
    return pd.DataFrame(rows)


def table_ann_milestones(pid: str = "P1") -> pd.DataFrame:
    """Hitos multi-orden ANN_k (k = 1, 2, 5, 10, 15, 20) frente a CSR."""
    ann = load_json("mentor/csr_ann_gf.json")["ann_multiorder"][pid]
    by_k = {int(r["k"]): r for r in ann}
    rows = []
    for k in [1, 2, 5, 10, 15, 20]:
        r = by_k[k]
        obs, theo = float(r["obs_km"]), float(r["theo_csr_km"])
        ratio = obs / theo if theo > 0 else np.nan
        rows.append(
            {
                "Orden k": k,
                "ANN obs. (km)": round(obs, 3),
                "Teórico CSR (km)": round(theo, 3),
                "Razón obs./CSR": round(ratio, 3),
                "Interpretación": f"El {k}-ésimo vecino es {(1 - ratio) * 100:.1f}% más cercano que bajo aleatoriedad CSR.",
            }
        )
    return pd.DataFrame(rows)


def fig_point_second_order() -> None:
    """Síntesis de segundo orden: elipses SDE, Besag L(r)-r, Clark-Evans y sensibilidad DBSCAN."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fo = load_json("parametric/first_order_all.json")
    csr, db = load_json("mentor/csr_ann_gf.json"), load_json("parametric/dbscan_parametric.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=1.0)
    cols = {"P1": "#1d4ed8", "P2": "#dc2626", "P4": "#0f766e", "P5": "#d97706", "P6_2": "#7c3aed"}
    lbls = {"P1": "P1 Iniciación", "P2": "P2 Disipación", "P4": "P4 Máx. lluvia", "P5": "P5 Máx. área", "P6_2": "P6.2 Larga dur."}
    for pid, col in cols.items():
        cg = fo["datasets"][pid]["centrography"]
        ax.scatter(cg["mean_x_km"], cg["mean_y_km"], s=36, color=col, zorder=7)
        ax.add_patch(Ellipse((cg["mean_x_km"], cg["mean_y_km"]), width=2 * cg["sde_major_km"], height=2 * cg["sde_minor_km"], angle=cg["sde_angle_deg"], facecolor="none", edgecolor=col, lw=1.55, label=lbls[pid], zorder=6))
    p1c, p2c = fo["datasets"]["P1"]["centrography"], fo["datasets"]["P2"]["centrography"]
    ax.annotate("", xy=(p2c["mean_x_km"], p2c["mean_y_km"]), xytext=(p1c["mean_x_km"], p1c["mean_y_km"]), arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=1.8), zorder=8)
    ax.text(4678, 2348, "Deriva neta\n39.1 km NO", fontsize=6.8, fontweight="bold", color="#0f172a", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#cbd5e1", alpha=0.88), zorder=9)
    _add_scale_bar(ax)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.2)
    ax.set_title("(a) Elipses de desviación estándar (1σ SDE) y deriva")

    ax = axes[0, 1]
    l_p1 = csr["second_order_curves"]["P1"]["L"]
    rs_l = [r["r_km"] for r in l_p1]
    ax.fill_between(rs_l, [r["lo"] - r["theo"] for r in l_p1], [r["hi"] - r["theo"] for r in l_p1], color="#94a3b8", alpha=0.35, label="Banda MC CSR (P1, α=0.01)")
    ax.axhline(0.0, color="#475569", ls="--", lw=1.1, label="Aleatoriedad CSR (L(r) − r = 0)")
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P2", "#dc2626", "P2 Disipación"), ("P4", "#0f766e", "P4 Máx. lluvia"), ("P5", "#d97706", "P5 Máx. área")]:
        ld = csr["second_order_curves"][pid]["L"]
        ax.plot([r["r_km"] for r in ld], [r["obs"] - r["theo"] for r in ld], color=col, lw=1.8, label=nm)
    ax.set_xlabel("Escala espacial r (km)"); ax.set_ylabel("Exceso de agrupamiento L(r) − r (km)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7); ax.grid(alpha=0.25, ls=":")
    ax.set_title("(b) Función L(r) − r de Ripley sobre W")

    ax = axes[1, 0]
    r_vals = [fo["datasets"][p]["nearest_neighbor"]["clark_evans_R"] for p in PATTERNS]
    eps_vals = [db["datasets"][p]["kdist"][0]["elbow_eps_km"] for p in PATTERNS]
    x = np.arange(len(PATTERNS))
    ax.bar(x - 0.18, r_vals, width=0.36, color="#0f766e", label="Índice Clark–Evans R (p ≤ 0.02)")
    ax.axhline(1.0, color="#64748b", ls="--", lw=1.0, label="Referencia aleatoria CSR (R = 1.0)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("Índice de vecindad más cercana R"); ax.set_ylim(0, 1.18)
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.plot(x + 0.18, eps_vals, color="#dc2626", marker="s", lw=1.8, markersize=5, label="Codo k-dist DBSCAN ε (km)")
    ax_r.set_ylabel("Radio óptimo ε DBSCAN (km)", color="#dc2626"); ax_r.tick_params(axis="y", labelcolor="#dc2626"); ax_r.set_ylim(8, 15)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(c) Razón Clark–Evans (R) y escala crítica DBSCAN (ε)")

    ax = axes[1, 1]
    sg = db["datasets"]["P1"]["stability_grid"]
    eps_u, minp_u = sorted({r["eps_km"] for r in sg}), sorted({r["min_samples"] for r in sg})
    mat, txt_mat = np.zeros((len(minp_u), len(eps_u))), np.zeros((len(minp_u), len(eps_u)), dtype=int)
    for r in sg:
        i, j = minp_u.index(r["min_samples"]), eps_u.index(r["eps_km"])
        mat[i, j], txt_mat[i, j] = r["noise_pct"], r["n_clusters"]
    im = ax.imshow(mat, cmap="YlOrRd", aspect="auto")
    for i in range(len(minp_u)):
        for j in range(len(eps_u)):
            ax.text(j, i, f"{txt_mat[i, j]} cl.\n({mat[i, j]:.1f}%)", ha="center", va="center", fontsize=6.5, color="white" if mat[i, j] > 22 else "#0f172a", fontweight="bold")
    ax.set_xticks(range(len(eps_u))); ax.set_xticklabels([f"{e:.0f} km" for e in eps_u])
    ax.set_yticks(range(len(minp_u))); ax.set_yticklabels([f"minPts={m}" for m in minp_u])
    ax.set_xlabel("Radio de vecindad DBSCAN ε"); ax.set_ylabel("Umbral de densidad minPts")
    fig.colorbar(im, ax=ax, shrink=0.9).set_label("Porcentaje de ruido (%)")
    ax.set_title("(d) Sensibilidad DBSCAN en P1: núcleos vs. ruido (%)")
    _show(fig)


def fig_ripley_ann_gf() -> None:
    fo, csr = load_json("parametric/first_order_all.json"), load_json("mentor/csr_ann_gf.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 8.0))

    ax = axes[0, 0]
    zs = np.linspace(-6.0, 6.0, 400)
    pdf = (1.0 / math.sqrt(2.0 * math.pi)) * np.exp(-0.5 * zs ** 2)
    ax.plot(zs, pdf, color="#0f172a", lw=1.8, label="Distribución nula N(0, 1) bajo CSR")
    ax.fill_between(zs, 0, pdf, where=(zs <= -1.96) | (zs >= 1.96), color="#dc2626", alpha=0.28, label="Región crítica α = 0.05 (|z| ≥ 1.96)")
    p1_z = fo["datasets"]["P1"]["nearest_neighbor"]["clark_evans_z"]
    p6_z = fo["datasets"]["P6_1"]["nearest_neighbor"]["clark_evans_z"]
    p6_r = fo["datasets"]["P6_1"]["nearest_neighbor"]["clark_evans_R"]
    ax.annotate(f"P6.1: z = {p6_z:.1f}\n(R = {p6_r:.3f})", xy=(-5.9, 0.03), xytext=(-5.7, 0.17), arrowprops=dict(arrowstyle="-|>", color="#7c3aed", lw=1.4), fontsize=7.1, fontweight="bold", color="#5b21b6")
    ax.annotate(f"P1: z = {p1_z:.1f}\nP3: z = -495.4\n(rechazo CSR)", xy=(-5.95, 0.08), xytext=(-5.7, 0.28), arrowprops=dict(arrowstyle="-|>", color="#1d4ed8", lw=1.4), fontsize=7.1, fontweight="bold", color="#1e3a8a")
    ax.set_xlabel("Estadístico normal estandarizado z de Clark–Evans"); ax.set_ylabel("Densidad normal estándar")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8); ax.grid(alpha=0.25, ls=":")
    ax.set_title("(a) Prueba normal de vecino más cercano (Clark–Evans)")

    ax = axes[0, 1]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P3", "#0f766e", "P3 Ocupación"), ("P5", "#d97706", "P5 Máx. área"), ("P6_1", "#7c3aed", "P6.1 Fase madura")]:
        rows = csr["ann_multiorder"][pid]
        ax.plot([r["k"] for r in rows], [r["obs_km"] for r in rows], marker="o", markersize=3.2, lw=1.7, color=col, label=f"{nm} obs.")
    theo_p1 = csr["ann_multiorder"]["P1"]
    ax.plot([r["k"] for r in theo_p1], [r["theo_csr_km"] for r in theo_p1], color="#0f172a", ls="--", lw=1.5, label="Teórico CSR (n=11,531)")
    ax.set_xlabel("Orden de vecindad k"); ax.set_ylabel("Distancia media ANN_k (km)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(b) Vecino más cercano multi-orden (k = 1–20)")

    for ax_t, key, xlab, ylab, tt in [
        (axes[1, 0], "G", "Distancia al primer vecino r (km)", "Función acumulada G(r)", "(c) Función G(r) frente a CSR"),
        (axes[1, 1], "F", "Distancia desde puntos de prueba r (km)", "Función de espacio vacío F(r)", "(d) Función F(r) frente a CSR"),
    ]:
        p1d = csr["gf_envelopes"]["P1"][key]
        rs = [g["r_km"] for g in p1d]
        ax_t.fill_between(rs, [g["lo"] for g in p1d], [g["hi"] for g in p1d], color="#94a3b8", alpha=0.35, label="Envolvente MC CSR (P1)")
        ax_t.plot(rs, [g["theo"] for g in p1d], color="#475569", ls="--", lw=1.1, label=f"Teórico {key}_pois(r)")
        for pid, col, nm in [("P1", "#1d4ed8", "P1"), ("P2", "#dc2626", "P2"), ("P5", "#d97706", "P5"), ("P6_1", "#7c3aed", "P6.1")]:
            gd = csr["gf_envelopes"][pid][key]
            ax_t.plot([g["r_km"] for g in gd], [g["obs"] for g in gd], color=col, lw=1.7, label=f"{nm} obs.")
        ax_t.set_xlabel(xlab); ax_t.set_ylabel(ylab); ax_t.grid(alpha=0.25, ls=":")
        ax_t.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8, ncol=2); ax_t.set_title(tt)
    _show(fig)


def fig_ripley_kl_pcf_domain() -> None:
    """Ripley K(r) con 99 trayectorias, Función de Correlación de Pares pcf g(r) y dominio W vs bbox."""
    csr = load_json("mentor/csr_ann_gf.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    # (a) Ripley K(r) combinado sobre W con 99 realizaciones CSR (P1)
    ax = axes[0, 0]
    kw = csr["ripley_dual"]["P1"]["K_W"]
    rk = np.array(kw["support_km"])
    for sim in kw["simulations"][:35]:
        ax.plot(rk, sim, color="#cbd5e1", lw=0.45, alpha=0.65)
    ax.fill_between(rk, kw["lo"], kw["hi"], color="#94a3b8", alpha=0.35, label="Banda 99 sims CSR (W)")
    ax.plot(rk, kw["median"], color="#0284c7", ls="--", lw=1.5, label="Mediana CSR")
    ax.plot(rk, kw["obs"], color="#dc2626", lw=2.0, label="K(r) observado (P1)")
    ax.set_xlabel("Radio r (km)"); ax.set_ylabel("K(r) (km²)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(a) K(r) de Ripley en W vs. 99 simulaciones CSR (P1)")

    # (b) Pair Correlation Function pcf g(r)
    ax = axes[0, 1]
    pcf_p1 = csr["second_order_curves"]["P1"]["pcf"]
    rp = [r["r_km"] for r in pcf_p1]
    ax.fill_between(rp, [r["lo"] for r in pcf_p1], [r["hi"] for r in pcf_p1], color="#94a3b8", alpha=0.35, label="Envolvente CSR (P1)")
    ax.axhline(1.0, color="#0f172a", ls="--", lw=1.1, label="Aleatoriedad g(r) = 1")
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P2", "#dc2626", "P2 Disipación"), ("P5", "#d97706", "P5 Máx. área"), ("P6_1", "#7c3aed", "P6.1 Madura")]:
        pc = csr["second_order_curves"][pid]["pcf"]
        ax.plot([r["r_km"] for r in pc], [r["obs"] for r in pc], color=col, lw=1.75, label=nm)
    ax.set_xlabel("Radio r (km)"); ax.set_ylabel("Función de correlación de pares g(r)")
    ymax_p = max(max(r["obs"] for r in csr["second_order_curves"][pid]["pcf"]) for pid in ["P1", "P2", "P5", "P6_1"])
    ax.set_ylim(0.75, min(6.5, ymax_p * 1.10))
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(b) Función de correlación de pares pcf g(r) por fase")

    # (c) Sensibilidad W vs bbox en G(r) y F(r)
    for ax_t, wk, bk, tt, ylab in [
        (axes[1, 0], "G_W", "G_bbox", "(c) Sensibilidad de borde en G(r): dominio W vs. caja", "G(r)"),
        (axes[1, 1], "F_W", "F_bbox", "(d) Sensibilidad de borde en F(r): dominio W vs. caja", "F(r)"),
    ]:
        gw = csr["ripley_dual"]["P1"][wk]
        gb = csr["ripley_dual"]["P1"][bk]
        ax_t.fill_between(gw["support_km"], gw["lo"], gw["hi"], color="#93c5fd", alpha=0.35, label="Banda CSR (W)")
        ax_t.fill_between(gb["support_km"], gb["lo"], gb["hi"], color="#fca5a5", alpha=0.25, label="Banda CSR (bbox)")
        ax_t.plot(gw["support_km"], gw["obs"], color="#1d4ed8", lw=2.0, label="Obs. en W")
        ax_t.plot(gb["support_km"], gb["obs"], color="#dc2626", ls="--", lw=1.8, label="Obs. en bbox")
        ax_t.plot(gw["support_km"], gw["median"], color="#0f766e", ls=":", lw=1.5, label="Mediana CSR (W)")
        ax_t.set_xlabel("Distancia r (km)"); ax_t.set_ylabel(ylab)
        ax_t.grid(alpha=0.25, ls=":"); ax_t.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)
        ax_t.set_title(tt)
    _show(fig)


# ==============================================================================
# CAP. 2.4 — DBSCAN MULTI-RÉGIMEN Y HDBSCAN
# ==============================================================================

def table_dbscan_sensitivity_24(pid: str = "P1") -> pd.DataFrame:
    """Rejilla completa de 24 escenarios DBSCAN (ε × minPts) con Silhouette y ARI."""
    sg = load_json("parametric/dbscan_parametric.json")["datasets"][pid]["stability_grid"]
    rows = []
    for r in sg:
        reg = r["regime_warning"]
        if r.get("is_primary"):
            interp = "Escenario base del capítulo: macrocorredor dominante continuo."
        elif reg == "fragmentado":
            interp = "Radio muy estricto; descompone la nube en decenas o cientos de subnúcleos locales."
        elif reg == "estable":
            interp = "Región de compromiso con ruido contenido y baja fragmentación."
        else:
            interp = "Percolación espacial: casi todos los puntos colapsan en 1 solo componente gigante."
        sil = "N/A (1 cl.)" if r.get("silhouette") is None else f"{float(r['silhouette']):.4f}"
        ari = "N/A" if r.get("ari_vs_baseline") is None else f"{float(r['ari_vs_baseline']):.3f}"
        rows.append(
            {
                "ε (km)": int(r["eps_km"]),
                "minPts": int(r["min_samples"]),
                "Clústeres": int(r["n_clusters"]),
                "Ruido (%)": round(float(r["noise_pct"]), 1),
                "Mayor comp. (%)": round(float(r["largest_cluster_frac"]) * 100.0, 1),
                "Silhouette": sil,
                "ARI vs. base": ari,
                "Régimen": reg,
                "Interpretación": interp,
            }
        )
    return pd.DataFrame(rows)


def table_hdbscan_summary() -> pd.DataFrame:
    """Resumen HDBSCAN multiescala (min_cluster_size = 50, 100, 200) across P1–P6.2."""
    hd = load_json("mentor/hdbscan_results.json")["patterns"]
    rows = []
    for p in PATTERNS:
        runs = hd[p]["runs"]
        r100 = runs["100"]
        if p in ("P3", "P6_1", "P6_2") and r100["noise_pct"] > 45:
            interp = "Fuerte fragmentación por densidad variable en trayectorias persistentes."
        elif r100["n_clusters"] <= 4:
            interp = "Estructura macro-regional compacta con bajo ruido."
        else:
            interp = "Subestructura intermedia de corredores locales."
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "n eval.": int(hd[p]["n_evaluated"]),
                "Cl. (mcs=50)": int(runs["50"]["n_clusters"]),
                "Ruido 50 (%)": round(float(runs["50"]["noise_pct"]), 1),
                "Cl. (mcs=100)": int(r100["n_clusters"]),
                "Ruido 100 (%)": round(float(r100["noise_pct"]), 1),
                "Cl. (mcs=200)": int(runs["200"]["n_clusters"]),
                "Ruido 200 (%)": round(float(runs["200"]["noise_pct"]), 1),
                "Interpretación": interp,
            }
        )
    return pd.DataFrame(rows)


def _dbscan_labels(xy: np.ndarray, eps: float, min_samples: int) -> np.ndarray:
    """Implementación determinista exacta de DBSCAN mediante árbol cKDTree."""
    n = len(xy)
    tree = cKDTree(xy)
    nbrs = tree.query_ball_point(xy, eps)
    core = np.array([len(nb) >= min_samples for nb in nbrs], dtype=bool)
    labels = np.full(n, -1, dtype=int)
    visited = np.zeros(n, dtype=bool)
    cid = 0
    for i in range(n):
        if visited[i] or not core[i]:
            continue
        labels[i] = cid
        queue = [i]
        visited[i] = True
        head = 0
        while head < len(queue):
            u = queue[head]
            head += 1
            if core[u]:
                for v in nbrs[u]:
                    if not visited[v]:
                        visited[v] = True
                        labels[v] = cid
                        if core[v]:
                            queue.append(v)
                    elif labels[v] == -1:
                        labels[v] = cid
        cid += 1
    return labels


def fig_dbscan_multiregime_and_kdist() -> None:
    """Curvas k-dist + comparación espacial de 3 regímenes DBSCAN (5 km, 10 km y 20 km base)."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    db = load_json("parametric/dbscan_parametric.json")["datasets"]
    pts_full = np.array(db["P1"]["points"])
    xy = pts_full[:, :2]
    cmap_tab = plt.get_cmap("tab20")

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    # (a) Curvas k-dist
    ax = axes[0, 0]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 (codo=12.42 km)"), ("P2", "#dc2626", "P2 (codo=12.41 km)"), ("P5", "#d97706", "P5 (codo=11.43 km)"), ("P6_2", "#7c3aed", "P6.2 (codo=12.40 km)")]:
        kd = db[pid]["kdist"]
        ax.plot([r["rank"] for r in kd], [r["distance_km"] for r in kd], color=col, lw=1.7, label=nm)
        elb = next((r for r in kd if r.get("is_elbow")), None)
        if elb:
            ax.scatter([elb["rank"]], [elb["distance_km"]], color=col, s=36, edgecolor="white", zorder=6)
    ax.axhline(10.0, color="#0f172a", ls="--", lw=1.0, label="Umbral ε = 10 km")
    ax.set_xlabel("Rango ordenado del 10-ésimo vecino"); ax.set_ylabel("Distancia k-dist (km)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)
    ax.set_title("(a) Detección de codo k-dist (k = 10) en DBSCAN")

    # Subsample 3500 points consistently for crisp visual rendering across regimes
    idx = np.linspace(0, len(xy) - 1, min(3500, len(xy)), dtype=int)
    sub_xy = xy[idx]
    for ax_t, eps, mpts, tt in [
        (axes[0, 1], 5.0, 5, "(b) Régimen fragmentado (ε = 5 km, minPts = 5)"),
        (axes[1, 0], 10.0, 10, "(c) Régimen intermedio cercano al codo (ε = 10 km, minPts = 10)"),
        (axes[1, 1], 20.0, 15, "(d) Escenario base: percolación macrocorredor (ε = 20 km, minPts = 15)"),
    ]:
        _draw_basemap(ax_t, bm, ae["dept_polygons"], lw_w=0.95)
        if eps == 20.0 and mpts == 15:
            lbls = pts_full[:, 2].astype(int)
            draw_xy = xy
            # thin plot slightly for speed/clarity while keeping all cluster/noise structure
            draw_xy, lbls = draw_xy[idx], lbls[idx]
        else:
            lbls = _dbscan_labels(sub_xy, eps=eps, min_samples=mpts)
            draw_xy = sub_xy
        noise = draw_xy[lbls < 0]
        clust_xy, clust_id = draw_xy[lbls >= 0], lbls[lbls >= 0]
        n_cl = len(set(clust_id.tolist()))
        noise_pct = 100.0 * len(noise) / len(draw_xy)
        ax_t.scatter(noise[:, 0], noise[:, 1], s=4.0, color="#64748b", alpha=0.45, label=f"Ruido ({noise_pct:.1f}%)", zorder=3)
        if len(clust_xy):
            ax_t.scatter(clust_xy[:, 0], clust_xy[:, 1], s=3.8, c=[cmap_tab(int(c) % 20) for c in clust_id], alpha=0.62, edgecolors="none", zorder=4)
        ax_t.scatter([], [], s=24, color="#1d4ed8", label=f"{n_cl} clústeres activos")
        _add_scale_bar(ax_t)
        ax_t.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
        ax_t.set_title(tt)
    _show(fig)


def fig_hdbscan_comparison() -> None:
    """Agrupamiento jerárquico de densidad variable HDBSCAN: P1 compacto vs. P6.2 fragmentado."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    hd = load_json("mentor/hdbscan_results.json")["patterns"]
    cmap_tab = plt.get_cmap("tab10")
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.0))
    for ax, pid, tt in [
        (axes[0], "P1", "(a) HDBSCAN en iniciación P1 (mcs = 100)"),
        (axes[1], "P6_2", "(b) HDBSCAN en sistemas longevos P6.2 (mcs = 100)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=1.0)
        d = hd[pid]
        run = d["runs"][str(d["primary_mcs"])]
        pts = np.array(d["primary_points"])
        noise, clust = pts[pts[:, 2] < 0], pts[pts[:, 2] >= 0]
        ax.scatter(noise[:, 0], noise[:, 1], s=3.2, color="#94a3b8", alpha=0.35, label=f"Ruido ({run['noise_pct']:.1f}%)", zorder=3)
        ax.scatter(clust[:, 0], clust[:, 1], s=3.5, c=[cmap_tab(int(c) % 10) for c in clust[:, 2]], alpha=0.55, edgecolors="none", zorder=4)
        for cl in run["clusters"]:
            col = cmap_tab(int(cl["cluster_id"]) % 10)
            for ring in cl.get("hull_rings", []):
                arr = np.asarray(ring)
                ax.plot(arr[:, 0], arr[:, 1], color=col, lw=1.4, zorder=6)
        ax.scatter([], [], s=24, color="#1d4ed8", label=f"{run['n_clusters']} clústeres + envolventes")
        _add_scale_bar(ax)
        leg = ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", framealpha=0.96, fontsize=6.5)
        leg.set_zorder(12)
        ax.set_title(tt)
    _show(fig)


# ==============================================================================
# CAP. 2.5 — MARCAS, WARD, K-MEANS+PCA Y REGIONALIZACIÓN KNN
# ==============================================================================

def table_cophenetic_and_ward_profiles(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Correlación cofenética por ligamiento y perfiles físicos de Ward (K = 4)."""
    mk = load_json("mentor/marked_clustering.json")["patterns"][pid]
    c_rows = []
    for r in mk["cophenetic"]:
        val = float(r["cophenetic_r"])
        c_rows.append(
            {
                "Método de ligamiento": r["method"],
                "Correlación cofenética r": round(val, 4),
                "Interpretación": (
                    "Maximiza homogeneidad de varianza intraclúster aunque sacrifica fidelidad dendrográfica."
                    if "Ward" in r["method"]
                    else f"Preserva {val * 100:.1f}% de la estructura de distancias originales."
                ),
            }
        )
    w_rows = []
    for w in mk["ward_profiles_k4"]:
        w_rows.append(
            {
                "Clúster Ward": f"Grupo {int(w['cluster_id']) + 1}",
                "n": int(w["n_points"]),
                "Centro (X, Y) km": f"({w['mean_x_km']:.1f}, {w['mean_y_km']:.1f})",
                "max_pp media (mm/h)": round(float(w["mean_max_pp"]), 2),
                "Mediana CCS (km²)": round(float(w["median_area_tb"]), 1),
                "Duración media (h)": round(float(w["mean_duration_h"]), 2),
                "Interpretación": (
                    "Núcleos altamente intensos y compactos."
                    if float(w["mean_max_pp"]) >= 20.0
                    else "Sistemas de intensidad moderada y extensión estándar."
                ),
            }
        )
    return pd.DataFrame(c_rows), pd.DataFrame(w_rows)


def table_kmeans_and_regionalization(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Perfiles K-Means (K=5), sensibilidad KNN y comparación de 12 regiones (K=6)."""
    mk = load_json("mentor/marked_clustering.json")["patterns"][pid]
    k_rows = [
        {
            "Clúster K-Medias": f"Clúster {int(k['cluster_id']) + 1}",
            "n": int(k["n_points"]),
            "Centro (X, Y) km": f"({k['mean_x_km']:.1f}, {k['mean_y_km']:.1f})",
            "max_pp media (mm/h)": round(float(k["mean_max_pp"]), 2),
            "Mediana CCS (km²)": round(float(k["median_area_tb"]), 1),
            "Duración media (h)": round(float(k["mean_duration_h"]), 2),
            "Interpretación": (
                "Escudo nuboso amplio (>10 mil km²) con larga persistencia."
                if float(k["median_area_tb"]) > 10000
                else "Régimen convectivo compacto en el espacio de atributos."
            ),
        }
        for k in mk["kmeans_profiles_k5"]
    ]
    reg = mk["regionalization"]
    unc = reg["unconstrained"]
    sens_rows = [
        {
            "Esquema (K=6)": "Ward libre sobre marcas",
            "Sil. atributos": round(float(unc["silhouette_marks"]), 4),
            "Sil. espacial": round(float(unc["silhouette_space"]), 4),
            "R_s medio (km)": round(float(unc["mean_spatial_rs_km"]), 1),
            "Interpretación": "Separa marcas físicas, pero dispersa regiones en todo el territorio (R_s = 224 km).",
        }
    ]
    for r in reg["knn_sensitivity"]:
        sens_rows.append(
            {
                "Esquema (K=6)": f"Regionalización KNN (k={int(r['k'])})",
                "Sil. atributos": round(float(r["silhouette_marks"]), 4),
                "Sil. espacial": round(float(r["silhouette_space"]), 4),
                "R_s medio (km)": round(float(r["mean_spatial_rs_km"]), 1),
                "Interpretación": f"Grafo de {int(r['k'])} vecinos compacta regiones a R_s={r['mean_spatial_rs_km']:.1f} km a costa de silueta de atributos.",
            }
        )
    comp_rows = []
    for sch, d in [("Libre (marcas)", unc), ("Restringida KNN(15)", reg["spatially_constrained"])]:
        for pr in d["profiles"]:
            comp_rows.append(
                {
                    "Esquema": sch,
                    "Región": f"R{int(pr['cluster_id']) + 1}",
                    "n": int(pr["n_points"]),
                    "R_s interno (km)": round(float(pr["spatial_rs_km"]), 1),
                    "max_pp (mm/h)": round(float(pr["mean_max_pp"]), 2),
                    "Mediana CCS (km²)": round(float(pr["median_area_tb"]), 1),
                    "Interpretación": f"Dispersión espacial interna de {pr['spatial_rs_km']:.1f} km con lluvia pico media {pr['mean_max_pp']:.1f} mm/h.",
                }
            )
    return pd.DataFrame(k_rows), pd.DataFrame(sens_rows), pd.DataFrame(comp_rows)


def fig_ward_dendrogram_and_map(pid: str = "P1") -> None:
    """Dendrograma jerárquico truncado de Ward (p=30) y distribución espacial K=4 sobre W."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    mk = load_json("mentor/marked_clustering.json")["patterns"][pid]
    dg = mk["dendrogram"]
    pts = np.array(mk["points"])
    cmap_tab = plt.get_cmap("Set2")

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.9), gridspec_kw={"width_ratios": [1.08, 1.0]})
    ax = axes[0]
    for xs, ys in zip(dg["icoord"], dg["dcoord"]):
        ax.plot(xs, ys, color="#1e3a8a", lw=1.15)
    ax.axhline(float(dg["cut_height_k4"]), color="#dc2626", ls="--", lw=1.4, label=f"Corte K = 4 (h = {dg['cut_height_k4']:.1f})")
    ax.set_xlabel(f"Ramas agregadas (submuestra n = {dg['n_subsample']}, p = {dg['p_leaves']} hojas)")
    ax.set_ylabel("Distancia intragrupo de Ward")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=7.0)
    ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title(f"(a) Dendrograma jerárquico de Ward ({SHORT_1L[P_IDX[pid]]})")

    ax2 = axes[1]
    _draw_basemap(ax2, bm, ae["dept_polygons"], lw_w=1.0)
    lbls = pts[:, 2].astype(int)
    for k in sorted(set(lbls.tolist())):
        sub = pts[lbls == k]
        ax2.scatter(sub[:, 0], sub[:, 1], s=4.5, color=cmap_tab(k % 8), alpha=0.60, label=f"Grupo Ward {k + 1} (n={len(sub)})", zorder=4)
    _add_scale_bar(ax2)
    ax2.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
    ax2.set_title(f"(b) Partición espacial de Ward (K = 4, {SHORT_1L[P_IDX[pid]]})")
    _show(fig)


def fig_kmeans_dual_pca_silhouette(pid: str = "P1") -> None:
    """Gráficas pareadas K-Means: Codo+PCA y Silueta por clúster+PCA."""
    mk = load_json("mentor/marked_clustering.json")["patterns"][pid]
    dc = mk["kmeans_distortion_curve"]
    pca_pts = np.array(mk["kmeans_pca_points"])
    pv = mk["pca_explained_variance"]
    byk5 = mk["kmeans_pca_by_k"]["5"]
    cmap_tab = plt.get_cmap("tab10")

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    # (a) Método del Codo
    ax = axes[0, 0]
    ax.plot([r["k"] for r in dc], [r["distortion"] for r in dc], "o-", color="#0f766e", lw=2.0, markersize=5.0)
    ax.axvline(5, color="#dc2626", ls="--", lw=1.2, label="Partición analizada (K = 5)")
    ax.set_xlabel("Número de clústeres K"); ax.set_ylabel("Distorsión media")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white")
    ax.set_title("(a) Método del Codo sobre marcas estandarizadas")

    # (b) Proyección PCA K=5
    ax = axes[0, 1]
    lbls5 = pca_pts[:, 4].astype(int)  # cols: pc1, pc2, k3, k4, k5, k6
    for k in range(5):
        sub = pca_pts[lbls5 == k]
        ax.scatter(sub[:, 0], sub[:, 1], s=7.0, color=cmap_tab(k), alpha=0.55, label=f"C{k + 1}", zorder=3)
    for c in byk5["centroids_pca"]:
        ax.scatter(c["pc1"], c["pc2"], s=95, marker="X", color="#0f172a", edgecolor="white", lw=0.8, zorder=7)
    ax.set_xlabel(f"CP1 ({pv[0] * 100:.1f}% var.)"); ax.set_ylabel(f"CP2 ({pv[1] * 100:.1f}% var.)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white", ncol=3, fontsize=6.5)
    ax.set_title(f"(b) Proyección PCA K = 5 ({sum(pv) * 100:.1f}% varianza explicada)")

    # (c) Diagrama de cuchillo de Silueta K=5
    ax = axes[1, 0]
    y_lower = 4
    for prof in byk5["silhouette_profiles"]:
        cid = int(prof["cluster_id"])
        vals = np.sort(np.array(prof["values"], dtype=float))
        y_upper = y_lower + len(vals)
        ax.fill_betweenx(np.arange(y_lower, y_upper), 0, vals, facecolor=cmap_tab(cid), edgecolor=cmap_tab(cid), alpha=0.78)
        ax.text(-0.08, y_lower + 0.5 * len(vals), f"C{cid + 1}", fontsize=7.0, fontweight="bold")
        y_lower = y_upper + 4
    ax.axvline(float(byk5["mean_silhouette"]), color="#dc2626", ls="--", lw=1.4, label=f"Silueta media = {byk5['mean_silhouette']:.4f}")
    ax.set_xlim(-0.20, 0.85); ax.set_yticks([])
    ax.set_xlabel("Coeficiente de silueta s_i"); ax.set_ylabel("Clústeres ordenados (K = 5)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(c) Diagnóstico individual de silueta por clúster")

    # (d) Inercia vs Silueta global K=2..10
    ax = axes[1, 1]
    sw = mk["kmeans_sweep"]
    ks = [r["k"] for r in sw]
    ax.plot(ks, [r["inertia"] / 1000.0 for r in sw], "o-", color="#1d4ed8", lw=1.9, label="Inercia WCSS (×10³)")
    ax.set_xlabel("Número de clústeres K"); ax.set_ylabel("Inercia intragrupo (×10³)", color="#1d4ed8")
    ax.tick_params(axis="y", labelcolor="#1d4ed8")
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.plot(ks, [r["silhouette"] for r in sw], "s--", color="#d97706", lw=1.9, label="Silueta media")
    ax_r.set_ylabel("Silueta media", color="#d97706"); ax_r.tick_params(axis="y", labelcolor="#d97706")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(d) Compromiso WCSS–Silueta (K = 2 a 10)")
    _show(fig)


def fig_regionalization_knn_dual(pid: str = "P1") -> None:
    """Regionalización espacial libre vs. restringida KNN(15) en K=6 + curva de compromiso."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    mk = load_json("mentor/marked_clustering.json")["patterns"][pid]
    pts = np.array(mk["points"])
    reg = mk["regionalization"]
    cmap_tab = plt.get_cmap("tab10")

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.7), gridspec_kw={"width_ratios": [1.05, 1.05, 0.92]})
    for ax, col_idx, lbl_s, tt in [
        (axes[0], 4, "Libre", "(a) Agrupamiento libre de marcas (K = 6)"),
        (axes[1], 5, "KNN(15)", "(b) Regionalización restringida KNN(15) (K = 6)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        lbls = pts[:, col_idx].astype(int)
        for k in range(6):
            sub = pts[lbls == k]
            ax.scatter(sub[:, 0], sub[:, 1], s=4.0, color=cmap_tab(k), alpha=0.58, label=f"R{k + 1} (n={len(sub)})", zorder=4)
        _add_scale_bar(ax)
        ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.1, ncol=2)
        ax.set_title(tt)

    ax3 = axes[2]
    knn_s = reg["knn_sensitivity"]
    sch = ["Libre"] + [f"k={int(r['k'])}" for r in knn_s]
    rs_vals = [reg["unconstrained"]["mean_spatial_rs_km"]] + [r["mean_spatial_rs_km"] for r in knn_s]
    sil_m = [reg["unconstrained"]["silhouette_marks"]] + [r["silhouette_marks"] for r in knn_s]
    x = np.arange(len(sch))
    ax3.bar(x, rs_vals, width=0.48, color="#0f766e", alpha=0.82, label="R_s intragrupo medio (km)")
    ax3.set_xticks(x); ax3.set_xticklabels(sch)
    ax3.set_ylabel("Dispersión espacial R_s (km)", color="#0f766e")
    ax3_r = ax3.twinx(); ax3_r.spines["top"].set_visible(False)
    ax3_r.plot(x, sil_m, "o-", color="#dc2626", lw=2.0, label="Silueta en marcas")
    ax3_r.set_ylabel("Silueta de atributos", color="#dc2626")
    h1, l1 = ax3.get_legend_handles_labels(); h2, l2 = ax3_r.get_legend_handles_labels()
    ax3.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.4)
    ax3.set_title("(c) Compromiso compacidad vs. atributos")
    _show(fig)


# ==============================================================================
# CAP. 2.6 — MARCAS FÍSICAS Y DINÁMICA TEMPORAL (marked_temporal_parametric.json)
# ==============================================================================

def table_marks_summary(pid: str = "P1") -> pd.DataFrame:
    """Resumen descriptivo de las seis marcas físicas asociadas a los centroides."""
    mt = load_json("parametric/marked_temporal_parametric.json")["datasets"][pid]["summary"]
    rows = []
    for r in mt:
        skew = "Fuerte asimetría positiva (cola extrema)" if float(r["mean"]) > float(r["median"]) * 1.25 else "Distribución moderadamente asimétrica"
        rows.append(
            {
                "Marca física": r["mark_col"],
                "Unidades": r["units"],
                "Media ± DE": f"{r['mean']:,.2f} ± {r['std']:,.2f}",
                "Mediana (RIC)": f"{r['median']:,.2f} ({r['iqr']:,.2f})",
                "P90": f"{r['q90']:,.2f}",
                "Máximo": f"{r['max']:,.2f}",
                "Interpretación": f"{skew} en {SHORT_1L[P_IDX[pid]]}.",
            }
        )
    return pd.DataFrame(rows)


def table_temporal_seasonal_summary(pid: str = "P1") -> pd.DataFrame:
    """Tasa estacional normalizada por horas válidas y ciclo diurno (DEF–SON)."""
    temp = load_json("parametric/marked_temporal_parametric.json")["datasets"][pid]["temporal"]
    seas = [t for t in temp if t["stratum_type"] == "seasonal"]
    rows = []
    for t in seas:
        rate = float(t["p1_rate_per_km2_per_h"]) * 1e7
        rows.append(
            {
                "Trimestre": t["stratum_label"],
                "Sistemas P1": int(t["n_systems_p1"]),
                "Horas válidas": int(t["valid_timesteps"]),
                "Tasa P1 (×10⁻⁷ km⁻² h⁻¹)": round(rate, 3),
                "max_pp medio (mm/h)": round(float(t["p1_mean_max_pp"]), 2),
                "Mediana area_tb (km²)": round(float(t["p1_median_area_tb"]), 1),
                "Interpretación": f"Registra {int(t['n_systems_p1']):,} génesis con tasa {rate:.2f}×10⁻⁷ km⁻² h⁻¹ y mediana nubosa {t['p1_median_area_tb']:,.0f} km².",
            }
        )
    return pd.DataFrame(rows)


def fig_marks_correlation_heatmap() -> None:
    """Matriz de correlaciones de Spearman entre las 6 marcas en P1 vs. P6.1."""
    mt = load_json("parametric/marked_temporal_parametric.json")["datasets"]
    cols = ["area_tb", "max_pp", "mean_pp", "volumen_mean_pp", "hvy_prec_frac", "total_duration"]
    lbls = ["Área CCS", "P_max", "P_mean", "Vol. medio", "Frac. ext.", "Duración"]
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.7))
    for ax, pid, tt in [
        (axes[0], "P1", "(a) Correlación Spearman ρ entre marcas (P1 Iniciación)"),
        (axes[1], "P6_1", "(b) Correlación Spearman ρ entre marcas (P6.1 Madura)"),
    ]:
        mat = np.eye(len(cols))
        for c in mt[pid]["correlations"]:
            if c["mark_x"] in cols and c["mark_y"] in cols:
                i, j = cols.index(c["mark_x"]), cols.index(c["mark_y"])
                mat[i, j] = mat[j, i] = float(c["spearman_rho"])
        im = ax.imshow(mat, cmap="RdBu_r", vmin=-0.5, vmax=1.0)
        for i in range(len(cols)):
            for j in range(len(cols)):
                ax.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center", fontsize=6.7,
                        color="white" if abs(mat[i, j]) > 0.55 else "#0f172a", fontweight="bold")
        ax.set_xticks(range(len(cols))); ax.set_xticklabels(lbls, rotation=28, ha="right", fontsize=7.2)
        ax.set_yticks(range(len(cols))); ax.set_yticklabels(lbls, fontsize=7.2)
        fig.colorbar(im, ax=ax, shrink=0.82).set_label("Spearman ρ")
        ax.set_title(tt)
    _show(fig)


def fig_temporal_diurnal_seasonal_annual() -> None:
    """Ciclo diurno 24 h (HL), estacional DEF–SON, serie anual 2001–2020 y perfil de edad P6.2."""
    mt = load_json("parametric/marked_temporal_parametric.json")["datasets"]
    t_p1 = mt["P1"]["temporal"]
    diu = [t for t in t_p1 if t["stratum_type"] == "diurnal_hourly"]
    seas = [t for t in t_p1 if t["stratum_type"] == "seasonal"]
    ann = [t for t in t_p1 if t["stratum_type"] == "annual"]
    age = mt["P6_2"]["cumulative_age_profile"]

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    hrs = [int(t["stratum_label"].split("_")[0]) for t in diu]
    rates = [float(t["p1_rate_per_km2_per_h"]) * 1e7 for t in diu]
    mpp = [float(t["p1_mean_max_pp"]) for t in diu]
    ax.plot(hrs, rates, "o-", color="#1d4ed8", lw=1.9, markersize=4.0, label="Tasa génesis P1 (×10⁻⁷ km⁻² h⁻¹)")
    ax.set_xlabel("Hora local (UTC−5)"); ax.set_ylabel("Tasa normalizada P1 (×10⁻⁷)", color="#1d4ed8")
    ax.set_xticks(range(0, 24, 3)); ax.grid(alpha=0.25, ls=":")
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.plot(hrs, mpp, "s--", color="#dc2626", lw=1.7, markersize=3.8, label="max_pp medio (mm/h)")
    ax_r.set_ylabel("Precipitación máx. media (mm/h)", color="#dc2626"); ax_r.tick_params(axis="y", labelcolor="#dc2626")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(a) Ciclo diurno horario de iniciación e intensidad (P1)")

    ax = axes[0, 1]
    sx = np.arange(len(seas))
    sr = [float(t["p1_rate_per_km2_per_h"]) * 1e7 for t in seas]
    sa = [float(t["p1_median_area_tb"]) / 1000.0 for t in seas]
    ax.bar(sx - 0.18, sr, width=0.36, color="#0f766e", label="Tasa P1 (×10⁻⁷ km⁻² h⁻¹)")
    ax.set_xticks(sx); ax.set_xticklabels([t["stratum_label"] for t in seas])
    ax.set_ylabel("Tasa normalizada P1 (×10⁻⁷)", color="#0f766e")
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.bar(sx + 0.18, sa, width=0.36, color="#d97706", alpha=0.82, label="Mediana CCS (×10³ km²)")
    ax_r.set_ylabel("Mediana área CCS (×10³ km²)", color="#b45309")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", fontsize=6.6)
    ax.set_title("(b) Régimen estacional normalizado (DEF–SON, P1)")

    ax = axes[1, 0]
    yrs = [int(t["stratum_label"]) for t in ann]
    cnts = [int(t["n_systems_p1"]) for t in ann]
    yr_r = [float(t["p1_rate_per_km2_per_h"]) * 1e7 for t in ann]
    ax.bar(yrs, cnts, color="#3b82f6", alpha=0.72, label="Trayectorias P1 anuales")
    ax.set_ylabel("Trayectorias anuales (n)", color="#1d4ed8")
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.plot(yrs, yr_r, "o-", color="#0f172a", lw=1.7, markersize=4.0, label="Tasa normalizada (×10⁻⁷)")
    ax_r.set_ylabel("Tasa normalizada por exposición"); ax.set_xlabel("Año")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(c) Serie interanual 2001–2020 (conteo vs. tasa normalizada)")

    ax = axes[1, 1]
    hs = [r["hour_step"] for r in age[:20]]
    ax.plot(hs, [r["mean_max_pp"] for r in age[:20]], "o-", color="#dc2626", lw=1.9, markersize=4.2, label="max_pp medio (mm/h)")
    ax.set_xlabel("Edad de trayectoria en sistemas longevos P6.2 (h)")
    ax.set_ylabel("Precipitación máx. media (mm/h)", color="#dc2626"); ax.tick_params(axis="y", labelcolor="#dc2626")
    ax.grid(alpha=0.25, ls=":")
    ax_r = ax.twinx(); ax_r.spines["top"].set_visible(False)
    ax_r.plot(hs, [r["median_area_tb"] / 1000.0 for r in age[:20]], "s--", color="#1d4ed8", lw=1.9, markersize=4.2, label="Mediana CCS (×10³ km²)")
    ax_r.set_ylabel("Área mediana CCS (×10³ km²)", color="#1d4ed8"); ax_r.tick_params(axis="y", labelcolor="#1d4ed8")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(d) Evolución horaria interna en sistemas P6.2 (1–20 h)")
    _show(fig)
