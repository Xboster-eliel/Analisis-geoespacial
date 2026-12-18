"""Preprocesa el catálogo horario completo ATRACKCS (2001–2020) para el Visor 4D interactivo.

Genera:
- ``dashboard/data/replay/catalog.json`` (episodios curados + resúmenes por año)
- ``dashboard/data/replay/year_<YYYY>.json`` (2001..2020, geometrías simplificadas a 2 km en EPSG:9377)

Uso:
    python dashboard/scripts/compute_episode_replay.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely import wkt
from shapely.geometry import Polygon

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PARQUET_PATH = REPO_ROOT / "data" / "climatologia_mcs_2001_2020.parquet"
OUT_DIR = REPO_ROOT / "dashboard" / "data" / "replay"

# Dominio geográfico nominal W (grados WGS84) para bandera de contacto con borde (tolerancia 0.01°)
W_LON_MIN, W_LON_MAX = -77.65, -73.25
W_LAT_MIN, W_LAT_MAX = 3.95, 9.45
EDGE_TOL_DEG = 0.01
VIEW_BOUNDS_KM = [4430.0, 1940.0, 5025.0, 2660.0]

FEATURED_SPECS = [
    {
        "id": "mam_2013",
        "title": "Abril 2013 · Multi-sistema MAM (episodio README)",
        "season": "MAM",
        "year": 2013,
        "start_utc": "2013-04-17T22:00:00Z",
        "end_utc": "2013-04-19T21:00:00Z",
        "highlight": "48 h continuas con hasta 4 sistemas simultáneos entre Chocó, Urabá y Andes (max_pp = 75.2 mm/h).",
    },
    {
        "id": "max_pp_2010",
        "title": "Abril 2010 · Récord histórico P_max (174.0 mm/h)",
        "season": "MAM",
        "year": 2010,
        "start_utc": "2010-04-03T18:00:00Z",
        "end_utc": "2010-04-05T17:00:00Z",
        "highlight": "Contiene la trayectoria 16d39aad-0 con el pico máximo de lluvia del catálogo completo (174.0 mm/h).",
    },
    {
        "id": "max_area_2003",
        "title": "Octubre 2003 · Escudo nuboso máximo (302,068 km²)",
        "season": "SON",
        "year": 2003,
        "start_utc": "2003-10-26T18:00:00Z",
        "end_utc": "2003-10-28T17:00:00Z",
        "highlight": "Incluye la envolvente convexa CCS de mayor extensión superficial observada en W (302,068 km²).",
    },
    {
        "id": "longest_54h_2018",
        "title": "Junio 2018 · Trayectoria más persistente (54 h)",
        "season": "JJA",
        "year": 2018,
        "start_utc": "2018-06-08T00:00:00Z",
        "end_utc": "2018-06-11T00:00:00Z",
        "highlight": "Captura la trayectoria continua más longeva del catálogo (e075b536-b, 54 pasos horarios).",
    },
    {
        "id": "jja_2009",
        "title": "Junio 2009 · Pico convectivo JJA (87.5 mm/h)",
        "season": "JJA",
        "year": 2009,
        "start_utc": "2009-06-20T03:00:00Z",
        "end_utc": "2009-06-22T02:00:00Z",
        "highlight": "Episodio intenso de temporada seca andina / chorro del Chocó (101 sistema-horas, 186,593 km²).",
    },
    {
        "id": "son_2008",
        "title": "Noviembre 2008 · Convergencia SON (99 sist.-h)",
        "season": "SON",
        "year": 2008,
        "start_utc": "2008-11-24T10:00:00Z",
        "end_utc": "2008-11-26T09:00:00Z",
        "highlight": "Alta actividad acumulada en la segunda temporada lluviosa (99 sistema-horas en 48 h).",
    },
    {
        "id": "djf_2014",
        "title": "Diciembre 2014 · Continuidad DJF (48/48 h)",
        "season": "DJF",
        "year": 2014,
        "start_utc": "2014-12-09T08:00:00Z",
        "end_utc": "2014-12-11T07:00:00Z",
        "highlight": "Cobertura ininterrumpida en las 48 horas del episodio de transición hacia fin de año (94 sistema-horas).",
    },
]


def _parse_id_xmax_km(raw: str, tr: Transformer) -> list[list[float]]:
    pts: list[list[float]] = []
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
        pts.append([round(tx / 1000.0, 1), round(ty / 1000.0, 1)])
    return pts


def _project_and_simplify_polys(
    wkt_str: str,
    cx_km: float,
    cy_km: float,
    tr: Transformer,
) -> tuple[list[list[list[float]]], int, float]:
    g = wkt.loads(wkt_str)
    minx, miny, maxx, maxy = g.bounds
    border_trunc = int(
        (minx <= W_LON_MIN + EDGE_TOL_DEG)
        or (maxx >= W_LON_MAX - EDGE_TOL_DEG)
        or (miny <= W_LAT_MIN + EDGE_TOL_DEG)
        or (maxy >= W_LAT_MAX - EDGE_TOL_DEG)
    )

    gc = g.centroid
    gx, gy = tr.transform(gc.x, gc.y)
    off_km = round(math.hypot(cx_km - gx / 1000.0, cy_km - gy / 1000.0), 2)

    raw_polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    out_polys: list[list[list[float]]] = []
    for poly in raw_polys:
        coords = list(poly.exterior.coords)
        if len(coords) < 3:
            continue
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        tx, ty = tr.transform(xs, ys)
        proj = Polygon(zip(np.asarray(tx) / 1000.0, np.asarray(ty) / 1000.0))
        simp = proj.simplify(2.0, preserve_topology=True)
        ring = [[round(float(px), 1), round(float(py), 1)] for px, py in simp.exterior.coords]
        if len(ring) >= 3:
            out_polys.append(ring)
    return out_polys, border_trunc, off_km


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(
        PARQUET_PATH,
        columns=[
            "track_id",
            "time",
            "geometry",
            "centroids",
            "max_pp",
            "mean_pp",
            "area_tb",
            "total_duration",
            "id_xmax",
        ],
    )
    df["t_utc"] = pd.to_datetime(df["time"], utc=True)
    df = df.sort_values(["track_id", "t_utc"]).reset_index(drop=True)

    # Ciclo de vida normalizado p in [0, 1] y paso ordinal dentro de cada trayectoria
    t_ns = df["t_utc"].astype("int64")
    t_min = t_ns.groupby(df["track_id"]).transform("min")
    t_max = t_ns.groupby(df["track_id"]).transform("max")
    span = (t_max - t_min).astype("float64")
    df["p_norm"] = np.where(span > 0, (t_ns - t_min) / span, 0.0)
    df["step_idx"] = df.groupby("track_id").cumcount() + 1
    df["year_cal"] = df["t_utc"].dt.year.astype(int)

    tr = Transformer.from_crs("EPSG:4326", "EPSG:9377", always_xy=True)

    # Proyección vectorizada de centroides
    cent_pts = [wkt.loads(s) for s in df["centroids"]]
    cx_raw, cy_raw = tr.transform([p.x for p in cent_pts], [p.y for p in cent_pts])
    df["cx_km"] = np.round(np.asarray(cx_raw) / 1000.0, 1)
    df["cy_km"] = np.round(np.asarray(cy_raw) / 1000.0, 1)

    year_summaries: list[dict[str, object]] = []
    total_written_steps = 0

    for year in range(2001, 2021):
        sub = df[df["year_cal"] == year].sort_values(["t_utc", "track_id"]).copy()
        hours_unique = sorted(sub["t_utc"].dt.floor("h").unique())
        hour_strs = [h.strftime("%Y-%m-%dT%H:%M:%SZ") for h in hours_unique]
        hour_to_idx = {h: idx for idx, h in enumerate(hours_unique)}

        by_hour: list[list[dict[str, object]]] = [[] for _ in hours_unique]
        tracks: dict[str, dict[str, object]] = {}

        for row in sub.itertuples(index=False):
            tid_full = str(row.track_id)
            tid_short = tid_full[:12]
            h_idx = hour_to_idx[row.t_utc.floor("h")]
            polys_km, bt, off_km = _project_and_simplify_polys(
                str(row.geometry), float(row.cx_km), float(row.cy_km), tr
            )
            xm = _parse_id_xmax_km(str(row.id_xmax), tr)

            if tid_short not in tracks:
                tracks[tid_short] = {
                    "id": tid_full,
                    "dur": int(row.total_duration),
                    "pts": [],
                }
            tracks[tid_short]["pts"].append([h_idx, float(row.cx_km), float(row.cy_km)])

            by_hour[h_idx].append(
                {
                    "t": tid_short,
                    "cx": float(row.cx_km),
                    "cy": float(row.cy_km),
                    "pp": round(float(row.max_pp), 2),
                    "mp": round(float(row.mean_pp), 2),
                    "a": int(round(float(row.area_tb))),
                    "p": round(float(row.p_norm), 3),
                    "st": int(row.step_idx),
                    "dur": int(row.total_duration),
                    "bt": bt,
                    "off": off_km,
                    "xm": xm,
                    "poly": polys_km,
                }
            )

        payload = {
            "year": year,
            "n_tracks": int(sub["track_id"].nunique()),
            "n_steps": int(len(sub)),
            "hours": hour_strs,
            "tracks": tracks,
            "by_hour": by_hour,
        }
        year_path = OUT_DIR / f"year_{year}.json"
        year_path.write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
        total_written_steps += len(sub)

        year_summaries.append(
            {
                "year": year,
                "n_tracks": int(sub["track_id"].nunique()),
                "n_steps": int(len(sub)),
                "n_active_hours": len(hours_unique),
                "peak_pp_mmh": round(float(sub["max_pp"].max()), 2) if len(sub) else 0.0,
                "max_area_km2": round(float(sub["area_tb"].max()), 1) if len(sub) else 0.0,
                "first_utc": hour_strs[0] if hour_strs else "",
                "last_utc": hour_strs[-1] if hour_strs else "",
                "months_active": sorted(int(m) for m in sub["t_utc"].dt.month.unique()),
            }
        )
        print(
            f"YEAR {year}: tracks={payload['n_tracks']} steps={payload['n_steps']} "
            f"hours={len(hours_unique)} size={year_path.stat().st_size / 1e6:.2f} MB"
        )

    assert total_written_steps == len(df), f"Parity error: {total_written_steps} != {len(df)}"

    # Enriquecer episodios curados con estadísticas verificadas reales del Parquet
    featured_episodes: list[dict[str, object]] = []
    for spec in FEATURED_SPECS:
        t0 = pd.Timestamp(spec["start_utc"])
        t1 = pd.Timestamp(spec["end_utc"])
        ep = df[(df["t_utc"] >= t0) & (df["t_utc"] <= t1)]
        featured_episodes.append(
            {
                **spec,
                "n_tracks": int(ep["track_id"].nunique()),
                "n_system_hours": int(len(ep)),
                "n_active_hours": int(ep["t_utc"].dt.floor("h").nunique()),
                "peak_pp_mmh": round(float(ep["max_pp"].max()), 1) if len(ep) else 0.0,
                "peak_area_km2": round(float(ep["area_tb"].max()), 0) if len(ep) else 0.0,
            }
        )

    catalog = {
        "crs": "EPSG:9377",
        "units": "km",
        "n_tracks": int(df["track_id"].nunique()),
        "n_observations": int(len(df)),
        "years": list(range(2001, 2021)),
        "view_bounds_km": VIEW_BOUNDS_KM,
        "featured_episodes": featured_episodes,
        "year_summaries": year_summaries,
    }
    cat_path = OUT_DIR / "catalog.json"
    cat_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")

    total_mb = sum(p.stat().st_size for p in OUT_DIR.glob("*.json")) / 1e6
    print(f"REPLAY DATA READY: total_steps={total_written_steps}, files=21, total_size={total_mb:.2f} MB")


if __name__ == "__main__":
    main()
