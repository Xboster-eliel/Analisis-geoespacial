"""Núcleo compartido para el Jupyter Book de tres capítulos (rutas relativas y cartografía)."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = REPO_ROOT / "dashboard" / "data"
PARQUET_PATH = REPO_ROOT / "data" / "processed" / "p4_occupation.parquet"
RAW_CATALOG_PATH = REPO_ROOT / "data" / "climatologia_mcs_2001_2020.parquet"

PATTERNS = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]
SHORT_LABELS = ["P1\nInic.", "P2\nDisip.", "P3\nOcup.", "P4\nMaxPP", "P5\nMaxTb", "P6.1\nMadura", "P6.2\nD>=P90"]
SHORT_1L = ["P1", "P2", "P3", "P4", "P5", "P6.1", "P6.2"]
PHASE_NAMES = {
    "P1": "P1 · Iniciación",
    "P2": "P2 · Disipación",
    "P3": "P3 · Ocupación horaria",
    "P4": "P4 · Máx. precipitación",
    "P5": "P5 · Máx. área nubosa",
    "P6_1": "P6.1 · Fase madura (1/3 ≤ p < 2/3)",
    "P6_2": "P6.2 · Larga duración (D ≥ P90)",
}
P_IDX = {p: i for i, p in enumerate(PATTERNS)}


def configure_style(dpi: int = 175) -> None:
    """Aplica estilo tipográfico minimalista consistente para salidas en línea."""
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.4,
            "axes.titlesize": 9.3,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.2,
            "xtick.labelsize": 7.6,
            "ytick.labelsize": 7.6,
            "legend.fontsize": 7.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": dpi,
            "savefig.dpi": dpi,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


configure_style()


@lru_cache(maxsize=None)
def load_json(rel_path: str) -> dict:
    """Carga un archivo JSON relativo a ``dashboard/data/``."""
    return json.loads((DATA_ROOT / rel_path).read_text(encoding="utf-8"))


def style_table(df: pd.DataFrame, caption: str = "", fmt: dict | None = None, *, scrollable: bool = False):
    """Formatea un DataFrame en tabla HTML minimalista con ajuste limpio de texto."""
    styler = df.style
    if caption:
        styler = styler.set_caption(caption)
    if fmt:
        styler = styler.format(fmt)
    styler = styler.hide(axis="index")
    if scrollable:
        styler = styler.set_table_attributes('style="display:block;overflow-x:auto;max-width:100%;"')
    styler = styler.set_table_styles(
        [
            {
                "selector": "table",
                "props": [
                    ("border-collapse", "collapse"),
                    ("font-size", "0.82rem"),
                    ("margin", "0.75rem 0"),
                    ("width", "100%"),
                ],
            },
            {
                "selector": "th",
                "props": [
                    ("background-color", "#f8fafc"),
                    ("color", "#0f172a"),
                    ("font-weight", "600"),
                    ("border-top", "1.5px solid #0f172a"),
                    ("border-bottom", "1px solid #64748b"),
                    ("padding", "6px 7px"),
                    ("text-align", "left"),
                    ("white-space", "nowrap"),
                ],
            },
            {
                "selector": "td",
                "props": [
                    ("border-bottom", "1px solid #e2e8f0"),
                    ("padding", "5px 7px"),
                    ("color", "#1e293b"),
                    ("vertical-align", "top"),
                ],
            },
            {
                "selector": "caption",
                "props": [
                    ("caption-side", "top"),
                    ("text-align", "left"),
                    ("font-weight", "600"),
                    ("color", "#334155"),
                    ("margin-bottom", "6px"),
                ],
            },
        ]
    )
    if "Interpretación" in df.columns:
        styler = styler.set_properties(
            subset=["Interpretación"],
            **{"min-width": "210px", "max-width": "340px", "white-space": "normal", "line-height": "1.35"},
        )
    return styler


def _draw_basemap(ax: plt.Axes, bm: dict, depts: list[dict] | None = None, lw_w: float = 1.1) -> None:
    for c in bm.get("countries", []):
        for ring in c.get("rings", []):
            arr = np.asarray(ring)
            if len(arr) >= 2:
                ax.fill(arr[:, 0], arr[:, 1], facecolor="#f3f4f6", edgecolor="#cbd5e1", linewidth=0.45, zorder=0)
    if depts:
        for dp in depts:
            for ring in dp.get("rings", []):
                arr = np.asarray(ring)
                if len(arr) >= 2:
                    ax.plot(arr[:, 0], arr[:, 1], color="#94a3b8", linewidth=0.40, zorder=1)
    for line in bm.get("coastline", []):
        arr = np.asarray(line)
        if len(arr) >= 2:
            ax.plot(arr[:, 0], arr[:, 1], color="#475569", linewidth=0.72, zorder=2)
    for ring in bm["window_w"]["rings"]:
        arr = np.asarray(ring)
        if len(arr) >= 2:
            ax.plot(arr[:, 0], arr[:, 1], color="#0f172a", linewidth=lw_w, linestyle="--", zorder=5)
    xmin, ymin, xmax, ymax = bm["view_bounds_km"]
    ax.set_xlim(xmin + 8, xmax - 10)
    ax.set_ylim(ymin + 12, ymax - 12)
    ax.set_aspect("equal")
    ax.set_xlabel("Este EPSG:9377 (km)")
    ax.set_ylabel("Norte EPSG:9377 (km)")


def _add_scale_bar(ax: plt.Axes, x0: float = 4450, y0: float = 1972, length_km: float = 120) -> None:
    ax.plot([x0, x0 + length_km], [y0, y0], color="#0f172a", lw=1.8, zorder=10)
    ax.plot([x0, x0], [y0 - 5, y0 + 5], color="#0f172a", lw=1.1, zorder=10)
    ax.plot([x0 + length_km, x0 + length_km], [y0 - 5, y0 + 5], color="#0f172a", lw=1.1, zorder=10)
    ax.text(
        x0 + length_km / 2,
        y0 + 7,
        f"{int(length_km)} km",
        ha="center",
        va="bottom",
        fontsize=6.6,
        weight="bold",
        color="#0f172a",
        zorder=10,
        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.72),
    )
    nx, ny = 4464, 2595
    ax.annotate(
        "N",
        xy=(nx, ny + 26),
        xytext=(nx, ny - 6),
        ha="center",
        va="center",
        fontsize=7.3,
        fontweight="bold",
        arrowprops=dict(arrowstyle="-|>", color="#0f172a", lw=1.3),
        zorder=10,
    )


def _grid_patches(ae: dict) -> list[Polygon]:
    return [Polygon(gc["rings"][0], closed=True) for gc in ae["grid_cells"]]


def _show(fig: plt.Figure, wspace: float | None = None, hspace: float | None = None) -> None:
    if wspace is not None or hspace is not None:
        fig.subplots_adjust(wspace=wspace or 0.28, hspace=hspace or 0.30)
    fig.tight_layout()
    plt.show()
    plt.close(fig)


# ==============================================================================
# TABLAS Y FIGURAS DEL CAPÍTULO 1 (DOMINIO Y CATÁLOGO)
# ==============================================================================

def load_catalog_bounds() -> pd.DataFrame:
    """Resumen verificado del dominio W y cotas empíricas del catálogo parquet."""
    bm = load_json("basemap_w.json")
    nlc = load_json("areal/normalized_lifecycle.json")
    w_area = bm["window_w"].get("area_km2", 296021.12)
    w_perim = bm["window_w"].get("perimeter_km", 2189.80)
    rows = [
        (
            "Dominio de estudio W",
            "Área y perímetro proyectados en EPSG:9377",
            f"{w_area:,.2f} km² · |∂W| = {w_perim:,.2f} km",
            "Marco cartesiano métrico sin distorsión ecuatorial.",
        ),
        (
            "Partición areal combinada",
            "Malla regular cuadrada y zonificación GADM 4.1",
            "N_cel = 775 (20×20 km) · N_dep = 24 unidades",
            "Base fija para comparar procesos puntuales vs. areales.",
        ),
        (
            "Catálogo satelital",
            "Trayectorias MCS independientes y pasos horarios (2001–2020)",
            f"{nlc['n_tracks']:,} trayectorias · {nlc['n_total_steps']:,} pasos",
            "Muestra completa verificada bajo ATRACKCS.",
        ),
    ]
    if PARQUET_PATH.is_file():
        df = pd.read_parquet(PARQUET_PATH, columns=["track_id", "total_duration", "area_tb"])
        trk = df.groupby("track_id", as_index=False)["total_duration"].first()
        rows.append(
            (
                "Duración absoluta D",
                "Rango, mediana por trayectoria y percentil P90 (P6.2)",
                f"{int(trk['total_duration'].min())}–{int(trk['total_duration'].max())} h · med. {trk['total_duration'].median():.0f} h · P90 = {trk['total_duration'].quantile(0.9):.0f} h",
                "La cohorte P6.2 (D ≥ 15 h) aísla 1,212 sistemas longevos.",
            )
        )
        rows.append(
            (
                "Área de escudo frío (area_tb)",
                "Rango físico observado en los 108,484 pasos horarios",
                f"{df['area_tb'].min():,.1f}–{df['area_tb'].max():,.1f} km²",
                "Abarca desde núcleos de 2,000 km² hasta escudos sinópticos.",
            )
        )
    return pd.DataFrame(rows, columns=["Dimensión", "Especificación", "Valor verificado", "Interpretación"])


def table_catalog_head10() -> pd.DataFrame:
    """Muestra las primeras 10 filas reales del inventario MCS (.parquet) con sus 25 columnas."""
    df_raw = pd.read_parquet(RAW_CATALOG_PATH)
    assert df_raw.shape[1] == 25, f"Se esperaban 25 columnas en {RAW_CATALOG_PATH}, se hallaron {df_raw.shape[1]}"
    df = df_raw.head(10).copy()
    if "geometry" in df.columns:
        df["geometry"] = df["geometry"].astype(str).map(lambda s: s[:40] + "…" if len(s) > 40 else s)
    if "centroids" in df.columns:
        df["centroids"] = df["centroids"].astype(str).map(lambda s: s[:32] + "…" if len(s) > 32 else s)
    if "id_xmax" in df.columns:
        df["id_xmax"] = df["id_xmax"].astype(str).map(lambda s: s[:30] + "…" if len(s) > 30 else s)
    for col in df.select_dtypes(include=["float64", "float32"]).columns:
        df[col] = df[col].round(4)
    return df


def table_catalog_dictionary() -> pd.DataFrame:
    """Diccionario descriptivo completo de las 25 columnas de climatologia_mcs_2001_2020.parquet."""
    rows = [
        ("track_id", "str", "UUID", "Identificador", "Identificador único de la trayectoria convectiva continua.", "Agrupa pasos horarios en P1–P6.2 y controles por sistema."),
        ("polygon_id", "str", "UUID", "Identificador", "Identificador único del escudo nuboso frío en un instante t.", "Llave primaria por fila para enlazar geometría y atributos."),
        ("time", "str", "UTC (AAAA-MM-DD HH:MM:SS)", "Temporal", "Marca temporal horaria de la imagen satelital combinada.", "Construye ciclo diurno, estacional y progreso normalizado p."),
        ("geometry", "WKT Polygon", "grados WGS84 (EPSG:4326)", "Geometría areal", "Envolvente convexa (convex hull) del escudo nuboso Tb ≤ 225 K.", "Base geométrica de Soporte II al proyectarse a EPSG:9377."),
        ("area_tb", "float64", "km²", "Extensiva térmica", "Área total del escudo nuboso frío con Tb ≤ 225 K (mín. 2,000 km²).", "Mide tamaño del sistema; define la muestra de pico areal P5."),
        ("tb_overshoot", "bool", "booleano", "Indicador térmico", "Indicador de sobreimpulso térmico en el escudo nuboso (casi constante en el catálogo: 108,483 True / 1 False).", "Bandera térmica del catálogo original; sin contraste discriminante por constancia."),
        ("pp_10rate", "bool", "booleano", "Indicador pluvial", "Presencia de tasa de lluvia convectiva ≥ 10 mm/h dentro del escudo.", "Define objetivos logísticos intensos y análisis bivariados."),
        ("volumen_mean_pp", "float64", "m³ h⁻¹", "Extensiva pluvial", "Caudal volumétrico medio de lluvia integrado sobre el escudo.", "Resume la descarga hídrica promedio del sistema completo."),
        ("volumen_max_pp", "float64", "m³ h⁻¹", "Extensiva pluvial", "Volumen máximo horario precipitado bajo la envolvente convectiva.", "Métrica de magnitud integrada dependiente del área nubosa."),
        ("mean_pp", "float64", "mm h⁻¹", "Intensiva pluvial", "Tasa media de precipitación asociada al sistema dentro de la envolvente (42.7 % de pasos < 2.0 mm h⁻¹; numéricamente igual a mean_pp_above_rate).", "Evalúa intensidad promedio por evento independientemente del tamaño del yunque."),
        ("max_pp", "float64", "mm h⁻¹", "Intensiva pluvial", "Intensidad máxima puntual IMERG dentro del escudo nuboso (pico local).", "Define P4, Kriging A2.2 y severidad areal mean_max_pp."),
        ("id_xmax", "str", "lon,lat separados por |", "Localización pico", "Coordenada(s) del píxel IMERG (0.1°×0.1°) donde ocurre max_pp.", "Ubica el valor físico de max_pp; soporta múltiples píxeles si hay empate."),
        ("n_xmax_pixels", "float64", "conteo entero", "Localización pico", "Número de píxeles IMERG que comparten exactamente el máximo max_pp (hasta 97 en escudos secos y 4 en pasos lluviosos).", "Identifica empates (630 pasos totales, 522 con lluvia positiva) sin diluir max_pp (A2.2)."),
        ("mean_pp_above_rate", "float64", "mm h⁻¹", "Intensiva pluvial", "Campo auxiliar numéricamente idéntico registro a registro a mean_pp en la versión consolidada del catálogo (diferencia máxima 0.0).", "Redundante con mean_pp; se conserva por correspondencia con el esquema original."),
        ("hvy_prec_frac", "float64", "razón adimensional (máx. 1.3038)", "Intensiva pluvial", "Razón asociada a precipitación intensa dentro del objeto (alcanza hasta 1.3038, por lo que no se acota estrictamente a [0, 1]).", "Caracteriza la concentración de lluvia intensa respecto al resto del objeto."),
        ("centroids", "WKT Point", "grados WGS84", "Geometría puntual", "Centroide geométrico del escudo frío reportado por el rastreo ATRACKCS.", "Materia prima de todos los análisis puntuales en Soporte I (Cap. 2)."),
        ("distance_c", "float64", "km", "Cinemática", "Desplazamiento del centroide entre el paso t−1 y el paso t.", "Cuantifica velocidad instantánea y saltos de trayectoria."),
        ("direction", "float64", "grados [0, 360)", "Cinemática", "Rumbo azimutal del vector de desplazamiento entre pasos sucesivos.", "Describe trayectorias preferentes hacia Pacífico, Caribe o Andes."),
        ("u", "float64", "adimensional (vector unitario, u²+v²=1)", "Cinemática", "Componente zonal unitaria del vector de dirección del desplazamiento (normalizada, √(u²+v²)=1).", "Base direccional normalizada para dinámica atmosférica en el Artículo A."),
        ("v", "float64", "adimensional (vector unitario, u²+v²=1)", "Cinemática", "Componente meridional unitaria del vector de dirección del desplazamiento (normalizada, √(u²+v²)=1).", "Completa el vector unitario de propagación (u, v) del sistema."),
        ("total_duration", "int64", "horas (h)", "Ciclo de vida", "Número de pasos horarios acumulados de la trayectoria j (duración inclusiva ≥ 6 h; lapso entre extremos T_j = t_{j,n}−t_{j,1} ≥ 5 h).", "Permite normalizar p_{j,i} y aislar sistemas longevos P6.2 (≥ 15 h)."),
        ("total_distance", "float64", "km", "Ciclo de vida", "Recorrido acumulado total del centroide durante la vida del sistema.", "Distingue sistemas cuasi-estacionarios de complejos propagantes."),
        ("mean_velocity", "float64", "km h⁻¹", "Ciclo de vida", "Velocidad media de propagación calculada sobre la trayectoria completa.", "Parametriza advección media frente a circulaciones orográficas."),
        ("year_source", "int64", "año (2001–2020)", "Procedencia", "Año del bloque anual original procesado en ATRACKCS.", "Permite promedios anuales Ec. (A8) y control interanual."),
        ("source_file", "str", "nombre de archivo", "Procedencia", "Archivo origen anual/mensual del catálogo consolidado.", "Respalda verificación de origen y control de bordes de lote."),
    ]
    return pd.DataFrame(rows, columns=["Columna", "Tipo", "Unidad", "Categoría", "Descripción física y operativa", "Uso en el estudio"])


def table_catalog_geometry() -> pd.DataFrame:
    """Síntesis del catálogo y geometría de envolventes CCS (P1–P6.2)."""
    cat = {d["id"]: d for d in load_json("parametric/catalog.json")["datasets"]}
    ae = load_json("areal/areal_exploratory.json")
    ae_sum = {r["dataset"]: r for r in ae["all_datasets_summary"]}
    interps = {
        "P1": "Escudos iniciales compactos (~4.2 mil km²); intersección media acotada a 2.76 unidades.",
        "P2": "Envolvente residual ~1.45× mayor que en génesis tras decaimiento estratiforme.",
        "P3": "Integra todo el ciclo horario; cubre 92.23 celdas y 5.10 unidades por paso.",
        "P4": "Máximo umbral P90 de lluvia (52.45 mm/h) previo al pico horizontal del yunque.",
        "P5": "Expansión horizontal máxima (~31.95 mil km²; 7.55× frente a P1) y alcance de 6.97 unidades.",
        "P6_1": "Etapa madura normalizada (1/3 ≤ p < 2/3): alta cobertura continua (123.47 celdas/CCS).",
        "P6_2": "Sistemas longevos (1,212 trayectorias, D ≥ 15 h): mayor mediana CCS (32.51 mil km²).",
    }
    rows = []
    for p in PATTERNS:
        c = cat[p]
        ms = ae["patterns"][p]["choropleth"]["mask_stats"]
        aes = ae_sum[p]
        rows.append(
            {
                "Fase": PHASE_NAMES[p],
                "Eventos": int(c["n_points"]),
                "Trayectorias": int(c["n_tracks"]),
                "P90 (mm/h)": round(float(ae["patterns"][p]["meta"]["p90_thr"]), 2),
                "Mediana CCS (km²)": round(float(ms["median_area_km2"]), 1),
                "RIC CCS (km²)": f"{ms['q25_area_km2']:,.1f}–{ms['q75_area_km2']:,.1f}",
                "Celdas/CCS": round(float(ms["avg_cells_per_mask"]), 2),
                "Unid./CCS": round(float(ms["avg_depts_per_mask"]), 2),
                "GADF": round(float(aes["gadf_fisher_grid"]), 4),
                "Interpretación": interps[p],
            }
        )
    return pd.DataFrame(rows)


def fig_domain_and_ccs_expansion() -> None:
    bm, ae = load_json("basemap_w.json"), load_json("areal/areal_exploratory.json")
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.0), gridspec_kw={"width_ratios": [1.14, 1.0]})
    ax = axes[0]
    _draw_basemap(ax, bm, ae["dept_polygons"])
    ax.add_collection(
        PatchCollection(_grid_patches(ae), facecolor="none", edgecolor="#94a3b8", linewidth=0.22, alpha=0.55, zorder=3)
    )
    for sm in ae["patterns"]["P5"]["choropleth"]["sample_masks"][:3]:
        for ring in sm["rings"]:
            arr = np.asarray(ring)
            ax.fill(arr[:, 0], arr[:, 1], facecolor="#f59e0b", alpha=0.20, edgecolor="#b45309", linewidth=0.9, zorder=4)
    for sm in ae["patterns"]["P1"]["choropleth"]["sample_masks"][:4]:
        for ring in sm["rings"]:
            arr = np.asarray(ring)
            ax.fill(arr[:, 0], arr[:, 1], facecolor="#2563eb", alpha=0.35, edgecolor="#1d4ed8", linewidth=0.95, zorder=4.5)
    ax.plot([], [], color="#0f172a", ls="--", lw=1.2, label="Ventana de estudio W (296,021.1 km²)")
    ax.fill([], [], facecolor="#2563eb", alpha=0.35, edgecolor="#1d4ed8", label="Envolventes convexas CCS en P1 (iniciación)")
    ax.fill([], [], facecolor="#f59e0b", alpha=0.22, edgecolor="#b45309", label="Envolventes convexas CCS en P5 (máx. área)")
    _add_scale_bar(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), frameon=True, facecolor="white", fontsize=7.0)
    ax.set_title("(a) Dominio W, malla 20×20 km (n=775) y envolventes CCS")

    ax2 = axes[1]
    q25, med, q75, cells_avg = [], [], [], []
    for p in PATTERNS:
        ms = ae["patterns"][p]["choropleth"]["mask_stats"]
        q25.append(ms["q25_area_km2"] / 1000.0)
        med.append(ms["median_area_km2"] / 1000.0)
        q75.append(ms["q75_area_km2"] / 1000.0)
        cells_avg.append(ms["avg_cells_per_mask"])
    x = np.arange(len(PATTERNS))
    med_arr = np.array(med)
    yerr = np.vstack([med_arr - np.array(q25), np.array(q75) - med_arr])
    ax2.bar(x, med_arr, width=0.56, color="#2563eb", alpha=0.82, edgecolor="#1e3a8a", label="Área mediana CCS (×10³ km²) + RIC")
    ax2.errorbar(x, med_arr, yerr=yerr, fmt="none", ecolor="#0f172a", capsize=3.5, lw=1.2)
    for xi, m_val in zip(x, med_arr):
        if m_val > 10:
            ax2.text(xi, m_val * 0.45, f"{m_val:.1f}", ha="center", va="center", fontsize=6.9, color="white", fontweight="bold")
        elif xi == 0:
            ax2.text(xi, m_val + yerr[1, xi] + 7.2, f"{m_val:.1f}", ha="center", va="bottom", fontsize=6.9, color="#1e3a8a", fontweight="bold")
        else:
            ax2.text(xi, m_val + yerr[1, xi] + 3.0, f"{m_val:.1f}", ha="center", va="bottom", fontsize=6.9, color="#1e3a8a", fontweight="bold")
    ax2.set_xticks(x); ax2.set_xticklabels(SHORT_LABELS)
    ax2.set_ylabel("Área de envolvente convexa CCS (×10³ km²)")
    ax2.set_ylim(0, max(q75) * 1.20)
    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.plot(x, cells_avg, color="#b45309", marker="o", lw=2.0, markersize=5.2, label="Celdas medias por envolvente CCS")
    ax2_r.set_ylabel("Celdas promedio de 20×20 km intersectadas", color="#b45309")
    ax2_r.tick_params(axis="y", labelcolor="#b45309")
    ax2_r.set_ylim(0, max(cells_avg) * 1.22)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, facecolor="white", fontsize=6.8)
    ax2.set_title("(b) Expansión del escudo nuboso frío (CCS)")
    _show(fig)
