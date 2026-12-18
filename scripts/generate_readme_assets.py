"""Genera los activos visuales reales para el README de GitHub:

1. ``docs/assets/hero_banner.svg``: encabezado vectorial en paleta oscura meteorológica.
2. ``docs/assets/mcs_colombia_evolution.gif`` (+ ``.mp4``): animación real de un episodio
   convectivo continuo de 48 h del catálogo ATRACKCS (abril de 2013) sobre el mapa
   satelital de Colombia en EPSG:9377 (envolventes CCS, trayectorias y píxeles id_xmax).

Uso:
    python scripts/generate_readme_assets.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import FancyBboxPatch, Polygon as MplPolygon
import numpy as np
import pandas as pd
from PIL import Image
from pyproj import Transformer
from shapely import wkt

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "docs" / "assets"
PARQUET_PATH = REPO_ROOT / "data" / "climatologia_mcs_2001_2020.parquet"
BASEMAP_JSON = REPO_ROOT / "dashboard" / "data" / "basemap_w.json"
SAT_IMG_PATH = REPO_ROOT / "dashboard" / "data" / "basemap_satellite_9377.jpg"
LABELS_IMG_PATH = REPO_ROOT / "dashboard" / "data" / "basemap_labels_9377.png"


def generate_hero_banner(out_svg: Path) -> None:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 280" width="1200" height="280" role="img" aria-label="Análisis Geoespacial de Sistemas Convectivos de Mesoescala en Colombia (2001-2020)">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B162B"/>
      <stop offset="55%" stop-color="#112240"/>
      <stop offset="100%" stop-color="#091324"/>
    </linearGradient>
    <radialGradient id="convGlow1" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#F97316" stop-opacity="0.48"/>
      <stop offset="45%" stop-color="#EF4444" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#0B162B" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="convGlow2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.34"/>
      <stop offset="60%" stop-color="#0EA5E9" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#0B162B" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#EA580C"/>
      <stop offset="60%" stop-color="#F97316"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
  </defs>

  <rect width="1200" height="280" rx="12" fill="url(#bgGrad)"/>

  <!-- Sutil grilla métrica EPSG:9377 -->
  <g stroke="#1E3A5F" stroke-width="0.7" opacity="0.45">
    <line x1="120" y1="0" x2="120" y2="280"/>
    <line x1="280" y1="0" x2="280" y2="280"/>
    <line x1="440" y1="0" x2="440" y2="280"/>
    <line x1="600" y1="0" x2="600" y2="280"/>
    <line x1="760" y1="0" x2="760" y2="280"/>
    <line x1="920" y1="0" x2="920" y2="280"/>
    <line x1="1080" y1="0" x2="1080" y2="280"/>
    <line x1="0" y1="70" x2="1200" y2="70"/>
    <line x1="0" y1="140" x2="1200" y2="140"/>
    <line x1="0" y1="210" x2="1200" y2="210"/>
  </g>

  <!-- Campo convectivo estilizado en el sector derecho -->
  <circle cx="1015" cy="138" r="135" fill="url(#convGlow2)"/>
  <circle cx="1035" cy="128" r="95" fill="url(#convGlow1)"/>
  <g fill="none" stroke-opacity="0.35">
    <ellipse cx="1030" cy="130" rx="122" ry="86" stroke="#38BDF8" stroke-width="1.2" stroke-dasharray="5 4"/>
    <ellipse cx="1032" cy="129" rx="88" ry="60" stroke="#F59E0B" stroke-width="1.3"/>
    <ellipse cx="1036" cy="127" rx="54" ry="36" stroke="#EF4444" stroke-width="1.5"/>
    <ellipse cx="1040" cy="126" rx="22" ry="15" stroke="#FEF08A" stroke-width="1.6"/>
  </g>
  <path d="M 885 196 Q 948 164 996 146 T 1040 126" fill="none" stroke="#93C5FD" stroke-width="1.8" stroke-dasharray="4 3" opacity="0.75"/>
  <circle cx="1040" cy="126" r="4" fill="#FEF08A"/>

  <!-- Barra superior de acento -->
  <rect x="0" y="0" width="1200" height="5" rx="2" fill="url(#accentBar)"/>
  <rect x="44" y="34" width="6" height="196" rx="3" fill="#EA580C"/>

  <!-- Textos principales -->
  <text x="68" y="54" fill="#FDBA74" font-family="Segoe UI, Inter, Arial, sans-serif" font-size="13" font-weight="700" letter-spacing="1.6">
    UNIVERSIDAD NACIONAL DE COLOMBIA · ANÁLISIS GEOESPACIAL
  </text>

  <text x="68" y="102" fill="#F8FAFC" font-family="Segoe UI, Inter, Arial, sans-serif" font-size="31" font-weight="700">
    Sistemas Convectivos de Mesoescala en Colombia
  </text>
  <text x="68" y="138" fill="#E2E8F0" font-family="Segoe UI, Inter, Arial, sans-serif" font-size="23" font-weight="600">
    Climatología Horaria 2001–2020 y Análisis Espacial Combinado por Soportes
  </text>

  <text x="68" y="172" fill="#94A3B8" font-family="Segoe UI, Inter, Arial, sans-serif" font-size="15">
    Soporte I (Patrones Puntuales y GLM) · Soporte II (Datos Areales, GWR y SAR/CAR) · Soporte III (Kriging y Procesos Gaussianos)
  </text>

  <!-- Franja de métricas verificadas -->
  <g transform="translate(68, 198)" font-family="Segoe UI, Inter, Arial, sans-serif" font-size="12.5" font-weight="600">
    <rect x="0" y="0" width="154" height="32" rx="6" fill="#172A4A" stroke="#2D4A77" stroke-width="1"/>
    <text x="77" y="20.5" text-anchor="middle" fill="#E0F2FE">11,531 trayectorias</text>

    <rect x="166" y="0" width="176" height="32" rx="6" fill="#172A4A" stroke="#2D4A77" stroke-width="1"/>
    <text x="254" y="20.5" text-anchor="middle" fill="#E0F2FE">108,484 pasos horarios</text>

    <rect x="354" y="0" width="212" height="32" rx="6" fill="#172A4A" stroke="#2D4A77" stroke-width="1"/>
    <text x="460" y="20.5" text-anchor="middle" fill="#FDE68A">EPSG:9377 · 296,021 km²</text>

    <rect x="578" y="0" width="218" height="32" rx="6" fill="#172A4A" stroke="#EA580C" stroke-width="1"/>
    <text x="687" y="20.5" text-anchor="middle" fill="#FED7AA">28 módulos · 22 cuadernos</text>
  </g>
</svg>
"""
    out_svg.write_text(svg.strip() + "\n", encoding="utf-8")
    print(f"HERO SVG WRITTEN: {out_svg} ({out_svg.stat().st_size} bytes)")


def _transform_coords_km(coords: list[tuple[float, float]], tr: Transformer) -> np.ndarray:
    if not coords:
        return np.empty((0, 2), dtype=float)
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    tx, ty = tr.transform(xs, ys)
    return np.column_stack([np.asarray(tx) / 1000.0, np.asarray(ty) / 1000.0])


def _parse_id_xmax_km(raw: str, tr: Transformer) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for token in str(raw).split("|"):
        token = token.strip()
        if "," not in token:
            continue
        lon_s, lat_s = token.split(",", 1)
        try:
            lon, lat = float(lon_s), float(lat_s)
        except ValueError:
            continue
        tx, ty = tr.transform(lon, lat)
        pts.append((tx / 1000.0, ty / 1000.0))
    return pts


def generate_mcs_animation(out_gif: Path, out_mp4: Path) -> None:
    bm = json.loads(BASEMAP_JSON.read_text(encoding="utf-8"))
    x0, y0, x1, y1 = [float(v) for v in bm["view_bounds_km"]]
    sat_img = Image.open(SAT_IMG_PATH).convert("RGB")
    lbl_img = Image.open(LABELS_IMG_PATH).convert("RGBA") if LABELS_IMG_PATH.is_file() else None

    df = pd.read_parquet(
        PARQUET_PATH,
        columns=["track_id", "time", "geometry", "centroids", "max_pp", "area_tb", "id_xmax"],
    )
    df["t_utc"] = pd.to_datetime(df["time"], utc=True)

    # Episodio real continuo de 48 horas (abril 2013): pico de actividad simultánea y max_pp = 75.2 mm/h
    t_start = pd.Timestamp("2013-04-17 22:00:00+00:00")
    t_end = pd.Timestamp("2013-04-19 21:00:00+00:00")
    sub = df[(df["t_utc"] >= t_start) & (df["t_utc"] <= t_end)].copy()
    sub["hour"] = sub["t_utc"].dt.floor("h")

    # Pre-extender rango de estelas hasta 8h antes para que las trayectorias aparezcan con contexto
    trail_sub = df[(df["t_utc"] >= t_start - pd.Timedelta(hours=8)) & (df["t_utc"] <= t_end)].copy()
    trail_sub["hour"] = trail_sub["t_utc"].dt.floor("h")

    tr = Transformer.from_crs("EPSG:4326", "EPSG:9377", always_xy=True)

    # Pre-proyectar centroides, polígonos y píxeles máximos
    def geom_to_km(wkt_str: str) -> list[np.ndarray]:
        g = wkt.loads(wkt_str)
        polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
        out: list[np.ndarray] = []
        for p in polys:
            arr = _transform_coords_km(list(p.exterior.coords), tr)
            if len(arr) >= 3:
                out.append(arr)
        return out

    def centroid_km(wkt_str: str) -> tuple[float, float]:
        pt = wkt.loads(wkt_str)
        tx, ty = tr.transform(pt.x, pt.y)
        return tx / 1000.0, ty / 1000.0

    trail_xy = [centroid_km(s) for s in trail_sub["centroids"]]
    trail_sub["cx_km"] = [p[0] for p in trail_xy]
    trail_sub["cy_km"] = [p[1] for p in trail_xy]

    sub["polys_km"] = [geom_to_km(g) for g in sub["geometry"]]
    sub_xy = [centroid_km(s) for s in sub["centroids"]]
    sub["cx_km"] = [p[0] for p in sub_xy]
    sub["cy_km"] = [p[1] for p in sub_xy]
    sub["xmax_pts_km"] = [_parse_id_xmax_km(v, tr) for v in sub["id_xmax"]]

    hours = pd.date_range(t_start, t_end, freq="1h")
    hourly_stats = []
    for hr in hours:
        cur = sub[sub["hour"] == hr]
        hourly_stats.append(
            {
                "hour_utc": hr,
                "hour_cot": hr - pd.Timedelta(hours=5),
                "n_sys": int(cur["track_id"].nunique()),
                "area_kkm2": float(cur["area_tb"].sum()) / 1000.0 if len(cur) else 0.0,
                "peak_pp": float(cur["max_pp"].max()) if len(cur) else 0.0,
            }
        )
    hs_df = pd.DataFrame(hourly_stats)
    hrs_rel = np.arange(len(hours))

    cmap = plt.get_cmap("turbo")
    norm = mcolors.Normalize(vmin=2.0, vmax=78.0)

    w_ring = np.asarray(bm["window_w"]["rings"][0], dtype=float)
    admin_lines = [np.asarray(line, dtype=float) for line in bm.get("admin1_lines", [])]
    coast_lines = [np.asarray(line, dtype=float) for line in bm.get("coastline", [])]

    frames_dir = OUT_DIR / "_anim_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    pil_frames: list[Image.Image] = []
    for idx, hr in enumerate(hours):
        fig = plt.figure(figsize=(10.0, 5.625), dpi=100, facecolor="#0B1324")
        gs = fig.add_gridspec(1, 2, width_ratios=[1.18, 0.92], left=0.055, right=0.975, top=0.92, bottom=0.08, wspace=0.14)

        ax_map = fig.add_subplot(gs[0, 0], facecolor="#09111E")
        ax_map.imshow(sat_img, extent=(x0, x1, y0, y1), origin="upper", alpha=0.88, zorder=1)
        if lbl_img is not None:
            ax_map.imshow(lbl_img, extent=(x0, x1, y0, y1), origin="upper", alpha=0.45, zorder=2)

        for ln in admin_lines:
            ax_map.plot(ln[:, 0], ln[:, 1], color="#CBD5E1", lw=0.4, alpha=0.35, zorder=3)
        for ln in coast_lines:
            ax_map.plot(ln[:, 0], ln[:, 1], color="#E2E8F0", lw=0.75, alpha=0.6, zorder=3)
        ax_map.plot(w_ring[:, 0], w_ring[:, 1], color="#38BDF8", ls="--", lw=1.2, alpha=0.9, zorder=4)

        # Estelas de trayectorias recientes (últimas 8 horas)
        win_trail = trail_sub[(trail_sub["hour"] <= hr) & (trail_sub["hour"] >= hr - pd.Timedelta(hours=8))]
        cur_rows = sub[sub["hour"] == hr]
        active_ids = set(cur_rows["track_id"].tolist())
        for tid in active_ids:
            tr_df = win_trail[win_trail["track_id"] == tid].sort_values("hour")
            if len(tr_df) >= 2:
                ax_map.plot(
                    tr_df["cx_km"],
                    tr_df["cy_km"],
                    color="#E0F2FE",
                    lw=1.7,
                    alpha=0.85,
                    zorder=6,
                )

        # Escudos fríos activos (envolventes convexas Tb <= 225 K)
        patches = []
        colors = []
        for _, row in cur_rows.iterrows():
            col = cmap(norm(float(row["max_pp"])))
            for poly_arr in row["polys_km"]:
                patches.append(MplPolygon(poly_arr, closed=True))
                colors.append(col)
        if patches:
            pc_fill = PatchCollection(patches, facecolors=colors, edgecolors="none", alpha=0.46, zorder=5)
            pc_edge = PatchCollection(patches, facecolors="none", edgecolors=colors, linewidths=1.8, alpha=0.95, zorder=5)
            ax_map.add_collection(pc_fill)
            ax_map.add_collection(pc_edge)

        # Centroides y píxeles físicos de máxima intensidad (id_xmax)
        if len(cur_rows) > 0:
            ax_map.scatter(cur_rows["cx_km"], cur_rows["cy_km"], s=24, c="#FFFFFF", edgecolors="#0F172A", lw=0.8, zorder=7)
            x_pts = [pt for lst in cur_rows["xmax_pts_km"] for pt in lst]
            if x_pts:
                xp = np.asarray(x_pts)
                ax_map.scatter(xp[:, 0], xp[:, 1], marker="*", s=78, c="#FDE047", edgecolors="#7C2D12", lw=0.6, zorder=8)

        ax_map.set_xlim(x0, x1)
        ax_map.set_ylim(y0, y1)
        ax_map.set_aspect("equal")
        ax_map.tick_params(colors="#94A3B8", labelsize=7.5)
        ax_map.set_xlabel("Este EPSG:9377 (km)", color="#CBD5E1", fontsize=8.5)
        ax_map.set_ylabel("Norte EPSG:9377 (km)", color="#CBD5E1", fontsize=8.5)
        ax_map.set_title("Escudos fríos (Tb ≤ 225 K), trayectorias y núcleos P_max", color="#F8FAFC", fontsize=9.8, fontweight="bold", pad=8)

        sm_cb = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
        sm_cb.set_array([])
        cbar = fig.colorbar(sm_cb, ax=ax_map, shrink=0.72, pad=0.025)
        cbar.set_label("max_pp (mm/h)", color="#CBD5E1", fontsize=8.0)
        cbar.ax.tick_params(colors="#94A3B8", labelsize=7.5)

        # Panel derecho: telemetría + serie temporal viva
        gs_r = gs[0, 1].subgridspec(3, 1, height_ratios=[0.95, 1.35, 0.72], hspace=0.28)
        ax_info = fig.add_subplot(gs_r[0, 0])
        ax_info.set_xlim(0, 1); ax_info.set_ylim(0, 1); ax_info.axis("off")

        card = FancyBboxPatch((0.0, 0.02), 1.0, 0.94, boxstyle="round,pad=0.02,rounding_size=0.04",
                              fc="#111C33", ec="#1E3A5F", lw=1.2)
        ax_info.add_patch(card)
        row_s = hs_df.iloc[idx]
        cot_str = row_s["hour_cot"].strftime("%Y-%m-%d  %H:00 UTC-5")
        ax_info.text(0.05, 0.85, "EPISODIO REAL ATRACKCS · ABRIL 2013", color="#FDBA74", fontsize=8.2, fontweight="bold", va="top")
        ax_info.text(0.05, 0.65, cot_str, color="#F8FAFC", fontsize=14.5, fontweight="bold", va="top", family="monospace")

        kpis = [
            ("Sistemas activos", f"{int(row_s['n_sys'])}", "#38BDF8"),
            ("Área CCS total", f"{row_s['area_kkm2']:.0f}k km²", "#F59E0B"),
            ("Pico max_pp", f"{row_s['peak_pp']:.1f} mm/h", "#FB7185"),
        ]
        for k_i, (lbl, val, col) in enumerate(kpis):
            xk = 0.05 + k_i * 0.32
            ax_info.text(xk, 0.34, lbl, color="#94A3B8", fontsize=7.6, va="top")
            ax_info.text(xk, 0.14, val, color=col, fontsize=11.0, fontweight="bold", va="top")

        ax_ts = fig.add_subplot(gs_r[1, 0], facecolor="#0F172A")
        ax_ts.fill_between(hrs_rel, 0, hs_df["peak_pp"], color="#F97316", alpha=0.22)
        ax_ts.plot(hrs_rel, hs_df["peak_pp"], color="#475569", lw=1.1, ls="--")
        ax_ts.plot(hrs_rel[: idx + 1], hs_df["peak_pp"].iloc[: idx + 1], color="#FB923C", lw=2.2, label="Pico max_pp (mm/h)")
        ax_ts.scatter([idx], [row_s["peak_pp"]], color="#FDE047", s=38, zorder=5)
        ax_ts.axvline(idx, color="#38BDF8", lw=1.0, alpha=0.75)
        ax_ts.set_xlim(0, len(hours) - 1)
        ax_ts.set_ylim(0, 84)
        ax_ts.set_xticks([0, 12, 24, 36, 47])
        ax_ts.set_xticklabels(["0h", "+12h", "+24h", "+36h", "+47h"], color="#94A3B8", fontsize=7.5)
        ax_ts.tick_params(axis="y", colors="#94A3B8", labelsize=7.5)
        ax_ts.set_ylabel("max_pp (mm/h)", color="#CBD5E1", fontsize=8.0)
        ax_ts.set_title("Evolución horaria de intensidad máxima (48 h)", color="#E2E8F0", fontsize=8.8, fontweight="bold")
        for sp in ("top", "right"):
            ax_ts.spines[sp].set_visible(False)
        for sp in ("bottom", "left"):
            ax_ts.spines[sp].set_color("#334155")

        ax_leg = fig.add_subplot(gs_r[2, 0])
        ax_leg.set_xlim(0, 1); ax_leg.set_ylim(0, 1); ax_leg.axis("off")
        leg_box = FancyBboxPatch((0.0, 0.05), 1.0, 0.90, boxstyle="round,pad=0.02,rounding_size=0.04",
                                 fc="#111C33", ec="#1E3A5F", lw=1.0)
        ax_leg.add_patch(leg_box)
        ax_leg.text(0.05, 0.80, "Leyenda geométrica combinada:", color="#E2E8F0", fontsize=8.2, fontweight="bold", va="top")
        ax_leg.text(0.05, 0.56, "●  Centroide ATRACKCS + estela reciente (Soporte I)", color="#E0F2FE", fontsize=7.7, va="top")
        ax_leg.text(0.05, 0.35, "⬢  Envolvente convexa del escudo nuboso frío (Soporte II)", color="#FDBA74", fontsize=7.7, va="top")
        ax_leg.text(0.05, 0.14, "★  Píxel físico IMERG de máxima lluvia id_xmax (Soporte III)", color="#FDE047", fontsize=7.7, va="top")

        frame_path = frames_dir / f"frame_{idx:03d}.png"
        fig.savefig(frame_path, dpi=100, facecolor=fig.get_facecolor())
        plt.close(fig)

        with Image.open(frame_path) as im:
            pil_frames.append(im.convert("RGB"))

    out_gif.parent.mkdir(parents=True, exist_ok=True)
    # Pausa breve en el último cuadro antes de reiniciar el ciclo
    durations = [200] * len(pil_frames)
    durations[-1] = 1200
    quantized = [f.quantize(colors=160, method=Image.Quantize.MEDIANCUT) for f in pil_frames]
    quantized[0].save(
        out_gif,
        save_all=True,
        append_images=quantized[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"ANIMATION GIF WRITTEN: {out_gif} ({out_gif.stat().st_size / (1024*1024):.2f} MB)")

    ff = shutil.which("ffmpeg")
    if ff:
        subprocess.run(
            [
                ff, "-y", "-framerate", "5",
                "-i", str(frames_dir / "frame_%03d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"ANIMATION MP4 WRITTEN: {out_mp4} ({out_mp4.stat().st_size / (1024*1024):.2f} MB)")

    shutil.rmtree(frames_dir, ignore_errors=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generate_hero_banner(OUT_DIR / "hero_banner.svg")
    generate_mcs_animation(
        OUT_DIR / "mcs_colombia_evolution.gif",
        OUT_DIR / "mcs_colombia_evolution.mp4",
    )


if __name__ == "__main__":
    main()
