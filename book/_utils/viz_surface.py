"""Tablas y figuras del Capítulo 4 (Soporte III: Geoestadística, Kriging y Procesos Gaussianos)."""
from __future__ import annotations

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


def _raster_extent(grid_dict: dict) -> list[float]:
    xmin, ymin, xmax, ymax = grid_dict["bounds_km"]
    return [xmin, xmax, ymin, ymax]


def _raster_array(grid_dict: dict) -> np.ndarray:
    ny, nx = int(grid_dict["ny"]), int(grid_dict["nx"])
    return np.array(
        [np.nan if v is None else float(v) for v in grid_dict["values"]],
        dtype=float,
    ).reshape(ny, nx)


# ==============================================================================
# CAP. 4.1 — PÍXELES FÍSICOS P_max E INTERPOLACIÓN DETERMINÍSTICA
# ==============================================================================


def table_surface_pmax_overview() -> pd.DataFrame:
    """Resumen muestral y climatológico de los píxeles físicos P_max en las siete fases."""
    sk = load_json("surface/surface_kriging.json")
    rows = []
    for r in sk["all_datasets_summary"]:
        p = r["dataset"]
        n_pix = int(r["n_pixels"])
        cov = float(r["coverage_pct"])
        med = float(r["median_mmh"])
        mean = float(r["mean_mmh"])
        sd = float(r["sd_mmh"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[p]],
                "Píxeles IMERG": n_pix,
                "Cobertura (%)": round(cov, 1),
                "Pasos explotados": int(r["exploded_steps"]),
                "Empates": int(r["tied_steps"]),
                "Años act. med.": int(r["median_active_years"]),
                "Media (mm/h)": round(mean, 2),
                "Mediana (mm/h)": round(med, 2),
                "DE (mm/h)": round(sd, 2),
                "Máx. (mm/h)": round(float(r["max_mmh"]), 2),
                "Interpretación": (
                    f"Cobertura espacial del {cov:.1f}% de los 2,520 píxeles de W; "
                    f"cola asimétrica derecha (media {mean:.2f} > mediana {med:.2f} mm/h, DE {sd:.2f})."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_idw_sensitivity(pid: str = "P1") -> pd.DataFrame:
    """Sensibilidad de parámetros IDW (p, k) en P1 junto al óptimo transversal de las 7 fases."""
    sk = load_json("surface/surface_kriging.json")
    p_data = sk["patterns"][pid]["deterministic"]
    sens = p_data["idw_sensitivity"]
    # Seleccionar combinaciones representativas (p en {0.5, 1, 2, 3, 4} y k extremos + óptimo)
    best_p = float(p_data["best_idw"]["p"])
    best_k = int(p_data["best_idw"]["k"])
    picks = []
    seen = set()
    for row in sens:
        key = (float(row["power_p"]), int(row["k_neighbors"]))
        if key == (best_p, best_k) or key in {(0.5, 8), (1.0, 24), (2.0, 12), (2.0, 24), (3.0, 16), (4.0, 8), (4.0, 48)}:
            if key not in seen:
                seen.add(key)
                picks.append(row)
    rows = []
    for r in sorted(picks, key=lambda x: x["rmse"]):
        p_val, k_val = float(r["power_p"]), int(r["k_neighbors"])
        rmse = float(r["rmse"])
        is_opt = (p_val == best_p) and (k_val == best_k)
        rows.append(
            {
                "Potencia p": p_val,
                "Vecinos k": k_val,
                "ME (mm/h)": round(float(r["me"]), 4),
                "MAE (mm/h)": round(float(r["mae"]), 4),
                "RMSE LOOCV": round(rmse, 4),
                "R² CV": round(float(r["r2_cv"]), 4),
                "Spearman ρ": round(float(r["spearman_rho"]), 4),
                "Interpretación": (
                    f"Configuración óptima en {SHORT_1L[P_IDX[pid]]}: suavizado amplio (p={p_val}, k={k_val}) "
                    "atenúa el ruido de píxeles aislados y evita artefactos locales."
                    if is_opt
                    else (
                        "Potencia alta (p >= 3) concentra todo el peso en vecinos inmediatos, genera ojos de buey "
                        "y eleva el error cuadrático fuera de muestra."
                        if p_val >= 3.0
                        else f"Compromiso intermedio entre suavizado regional y detalle local (RMSE {rmse:.4f} mm/h)."
                    )
                ),
            }
        )
    return pd.DataFrame(rows)


def fig_surface_pmax_and_monthly_a10() -> None:
    """Distribución espacial de píxeles físicos P_max y ciclo mensual regional (Ec. A10)."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    sk = load_json("surface/surface_kriging.json")

    fig = plt.figure(figsize=(12.2, 8.6))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.0, 1.0, 1.15], hspace=0.28, wspace=0.24)
    panel_specs = [
        (0, 0, "P1", "(a) P1 · Iniciación (n=2,289)"),
        (0, 1, "P3", "(b) P3 · Ocupación horaria (n=2,466)"),
        (1, 0, "P4", "(c) P4 · Máx. precipitación (n=2,254)"),
        (1, 1, "P6_1", "(d) P6.1 · Fase madura (n=2,402)"),
    ]
    for r, c, pid, tt in panel_specs:
        ax = fig.add_subplot(gs[r, c])
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
        pts = sk["patterns"][pid]["kriging"]["cv_points"]
        xs = np.array([row[0] for row in pts], dtype=float)
        ys = np.array([row[1] for row in pts], dtype=float)
        vals = np.array([row[2] for row in pts], dtype=float)
        vmax = float(np.percentile(vals, 98))
        sc = ax.scatter(xs, ys, c=vals, s=5.5, cmap="viridis", vmin=float(vals.min()), vmax=vmax, alpha=0.88, linewidths=0.0, zorder=4)
        fig.colorbar(sc, ax=ax, shrink=0.78, pad=0.02).set_label("P_max (mm/h)")
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax_m = fig.add_subplot(gs[:, 2])
    colors = ["#0f766e", "#1d4ed8", "#b45309", "#dc2626", "#7c3aed"]
    for idx, pid_m in enumerate(["P4", "P1"]):
        ls = "-" if pid_m == "P4" else "--"
        alpha = 0.92 if pid_m == "P4" else 0.58
        for j, reg in enumerate(sk["patterns"][pid_m]["monthly_regional_a10"]):
            lbl = f"{reg['macroregion']} ({SHORT_1L[P_IDX[pid_m]]})" if pid_m == "P4" or j == 0 else None
            ax_m.plot(reg["months"], reg["medians_mmh"], color=colors[j % len(colors)], linestyle=ls, marker="o" if pid_m == "P4" else None, markersize=3.6, lw=1.6, alpha=alpha, label=lbl)
    ax_m.set_xticks(list(range(1, 13)))
    ax_m.set_xlabel("Mes del año")
    ax_m.set_ylabel("Mediana regional C_Pmax (mm/h)")
    ax_m.set_title("(e) Ciclo mensual por macrorregión (Ec. A10, P4 vs P1)")
    ax_m.grid(True, linestyle=":", alpha=0.45)
    ax_m.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    _show(fig)


def fig_deterministic_surfaces_and_idw(pid: str = "P1") -> None:
    """Comparación de interpoladores determinísticos y sensibilidad IDW (p, k)."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    sk = load_json("surface/surface_kriging.json")
    det = sk["patterns"][pid]["deterministic"]
    grids = det["grids"]

    fig = plt.figure(figsize=(12.2, 8.4))
    gs = fig.add_gridspec(2, 3, hspace=0.28, wspace=0.24)
    specs = [
        (0, 0, "NN", "(a) Vecino más cercano / Voronoi (P1)"),
        (0, 1, "Delaunay", "(b) Triangulación lineal Delaunay (P1)"),
        (0, 2, "IDW_opt", f"(c) IDW óptimo (p={det['best_idw']['p']}, k={det['best_idw']['k']})"),
        (1, 0, "IDW_p1", "(d) IDW intermedio (p=1, k=24)"),
        (1, 1, "IDW_p4", "(e) IDW extremo (p=4, artefacto local)"),
    ]
    for r, c, gkey, tt in specs:
        ax = fig.add_subplot(gs[r, c])
        _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
        g = grids[gkey]
        arr = _raster_array(g)
        im = ax.imshow(arr, extent=_raster_extent(g), origin="upper", cmap="viridis", vmin=6.5, vmax=26.0, alpha=0.9, zorder=3)
        fig.colorbar(im, ax=ax, shrink=0.78, pad=0.02).set_label("P_max (mm/h)")
        _add_scale_bar(ax)
        ax.set_title(tt)

    ax_s = fig.add_subplot(gs[1, 2])
    sens = det["idw_sensitivity"]
    p_vals = sorted({float(x["power_p"]) for x in sens})
    k_vals = sorted({int(x["k_neighbors"]) for x in sens})
    mat = np.full((len(p_vals), len(k_vals)), np.nan)
    for row in sens:
        mat[p_vals.index(float(row["power_p"])), k_vals.index(int(row["k_neighbors"]))] = float(row["rmse"])
    im_s = ax_s.imshow(mat, cmap="magma_r", aspect="auto")
    ax_s.set_xticks(range(len(k_vals)))
    ax_s.set_xticklabels([str(k) for k in k_vals])
    ax_s.set_yticks(range(len(p_vals)))
    ax_s.set_yticklabels([f"{p:g}" for p in p_vals])
    for i in range(len(p_vals)):
        for j in range(len(k_vals)):
            ax_s.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center", color="#0f172a" if mat[i, j] < np.nanmedian(mat) else "#ffffff", fontsize=7.0)
    fig.colorbar(im_s, ax=ax_s, shrink=0.82, pad=0.02).set_label("RMSE LOOCV (mm/h)")
    ax_s.set_xlabel("Vecinos máximos k")
    ax_s.set_ylabel("Exponente de potencia p")
    ax_s.set_title("(f) Sensibilidad RMSE LOOCV de IDW (p, k)")
    _show(fig)


# ==============================================================================
# CAP. 4.2 — VARIOGRAFÍA, ESTACIONARIEDAD Y ANISOTROPÍA
# ==============================================================================


def table_variography_summary() -> pd.DataFrame:
    """Parámetros del semivariograma WLS y razón de anisotropía en las siete fases."""
    sk = load_json("surface/surface_kriging.json")
    rows = []
    for r in sk["all_datasets_summary"]:
        pid = r["dataset"]
        vdata = sk["patterns"][pid]["variography"]
        best_m = r["best_vario_model"]
        r2_v = float(vdata["models_raw"][best_m]["r2_vario"])
        nug_rat = float(r["nugget_ratio"])
        anis = float(r["anisotropy_ratio"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[pid]],
                "Mejor WLS": best_m,
                "Pepita C0": round(float(r["nugget"]), 2),
                "Umbral C0+C1": round(float(r["sill"]), 2),
                "Rango a (km)": round(float(r["range_km"]), 1),
                "Razón pepita": round(nug_rat, 3),
                "Anisotropía": round(anis, 2),
                "R² vario.": round(r2_v, 4),
                "Interpretación": (
                    f"Dominio del efecto pepita ({nug_rat*100:.1f}% de varianza no resuelta a escala <10 km) "
                    f"y anisotropía {anis:.2f}x entre ejes direccionales."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_variography_sensitivity(pid: str = "P1") -> pd.DataFrame:
    """Sensibilidad del semivariograma de P1 frente a estimador, lags, cutoff y derivas offline."""
    sk = load_json("surface/surface_kriging.json")
    v = sk["patterns"][pid]["variography"]
    rows = []
    for e in v["estimator_sensitivity"]:
        fit = e["fit_best"]
        rows.append(
            {
                "Bloque": "Estimador",
                "Configuración": e["estimator"].capitalize(),
                "Modelo / Métrica": f"{e['best_model']} (a={fit['range_km']:.0f} km)",
                "C0 / Var. res.": round(float(fit["nugget"]), 2),
                "C0+C1 / R² tend.": round(float(fit["total_sill"]), 2),
                "R² vario.": round(float(fit["r2_vario"]), 4),
                "Interpretación": (
                    "Estimador clásico de Matheron sensible a valores atípicos extremos de lluvia."
                    if e["estimator"] == "matheron"
                    else f"Estimador robusto ({e['estimator']}) que atenúa pares con picos aislados y estabiliza el umbral."
                ),
            }
        )
    for dkey, dlabel in [("linear", "Deriva lineal (x,y)"), ("quad", "Deriva cuadrática"), ("phys", "Deriva fisiográfica")]:
        ds = v["drift_summaries"][dkey]
        rv = v["residual_variograms"][dkey]
        bm = rv["best_model"]
        bf = rv["models"][bm]
        rows.append(
            {
                "Bloque": "Deriva residual",
                "Configuración": dlabel,
                "Modelo / Métrica": f"{bm} (a={bf['range_km']:.0f} km)",
                "C0 / Var. res.": round(float(ds["resid_variance"]), 2),
                "C0+C1 / R² tend.": round(float(ds["r2_trend"]), 4),
                "R² vario.": round(float(bf["r2_vario"]), 4),
                "Interpretación": (
                    f"La tendencia extrae {float(ds['r2_trend'])*100:.1f}% de varianza global y reduce el rango "
                    "residual para Kriging Universal."
                ),
            }
        )
    return pd.DataFrame(rows)


def fig_variogram_cloud_and_models(pid: str = "P1") -> None:
    """Nube de pares, estimadores robusto vs clásico y 5 modelos WLS en P1."""
    sk = load_json("surface/surface_kriging.json")
    v = sk["patterns"][pid]["variography"]
    cloud = np.asarray(v["cloud_points"], dtype=float)
    exp = v["base_experimental"]
    lags = np.asarray(exp["lag_centers_km"], dtype=float)

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    sc = ax.scatter(cloud[:, 0], cloud[:, 1], c=cloud[:, 2], s=10, cmap="magma", alpha=0.65, linewidths=0.0)
    ax.plot(lags, exp["semivariance"], color="#0f172a", lw=2.0, marker="o", ms=3.5, label="Media experimental")
    fig.colorbar(sc, ax=ax, shrink=0.82, pad=0.02).set_label("Diferencia de medias locales")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza γ(h)")
    ax.set_title("(a) Nube de semivariograma (P1)")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[1]
    est_colors = {"matheron": "#0f172a", "cressie": "#0284c7", "dowd": "#d97706", "genton": "#7c3aed"}
    for e in v["estimator_sensitivity"]:
        k = e["estimator"]
        ax.plot(e["lag_centers_km"], e["semivariance"], marker="o", ms=3.2, lw=1.6, color=est_colors.get(k, "#334155"), label=f"{k.capitalize()} (R²={e['fit_best']['r2_vario']:.2f})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza γ(h)")
    ax.set_title("(b) Estimadores clásico vs. robustos (P1)")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[2]
    ax.scatter(lags, exp["semivariance"], color="#0f172a", s=24, zorder=5, label="Experimental (Matheron)")
    m_colors = {"spherical": "#2563eb", "exponential": "#dc2626", "gaussian": "#16a34a", "cubic": "#9333ea", "matern": "#ea580c"}
    for mkey, md in v["models_raw"].items():
        ax.plot(lags, md["curve_semivariance"], lw=1.6, color=m_colors.get(mkey, "#475569"), label=f"{md['label']} (R²={md['r2_vario']:.2f})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza ajustada γ(h)")
    ax.set_title("(c) Ajuste WLS de cinco familias teóricas (P1)")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    _show(fig)


def fig_variogram_anisotropy_and_residuals(pid: str = "P1") -> None:
    """Semivariogramas direccionales, sensibilidad a lags/cutoff y variogramas residuales."""
    sk = load_json("surface/surface_kriging.json")
    v = sk["patterns"][pid]["variography"]

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))
    ax = axes[0]
    d_cols = ["#0f766e", "#2563eb", "#dc2626", "#9333ea"]
    for j, d in enumerate(v["anisotropy"]["directions"]):
        ax.plot(d["lag_centers_km"], d["semivariance"], marker="o", ms=3.0, lw=1.5, color=d_cols[j % len(d_cols)], label=f"{d['label']} (a={d['range_km']:.0f} km)")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza γ(h)")
    ax.set_title(f"(a) Anisotropía direccional (razón {v['anisotropy']['anisotropy_ratio']:.2f}x)")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)

    ax = axes[1]
    base_lags = v["base_experimental"]["lag_centers_km"]
    ax.plot(base_lags, v["base_experimental"]["semivariance"], color="#0f172a", lw=1.8, marker="s", ms=3.0, label="Crudo (sin deriva)")
    r_cols = {"linear": "#0284c7", "quad": "#d97706", "phys": "#16a34a"}
    r_lbls = {"linear": "Residual lineal", "quad": "Residual cuadrático", "phys": "Residual fisiográfico"}
    for dk in ["linear", "quad", "phys"]:
        rv = v["residual_variograms"][dk]
        ax.plot(rv["experimental"]["lag_centers_km"], rv["experimental"]["semivariance"], lw=1.6, marker="o", ms=2.8, color=r_cols[dk], label=f"{r_lbls[dk]} ({rv['best_model']})")
    ax.set_xlabel("Distancia h (km)"); ax.set_ylabel("Semivarianza γ_res(h)")
    ax.set_title("(b) Descomposición tendencia + residual")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[2]
    cut_rows = v["cutoff_sensitivity"]
    cx = [float(c["maxlag_km"]) for c in cut_rows]
    ax.plot(cx, [float(c["range_km"]) for c in cut_rows], marker="o", lw=1.8, color="#1d4ed8", label="Rango estimado a (km)")
    ax.set_xlabel("Cutoff máximo (km)"); ax.set_ylabel("Rango ajustado a (km)", color="#1d4ed8")
    ax.tick_params(axis="y", labelcolor="#1d4ed8")
    ax2 = ax.twinx()
    ax2.plot(cx, [float(c["r2_vario"]) for c in cut_rows], marker="s", ls="--", lw=1.6, color="#dc2626", label="R² variograma")
    ax2.set_ylabel("R² del ajuste WLS", color="#dc2626")
    ax2.tick_params(axis="y", labelcolor="#dc2626")
    ax2.spines["top"].set_visible(False)
    ax.set_title("(c) Sensibilidad al alcance cutoff")
    ax.grid(True, linestyle=":", alpha=0.45)
    _show(fig)


# ==============================================================================
# CAP. 4.3 — KRIGING (KS, KO, KU) Y VALIDACIÓN CRUZADA
# ==============================================================================


def table_kriging_sensitivity(pid: str = "P1") -> pd.DataFrame:
    """Sensibilidad paramétrica representativa para KS, KO y KU en P1."""
    sk = load_json("surface/surface_kriging.json")
    kd = sk["patterns"][pid]["kriging"]
    rows = []

    sk_rows = sorted(kd["sk_sensitivity"], key=lambda x: x["rmse"])
    for tag, r in [("KS óptimo", sk_rows[0]), ("KS media extrema", sk_rows[-1])]:
        rows.append(
            {
                "Variante": tag,
                "Configuración": f"{r['param_group']} | {r['model']} (k={r['k_max']})",
                "RMSE": round(float(r["rmse"]), 4),
                "MAE": round(float(r["mae"]), 4),
                "MSDR": round(float(r["msdr"]), 4),
                "Cob. 95%": f"{float(r['ci95_coverage']):.2f}%",
                "Interpretación": (
                    "La media conocida fija impone un sesgo fuerte si se desvía del nivel medio de la región."
                    if "extrema" in tag
                    else "Con media muestral bien centrada, KS compite con KO pero depende de que μ₀ sea estacionaria."
                ),
            }
        )

    ok_rows = sorted(kd["ok_sensitivity_models"], key=lambda x: x["rmse"])
    for tag, r in [("KO óptimo", ok_rows[0]), ("KO vecindad pequeña", ok_rows[-1])]:
        rows.append(
            {
                "Variante": tag,
                "Configuración": f"{r['label']} (k={r['k_max']})",
                "RMSE": round(float(r["rmse"]), 4),
                "MAE": round(float(r["mae"]), 4),
                "MSDR": round(float(r["msdr"]), 4),
                "Cob. 95%": f"{float(r['ci95_coverage']):.2f}%",
                "Interpretación": (
                    "Con k=8 vecinos se degrada la estimación local de la media implícita en OK."
                    if r["k_max"] <= 8
                    else f"Vecindad amplia (k={r['k_max']}) y núcleo {r['label']} estabilizan RMSE y MSDR≈1."
                ),
            }
        )

    nr_rows = sorted(kd["ok_sensitivity_nugget_range"], key=lambda x: abs(float(x["msdr"]) - 1.0))
    rows.append(
        {
            "Variante": "KO pepita reducida (0.5x)",
            "Configuración": f"{kd['ok_sensitivity_nugget_range'][0]['model']} C0={kd['ok_sensitivity_nugget_range'][0]['nugget_used']:.1f}",
            "RMSE": round(float(kd["ok_sensitivity_nugget_range"][0]["rmse"]), 4),
            "MAE": round(float(kd["ok_sensitivity_nugget_range"][0]["mae"]), 4),
            "MSDR": round(float(kd["ok_sensitivity_nugget_range"][0]["msdr"]), 4),
            "Cob. 95%": f"{float(kd['ok_sensitivity_nugget_range'][0]['ci95_coverage']):.2f}%",
            "Interpretación": "Subestimar la pepita C0 infla el MSDR (>1.8) porque el modelo promete menos incertidumbre de la real.",
        }
    )

    uk_rows = sorted(kd["uk_sensitivity"], key=lambda x: x["rmse"])
    rows.append(
        {
            "Variante": "KU mejor deriva",
            "Configuración": f"deriva {uk_rows[0]['drift']} | {uk_rows[0]['model']} (k={uk_rows[0]['k_max']})",
            "RMSE": round(float(uk_rows[0]["rmse"]), 4),
            "MAE": round(float(uk_rows[0]["mae"]), 4),
            "MSDR": round(float(uk_rows[0]["msdr"]), 4),
            "Cob. 95%": f"{float(uk_rows[0]['ci95_coverage']):.2f}%",
            "Interpretación": "Incorporar coordenadas o fisiografía en la media reduce ligeramente el RMSE frente a OK.",
        }
    )
    return pd.DataFrame(rows)


def table_kriging_cv_all_phases() -> pd.DataFrame:
    """Resumen del torneo de validación cruzada Kriging vs determinísticos en las 7 fases."""
    sk = load_json("surface/surface_kriging.json")
    rows = []
    for r in sk["all_datasets_summary"]:
        pid = r["dataset"]
        msdr = float(r["msdr_ok"])
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[pid]],
                "RMSE IDW": round(float(r["rmse_idw"]), 4),
                "RMSE OK": round(float(r["rmse_ok"]), 4),
                "R² OK": round(float(r["r2_ok"]), 4),
                "MSDR OK": round(msdr, 4),
                "Ganador LOOCV": f"{r['best_loocv_method']} ({r['best_loocv_rmse']:.4f})",
                "Ganador Block 5-Fold": f"{r['best_block5_method']} ({r['best_block5_rmse']:.4f})",
                "Interpretación": (
                    f"Kriging supera a IDW con MSDR={msdr:.3f} bien calibrado; en bloques espaciales domina "
                    f"{r['best_block5_method']} al capturar gradientes regionales."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_kriging_cv_p1_detail(pid: str = "P1") -> pd.DataFrame:
    """Torneo completo de 8 métodos en LOOCV y Block 5-Fold para una fase."""
    sk = load_json("surface/surface_kriging.json")
    cvt = sk["patterns"][pid]["kriging"]["cv_tournament"]
    b5_map = {x["method"]: x for x in cvt["spatial_block5"]}
    rows = []
    for r in cvt["loocv"]:
        m = r["method"]
        b5 = b5_map[m]
        msdr_s = f"{float(r['msdr']):.4f}" if r.get("msdr") is not None else "n/a"
        rows.append(
            {
                "Método": m,
                "RMSE LOOCV": round(float(r["rmse"]), 4),
                "R² LOOCV": round(float(r["r2_cv"]), 4),
                "MSDR LOOCV": msdr_s,
                "RMSE Block5": round(float(b5["rmse"]), 4),
                "R² Block5": round(float(b5["r2_cv"]), 4),
                "Interpretación": (
                    "Sin varianza probabilística calibrada (determinístico), sensible a la densidad vecinal."
                    if m in {"NN", "Delaunay", "IDW"}
                    else "Predicción BLUP acompañada de varianza σ_K² y calibración consistente bajo validación por bloques."
                ),
            }
        )
    return pd.DataFrame(rows)


def fig_kriging_surfaces_and_variance(pid: str = "P1") -> None:
    """Superficies interpoladas (SK, OK, KU fisiográfico) y desviación estándar Kriging σ_K(s0)."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    sk = load_json("surface/surface_kriging.json")
    kgrids = sk["patterns"][pid]["kriging"]["grids"]

    fig, axes = plt.subplots(2, 3, figsize=(12.2, 8.2))
    cols = [("SK", "Kriging Simple (KS)"), ("OK", "Kriging Ordinario (KO)"), ("UK_phys", "Kriging Universal (KU fisio.)")]
    for j, (key, title_base) in enumerate(cols):
        g_pred = kgrids[key]["pred"]
        g_std = kgrids[key]["std"]
        ax_p = axes[0, j]
        _draw_basemap(ax_p, bm, ae["dept_polygons"], lw_w=0.9)
        im_p = ax_p.imshow(_raster_array(g_pred), extent=_raster_extent(g_pred), origin="upper", cmap="viridis", vmin=6.5, vmax=24.0, alpha=0.9, zorder=3)
        fig.colorbar(im_p, ax=ax_p, shrink=0.78, pad=0.02).set_label("P_max est. (mm/h)")
        _add_scale_bar(ax_p)
        ax_p.set_title(f"({chr(97+j)}) {title_base} · Media ({SHORT_1L[P_IDX[pid]]})")

        ax_s = axes[1, j]
        _draw_basemap(ax_s, bm, ae["dept_polygons"], lw_w=0.9)
        im_s = ax_s.imshow(_raster_array(g_std), extent=_raster_extent(g_std), origin="upper", cmap="magma", alpha=0.9, zorder=3)
        fig.colorbar(im_s, ax=ax_s, shrink=0.78, pad=0.02).set_label("σ_K (mm/h)")
        _add_scale_bar(ax_s)
        ax_s.set_title(f"({chr(100+j)}) Desv. estándar σ_K ({key})")
    _show(fig)


def fig_kriging_cv_residuals_and_msdr(pid: str = "P1") -> None:
    """Torneo RMSE (LOOCV vs Block 5-Fold), residuales estandarizados z_i y calibración MSDR."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    sk = load_json("surface/surface_kriging.json")
    summ = sk["all_datasets_summary"]
    pts = sk["patterns"][pid]["kriging"]["cv_points"]
    cols = sk["patterns"][pid]["kriging"]["cv_columns"]
    ix_z = cols.index("z_ok_lo")

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.3))
    ax = axes[0]
    x = np.arange(len(summ))
    w = 0.27
    ax.bar(x - w, [r["rmse_idw"] for r in summ], width=w, color="#94a3b8", label="IDW (LOOCV)")
    ax.bar(x, [r["best_loocv_rmse"] for r in summ], width=w, color="#0284c7", label="Mejor Kriging (LOOCV)")
    ax.bar(x + w, [r["best_block5_rmse"] for r in summ], width=w, color="#ea580c", label="Mejor Kriging (Block 5)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("RMSE (mm/h)")
    ax.set_title("(a) Torneo CV Kriging frente a IDW")
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.6)
    ax.grid(True, axis="y", linestyle=":", alpha=0.45)

    ax = axes[1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    xs = np.array([r[0] for r in pts], dtype=float)
    ys = np.array([r[1] for r in pts], dtype=float)
    zs = np.clip(np.array([r[ix_z] for r in pts], dtype=float), -3.0, 3.0)
    sc = ax.scatter(xs, ys, c=zs, s=6.0, cmap="RdBu_r", vmin=-3.0, vmax=3.0, alpha=0.88, linewidths=0.0, zorder=4)
    fig.colorbar(sc, ax=ax, shrink=0.78, pad=0.02).set_label("z_i = (y - ŷ)/σ_K")
    _add_scale_bar(ax)
    ax.set_title(f"(b) Residuales estandarizados OK ({SHORT_1L[P_IDX[pid]]})")

    ax = axes[2]
    msdrs = [r["msdr_ok"] for r in summ]
    ax.bar(x, msdrs, color="#0f766e", alpha=0.85, label="MSDR OK observado")
    ax.axhline(1.0, color="#dc2626", ls="--", lw=1.6, label="Objetivo ideal (MSDR = 1.0)")
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L)
    ax.set_ylim(0.7, 1.25)
    ax.set_ylabel("MSDR")
    ax.set_title("(c) Calibración de incertidumbre MSDR")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.8)
    ax.grid(True, axis="y", linestyle=":", alpha=0.45)
    _show(fig)


# ==============================================================================
# CAP. 4.4 — PROCESOS GAUSSIANOS: FUNDAMENTOS, CHOLESKY, LML Y ARD
# ==============================================================================


def table_gp_kernels_comparison(pid: str = "P1") -> pd.DataFrame:
    """Comparativa exacta de los 8 núcleos GP ajustados por LML en P1."""
    gp = load_json("surface/surface_gp.json")
    kc = gp["patterns"][pid]["foundations"]["kernel_comparison"]
    rows = []
    for r in sorted(kc, key=lambda x: -float(x["lml"])):
        lml = float(r["lml"])
        rmse = float(r["rmse"])
        nlpd = float(r["nlpd"])
        rows.append(
            {
                "Núcleo GP": r["label"],
                "Parám. k": int(r["k_params"]),
                "LML": round(lml, 2),
                "Ajuste datos": round(float(r["data_fit"]), 2),
                "Penaliz. compl.": round(float(r["complexity_penalty"]), 2),
                "RMSE LOOCV": round(rmse, 4),
                "MSDR": round(float(r["msdr"]), 4),
                "NLPD": round(nlpd, 4),
                "Escala(s)": r["length_scale_summary"],
                "Interpretación": (
                    f"LML={lml:.1f} maximizado con equilibrio entre fidelidad y complejidad, SNR={r['snr']:.3f} y NLPD={nlpd:.4f}."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_gp_all_phases_summary() -> pd.DataFrame:
    """Resumen transversal de Procesos Gaussianos en las siete fases."""
    gp = load_json("surface/surface_gp.json")
    rows = []
    for r in gp["all_datasets_summary"]:
        pid = r["dataset"]
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[pid]],
                "Mejor núcleo LML": r["best_lml_kernel"],
                "LML máx.": round(float(r["best_lml_val"]), 2),
                "Mejor núcleo LOOCV": r["best_loocv_kernel"],
                "RMSE GP LOOCV": round(float(r["best_loocv_gp_rmse"]), 4),
                "MSDR M1.5": round(float(r["matern15_msdr"]), 4),
                "NLPD M1.5": round(float(r["matern15_nlpd"]), 4),
                "Interpretación": (
                    f"Selección LML favorece {r['best_lml_kernel']} mientras el error fuera de muestra alcanza "
                    f"{float(r['best_loocv_gp_rmse']):.4f} mm/h con {r['best_loocv_kernel']}."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_gp_ard_and_occams(pid: str = "P1") -> pd.DataFrame:
    """Relevancia ARD en 4 covariables y sensibilidad de ruido σ_n² en P1."""
    gp = load_json("surface/surface_gp.json")
    fnd = gp["patterns"][pid]["foundations"]
    rows = []
    for a in fnd["ard_relevance"]:
        sh = float(a["share_pct"])
        rows.append(
            {
                "Bloque": "ARD 4D",
                "Variable / Multiplicador": a["feature"],
                "Escala ℓ / Ruido σ_n²": round(float(a["length_scale_std"]), 4),
                "Peso (%) / LML": f"{sh:.1f}%",
                "RMSE / MSDR": f"inv={float(a['relevance_inv']):.3f}",
                "NLPD": "-",
                "Interpretación": (
                    "Longitud de escala corta: alta sensibilidad espacial en esa dimensión."
                    if sh >= 25.0
                    else "Longitud de escala larga: dimensión suave o redundante una vez controlada la posición (x, y)."
                ),
            }
        )
    for sw in fnd["noise_sweep"]:
        m = float(sw["noise_mult"])
        if m in {0.05, 0.25, 1.0, 2.0, 4.0}:
            rows.append(
                {
                    "Bloque": "Barrido σ_n²",
                    "Variable / Multiplicador": f"{m:g}x ruido óptimo",
                    "Escala ℓ / Ruido σ_n²": round(float(sw["noise_var"]), 2),
                    "Peso (%) / LML": f"{float(sw['lml']):.1f}",
                    "RMSE / MSDR": f"{float(sw['rmse']):.3f} / {float(sw['msdr']):.2f}",
                    "NLPD": round(float(sw["nlpd"]), 4),
                    "Interpretación": (
                        "Sobreajuste extremo: MSDR y NLPD colapsan por prometer incertidumbre nula."
                        if m < 0.5
                        else (
                            "Ruido óptimo calibrado por LML: MSDR cercano a 1 y mínimo NLPD."
                            if m == 1.0
                            else "Exceso de regularización: LML cae y la banda de error se ensancha de más."
                        )
                    ),
                }
            )
    return pd.DataFrame(rows)


def fig_gp_transects_and_posterior_draws(pid: str = "P1") -> None:
    """Transecto posterior GP con banda ±2σ_pred y 10 realizaciones de Cholesky (mejor LML vs RBF)."""
    gp = load_json("surface/surface_gp.json")
    fnd = gp["patterns"][pid]["foundations"]
    best_k = fnd["best_lml_kernel"]
    tr_best = fnd["transects"][best_k]
    tr_rbf = fnd["transects"]["rbf"]

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.4), sharey=True)
    for ax, tr, tt in [
        (axes[0], tr_best, f"(a) Mejor núcleo LML: {best_k} (y={tr_best['y_mid_km']:.0f} km)"),
        (axes[1], tr_rbf, f"(b) Núcleo isotrópico suave RBF (y={tr_rbf['y_mid_km']:.0f} km)"),
    ]:
        xs = np.asarray(tr["x_km"], dtype=float)
        mu = np.asarray(tr["mean"], dtype=float)
        lo = np.asarray(tr["ci95_lo"], dtype=float)
        hi = np.asarray(tr["ci95_hi"], dtype=float)
        ax.fill_between(xs, lo, hi, color="#93c5fd", alpha=0.38, label="Banda predictiva ±2σ_pred")
        for s_idx, smp in enumerate(tr["samples"][:6]):
            ax.plot(xs, smp, color="#0284c7", lw=0.85, alpha=0.45, label="Muestras Cholesky f_*" if s_idx == 0 else None)
        ax.plot(xs, mu, color="#0f172a", lw=2.2, label="Media posterior μ_*(x)")
        obs = np.asarray(tr["observed_band"], dtype=float)
        if len(obs) > 0:
            ax.scatter(obs[:, 0], obs[:, 1], color="#dc2626", s=14, alpha=0.72, zorder=5, label="Píxeles en banda ±30 km")
        ax.set_xlabel("Coordenada Este EPSG:9377 (km)")
        ax.set_ylabel("P_max (mm/h)")
        ax.set_title(tt)
        ax.grid(True, linestyle=":", alpha=0.45)
        ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.6)
    _show(fig)


def fig_gp_lml_occam_and_noise_sweep(pid: str = "P1") -> None:
    """Navaja de Occam de LML frente a longitud de escala ℓ y sensibilidad al ruido σ_n²."""
    gp = load_json("surface/surface_gp.json")
    fnd = gp["patterns"][pid]["foundations"]
    prof = fnd["lml_profile"]
    sw = fnd["noise_sweep"]

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.1))
    ax = axes[0]
    ls_km = [float(r["length_scale_km"]) for r in prof]
    ax.plot(ls_km, [float(r["lml"]) for r in prof], marker="o", ms=3.0, lw=2.0, color="#0f172a", label="LML total")
    ax.plot(ls_km, [float(r["data_fit"]) for r in prof], ls="--", lw=1.5, color="#0284c7", label="Ajuste de datos")
    ax.plot(ls_km, [float(r["complexity_penalty"]) for r in prof], ls=":", lw=1.6, color="#dc2626", label="Penalización -½ log|K|")
    ax.set_xscale("log")
    ax.set_xlabel("Longitud de escala ℓ (km)"); ax.set_ylabel("Contribución log-verosimilitud")
    ax.set_title("(a) Descomposición Navaja de Occam (LML)")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)

    ax = axes[1]
    ax.plot(ls_km, [float(r["rmse_train"]) for r in prof], marker="o", ms=3.0, lw=1.6, color="#64748b", label="RMSE entrenamiento")
    ax.plot(ls_km, [float(r["rmse_test"]) for r in prof], marker="s", ms=3.0, lw=1.8, color="#0f766e", label="RMSE validación")
    ax.set_xscale("log")
    ax.set_xlabel("Longitud de escala ℓ (km)"); ax.set_ylabel("RMSE (mm/h)")
    ax.set_title("(b) Sesgo frente a varianza según ℓ")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[2]
    mults = [float(r["noise_mult"]) for r in sw]
    ax.plot(mults, [float(r["nlpd"]) for r in sw], marker="o", lw=1.8, color="#7c3aed", label="NLPD (LOOCV)")
    ax.set_xscale("log")
    ax.set_xlabel("Multiplicador de varianza de ruido σ_n²"); ax.set_ylabel("NLPD", color="#7c3aed")
    ax.tick_params(axis="y", labelcolor="#7c3aed")
    ax2 = ax.twinx()
    ax2.plot(mults, [float(r["msdr"]) for r in sw], marker="s", ls="--", lw=1.6, color="#ea580c", label="MSDR")
    ax2.axhline(1.0, color="#16a34a", ls=":", lw=1.2)
    ax2.set_ylabel("MSDR", color="#ea580c")
    ax2.tick_params(axis="y", labelcolor="#ea580c")
    ax2.spines["top"].set_visible(False)
    ax.set_title("(c) Barrido de ruido σ_n²: NLPD y MSDR")
    ax.grid(True, linestyle=":", alpha=0.45)
    _show(fig)


def fig_gp_surfaces_and_ard(pid: str = "P1") -> None:
    """Superficies GP a posteriori (μ_* y σ_*) junto con relevancia fisiográfica ARD."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    gp = load_json("surface/surface_gp.json")
    fnd = gp["patterns"][pid]["foundations"]
    best_k = fnd["best_lml_kernel"]
    g_best = fnd["grids"][best_k]

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.3))
    ax = axes[0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    im0 = ax.imshow(_raster_array(g_best["pred"]), extent=_raster_extent(g_best["pred"]), origin="upper", cmap="viridis", vmin=6.5, vmax=22.0, alpha=0.9, zorder=3)
    fig.colorbar(im0, ax=ax, shrink=0.78, pad=0.02).set_label("μ_*(s₀) (mm/h)")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Media posterior GP ({best_k}, P1)")

    ax = axes[1]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    im1 = ax.imshow(_raster_array(g_best["std"]), extent=_raster_extent(g_best["std"]), origin="upper", cmap="magma", alpha=0.9, zorder=3)
    fig.colorbar(im1, ax=ax, shrink=0.78, pad=0.02).set_label("σ_*(s₀) (mm/h)")
    _add_scale_bar(ax)
    ax.set_title(f"(b) Incertidumbre predictiva σ_* ({best_k})")

    ax = axes[2]
    ard = fnd["ard_relevance"]
    y_pos = np.arange(len(ard))
    shares = [float(a["share_pct"]) for a in ard]
    labels = [a["feature"] for a in ard]
    bars = ax.barh(y_pos, shares, color=["#0284c7", "#0f766e", "#d97706", "#7c3aed"], alpha=0.88)
    ax.set_yticks(y_pos); ax.set_yticklabels(labels)
    ax.invert_yaxis()
    for b, sh, row in zip(bars, shares, ard):
        ax.text(sh + 1.0, b.get_y() + b.get_height() / 2.0, f"{sh:.1f}% (ℓ={row['length_scale_std']:.2f})", va="center", fontsize=7.0)
    ax.set_xlim(0, max(shares) * 1.38)
    ax.set_xlabel("Participación relativa de relevancia ARD (%)")
    ax.set_title("(c) Relevancia espacial vs. fisiográfica (ARD 4D)")
    ax.grid(True, axis="x", linestyle=":", alpha=0.45)
    _show(fig)


# ==============================================================================
# CAP. 4.5 — EQUIVALENCIA GP ↔ KRIGING, TORNEO NLPD, GPC Y LGCP
# ==============================================================================


def table_gp_kriging_equivalence_and_tournament(pid: str = "P1") -> pd.DataFrame:
    """Verificación numérica GP ↔ Kriging y torneo combinado RMSE/NLPD en P1."""
    gp = load_json("surface/surface_gp.json")
    ee = gp["patterns"][pid]["equivalence_and_extensions"]
    rows = []
    for chk in ee["equivalence"]["fixed_param_checks"]:
        rows.append(
            {
                "Comparación / Método": chk["pair"],
                "Parámetros / Pliegue": chk["params_used"],
                "Δ máx. pred. (mm/h)": f"{float(chk['max_abs_diff_pred']):.2e}",
                "Δ máx. std. / RMSE": f"{float(chk['max_abs_diff_std']):.2e}",
                "r / NLPD": f"r={float(chk['pearson_r']):.6f}",
                "Interpretación": "Identidad matemática exacta entre medias y varianzas bajo el diccionario de rangos prácticos (a=√6·ℓ o a=3·ℓ).",
            }
        )
    b5_map = {x["method"]: x for x in ee["cv_tournament"]["spatial_block5"]}
    for r in ee["cv_tournament"]["loocv"]:
        m = r["method"]
        b5 = b5_map[m]
        nlpd_s = f"{float(r['nlpd']):.4f}" if r.get("nlpd") is not None else "n/a"
        rows.append(
            {
                "Comparación / Método": f"Torneo · {m}",
                "Parámetros / Pliegue": "LOOCV / Block5",
                "Δ máx. pred. (mm/h)": f"R²={float(r['r2_cv']):.4f}",
                "Δ máx. std. / RMSE": f"{float(r['rmse']):.4f} / {float(b5['rmse']):.4f}",
                "r / NLPD": f"NLPD={nlpd_s}",
                "Interpretación": (
                    "Kriging clásico WLS conserva ligera ventaja en RMSE cuando domina la tendencia regional."
                    if m.startswith("UK") or m in {"OK", "SK"}
                    else "Proceso Gaussiano exacto optimiza log-verosimilitud marginal y puntuación probabilística NLPD."
                ),
            }
        )
    return pd.DataFrame(rows)


def table_gpc_and_lgcp_summary() -> pd.DataFrame:
    """Resultados de GPC Laplace (>= P75) y LGCP Laplace sobre 775 celdas en las 7 fases."""
    gp = load_json("surface/surface_gp.json")
    rows = []
    for pid in PATTERNS:
        ee = gp["patterns"][pid]["equivalence_and_extensions"]
        s = gp["patterns"][pid]["summary"]
        gpc = ee["gpc"]
        lgcp = ee["lgcp"]
        rows.append(
            {
                "Fase": SHORT_1L[P_IDX[pid]],
                "Umbral P75": round(float(gpc["p75_threshold_mmh"]), 2),
                "GPC AUC": round(float(s["gpc_auc"]), 4),
                "GPC Brier": round(float(gpc["cv_comparison"][0]["brier_score"]), 4),
                "Logit AUC": round(float(gpc["cv_comparison"][1]["auc_roc"]), 4),
                "φ̂ PPM → LGCP": f"{float(s['lgcp_disp_ppm']):.2f} → {float(s['lgcp_disp_gp']):.3f}",
                "Moran PPM → LGCP": f"{float(s['lgcp_moran_ppm']):.3f} → {float(s['lgcp_moran_gp']):.3f}",
                "g.l. ef. Z": round(float(lgcp["effective_df_z"]), 1),
                "Interpretación": (
                    f"GPC supera al logit lineal en discriminación (+{(float(s['gpc_auc'])-float(gpc['cv_comparison'][1]['auc_roc']))*100:.1f} pts AUC); "
                    "LGCP absorbe casi toda la sobredispersión y elimina el agrupamiento residual positivo."
                ),
            }
        )
    return pd.DataFrame(rows)


def fig_gp_kriging_equivalence_and_tournament(pid: str = "P1") -> None:
    """Mapa de diferencia operacional GP(LML) menos KO(WLS) y torneo emparejado RMSE + NLPD."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    gp = load_json("surface/surface_gp.json")
    ee = gp["patterns"][pid]["equivalence_and_extensions"]
    diff_g = ee["equivalence"]["diff_grid"]
    oc = ee["equivalence"]["operational_contrast"]

    fig, axes = plt.subplots(1, 3, figsize=(12.4, 4.3))
    ax = axes[0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    im0 = ax.imshow(_raster_array(diff_g), extent=_raster_extent(diff_g), origin="upper", cmap="RdBu_r", vmin=-2.0, vmax=2.0, alpha=0.9, zorder=3)
    fig.colorbar(im0, ax=ax, shrink=0.78, pad=0.02).set_label("GP(LML) − OK(WLS) (mm/h)")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Contraste operacional GP−OK (r={oc['grid_pearson_r']:.4f})")

    cvt_lo = ee["cv_tournament"]["loocv"]
    cvt_b5 = ee["cv_tournament"]["spatial_block5"]
    methods = [r["method"] for r in cvt_lo]
    y_pos = np.arange(len(methods))
    h = 0.36
    ax = axes[1]
    ax.barh(y_pos - h / 2.0, [float(r["rmse"]) for r in cvt_lo], height=h, color="#0284c7", label="LOOCV")
    ax.barh(y_pos + h / 2.0, [float(r["rmse"]) for r in cvt_b5], height=h, color="#ea580c", label="Block 5-Fold")
    ax.set_yticks(y_pos); ax.set_yticklabels(methods, fontsize=7.0)
    ax.invert_yaxis()
    ax.set_xlim(left=max(0.0, min(float(r["rmse"]) for r in cvt_lo) - 0.5))
    ax.set_xlabel("RMSE (mm/h)")
    ax.set_title(f"(b) Torneo unificado Kriging vs GP ({SHORT_1L[P_IDX[pid]]})")
    ax.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)
    ax.grid(True, axis="x", linestyle=":", alpha=0.45)

    ax = axes[2]
    nlpd_rows = [r for r in cvt_lo if r.get("nlpd") is not None]
    nm = [r["method"] for r in nlpd_rows]
    yp2 = np.arange(len(nm))
    ax.barh(yp2, [float(r["nlpd"]) for r in nlpd_rows], color="#0f766e", alpha=0.88)
    ax.set_yticks(yp2); ax.set_yticklabels(nm, fontsize=7.0)
    ax.invert_yaxis()
    ax.set_xlim(left=max(0.0, min(float(r["nlpd"]) for r in nlpd_rows) - 0.08))
    ax.set_xlabel("NLPD (menor indica mejor calibración)")
    ax.set_title("(c) Puntuación probabilística NLPD (LOOCV)")
    ax.grid(True, axis="x", linestyle=":", alpha=0.45)
    _show(fig)


def fig_gpc_and_lgcp_spatial(pid: str = "P3") -> None:
    """Clasificación Laplace GPC (>= P75), campo latente LGCP sobre 775 celdas y reducción Moran/φ̂."""
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    gp = load_json("surface/surface_gp.json")
    ee = gp["patterns"][pid]["equivalence_and_extensions"]
    gpc = ee["gpc"]
    lgcp = ee["lgcp"]

    fig, axes = plt.subplots(2, 2, figsize=(11.6, 8.2))
    ax = axes[0, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    im0 = ax.imshow(_raster_array(gpc["prob_grid"]), extent=_raster_extent(gpc["prob_grid"]), origin="upper", cmap="YlOrRd", vmin=0.0, vmax=1.0, alpha=0.9, zorder=3)
    fig.colorbar(im0, ax=ax, shrink=0.78, pad=0.02).set_label("P(P_max ≥ P75)")
    _add_scale_bar(ax)
    ax.set_title(f"(a) Probabilidad GPC Laplace ({SHORT_1L[P_IDX[pid]]}, AUC={gp['patterns'][pid]['summary']['gpc_auc']:.4f})")

    ax = axes[0, 1]
    bins = gpc["calibration_bins"]
    ax.plot([0, 1], [0, 1], ls="--", color="#64748b", lw=1.2, label="Calibración perfecta")
    ax.plot([b["pred_mean"] for b in bins], [b["obs_freq"] for b in bins], marker="o", lw=1.9, color="#0284c7", label="GPC Laplace")
    ax.plot([b["pred_mean"] for b in bins], [b["logit_mean"] for b in bins], marker="s", ls=":", lw=1.5, color="#dc2626", label="GLM Logístico lineal")
    ax.set_xlabel("Probabilidad media predicha"); ax.set_ylabel("Frecuencia empírica")
    ax.set_title(f"(b) Curva de calibración de excedencias ({SHORT_1L[P_IDX[pid]]})")
    ax.grid(True, linestyle=":", alpha=0.45)
    ax.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.8)

    ax = axes[1, 0]
    _draw_basemap(ax, bm, ae["dept_polygons"], lw_w=0.9)
    patches = _grid_patches(ae)
    z_arr = np.asarray(lgcp["z_latent"], dtype=float)
    zmax = max(0.5, float(np.max(np.abs(z_arr))))
    pc = PatchCollection(patches, cmap="RdBu_r", edgecolor="#ffffff", linewidth=0.10, zorder=3)
    pc.set_array(z_arr)
    pc.set_clim(-zmax, zmax)
    ax.add_collection(pc)
    fig.colorbar(pc, ax=ax, shrink=0.78, pad=0.02).set_label("Campo latente z(s) en log-intensidad")
    _add_scale_bar(ax)
    ax.set_title(f"(c) Campo gaussiano latente LGCP en 775 celdas ({SHORT_1L[P_IDX[pid]]})")

    ax = axes[1, 1]
    summ = gp["all_datasets_summary"]
    x = np.arange(len(summ))
    w = 0.34
    ax.bar(x - w / 2.0, [float(r["lgcp_moran_ppm"]) for r in summ], width=w, color="#ef4444", alpha=0.85, label="Residual Poisson PPM")
    ax.bar(x + w / 2.0, [float(r["lgcp_moran_gp"]) for r in summ], width=w, color="#0f766e", alpha=0.9, label="Residual LGCP Laplace")
    ax.axhline(0.0, color="#0f172a", lw=1.0)
    ax.set_xticks(x); ax.set_xticklabels(SHORT_1L)
    ax.set_ylabel("I de Moran residual (Queen)")
    ax.set_title("(d) Eliminación de autocorrelación residual: PPM vs LGCP")
    ax.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=6.8)
    _show(fig)
