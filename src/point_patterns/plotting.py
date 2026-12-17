"""Publication-grade offline Spanish scientific cartography & figures (EPSG:9377)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np
import pandas as pd
import rasterio
from shapely import affinity

from point_patterns.config import AnalysisConfig, load_config


def _configure_matplotlib() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "savefig.dpi": 300,
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "legend.fontsize": 8.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def _save_all_formats(fig: plt.Figure, out_dir: Path, fig_id: str) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_p = out_dir / f"{fig_id}.png"
    svg_p = out_dir / f"{fig_id}.svg"
    pdf_p = out_dir / f"{fig_id}.pdf"
    fig.savefig(png_p, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(svg_p, bbox_inches="tight", facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {
        "png_path": f"outputs/part_01/figures/{fig_id}.png",
        "svg_path": f"outputs/part_01/figures/{fig_id}.svg",
        "pdf_path": f"outputs/part_01/figures/{fig_id}.pdf",
    }


def _load_basemap_and_window_km(cfg: AnalysisConfig) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, gpd.GeoDataFrame | None]:
    bm_path = cfg.processed_dir / "basemap_nwsa.gpkg"
    w_path = cfg.processed_dir / "window_w.gpkg"
    w_m = gpd.read_file(w_path)
    w_km = w_m.copy()
    w_km["geometry"] = [affinity.scale(g, xfact=0.001, yfact=0.001, origin=(0.0, 0.0)) for g in w_m.geometry]

    c_km = gpd.GeoDataFrame()
    coast_km = None
    if bm_path.is_file():
        c_m = gpd.read_file(bm_path, layer="countries")
        c_km = c_m.copy()
        c_km["geometry"] = [affinity.scale(g, xfact=0.001, yfact=0.001, origin=(0.0, 0.0)) for g in c_m.geometry]
        try:
            co_m = gpd.read_file(bm_path, layer="coastline")
            coast_km = co_m.copy()
            coast_km["geometry"] = [affinity.scale(g, xfact=0.001, yfact=0.001, origin=(0.0, 0.0)) for g in co_m.geometry]
        except Exception:
            coast_km = None
    return w_km, c_km, coast_km


def _plot_basemap_km(ax: plt.Axes, w_km: gpd.GeoDataFrame, countries_km: gpd.GeoDataFrame, pad_km: float = 35.0) -> tuple[list[float], list[float]]:
    if len(countries_km) > 0:
        countries_km.plot(ax=ax, color="#f4f3ee", edgecolor="#9e9b93", linewidth=0.65, zorder=1)
    w_km.boundary.plot(ax=ax, color="#1d3557", linewidth=1.35, linestyle="-", zorder=4, label="Ventana W")
    minx, miny, maxx, maxy = w_km.total_bounds
    xlim = [float(minx - pad_km), float(maxx + pad_km)]
    ylim = [float(miny - pad_km), float(maxy + pad_km)]
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_aspect("equal")
    ax.grid(True, linestyle=":", linewidth=0.5, alpha=0.45)
    return xlim, ylim


def _read_raster_km(tif_path: Path) -> tuple[np.ndarray, list[float]]:
    with rasterio.open(tif_path) as src:
        arr = src.read(1).astype(np.float64)
        b = src.bounds
        # Rasterio GeoTIFFs written in EPSG:9377 meters -> convert extent to km
        extent = [b.left / 1000.0, b.right / 1000.0, b.bottom / 1000.0, b.top / 1000.0]
    return arr, extent


def _meta_entry(
    fig_id: str,
    title_es: str,
    paths: dict[str, str],
    units: str,
    panel_group: str = "single",
    panels: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "figure_id": fig_id,
        "title_es": title_es,
        **paths,
        "dpi": 300,
        "language": "es",
        "crs": "EPSG:9377",
        "units": units,
        "panel_group": panel_group,
        "panels": panels or [],
    }


def run_m6_plotting(cfg: AnalysisConfig) -> dict[str, Any]:
    """Generate all 9 Spanish Part 1 figures cleanly offline and export figure_metadata.json."""
    _configure_matplotlib()
    fig_dir = cfg.figures_dir
    fig_dir.mkdir(parents=True, exist_ok=True)

    w_km, countries_km, _ = _load_basemap_and_window_km(cfg)
    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")

    meta_list: list[dict[str, Any]] = []
    source_note = "CRS: EPSG:9377 (MAGNA-SIRGAS Origen Nacional) | Ventana W = 296,021 km² | Fuente: ATRACKCS (2001–2020)"

    # 1. fig01_dominio_ventana_w
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), sharex=True, sharey=True)
    xlim, ylim = _plot_basemap_km(axes[0], w_km, countries_km)
    axes[0].scatter(p1["x_km"], p1["y_km"], s=2.2, alpha=0.35, color="#1b6ca8", label="Iniciación P1 (n=11,531)", zorder=2)
    axes[0].set_title("Patrón P1: Iniciación de sistemas")
    axes[0].set_xlabel("Coordenada Este [km]")
    axes[0].set_ylabel("Coordenada Norte [km]")
    axes[0].legend(loc="upper right", frameon=True)

    _plot_basemap_km(axes[1], w_km, countries_km)
    axes[1].hexbin(p4["x_km"], p4["y_km"], gridsize=45, cmap="YlOrRd", mincnt=1, zorder=2, alpha=0.85)
    axes[1].set_title("Patrón P4: Ocupación horaria acumulada (n=108,484)")
    axes[1].set_xlabel("Coordenada Este [km]")
    axes[1].set_ylabel("Coordenada Norte [km]")
    fig.suptitle("Dominio de observación W y distribución espacial de sistemas convectivos", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig01_dominio_ventana_w")
    meta_list.append(_meta_entry("fig01_dominio_ventana_w", "Dominio W y patrones P1/P4", paths, "km; conteo", "comparativo_dominio", [
        {"panel_id": "P1", "xlim_km": xlim, "ylim_km": ylim},
        {"panel_id": "P4", "xlim_km": xlim, "ylim_km": ylim},
    ]))

    # 2. fig02_centrografia_sde
    cent_df = pd.read_csv(cfg.tables_dir / "centrography_summary.csv")
    shift_df = pd.read_csv(cfg.tables_dir / "centrography_temporal_shifts.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4))
    _plot_basemap_km(axes[0], w_km, countries_km)
    palette = {"P1": "#1b6ca8", "P2": "#d62828", "P3": "#2a9d8f", "P4": "#6c757d"}
    for _, r in cent_df[cent_df["pattern"].isin(["P1", "P2", "P3"])].iterrows():
        pat = str(r["pattern"])
        col = palette[pat]
        axes[0].scatter([r["mean_x_km"]], [r["mean_y_km"]], color=col, s=55, zorder=5, label=f"Centro medio {pat}")
        axes[0].scatter([r["median_x_km"]], [r["median_y_km"]], color=col, marker="^", s=45, zorder=5)
        ell = Ellipse(
            xy=(float(r["mean_x_km"]), float(r["mean_y_km"])),
            width=2.0 * float(r["sde_major_km"]),
            height=2.0 * float(r["sde_minor_km"]),
            angle=float(r["sde_angle_deg"]),
            edgecolor=col, facecolor="none", linewidth=1.6, linestyle="--", zorder=4,
        )
        axes[0].add_patch(ell)
    axes[0].set_title("Centros medios, medianas y elipses desviacionales (SDE)")
    axes[0].set_xlabel("Coordenada Este [km]")
    axes[0].set_ylabel("Coordenada Norte [km]")
    axes[0].legend(loc="lower left", frameon=True)

    p1_sh = shift_df[(shift_df["pattern"] == "P1") & (shift_df["stratum"].isin(["estacion_DEF", "estacion_MAM", "estacion_JJA", "estacion_SON", "diurno_dia_06_17", "diurno_noche_18_05"]))]
    axes[1].barh(p1_sh["stratum"], p1_sh["std_distance_km"], color="#457b9d")
    axes[1].set_title("Distancia estándar en P1 por estrato estacional y diurno")
    axes[1].set_xlabel("Distancia estándar [km]")
    axes[1].set_ylabel("Estrato temporal (UTC-5)")
    fig.suptitle("Centrografía del ciclo de vida convectivo y desplazamientos temporales", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig02_centrografia_sde")
    meta_list.append(_meta_entry("fig02_centrografia_sde", "Centrografía y SDE", paths, "km"))

    # 3. fig03_cuadrantes_maup
    sq_gdf = gpd.read_file(cfg.geospatial_dir / "quadrat_p1_square_50km.gpkg")
    hx_gdf = gpd.read_file(cfg.geospatial_dir / "quadrat_p1_hex_50km.gpkg")
    sq_km = sq_gdf.copy(); sq_km["geometry"] = [affinity.scale(g, 0.001, 0.001, origin=(0, 0)) for g in sq_gdf.geometry]
    hx_km = hx_gdf.copy(); hx_km["geometry"] = [affinity.scale(g, 0.001, 0.001, origin=(0, 0)) for g in hx_gdf.geometry]
    q_vmax = float(max(sq_km["intensity_km2"].max(), hx_km["intensity_km2"].max()))

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.4), sharex=True, sharey=True)
    xlim, ylim = _plot_basemap_km(axes[0], w_km, countries_km)
    sq_km.plot(column="intensity_km2", ax=axes[0], cmap="viridis", vmin=0.0, vmax=q_vmax, edgecolor="white", linewidth=0.35, alpha=0.88, zorder=2)
    axes[0].set_title("Cuadrantes cuadrados recortados a W (50 km)")
    axes[0].set_xlabel("Coordenada Este [km]")
    axes[0].set_ylabel("Coordenada Norte [km]")

    _plot_basemap_km(axes[1], w_km, countries_km)
    hx_km.plot(column="intensity_km2", ax=axes[1], cmap="viridis", vmin=0.0, vmax=q_vmax, edgecolor="white", linewidth=0.35, alpha=0.88, zorder=2, legend=True, legend_kwds={"label": "Intensidad por celda [eventos/km²]"})
    axes[1].set_title("Cuadrantes hexagonales recortados a W (50 km)")
    axes[1].set_xlabel("Coordenada Este [km]")
    axes[1].set_ylabel("Coordenada Norte [km]")
    fig.suptitle("Análisis por cuadrantes ponderado por área parcial e invariancia MAUP", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig03_cuadrantes_maup")
    meta_list.append(_meta_entry("fig03_cuadrantes_maup", "Cuadrantes cuadrado vs hexagonal 50 km", paths, "eventos/km2", "comparativo_cuadrantes", [
        {"panel_id": "cuadrado_50km", "vmin": 0.0, "vmax": q_vmax, "xlim_km": xlim, "ylim_km": ylim},
        {"panel_id": "hexagonal_50km", "vmin": 0.0, "vmax": q_vmax, "xlim_km": xlim, "ylim_km": ylim},
    ]))

    # 4. fig04_kde_comparativo (identical vmin/vmax and xlim/ylim across P1, P2, P3!)
    k1, ext1 = _read_raster_km(cfg.geospatial_dir / "kde_intensity_p1.tif")
    k2, ext2 = _read_raster_km(cfg.geospatial_dir / "kde_intensity_p2.tif")
    k3, ext3 = _read_raster_km(cfg.geospatial_dir / "kde_intensity_p3.tif")
    kde_vmin = 0.0
    kde_vmax = float(max(np.nanpercentile(k1, 99.5), np.nanpercentile(k2, 99.5), np.nanpercentile(k3, 99.5)))

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 5.2), sharex=True, sharey=True)
    panel_meta_kde = []
    for ax, arr, ext, label_p in zip(
        axes,
        (k1, k2, k3),
        (ext1, ext2, ext3),
        ("P1: Iniciación", "P2: Disipación", "P3: Máxima precipitación"),
    ):
        pxlim, pylim = _plot_basemap_km(ax, w_km, countries_km)
        im = ax.imshow(arr, extent=ext, origin="upper", cmap="inferno", vmin=kde_vmin, vmax=kde_vmax, zorder=2, alpha=0.9)
        ax.set_title(label_p)
        ax.set_xlabel("Coordenada Este [km]")
        panel_meta_kde.append({"panel_id": label_p, "vmin": kde_vmin, "vmax": kde_vmax, "xlim_km": pxlim, "ylim_km": pylim})
    axes[0].set_ylabel("Coordenada Norte [km]")
    cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.86, pad=0.02)
    cbar.set_label("Intensidad KDE acotada [eventos/km²]")
    fig.suptitle("Comparación homogénea de intensidad espacial por kernel (h = 25 km, corrección Diggle)", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig04_kde_comparativo")
    meta_list.append(_meta_entry("fig04_kde_comparativo", "KDE comparativo P1-P3", paths, "eventos/km2", "comparativo_kde", panel_meta_kde))

    # 5. fig05_vecino_cercano_p4
    nn_df_all = pd.read_csv(cfg.tables_dir / "nearest_neighbor_summary.csv")
    nn_df = nn_df_all[nn_df_all["pattern"].isin(["P1", "P2", "P3", "P4"])].copy()
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.8))
    pats = nn_df["pattern"].tolist()
    x_pos = np.arange(len(pats))
    axes[0].bar(x_pos - 0.18, nn_df["mean_d1_km"], width=0.35, label="Media d₁ observada [km]", color="#1b6ca8")
    axes[0].bar(x_pos + 0.18, nn_df["expected_d1_donnelly_km"], width=0.35, label="Esperada CSR (Donnelly) [km]", color="#e76f51")
    axes[0].set_xticks(x_pos); axes[0].set_xticklabels(pats)
    axes[0].set_xlabel("Conjunto puntual")
    axes[0].set_ylabel("Distancia al vecino más cercano [km]")
    axes[0].set_title("Distancia media observada vs. esperada bajo CSR")
    axes[0].legend(frameon=True)

    axes[1].bar(pats, nn_df["clark_evans_R"], color=["#1b6ca8", "#2a9d8f", "#e9c46a", "#d62828"])
    axes[1].axhline(1.0, color="#222222", linestyle="--", linewidth=1.1, label="Referencia CSR (R = 1)")
    axes[1].set_xlabel("Conjunto puntual")
    axes[1].set_ylabel("Índice de Clark–Evans R (Donnelly)")
    axes[1].set_title("Efecto de la pseudorreplicación en P4 sobre el índice R")
    axes[1].legend(frameon=True)
    fig.suptitle("Análisis de vecinos más cercanos y control de dependencia intra-trayectoria", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig05_vecino_cercano_p4")
    meta_list.append(_meta_entry("fig05_vecino_cercano_p4", "Vecino más cercano y pseudorreplicación P4", paths, "km; adimensional"))

    # 6. fig06_segundo_orden_hom_inhom
    so_df = pd.read_csv(cfg.tables_dir / "second_order_curves.csv")
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.2))
    p1_g = so_df[(so_df["pattern"] == "P1") & (so_df["function"] == "G") & (so_df["edge_correction"] == "km")]
    p1_f = so_df[(so_df["pattern"] == "P1") & (so_df["function"] == "F") & (so_df["edge_correction"] == "km")]
    axes[0, 0].plot(p1_g["r_km"], p1_g["obs"], color="#1b6ca8", label="G(r) observada (KM)")
    axes[0, 0].plot(p1_g["r_km"], p1_g["theo"], color="#1b6ca8", linestyle="--", label="G_CSR(r)")
    axes[0, 0].plot(p1_f["r_km"], p1_f["obs"], color="#d62828", label="F(r) espacio vacío (KM)")
    axes[0, 0].set_title("Funciones de distancia G(r) y F(r) en P1")
    axes[0, 0].set_xlabel("Radio r [km]"); axes[0, 0].set_ylabel("Probabilidad acumulada")
    axes[0, 0].legend(frameon=True)

    for ax, pat, col in ((axes[0, 1], "P1", "#1b6ca8"), (axes[1, 0], "P2", "#d62828")):
        sub_l = so_df[(so_df["pattern"] == pat) & (so_df["function"] == "L") & (so_df["edge_correction"] == "border")]
        ax.fill_between(sub_l["r_km"], sub_l["lo"] - sub_l["r_km"], sub_l["hi"] - sub_l["r_km"], color="#adb5bd", alpha=0.45, label="Envolvente global 95 % CSR")
        ax.plot(sub_l["r_km"], sub_l["obs"] - sub_l["r_km"], color=col, linewidth=1.8, label=f"L(r) - r ({pat})")
        ax.axhline(0.0, color="#222222", linestyle="--", linewidth=0.9)
        ax.set_title(f"Función L(r) - r homogénea en {pat} (M = 999)")
        ax.set_xlabel("Radio r [km]"); ax.set_ylabel("L(r) - r [km]")
        ax.legend(frameon=True)

    p1_linh = so_df[(so_df["pattern"] == "P1") & (so_df["function"] == "Linhom") & (so_df["edge_correction"] == "border")]
    axes[1, 1].fill_between(p1_linh["r_km"], p1_linh["lo"] - p1_linh["r_km"], p1_linh["hi"] - p1_linh["r_km"], color="#a8dadc", alpha=0.5, label="Envolvente global 95 % IPP")
    axes[1, 1].plot(p1_linh["r_km"], p1_linh["obs"] - p1_linh["r_km"], color="#1d3557", linewidth=1.8, label="L_inhom(r) - r (P1)")
    axes[1, 1].axhline(0.0, color="#222222", linestyle="--", linewidth=0.9)
    axes[1, 1].set_title("Función L_inhom(r) - r bajo modelo nulo IPP en P1")
    axes[1, 1].set_xlabel("Radio r [km]"); axes[1, 1].set_ylabel("L_inhom(r) - r [km]")
    axes[1, 1].legend(frameon=True)
    fig.suptitle("Estadísticos de segundo orden con corrección de borde y envolventes globales (GET)", y=0.99)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig06_segundo_orden_hom_inhom")
    meta_list.append(_meta_entry("fig06_segundo_orden_hom_inhom", "Segundo orden homogéneo e inhomogéneo", paths, "km"))

    # 7. fig07_patrones_marcados_kcross
    mf_df = pd.read_csv(cfg.tables_dir / "mark_functions.csv")
    cf_df = pd.read_csv(cfg.tables_dir / "cross_type_functions.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    mc_pp = mf_df[(mf_df["pattern"] == "P3") & (mf_df["mark_col"] == "max_pp") & (mf_df["function"] == "markcorr") & (mf_df["edge_correction"] == "translate")]
    mc_ar = mf_df[(mf_df["pattern"] == "P3") & (mf_df["mark_col"] == "area_tb") & (mf_df["function"] == "markcorr") & (mf_df["edge_correction"] == "translate")]
    axes[0].plot(mc_pp["r_km"], mc_pp["obs"], color="#d62828", label="k_mm(r) precipitación máx. (P3)")
    axes[0].plot(mc_ar["r_km"], mc_ar["obs"], color="#1b6ca8", label="k_mm(r) área nubosa (P3)")
    axes[0].axhline(1.0, color="#222222", linestyle="--", label="Independencia de marcas (k_mm = 1)")
    axes[0].set_title("Función de correlación de marcas k_mm(r) en P3")
    axes[0].set_xlabel("Radio métrico r [km]"); axes[0].set_ylabel("k_mm(r) normalizada")
    axes[0].legend(frameon=True)

    lc_p1 = cf_df[(cf_df["pattern"] == "P1") & (cf_df["mark_col"] == "pp_10rate") & (cf_df["function"] == "Lcross") & (cf_df["edge_correction"] == "translate")]
    lc_p3 = cf_df[(cf_df["pattern"] == "P3") & (cf_df["mark_col"] == "pp_10rate") & (cf_df["function"] == "Lcross") & (cf_df["edge_correction"] == "translate")]
    axes[1].plot(lc_p1["r_km"], lc_p1["obs"] - lc_p1["r_km"], color="#1b6ca8", label="L_cross(r) - r en P1 (pp_10rate)")
    axes[1].plot(lc_p3["r_km"], lc_p3["obs"] - lc_p3["r_km"], color="#2a9d8f", label="L_cross(r) - r en P3 (pp_10rate)")
    axes[1].axhline(0.0, color="#222222", linestyle="--", label="Etiquetado aleatorio (H0)")
    axes[1].set_title("Segregación espacial bivariada entre sistemas >=10 y <10 mm/h")
    axes[1].set_xlabel("Radio métrico r [km]"); axes[1].set_ylabel("L_cross(r) - r [km]")
    axes[1].legend(frameon=True)
    fig.suptitle("Dependencia espacial de marcas físicas y patrones bivariados", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig07_patrones_marcados_kcross")
    meta_list.append(_meta_entry("fig07_patrones_marcados_kcross", "Correlación de marcas y Kcross/Lcross", paths, "adimensional; km"))

    # 8. fig08_dbscan_estabilidad
    d1 = pd.read_csv(cfg.tables_dir / "dbscan_p1_assignments.csv")
    d2 = pd.read_csv(cfg.tables_dir / "dbscan_p2_assignments.csv")
    d3 = pd.read_csv(cfg.tables_dir / "dbscan_p3_assignments.csv")
    kd_df = pd.read_csv(cfg.tables_dir / "dbscan_kdist.csv")

    fig, axes = plt.subplots(2, 2, figsize=(12.0, 9.2))
    panel_meta_db = []
    for ax, ddf, pname in (
        (axes[0, 0], d1, "P1"),
        (axes[0, 1], d2, "P2"),
        (axes[1, 0], d3, "P3"),
    ):
        pxlim, pylim = _plot_basemap_km(ax, w_km, countries_km)
        noise = ddf[ddf["dbscan_cluster_id"] == -1]
        clust = ddf[ddf["dbscan_cluster_id"] >= 0]
        if len(noise) > 0:
            ax.scatter(noise["x_km"], noise["y_km"], s=3.0, color="#b0b0b0", alpha=0.55, label=f"Ruido (-1, n={len(noise)})", zorder=2)
        if len(clust) > 0:
            ax.scatter(clust["x_km"], clust["y_km"], c=clust["dbscan_cluster_id"], cmap="tab10", vmin=0, vmax=8, s=3.0, alpha=0.75, zorder=3, label="Núcleos DBSCAN")
        n_cl = int(clust["dbscan_cluster_id"].nunique())
        ax.set_title(f"Agrupamiento DBSCAN métrico en {pname} (k={n_cl})")
        ax.set_xlabel("Coordenada Este [km]"); ax.set_ylabel("Coordenada Norte [km]")
        ax.legend(loc="lower left", frameon=True)
        panel_meta_db.append({"panel_id": pname, "vmin": 0.0, "vmax": 8.0, "xlim_km": pxlim, "ylim_km": pylim})

    kd_p1 = kd_df[kd_df["pattern"] == "P1"]
    elbow_v = float(kd_p1["elbow_eps_km"].iloc[0])
    axes[1, 1].plot(kd_p1["rank"], kd_p1["distance_km"], color="#1d3557", linewidth=1.6, label="Curva ordenada k=10 (P1)")
    axes[1, 1].axhline(elbow_v, color="#d62828", linestyle="--", label=f"Codo k-dist = {elbow_v:.1f} km")
    axes[1, 1].set_title("Curva de distancia k-ésima para selección de eps_km")
    axes[1, 1].set_xlabel("Rango ordenado de sistemas"); axes[1, 1].set_ylabel("Distancia al k-ésimo vecino [km]")
    axes[1, 1].legend(frameon=True)
    fig.suptitle("Partición espacial DBSCAN en espacio métrico (km) y estabilidad de parámetros", y=0.99)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig08_dbscan_estabilidad")
    meta_list.append(_meta_entry("fig08_dbscan_estabilidad", "DBSCAN métrico P1-P3 y curva k-dist", paths, "km; cluster_id", "comparativo_dbscan", panel_meta_db))

    # 9. fig09_estratificacion_temporal_sensibilidad
    temp_df = pd.read_csv(cfg.tables_dir / "stratified_temporal_summary.csv")
    sens_df = pd.read_csv(cfg.tables_dir / "sensitivity_matrix.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.9))

    ann_df = temp_df[temp_df["stratum_type"] == "annual"].copy()
    axes[0].plot(ann_df["stratum_label"], ann_df["p1_rate_per_km2_per_h"] * 1e7, marker="o", color="#1b6ca8", label="Tasa normalizada P1")
    axes[0].set_xticks(range(0, len(ann_df), 3))
    axes[0].set_xticklabels(ann_df["stratum_label"].iloc[::3], rotation=45)
    axes[0].set_title("Tasa anual de iniciación normalizada por exposición (2001–2020)")
    axes[0].set_xlabel("Año calendario (hora legal UTC-5)"); axes[0].set_ylabel("Tasa [10⁻⁷ sistemas / (km² · h)]")
    axes[0].legend(frameon=True)

    diu_df = temp_df[temp_df["stratum_type"] == "diurnal_hourly"].copy()
    axes[1].bar(np.arange(len(diu_df)), diu_df["p1_rate_per_km2_per_h"] * 1e7, color="#2a9d8f")
    axes[1].set_xticks(np.arange(0, 24, 3)); axes[1].set_xticklabels([f"{h:02d}h" for h in range(0, 24, 3)])
    axes[1].set_title(f"Ciclo diurno de iniciación (UTC-5) | Matriz R6: {sens_df['axis_name'].nunique()} ejes")
    axes[1].set_xlabel("Hora legal de Colombia (UTC-5)"); axes[1].set_ylabel("Tasa [10⁻⁷ sistemas / (km² · h)]")
    fig.suptitle("Estratificación temporal normalizada por exposición y resumen de sensibilidad R6", y=0.98)
    fig.text(0.5, 0.01, source_note, ha="center", fontsize=7.8, color="#444444")
    paths = _save_all_formats(fig, fig_dir, "fig09_estratificacion_temporal_sensibilidad")
    meta_list.append(_meta_entry("fig09_estratificacion_temporal_sensibilidad", "Estratificación temporal UTC-5 y sensibilidad", paths, "sistemas / (km2 * h)"))

    meta_payload = {
        "language": "es",
        "crs": "EPSG:9377",
        "dpi": 300,
        "offline_basemap": "data/processed/basemap_nwsa.gpkg",
        "figures": meta_list,
    }
    meta_path = fig_dir / "figure_metadata.json"
    meta_path.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta_payload


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Cartografía científica offline en español (Parte 1).")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    run_m6_plotting(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
