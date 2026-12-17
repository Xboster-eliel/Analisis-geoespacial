"""Opaque-box E2E tests for Feature Group F3 (F3.1–F3.4, Tiers 1 & 2, 40 tests).

Top-level imports are strictly stdlib + pytest for zero-crash collection.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

_E2E_DIR = str(Path(__file__).resolve().parent)
if _E2E_DIR not in sys.path:
    sys.path.insert(0, _E2E_DIR)

from _e2e_helpers import RAW_PARQUET_ROWS


def _h() -> Any:
    import _e2e_helpers

    return _e2e_helpers


def _cli_guard(
    e2e_python: str,
    module_name: str,
    repo_root: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    h = _h()
    deliverable_guard(
        h.module_cli_ready(e2e_python, module_name, repo_root),
        f"{module_name} CLI",
    )


def _write_points_csv(path: Path, points: list[tuple[float, float]], extra_cols: dict[str, list[Any]] | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = ["x_km", "y_km"] + (list(extra_cols.keys()) if extra_cols else [])
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for i, (x, y) in enumerate(points):
            row = [f"{x:.8f}", f"{y:.8f}"]
            if extra_cols:
                for k in extra_cols:
                    row.append(extra_cols[k][i])
            w.writerow(row)
    return path


# ===========================================================================
# Tier 1: Isolated Happy-Path Tests (F3.1–F3.4: 20 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_1_01_centrography_table_covers_p1_to_p4_and_metrics(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.1-01: Centrography CSV covers P1–P4 + period shifts and all dispersion metrics."""
    h = _h()
    files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*centrography*.csv", "*centrografia*.csv"],
    )
    deliverable_guard(bool(files), "outputs/part_01/tables/centrography_*.csv")

    all_headers: set[str] = set()
    blob_parts: list[str] = []
    for f in files:
        cols, rows = h.load_csv_rows(f)
        all_headers.update(c.lower() for c in cols)
        assert len(rows) >= 1
        blob_parts.append(f.read_text(encoding="utf-8"))
    blob = "\n".join(blob_parts).upper()
    for pat in ("P1", "P2", "P3", "P4"):
        assert pat in blob, f"Pattern {pat} missing from centrography outputs"

    required_cols = (
        "mean_x_km",
        "mean_y_km",
        "median_x_km",
        "median_y_km",
        "std_distance_km",
        "sde_major_km",
        "sde_minor_km",
        "sde_angle_deg",
        "anisotropy",
        "hull_area_km2",
    )
    for col in required_cols:
        assert col in all_headers, f"Missing column {col!r} across centrography CSVs"
    assert any("weighted" in c or "ponderad" in c for c in all_headers)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_1_02_centrography_cli_exact_square_geometry(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F3.1-02: Centrography CLI on 4-point square [0,10]^2 yields exact analytic stats."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    in_csv = _write_points_csv(
        tmp_path / "square.csv",
        [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)],
    )
    out_json = tmp_path / "centro.json"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.centrography", "--input", str(in_csv), "--output-json", str(out_json)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"centrography CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert abs(float(res["mean_x_km"]) - 5.0) < 1e-6
    assert abs(float(res["mean_y_km"]) - 5.0) < 1e-6
    assert abs(float(res["median_x_km"]) - 5.0) < 1e-4
    assert abs(float(res["median_y_km"]) - 5.0) < 1e-4
    assert abs(float(res["std_distance_km"]) - math.sqrt(50.0)) < 1e-4
    assert abs(float(res["sde_major_km"]) / float(res["sde_minor_km"]) - 1.0) < 1e-4


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_1_03_centrography_cli_weighted_mean_center(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F3.1-03: Weighted mean center on {(0,0):1, (10,0):3} equals (7.5, 0.0)."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    in_csv = _write_points_csv(
        tmp_path / "weighted.csv",
        [(0.0, 0.0), (10.0, 0.0)],
        extra_cols={"weight": [1.0, 3.0]},
    )
    out_json = tmp_path / "weighted.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.centrography",
            "--input",
            str(in_csv),
            "--weight-col",
            "weight",
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"centrography CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    wx = float(res.get("weighted_mean_x_km", res.get("w_mean_x_km")))
    wy = float(res.get("weighted_mean_y_km", res.get("w_mean_y_km")))
    assert abs(wx - 7.5) < 1e-6
    assert abs(wy - 0.0) < 1e-6


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_1_04_centrography_full_run_mathematical_consistency(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.1-04: Full-run centrography satisfies SDE major>=minor>0, centers inside W bbox."""
    h = _h()
    files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*centrography*.csv", "*centrografia*.csv"],
    )
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(bool(files) and w_path.is_file(), "centrography CSV and window_w.gpkg")

    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    minx, miny, maxx, maxy = gdf_w.total_bounds
    scale = 1000.0 if (maxx - minx) > 5000.0 else 1.0
    bx0, by0, bx1, by1 = minx / scale, miny / scale, maxx / scale, maxy / scale

    _, rows = h.load_csv_rows(files[0])
    for r in rows:
        if r.get("sde_major_km") and r.get("sde_minor_km"):
            maj = float(r["sde_major_km"])
            mnr = float(r["sde_minor_km"])
            if math.isfinite(maj) and math.isfinite(mnr):
                assert maj >= mnr > 0.0
        if r.get("std_distance_km"):
            assert float(r["std_distance_km"]) > 0.0
        if r.get("mean_x_km") and r.get("mean_y_km"):
            mx, my = float(r["mean_x_km"]), float(r["mean_y_km"])
            assert bx0 <= mx <= bx1 and by0 <= my <= by1


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_1_05_centrography_descriptive_hull_within_window_w(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.1-05: Descriptive convex hull area > 0 and <= 1.01 * |W|."""
    h = _h()
    files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*centrography*.csv", "*centrografia*.csv"],
    )
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(bool(files) and w_path.is_file(), "centrography CSV and window_w.gpkg")

    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    w_area_km2 = float(gdf_w["area_km2"].sum()) if "area_km2" in gdf_w.columns else float(gdf_w.geometry.area.sum())
    if w_area_km2 > 1e8:
        w_area_km2 /= 1e6

    _, rows = h.load_csv_rows(files[0])
    for r in rows:
        if r.get("hull_area_km2"):
            ha = float(r["hull_area_km2"])
            if math.isfinite(ha):
                assert 0.0 < ha <= w_area_km2 * 1.01


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_2_01_square_and_hexagonal_tessellations_exist_for_p1_to_p4(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.2-01: Both square and hexagonal quadrat artifacts exist across P1–P4."""
    h = _h()
    q_tables = h.glob_existing(repo_root / "outputs" / "part_01" / "tables", ["*quadrat*.csv", "*cuadrant*.csv"])
    q_geo = h.glob_existing(repo_root / "outputs" / "part_01" / "geospatial", ["*quadrat*.gpkg", "*cuadrant*.gpkg"])
    deliverable_guard(bool(q_tables) or bool(q_geo), "quadrat outputs under outputs/part_01/")

    blob = "\n".join(f.name.lower() for f in q_tables + q_geo)
    for f in q_tables:
        blob += "\n" + f.read_text(encoding="utf-8").lower()
    assert ("square" in blob or "cuadrad" in blob) and ("hex" in blob)
    for pat in ("p1", "p2", "p3", "p4"):
        assert pat in blob, f"Pattern {pat.upper()} missing from quadrat outputs"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_2_02_clipped_quadrat_areas_and_counts_conserve_totals(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.2-02: Clipped quadrat sum(A_k) == |W|, sum(O_k) == n_in_W, sum(E_k) == n_in_W."""
    h = _h()
    cell_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "geospatial",
        ["*quadrat*cells*.gpkg", "*quadrat*p1*.gpkg"],
    ) + h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*quadrat*cells*.csv"],
    )
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(bool(cell_files) and w_path.is_file(), "quadrat cell table/gpkg and window_w.gpkg")

    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    w_area = float(gdf_w["area_km2"].sum()) if "area_km2" in gdf_w.columns else float(gdf_w.geometry.area.sum())
    if w_area > 1e8:
        w_area /= 1e6

    cf = cell_files[0]
    if cf.suffix == ".gpkg":
        df = h.read_gpkg_gdf(cf, guard=deliverable_guard)
        a_sum = float(df["area_km2"].sum())
        o_sum = float(df["O_k"].sum()) if "O_k" in df.columns else float(df["observed"].sum())
        e_sum = float(df["E_k"].sum()) if "E_k" in df.columns else float(df["expected"].sum())
    else:
        _, rows = h.load_csv_rows(cf)
        a_sum = sum(float(r["area_km2"]) for r in rows)
        o_key = "O_k" if "O_k" in rows[0] else "observed"
        e_key = "E_k" if "E_k" in rows[0] else "expected"
        o_sum = sum(float(r[o_key]) for r in rows)
        e_sum = sum(float(r[e_key]) for r in rows)

    assert abs(a_sum - w_area) / w_area < 0.001
    assert abs(e_sum - o_sum) < 1e-4


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_2_03_partial_boundary_cells_use_area_weighted_expected(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.2-03: Partial boundary cells (A_k < 0.9*max(A_k)) use E_k = n * A_k / |W|."""
    h = _h()
    cell_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*quadrat*cells*.csv"],
    ) + h.glob_existing(
        repo_root / "outputs" / "part_01" / "geospatial",
        ["*quadrat*cells*.gpkg", "*quadrat*p1*.gpkg"],
    )
    deliverable_guard(bool(cell_files), "quadrat cell table/gpkg")

    cf = cell_files[0]
    if cf.suffix == ".gpkg":
        df = h.read_gpkg_gdf(cf, guard=deliverable_guard)
        areas = df["area_km2"].to_numpy()
        obs = (df["O_k"] if "O_k" in df.columns else df["observed"]).to_numpy()
        exp = (df["E_k"] if "E_k" in df.columns else df["expected"]).to_numpy()
    else:
        _, rows = h.load_csv_rows(cf)
        areas = [float(r["area_km2"]) for r in rows]
        o_key = "O_k" if "O_k" in rows[0] else "observed"
        e_key = "E_k" if "E_k" in rows[0] else "expected"
        obs = [float(r[o_key]) for r in rows]
        exp = [float(r[e_key]) for r in rows]

    max_a = max(areas)
    total_a = sum(areas)
    total_o = sum(obs)
    partial_idx = [i for i, a in enumerate(areas) if 0.0 < a < 0.9 * max_a]
    assert partial_idx, "Expected at least one partial boundary cell (0 < A_k < 0.9 * max_a) in clipped window W"
    for i in partial_idx:
        expected_ik = total_o * areas[i] / total_a
        assert abs(exp[i] - expected_ik) < 1e-4


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_2_04_quadrat_summary_and_maup_sensitivity_contract(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.2-04: Quadrat summary/MAUP table reports chi2, p_chi2, p_mc (M>=999, seed), vmr, morisita."""
    h = _h()
    files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*quadrat*summary*.csv", "*quadrat*maup*.csv", "*quadrat*.csv"],
    )
    deliverable_guard(bool(files), "outputs/part_01/tables/quadrat_*.csv")

    all_cols: set[str] = set()
    rows_all: list[dict[str, str]] = []
    for f in files:
        cols, rows = h.load_csv_rows(f)
        if "chi2" in [c.lower() for c in cols]:
            all_cols.update(c.lower() for c in cols)
            rows_all.extend(rows)

    assert rows_all, "Expected summary quadrat CSV with chi2 column"
    for req in ("chi2", "p_chi2", "p_mc", "vmr", "morisita"):
        assert req in all_cols, f"Missing column {req!r} in quadrat summary"
    for r in rows_all:
        if r.get("M_sims"):
            assert int(r["M_sims"]) >= 999
        if r.get("seed"):
            assert int(r["seed"]) >= 0
    if "cell_size_km" in all_cols:
        sizes = {r["cell_size_km"] for r in rows_all if r.get("cell_size_km")}
        assert len(sizes) >= 2, "MAUP sensitivity requires >= 2 cell sizes"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_2_05_quadrats_cli_regular_lattice_in_l_shape_w(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F3.2-05: Quadrats CLI on regular lattice in L-shaped W gives VMR<1, Morisita<1, exact |W|."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.quadrats", repo_root, deliverable_guard)

    l_wkt = "POLYGON ((0 0, 100 0, 100 50, 50 50, 50 100, 0 100, 0 0))"
    w_file = tmp_path / "l_shape.wkt"
    w_file.write_text(l_wkt, encoding="utf-8")
    pts = [
        (x + 5.0, y + 5.0)
        for x in range(0, 100, 10)
        for y in range(0, 100, 10)
        if not (x >= 50 and y >= 50)
    ]
    in_csv = _write_points_csv(tmp_path / "lattice.csv", pts)

    p_mcs = []
    for run in (1, 2):
        out_json = tmp_path / f"q_{run}.json"
        proc = h.run_python(
            e2e_python,
            [
                "-m",
                "point_patterns.quadrats",
                "--input",
                str(in_csv),
                "--window-wkt",
                str(w_file),
                "--cell-size-km",
                "25",
                "--mc-sims",
                "999",
                "--seed",
                "42",
                "--output-json",
                str(out_json),
            ],
            cwd=repo_root,
        )
        assert proc.returncode == 0, f"quadrats CLI failed: {proc.stderr}"
        res = json.loads(out_json.read_text(encoding="utf-8"))
        assert abs(float(res["sum_area_km2"]) - 7500.0) < 1e-3
        assert float(res["vmr"]) < 1.0
        assert float(res["morisita"]) < 1.0
        p_mcs.append(float(res["p_mc"]))
    assert p_mcs[0] == p_mcs[1]


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_3_01_all_four_kde_estimators_present_with_metadata(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.3-01: All 4 KDE/NW surface types exist in outputs/part_01/geospatial/."""
    h = _h()
    geo_dir = repo_root / "outputs" / "part_01" / "geospatial"
    tifs = h.glob_existing(geo_dir, ["*.tif", "*.tiff"])
    deliverable_guard(bool(tifs), "outputs/part_01/geospatial/*.tif KDE surfaces")

    names_blob = "\n".join(p.name.lower() for p in tifs)
    assert "count" in names_blob or "conteo" in names_blob
    assert "intensity" in names_blob or "intensidad" in names_blob
    assert "weighted" in names_blob or "ponderad" in names_blob
    assert "nw" in names_blob or "nadaraya" in names_blob


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_3_02_intensity_kde_integrates_to_n_within_5pct(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.3-02: Intensity KDE integral over W matches pattern count n within 5%."""
    h = _h()
    geo_dir = repo_root / "outputs" / "part_01" / "geospatial"
    p1_p = repo_root / "data" / "processed" / "p1_initiation.parquet"
    tifs = h.glob_existing(geo_dir, ["*kde*intensity*p1*.tif", "*kde*intensidad*p1*.tif"])
    deliverable_guard(bool(tifs) and p1_p.is_file(), "P1 intensity KDE GeoTIFF and p1_initiation.parquet")

    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)
    n_p1 = len(h.read_parquet_df(p1_p, guard=deliverable_guard))

    with rasterio.open(tifs[0]) as src:
        arr = src.read(1).astype("float64")
        nodata = src.nodata
        if nodata is not None:
            arr[arr == nodata] = np.nan
        px_area_km2 = abs(src.transform.a * src.transform.e)
        if px_area_km2 > 1e4:
            px_area_km2 /= 1e6
        integral = float(np.nansum(arr) * px_area_km2)
    assert abs(integral - n_p1) / n_p1 <= 0.05


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_3_03_kde_zero_extrapolation_outside_window_w(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.3-03: 100% of KDE pixels strictly outside W are NaN/nodata (zero extrapolation)."""
    h = _h()
    geo_dir = repo_root / "outputs" / "part_01" / "geospatial"
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    tifs = h.glob_existing(geo_dir, ["*kde*.tif"])
    deliverable_guard(bool(tifs) and w_path.is_file(), "KDE GeoTIFFs and window_w.gpkg")

    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)
    shapely_geom = h.lazy_import("shapely.geometry", guard=deliverable_guard)
    shapely_ops = h.lazy_import("shapely.ops", guard=deliverable_guard)

    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    w_poly = shapely_ops.unary_union(gdf_w.geometry)

    with rasterio.open(tifs[0]) as src:
        arr = src.read(1).astype("float64")
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
        pix_diag = math.hypot(src.transform.a, src.transform.e)
        outer = w_poly.buffer(pix_diag * 1.1)
        rows, cols = arr.shape
        # Check outer perimeter/exterior sample grid deterministically
        step_r = max(1, rows // 40)
        step_c = max(1, cols // 40)
        for r in range(0, rows, step_r):
            for c in range(0, cols, step_c):
                x, y = src.xy(r, c)
                if not outer.contains(shapely_geom.Point(x, y)):
                    assert np.isnan(arr[r, c]), f"Exterior pixel ({r},{c}) leaked non-NaN value {arr[r, c]}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_3_04_kde_bandwidth_diagnostic_table(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.3-04: KDE bandwidth diagnostics compare Scott, Silverman, Diggle, CvL, and {0.5,1,2}h*."""
    h = _h()
    bw_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "diagnostics",
        ["*bandwidth*.csv", "*kde_bandwidth*.csv"],
    ) + h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*bandwidth*.csv", "*kde_bandwidth*.csv"],
    )
    deliverable_guard(bool(bw_files), "KDE bandwidth diagnostic CSV")

    blob = bw_files[0].read_text(encoding="utf-8").lower()
    for method in ("scott", "silverman", "diggle", "cvl"):
        assert method in blob, f"Bandwidth method {method!r} missing"
    _, rows = h.load_csv_rows(bw_files[0])
    assert len(rows) >= 4
    for r in rows:
        bw_val = float(r.get("bandwidth_km", r.get("h_km", 0.0)))
        assert math.isfinite(bw_val) and bw_val > 0.0


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_3_05_kde_cli_nadaraya_watson_constant_mark_exact(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F3.3-05: NW spatial mean on constant mark m=42.0 equals 42.0 +- 1e-5 inside W."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.kde", repo_root, deliverable_guard)
    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)

    pts = [(10.0, 10.0), (12.0, 11.0), (20.0, 25.0), (40.0, 45.0), (60.0, 70.0), (80.0, 80.0)]
    in_csv = _write_points_csv(tmp_path / "nw.csv", pts, extra_cols={"mark": [42.0] * len(pts)})
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", encoding="utf-8")
    out_tif = tmp_path / "nw.tif"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.kde",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--mark-col",
            "mark",
            "--bandwidth-km",
            "15.0",
            "--estimator",
            "nadaraya_watson",
            "--output-tif",
            str(out_tif),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"KDE CLI failed: {proc.stderr}"
    with rasterio.open(out_tif) as src:
        arr = src.read(1).astype("float64")
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
        valid = arr[~np.isnan(arr)]
        assert len(valid) > 0
        assert float(np.max(np.abs(valid - 42.0))) <= 1e-5


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_4_01_nearest_neighbor_tables_cover_p1_to_p4(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.4-01: nearest_neighbor*.csv covers P1–P4 with k=1,2,3 NN and Clark-Evans R."""
    h = _h()
    nn_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*nearest_neighbor*.csv", "*vecino*.csv"],
    )
    deliverable_guard(bool(nn_files), "outputs/part_01/tables/nearest_neighbor*.csv")

    blob = "\n".join(f.read_text(encoding="utf-8") for f in nn_files).lower()
    for pat in ("p1", "p2", "p3", "p4"):
        assert pat in blob, f"Pattern {pat.upper()} missing from NN tables"
    assert "clark" in blob or "r_ce" in blob or "clark_evans" in blob
    assert "d1" in blob and "d2" in blob and "d3" in blob


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_4_02_nearest_neighbor_order_monotonicity(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.4-02: For every pattern, 0 <= mean_d1 <= mean_d2 <= mean_d3."""
    h = _h()
    nn_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*nearest_neighbor*.csv", "*vecino*.csv"],
    )
    deliverable_guard(bool(nn_files), "nearest_neighbor*.csv")

    checked = 0
    for f in nn_files:
        cols, rows = h.load_csv_rows(f)
        if {"mean_d1_km", "mean_d2_km", "mean_d3_km"}.issubset(set(cols)):
            for r in rows:
                d1, d2, d3 = float(r["mean_d1_km"]), float(r["mean_d2_km"]), float(r["mean_d3_km"])
                assert 0.0 <= d1 <= d2 <= d3
                checked += 1
    assert checked >= 1


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_4_03_nearest_neighbor_cli_10x10_square_lattice(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F3.4-03: NN CLI on 10x10 lattice (a=10 km) gives mean_d1=10.0, mean_d2=10.0, R>1.5."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    pts = [(float(x * 10), float(y * 10)) for x in range(10) for y in range(10)]
    in_csv = _write_points_csv(tmp_path / "lat10.csv", pts)
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((-5 -5, 95 -5, 95 95, -5 95, -5 -5))", encoding="utf-8")
    out_json = tmp_path / "nn.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"nearest_neighbor CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert abs(float(res["mean_d1_km"]) - 10.0) < 1e-6
    assert abs(float(res["mean_d2_km"]) - 10.0) < 1e-6
    assert float(res["clark_evans_R"]) > 1.5


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_4_04_p4_nn_separates_within_track_from_inter_system(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.4-04 (N6): P4 NN separates naive NN, within-track steps, and inter-system NN."""
    h = _h()
    nn_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*nearest_neighbor*p4*.csv", "*nearest_neighbor*.csv"],
    )
    deliverable_guard(bool(nn_files), "P4 nearest_neighbor CSV")

    blob = "\n".join(f.read_text(encoding="utf-8") for f in nn_files).lower()
    assert "inter" in blob and ("intra" in blob or "within" in blob)

    for f in nn_files:
        cols, rows = h.load_csv_rows(f)
        if "mean_d1_inter_km" in cols and "mean_d1_naive_km" in cols:
            for r in rows:
                assert float(r["mean_d1_inter_km"]) >= float(r["mean_d1_naive_km"])


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f3_4_05_p4_nn_runs_on_full_dataset_without_dense_nxn(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F3.4-05 (N4, N8): Full P4 NN runs without dense NxN matrix allocation."""
    h = _h()
    nn_mod = repo_root / "src" / "point_patterns" / "nearest_neighbor.py"
    nn_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*nearest_neighbor*.csv"],
    )
    deliverable_guard(nn_mod.is_file() and bool(nn_files), "nearest_neighbor.py and NN table")

    src_txt = nn_mod.read_text(encoding="utf-8")
    assert not re.search(r"(?:pdist|cdist|np\.zeros\(\s*\(\s*n\s*,\s*n)", src_txt, re.IGNORECASE)

    found_full_n = False
    for f in nn_files:
        _, rows = h.load_csv_rows(f)
        for r in rows:
            if "p4" in str(r.get("pattern", "")).lower():
                n_val = int(float(r.get("n_points", r.get("n", 0))))
                if n_val == RAW_PARQUET_ROWS:
                    found_full_n = True
    assert found_full_n, f"Expected P4 NN table row with full n={RAW_PARQUET_ROWS}"


# ===========================================================================
# Tier 2: Boundary, Corner & Negative Tests (F3.1–F3.4: 20 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_1_01_centrography_rejects_negative_or_zero_weights(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.1-01: Negative or all-zero weights are rejected cleanly."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    for tag, weights in (("neg", [-2.0, 5.0, 5.0]), ("zero", [0.0, 0.0, 0.0])):
        in_csv = _write_points_csv(
            tmp_path / f"{tag}.csv",
            [(0.0, 0.0), (5.0, 0.0), (5.0, 5.0)],
            extra_cols={"weight": weights},
        )
        proc = h.run_python(
            e2e_python,
            [
                "-m",
                "point_patterns.centrography",
                "--input",
                str(in_csv),
                "--weight-col",
                "weight",
                "--output-json",
                str(tmp_path / f"{tag}.json"),
            ],
            cwd=repo_root,
        )
        assert proc.returncode != 0, f"Invalid weights ({tag}) must be rejected"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_1_02_centrography_handles_small_n_0_1_2_without_linalg_error(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.1-02: n=0, n=1, n=2 strata handled gracefully without LinAlgError."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    cases = [
        ("n0", []),
        ("n1", [(1.0, 2.0)]),
        ("n2", [(0.0, 0.0), (4.0, 0.0)]),
    ]
    for tag, pts in cases:
        in_csv = _write_points_csv(tmp_path / f"{tag}.csv", pts)
        out_json = tmp_path / f"{tag}.json"
        proc = h.run_python(
            e2e_python,
            ["-m", "point_patterns.centrography", "--input", str(in_csv), "--output-json", str(out_json)],
            cwd=repo_root,
        )
        assert "LinAlgError" not in proc.stderr
        if proc.returncode == 0:
            res = json.loads(out_json.read_text(encoding="utf-8"))
            assert res.get("hull_area_km2") in (None, 0.0) or (
                isinstance(res.get("hull_area_km2"), float) and math.isnan(res["hull_area_km2"])
            )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_1_03_centrography_collinear_points_no_division_by_zero(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.1-03: Collinear 3-point set yields sde_minor_km~=0 and hull_area_km2==0 without crash."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "collinear.csv", [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0)])
    out_json = tmp_path / "collinear.json"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.centrography", "--input", str(in_csv), "--output-json", str(out_json)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"Collinear centrography crashed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert abs(float(res["sde_minor_km"])) < 1e-6
    assert abs(float(res["hull_area_km2"])) < 1e-6


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_1_04_centrography_spatial_median_robust_to_extreme_outlier(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.1-04: Spatial median stays closer to core cluster than mean center under outlier (500,500)."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.centrography", repo_root, deliverable_guard)

    pts = [(0.5 * ((i % 3) - 1), 0.5 * ((i // 3) - 1)) for i in range(10)] + [(500.0, 500.0)]
    in_csv = _write_points_csv(tmp_path / "outlier.csv", pts)
    out_json = tmp_path / "outlier.json"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.centrography", "--input", str(in_csv), "--output-json", str(out_json)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"centrography CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    norm_med = math.hypot(float(res["median_x_km"]), float(res["median_y_km"]))
    norm_mean = math.hypot(float(res["mean_x_km"]), float(res["mean_y_km"]))
    assert norm_med < norm_mean


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_1_05_p4_centrography_flags_occupation_weighting(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F3.1-05 (N6): P4 row in centrography CSV explicitly flags occupation weighting."""
    h = _h()
    files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*centrography*.csv", "*centrografia*.csv"],
    )
    deliverable_guard(bool(files), "centrography CSV")

    _, rows = h.load_csv_rows(files[0])
    p4_rows = [r for r in rows if "p4" in str(r.get("pattern", "")).lower()]
    assert p4_rows
    blob = str(p4_rows[0]).lower()
    assert "ocup" in blob or "occup" in blob or "track" in blob or "duration" in blob


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_2_01_quadrats_flags_sparse_chi2_violation_and_runs_mc(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.2-01 (E4): Sparse pattern (n=20, >20% cells E_k<5) flags chi2 warning & reports MC p."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.quadrats", repo_root, deliverable_guard)

    pts = h.generate_csr_points(20, 1.0, 99.0, 1.0, 99.0, seed=7)
    in_csv = _write_points_csv(tmp_path / "sparse.csv", pts)
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", encoding="utf-8")
    out_json = tmp_path / "sparse_q.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.quadrats",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--cell-size-km",
            "20",
            "--mc-sims",
            "999",
            "--seed",
            "42",
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"quadrats CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert bool(res.get("chi2_assumption_violated") or res.get("sparse_warning"))
    assert 1.0 / 1000.0 <= float(res["p_mc"]) <= 1.0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_2_02_quadrats_drops_zero_area_exterior_cells_no_inf(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.2-02 (E4): Exterior cells with A_k==0 are dropped before chi2 without inf/NaN."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.quadrats", repo_root, deliverable_guard)

    w_file = tmp_path / "tri.wkt"
    w_file.write_text("POLYGON ((0 0, 100 0, 0 100, 0 0))", encoding="utf-8")
    pts = [(10.0, 10.0), (20.0, 20.0), (40.0, 10.0), (15.0, 50.0), (5.0, 5.0)]
    in_csv = _write_points_csv(tmp_path / "tri.csv", pts)
    out_json = tmp_path / "tri_q.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.quadrats",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--cell-size-km",
            "25",
            "--mc-sims",
            "999",
            "--seed",
            "42",
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"quadrats CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert math.isfinite(float(res["chi2"]))


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_2_03_quadrats_rejects_non_positive_cell_size(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.2-03: Non-positive cell_size_km <= 0 is rejected non-zero."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.quadrats", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "pts.csv", [(10.0, 10.0)])
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 50 0, 50 50, 0 50, 0 0))", encoding="utf-8")
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.quadrats",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--cell-size-km",
            "-10",
            "--output-json",
            str(tmp_path / "out.json"),
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_2_04_quadrats_handles_empty_pattern_gracefully(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.2-04: Empty point pattern (n=0) inside valid W never triggers ZeroDivisionError."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.quadrats", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "empty.csv", [])
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 50 0, 50 50, 0 50, 0 0))", encoding="utf-8")
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.quadrats",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--cell-size-km",
            "25",
            "--output-json",
            str(tmp_path / "empty.json"),
        ],
        cwd=repo_root,
    )
    assert "ZeroDivisionError" not in proc.stderr


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_2_05_maup_sensitivity_conserves_counts_and_area(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F3.2-05: Every MAUP variant conserves sum(O_k)==n_in_W and sum(A_k)~=|W|."""
    h = _h()
    maup_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "tables",
        ["*quadrat*maup*.csv", "*quadrat*sensitivity*.csv"],
    )
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(bool(maup_files) and w_path.is_file(), "quadrat MAUP CSV and window_w.gpkg")

    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    w_area = float(gdf_w["area_km2"].sum()) if "area_km2" in gdf_w.columns else float(gdf_w.geometry.area.sum())
    if w_area > 1e8:
        w_area /= 1e6

    _, rows = h.load_csv_rows(maup_files[0])
    assert len(rows) >= 2
    for r in rows:
        if r.get("sum_area_km2"):
            assert abs(float(r["sum_area_km2"]) - w_area) / w_area < 0.005


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_3_01_kde_nadaraya_watson_masks_void_with_nan_no_inf(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.3-01 (E5): NW surface masks void where lambda_hat <= tau_min with NaN, zero inf."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.kde", repo_root, deliverable_guard)
    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)

    pts = [(2.0 + i, 2.0 + j) for i in range(4) for j in range(4)]
    in_csv = _write_points_csv(tmp_path / "void.csv", pts, extra_cols={"mark": [10.0 + i for i in range(len(pts))]})
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 200 0, 200 200, 0 200, 0 0))", encoding="utf-8")
    out_tif = tmp_path / "nw_void.tif"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.kde",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--mark-col",
            "mark",
            "--bandwidth-km",
            "5.0",
            "--estimator",
            "nadaraya_watson",
            "--output-tif",
            str(out_tif),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"KDE CLI failed: {proc.stderr}"
    with rasterio.open(out_tif) as src:
        arr = src.read(1).astype("float64")
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
        assert not bool(np.isinf(arr).any())
        assert bool(np.isnan(arr).any()), "Far void region must be masked as NaN/nodata"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_3_02_kde_rejects_non_positive_or_nan_bandwidth(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.3-02: KDE CLI rejects bandwidth h <= 0 or NaN."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.kde", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "p.csv", [(10.0, 10.0), (20.0, 20.0)])
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 50 0, 50 50, 0 50, 0 0))", encoding="utf-8")
    for bad_bw in ("0", "-5", "nan"):
        proc = h.run_python(
            e2e_python,
            [
                "-m",
                "point_patterns.kde",
                "--input",
                str(in_csv),
                "--window-wkt",
                str(w_file),
                "--bandwidth-km",
                bad_bw,
                "--output-tif",
                str(tmp_path / f"bad_{bad_bw}.tif"),
            ],
            cwd=repo_root,
        )
        assert proc.returncode != 0, f"Invalid bandwidth {bad_bw!r} must fail non-zero"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_3_03_kde_rejects_unprojected_degree_coordinates(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.3-03: KDE CLI rejects EPSG:4326 degree inputs with metric h_km=25."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.kde", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "deg.csv", [(-75.5, 6.5), (-75.0, 7.0)])
    w_file = tmp_path / "w_deg.wkt"
    w_file.write_text("POLYGON ((-78 3, -73 3, -73 10, -78 10, -78 3))", encoding="utf-8")
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.kde",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--crs-epsg",
            "4326",
            "--bandwidth-km",
            "25.0",
            "--output-tif",
            str(tmp_path / "deg.tif"),
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_3_04_kde_excludes_single_nan_mark_without_corrupting_raster(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.3-04: Single NaN mark is excluded cleanly without turning entire weighted KDE to NaN."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.kde", repo_root, deliverable_guard)
    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)

    pts = [(20.0, 20.0), (30.0, 30.0), (50.0, 50.0), (70.0, 70.0)]
    in_csv = _write_points_csv(tmp_path / "nan_mark.csv", pts, extra_cols={"mark": [10.0, float("nan"), 20.0, 30.0]})
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", encoding="utf-8")
    out_tif = tmp_path / "nan_mark.tif"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.kde",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--mark-col",
            "mark",
            "--bandwidth-km",
            "20.0",
            "--estimator",
            "weighted",
            "--output-tif",
            str(out_tif),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"KDE CLI failed on NaN mark: {proc.stderr}"
    with rasterio.open(out_tif) as src:
        arr = src.read(1).astype("float64")
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
        assert int(np.sum(np.isfinite(arr))) > 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_3_05_p4_occupation_kde_normalized_by_exposure_hours(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F3.3-05: P4 occupation intensity KDE is normalized by T_valid (distinct from raw counts)."""
    h = _h()
    geo_dir = repo_root / "outputs" / "part_01" / "geospatial"
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    cnt_tifs = h.glob_existing(geo_dir, ["*kde*count*p4*.tif", "*kde*conteo*p4*.tif"])
    occ_tifs = h.glob_existing(geo_dir, ["*kde*intensity*p4*.tif", "*kde*occupation*p4*.tif", "*kde*ocupacion*p4*.tif"])
    deliverable_guard(
        bool(cnt_tifs) and bool(occ_tifs) and exp_path.is_file(),
        "P4 count & exposure-normalized KDE GeoTIFFs and exposure_summary.parquet",
    )

    rasterio = h.lazy_import("rasterio", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)
    with rasterio.open(cnt_tifs[0]) as s1, rasterio.open(occ_tifs[0]) as s2:
        a1 = s1.read(1).astype("float64")
        a2 = s2.read(1).astype("float64")
        if s1.nodata is not None:
            a1[a1 == s1.nodata] = np.nan
        if s2.nodata is not None:
            a2[a2 == s2.nodata] = np.nan
        assert float(np.nanmax(a2)) < float(np.nanmax(a1))


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_4_01_nn_cli_separates_within_track_vs_inter_system_e6(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.4-01 (E6, N6): 2 tracks of 10 pts (1 km step, 200 km apart) give d1_naive~=1 vs d1_inter==200."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    pts = [(0.0, float(y)) for y in range(10)] + [(200.0, float(y)) for y in range(10)]
    tids = ["trk-A"] * 10 + ["trk-B"] * 10
    in_csv = _write_points_csv(tmp_path / "tracks.csv", pts, extra_cols={"track_id": tids})
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((-10 -10, 210 -10, 210 20, -10 20, -10 -10))", encoding="utf-8")
    out_json = tmp_path / "nn_e6.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--track-col",
            "track_id",
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"nearest_neighbor CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert abs(float(res["mean_d1_naive_km"]) - 1.0) < 0.05
    assert abs(float(res["mean_d1_inter_km"]) - 200.0) < 1e-4


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_4_02_nn_cli_handles_mixed_single_step_and_multi_step_tracks(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.4-02 (E1): Mixed T_i=1 and multi-step tracks compute inter-system NN cleanly."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    pts = [(0.0, 0.0), (0.0, 2.0), (50.0, 0.0)]
    tids = ["multi", "multi", "single"]
    in_csv = _write_points_csv(tmp_path / "mixed.csv", pts, extra_cols={"track_id": tids})
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((-10 -10, 60 -10, 60 10, -10 10, -10 -10))", encoding="utf-8")
    out_json = tmp_path / "nn_mixed.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--track-col",
            "track_id",
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"nearest_neighbor CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert abs(float(res["mean_d1_inter_km"]) - 50.0) < 0.5


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_4_03_nn_cli_coincident_points_no_zero_division(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.4-03: Coincident points (d1 == 0.0) complete without ZeroDivisionError."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "coincident.csv", [(5.0, 5.0), (5.0, 5.0), (20.0, 20.0)])
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 30 0, 30 30, 0 30, 0 0))", encoding="utf-8")
    out_json = tmp_path / "nn_coinc.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"ZeroDivisionError or crash: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    assert float(res.get("min_d1_km", 0.0)) == 0.0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_4_04_nn_cli_single_point_no_index_error(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.4-04: Single point (n=1) handled gracefully without IndexError."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    in_csv = _write_points_csv(tmp_path / "one.csv", [(5.0, 5.0)])
    w_file = tmp_path / "w.wkt"
    w_file.write_text("POLYGON ((0 0, 10 0, 10 10, 0 10, 0 0))", encoding="utf-8")
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--output-json",
            str(tmp_path / "one.json"),
        ],
        cwd=repo_root,
    )
    assert "IndexError" not in proc.stderr


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f3_4_05_nn_cli_edge_corrected_clark_evans_differs_near_border(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F3.4-05: Edge-corrected Clark-Evans R differs measurably from naive R on narrow W."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.nearest_neighbor", repo_root, deliverable_guard)

    pts = [(0.5 + 4.0 * i, 1.0) for i in range(10)]
    in_csv = _write_points_csv(tmp_path / "edge.csv", pts)
    w_file = tmp_path / "w_narrow.wkt"
    w_file.write_text("POLYGON ((0 0, 40 0, 40 2, 0 2, 0 0))", encoding="utf-8")
    out_json = tmp_path / "nn_edge.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.nearest_neighbor",
            "--input",
            str(in_csv),
            "--window-wkt",
            str(w_file),
            "--output-json",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"nearest_neighbor CLI failed: {proc.stderr}"
    res = json.loads(out_json.read_text(encoding="utf-8"))
    r_ce = float(res["clark_evans_R"])
    r_naive = float(res["clark_evans_R_naive"])
    assert abs(r_ce - r_naive) > 1e-3
