"""Fetch official GADM 4.1 Admin-1 department/province boundaries and clip to window W (EPSG:9377)."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path
from typing import Any

import geopandas as gpd
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.ops import unary_union

REPO_ROOT = Path(__file__).resolve().parents[2]
BOUND_DIR = REPO_ROOT / "dashboard" / "data" / "boundaries"
WINDOW_GPKG = REPO_ROOT / "data" / "processed" / "window_w.gpkg"

GADM_SOURCES = {
    "COL": (
        "Colombia",
        "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_COL_1.json",
    ),
    "PAN": (
        "Panamá",
        "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PAN_1.json",
    ),
    "VEN": (
        "Venezuela",
        "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VEN_1.json",
    ),
}

COL_NAME_MAP = {
    "BogotáD.C.": "Bogotá D.C.",
    "LaGuajira": "La Guajira",
    "NortedeSantander": "Norte de Santander",
    "SanAndrésyProvidencia": "San Andrés y Providencia",
    "ValledelCauca": "Valle del Cauca",
    "Vaupés": "Vaupés",
}


def _clean_admin_name(raw: str, iso: str) -> str:
    if iso == "COL" and raw in COL_NAME_MAP:
        return COL_NAME_MAP[raw]
    spaced = re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", raw)
    spaced = spaced.replace(" de ", " de ").replace(" del ", " del ").replace(" y ", " y ")
    spaced = re.sub(r"\bde([A-Z])", r" de \1", spaced)
    spaced = re.sub(r"\bdel([A-Z])", r" del \1", spaced)
    spaced = re.sub(r"\s+", " ", spaced).strip()
    if iso == "PAN":
        return f"Panamá ({spaced})"
    if iso == "VEN":
        return f"Venezuela ({spaced})"
    return spaced


def _only_polygonal(geom: Any) -> Any:
    if geom is None or geom.is_empty:
        return None
    if isinstance(geom, (Polygon, MultiPolygon)):
        return geom
    if isinstance(geom, GeometryCollection):
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon)) and not g.is_empty]
        if not polys:
            return None
        return unary_union(polys)
    return None


def _download_or_load(iso: str, url: str) -> Path:
    BOUND_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = BOUND_DIR / f"gadm41_{iso}_1.json"
    if cache_path.exists() and cache_path.stat().st_size > 1024:
        return cache_path
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        cache_path.write_bytes(resp.read())
    return cache_path


def main() -> None:
    win_gdf = gpd.read_file(WINDOW_GPKG, layer="window_w").to_crs("EPSG:9377")
    win_geom = win_gdf.geometry.iloc[0].buffer(0)
    win_area_km2 = win_geom.area / 1e6

    records: list[dict[str, Any]] = []
    land_geoms: list[Any] = []

    for iso, (country_es, url) in GADM_SOURCES.items():
        path = _download_or_load(iso, url)
        gdf = gpd.read_file(path).to_crs("EPSG:9377")
        for _, row in gdf.iterrows():
            raw_name = str(row.get("NAME_1") or row.get("VARNAME_1") or "Sin nombre")
            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
            clipped = _only_polygonal(geom.buffer(0).intersection(win_geom))
            if clipped is None or clipped.is_empty:
                continue
            area_km2 = clipped.area / 1e6
            if area_km2 < 50.0:
                continue
            dept_name = _clean_admin_name(raw_name, iso)
            records.append(
                {
                    "department": dept_name,
                    "country": country_es,
                    "iso_a3": iso,
                    "area_km2": round(float(area_km2), 2),
                    "geometry": clipped,
                }
            )
            land_geoms.append(clipped)

    # Maritime complement inside W (split cleanly into Mar Caribe & Océano Pacífico)
    land_union = unary_union(land_geoms).buffer(0)
    maritime_raw = _only_polygonal(win_geom.difference(land_union))
    if maritime_raw is not None and not maritime_raw.is_empty:
        parts = list(maritime_raw.geoms) if isinstance(maritime_raw, MultiPolygon) else [maritime_raw]
        carib_parts: list[Polygon] = []
        pacif_parts: list[Polygon] = []
        # Convert representative point to WGS84 to split Caribbean vs Pacific reliably
        pts_4326 = gpd.GeoSeries([p.representative_point() for p in parts], crs="EPSG:9377").to_crs("EPSG:4326")
        for part, pt_wgs in zip(parts, pts_4326):
            if part.area / 1e6 < 25.0:
                continue
            # Pacific coast of Colombia lies roughly west of -77.10 and south of 7.65 N
            if pt_wgs.y < 7.65 and pt_wgs.x < -76.5:
                pacif_parts.append(part)
            else:
                carib_parts.append(part)

        for label, group in [("Mar Caribe", carib_parts), ("Océano Pacífico", pacif_parts)]:
            if group:
                geom_m = unary_union(group)
                area_m = geom_m.area / 1e6
                if area_m >= 50.0:
                    records.append(
                        {
                            "department": label,
                            "country": "Sector marítimo",
                            "iso_a3": "MAR",
                            "area_km2": round(float(area_m), 2),
                            "geometry": geom_m,
                        }
                    )

    # Sort descending by area or country+name? Keep Colombia first sorted by name/area descending
    records.sort(key=lambda r: (0 if r["iso_a3"] == "COL" else (1 if r["iso_a3"] != "MAR" else 2), r["department"]))
    for idx, rec in enumerate(records, start=1):
        rec["dept_id"] = f"DEP_{idx:02d}"

    out_gdf = gpd.GeoDataFrame(records, crs="EPSG:9377")[
        ["dept_id", "department", "country", "iso_a3", "area_km2", "geometry"]
    ]
    out_path = BOUND_DIR / "departments_w_9377.geojson"
    out_gdf.to_file(out_path, driver="GeoJSON")

    total_area = float(out_gdf["area_km2"].sum())
    max_area = float(out_gdf["area_km2"].max())
    print(f"Wrote {out_path.relative_to(REPO_ROOT)} with {len(out_gdf)} polygons")
    print(f"Total area = {total_area:.2f} km2 vs |W| = {win_area_km2:.2f} km2 (diff = {abs(total_area - win_area_km2):.2f} km2)")
    print(f"Max single polygon area = {max_area:.2f} km2")
    for _, r in out_gdf.iterrows():
        print(f"  {r['dept_id']} | {r['department']:26s} | {r['country']:15s} | {r['area_km2']:9.2f} km2")


if __name__ == "__main__":
    main()
