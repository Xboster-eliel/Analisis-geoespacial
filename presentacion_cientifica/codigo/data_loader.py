"""Cargador modular con rutas relativas para los entregables de presentacion_cientifica/."""
from __future__ import annotations

from functools import lru_cache
import json
import os
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
import numpy as np
import pandas as pd

CODE_DIR = Path(__file__).resolve().parent
PRES_DIR = CODE_DIR.parent
REPO_ROOT = PRES_DIR.parent
DATA_ROOT = REPO_ROOT / "dashboard" / "data"
FIG_DIR = Path(os.environ.get("FIG_OUT_DIR", str(PRES_DIR / "figuras")))
TABLE_DIR = PRES_DIR / "tablas"
BIB_DIR = PRES_DIR / "bibliografia"
QA_DIR = PRES_DIR / "qa_renders"

PATTERNS = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]
SHORT_1L = ["P1", "P2", "P3", "P4", "P5", "P6.1", "P6.2"]
SHORT_NL = ["P1\nInic.", "P2\nDisip.", "P3\nOcup.", "P4\nMaxPP", "P5\nMaxTb", "P6.1\nMadura", "P6.2\nD>=15h"]
P_IDX = {p: i for i, p in enumerate(PATTERNS)}

PHASE_NAMES = {
    "P1": "P1 · Iniciación",
    "P2": "P2 · Disipación",
    "P3": "P3 · Ocupación horaria",
    "P4": "P4 · Máx. precipitación",
    "P5": "P5 · Máx. área nubosa",
    "P6_1": "P6.1 · Fase madura (1/3 ≤ p < 2/3)",
    "P6_2": "P6.2 · Larga duración (D ≥ 15 h)",
}

PALETTE = {
    "navy": "#0F2942",
    "slate": "#334155",
    "muted": "#64748B",
    "blue": "#1D4ED8",
    "cyan": "#0284C7",
    "teal": "#0F766E",
    "amber": "#D97706",
    "orange": "#EA580C",
    "red": "#DC2626",
    "purple": "#7C3AED",
    "light_bg": "#F8FAFC",
    "border": "#CBD5E1",
}


def configure_pub_style() -> None:
    """Configura estilo tipográfico científico limpio a 300 DPI."""
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8.6,
            "axes.titlesize": 9.6,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.4,
            "xtick.labelsize": 7.6,
            "ytick.labelsize": 7.6,
            "legend.fontsize": 7.2,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "figure.dpi": 300,
            "savefig.dpi": 300,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


configure_pub_style()


@lru_cache(maxsize=None)
def load_json(rel_path: str) -> Any:
    """Carga un archivo JSON relativo a ``dashboard/data/``."""
    return json.loads((DATA_ROOT / rel_path).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_sensitivity_csv() -> pd.DataFrame:
    """Carga la matriz verificada de sensibilidad de 77 corridas en 11 ejes."""
    return pd.read_csv(REPO_ROOT / "outputs" / "part_01" / "tables" / "sensitivity_matrix.csv")


@lru_cache(maxsize=1)
def load_validation_report_text() -> str:
    """Lee el reporte de validación QC del catálogo MCS."""
    return (REPO_ROOT / "docs" / "validation_report.md").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def load_grid_patches() -> list[Polygon]:
    """Construye los 775 polígonos de malla regular (20x20 km, EPSG:9377)."""
    ae = load_json("areal/areal_exploratory.json")
    return [Polygon(c["rings"][0], closed=True) for c in ae["grid_cells"]]


def draw_basemap(ax: plt.Axes, *, lw_w: float = 1.0, show_depts: bool = True, xlabel: bool = True, ylabel: bool = True) -> None:
    """Dibuja mapa base offline en EPSG:9377 (km): países, departamentos, costa y ventana W."""
    bm = load_json("basemap_w.json")
    ae = load_json("areal/areal_exploratory.json")
    for c in bm.get("countries", []):
        for ring in c.get("rings", []):
            arr = np.asarray(ring)
            if len(arr) >= 2:
                ax.fill(arr[:, 0], arr[:, 1], facecolor="#F1F5F9", edgecolor="#CBD5E1", linewidth=0.45, zorder=0)
    if show_depts:
        for dp in ae.get("dept_polygons", []):
            for ring in dp.get("rings", []):
                arr = np.asarray(ring)
                if len(arr) >= 2:
                    ax.plot(arr[:, 0], arr[:, 1], color="#94A3B8", linewidth=0.38, zorder=1)
    for line in bm.get("coastline", []):
        arr = np.asarray(line)
        if len(arr) >= 2:
            ax.plot(arr[:, 0], arr[:, 1], color="#475569", linewidth=0.72, zorder=2)
    for ring in bm["window_w"]["rings"]:
        arr = np.asarray(ring)
        if len(arr) >= 2:
            ax.plot(arr[:, 0], arr[:, 1], color="#0F172A", linewidth=lw_w, linestyle="--", zorder=6)
    xmin, ymin, xmax, ymax = bm["view_bounds_km"]
    ax.set_xlim(xmin + 8, xmax - 10)
    ax.set_ylim(ymin + 12, ymax - 12)
    ax.set_aspect("equal")
    if xlabel:
        ax.set_xlabel("Este EPSG:9377 (km)")
    if ylabel:
        ax.set_ylabel("Norte EPSG:9377 (km)")


def add_scale_bar(ax: plt.Axes, x0: float = 4450, y0: float = 1972, length_km: float = 120) -> None:
    """Agrega barra de escala métrica en km sobre ejes proyectados EPSG:9377."""
    ax.plot([x0, x0 + length_km], [y0, y0], color="#0F172A", lw=1.7, zorder=10)
    ax.plot([x0, x0], [y0 - 5, y0 + 5], color="#0F172A", lw=1.0, zorder=10)
    ax.plot([x0 + length_km, x0 + length_km], [y0 - 5, y0 + 5], color="#0F172A", lw=1.0, zorder=10)
    ax.text(x0 + length_km / 2.0, y0 + 8, f"{int(length_km)} km", ha="center", va="bottom", fontsize=6.4, color="#0F172A", zorder=10)


def raster_extent(grid_dict: dict) -> list[float]:
    xmin, ymin, xmax, ymax = grid_dict["bounds_km"]
    return [xmin, xmax, ymin, ymax]


def raster_array(grid_dict: dict) -> np.ndarray:
    ny, nx = int(grid_dict["ny"]), int(grid_dict["nx"])
    return np.array([np.nan if v is None else float(v) for v in grid_dict["values"]], dtype=float).reshape(ny, nx)


def add_grid_choropleth(
    fig: plt.Figure,
    ax: plt.Axes,
    values: np.ndarray | list[float],
    *,
    cmap: str = "YlGnBu",
    label: str = "",
    vmin: float | None = None,
    vmax: float | None = None,
) -> PatchCollection:
    """Dibuja coropleta vectorial sobre las 775 celdas de 20x20 km."""
    patches = load_grid_patches()
    arr = np.asarray(values, dtype=float)
    pc = PatchCollection(patches, cmap=cmap, edgecolor="#FFFFFF", linewidth=0.10, zorder=3)
    pc.set_array(arr)
    if vmin is not None or vmax is not None:
        pc.set_clim(vmin=vmin, vmax=vmax)
    ax.add_collection(pc)
    cb = fig.colorbar(pc, ax=ax, shrink=0.80, pad=0.02)
    if label:
        cb.set_label(label)
    return pc


def save_dual(fig: plt.Figure, stem: str, *, footer: str = "", tight_rect: tuple[float, float, float, float] | None = None) -> tuple[Path, Path]:
    """Guarda la figura en PNG (300 DPI) y PDF vectorial con fuente/nota opcional."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    if footer:
        fig.text(0.5, 0.008, footer, ha="center", va="bottom", fontsize=6.7, color="#475569")
        rect = tight_rect or (0.01, 0.032, 0.99, 0.97)
    else:
        rect = tight_rect or (0.01, 0.01, 0.99, 0.97)
    fig.tight_layout(rect=rect)
    png_path = FIG_DIR / f"{stem}.png"
    pdf_path = FIG_DIR / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, facecolor="white")
    fig.savefig(pdf_path, facecolor="white")
    plt.close(fig)
    return png_path, pdf_path
