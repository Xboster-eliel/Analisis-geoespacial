"""Export lightweight EPSG:9377 (km) geospatial JSON layers and APA 7 references for the dashboard."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import rasterio
from shapely.geometry import box

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_OUT = REPO_ROOT / "dashboard" / "data"


def _round_coord(val: float, digits: int = 2) -> float:
    if not math.isfinite(val):
        raise ValueError(f"Non-finite coordinate encountered: {val}")
    return round(float(val), digits)


def _clean_float(val: Any, digits: int | None = 6) -> float | None:
    if val is None:
        return None
    f = float(val)
    if not math.isfinite(f):
        return None
    if digits is None:
        return f
    return float(f"{f:.{digits}g}")


def _geom_to_polylines_km(geom: Any, digits: int = 2) -> list[list[list[float]]]:
    """Convert Shapely Polygon/MultiPolygon/LineString/MultiLineString (meters) to rings/lines in km."""
    if geom is None or geom.is_empty:
        return []
    gtype = geom.geom_type
    lines: list[list[list[float]]] = []
    if gtype == "Polygon":
        coords = [[_round_coord(x / 1000.0, digits), _round_coord(y / 1000.0, digits)] for x, y in geom.exterior.coords]
        if len(coords) >= 3:
            lines.append(coords)
    elif gtype == "MultiPolygon":
        for poly in geom.geoms:
            lines.extend(_geom_to_polylines_km(poly, digits=digits))
    elif gtype == "LineString":
        coords = [[_round_coord(x / 1000.0, digits), _round_coord(y / 1000.0, digits)] for x, y in geom.coords]
        if len(coords) >= 2:
            lines.append(coords)
    elif gtype == "MultiLineString":
        for line in geom.geoms:
            lines.extend(_geom_to_polylines_km(line, digits=digits))
    elif gtype == "GeometryCollection":
        for part in geom.geoms:
            lines.extend(_geom_to_polylines_km(part, digits=digits))
    return lines


def export_basemap() -> None:
    win_gdf = gpd.read_file(REPO_ROOT / "data" / "processed" / "window_w.gpkg", layer="window_w")
    win_geom = win_gdf.geometry.iloc[0]
    win_bounds_m = win_geom.bounds
    win_rings = _geom_to_polylines_km(win_geom, digits=3)

    clip_box_m = box(4380000.0, 1890000.0, 5075000.0, 2710000.0)
    basemap_path = REPO_ROOT / "data" / "processed" / "basemap_nwsa.gpkg"

    countries_gdf = gpd.read_file(basemap_path, layer="countries")
    countries: list[dict[str, Any]] = []
    for _, row in countries_gdf.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        clipped = row.geometry.intersection(clip_box_m)
        if clipped.is_empty:
            continue
        simplified = clipped.simplify(1500.0, preserve_topology=True)
        rings = _geom_to_polylines_km(simplified, digits=2)
        if rings:
            countries.append({
                "name": str(row.get("ADMIN", "")),
                "iso_a3": str(row.get("ISO_A3", "")),
                "rings": rings,
            })

    coast_gdf = gpd.read_file(basemap_path, layer="coastline")
    coastline: list[list[list[float]]] = []
    for geom in coast_gdf.geometry:
        if geom is None or geom.is_empty:
            continue
        clipped = geom.intersection(clip_box_m)
        if clipped.is_empty:
            continue
        coastline.extend(_geom_to_polylines_km(clipped.simplify(1500.0), digits=2))

    admin_gdf = gpd.read_file(basemap_path, layer="admin1_lines")
    admin1_lines: list[list[list[float]]] = []
    for geom in admin_gdf.geometry:
        if geom is None or geom.is_empty:
            continue
        clipped = geom.intersection(clip_box_m)
        if clipped.is_empty:
            continue
        admin1_lines.extend(_geom_to_polylines_km(clipped.simplify(1500.0), digits=2))

    payload = {
        "crs": "EPSG:9377",
        "units": "km",
        "view_bounds_km": [4430.0, 1940.0, 5025.0, 2660.0],
        "window_w": {
            "area_km2": round(float(win_gdf["area_km2"].iloc[0]), 2),
            "perimeter_km": round(float(win_gdf["perimeter_km"].iloc[0]), 2),
            "bounds_km": [_round_coord(v / 1000.0, 3) for v in win_bounds_m],
            "rings": win_rings,
        },
        "countries": countries,
        "coastline": coastline,
        "admin1_lines": admin1_lines,
    }
    out = DATA_OUT / "basemap_w.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out.relative_to(REPO_ROOT)} ({out.stat().st_size} bytes)")


def export_quadrats() -> None:
    specs = {
        "square_50km": (REPO_ROOT / "outputs" / "part_01" / "geospatial" / "quadrat_p1_square_50km.gpkg", "quadrat_p1_square_50km"),
        "hex_50km": (REPO_ROOT / "outputs" / "part_01" / "geospatial" / "quadrat_p1_hex_50km.gpkg", "quadrat_p1_hex_50km"),
    }
    payload: dict[str, Any] = {"crs": "EPSG:9377", "units": "km", "grids": {}}
    for key, (path, layer) in specs.items():
        gdf = gpd.read_file(path, layer=layer)
        cells: list[dict[str, Any]] = []
        for _, row in gdf.iterrows():
            rings = _geom_to_polylines_km(row.geometry, digits=2)
            cells.append({
                "cell_id": str(row["cell_id"]),
                "area_km2": round(float(row["area_km2"]), 2),
                "o_k": int(row["O_k"]),
                "e_k": round(float(row["E_k"]), 2),
                "intensity_km2": _clean_float(row["intensity_km2"], digits=6),
                "pearson_resid": _clean_float(row["pearson_resid"], digits=4),
                "mark_mean": _clean_float(row["mark_mean"], digits=4),
                "mark_median": _clean_float(row["mark_median"], digits=4),
                "rings": rings,
            })
        payload["grids"][key] = cells

    out = DATA_OUT / "quadrats_p1.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out.relative_to(REPO_ROOT)} ({out.stat().st_size} bytes)")


def export_kde_grids() -> None:
    specs = [
        ("p1_intensity", "kde_intensity_p1.tif", "P1 · Iniciación", "eventos/km²"),
        ("p2_intensity", "kde_intensity_p2.tif", "P2 · Disipación", "eventos/km²"),
        ("p3_intensity", "kde_intensity_p3.tif", "P3 · Máxima precipitación", "eventos/km²"),
        ("p4_occupation", "kde_intensity_p4_occupation.tif", "P4 · Tasa de ocupación horaria", "obs/(km²·h)"),
        ("nw_max_pp_p3", "kde_nw_max_pp_p3.tif", "P3 · Nadaraya–Watson max_pp", "mm/h"),
        ("nw_area_tb_p3", "kde_nw_area_tb_p3.tif", "P3 · Nadaraya–Watson area_tb", "km²"),
    ]
    layers: dict[str, Any] = {}
    geo_dir = REPO_ROOT / "outputs" / "part_01" / "geospatial"
    for key, fname, label, units in specs:
        with rasterio.open(geo_dir / fname) as ds:
            arr = ds.read(1).astype(np.float64)
            nodata = ds.nodata
            mask = ~np.isfinite(arr)
            if nodata is not None and math.isfinite(float(nodata)):
                mask |= arr == float(nodata)
            valid = arr[~mask]
            ny, nx = arr.shape
            bounds_km = [
                _round_coord(ds.bounds.left / 1000.0, 3),
                _round_coord(ds.bounds.bottom / 1000.0, 3),
                _round_coord(ds.bounds.right / 1000.0, 3),
                _round_coord(ds.bounds.top / 1000.0, 3),
            ]
            flat_values: list[float | None] = []
            for r in range(ny):
                for c in range(nx):
                    if mask[r, c]:
                        flat_values.append(None)
                    else:
                        flat_values.append(float(f"{arr[r, c]:.6g}"))
            layers[key] = {
                "layer_id": key,
                "label": label,
                "units": units,
                "crs": "EPSG:9377",
                "nx": int(nx),
                "ny": int(ny),
                "row_order": "top_to_bottom",
                "bounds_km": bounds_km,
                "min_val": float(f"{float(np.min(valid)):.6g}"),
                "max_val": float(f"{float(np.max(valid)):.6g}"),
                "mean_val": float(f"{float(np.mean(valid)):.6g}"),
                "values": flat_values,
            }

    out = DATA_OUT / "kde_grids.json"
    out.write_text(json.dumps({"layers": layers}, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out.relative_to(REPO_ROOT)} ({out.stat().st_size} bytes)")


_LATEX_REPLACEMENTS = [
    (r"{\'a}", "á"), (r"{\\'a}", "á"), (r"\'a", "á"),
    (r"{\'e}", "é"), (r"{\\'e}", "é"), (r"\'e", "é"),
    (r"{\'i}", "í"), (r"{\\'i}", "í"), (r"{\'\i}", "í"), (r"\'\i", "í"), (r"\'i", "í"),
    (r"{\'o}", "ó"), (r"{\\'o}", "ó"), (r"\'o", "ó"),
    (r"{\'u}", "ú"), (r"{\\'u}", "ú"), (r"\'u", "ú"),
    (r"{\'A}", "Á"), (r"\'A", "Á"),
    (r"{\'E}", "É"), (r"\'E", "É"),
    (r"{\'I}", "Í"), (r"\'I", "Í"),
    (r"{\'O}", "Ó"), (r"\'O", "Ó"),
    (r"{\'U}", "Ú"), (r"\'U", "Ú"),
    (r"{\~n}", "ñ"), (r"\~n", "ñ"),
    (r"{\~N}", "Ñ"), (r"\~N", "Ñ"),
    (r"{\"u}", "ü"), (r"\"u", "ü"),
    (r"{\"a}", "ä"), (r"\"a", "ä"),
    (r"{\"o}", "ö"), (r"\"o", "ö"),
    (r"{\aa}", "å"), (r"\aa", "å"),
    (r"\_", "_"),
    (r"\&", "&"),
    ("--", "–"),
]


def _decode_latex(text: str) -> str:
    s = text.strip()
    for src, dst in _LATEX_REPLACEMENTS:
        s = s.replace(src, dst)
    s = re.sub(r"\\url\{([^}]*)\}", r"\1", s)
    s = s.replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _parse_bibtex_fields(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        m = re.match(r"([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*", body[i:])
        if not m:
            break
        name = m.group(1).lower()
        i += m.end()
        if i >= n:
            break
        if body[i] == "{":
            depth = 1
            i += 1
            start = i
            while i < n and depth > 0:
                if body[i] == "{" and (i == 0 or body[i - 1] != "\\"):
                    depth += 1
                elif body[i] == "}" and (i == 0 or body[i - 1] != "\\"):
                    depth -= 1
                i += 1
            val = body[start : i - 1]
        elif body[i] == '"':
            i += 1
            start = i
            while i < n and not (body[i] == '"' and body[i - 1] != "\\"):
                i += 1
            val = body[start:i]
            i += 1
        else:
            start = i
            while i < n and body[i] not in ",\r\n":
                i += 1
            val = body[start:i]
        fields[name] = _decode_latex(val)
    return fields


def _format_authors_apa(raw_authors: str) -> str:
    if not raw_authors:
        return "Autor institucional"
    parts = [p.strip() for p in re.split(r"\s+and\s+", raw_authors) if p.strip()]
    formatted: list[str] = []
    for p in parts:
        if "," in p:
            last, first = [x.strip() for x in p.split(",", 1)]
            initials = " ".join(f"{w[0]}." for w in re.split(r"[\s-]+", first) if w and w[0].isalpha())
            formatted.append(f"{last}, {initials}".strip(", "))
        else:
            formatted.append(p)
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) <= 7:
        return ", ".join(formatted[:-1]) + ", & " + formatted[-1]
    return ", ".join(formatted[:6]) + ", … " + formatted[-1]


def _classify_ref(key: str) -> str:
    if key.startswith("aristizabal"):
        return "Material base del curso"
    if key in {"atrackcs_software", "robledo2024", "feng2021", "feng2023", "houze2004", "zipser2006", "ramirez2022", "perez2021", "mejia2021", "jorgensen1995"}:
        return "Sistemas convectivos y ATRACKCS"
    if any(k in key for k in ("baddeley", "diggle", "ripley", "besag", "stoyan", "clark", "donnelly", "myllymaki", "loosmore", "morisita", "nadaraya", "watson", "silverman", "scott", "cronie", "berman", "vanlieshout", "davison", "north", "wasserstein", "yuill", "openshaw", "ester")):
        return "Estadística espacial y procesos puntuales"
    return "Ecosistema científico y geoespacial"


def export_references() -> None:
    raw = (REPO_ROOT / "references.bib").read_text(encoding="utf-8")
    entries: list[dict[str, Any]] = []
    i = 0
    n = len(raw)
    while i < n:
        at = raw.find("@", i)
        if at == -1:
            break
        m = re.match(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", raw[at:])
        if not m:
            i = at + 1
            continue
        entry_type = m.group(1).lower()
        key = m.group(2).strip()
        pos = at + m.end()
        depth = 1
        start = pos
        while pos < n and depth > 0:
            ch = raw[pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            pos += 1
        body = raw[start : pos - 1]
        i = pos

        fields = _parse_bibtex_fields(body)
        authors = _format_authors_apa(fields.get("author", ""))
        year = fields.get("year", "s. f.")
        title = fields.get("title", key)
        venue = (
            fields.get("journal")
            or fields.get("booktitle")
            or fields.get("publisher")
            or fields.get("howpublished")
            or ""
        )
        vol_parts = []
        if fields.get("volume"):
            vol = fields["volume"]
            if fields.get("number"):
                vol += f"({fields['number']})"
            vol_parts.append(vol)
        if fields.get("pages"):
            vol_parts.append(fields["pages"].replace("–", "-"))
        venue_full = ", ".join([x for x in [venue, ", ".join(vol_parts)] if x])

        doi = fields.get("doi", "")
        url = fields.get("url", "")
        if doi and not url:
            url = f"https://doi.org/{doi}"
        doi_str = f"https://doi.org/{doi}" if doi else url

        apa_pieces = [f"{authors} ({year}).", f"{title}."]
        if venue_full:
            apa_pieces.append(f"{venue_full}.")
        if doi_str:
            apa_pieces.append(doi_str)
        apa = " ".join(apa_pieces)

        entries.append({
            "key": key,
            "entry_type": entry_type,
            "authors": authors,
            "year": year,
            "title": title,
            "venue": venue_full,
            "doi": doi,
            "url": url,
            "apa_citation": apa,
            "category": _classify_ref(key),
        })

    entries.sort(key=lambda e: (e["authors"].lower(), e["year"], e["key"]))
    out = DATA_OUT / "references.json"
    out.write_text(json.dumps({"count": len(entries), "references": entries}, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf-8")
    print(f"Wrote {out.relative_to(REPO_ROOT)} ({len(entries)} entries, {out.stat().st_size} bytes)")


def main() -> None:
    DATA_OUT.mkdir(parents=True, exist_ok=True)
    export_basemap()
    export_quadrats()
    export_kde_grids()
    export_references()


if __name__ == "__main__":
    main()
