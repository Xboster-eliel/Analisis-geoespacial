"""Tablas y figuras del Capítulo 3 (Tema 2: Datos Areales, Soporte II, Heterogeneidad y Dependencia)."""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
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


# ==============================================================================
# CAP. 3.1 — COROPLETAS, CICLO NORMALIZADO Y 24 UNIDADES GADM 4.1
# ==============================================================================

def table_choropleth_classifiers(pid: str = "P5") -> pd.DataFrame:
    """Evaluación de los nueve algoritmos mapclassify sobre cobertura CCS en 775 celdas."""
    ch = load_json("areal/areal_exploratory.json")["patterns"][pid]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]
    rank = ch["classifier_ranking"]
    sch = ch["schemes"]
    rows = []
    for r in rank:
        k = r["key"]
        bins = sch[k]["bins"]
        cuts = ", ".join(f"{b:,.0f}" for b in bins[:4]) + f", {bins[-1]:,.0f}"
        gadf = float(r["gadf"])
        rows.append(
            {
                "Algoritmo (mapclassify)": r["label"],
                "Clases (k)": int(r["k_classes"]),
                "GADF": round(gadf, 4),
                "ADCM": round(float(r["adcm"]), 1),
                "Cortes superiores": cuts,
                "Interpretación": (
                    "Ajuste óptimo por mínima varianza intraclase (Fisher–Jenks / Natural Breaks)."
                    if gadf >= 0.80
                    else "Mayor pérdida de homogeneidad interna al imponer cortes fijos o cuantiles."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_departments_top() -> pd.DataFrame:
    """Primeras ocho unidades territoriales colombianas ordenadas por cobertura equivalente P1."""
    ae = load_json("areal/areal_exploratory.json")
    r_p1 = {r["dept_id"]: r for r in ae["patterns"]["P1"]["choropleth"]["mask_stats"]["dept_ranking"]}
    r_p5 = {r["dept_id"]: r for r in ae["patterns"]["P5"]["choropleth"]["mask_stats"]["dept_ranking"]}
    meta = {d["dept_id"]: d for d in ae["dept_polygons"]}
    col_ids = [
        d["dept_id"]
        for d in sorted(r_p1.values(), key=lambda x: x["mask_cov_equiv"], reverse=True)
        if meta[d["dept_id"]].get("country") == "Colombia"
    ][:8]
    rows = []
    for did in col_ids:
        a, b = r_p1[did], r_p5[did]
        rows.append(
            {
                "Unidad territorial": a["department"],
                "Macrorregión": a["macroregion"],
                "Área (km²)": round(float(a["area_km2"]), 1),
                "Impactos P1": int(a["mask_hits"]),
                "Cob. eq. P1": round(float(a["mask_cov_equiv"]), 2),
                "Cob. eq. P5": round(float(b["mask_cov_equiv"]), 2),
                "max_pp media P1 (mm/h)": round(float(a["mean_max_pp"]), 2),
                "Interpretación": f"Expansión {b['mask_cov_equiv'] / max(a['mask_cov_equiv'], 1e-6):.1f}× entre P1 y P5 bajo severidad media {a['mean_max_pp']:.1f} mm/h.",
            }
        )
    return pd.DataFrame(rows)


def table_departments_all24() -> pd.DataFrame:
    """Catálogo completo de las 24 unidades territoriales y marítimas GADM 4.1 en W."""
    ae = load_json("areal/areal_exploratory.json")
    r_p1 = {r["dept_id"]: r for r in ae["patterns"]["P1"]["choropleth"]["mask_stats"]["dept_ranking"]}
    r_p5 = {r["dept_id"]: r for r in ae["patterns"]["P5"]["choropleth"]["mask_stats"]["dept_ranking"]}
    r_p62 = {r["dept_id"]: r for r in ae["patterns"]["P6_2"]["choropleth"]["mask_stats"]["dept_ranking"]}
    meta = {d["dept_id"]: d for d in ae["dept_polygons"]}
    ordered = sorted(r_p1.values(), key=lambda x: x["mask_cov_equiv"], reverse=True)
    rows = []
    for a in ordered:
        did = a["dept_id"]
        b, c = r_p5[did], r_p62[did]
        rows.append(
            {
                "Unidad territorial": a["department"],
                "País / Jurisdicción": meta[did].get("country", "Colombia"),
                "Macrorregión": a["macroregion"],
                "Área en W (km²)": round(float(a["area_km2"]), 1),
                "Cob. eq. P1": round(float(a["mask_cov_equiv"]), 2),
                "Cob. eq. P5": round(float(b["mask_cov_equiv"]), 2),
                "Cob. eq. P6.2": round(float(c["mask_cov_equiv"]), 2),
                "max_pp P1 (mm/h)": round(float(a["mean_max_pp"]), 2),
                "Interpretación": f"Recibe {int(a['mask_hits']):,} escudos P1 y {c['mask_cov_equiv']:.1f} de cobertura acumulada longeva P6.2.",
            }
        )
    return pd.DataFrame(rows)


def table_normalized_lifecycle_phases() -> pd.DataFrame:
    """Estadísticas globales por fase operativa del ciclo de vida normalizado p_{j,i} ∈ [0, 1]."""
    nlc = load_json("areal/normalized_lifecycle.json")
    notes = {
        "initial": "Máxima tasa media P_mean (2.58 mm/h) con escudos aún compactos.",
        "mature": "Máximo volumen (4.24e+08 m³/h) y P_max (15.88 mm/h); núcleo extensivo.",
        "final": "Decaimiento estratiforme con menor P_mean (1.84 mm/h) y P_max (8.96 mm/h).",
    }
    rows = []
    for ph in nlc["phase_summary"]:
        rows.append(
            {
                "Etapa operativa": ph["label"],
                "Pasos horarios": int(ph["n_steps"]),
                "Proporción (%)": round(float(ph["share_pct"]), 2),
                "A_Tb med. (km²)": round(float(ph["area_tb_km2"]["median"]), 1),
                "Vol_max med. (m³/h)": f"{ph['volumen_max_pp']['median']:.2e}",
                "P_max med. (mm/h)": round(float(ph["max_pp_mmh"]["median"]), 2),
                "P_mean med. (mm/h)": round(float(ph["mean_pp_mmh"]["median"]), 2),
                "Interpretación": notes[ph["phase"]],
            }
        )
    return pd.DataFrame(rows)


def table_normalized_lifecycle_macroregions() -> pd.DataFrame:
    """Progreso medio normalizado p̄ y recurrencia anual media por macrorregión (Soporte I vs. II)."""
    nlc = load_json("areal/normalized_lifecycle.json")
    rows = []
    for m in nlc["macroregion_summary"]:
        ratio = float(m["s2_ann_per_cell"]) / max(float(m["s1_ann_per_cell"]), 1e-6)
        pb = float(m["s2_p_bar"])
        role = "predominio maduro/final sobre mar abierto." if pb > 0.52 else "tránsito temprano e iniciación continental/andina."
        rows.append(
            {
                "Macrorregión": m["macroregion"],
                "Celdas (n)": int(m["n_cells"]),
                "Rec. anual S-II (año⁻¹)": round(float(m["s2_ann_per_cell"]), 2),
                "p̄ Soporte II": round(pb, 4),
                "Rec. anual S-I (año⁻¹)": round(float(m["s1_ann_per_cell"]), 2),
                "p̄ Soporte I": round(float(m["s1_p_bar"]), 4),
                "Interpretación": f"S-II supera en {ratio:.0f}× a S-I; {role}",
            }
        )
    return pd.DataFrame(rows)


def fig_choropleth_vars_and_breaks(pid: str = "P5") -> None:
    """Contraste de variables (intensiva vs extensiva vs lluvia) + histograma KDE con cortes Fisher-Jenks."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    vdict = ae["patterns"][pid]["choropleth"]["supports"]["grid"]["variables"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    for ax, vkey, cmap, lbl, tt in [
        (axes[0, 0], "mask_cov_equiv", "YlGnBu", "Cob. eq. C_i (P5)", "(a) Variable intensiva: cobertura equivalente CCS (P5)"),
        (axes[0, 1], "mask_area_km2", "YlOrRd", "Área acum. (×10⁵ km²)", "(b) Variable extensiva: área nubosa acumulada CCS (P5)"),
        (axes[1, 0], "mean_max_pp", "viridis", "max_pp medio (mm/h)", "(c) Severidad convectiva areal: media de max_pp (P5)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        arr = np.asarray(vdict[vkey]["values"], dtype=float)
        if vkey == "mask_area_km2":
            arr = arr / 1e5
        pc = PatchCollection(patches, cmap=cmap, edgecolor="#ffffff", linewidth=0.10, zorder=3)
        pc.set_array(arr)
        ax.add_collection(pc)
        fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label(lbl)
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax = axes[1, 1]
    cov_v = np.asarray(vdict["mask_cov_equiv"]["values"], dtype=float)
    fj = vdict["mask_cov_equiv"]["schemes"]["FisherJenks"]
    ax.hist(cov_v, bins=26, density=True, color="#93c5fd", edgecolor="#1e3a8a", alpha=0.65, label="Distribución empírica C_i")
    kc = vdict["mask_cov_equiv"]["kde_curve"]
    ax.plot([p["x"] for p in kc], [p["density"] for p in kc], color="#0f172a", lw=1.8, label="Curva KDE")
    for j, b in enumerate(fj["bins"][:-1]):
        ax.axvline(b, color="#dc2626", ls="--", lw=1.25, label="Cortes Fisher–Jenks (k=5)" if j == 0 else None)
    ax.set_xlabel("Cobertura equivalente acumulada CCS (P5)"); ax.set_ylabel("Densidad")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title(f"(d) Clasificación óptima Fisher–Jenks (GADF = {fj['gadf']:.4f})")
    _show(fig)


def fig_normalized_lifecycle() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    nlc = load_json("areal/normalized_lifecycle.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.8, 8.6))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=1.0)
    pbar = np.array([float(c["s2_p_bar"]) for c in nlc["grid_cells"]], dtype=float)
    pc = PatchCollection(_grid_patches(ae), cmap="RdYlBu_r", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(pbar); pc.set_clim(0.43, 0.62)
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.84, pad=0.02).set_label("Progreso medio normalizado p̄ (Soporte II)")
    sp = nlc["spatial_pbar_s2"]
    _add_scale_bar(ax)
    ax.set_title(f"(a) Progreso medio normalizado p̄ (med. {sp['median']:.3f}; I = {sp['moran_i']:.4f})")

    ax = axes[0, 1]
    mrs = nlc["macroregion_summary"]
    mlbls = [m["macroregion"].replace("Pacífico–Chocó", "Pacífico–\nChocó").replace("Caribe–Bajo Magdalena", "Caribe–\nMagd.").replace("Andes Occidentales", "Andes\nOccid.").replace("Andes Orientales", "Andes\nOrient.").replace("Sector Marítimo", "Sector\nMarítimo") for m in mrs]
    mx, w = np.arange(len(mrs)), 0.25
    ax.bar(mx - w, [m["s2_ann_initial_per_cell"] for m in mrs], w, color="#3b82f6", label="Inicial (0 ≤ p < 1/3)")
    ax.bar(mx, [m["s2_ann_mature_per_cell"] for m in mrs], w, color="#0f766e", label="Madura (1/3 ≤ p < 2/3; P6.1)")
    ax.bar(mx + w, [m["s2_ann_final_per_cell"] for m in mrs], w, color="#d97706", label="Final (2/3 ≤ p ≤ 1)")
    ax.set_xticks(mx); ax.set_xticklabels(mlbls, fontsize=7.5); ax.set_ylabel("Recurrencia anual media por celda (año⁻¹)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(b) Recurrencia anual media por fase y macrorregión (Soporte II)")

    ax = axes[1, 0]
    phs = {p["phase"]: p for p in nlc["phase_summary"]}
    p_ord, px = ["initial", "mature", "final"], np.arange(3)
    for lbl, vals, col, fmt in [
        ("Área CCS A_Tb (extensiva)", [phs[k]["area_tb_km2"]["median"] for k in p_ord], "#1d4ed8", "o-"),
        ("Volumen máx. (extensiva)", [phs[k]["volumen_max_pp"]["median"] for k in p_ord], "#0f766e", "s-"),
        ("Intensidad máx. P_max (intensiva)", [phs[k]["max_pp_mmh"]["median"] for k in p_ord], "#dc2626", "^--"),
        ("Intensidad media P_mean (intensiva)", [phs[k]["mean_pp_mmh"]["median"] for k in p_ord], "#d97706", "d--"),
    ]:
        base = vals[0] if vals[0] > 0 else 1.0
        ax.plot(px, [v / base for v in vals], fmt, color=col, lw=2.0, markersize=6, label=lbl)
    ax.axhline(1.0, color="#64748b", ls=":", lw=1.0)
    ax.set_xticks(px); ax.set_xticklabels(["Inicial\n(0 ≤ p < 1/3)", "Madura (P6.1)\n(1/3 ≤ p < 2/3)", "Final\n(2/3 ≤ p ≤ 1)"])
    ax.set_ylabel("Razón relativa respecto a la fase inicial (Inicial = 1.0)")
    ax.set_ylim(0.55, 2.85); ax.grid(alpha=0.25, ls=":")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(c) Desacoplamiento extensivo vs. intensivo en el ciclo normalizado")

    ax = axes[1, 1]
    ax.bar(mx - 0.18, [m["s1_p_bar"] for m in mrs], 0.36, color="#64748b", label="Soporte I · Centroide geométrico")
    ax.bar(mx + 0.18, [m["s2_p_bar"] for m in mrs], 0.36, color="#1d4ed8", label="Soporte II · Envolvente convexa CCS")
    ax.axhline(0.50, color="#dc2626", ls="--", lw=1.1, label="Centro simétrico del ciclo (p̄ = 0.50)")
    for xi, m in enumerate(mrs):
        ax.text(xi - 0.18, m["s1_p_bar"] + 0.008, f"{m['s1_p_bar']:.3f}", ha="center", va="bottom", fontsize=6.2, color="#334155")
        ax.text(xi + 0.18, m["s2_p_bar"] + 0.008, f"{m['s2_p_bar']:.3f}", ha="center", va="bottom", fontsize=6.2, color="#1e3a8a", fontweight="bold")
    ax.set_xticks(mx); ax.set_xticklabels(mlbls, fontsize=7.5); ax.set_ylabel("Progreso medio normalizado p̄")
    ax.set_ylim(0.40, 0.65); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.7); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(d) Progreso medio macrorregional: Soporte I vs. Soporte II")
    _show(fig)


def fig_departments_coverage() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    r_p5 = {r["dept_id"]: r for r in ae["patterns"]["P5"]["choropleth"]["mask_stats"]["dept_ranking"]}
    depts = ae["dept_polygons"]
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.0), gridspec_kw={"width_ratios": [1.05, 1.15]})

    ax = axes[0]
    _draw_basemap(ax, bm, depts, lw_w=1.0)
    patches, vals = [], []
    for d in depts:
        did = d["dept_id"]
        v = float(r_p5[did]["mask_cov_equiv"]) if did in r_p5 else 0.0
        for ring in d["rings"]:
            patches.append(Polygon(ring, closed=True))
            vals.append(v)
    pc = PatchCollection(patches, cmap="YlGnBu", edgecolor="#334155", linewidth=0.42, zorder=3)
    pc.set_array(np.asarray(vals, dtype=float))
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.84, pad=0.02).set_label("Cobertura equivalente CCS (P5)")
    _add_scale_bar(ax)
    ax.set_title("(a) Partición irregular GADM 4.1 (N_dep = 24, P5)")

    ax2 = axes[1]
    top10 = sorted(r_p5.values(), key=lambda x: x["mask_cov_equiv"], reverse=True)[:10][::-1]
    names = [r["department"] for r in top10]
    covs = [r["mask_cov_equiv"] for r in top10]
    mpps = [r["mean_max_pp"] for r in top10]
    yp = np.arange(len(names))
    ax2.barh(yp, covs, color="#0f766e", alpha=0.85, height=0.66)
    for yi, cv, mp in zip(yp, covs, mpps):
        ax2.text(cv + 35, yi, f"{cv:,.1f} ({mp:.1f} mm/h)", va="center", fontsize=6.9, color="#0f172a")
    ax2.set_yticks(yp); ax2.set_yticklabels(names, fontsize=7.8)
    ax2.set_xlabel("Cobertura equivalente acumulada CCS C_u (P5)")
    ax2.set_xlim(0, max(covs) * 1.35); ax2.grid(axis="x", alpha=0.25, ls=":")
    ax2.set_title("(b) Diez principales macrounidades por intersección CCS (P5)")
    _show(fig)


# ==============================================================================
# CAP. 3.4 & 3.5 — PESOS W, GISA, JOIN COUNTS, LISA Y MAUP DEPARTAMENTAL
# ==============================================================================

def table_weights_sensitivity() -> pd.DataFrame:
    """Sensibilidad de la I de Moran global ante seis especificaciones de pesos espaciales W."""
    ae = load_json("areal/areal_exploratory.json")["patterns"]
    rows = []
    for p in PATTERNS:
        sc = ae[p]["weights_gisa"]["supports"]["grid"]["schemes"]
        q_i, d_i = float(sc["queen"]["moran"]["I"]), float(sc["dist"]["moran"]["I"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "Queen": round(q_i, 4),
                "Rook": round(float(sc["rook"]["moran"]["I"]), 4),
                "k-NN (k=4)": round(float(sc["knn4"]["moran"]["I"]), 4),
                "k-NN (k=8)": round(float(sc["knn8"]["moran"]["I"]), 4),
                "Distancia ≤150 km": round(d_i, 4),
                "Kernel triangular": round(float(sc["kernel"]["moran"]["I"]), 4),
                "Interpretación": f"Alta invariancia topológica; el radio amplio ≤150 km atenúa I de {q_i:.3f} a {d_i:.3f}.",
            }
        )
    return pd.DataFrame(rows)


def table_weights_grid_vs_dept(pid: str = "P1") -> pd.DataFrame:
    """Contraste de los 6 esquemas W entre malla regular (775) y departamentos (24) con Join Counts."""
    wg = load_json("areal/areal_exploratory.json")["patterns"][pid]["weights_gisa"]["supports"]
    rows = []
    for sup_key, sup_lbl in [("grid", "Malla (N=775)"), ("departments", "Deptos (N=24)")]:
        scs = wg[sup_key]["schemes"]
        for sk in ["queen", "rook", "knn4", "knn8", "dist", "kernel"]:
            d = scs[sk]
            sm, mr, jc = d["summary"], d["moran"], d["join_counts"]
            rows.append(
                {
                    "Soporte": sup_lbl,
                    "Esquema W": d["label"].split(" (")[0],
                    "Vec. med.": round(float(sm["mean_neighbors"]), 2),
                    "% no ceros": round(float(sm["pct_nonzero"]), 1),
                    "I de Moran": round(float(mr["I"]), 4),
                    "z_sim": round(float(mr["z_sim"]), 2),
                    "Join BB (p)": f"{int(jc['bb'])} ({jc['p_sim_bb']:.3f})",
                    "Interpretación": f"Exceso significativo de uniones Alto–Alto (BB={int(jc['bb'])} vs E[BB]={jc['mean_bb']:.1f}).",
                }
            )
    return pd.DataFrame(rows)


def table_areal_moran_lisa() -> pd.DataFrame:
    """Autocorrelación global Queen y clústeres locales LISA (bruto vs. FDR) sobre cobertura CCS."""
    ae = load_json("areal/areal_exploratory.json")["patterns"]
    rows = []
    for p in PATTERNS:
        q = ae[p]["weights_gisa"]["supports"]["grid"]["schemes"]["queen"]["moran"]
        lisa = ae[p]["lisa"]["supports"]["grid"]["by_weight"]["queen"]
        hh_f = int(lisa["counts_fdr"].get("HH", 0))
        ll_f = int(lisa["counts_fdr"].get("LL", 0))
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "I de Moran (Queen)": round(float(q["I"]), 4),
                "p_perm": round(float(q["p_sim"]), 3),
                "HH bruto": int(lisa["counts_raw"].get("HH", 0)),
                "LL bruto": int(lisa["counts_raw"].get("LL", 0)),
                "HH (FDR)": hh_f,
                "LL (FDR)": ll_f,
                "HL / LH (FDR)": f"{lisa['counts_fdr'].get('HL', 0)} / {lisa['counts_fdr'].get('LH', 0)}",
                "Interpretación": f"Frente continuo de {hh_f} focos HH y {ll_f} sumideros LL sin atípicos locales tras FDR.",
            }
        )
    return pd.DataFrame(rows)


def table_lisa_maup_and_departments(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sensibilidad LISA por banda métrica y colapso MAUP malla vs. departamentos (FDR/Bonferroni)."""
    lisa = load_json("areal/areal_exploratory.json")["patterns"][pid]["lisa"]
    ds_rows = [
        {
            "Banda métrica": f"≤ {int(r['band_km'])} km",
            "Vec. medio": round(float(r["mean_neighbors"]), 1),
            "Moran I": round(float(r["moran_i"]), 4),
            "HH (FDR)": int(r["hh_fdr"]),
            "LL (FDR)": int(r["ll_fdr"]),
            "Atípicos HL/LH (bruto)": f"{int(r['hl_raw'])} / {int(r['lh_raw'])}",
            "Interpretación": (
                "Escala local nítida sin atípicos artificiales."
                if int(r["band_km"]) <= 50
                else "El radio amplio diluye Moran I e induce atípicos de transición en borde."
            ),
        }
        for r in lisa["distance_sensitivity"]
    ]
    dept_rows = [
        {
            "Unidad (GADM 4.1)": r["department"],
            "Macrorregión": r["macroregion"],
            "Celdas": int(r["n_cells"]),
            "HH bruto": int(r["hh"]),
            "HH (FDR)": int(r["hh_fdr"]),
            "LL bruto": int(r["ll"]),
            "I_i medio": round(float(r["mean_local_i"]), 3),
            "Interpretación": (
                f"Núcleo caliente consolidado ({int(r['hh_fdr'])}/{int(r['n_cells'])} celdas HH tras FDR)."
                if int(r["hh_fdr"]) > 0
                else ("Zona estable de baja actividad convectiva." if int(r["ll"]) > 0 else "Transición espacial sin núcleos HH significativos.")
            ),
        }
        for r in lisa["dept_lisa_summary"][:12]
    ]
    return pd.DataFrame(ds_rows), pd.DataFrame(dept_rows)


def fig_weights_graph_lag_joincounts(pid: str = "P1") -> None:
    """Grafo Queen sobre W, superficie de rezago espacial Wy, mapa Join Counts y cardinalidad k."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    wg = ae["patterns"][pid]["weights_gisa"]["supports"]["grid"]
    q_d = wg["schemes"]["queen"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    edges = ae["weights_edges"]["grid"]["queen"]
    for x1, y1, x2, y2 in edges[::3]:
        ax.plot([x1, x2], [y1, y2], color="#64748b", lw=0.45, alpha=0.55, zorder=3)
    # highlight focal Quibdo c_6_9
    foc = next(i for i in ae["focal_neighbors"]["grid"]["items"] if i["id"] == "c_6_9")
    nbr_set = set(foc["neighbors"]["queen"])
    ax.add_collection(PatchCollection([Polygon(gc["rings"][0], closed=True) for gc in ae["grid_cells"] if gc["cell_id"] in nbr_set],
                                      facecolor="#93c5fd", edgecolor="#1d4ed8", lw=0.8, alpha=0.75, zorder=4))
    ax.add_collection(PatchCollection([Polygon(gc["rings"][0], closed=True) for gc in ae["grid_cells"] if gc["cell_id"] == foc["id"]],
                                      facecolor="#dc2626", edgecolor="#7f1d1d", lw=1.0, alpha=0.9, zorder=5))
    _add_scale_bar(ax)
    ax.set_title("(a) Grafo Queen (malla N=775) y vecindario focal en Chocó")

    ax = axes[0, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    pc = PatchCollection(patches, cmap="YlGnBu", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(np.asarray(q_d["wy_cov"], dtype=float))
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Rezago espacial Wy (cobertura)")
    _add_scale_bar(ax)
    ax.set_title(f"(b) Superficie de rezago espacial Wy (P1)")

    ax = axes[1, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    yb = np.asarray(wg["y_bin_median"], dtype=int)
    for val, col, lbl in [(1, "#0f766e", "Negro (sobre mediana)"), (0, "#cbd5e1", "Blanco (bajo mediana)")]:
        sub = [patches[i] for i in range(len(patches)) if yb[i] == val]
        ax.add_collection(PatchCollection(sub, facecolor=col, edgecolor="#ffffff", lw=0.10, zorder=3))
        ax.scatter([], [], marker="s", s=40, color=col, label=lbl)
    jc = q_d["join_counts"]
    _add_scale_bar(ax)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title(f"(c) Join Counts binario (BB={int(jc['bb'])} vs E[BB]={jc['mean_bb']:.0f}; p={jc['p_sim_bb']:.3f})")

    ax = axes[1, 1]
    ch = q_d["cardinality_hist"]
    ax.bar([str(int(r["k"])) for r in ch], [int(r["count"]) for r in ch], color="#1d4ed8", alpha=0.85)
    ax.set_xlabel("Grado de conectividad k (vecinos Queen)"); ax.set_ylabel("Número de celdas (de 775)")
    ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title(f"(d) Cardinalidad de vecinos (media k̄ = {q_d['summary']['mean_neighbors']:.2f})")
    _show(fig)


def fig_choropleth_moran_lisa() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    p5 = ae["patterns"]["P5"]
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.7), gridspec_kw={"width_ratios": [1.08, 1.0, 1.08], "wspace": 0.30})
    patches = _grid_patches(ae)

    ax = axes[0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    vals = np.array(p5["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]["values"], dtype=float)
    pc = PatchCollection(patches, cmap="YlGnBu", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(vals); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.78, pad=0.02).set_label("Cobertura equivalente CCS")
    _add_scale_bar(ax)
    ax.set_title("(a) Coropleta CCS en P5 (GADF Fisher = 0.802)")

    ax2 = axes[1]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación (I₀=0.933)"), ("P3", "#0f766e", "P3 Ocupación (I₀=0.968)"), ("P5", "#d97706", "P5 Máx. área (I₀=0.959)"), ("P6_2", "#7c3aed", "P6.2 Larga dur. (I₀=0.975)")]:
        cg = ae["patterns"][pid]["weights_gisa"]["correlogram"]
        ax2.plot([r["lag_km"] for r in cg], [r["moran_i"] for r in cg], marker="o", markersize=3.5, lw=1.8, color=col, label=nm)
    ax2.axhline(0.0, color="#0f172a", ls="--", lw=1.0)
    ax2.set_xlabel("Banda de distancia entre centroides de celda (km)"); ax2.set_ylabel("Autocorrelación I de Moran")
    ax2.set_ylim(-0.75, 1.05); ax2.grid(alpha=0.25, ls=":"); ax2.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.5)
    ax2.set_title("(b) Correlograma espacial de cobertura CCS")

    ax3 = axes[2]
    _draw_basemap(ax3, bm, ae["dept_polygons"], lw_w=0.95)
    lisa = p5["lisa"]["supports"]["grid"]["by_weight"]["queen"]
    cat_fdr = lisa["cat_fdr"]
    cmap_l = {"HH": "#dc2626", "LL": "#2563eb", "HL": "#f59e0b", "LH": "#06b6d4", "NS": "#e2e8f0"}
    lbl_l = {"HH": f"HH ({lisa['counts_fdr'].get('HH', 0)})", "LL": f"LL ({lisa['counts_fdr'].get('LL', 0)})", "NS": f"No sig. ({lisa['counts_fdr'].get('NS', 0)}) · HL/LH: 0"}
    for cat in ["NS", "LL", "HH"]:
        sub = [patches[i] for i, c in enumerate(cat_fdr) if c == cat]
        if sub:
            ax3.add_collection(PatchCollection(sub, facecolor=cmap_l[cat], edgecolor="#ffffff", linewidth=0.10, zorder=3))
        ax3.scatter([], [], marker="s", s=38, color=cmap_l[cat], label=lbl_l[cat])
    _add_scale_bar(ax3)
    ax3.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
    ax3.set_title("(c) Mapa LISA (Queen, FDR Benjamini–Hochberg, P5)")
    _show(fig)


def fig_weights_and_mc_moran() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    for pid, col, ls, nm in [("P1", "#1d4ed8", "-", "P1 Iniciación (Fisher 0.749)"), ("P5", "#0f766e", "-", "P5 Máx. área (Fisher 0.802)")]:
        rk = ae["patterns"][pid]["choropleth"]["supports"]["grid"]["variables"]["mask_cov_equiv"]["schemes"]
        top_k = ["FisherJenks", "NaturalBreaks", "JenksCaspall", "Quantiles", "StdMean", "BoxPlot", "EqualInterval"]
        gvals = [rk[k]["gadf"] for k in top_k]
        ax.plot(np.arange(len(top_k)), gvals, "o" + ls, color=col, lw=1.9, markersize=5, label=nm)
    ax.set_xticks(np.arange(7)); ax.set_xticklabels(["Fisher–\nJenks", "Natural\nBreaks", "Jenks–\nCaspall", "Cuantiles", "Desv.\nEstándar", "BoxPlot", "Interv.\nIguales"], fontsize=7.2)
    ax.set_ylabel("Ajuste GADF (5 clases)"); ax.set_ylim(0.55, 0.85); ax.grid(alpha=0.25, ls=":")
    ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(a) Calidad coroplética GADF por clasificador")

    ax = axes[0, 1]
    w24 = np.asarray(ae["dept_w_matrices"]["queen"], dtype=float)
    im = ax.imshow(w24, cmap="Blues", aspect="auto")
    ax.set_xlabel("Unidad destino j (de 24)"); ax.set_ylabel("Unidad origen i (de 24)")
    fig.colorbar(im, ax=ax, shrink=0.88).set_label("Peso estandarizado w_ij")
    ax.set_title("(b) Matriz Queen estandarizada W (N_dep = 24)")

    ax = axes[1, 0]
    p1_m = ae["patterns"]["P1"]["weights_gisa"]["supports"]["grid"]["schemes"]["queen"]["moran"]
    p62_m = ae["patterns"]["P6_2"]["weights_gisa"]["supports"]["grid"]["schemes"]["queen"]["moran"]
    ph = p1_m["perm_hist"]
    ax.bar([(b["x0"] + b["x1"]) / 2 for b in ph], [b["count"] for b in ph], width=0.018, color="#94a3b8", edgecolor="#475569", label="Nula Monte Carlo (999 perm.)")
    ax.axvline(p1_m["I"], color="#1d4ed8", lw=2.1, label=f"P1 obs. (I = {p1_m['I']:.4f})")
    ax.axvline(p62_m["I"], color="#7c3aed", lw=2.1, ls="--", label=f"P6.2 obs. (I = {p62_m['I']:.4f})")
    ax.set_xlabel("Estadístico I de Moran"); ax.set_ylabel("Frecuencia (réplicas)"); ax.set_xlim(-0.18, 1.08)
    ax.legend(loc="upper center", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(c) Prueba de permutaciones para Moran global (p = 0.001)")

    ax = axes[1, 1]
    ds_p1 = ae["patterns"]["P1"]["lisa"]["distance_sensitivity"]
    ds_p5 = ae["patterns"]["P5"]["lisa"]["distance_sensitivity"]
    bx = np.arange(len(ds_p1))
    ax.plot(bx, [r["hh_fdr"] for r in ds_p1], "o-", color="#dc2626", lw=1.9, label="HH (FDR) · P1")
    ax.plot(bx, [r["hh_fdr"] for r in ds_p5], "s--", color="#b45309", lw=1.9, label="HH (FDR) · P5")
    ax.plot(bx, [r["ll_fdr"] for r in ds_p1], "o-", color="#2563eb", lw=1.8, label="LL (FDR) · P1")
    ax.plot(bx, [r["ll_fdr"] for r in ds_p5], "s--", color="#0f766e", lw=1.8, label="LL (FDR) · P5")
    ax.set_xticks(bx); ax.set_xticklabels([f"≤{int(r['band_km'])} km" for r in ds_p1])
    ax.set_xlabel("Banda métrica W"); ax.set_ylabel("Celdas significativas (FDR)")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.6, ncol=2); ax.grid(alpha=0.25, ls=":")
    ax.set_title("(d) Estabilidad LISA por banda de distancia")
    _show(fig)


def fig_lisa_classic_2x2_and_maup(pid: str = "P1") -> None:
    """Panel clásico 2×2 LISA en malla (P1) + colapso departamental bajo FDR y Moran scatter."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    p1 = ae["patterns"][pid]
    lisa_g = p1["lisa"]["supports"]["grid"]["by_weight"]["queen"]
    lisa_d = p1["lisa"]["supports"]["departments"]["by_weight"]["queen"]
    ms = p1["weights_gisa"]["supports"]["grid"]["schemes"]["queen"]["moran_scatter"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    loc_i = np.asarray(lisa_g["local_i"], dtype=float)
    pc = PatchCollection(patches, cmap="RdBu_r", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    vlim = max(abs(np.percentile(loc_i, 3)), abs(np.percentile(loc_i, 97)))
    pc.set_array(loc_i); pc.set_clim(-vlim, vlim); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Estadístico local I_i")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Magnitud LISA continua I_i ({SHORT_1L[P_IDX[pid]]}, malla)")

    ax = axes[0, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    cat_fdr = lisa_g["cat_fdr"]
    cmap_l = {"HH": "#dc2626", "LL": "#2563eb", "NS": "#e2e8f0"}
    for cat in ["NS", "LL", "HH"]:
        sub = [patches[i] for i, c in enumerate(cat_fdr) if c == cat]
        if sub:
            ax.add_collection(PatchCollection(sub, facecolor=cmap_l[cat], edgecolor="#ffffff", lw=0.10, zorder=3))
        ax.scatter([], [], marker="s", s=38, color=cmap_l[cat], label=f"{cat} ({lisa_g['counts_fdr'].get(cat, 0)})")
    _add_scale_bar(ax)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(b) Clústeres LISA significativos en malla 20×20 km (FDR)")

    ax = axes[1, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    depts = ae["dept_polygons"]
    cat_dfdr = lisa_d["cat_fdr"]
    for i, d in enumerate(depts):
        col = "#dc2626" if cat_dfdr[i] == "HH" else ("#2563eb" if cat_dfdr[i] == "LL" else "#e2e8f0")
        for ring in d["rings"]:
            arr = np.asarray(ring)
            ax.fill(arr[:, 0], arr[:, 1], facecolor=col, edgecolor="#475569", lw=0.5, zorder=3)
    _add_scale_bar(ax)
    ax.set_title(f"(c) Efecto MAUP departamental (FDR: {lisa_d['counts_fdr']['HH']} HH / {lisa_d['counts_fdr']['LL']} LL de 24)")

    ax = axes[1, 1]
    z, wz = np.asarray(ms["z"], dtype=float), np.asarray(ms["wz"], dtype=float)
    qcol = [cmap_l.get(c, "#94a3b8") for c in cat_fdr]
    ax.scatter(z, wz, s=11, c=qcol, alpha=0.65)
    ax.axhline(0, color="#0f172a", ls=":", lw=1.0); ax.axvline(0, color="#0f172a", ls=":", lw=1.0)
    zr = np.linspace(z.min(), z.max(), 50)
    ax.plot(zr, float(ms["slope"]) * zr, color="#0f172a", lw=1.8, label=f"Pendiente Moran I = {ms['slope']:.4f}")
    ax.set_xlabel("Cobertura estandarizada z_i"); ax.set_ylabel("Rezago espacial Wz_i")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(d) Diagrama de dispersión de Moran (malla N=775)")
    _show(fig)


# ==============================================================================
# CAP. 3.6 & 3.7 — HETEROGENEIDAD (OLS, LM/WHITE, CHOW, MULTINIVEL, GWR/MGWR)
#                   INCLUYENDO CONTRASTE COMBINADO log_cov vs. mean_max_pp
# ==============================================================================

def table_areal_heterogeneity() -> pd.DataFrame:
    """Diagnósticos OLS, Anselin LM/RLM, Chow, ICC multinivel y GWR/MGWR sobre log_cov."""
    ah = load_json("areal/areal_heterogeneity.json")["patterns"]
    rows = []
    for p in PATTERNS:
        lc = ah[p]["responses"]["log_cov"]
        ols, reg = lc["cap14_ols"], lc["cap15_regimes_multilevel"]
        gwr_cmp = {r["model"]: r for r in lc["cap16_gwr_mgwr"]["comparison"]}
        gwr_r = next(v for k, v in gwr_cmp.items() if k.startswith("GWR"))
        mgwr_r = next(v for k, v in gwr_cmp.items() if k.startswith("MGWR"))
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "OLS R²": round(float(ols["fit"]["r2"]), 4),
                "I_OLS": round(float(ols["diagnostics"]["moran_resid"]["I"]), 4),
                "Ruta Anselin": ols["diagnostics"]["decision"]["branch"],
                "Chow F": round(float(reg["chow"]["global_stat"]), 2),
                "ICC₀": round(float(reg["multilevel"]["icc_null"]), 4),
                "ICC_cond": round(float(reg["multilevel"]["icc_cond"]), 4),
                "GWR k": str(gwr_r["bw"]).replace("k = ", ""),
                "GWR R²_adj": round(float(gwr_r["r2_adj"]), 4),
                "I_GWR": round(float(gwr_r["moran_resid_i"]), 4),
                "MGWR R²_adj": round(float(mgwr_r["r2_adj"]), 4),
                "Interpretación": f"GWR eleva R² de {ols['fit']['r2']:.2f} a {gwr_r['r2_adj']:.3f} y abate I_resid hasta {gwr_r['moran_resid_i']:.3f}.",
            }
        )
    return pd.DataFrame(rows)


def table_areal_dual_response_contrast() -> pd.DataFrame:
    """Contraste entre respuestas areales: cobertura (log_cov) vs. severidad (mean_max_pp)."""
    ah = load_json("areal/areal_heterogeneity.json")["patterns"]
    ad = load_json("areal/areal_dependence.json")["patterns"]
    rows = []
    for p in PATTERNS:
        lc_h, mp_h = ah[p]["responses"]["log_cov"], ah[p]["responses"]["mean_max_pp"]
        lc_d, mp_d = ad[p]["responses"]["log_cov"], ad[p]["responses"]["mean_max_pp"]
        g_lc = next(r for r in lc_h["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))
        g_mp = next(r for r in mp_h["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))
        sdm_lc, sdm_mp = lc_d["cap17_sar"]["models"]["SDM"], mp_d["cap17_sar"]["models"]["SDM"]
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "OLS R² (cov)": round(float(lc_h["cap14_ols"]["fit"]["r2"]), 4),
                "OLS R² (pp)": round(float(mp_h["cap14_ols"]["fit"]["r2"]), 4),
                "GWR R² (cov)": round(float(g_lc["r2_adj"]), 4),
                "GWR R² (pp)": round(float(g_mp["r2_adj"]), 4),
                "I_SDM (cov)": round(float(sdm_lc["moran_resid_i"]), 4),
                "I_SDM (pp)": round(float(sdm_mp["moran_resid_i"]), 4),
                "Interpretación": f"En mean_max_pp, SDM limpia aún más la autocorrelación residual (I={sdm_mp['moran_resid_i']:.3f} vs {sdm_lc['moran_resid_i']:.3f}).",
            }
        )
    return pd.DataFrame(rows)


def table_ols_diagnostics_and_regimes(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Diagnósticos OLS/LM/White (10 pruebas), escalera multinivel (6) y 5 regímenes macrorregionales."""
    lc = load_json("areal/areal_heterogeneity.json")["patterns"][pid]["responses"]["log_cov"]
    diag = lc["cap14_ols"]["diagnostics"]
    d_rows = []
    for nm, obj in [
        ("Normalidad Jarque–Bera", diag["jarque_bera"]),
        ("Heterocedasticidad Breusch–Pagan", diag["breusch_pagan"]),
        ("Heterocedasticidad Koenker–Bassett", diag["koenker_bassett"]),
        ("Heterocedasticidad White", diag["white"]),
    ]:
        d_rows.append({"Prueba": nm, "Estadístico": round(float(obj["stat"]), 2), "p-valor": round(float(obj["p_val"]), 4), "Interpretación": "Rechaza homocedasticidad/normalidad bajo OLS clásico."})
    mr = diag["moran_resid"]
    d_rows.append({"Prueba": "Moran I residual", "Estadístico": round(float(mr["I"]), 4), "p-valor": round(float(mr["p_val"]), 4), "Interpretación": f"Dependencia espacial residual marcada (z = {mr['z']:.1f})."})
    for lm in diag["lm_tests"]:
        d_rows.append({"Prueba": lm["label"], "Estadístico": round(float(lm["stat"]), 2), "p-valor": round(float(lm["p_val"]), 4), "Interpretación": "Significativo; respalda ruta espacial autorregresiva." if lm["significant"] else "No significativo."})

    reg = lc["cap15_regimes_multilevel"]
    lad_rows = [
        {
            "Escalón": r["model"],
            "R² / ICC": round(float(r["r2_or_icc"]), 4),
            "AIC": round(float(r["aic"]), 1),
            "Log-Verosim.": round(float(r["logll"]), 1),
            "Moran resid.": round(float(r["moran_resid"]), 4),
            "Interpretación": "Reduce residuales espaciales al incorporar contexto regional y jerarquía." if r["moran_resid"] < 0.7 else "Alta autocorrelación residual no modelada.",
        }
        for r in reg["ladder"]
    ]
    mac_rows = [
        {
            "Macrorregión": r["macroregion"],
            "Celdas": int(r["n_cells"]),
            "Media Y": round(float(r["mean_y"]), 3),
            "R² interno": round(float(r["r2"]), 4),
            "β_costa": round(float(r["beta_dist_coast"]), 3),
            "β_duración": round(float(r["beta_duration"]), 3),
            "β_área": round(float(r["beta_area_tb"]), 3),
            "Interpretación": f"Pendiente costera {'positiva' if r['beta_dist_coast'] > 0 else 'negativa'} ({r['beta_dist_coast']:+.3f}), evidenciando no estacionariedad.",
        }
        for r in reg["chow"]["regimes"]
    ]
    return pd.DataFrame(d_rows), pd.DataFrame(lad_rows), pd.DataFrame(mac_rows)


def table_gwr_mgwr_details(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Distribución local GWR + escalas MGWR + comparación de 4 kernels."""
    gwr = load_json("areal/areal_heterogeneity.json")["patterns"][pid]["responses"]["log_cov"]["cap16_gwr_mgwr"]
    mg_map = {r["key"]: r for r in gwr["mgwr_summary"]}
    b_rows = []
    for g in gwr["gwr_summary"]:
        m = mg_map[g["key"]]
        b_rows.append(
            {
                "Covariable": g["label"],
                "β OLS": round(float(g["ols_beta"]), 4),
                "GWR [Mín, Med, Máx]": f"[{g['min']:.2f}, {g['median']:.2f}, {g['max']:.2f}]",
                "GWR %Sig / %Pos": f"{g['pct_sig']:.1f}% / {g['pct_pos']:.1f}%",
                "MGWR bw (ENP)": f"{m['bw_opt']:.0f} ({m['enp_j']:.1f})",
                "MGWR Med (RIC)": f"{m['median']:.3f} ({m['iqr']:.3f})",
                "Interpretación": f"Cambia de signo en el dominio ({g['pct_pos']:.1f}% positivo) bajo escala {m['scale_regime']}.",
            }
        )
    k_rows = [
        {
            "Kernel GWR": r["label"],
            "Ancho banda": f"{r['bw']:.1f} {r['bw_unit']}",
            "ENP": round(float(r["enp"]), 1),
            "AICc": round(float(r["aicc"]), 1),
            "R² aj.": round(float(r["r2_adj"]), 4),
            "I_resid": round(float(r["moran_resid_i"]), 4),
            "Interpretación": "Mejor compromiso AICc y ajuste local (k adaptativo bicuadrado)." if r["key"] == "adapt_bisq" else "Menos eficiente para densidad heterogénea de gradientes.",
        }
        for r in gwr["kernel_table"]
    ]
    return pd.DataFrame(b_rows), pd.DataFrame(k_rows)


def fig_ols_maps_and_diagnostics(pid: str = "P1") -> None:
    """OLS en Soporte II: residuales, LISA residual, histogramas Costero vs. Andino y boxplots."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    ols = load_json("areal/areal_heterogeneity.json")["patterns"][pid]["responses"]["log_cov"]["cap14_ols"]
    diag, cm = ols["diagnostics"], ols["cell_maps"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    res = np.asarray(cm["resid"], dtype=float)
    pc = PatchCollection(patches, cmap="RdBu_r", edgecolor="#ffffff", lw=0.10, zorder=3)
    vlim = max(abs(np.percentile(res, 3)), abs(np.percentile(res, 97)))
    pc.set_array(res); pc.set_clim(-vlim, vlim); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Residual OLS (Y − Ŷ)")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Residuales OLS sobre ln(cobertura) ({SHORT_1L[P_IDX[pid]]}; I = {diag['moran_resid']['I']:.4f})")

    ax = axes[0, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    rcat = diag["resid_lisa"]["cat_raw"]
    cmap_l = {"HH": "#dc2626", "LL": "#2563eb", "HL": "#f59e0b", "LH": "#06b6d4", "NS": "#e2e8f0"}
    for cat in ["NS", "LL", "HH"]:
        sub = [patches[i] for i, c in enumerate(rcat) if c == cat]
        if sub:
            ax.add_collection(PatchCollection(sub, facecolor=cmap_l[cat], edgecolor="#ffffff", lw=0.10, zorder=3))
        ax.scatter([], [], marker="s", s=38, color=cmap_l[cat], label=f"{cat} ({rcat.count(cat)})")
    _add_scale_bar(ax)
    ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
    ax.set_title("(b) Clústeres LISA en residuales OLS (estructura omitida)")

    ax = axes[1, 0]
    zh = diag["zone_histograms"]
    xs = [(r["x0"] + r["x1"]) / 2 for r in zh]
    ax.plot(xs, [r["coastal_density"] for r in zh], "o-", color="#1d4ed8", lw=1.9, label="Régimen Costero–Marítimo")
    ax.plot(xs, [r["andean_density"] for r in zh], "s--", color="#d97706", lw=1.9, label="Régimen Andino–Interior")
    ax.set_xlabel("ln(1 + cobertura CCS)"); ax.set_ylabel("Densidad relativa")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(c) Bimodalidad estructural entre vertientes")

    ax = axes[1, 1]
    bx = diag["resid_boxplots_by_macro"]
    pos = np.arange(len(bx))
    for i, b in enumerate(bx):
        ax.plot([i, i], [b["min"], b["max"]], color="#64748b", lw=1.2)
        ax.bar(i, b["q3"] - b["q1"], bottom=b["q1"], width=0.45, color="#93c5fd", edgecolor="#1e3a8a")
        ax.plot([i - 0.22, i + 0.22], [b["median"], b["median"]], color="#dc2626", lw=2.0)
    ax.axhline(0, color="#0f172a", ls="--", lw=1.0)
    ax.set_xticks(pos); ax.set_xticklabels([b["group"].replace("Pacífico–Chocó", "Pacífico").replace("Caribe–Bajo Magdalena", "Caribe").replace("Andes Occidentales", "Andes Occ.").replace("Andes Orientales", "Andes Ori.").replace("Sector Marítimo", "Marítimo") for b in bx], fontsize=7.1)
    ax.set_ylabel("Residual OLS (ln)"); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(d) Sesgo regional sistemático de residuales OLS")
    _show(fig)


def fig_heterogeneity_gwr_mgwr() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    ah = load_json("areal/areal_heterogeneity.json")["patterns"]
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    x = np.arange(len(PATTERNS))

    ols_r2 = [ah[p]["responses"]["log_cov"]["cap14_ols"]["fit"]["r2"] for p in PATTERNS]
    gwr_r2 = [next(r for r in ah[p]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))["r2_adj"] for p in PATTERNS]
    mgwr_r2 = [next(r for r in ah[p]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("MGWR"))["r2_adj"] for p in PATTERNS]

    ax = axes[0, 0]
    w = 0.26
    ax.bar(x - w, ols_r2, w, color="#94a3b8", label="OLS global (R²)")
    ax.bar(x, mgwr_r2, w, color="#0f766e", label="MGWR multiescala (R²_adj)")
    ax.bar(x + w, gwr_r2, w, color="#1d4ed8", label="GWR bicuadrado (R²_adj)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0.30, 1.05); ax.set_ylabel("Varianza explicada")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(a) Salto explicativo: OLS global vs. MGWR y GWR")

    ax = axes[0, 1]
    i_ols = [ah[p]["responses"]["log_cov"]["cap14_ols"]["diagnostics"]["moran_resid"]["I"] for p in PATTERNS]
    i_reg = [ah[p]["responses"]["log_cov"]["cap15_regimes_multilevel"]["reg_moran_resid"] for p in PATTERNS]
    i_mgwr = [next(r for r in ah[p]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("MGWR"))["moran_resid_i"] for p in PATTERNS]
    i_gwr = [next(r for r in ah[p]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))["moran_resid_i"] for p in PATTERNS]
    ax.plot(x, i_ols, "o-", color="#dc2626", lw=1.9, label="OLS global")
    ax.plot(x, i_reg, "s--", color="#d97706", lw=1.7, label="Regímenes Chow")
    ax.plot(x, i_mgwr, "^--", color="#0f766e", lw=1.8, label="MGWR multiescala")
    ax.plot(x, i_gwr, "d-", color="#1d4ed8", lw=1.9, label="GWR adaptativo")
    ax.axhline(0.0, color="#0f172a", ls=":", lw=1.0)
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 1.05); ax.set_ylabel("I de Moran en residuales")
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.6, ncol=2); ax.grid(alpha=0.25, ls=":")
    ax.set_title("(b) Abatimiento de autocorrelación residual en Soporte II")

    ax = axes[1, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    loc_r2 = np.asarray(ah["P5"]["responses"]["log_cov"]["cap16_gwr_mgwr"]["cell_maps"]["local_r2"], dtype=float)
    pc = PatchCollection(_grid_patches(ae), cmap="viridis", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(loc_r2); pc.set_clim(0.55, 1.0); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("R² local GWR (P5)")
    _add_scale_bar(ax)
    ax.set_title("(c) Ajuste local GWR adaptativo (P5; R²_adj = 0.989)")

    ax = axes[1, 1]
    vars_m = ah["P1"]["responses"]["log_cov"]["cap16_gwr_mgwr"]["mgwr_summary"]
    vx = np.arange(len(vars_m))
    for i, (pid, col, nm) in enumerate([("P1", "#1d4ed8", "P1 Iniciación"), ("P5", "#0f766e", "P5 Máx. área"), ("P6_2", "#7c3aed", "P6.2 Larga dur.")]):
        bws = [r["bw_opt"] for r in ah[pid]["responses"]["log_cov"]["cap16_gwr_mgwr"]["mgwr_summary"]]
        ax.bar(vx + (i - 1) * 0.25, bws, 0.25, color=col, label=nm)
    ax.set_xticks(vx); ax.set_xticklabels(["Intercepto\nβ₀(u,v)", "Dist. costa\n(std)", "Duración\n(std)", "Área CCS\n(std)"], fontsize=7.2)
    ax.set_ylabel("Ancho de banda óptimo MGWR (k vecinos)"); ax.set_ylim(0, 72)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.7); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(d) Escalas operativas locales en MGWR (k = 46–47)")
    _show(fig)


def fig_regimes_multilevel_gwr_diag() -> None:
    ah = load_json("areal/areal_heterogeneity.json")["patterns"]
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    lm_p1 = ah["P1"]["responses"]["log_cov"]["cap14_ols"]["diagnostics"]["lm_tests"]
    lm_p6 = ah["P6_2"]["responses"]["log_cov"]["cap14_ols"]["diagnostics"]["lm_tests"]
    lx = np.arange(len(lm_p1))
    ax.bar(lx - 0.18, [r["stat"] for r in lm_p1], 0.36, color="#1d4ed8", label="P1 Iniciación (BOTH_RLM)")
    ax.bar(lx + 0.18, [r["stat"] for r in lm_p6], 0.36, color="#7c3aed", label="P6.2 Larga dur. (RLM_ERR)")
    ax.set_yscale("log"); ax.set_xticks(lx); ax.set_xticklabels(["LM-Lag", "LM-Error", "RLM-Lag", "RLM-Error", "LM-SARMA"], fontsize=7.2)
    ax.set_ylabel("Estadístico χ² (escala log)"); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(a) Diagnósticos Lagrange de Anselin (Soporte II)")

    ax = axes[0, 1]
    simp = ah["P1"]["responses"]["log_cov"]["cap15_regimes_multilevel"]["simpson"]
    m_cols = {"Andes Occidentales": "#1d4ed8", "Andes Orientales": "#dc2626", "Caribe–Bajo Magdalena": "#d97706", "Pacífico–Chocó": "#0f766e", "Sector Marítimo": "#7c3aed"}
    for s in simp["samples"][::2]:
        ax.scatter(s["x"], s["y"], s=9, color=m_cols.get(s["group"], "#64748b"), alpha=0.45)
    for ln in simp["lines"]:
        grp = ln["group"]
        is_glob = grp.startswith("Global")
        col, ls, lw = ("#0f172a", "--", 2.2) if is_glob else (m_cols.get(grp, "#64748b"), "-", 1.6)
        x0, x1 = float(ln["x_min"]), float(ln["x_max"])
        y0 = float(ln["intercept"]) + float(ln["slope"]) * x0
        y1 = float(ln["intercept"]) + float(ln["slope"]) * x1
        ax.plot([x0, x1], [y0, y1], color=col, ls=ls, lw=lw, label=grp)
    ax.set_xlabel("Distancia a la costa (km)"); ax.set_ylabel("ln(1 + cobertura CCS)"); ax.grid(alpha=0.25, ls=":")
    ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=6.0, ncol=2)
    ax.set_title("(b) Paradoja de Simpson y regímenes de Chow (P1)")

    ax = axes[1, 0]
    ri = sorted(ah["P1"]["responses"]["log_cov"]["cap15_regimes_multilevel"]["multilevel"]["random_intercepts"], key=lambda r: r["random_intercept"])
    yp = np.arange(len(ri))
    vals = [r["random_intercept"] for r in ri]
    errs = [1.96 * r["se"] for r in ri]
    ax.errorbar(vals, yp, xerr=errs, fmt="o", markersize=4, color="#1d4ed8", ecolor="#64748b", capsize=2.5, lw=1.1)
    ax.axvline(0.0, color="#dc2626", ls="--", lw=1.1)
    ax.set_yticks(yp); ax.set_yticklabels([r["department"][:16] for r in ri], fontsize=6.2)
    ax.set_xlabel("Efecto aleatorio departamental u₀ⱼ ± 1.96 SE"); ax.grid(axis="x", alpha=0.25, ls=":")
    ax.set_title("(c) Efectos aleatorios multinivel GADM 4.1 (P1; ICC₀ = 0.699)")

    ax = axes[1, 1]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación (k*=36)"), ("P5", "#0f766e", "P5 Máx. área (k*=36)"), ("P6_2", "#7c3aed", "P6.2 Larga dur. (k*=36)")]:
        bw = ah[pid]["responses"]["log_cov"]["cap16_gwr_mgwr"]["bw_curve"]
        ax.plot([r["bw"] for r in bw], [r["aicc"] for r in bw], "o-", color=col, lw=1.8, markersize=4, label=nm)
    ax.set_xlabel("Ancho de banda adaptativo k (vecinos)"); ax.set_ylabel("Criterio AICc (menor es mejor)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(d) Calibración adaptativa Bisquare en GWR")
    _show(fig)


def fig_gwr_mgwr_local_betas(pid: str = "P5") -> None:
    """Mapas pareados de coeficientes locales β̂(u,v) en GWR vs. MGWR y contraste log_cov vs. mean_max_pp."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    ah_p = load_json("areal/areal_heterogeneity.json")["patterns"]
    cm_p5 = ah_p[pid]["responses"]["log_cov"]["cap16_gwr_mgwr"]["cell_maps"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))
    for ax, arr_vals, lbl, tt in [
        (axes[0, 0], cm_p5["gwr_betas"]["dist_coast_std"], "β_costa(u,v) GWR", f"(a) GWR pendiente local: distancia a la costa ({SHORT_1L[P_IDX[pid]]})"),
        (axes[0, 1], cm_p5["mgwr_betas"]["dist_coast_std"], "β_costa(u,v) MGWR", f"(b) MGWR pendiente local: distancia a la costa ({SHORT_1L[P_IDX[pid]]})"),
        (axes[1, 0], cm_p5["gwr_betas"]["log_area_tb_std"], "β_área(u,v) GWR", f"(c) GWR pendiente local: log área nubosa ({SHORT_1L[P_IDX[pid]]})"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        arr = np.asarray(arr_vals, dtype=float)
        vlim = max(abs(np.percentile(arr, 3)), abs(np.percentile(arr, 97)))
        pc = PatchCollection(patches, cmap="RdBu_r", edgecolor="#ffffff", lw=0.10, zorder=3)
        pc.set_array(arr); pc.set_clim(-vlim, vlim); ax.add_collection(pc)
        fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label(lbl)
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax = axes[1, 1]
    x = np.arange(len(PATTERNS))
    g_cov = [next(r for r in ah_p[p]["responses"]["log_cov"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))["moran_resid_i"] for p in PATTERNS]
    g_pp = [next(r for r in ah_p[p]["responses"]["mean_max_pp"]["cap16_gwr_mgwr"]["comparison"] if r["model"].startswith("GWR"))["moran_resid_i"] for p in PATTERNS]
    o_pp = [ah_p[p]["responses"]["mean_max_pp"]["cap14_ols"]["fit"]["r2"] for p in PATTERNS]
    o_cov = [ah_p[p]["responses"]["log_cov"]["cap14_ols"]["fit"]["r2"] for p in PATTERNS]
    ax.plot(x, o_cov, "o--", color="#64748b", lw=1.6, label="OLS R² (log_cov)")
    ax.plot(x, o_pp, "o-", color="#1d4ed8", lw=2.0, label="OLS R² (mean_max_pp)")
    ax.plot(x, g_cov, "s--", color="#d97706", lw=1.6, label="I_resid GWR (log_cov)")
    ax.plot(x, g_pp, "s-", color="#0f766e", lw=2.0, label="I_resid GWR (mean_max_pp)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L); ax.set_ylim(0, 1.05); ax.set_ylabel("Ajuste R² / Moran residual")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="center right", frameon=True, facecolor="white", fontsize=6.5)
    ax.set_title("(d) Contraste de respuesta: cobertura (log_cov) vs. severidad (mean_max_pp)")
    _show(fig)


# ==============================================================================
# CAP. 3.8 — DEPENDENCIA ESPACIAL (SAR/SDM/GNS), CHOQUES Y CAR/ICAR/LEROUX/BYM
# ==============================================================================

def table_sar_car() -> pd.DataFrame:
    """Comparación de modelos autorregresivos (SAR/SDM/GNS) y condicionales (CAR/ICAR/Leroux/BYM)."""
    ad = load_json("areal/areal_dependence.json")["patterns"]
    rows = []
    for p in PATTERNS:
        lc = ad[p]["responses"]["log_cov"]
        c17, c18 = lc["cap17_sar"]["models"], lc["cap18_car"]["models"]
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "AIC OLS": round(float(c17["OLS"]["aic"]), 2),
                "AIC SAR": round(float(c17["SAR"]["aic"]), 2),
                "ρ_SDM": round(float(c17["SDM"]["rho"]), 4),
                "AIC SDM": round(float(c17["SDM"]["aic"]), 2),
                "I_SDM": round(float(c17["SDM"]["moran_resid_i"]), 4),
                "AIC GNS": round(float(c17["GNS"]["aic"]), 2),
                "AIC CAR": round(float(c18["PROPER_CAR"]["aic"]), 2),
                "AIC ICAR": round(float(c18["ICAR"]["aic"]), 2),
                "λ_Leroux": round(float(c18["LEROUX"]["spatial_param"]), 4),
                "BYM (%)": round(float(c18["BYM"]["spatial_param"]) * 100.0, 1),
                "Interpretación": f"SDM abate I_resid a {c17['SDM']['moran_resid_i']:.3f}; BYM concentra 100% en varianza estructurada.",
            }
        )
    return pd.DataFrame(rows)


def table_sar_tournament_8(pid: str = "P1") -> pd.DataFrame:
    """Torneo completo de los ocho modelos de dependencia espacial (OLS a GNS)."""
    t = load_json("areal/areal_dependence.json")["patterns"][pid]["responses"]["log_cov"]["cap17_sar"]["tournament"]
    rows = []
    for r in t:
        rows.append(
            {
                "Modelo": r["label"],
                "ρ": round(float(r["rho"]), 4),
                "λ": round(float(r["lambda"]), 4),
                "AIC": round(float(r["aic"]), 2),
                "Pseudo-R²": round(float(r["r2"]), 4),
                "Moran resid.": round(float(r["moran_resid_i"]), 4),
                "Derrame": r["spillover_type"],
                "Interpretación": (
                    "Referencia identificada con derrames locales (WXθ) y globales (ρWy)."
                    if r["key"] == "SDM"
                    else ("Menor AIC global, pero colinealidad entre ρ y λ." if r["key"] == "GNS" else "Miembro de la jerarquía anidada GNS.")
                ),
            }
        )
    return pd.DataFrame(rows)


def table_sdm_impacts(pid: str = "P1") -> pd.DataFrame:
    """Descomposición de impactos directos, indirectos (derrame espacial) y totales de LeSage–Pace en SDM."""
    ad = load_json("areal/areal_dependence.json")["patterns"]
    imp = ad[pid]["responses"]["log_cov"]["cap17_sar"]["models"]["SDM"]["impacts"]
    rows = []
    for r in imp:
        d, ind = float(r["direct"]), float(r["indirect"])
        dom = "Domina el derrame espacial indirecto" if abs(ind) > abs(d) else "Domina el impacto directo local"
        rows.append(
            {
                "Covariable": r["label"],
                "Efecto directo": round(d, 4),
                "Efecto indirecto (derrame)": round(ind, 4),
                "Efecto total": round(float(r["total"]), 4),
                "Retroalimentación": round(float(r["feedback"]), 4),
                "Interpretación": f"{dom} ({abs(ind) / max(abs(d), 1e-6):.1f}× frente al efecto directo).",
            }
        )
    return pd.DataFrame(rows)


def table_car_and_synthesis(pid: str = "P1") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Torneo de 5 modelos condicionales (IID a BYM) y síntesis conceptual SAR vs SDM vs CAR (#/21/17)."""
    ad = load_json("areal/areal_dependence.json")["patterns"][pid]["responses"]["log_cov"]
    c18 = ad["cap18_car"]
    t_rows = [
        {
            "Modelo condicional": r["label"],
            "Parámetro espacial": r["param_desc"],
            "AIC": round(float(r["aic"]), 2),
            "R² ajuste": round(float(r["r2_fit"]), 4),
            "I_resid": round(float(r["moran_resid_i"]), 4),
            "Interpretación": (
                "Satura en componente espacial estructurado (100%)."
                if r["key"] in ("ICAR", "BYM", "LEROUX")
                else ("Referencia sin efecto espacial." if r["key"] == "IID" else "Suavizado propio estable.")
            ),
        }
        for r in c18["tournament"]
    ]
    c17_m = ad["cap17_sar"]["models"]
    c18_m = c18["models"]
    syn = pd.DataFrame(
        [
            ("SAR (ρWy)", "Autorregresiva simultánea en Y", "Global exponencial (I−ρW)⁻¹", "Matriz densa Σ (100% no-cero)", round(c17_m["SAR"]["aic"], 1), "Propaga choques en cascada sobre todo el país."),
            ("SDM (ρWy + WXθ)", "Simultánea en Y y rezagos WX", "Global + local flexible (LeSage–Pace)", "Matriz densa Σ (100% no-cero)", round(c17_m["SDM"]["aic"], 1), "Referencia econométrica para cuantificar derrames indirectos."),
            ("ICAR / BYM", "Condicional markoviana p(u_i|u_{-i})", "Suavizado local intrínseco + ruido IID", "Precisión dispersa Q = D − W (20.8%)", round(c18_m["ICAR"]["aic"], 1), "Aísla campo latente u_i y varianza estructurada (100%)."),
        ],
        columns=["Enfoque", "Naturaleza estadística", "Tipo de derrame / suavizado", "Estructura matricial", f"AIC ({SHORT_1L[P_IDX[pid]]})", "Interpretación"],
    )
    return pd.DataFrame(t_rows), syn


def fig_sar_car_impacts() -> None:
    ad = load_json("areal/areal_dependence.json")["patterns"]
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    m_ord = ["OLS", "SLX", "SAR", "SEM", "SDM", "SDEM", "SAC", "GNS"]
    mx = np.arange(len(m_ord))
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P3", "#0f766e", "P3 Ocupación"), ("P5", "#d97706", "P5 Máx. área"), ("P6_1", "#7c3aed", "P6.1 Madura")]:
        ms = ad[pid]["responses"]["log_cov"]["cap17_sar"]["models"]
        ax.plot(mx, [ms[m]["aic"] for m in m_ord], "o-", color=col, lw=1.8, markersize=4.2, label=nm)
    ax.axvline(4, color="#0f172a", ls=":", lw=1.2)
    ax.axvline(7, color="#dc2626", ls="--", lw=1.1)
    ax.annotate("SDM: referencia\nidentificada", xy=(4, -1907), xytext=(4.15, -950), fontsize=6.7, fontweight="bold", color="#0f172a",
                bbox=dict(boxstyle="round,pad=0.25", fc="#f8fafc", ec="#94a3b8"))
    ax.annotate("GNS: colinealidad\ndébilmente id.", xy=(7, -2660), xytext=(5.2, -1480),
                arrowprops=dict(arrowstyle="-|>", color="#dc2626", lw=1.0), fontsize=6.6, color="#991b1b",
                bbox=dict(boxstyle="round,pad=0.22", fc="#fef2f2", ec="#fca5a5"))
    ax.set_xticks(mx); ax.set_xticklabels(m_ord); ax.set_ylabel("Criterio AIC")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(a) Taxonomía espacial de 8 modelos (OLS → SDM → GNS)")

    ax = axes[0, 1]
    imp_p1 = {r["name"]: r for r in ad["P1"]["responses"]["log_cov"]["cap17_sar"]["models"]["SDM"]["impacts"]}
    imp_p5 = {r["name"]: r for r in ad["P5"]["responses"]["log_cov"]["cap17_sar"]["models"]["SDM"]["impacts"]}
    keys = ["y_std", "dist_coast_std", "is_maritime", "log_area_tb_std"]
    klbls = ["Grad. Norte", "Dist. costa", "Marítimo", "Área CCS"]
    kx, w = np.arange(len(keys)), 0.19
    ax.bar(kx - 1.5 * w, [imp_p1[k]["direct"] for k in keys], w, color="#1d4ed8", label="P1 Directo")
    ax.bar(kx - 0.5 * w, [imp_p1[k]["indirect"] for k in keys], w, color="#93c5fd", edgecolor="#1d4ed8", label="P1 Indirecto (derrame)")
    ax.bar(kx + 0.5 * w, [imp_p5[k]["direct"] for k in keys], w, color="#b45309", label="P5 Directo")
    ax.bar(kx + 1.5 * w, [imp_p5[k]["indirect"] for k in keys], w, color="#fcd34d", edgecolor="#b45309", label="P5 Indirecto (derrame)")
    ax.axhline(0.0, color="#0f172a", lw=0.9); ax.set_xticks(kx); ax.set_xticklabels(klbls)
    ax.set_ylabel("Impacto marginal sobre ln(cobertura)")
    ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=6.3, ncol=2); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.set_title("(b) Descomposición LeSage–Pace en SDM")

    ax = axes[1, 0]
    px = np.arange(len(PATTERNS))
    for k, nm, col, ls, mrk in [("IID", "Gaussiano IID", "#64748b", "--", "o"), ("PROPER_CAR", "CAR Propio (ρ_CAR=0.98)", "#d97706", "-", "s"), ("LEROUX", "CAR Leroux (λ≥0.997)", "#0f766e", "-", "^"), ("ICAR", "ICAR Intrínseco (∑u_i=0)", "#1d4ed8", "-", "d")]:
        ax.plot(px, [ad[p]["responses"]["log_cov"]["cap18_car"]["models"][k]["aic"] for p in PATTERNS], ls, marker=mrk, color=col, lw=1.8, markersize=5, label=nm)
    ax.set_xticks(px); ax.set_xticklabels(SHORT_1L); ax.set_ylabel("AIC (menor es mejor)")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="center right", frameon=True, facecolor="white", fontsize=6.7)
    ax.set_title("(c) Modelos condicionales autorregresivos")

    ax = axes[1, 1]
    seq_k = ["IID", "PROPER_CAR", "LEROUX", "BYM", "ICAR"]
    sx = np.arange(len(seq_k))
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación"), ("P3", "#0f766e", "P3 Ocupación"), ("P5", "#d97706", "P5 Máx. área"), ("P6_2", "#7c3aed", "P6.2 Larga dur.")]:
        c18 = ad[pid]["responses"]["log_cov"]["cap18_car"]["models"]
        ax.plot(sx, [c18[k]["moran_resid_i"] for k in seq_k], "o-", color=col, lw=1.8, markersize=5.2, label=nm)
    ax.set_xticks(sx); ax.set_xticklabels(["OLS/IID", "CAR\nPropio", "Leroux", "BYM", "ICAR"]); ax.set_ylim(0, 1.02)
    ax.set_ylabel("I de Moran en residuales"); ax.grid(alpha=0.25, ls=":"); ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(d) Abatimiento de autocorrelación residual bajo CAR/BYM")
    _show(fig)


def fig_sar_shock_propagation(pid: str = "P1") -> None:
    """Propagación espacial de un choque unitario desde Pacífico–Chocó (SAR global vs SLX local vs SEM)."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    ad = load_json("areal/areal_dependence.json")
    choco = ad["patterns"][pid]["responses"]["log_cov"]["cap17_sar"]["shock_maps"]["choco"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.7))
    for ax, key, tt in [
        (axes[0], "sar_global", "(a) Choque SAR global (cascada (I−ρW)⁻¹)"),
        (axes[1], "slx_local", "(b) Choque SLX local (vecindario de primer orden)"),
        (axes[2], "sem_isolated", "(c) Choque SEM aislado (sin propagación en Y)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        vals = np.asarray(choco[key], dtype=float)
        pc = PatchCollection(patches, cmap="YlOrRd", edgecolor="#ffffff", lw=0.10, zorder=3)
        pc.set_array(vals); ax.add_collection(pc)
        fig.colorbar(pc, ax=ax, shrink=0.78, pad=0.02).set_label("Respuesta al choque")
        ax.scatter([choco["x_km"]], [choco["y_km"]], s=65, marker="*", color="#0f172a", edgecolor="white", zorder=8, label="Ancla Quibdó")
        _add_scale_bar(ax)
        ax.legend(loc="lower right", bbox_to_anchor=(0.99, 0.06), frameon=True, facecolor="white", fontsize=6.4)
        ax.set_title(tt)
    _show(fig)


def fig_car_leroux_latent_field() -> None:
    ad_all = load_json("areal/areal_dependence.json")
    ms, ad = ad_all["matrix_structure"], ad_all["patterns"]
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fig, axes = plt.subplots(2, 2, figsize=(11.4, 8.2))

    ax = axes[0, 0]
    n_u = int(ms["n_units"])
    q_mat, s_mat = np.asarray(ms["q_car_precision"], dtype=float), np.asarray(ms["sigma_sar_corr"], dtype=float)
    q_n, s_n = np.abs(q_mat) / max(np.max(np.abs(q_mat)), 1e-9), np.abs(s_mat) / max(np.max(np.abs(s_mat)), 1e-9)
    mask_tri = np.triu(np.ones((n_u, n_u), dtype=bool), k=1)
    comb = np.where(mask_tri, s_n, -q_n)
    im = ax.imshow(comb, cmap="RdBu_r", vmin=-1.0, vmax=1.0, aspect="auto")
    ax.plot([0, n_u - 1], [0, n_u - 1], color="#0f172a", lw=1.2)
    ax.set_xlabel("Unidad GADM 4.1 (de 24)"); ax.set_ylabel("Unidad GADM 4.1 (de 24)")
    fig.colorbar(im, ax=ax, shrink=0.88).set_label("−|Q| normalizada (CAR) vs. +|Σ| (SAR)")
    ax.set_title("(a) Precisión dispersa CAR (20.8%) vs. densa SAR (100.0%)")

    ax = axes[0, 1]
    for pid, col, nm in [("P1", "#1d4ed8", "P1 Iniciación (λ=1.000)"), ("P5", "#0f766e", "P5 Máx. área (λ=0.997)"), ("P6_1", "#7c3aed", "P6.1 Madura (λ=1.000)")]:
        lp = ad[pid]["responses"]["log_cov"]["cap18_car"]["leroux_profile"]
        ax.plot([r["lambda"] for r in lp], [r["logll"] for r in lp], "o-", color=col, lw=1.8, markersize=4.2, label=nm)
    ax.axvline(1.0, color="#dc2626", ls="--", lw=1.1, label="Límite intrínseco ICAR (λ = 1)")
    ax.set_xlabel("Parámetro de mezcla espacial Leroux (λ_L)"); ax.set_ylabel("Log-verosimilitud perfilada")
    ax.grid(alpha=0.25, ls=":"); ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    ax.set_title("(b) Perfil de verosimilitud del modelo híbrido de Leroux")

    ax = axes[1, 0]
    bx = ad["P1"]["responses"]["log_cov"]["cap18_car"]["resid_boxplots_by_macro"]
    pos = np.arange(len(bx["iid"]))
    mlbls = [r["group"].replace("Pacífico–Chocó", "Pacífico").replace("Caribe–Bajo Magdalena", "Caribe").replace("Andes Occidentales", "Andes\nOccid.").replace("Andes Orientales", "Andes\nOrient.").replace("Sector Marítimo", "Marítimo") for r in bx["iid"]]
    for i, r in enumerate(bx["iid"]):
        ax.plot([i - 0.16, i - 0.16], [r["min"], r["max"]], color="#94a3b8", lw=1.1)
        ax.bar(i - 0.16, r["q3"] - r["q1"], bottom=r["q1"], width=0.26, color="#cbd5e1", edgecolor="#475569", label="OLS / IID" if i == 0 else None)
    for i, r in enumerate(bx["bym"]):
        ax.plot([i + 0.16, i + 0.16], [r["min"], r["max"]], color="#1d4ed8", lw=1.2)
        ax.bar(i + 0.16, r["q3"] - r["q1"], bottom=r["q1"], width=0.26, color="#2563eb", edgecolor="#1e3a8a", label="BYM (CAR + IID)" if i == 0 else None)
    ax.axhline(0.0, color="#dc2626", ls="--", lw=1.0); ax.set_xticks(pos); ax.set_xticklabels(mlbls, fontsize=7.3)
    ax.set_ylabel("Residual no estructurado sobre ln(cobertura)"); ax.grid(axis="y", alpha=0.25, ls=":")
    ax.legend(loc="lower left", frameon=True, facecolor="white", fontsize=6.8)
    ax.set_title("(c) Dispersión residual por macrorregión: IID vs. BYM (100% struct.)")

    ax = axes[1, 1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
    u_lat = np.asarray(ad["P5"]["responses"]["log_cov"]["cap18_car"]["models"]["BYM"]["latent_u"], dtype=float)
    pc = PatchCollection(_grid_patches(ae), cmap="RdBu_r", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    vlim = max(abs(np.percentile(u_lat, 2)), abs(np.percentile(u_lat, 98)))
    pc.set_array(u_lat); pc.set_clim(-vlim, vlim); ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.82, pad=0.02).set_label("Campo latente estructurado u_i (BYM)")
    _add_scale_bar(ax)
    ax.set_title("(d) Campo espacial latente estructurado u_i en P5 (BYM/ICAR)")
    _show(fig)


def fig_car_latent_vs_unstructured_and_pp(pid: str = "P1") -> None:
    """Descomposición BYM u_i vs v_i y contraste SAR/SDM sobre log_cov vs. mean_max_pp."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    ad = load_json("areal/areal_dependence.json")["patterns"]
    bym = ad[pid]["responses"]["log_cov"]["cap18_car"]["models"]["BYM"]
    patches = _grid_patches(ae)

    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.7))
    for ax, vals, cmap, lbl, tt in [
        (axes[0], bym["latent_u"], "RdBu_r", "Campo estructurado u_i", f"(a) Efecto espacial estructurado BYM u_i ({SHORT_1L[P_IDX[pid]]})"),
        (axes[1], bym["resid_unstruct"], "PuOr", "Ruido no estructurado v_i", f"(b) Ruido blanco residual v_i (≈0; 100% estructurado)"),
    ]:
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.95)
        arr = np.asarray(vals, dtype=float)
        vlim = max(1e-6, max(abs(np.percentile(arr, 2)), abs(np.percentile(arr, 98))))
        pc = PatchCollection(patches, cmap=cmap, edgecolor="#ffffff", lw=0.10, zorder=3)
        pc.set_array(arr); pc.set_clim(-vlim, vlim); ax.add_collection(pc)
        fig.colorbar(pc, ax=ax, shrink=0.78, pad=0.02).set_label(lbl)
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax3 = axes[2]
    px = np.arange(len(PATTERNS))
    i_cov = [ad[p]["responses"]["log_cov"]["cap17_sar"]["models"]["SDM"]["moran_resid_i"] for p in PATTERNS]
    i_pp = [ad[p]["responses"]["mean_max_pp"]["cap17_sar"]["models"]["SDM"]["moran_resid_i"] for p in PATTERNS]
    ax3.bar(px - 0.18, i_cov, 0.36, color="#1d4ed8", label="SDM I_resid (log_cov)")
    ax3.bar(px + 0.18, i_pp, 0.36, color="#0f766e", label="SDM I_resid (mean_max_pp)")
    ax3.axhline(0.0, color="#0f172a", lw=0.9)
    ax3.set_xticks(px); ax3.set_xticklabels(SHORT_1L); ax3.set_ylabel("Moran I residual tras SDM")
    ax3.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.7); ax3.grid(axis="y", alpha=0.25, ls=":")
    ax3.set_title("(c) Limpieza residual SDM: cobertura vs. lluvia pico")
    _show(fig)
