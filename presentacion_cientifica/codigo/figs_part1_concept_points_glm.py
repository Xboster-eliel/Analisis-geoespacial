"""Generador modular de figuras científicas (Parte 1: Marcos conceptuales, QC, Tema 1.1 y GLMs COSP)."""
from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

from data_loader import (
    PALETTE,
    PATTERNS,
    P_IDX,
    SHORT_1L,
    add_grid_choropleth,
    add_scale_bar,
    draw_basemap,
    load_json,
    raster_array,
    raster_extent,
    save_dual,
)


def _draw_box(ax: plt.Axes, x: float, y: float, w: float, h: float, title: str, body: str, color: str, fill: str = "#F8FAFC") -> None:
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.02", fc=fill, ec=color, lw=1.6, zorder=3)
    ax.add_patch(box)
    ax.text(x + w / 2.0, y + h - 0.04, title, ha="center", va="top", fontsize=8.4, fontweight="bold", color=color, zorder=4)
    ax.text(x + w / 2.0, y + h / 2.0 - 0.03, body, ha="center", va="center", fontsize=7.3, color="#1E293B", linespacing=1.28, zorder=4)


def gen_part1_figures() -> list[str]:
    generated: list[str] = []

    # fig01: Tres soportes geométricos del estudio
    fig, ax = plt.subplots(figsize=(10.8, 4.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    _draw_box(ax, 0.02, 0.14, 0.29, 0.74, "SOPORTE I · PUNTOS",
              "Centroides geométricos ATRACKCS\ns_i = (x_i, y_i) en EPSG:9377\n\n• 11,531 trayectorias (108,484 pasos)\n• P1..P6.2: Inicio, disip., máx., madurez\n• KDE Diggle, Nadaraya-Watson, PPM\n• Ripley K/L/G/F, DBSCAN, Ward/KNN\n• Conteos puntuales en 775 celdas",
              PALETTE["cyan"], "#EFF6FF")
    _draw_box(ax, 0.355, 0.14, 0.29, 0.74, "SOPORTE II · ÁREAS (CCS)",
              "Envolventes convexas reales (Tb ≤ 225 K)\nM_k ∩ u sobre malla y departamentos\n\n• Mediana 4,234 → 31,953 km² (7.55x)\n• Intersección 24.7 → 149.5 celdas/CCS\n• Coropletas, 5 GLMs areales, W y Moran\n• LISA-FDR, Chow, Multinivel, GWR/MGWR\n• SAR, SDM, GNS y CAR/ICAR/Leroux/BYM",
              PALETTE["teal"], "#F0FDFA")
    _draw_box(ax, 0.69, 0.14, 0.29, 0.74, "SOPORTE III · SUPERFICIES (P_max)",
              "Píxeles físicos GPM-IMERG (id_xmax)\nCampo continuo Z(s) (50×62, 2,880 nodos)\n\n• 2,254–2,466 píxeles activos en W\n• Ecs. A7–A10 sin prorrateo en empates\n• Voronoi, Delaunay, IDW (p, k)\n• Variografía WLS, anisotropía, SK/OK/KU\n• GP exactos (8 núcleos), GPC y LGCP",
              PALETTE["orange"], "#FFF7ED")
    for x0, x1 in [(0.315, 0.350), (0.650, 0.685)]:
        ax.add_patch(FancyArrowPatch((x0, 0.51), (x1, 0.51), arrowstyle="-|>", mutation_scale=16, lw=2.0, color=PALETTE["navy"]))
    ax.set_title("Figura 1.1. Arquitectura analítica integrada en tres soportes geométricos (EPSG:9377, 2001–2020)")
    save_dual(fig, "fig01_three_supports_architecture", footer="Fuente: Elaboración propia a partir del catálogo ATRACKCS (Segura, 2026) y módulos del dashboard (:3200).")
    generated.append("fig01_three_supports_architecture")

    # fig02: Proceso vs Patrón + COSP y MAUP
    fig, ax = plt.subplots(figsize=(10.6, 4.3))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    _draw_box(ax, 0.02, 0.54, 0.44, 0.36, "PROCESO ESPACIAL SUBYACENTE (No observado)",
              "Gradientes de humedad (Chocó LLJ, Caribe LLJ, ZCIT)\n+ Orografía andina + Interacción convectiva", PALETTE["navy"], "#F8FAFC")
    _draw_box(ax, 0.02, 0.10, 0.44, 0.36, "PATRÓN OBSERVADO (Muestra finita en W)",
              "Equifinalidad empírica: agrupamiento puede nacer por\ntendencia de 1er orden O por interacción de 2do orden", PALETTE["blue"], "#EFF6FF")
    _draw_box(ax, 0.54, 0.54, 0.44, 0.36, "PROBLEMA DE CAMBIO DE SOPORTE (COSP)",
              "Reducir un escudo de 32,000 km² a 1 punto o proyectarlo\ncomo polígono multi-celda altera φ̂, AUC y derrames", PALETTE["amber"], "#FFFBEB")
    _draw_box(ax, 0.54, 0.10, 0.44, 0.36, "PROBLEMA DE UNIDAD AREAL MODIFICABLE (MAUP)",
              "Efecto escala (775 celdas 20 km vs 24 GADM) y zonificación:\nLISA bajo FDR cae de 170–288 HH en celda a 0 en GADM", PALETTE["red"], "#FEF2F2")
    ax.add_patch(FancyArrowPatch((0.24, 0.53), (0.24, 0.47), arrowstyle="-|>", mutation_scale=14, lw=1.8, color=PALETTE["slate"]))
    ax.add_patch(FancyArrowPatch((0.47, 0.72), (0.53, 0.72), arrowstyle="-|>", mutation_scale=14, lw=1.8, color=PALETTE["slate"]))
    ax.add_patch(FancyArrowPatch((0.76, 0.53), (0.76, 0.47), arrowstyle="-|>", mutation_scale=14, lw=1.8, color=PALETTE["slate"]))
    ax.set_title("Figura 2.1. Marco epistemológico: proceso frente a patrón, equifinalidad, COSP y MAUP")
    save_dual(fig, "fig02_cosp_maup_conceptual", footer="Referencias base: Diggle (1985), Gotway & Young (2002), Fotheringham & Wong (1991), Baddeley et al. (2014).")
    generated.append("fig02_cosp_maup_conceptual")

    # fig03: Área de estudio real en EPSG:9377 y macrorregiones
    ae = load_json("areal/areal_exploratory.json")
    macro_names = sorted({c["macroregion"] for c in ae["grid_cells"]})
    m_map = {m: i for i, m in enumerate(macro_names)}
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7), gridspec_kw={"width_ratios": [1.15, 0.95]})
    ax = axes[0]
    draw_basemap(ax, lw_w=1.3)
    m_vals = [m_map[c["macroregion"]] for c in ae["grid_cells"]]
    from matplotlib.colors import ListedColormap
    cmap_m = ListedColormap(["#0284C7", "#16A34A", "#D97706", "#7C3AED", "#0F766E"])
    patches = [Polygon(c["rings"][0], closed=True) for c in ae["grid_cells"]]
    pc = PatchCollection(patches, cmap=cmap_m, edgecolor="#FFFFFF", linewidth=0.10, alpha=0.82, zorder=3)
    pc.set_array(np.asarray(m_vals, dtype=float))
    pc.set_clim(-0.5, len(macro_names) - 0.5)
    ax.add_collection(pc)
    for idx, mn in enumerate(macro_names):
        ax.scatter([], [], color=cmap_m(idx), s=42, label=mn)
    add_scale_bar(ax)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.6, title="5 Macrorregiones")
    ax.set_title("(a) Ventana W (296,021.12 km²), 775 celdas y 24 GADM")

    ax2 = axes[1]
    ax2.axis("off")
    spec_text = (
        "ESPECIFICACIONES DEL DOMINIO Y CATÁLOGO (2001–2020)\n\n"
        "• Archivo maestro: data/climatologia_mcs_2001_2020.parquet\n"
        "• Cobertura temporal: 2001-01-01 a 2020-12-25 UTC (80,193 h válidas)\n"
        "• Cardinalidad: 11,531 trayectorias | 108,484 pasos horarios\n"
        "• Ventana W: [-77.65°, -73.25°] × [3.95°, 9.45°]\n"
        "• Área oficial |W|: 296,021.12 km² | Perímetro |∂W|: 2,189.80 km\n"
        "• CRS métrico: EPSG:9377 (MAGNA-SIRGAS Origen Nacional, km)\n"
        "• Distorsión máxima EPSG:9377: lineal 0.2506%, areal +0.5019%\n"
        "• Soporte I: centroides | Soporte II: 775 celdas (20 km) + 24 GADM\n"
        "• Soporte III: hasta 2,520 píxeles IMERG 0.1° y grilla 50×62 (10 km)"
    )
    ax2.text(0.03, 0.94, spec_text, va="top", ha="left", fontsize=8.0, color="#0F172A",
             bbox=dict(boxstyle="round,pad=0.6", fc="#F8FAFC", ec=PALETTE["navy"], lw=1.2), linespacing=1.42)
    fig.suptitle("Figura 3.1. Localización geográfica, partición fisiográfica y métricas del sistema EPSG:9377", fontweight="bold", y=0.98)
    save_dual(fig, "fig03_study_area_epsg9377", footer="Fuente: ATRACKCS (Segura, 2026), GADM 4.1 y auditoría geométrica M2 (docs/validation_report.md).")
    generated.append("fig03_study_area_epsg9377")

    # fig04: Arquitectura computacional
    fig, ax = plt.subplots(figsize=(10.8, 4.1))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    stages = [
        (0.02, "1. DATOS CRUDOS", "Parquet maestro\n(42.1 MB, 25 cols)\n+ GADM 4.1 + Esri\nQC no destructivo", PALETTE["navy"]),
        (0.27, "2. MOTOR CIENTÍFICO", "14 scripts Python\n+ R (spatstat)\nSemilla fija 42\n29 artefactos JSON", PALETTE["cyan"]),
        (0.52, "3. API RUST / AXUM", "Puerto :3200\n33 rutas REST JSON\nGzip + AppState RAM\nWhitelist export CSV", PALETTE["teal"]),
        (0.77, "4. INTERFAZ & BOOK", "29 rutas UI React\n24 labs interactivos\n22 cuadernos MyST\n12/12 checks paridad", PALETTE["orange"]),
    ]
    for x, tt, bd, col in stages:
        _draw_box(ax, x, 0.18, 0.21, 0.66, tt, bd, col)
    for x0 in [0.235, 0.485, 0.735]:
        ax.add_patch(FancyArrowPatch((x0, 0.51), (x0 + 0.030, 0.51), arrowstyle="-|>", mutation_scale=15, lw=1.9, color=PALETTE["slate"]))
    ax.set_title("Figura 4.1. Arquitectura reproducible del sistema operativo (:3200) y flujo computacional")
    save_dual(fig, "fig04_system_pipeline_arch", footer="Fuente: dashboard/scripts/, dashboard/server/src/routes.rs, dashboard/web/src/App.tsx y scripts/execute_and_verify_book.py.")
    generated.append("fig04_system_pipeline_arch")

    # fig05: Expansión CCS y ciclo de vida normalizado
    nlc = load_json("areal/normalized_lifecycle.json")
    ae_all = ae["patterns"]
    fig, axes = plt.subplots(1, 3, figsize=(11.8, 4.1))
    ax = axes[0]
    areas = [float(ae_all[p]["choropleth"]["mask_stats"]["median_area_km2"]) / 1e3 for p in PATTERNS]
    cells_m = [float(ae_all[p]["choropleth"]["mask_stats"]["avg_cells_per_mask"]) for p in PATTERNS]
    x = np.arange(len(PATTERNS))
    ax.bar(x, areas, color=PALETTE["teal"], alpha=0.86, label="Área mediana CCS (×10³ km²)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("Área mediana CCS (×10³ km²)", color=PALETTE["teal"])
    ax_r = ax.twinx()
    ax_r.plot(x, cells_m, color=PALETTE["red"], marker="o", lw=1.8, label="Celdas/CCS")
    ax_r.set_ylabel("Celdas intersectadas / CCS", color=PALETTE["red"])
    ax_r.spines["top"].set_visible(False)
    ax.set_title("(a) Expansión 7.55× del escudo CCS")

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    pbar = [float(c["s2_p_bar"]) for c in nlc["grid_cells"]]
    add_grid_choropleth(fig, ax, pbar, cmap="RdYlBu_r", label="Progreso medio p̄ ∈ [0,1]", vmin=0.35, vmax=0.65)
    add_scale_bar(ax)
    ax.set_title("(b) Ciclo normalizado medio p̄ (Soporte II)")

    ax = axes[2]
    m_rows = nlc["macroregion_summary"]
    ym = np.arange(len(m_rows))
    ax.barh(ym - 0.18, [float(r["s1_ann_per_cell"]) for r in m_rows], height=0.34, color=PALETTE["cyan"], label="Soporte I (puntos/año)")
    ax.barh(ym + 0.18, [float(r["s2_ann_per_cell"]) / 50.0 for r in m_rows], height=0.34, color=PALETTE["orange"], label="Soporte II (CCS/año ÷ 50)")
    ax.set_yticks(ym); ax.set_yticklabels([r["macroregion"] for r in m_rows], fontsize=7.0)
    ax.invert_yaxis()
    ax.set_xlabel("Recurrencia anual media (escalas comparadas)")
    ax.set_title("(c) Contraste Soporte I vs Soporte II")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    fig.suptitle("Figura 3.2. Expansión del escudo nuboso frío CCS (Tb ≤ 225 K) y progreso normalizado del ciclo de vida", fontweight="bold", y=0.98)
    save_dual(fig, "fig05_ccs_expansion_lifecycle", footer="Fuente: areal_exploratory.json y normalized_lifecycle.json (N = 108,484 pasos, 11,531 trayectorias).")
    generated.append("fig05_ccs_expansion_lifecycle")

    # fig06: Auditoría QC y anomalías del catálogo
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axes[0]
    labels_qc = [
        "Desfase centroide vs polígono\n(>10⁻⁴°, med. 0.102°)",
        "Truncamiento en algún borde W\n(total 71,437 pasos)",
        "Contacto borde Occidental (Pacífico)",
        "Contacto borde Norte (Caribe)",
        "Contacto borde Oriental",
        "Contacto borde Sur",
    ]
    pcts_qc = [99.23, 65.85, 39.40, 22.04, 18.81, 16.58]
    y = np.arange(len(labels_qc))
    bars = ax.barh(y, pcts_qc, color=[PALETTE["amber"], PALETTE["red"], "#B91C1C", "#DC2626", "#EF4444", "#F87171"], alpha=0.88)
    ax.set_yticks(y); ax.set_yticklabels(labels_qc, fontsize=7.4)
    ax.invert_yaxis(); ax.set_xlim(0, 114); ax.set_xlabel("Porcentaje sobre 108,484 observaciones (%)")
    for b, v in zip(bars, pcts_qc):
        ax.text(v + 1.2, b.get_y() + b.get_height() / 2, f"{v:.2f}%", va="center", fontsize=7.2, fontweight="bold")
    ax.set_title("(a) Sesgos geométricos estructurales en W")

    ax = axes[1]
    anom_lbl = ["Empates id_xmax (n_xmax > 1)", "Censura borde de archivo (258 lotes)", "Discrepancia volumen_max_pp", "Cinemática NaN no inicial (26 tray.)", "Pasos secos P_max ≤ 0 mm/h", "Exclusión hvy_prec_frac > 1"]
    counts = [630, 538, 397, 174, 108, 10]
    ya = np.arange(len(anom_lbl))
    bars2 = ax.barh(ya, counts, color=PALETTE["slate"], alpha=0.86)
    ax.set_yticks(ya); ax.set_yticklabels(anom_lbl, fontsize=7.4)
    ax.invert_yaxis(); ax.set_xlim(0, 760); ax.set_xlabel("Número de registros detectados (banderas qc_*)")
    for b, v in zip(bars2, counts):
        ax.text(v + 10, b.get_y() + b.get_height() / 2, f"{v} ({v/108484*100:.2f}%)", va="center", fontsize=7.0)
    ax.set_title("(b) Banderas menores preservadas sin mutación")
    fig.suptitle("Figura 3.3. Auditoría de integridad y anomalías del catálogo (108,484 pasos; 117 brechas ≥ 5 días; 80,193 h válidas)", fontweight="bold", y=0.98)
    save_dual(fig, "fig06_qc_audit_anomalies", footer="Fuente: docs/validation_report.md, data/interim/mcs_qc.parquet y compute_surface_kriging.py.")
    generated.append("fig06_qc_audit_anomalies")

    # fig07: Centrografía P1->P2, SDE y envolventes
    fo = load_json("parametric/first_order_all.json")["datasets"]
    ee = load_json("mentor/extent_envelopes.json")["subsets"]
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.7))
    ax = axes[0]
    draw_basemap(ax, lw_w=1.0)
    cols_p = {"P1": PALETTE["blue"], "P2": PALETTE["red"], "P4": PALETTE["amber"], "P6_2": PALETTE["teal"]}
    for pid in ["P1", "P2", "P4", "P6_2"]:
        cg = fo[pid]["centrography"]
        mx, my = float(cg["mean_x_km"]), float(cg["mean_y_km"])
        ax.scatter(mx, my, s=55, color=cols_p[pid], edgecolor="white", zorder=7, label=f"{SHORT_1L[P_IDX[pid]]} ({mx:.0f}, {my:.0f})")
        ell = Ellipse((mx, my), width=2 * float(cg["sde_major_km"]), height=2 * float(cg["sde_minor_km"]),
                      angle=float(cg["sde_angle_deg"]), facecolor="none", edgecolor=cols_p[pid], lw=1.6, zorder=5)
        ax.add_patch(ell)
    p1c, p2c = fo["P1"]["centrography"], fo["P2"]["centrography"]
    ax.annotate("", xy=(p2c["mean_x_km"], p2c["mean_y_km"]), xytext=(p1c["mean_x_km"], p1c["mean_y_km"]),
                arrowprops=dict(arrowstyle="-|>", color="#0F172A", lw=2.0), zorder=8)
    ax.text(4760, 2325, "Δ P1→P2\n39.12 km", fontsize=7.2, fontweight="bold", color="#0F172A")
    add_scale_bar(ax)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.6)
    ax.set_title("(a) Centros medios, deriva P1→P2 y elipses SDE")

    ax = axes[1]
    draw_basemap(ax, lw_w=1.0)
    pts = np.asarray(ee["P1_completo"]["sample_points"], dtype=float)
    ax.scatter(pts[:, 0], pts[:, 1], s=2.2, color="#64748B", alpha=0.4, label="Muestra P1 (n=11,531)", zorder=3)
    env_cols = {"alpha_shape": PALETTE["red"], "convex_hull": PALETTE["blue"], "mrr": PALETTE["amber"], "mbr": PALETTE["teal"]}
    for env in ee["P1_completo"]["envelopes"]:
        eid = env["id"]
        if eid in env_cols and env["rings"]:
            for j, rg in enumerate(env["rings"]):
                arr = np.asarray(rg)
                ax.plot(arr[:, 0], arr[:, 1], color=env_cols[eid], lw=1.5, label=f"{env['label']} ({env['area_pct_of_w']:.0f}% W)" if j == 0 else None, zorder=6)
    add_scale_bar(ax)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.4)
    ax.set_title("(b) Envolventes de extensión espacial en P1")
    fig.suptitle("Figura 5.1. Análisis centrográfico direccional y envolventes de área efectiva (Cap. 1, Soporte I)", fontweight="bold", y=0.98)
    save_dual(fig, "fig07_centrography_drift_envelopes", footer="Fuente: first_order_all.json y extent_envelopes.json (EPSG:9377, 2001–2020).")
    generated.append("fig07_centrography_drift_envelopes")

    # fig08: Cuadrantes 50 km, 24 GADM y MAUP
    ip = load_json("mentor/irregular_polygons.json")["regions"]
    qgeom = load_json("parametric/first_order_all.json")["quadrat_geometries"]["square_50km"]
    qvals = {str(r["cell_id"]): float(r["intensity_km2"]) * 1e3 for r in fo["P1"]["quadrat_cell_values"]["square_50km"]}
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.4))
    ax = axes[0]
    draw_basemap(ax, lw_w=0.95)
    pc_q = PatchCollection([Polygon(c["rings"][0], closed=True) for c in qgeom], cmap="YlOrRd", edgecolor="#FFFFFF", lw=0.25, zorder=3)
    pc_q.set_array(np.array([qvals.get(str(c["cell_id"]), 0.0) for c in qgeom]))
    ax.add_collection(pc_q)
    fig.colorbar(pc_q, ax=ax, shrink=0.76, pad=0.02).set_label("ev / 10³ km²", fontsize=7.5)
    add_scale_bar(ax)
    ax.set_title("(a) Cuadrantes 50×50 km (P1)")

    ax = axes[1]
    draw_basemap(ax, lw_w=0.95)
    pc_g = PatchCollection([Polygon(r["rings"][0], closed=True) for r in ip], cmap="PuBuGn", edgecolor="#334155", lw=0.35, zorder=3)
    pc_g.set_array(np.array([float(r["density_p1_km2"]) * 1e3 for r in ip]))
    ax.add_collection(pc_g)
    fig.colorbar(pc_g, ax=ax, shrink=0.76, pad=0.02).set_label("GADM (ev / 10³ km²)", fontsize=7.5)
    add_scale_bar(ax)
    ax.set_title("(b) 24 unidades GADM 4.1 (P1)")

    ax = axes[2]
    qs = fo["P1"]["quadrats_summary"]
    names_q = [
        q["grid_label"]
        .replace("Cuadrantes ", "")
        .replace("Cuadrante ", "")
        .replace("Hexágonos ", "Hex ")
        .replace("Departamento", "GADM")
        for q in qs
    ]
    vmrs = [float(q["vmr"]) for q in qs]
    yq = np.arange(len(names_q))
    ax.barh(yq, vmrs, color=PALETTE["navy"], alpha=0.86)
    ax.set_yticks(yq); ax.set_yticklabels(names_q, fontsize=7.2)
    ax.invert_yaxis(); ax.set_xlabel("Razón Varianza / Media (VMR, CSR=1)")
    ax.set_title("(c) Sensibilidad MAUP en P1")
    for idx_v, v in enumerate(vmrs):
        ax.text(v + 3, idx_v, f"{v:.1f}", va="center", fontsize=6.8)
    ax.set_xlim(0, max(vmrs) * 1.22)
    fig.suptitle("Figura 5.2. Pruebas de cuadrantes, unidades irregulares GADM y efecto MAUP (Cap. 2, p_MC ≤ 0.002)", fontweight="bold", y=0.98)
    save_dual(fig, "fig08_csr_quadrats_gadm_maup", footer="Fuente: first_order_all.json e irregular_polygons.json (P1 n=11,531; todas rechazan CSR).")
    generated.append("fig08_csr_quadrats_gadm_maup")

    # fig09: KDE Diggle, Nadaraya-Watson y Poisson PPM
    kde = load_json("kde_grids.json")["layers"]
    ppm = load_json("mentor/poisson_ppm.json")["patterns"]["P1"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.3))
    for ax, layer, title, cmap, lbl, mult in [
        (axes[0], kde["P1_kde_diggle_h25"], "(a) KDE Diggle (h=25 km, P1)", "magma", "λ̂ (ev/10³ km²)", 1e3),
        (axes[1], kde["P1_nw_max_pp_h25"], "(b) Nadaraya-Watson max_pp (h=25 km)", "plasma", "P_max cond. (mm/h)", 1.0),
        (axes[2], ppm["predicted_grid"], "(c) Poisson PPM M2 (cuadratura 10 km)", "viridis", "λ̂_PPM (ev/10³ km²)", 1e3),
    ]:
        draw_basemap(ax, lw_w=0.95)
        im = ax.imshow(raster_array(layer) * mult, extent=raster_extent(layer), origin="upper", cmap=cmap, alpha=0.88, zorder=3)
        fig.colorbar(im, ax=ax, shrink=0.78, pad=0.02).set_label(lbl)
        add_scale_bar(ax)
        ax.set_title(title)
    fig.suptitle("Figura 5.3. Intensidad de primer orden (KDE vs. PPM) y severidad condicional marcada (Nadaraya-Watson)", fontweight="bold", y=0.98)
    save_dual(fig, "fig09_kde_nw_ppm_surfaces", footer="Fuente: kde_grids.json y poisson_ppm.json (P1 n=11,531; pseudo-R² de devianza PPM: 4.34% en P1 hasta 19.78% en P6.2).")
    generated.append("fig09_kde_nw_ppm_surfaces")

    # fig10: Segundo orden (Clark-Evans R + Ripley L/G/F)
    csr = load_json("mentor/csr_ann_gf.json")
    rd = csr["ripley_dual"]["P1"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    r_vals = [float(fo[p]["nearest_neighbor"]["clark_evans_R"]) for p in PATTERNS]
    cols_nn = [PALETTE["amber"] if p in {"P3", "P6_1", "P6_2"} else PALETTE["cyan"] for p in PATTERNS]
    bars_r = ax.bar(np.arange(len(PATTERNS)), r_vals, color=cols_nn, alpha=0.9)
    ax.axhline(1.0, color=PALETTE["red"], ls="--", lw=1.4, label="CSR (R = 1.0)")
    ax.set_xticks(np.arange(len(PATTERNS))); ax.set_xticklabels(SHORT_1L)
    ax.set_ylim(0, 1.15); ax.set_ylabel("Razón Clark–Evans R (Donnelly)")
    for b, v in zip(bars_r, r_vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.025, f"{v:.3f}", ha="center", fontsize=6.6)
    ax.set_title("(a) Vecino más cercano: R clásico vs. Lagrangiano")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[1]
    lw = rd["L_W"]
    r_km = np.asarray(lw["support_km"], dtype=float)
    ax.fill_between(r_km, np.asarray(lw["lo"]) - r_km, np.asarray(lw["hi"]) - r_km, color="#CBD5E1", alpha=0.65, label="Envolvente CSR (99 sim.)")
    ax.plot(r_km, np.asarray(lw["obs"]) - r_km, color=PALETTE["navy"], lw=2.0, label="L(d) − d observado (P1)")
    ax.axhline(0.0, color=PALETTE["red"], ls=":", lw=1.2)
    ax.set_xlabel("Distancia d (km)"); ax.set_ylabel("L(d) − d (km)")
    ax.set_title("(b) Ripley centrada L(d) − d en ventana W")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[2]
    gw = rd["G_W"]
    fw = rd["F_W"]
    ax.fill_between(gw["support_km"], gw["lo"], gw["hi"], color="#BFDBFE", alpha=0.45, label="Banda CSR G(d)")
    ax.plot(gw["support_km"], gw["obs"], color=PALETTE["blue"], lw=1.9, label="G(d) observado")
    ax.fill_between(fw["support_km"], fw["lo"], fw["hi"], color="#FDE68A", alpha=0.45, label="Banda CSR F(d)")
    ax.plot(fw["support_km"], fw["obs"], color=PALETTE["amber"], lw=1.9, ls="--", label="F(d) observado")
    ax.set_xlabel("Distancia d (km)"); ax.set_ylabel("Probabilidad acumulada")
    ax.set_title("(c) Funciones G(d) y F(d) frente a CSR")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)
    fig.suptitle("Figura 5.4. Interacción espacial de segundo orden frente a aleatoriedad espacial completa (Cap. 3)", fontweight="bold", y=0.98)
    save_dual(fig, "fig10_second_order_nn_ripley", footer="Fuente: first_order_all.json y csr_ann_gf.json (barras ámbar indican series horarias con autocorrelación intra-trayectoria).")
    generated.append("fig10_second_order_nn_ripley")

    # fig11: DBSCAN percolación y HDBSCAN
    db = load_json("parametric/dbscan_parametric.json")["datasets"]
    hd = load_json("mentor/hdbscan_results.json")["patterns"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    kd = db["P1"]["kdist"]
    kd_x = [int(r["rank"]) for r in kd]
    kd_y = [float(r["distance_km"]) for r in kd]
    elbow_eps = float(kd[0]["elbow_eps_km"])
    ax.plot(kd_x, kd_y, color=PALETTE["navy"], lw=1.8, label="k-dist ordenada (k=10)")
    ax.axhline(elbow_eps, color=PALETTE["red"], ls="--", lw=1.4, label=f"Codo ε = {elbow_eps:.2f} km")
    ax.axhline(20.0, color=PALETTE["amber"], ls=":", lw=1.4, label="Umbral percolación 20 km")
    ax.set_xlabel("Puntos ordenados (muestra decilada)"); ax.set_ylabel("Distancia al 10° vecino (km)")
    ax.set_title("(a) Curva k-dist y codo óptimo (P1)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[1]
    sg = db["P1"]["stability_grid"]
    eps_u = sorted({float(r["eps_km"]) for r in sg})
    mp_u = sorted({int(r["min_samples"]) for r in sg})
    mat = np.zeros((len(eps_u), len(mp_u)))
    for r in sg:
        mat[eps_u.index(float(r["eps_km"])), mp_u.index(int(r["min_samples"]))] = float(r["n_clusters"])
    im_db = ax.imshow(mat, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(len(mp_u))); ax.set_xticklabels([str(m) for m in mp_u])
    ax.set_yticks(range(len(eps_u))); ax.set_yticklabels([f"{e:g}" for e in eps_u])
    for i in range(len(eps_u)):
        for j in range(len(mp_u)):
            ax.text(j, i, f"{int(mat[i, j])}", ha="center", va="center", fontsize=6.8, color="white" if mat[i, j] > mat.max() * 0.55 else "#0F172A")
    fig.colorbar(im_db, ax=ax, shrink=0.82, pad=0.02).set_label("N° clústeres DBSCAN")
    ax.set_xlabel("minPts"); ax.set_ylabel("Radio ε (km)")
    ax.set_title("(b) Sensibilidad DBSCAN (percolación ε≥20 km)")

    ax = axes[2]
    x_h = np.arange(len(PATTERNS))
    n_50 = [int(hd[p]["runs"]["50"]["n_clusters"]) for p in PATTERNS]
    noise_50 = [float(hd[p]["runs"]["50"]["noise_pct"]) for p in PATTERNS]
    ax.bar(x_h, n_50, color=PALETTE["teal"], alpha=0.85, label="Clústeres HDBSCAN (mcs=50)")
    ax.set_xticks(x_h); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("Clústeres jerárquicos", color=PALETTE["teal"])
    ax_hr = ax.twinx()
    ax_hr.plot(x_h, noise_50, color=PALETTE["red"], marker="o", lw=1.7, label="% ruido HDBSCAN")
    ax_hr.set_ylabel("Ruido aislado (%)", color=PALETTE["red"])
    ax_hr.spines["top"].set_visible(False)
    ax.set_title("(c) HDBSCAN jerárquico (extensión verificada)")
    fig.suptitle("Figura 5.5. Percolación geográfica en DBSCAN métrico frente a fragmentación jerárquica HDBSCAN (Cap. 4)", fontweight="bold", y=0.98)
    save_dual(fig, "fig11_dbscan_percolation_hdbscan", footer="Fuente: dbscan_parametric.json y hdbscan_results.json (en P3, P6.1 y P6.2 DBSCAN evalúa submuestra determinística de 12,000 pts).")
    generated.append("fig11_dbscan_percolation_hdbscan")

    # fig12: Regionalización Ward, K-Means y KNN(15)
    mc = load_json("mentor/marked_clustering.json")["patterns"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.2))
    ax = axes[0]
    kw = mc["P1"]["kmeans_sweep"]
    ks = [int(r["k"]) for r in kw]
    ax.plot(ks, [float(r["silhouette"]) for r in kw], marker="o", lw=1.9, color=PALETTE["blue"], label="Silueta K-Means")
    ax.set_xlabel("Número de clústeres K"); ax.set_ylabel("Índice de Silueta")
    ax.set_title("(a) Calidad estadística K-Means (P1)")
    ax.grid(True, linestyle=":", alpha=0.45)

    ax = axes[1]
    x_r = np.arange(len(PATTERNS))
    rs_unc = [float(mc[p]["regionalization"]["unconstrained"]["mean_spatial_rs_km"]) for p in PATTERNS]
    rs_knn = [float(mc[p]["regionalization"]["spatially_constrained"]["mean_spatial_rs_km"]) for p in PATTERNS]
    ax.bar(x_r - 0.18, rs_unc, width=0.34, color="#94A3B8", label="K-Means libre (atributos)")
    ax.bar(x_r + 0.18, rs_knn, width=0.34, color=PALETTE["teal"], label="Con restricción KNN (k=15)")
    ax.set_xticks(x_r); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("Dispersión intra-región R_s (km)")
    ax.set_title("(b) Compacidad geográfica: libre vs KNN(15)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5)

    ax = axes[2]
    sil_unc = [float(mc[p]["regionalization"]["unconstrained"]["silhouette_marks"]) for p in PATTERNS]
    sil_knn = [float(mc[p]["regionalization"]["spatially_constrained"]["silhouette_marks"]) for p in PATTERNS]
    ax.bar(x_r - 0.18, sil_unc, width=0.34, color=PALETTE["cyan"], label="Silueta libre")
    ax.bar(x_r + 0.18, sil_knn, width=0.34, color=PALETTE["orange"], label="Silueta KNN(15)")
    ax.axhline(0.0, color="#0F172A", lw=0.9)
    ax.set_xticks(x_r); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("Silueta multivariada (marcas)")
    ax.set_title("(c) Costo en homogeneidad física")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    fig.suptitle("Figura 5.6. Regionalización multivariada y compromiso compacidad espacial vs. homogeneidad de atributos (Cap. 5)", fontweight="bold", y=0.98)
    save_dual(fig, "fig12_regionalization_ward_kmeans_knn", footer="Fuente: marked_clustering.json (UPGMA r_cof = 0.656–0.757 vs Ward r_cof = 0.357–0.403).")
    generated.append("fig12_regionalization_ward_kmeans_knn")

    # fig13: Dinámica temporal (diurna/trimestral/anual) + desacople P4 vs P5
    mt = load_json("parametric/marked_temporal_parametric.json")["datasets"]
    t_rows = mt["P3"]["temporal"]
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    diu = [r for r in t_rows if r["stratum_type"] == "diurnal_block"]
    ax.plot(range(len(diu)), [float(r["p1_rate_per_km2_per_h"]) * 1e6 for r in diu], marker="o", lw=1.8, color=PALETTE["blue"], label="P1 Iniciación")
    ax.plot(range(len(diu)), [float(r["p4_rate_per_km2_per_h"]) * 1e6 for r in diu], marker="s", lw=1.8, color=PALETTE["red"], label="P4 Máx. lluvia")
    ax.set_xticks(range(len(diu))); ax.set_xticklabels([r["stratum_label"].split()[0] for r in diu], rotation=20, fontsize=6.6)
    ax.set_ylabel("Tasa normalizada (×10⁻⁶ ev/km²·h)")
    ax.set_title("(a) Ciclo diurno UTC-5 (LST)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[1]
    seas = [r for r in t_rows if r["stratum_type"] == "quarter"]
    ax.bar(np.arange(len(seas)) - 0.18, [float(r["p1_rate_per_km2_per_h"]) * 1e6 for r in seas], width=0.35, color=PALETTE["cyan"], label="P1 Iniciación")
    ax.bar(np.arange(len(seas)) + 0.18, [float(r["p4_rate_per_km2_per_h"]) * 1e6 for r in seas], width=0.35, color=PALETTE["amber"], label="P4 Máx. lluvia")
    ax.set_xticks(np.arange(len(seas))); ax.set_xticklabels([r["stratum_label"] for r in seas], fontsize=7.0)
    ax.set_ylabel("Tasa normalizada (×10⁻⁶ ev/km²·h)")
    ax.set_title("(b) Ciclo estacional (trimestres)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[2]
    yr = [r for r in t_rows if r["stratum_type"] == "year"]
    yrs = [int(r["stratum_label"]) for r in yr]
    ax.plot(yrs, [float(r["p4_rate_per_km2_per_h"]) * 1e6 for r in yr], marker="o", ms=3.2, lw=1.7, color=PALETTE["navy"])
    ax.set_xlabel("Año (2001–2020)"); ax.set_ylabel("Tasa P4 (×10⁻⁶ ev/km²·h)")
    ax.set_title("(c) Variabilidad interanual (P4 vs P5: 80.8% desacople)")
    ax.grid(True, linestyle=":", alpha=0.45)
    fig.suptitle("Figura 5.7. Dinámica temporal normalizada por exposición válida (80,193 h) y desacople de fases (Cap. 5)", fontweight="bold", y=0.98)
    save_dual(fig, "fig13_temporal_cycles_and_p4_p5", footer="Fuente: marked_temporal_parametric.json (P4 max_pp y P5 max_area_tb difieren en paso horario en 80.8% de trayectorias).")
    generated.append("fig13_temporal_cycles_and_p4_p5")

    # fig14..fig18: Contraste COSP en 5 familias GLM (Tema 1.2 vs Tema 2.0 sobre 775 celdas)
    gp = load_json("glm/glm_models.json")["patterns"]
    ga = load_json("areal/areal_glm_models.json")["patterns"]
    x_g = np.arange(len(PATTERNS))

    # fig14: OLS Gaussiano R2_adj
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axes[0]
    ax.bar(x_g - 0.18, [float(gp[p]["gaussian"]["responses"]["log_count"]["specs"][-1]["adj_r2"]) for p in PATTERNS], width=0.35, color=PALETTE["cyan"], label="Soporte I · ln(conteo+1)")
    ax.bar(x_g + 0.18, [float(ga[p]["gaussian"]["responses"]["log_count"]["specs"][-1]["adj_r2"]) for p in PATTERNS], width=0.35, color=PALETTE["teal"], label="Soporte II · ln(C_i+1)")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 1.02); ax.set_ylabel("R² ajustado OLS M3")
    ax.set_title("(a) Explicación de frecuencia/cobertura")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    ax = axes[1]
    ax.bar(x_g - 0.18, [float(gp[p]["gaussian"]["responses"]["mean_max_pp"]["specs"][-1]["adj_r2"]) for p in PATTERNS], width=0.35, color=PALETTE["amber"], label="Soporte I · mean_max_pp")
    ax.bar(x_g + 0.18, [float(ga[p]["gaussian"]["responses"]["mean_max_pp"]["specs"][-1]["adj_r2"]) for p in PATTERNS], width=0.35, color=PALETTE["orange"], label="Soporte II · mean_max_pp")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 1.02); ax.set_ylabel("R² ajustado OLS M3")
    ax.set_title("(b) Severidad media de lluvia (mean_max_pp)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    fig.suptitle("Figura 5.8. Regresión Lineal Gaussiana (Cap. 6 vs. 2.0.1): efecto del soporte en R²_adj (775 celdas)", fontweight="bold", y=0.98)
    save_dual(fig, "fig14_glm_ols_cosp_contrast", footer="Fuente: glm_models.json y areal_glm_models.json (N = 775 celdas; OLS falla independencia residual).")
    generated.append("fig14_glm_ols_cosp_contrast")

    # fig15: Logística ROC-AUC 5-Fold
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axes[0]
    auc_p = [float(gp[p]["logistic"]["targets"]["presencia_extrema"]["cv_5fold"]["mean_auc"]) for p in PATTERNS]
    auc_a = [float(ga[p]["logistic"]["targets"]["presencia_extrema"]["cv_5fold"]["mean_auc"]) for p in PATTERNS]
    ax.plot(x_g, auc_p, marker="o", lw=1.9, color=PALETTE["blue"], label="Soporte I · P90 puntual")
    ax.plot(x_g, auc_a, marker="s", lw=1.9, color=PALETTE["teal"], label="Soporte II · Q75 P90 areal")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.65, 1.02); ax.set_ylabel("AUC ROC (5-Fold CV)")
    ax.set_title("(a) Discriminación de eventos extremos")
    ax.grid(True, linestyle=":", alpha=0.45); ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[1]
    roc_p = gp["P1"]["logistic"]["targets"]["presencia_extrema"]["roc_curve"]
    roc_a = ga["P1"]["logistic"]["targets"]["presencia_extrema"]["roc_curve"]
    ax.plot([0, 1], [0, 1], ls="--", color="#94A3B8", lw=1.2)
    ax.plot([r["fpr"] for r in roc_p], [r["tpr"] for r in roc_p], lw=1.8, color=PALETTE["blue"], label=f"P1 Soporte I (AUC={auc_p[0]:.3f})")
    ax.plot([r["fpr"] for r in roc_a], [r["tpr"] for r in roc_a], lw=1.8, color=PALETTE["teal"], label=f"P1 Soporte II (AUC={auc_a[0]:.3f})")
    ax.set_xlabel("Tasa de falsos positivos (FPR)"); ax.set_ylabel("Tasa de verdaderos positivos (TPR)")
    ax.set_title("(b) Curvas ROC comparadas en P1")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8)
    fig.suptitle("Figura 5.9. Regresión Logística (Cap. 7 vs. 2.0.2): estabilización bajo envolventes CCS", fontweight="bold", y=0.98)
    save_dual(fig, "fig15_glm_logit_roc_cosp", footer="Fuente: glm_models.json y areal_glm_models.json (validación cruzada estratificada de 5 pliegues).")
    generated.append("fig15_glm_logit_roc_cosp")

    # fig16: Poisson sobredispersión COSP
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axes[0]
    phi_p = [float(gp[p]["poisson"]["regimes"]["total"]["primary_summary"]["pearson_dispersion"]) for p in PATTERNS]
    phi_a = [float(ga[p]["poisson"]["regimes"]["total"]["primary_summary"]["pearson_dispersion"]) for p in PATTERNS]
    ax.bar(x_g - 0.18, phi_p, width=0.35, color=PALETTE["cyan"], label="Soporte I · conteos puntuales")
    ax.bar(x_g + 0.18, phi_a, width=0.35, color=PALETTE["red"], label="Soporte II · intersecciones CCS")
    ax.axhline(1.0, color="#0F172A", ls="--", lw=1.2, label="Equidispersión Poisson (φ̂ = 1)")
    ax.set_yscale("log"); ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("Sobredispersión φ̂ (escala log)")
    ax.set_title("(a) Multiplicación ~10× de φ̂ por COSP")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.5)

    ax = axes[1]
    mv = ga["P1"]["poisson"]["regimes"]["total"]["mean_var_bins"]
    ax.scatter([b["mean_y"] for b in mv], [b["var_y"] for b in mv], s=32, color=PALETTE["red"], label="Varianza observada (CCS P1)")
    xs_mv = np.linspace(1, max(b["mean_y"] for b in mv), 60)
    ax.plot(xs_mv, xs_mv, ls="--", color="#0F172A", lw=1.5, label="Supuesto Poisson Var = μ")
    ax.set_xlabel("Media por decil μ"); ax.set_ylabel("Varianza observada")
    ax.set_title("(b) Ruptura de equidispersión en Soporte II (P1)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    fig.suptitle("Figura 5.10. Regresión de Poisson (Cap. 8 vs. 2.0.3): sobredispersión inducida por solapamiento CCS", fontweight="bold", y=0.98)
    save_dual(fig, "fig16_glm_poisson_overdispersion", footer="Fuente: glm_models.json y areal_glm_models.json (φ̂ puntual: 5.97–56.34; φ̂ areal: 41.83–680.08).")
    generated.append("fig16_glm_poisson_overdispersion")

    # fig17: Binomial Negativa NB2 (Delta AIC e inflación de EE)
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.1))
    ax = axes[0]
    daic_p = [-float(gp[p]["negbin"]["regimes"]["total"]["summary"]["delta_aic_vs_poisson"]) / 1e3 for p in PATTERNS]
    daic_a = [-float(ga[p]["negbin"]["regimes"]["total"]["summary"]["delta_aic_vs_poisson"]) / 1e3 for p in PATTERNS]
    ax.bar(x_g - 0.18, daic_p, width=0.35, color=PALETTE["blue"], label="Soporte I (×10³ AIC ganado)")
    ax.bar(x_g + 0.18, daic_a, width=0.35, color=PALETTE["teal"], label="Soporte II (×10³ AIC ganado)")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_yscale("log"); ax.set_ylabel("Mejora ΔAIC NB2 frente a Poisson (×10³)")
    ax.set_title("(a) Ganancia en verosimilitud NB2")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[1]
    se_p = [float(gp[p]["negbin"]["regimes"]["total"]["summary"]["mean_se_inflation_vs_poisson"]) for p in PATTERNS]
    se_a = [float(ga[p]["negbin"]["regimes"]["total"]["summary"]["mean_se_inflation_vs_poisson"]) for p in PATTERNS]
    ax.plot(x_g, se_p, marker="o", lw=1.8, color=PALETTE["blue"], label="Corrección EE · Soporte I (2.98×–11.33×)")
    ax.plot(x_g, se_a, marker="s", lw=1.8, color=PALETTE["teal"], label="Corrección EE · Soporte II (7.13×–28.84×)")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("Factor de corrección de EE (NB2 / Poisson)")
    ax.set_title("(b) Subestimación de errores estándar bajo Poisson")
    ax.grid(True, linestyle=":", alpha=0.45); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.5)
    fig.suptitle("Figura 5.11. Regresión Binomial Negativa NB2 (Cap. 9 vs. 2.0.4): corrección de varianza cuadrática", fontweight="bold", y=0.98)
    save_dual(fig, "fig17_glm_nb2_aic_se_correction", footer="Fuente: glm_models.json y areal_glm_models.json (NB2 corrige inferencia en ambos soportes).")
    generated.append("fig17_glm_nb2_aic_se_correction")

    # fig18: ZINB y Vuong en excedencias P90
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    zp_tot = [float(gp[p]["summary"]["count_total_zero_pct"]) for p in PATTERNS]
    zp_p90 = [float(gp[p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["obs_zero_pct"]) for p in PATTERNS]
    za_p90 = [float(ga[p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["obs_zero_pct"]) for p in PATTERNS]
    ax.bar(x_g - 0.22, zp_tot, width=0.22, color="#94A3B8", label="Pt. total (7.2–15.9%)")
    ax.bar(x_g, zp_p90, width=0.22, color=PALETTE["blue"], label="Pt. P90 (14.8–50.3%)")
    ax.bar(x_g + 0.22, za_p90, width=0.22, color=PALETTE["orange"], label="CCS P90 (50.1–51.4%)")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("Celdas con cero (%)")
    ax.set_title("(a) Ceros observados (CCS total = 0.0%)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.0)

    ax = axes[1]
    vp = [float(gp[p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["vuong_zinb_vs_nb"]) for p in PATTERNS]
    va = [float(ga[p]["zero_inflated"]["regimes"]["extremos_p90"]["summary"]["vuong_zinb_vs_nb"]) for p in PATTERNS]
    ax.plot(x_g, vp, marker="o", lw=1.8, color=PALETTE["blue"], label="Vuong z · Soporte I (P90)")
    ax.plot(x_g, va, marker="s", lw=1.8, color=PALETTE["orange"], label="Vuong z · Soporte II (P90)")
    ax.axhline(1.96, color=PALETTE["red"], ls="--", lw=1.3, label="Umbral z = +1.96 (p<0.05)")
    ax.set_xticks(x_g); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("Estadístico z de Vuong (ZINB vs NB2)")
    ax.set_title("(b) Prueba de Vuong en excedencias extremas")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.3)

    ax = axes[2]
    draw_basemap(ax, lw_w=0.95)
    pi_vals = ga["P1"]["zero_inflated"]["regimes"]["extremos_p90"]["cell_maps"]["prob_struct_zero_zinb"]
    add_grid_choropleth(fig, ax, pi_vals, cmap="YlGnBu", label="Prob. estructural π̂ (P1 CCS)")
    add_scale_bar(ax)
    ax.set_title("(c) Cero estructural ZINB P90 (P1 Soporte II)")
    fig.suptitle("Figura 5.12. Modelos Cero-Inflados ZIP/ZINB (Cap. 10 vs. 2.0.5): necesidad en excedencias discretas", fontweight="bold", y=0.98)
    save_dual(fig, "fig18_glm_zinb_vuong_p90", footer="Fuente: glm_models.json y areal_glm_models.json (en CCS total hay 0% ceros; ZINB opera en excedencias P90).")
    generated.append("fig18_glm_zinb_vuong_p90")

    return generated
