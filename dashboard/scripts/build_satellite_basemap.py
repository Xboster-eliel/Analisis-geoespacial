"""Download public Esri World Imagery + World Boundaries and Places tiles and
reproject exactly to EPSG:9377 view_bounds_km = [4430, 1940, 5025, 2660].
"""

from __future__ import annotations

import io
import math
import urllib.request
from pathlib import Path

import numpy as np
from affine import Affine
from PIL import Image
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "dashboard" / "data"

WORLD_HALF = 20037508.342789244
ZOOM = 7
TILE_SIZE = 256

# Generous WGS84 bbox covering EPSG:9377 [4430..5025 km, 1940..2660 km]
LON_MIN, LON_MAX = -78.6, -72.3
LAT_MIN, LAT_MAX = 3.0, 10.4

# Destination EPSG:9377 (meters) exact match to view_bounds_km = [4430, 1940, 5025, 2660]
DST_LEFT, DST_BOTTOM, DST_RIGHT, DST_TOP = 4430000.0, 1940000.0, 5025000.0, 2660000.0
DST_W, DST_H = 1190, 1440  # exact 500 m/px


def lonlat_to_tile(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 1 << z
    tx = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat)
    ty = int((1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n)
    return tx, ty


def fetch_mosaic(url_template: str, mode: str) -> tuple[np.ndarray, Affine]:
    tx0, ty1 = lonlat_to_tile(LON_MIN, LAT_MIN, ZOOM)
    tx1, ty0 = lonlat_to_tile(LON_MAX, LAT_MAX, ZOOM)

    nx = tx1 - tx0 + 1
    ny = ty1 - ty0 + 1
    channels = 4 if mode == "RGBA" else 3
    mosaic = Image.new(mode, (nx * TILE_SIZE, ny * TILE_SIZE))

    for ix, tx in enumerate(range(tx0, tx1 + 1)):
        for iy, ty in enumerate(range(ty0, ty1 + 1)):
            url = url_template.format(z=ZOOM, x=tx, y=ty)
            req = urllib.request.Request(
                url, headers={"User-Agent": "MCS-Spatial-Dashboard/1.0"}
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read()
            tile = Image.open(io.BytesIO(raw)).convert(mode)
            mosaic.paste(tile, (ix * TILE_SIZE, iy * TILE_SIZE))

    arr = np.asarray(mosaic)
    # Convert (H, W, C) -> (C, H, W)
    src = np.moveaxis(arr, -1, 0).copy()
    assert src.shape[0] == channels

    n_tiles = 1 << ZOOM
    tile_span_m = (2.0 * WORLD_HALF) / n_tiles
    res_m = tile_span_m / TILE_SIZE
    x_left = -WORLD_HALF + tx0 * tile_span_m
    y_top = WORLD_HALF - ty0 * tile_span_m
    src_transform = Affine(res_m, 0.0, x_left, 0.0, -res_m, y_top)
    return src, src_transform


def reproject_to_9377(
    src: np.ndarray,
    src_transform: Affine,
    resampling: Resampling,
) -> np.ndarray:
    bands = src.shape[0]
    dst = np.zeros((bands, DST_H, DST_W), dtype=np.uint8)
    dst_transform = from_bounds(DST_LEFT, DST_BOTTOM, DST_RIGHT, DST_TOP, DST_W, DST_H)

    for b in range(bands):
        reproject(
            source=src[b],
            destination=dst[b],
            src_transform=src_transform,
            src_crs="EPSG:3857",
            dst_transform=dst_transform,
            dst_crs="EPSG:9377",
            resampling=resampling,
        )
    return np.moveaxis(dst, 0, -1)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading & reprojecting Esri World Imagery + Labels at z={ZOOM}...")

    sat_src, sat_tr = fetch_mosaic(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        mode="RGB",
    )
    sat_9377 = reproject_to_9377(sat_src, sat_tr, Resampling.lanczos)
    sat_path = OUT_DIR / "basemap_satellite_9377.jpg"
    Image.fromarray(sat_9377, mode="RGB").save(sat_path, format="JPEG", quality=88, optimize=True)
    print(f"Wrote {sat_path} ({sat_path.stat().st_size} bytes, shape={sat_9377.shape})")

    lbl_src, lbl_tr = fetch_mosaic(
        "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
        mode="RGBA",
    )
    lbl_9377 = reproject_to_9377(lbl_src, lbl_tr, Resampling.bilinear)
    lbl_path = OUT_DIR / "basemap_labels_9377.png"
    Image.fromarray(lbl_9377, mode="RGBA").save(lbl_path, format="PNG", optimize=True)
    print(f"Wrote {lbl_path} ({lbl_path.stat().st_size} bytes, shape={lbl_9377.shape})")


if __name__ == "__main__":
    main()
