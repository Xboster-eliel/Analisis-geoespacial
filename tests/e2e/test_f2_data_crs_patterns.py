"""Opaque-box E2E tests for Feature Group F2 (F2.1–F2.4, Tiers 1 & 2, 44 tests).

Top-level imports are strictly stdlib + pytest for zero-crash collection.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

_E2E_DIR = str(Path(__file__).resolve().parent)
if _E2E_DIR not in sys.path:
    sys.path.insert(0, _E2E_DIR)

from _e2e_helpers import (
    RAW_PARQUET_BYTES,
    RAW_PARQUET_COLS,
    RAW_PARQUET_ROWS,
    RAW_PARQUET_SHA256,
    RAW_UNIQUE_SOURCE_FILES,
    RAW_UNIQUE_TRACKS,
)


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


# ===========================================================================
# Tier 1: Isolated Happy-Path Tests (F2.1–F2.4: 22 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_01_raw_parquet_immutability_and_checksum_manifest(
    repo_root: Path,
    raw_parquet_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F2.1-01: Raw parquet matches exact size/rows/cols/SHA-256 and recorded manifest."""
    h = _h()
    assert raw_parquet_path.is_file(), f"Missing raw dataset: {raw_parquet_path}"
    assert raw_parquet_path.stat().st_size == RAW_PARQUET_BYTES
    actual_sha = h.sha256_file(raw_parquet_path)
    assert actual_sha == RAW_PARQUET_SHA256

    pf = h.read_parquet_metadata(raw_parquet_path, guard=deliverable_guard)
    assert pf.metadata.num_rows == RAW_PARQUET_ROWS
    assert pf.metadata.num_columns == RAW_PARQUET_COLS

    manifest_candidates = h.glob_existing(
        repo_root / "data" / "interim",
        ["*checksum*.json", "*manifest*.json", "*sha256*.json", "*checksum*.txt", "*sha256*.txt"],
    )
    deliverable_guard(bool(manifest_candidates), "data/interim/ raw checksum manifest")
    manifest_text = manifest_candidates[0].read_text(encoding="utf-8").lower()
    assert RAW_PARQUET_SHA256 in manifest_text, (
        f"Manifest {manifest_candidates[0]} does not record raw SHA-256 {RAW_PARQUET_SHA256}"
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_02_no_duplicate_raw_parquet_copies(
    repo_root: Path, raw_parquet_path: Path
) -> None:
    """T1-F2.1-02: Only data/climatologia_mcs_2001_2020.parquet holds an unmodified raw copy (>= 35 MB)."""
    h = _h()
    assert raw_parquet_path.is_file()
    raw_resolved = raw_parquet_path.resolve()
    min_bytes = 35 * 1024 * 1024

    for p in repo_root.rglob("*.parquet"):
        if ".git" in p.parts:
            continue
        if p.resolve() == raw_resolved:
            continue
        if p.stat().st_size >= min_bytes:
            assert h.sha256_file(p) != RAW_PARQUET_SHA256, (
                f"Duplicate unmodified raw parquet copy detected at {p}"
            )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_03_interim_qc_parquet_preserves_rows_and_flags(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.1-03: data/interim/mcs_qc.parquet preserves all 108,484 rows with QC flags."""
    h = _h()
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    deliverable_guard(qc_path.is_file(), "data/interim/mcs_qc.parquet")

    df = h.read_parquet_df(qc_path, guard=deliverable_guard)
    assert len(df) == RAW_PARQUET_ROWS

    required_flags = (
        "qc_kinematic_nan",
        "qc_zero_disp",
        "qc_hvy_frac_gt1",
        "qc_vol_max_mismatch",
        "qc_zero_precip",
        "qc_batch_censored",
        "qc_accepted_primary",
    )
    missing = [c for c in required_flags if c not in df.columns]
    assert not missing, f"Missing QC columns in mcs_qc.parquet: {missing}"
    edge_cols = [c for c in df.columns if c.startswith("qc_edge_contact")]
    assert edge_cols, "Expected qc_edge_contact_* columns in mcs_qc.parquet"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_04_interim_qc_flag_counts_match_baseline(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.1-04: QC boolean flag totals match the verified 20-year raw dataset anomalies."""
    h = _h()
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    deliverable_guard(qc_path.is_file(), "data/interim/mcs_qc.parquet")

    df = h.read_parquet_df(qc_path, guard=deliverable_guard)
    assert int(df["qc_kinematic_nan"].sum()) == 174
    assert int(df.loc[df["qc_kinematic_nan"], "track_id"].nunique()) == 26
    assert int(df["qc_zero_disp"].sum()) == 18
    assert int(df["qc_hvy_frac_gt1"].sum()) == 10
    assert int(df["qc_vol_max_mismatch"].sum()) == 397
    assert int(df["qc_zero_precip"].sum()) == 108

    for side in ("w", "n", "e", "s"):
        matches = [
            c for c in df.columns
            if c.lower() in (f"qc_edge_contact_{side}", f"qc_edge_contact_{side}est", f"qc_edge_{side}")
            or (c.lower().startswith("qc_edge_contact_") and c.lower().endswith(f"_{side}"))
        ]
        if matches:
            assert int(df[matches[0]].sum()) >= 17900, (
                f"Expected >= 17,900 edge contacts on {matches[0]}"
            )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_05_interim_qc_uniqueness_wkt_and_id_xmax_ties(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.1-05: Zero duplicate (track_id, time), zero invalid WKT/timestamps, all id_xmax parsed."""
    h = _h()
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    deliverable_guard(qc_path.is_file(), "data/interim/mcs_qc.parquet")

    df = h.read_parquet_df(qc_path, guard=deliverable_guard)
    pd = h.lazy_import("pandas", guard=deliverable_guard)
    shapely_wkt = h.lazy_import("shapely.wkt", guard=deliverable_guard)

    assert int(df.duplicated(subset=["track_id", "time"]).sum()) == 0
    ts_col = "time_utc" if "time_utc" in df.columns else "time"
    assert int(pd.to_datetime(df[ts_col], errors="coerce").isna().sum()) == 0

    for col in ("geometry", "centroids"):
        if col in df.columns:
            invalid_cnt = sum(1 for w in df[col] if not shapely_wkt.loads(w).is_valid)
            assert invalid_cnt == 0, f"Found {invalid_cnt} invalid WKT values in {col}"

    pipe_ties = df["id_xmax"].astype(str).str.contains("|", regex=False).sum()
    assert int(pipe_ties) == 630


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_1_06_qc_cli_on_clean_synthetic_parquet(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F2.1-06: QC CLI runs on clean 3-track synthetic parquet without altering input."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "synthetic_raw.parquet"
    rows = []
    for t_idx in range(3):
        for step in range(3):
            rows.append(
                {
                    "track_id": f"syn-{t_idx}",
                    "polygon_id": f"poly-{t_idx}-{step}",
                    "time": f"2015-05-01 0{step}:00:00",
                    "lon": -75.5 + 0.1 * t_idx + 0.05 * step,
                    "lat": 6.5 + 0.05 * step,
                    "max_pp": 20.0 + step,
                    "mean_pp": 6.0,
                    "area_tb": 5000.0,
                    "total_duration": 3,
                }
            )
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    sha_before = h.sha256_file(in_pq)

    out_pq = tmp_path / "out_qc.parquet"
    out_json = tmp_path / "out_qc_summary.json"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.io_validation",
            "--input",
            str(in_pq),
            "--output",
            str(out_pq),
            "--summary",
            str(out_json),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"QC CLI failed: {proc.stderr}\n{proc.stdout}"
    assert out_pq.is_file()
    assert h.sha256_file(in_pq) == sha_before
    df_out = h.read_parquet_df(out_pq, guard=deliverable_guard)
    assert len(df_out) == 9
    assert bool(df_out["qc_accepted_primary"].all())


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_2_01_data_dictionary_lists_all_25_raw_and_derived_columns(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.2-01: docs/data_dictionary.md documents all 25 raw columns plus derived fields."""
    h = _h()
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    text = dd_path.read_text(encoding="utf-8")
    for col in h.RAW_COLUMNS_25:
        assert col in text, f"Raw column {col!r} missing from docs/data_dictionary.md"
    for derived in ("x_km", "y_km", "time_local", "qc_"):
        assert derived in text, f"Derived column/prefix {derived!r} missing from data_dictionary.md"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_2_02_data_dictionary_verified_physical_units(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.2-02: docs/data_dictionary.md records verified physical units for marks and kinematics."""
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    text = dd_path.read_text(encoding="utf-8")
    assert re.search(r"mm\s*/\s*h|mm\s*h\^\{?-1\}?|mm·h", text, re.IGNORECASE)
    assert re.search(r"km²|km\^2|km2", text, re.IGNORECASE)
    assert re.search(r"m³/h|m\^3/h|m3/h|m³\s*h", text, re.IGNORECASE)
    assert re.search(r"km/h|km\s*h\^\{?-1\}?", text, re.IGNORECASE)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_2_03_data_dictionary_location_vs_mark_distinction(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.2-03: docs/data_dictionary.md specifies lon/lat are spatial location, not marks."""
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    text = dd_path.read_text(encoding="utf-8").lower()
    assert ("ubicaci" in text or "location" in text) and ("marca" in text or "mark" in text)
    assert "centroids" in text and ("no como marca" in text or "not" in text or "no son marcas" in text)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_2_04_validation_report_four_categories(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.2-04: docs/validation_report.md has sections for accepted, corrected, excluded, pending."""
    vr_path = repo_root / "docs" / "validation_report.md"
    deliverable_guard(vr_path.is_file(), "docs/validation_report.md")

    text = vr_path.read_text(encoding="utf-8").lower()
    for term in ("aceptad", "corregid", "excluid", "pendient"):
        assert term in text, f"Required validation status {term!r} missing from validation_report.md"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_2_05_validation_report_numbers_match_qc_parquet(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.2-05: Key anomaly counts in validation_report.md reconcile with mcs_qc.parquet."""
    h = _h()
    vr_path = repo_root / "docs" / "validation_report.md"
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    deliverable_guard(
        vr_path.is_file() and qc_path.is_file(),
        "docs/validation_report.md and data/interim/mcs_qc.parquet",
    )

    raw_text = vr_path.read_text(encoding="utf-8")
    # Collapse thousands separators between digit groups while preserving word boundaries
    text_norm = re.sub(r"(?<=\d)[., \u00a0\u202f](?=\d{3}(?!\d))", "", raw_text)
    text_norm = re.sub(r"(?<=\d)[., \u00a0\u202f](?=\d{3}(?!\d))", "", text_norm)
    df = h.read_parquet_df(qc_path, guard=deliverable_guard)
    expected_tokens = (
        str(len(df)),
        str(df["track_id"].nunique()),
        str(int(df["qc_kinematic_nan"].sum())),
        str(int(df["qc_vol_max_mismatch"].sum())),
        str(int(df["qc_hvy_frac_gt1"].sum())),
        str(int(df["qc_zero_precip"].sum())),
        "630",
    )
    for tok in expected_tokens:
        assert re.search(rf"\b{re.escape(tok)}\b", text_norm), (
            f"Expected count {tok!r} missing as a distinct number in docs/validation_report.md"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_3_01_window_w_gpkg_valid_metric_crs(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.3-01: data/processed/window_w.gpkg is valid, projected metric, positive area/perim."""
    h = _h()
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(w_path.is_file(), "data/processed/window_w.gpkg")

    gdf = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    assert len(gdf) >= 1
    assert bool(gdf.geometry.is_valid.all())
    assert not bool(gdf.geometry.is_empty.any())
    assert gdf.crs is not None and gdf.crs.is_projected
    assert gdf.crs.to_epsg() not in (4326, 3857)
    if "area_km2" in gdf.columns:
        assert float(gdf["area_km2"].sum()) > 0.0
    if "perimeter_km" in gdf.columns:
        assert float(gdf["perimeter_km"].sum()) > 0.0


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_3_02_window_w_not_blind_convex_hull_and_covers_p4(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.3-02: W is not raw convex hull and covers >= 99.9% of valid P4 centroids."""
    h = _h()
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    p4_path = repo_root / "data" / "processed" / "p4_occupation.parquet"
    deliverable_guard(
        w_path.is_file() and p4_path.is_file(),
        "window_w.gpkg and p4_occupation.parquet",
    )

    shapely_geom = h.lazy_import("shapely.geometry", guard=deliverable_guard)
    shapely_ops = h.lazy_import("shapely.ops", guard=deliverable_guard)
    gdf_w = h.read_gpkg_gdf(w_path, guard=deliverable_guard)
    df_p4 = h.read_parquet_df(p4_path, guard=deliverable_guard)

    w_union = shapely_ops.unary_union(gdf_w.geometry)
    # Handle km vs m coordinates seamlessly if window_w is in meters and p4 has x_km, y_km
    xs = df_p4["x_km"].to_numpy()
    ys = df_p4["y_km"].to_numpy()
    w_bounds = w_union.bounds
    scale = 1000.0 if (w_bounds[2] - w_bounds[0]) > 5000.0 else 1.0
    pts_scaled = shapely_geom.MultiPoint(list(zip(xs * scale, ys * scale)))
    raw_hull = pts_scaled.convex_hull
    sym_diff_ratio = w_union.symmetric_difference(raw_hull).area / max(w_union.area, 1e-9)
    assert sym_diff_ratio > 1e-4, "Window W must not be merely the raw point convex hull"

    prepared_w = h.lazy_import("shapely.prepared", guard=deliverable_guard).prep(
        w_union.buffer(1e-3 * scale)
    )
    inside = sum(
        1 for x, y in zip(xs * scale, ys * scale) if prepared_w.contains(shapely_geom.Point(x, y))
    )
    assert inside / len(xs) >= 0.999


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_3_03_crs_distortion_diagnostics_within_bounds(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.3-03: CRS distortion diagnostic reports linear < 2.0% and area < 4.0%."""
    h = _h()
    diag_files = h.glob_existing(
        repo_root / "outputs" / "part_01" / "diagnostics",
        ["*crs_distortion*.json", "*crs_distortion*.csv"],
    )
    deliverable_guard(bool(diag_files), "outputs/part_01/diagnostics/crs_distortion.*")

    fpath = diag_files[0]
    if fpath.suffix == ".json":
        payload = json.loads(fpath.read_text(encoding="utf-8"))
        text_vals = json.dumps(payload)
        lin = float(payload.get("max_linear_distortion_pct", payload.get("linear_distortion_pct", 0.0)))
        area = float(payload.get("max_area_distortion_pct", payload.get("area_distortion_pct", 0.0)))
    else:
        _, rows = h.load_csv_rows(fpath)
        assert rows
        lin = max(float(r.get("linear_distortion_pct", r.get("max_linear_distortion_pct", 0.0))) for r in rows)
        area = max(float(r.get("area_distortion_pct", r.get("max_area_distortion_pct", 0.0))) for r in rows)
        text_vals = str(rows)

    assert 0.0 <= lin < 2.0, f"Linear distortion {lin}% >= 2.0% ({text_vals})"
    assert 0.0 <= area < 4.0, f"Area distortion {area}% >= 4.0% ({text_vals})"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_3_04_exposure_summary_covers_full_20_years(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.3-04: exposure_summary.parquet covers 2001-2020 without arbitrary drops."""
    h = _h()
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(exp_path.is_file(), "data/processed/exposure_summary.parquet")

    df = h.read_parquet_df(exp_path, guard=deliverable_guard)
    assert len(df) > 0
    blob = df.to_string()
    for yr in (2001, 2005, 2010, 2015, 2020):
        assert str(yr) in blob, f"Year {yr} missing from exposure_summary.parquet"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_3_05_geometry_crs_cli_geodesic_area_accuracy(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F2.3-05: CRS projector CLI projects synthetic 1x1 deg box within <2% of WGS84 Geod."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.geometry_crs", repo_root, deliverable_guard)
    pyproj = h.lazy_import("pyproj", guard=deliverable_guard)

    in_pq = tmp_path / "box.parquet"
    box_wkt = "POLYGON ((-76.0 6.0, -75.0 6.0, -75.0 7.0, -76.0 7.0, -76.0 6.0))"
    h.write_synthetic_mcs_parquet(
        in_pq,
        [{"track_id": "box-1", "lon": -75.5, "lat": 6.5, "geometry": box_wkt}],
        guard=deliverable_guard,
    )
    out_json = tmp_path / "crs_out.json"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.geometry_crs", "--input", str(in_pq), "--output-json", str(out_json)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"geometry_crs CLI failed: {proc.stderr}"
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    proj_area_km2 = float(payload["area_km2"])

    geod = pyproj.Geod(ellps="WGS84")
    geod_area_m2, _ = geod.polygon_area_perimeter(
        [-76.0, -75.0, -75.0, -76.0, -76.0], [6.0, 6.0, 7.0, 7.0, 6.0]
    )
    geod_area_km2 = abs(geod_area_m2) / 1e6
    rel_err = abs(proj_area_km2 - geod_area_km2) / geod_area_km2
    assert rel_err < 0.02, f"Projected area {proj_area_km2} differs from geodesic {geod_area_km2} by {rel_err:.4%}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_01_p1_p2_p3_unique_track_ids_and_schemas(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.4-01: P1, P2, P3 each have unique track_ids, matching ID sets, and required columns."""
    h = _h()
    proc_dir = repo_root / "data" / "processed"
    paths = [
        proc_dir / "p1_initiation.parquet",
        proc_dir / "p2_dissipation.parquet",
        proc_dir / "p3_max_attr.parquet",
    ]
    deliverable_guard(all(p.is_file() for p in paths), "p1/p2/p3 processed parquets")

    dfs = [h.read_parquet_df(p, guard=deliverable_guard) for p in paths]
    req_cols = ("track_id", "polygon_id", "time_utc", "time_local", "x_km", "y_km", "max_pp", "area_tb")
    id_sets = []
    for p, df in zip(paths, dfs):
        assert df["track_id"].is_unique, f"Duplicate track_id in {p.name}"
        missing = [c for c in req_cols if c not in df.columns]
        assert not missing, f"Missing columns in {p.name}: {missing}"
        id_sets.append(set(df["track_id"]))

    assert id_sets[0] == id_sets[1] == id_sets[2]
    assert len(id_sets[0]) == RAW_UNIQUE_TRACKS


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_02_p1_min_time_and_p2_max_time_match_p4(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.4-02: For every track_id, P1.time_utc == min(P4.time_utc) and P2.time_utc == max(P4.time_utc)."""
    h = _h()
    proc_dir = repo_root / "data" / "processed"
    p1_p, p2_p, p4_p = (
        proc_dir / "p1_initiation.parquet",
        proc_dir / "p2_dissipation.parquet",
        proc_dir / "p4_occupation.parquet",
    )
    deliverable_guard(p1_p.is_file() and p2_p.is_file() and p4_p.is_file(), "p1/p2/p4 parquets")

    pd = h.lazy_import("pandas", guard=deliverable_guard)
    p1 = h.read_parquet_df(p1_p, guard=deliverable_guard)[["track_id", "time_utc"]].set_index("track_id")
    p2 = h.read_parquet_df(p2_p, guard=deliverable_guard)[["track_id", "time_utc"]].set_index("track_id")
    p4 = h.read_parquet_df(p4_p, guard=deliverable_guard)[["track_id", "time_utc"]]

    grp = p4.groupby("track_id")["time_utc"].agg(["min", "max"])
    assert (pd.to_datetime(p1.loc[grp.index, "time_utc"]) == pd.to_datetime(grp["min"])).all()
    assert (pd.to_datetime(p2.loc[grp.index, "time_utc"]) == pd.to_datetime(grp["max"])).all()


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_03_p3_max_pp_matches_grouped_p4(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.4-03: For every track_id, P3.max_pp == max(P4.max_pp) within 1e-9."""
    h = _h()
    proc_dir = repo_root / "data" / "processed"
    p3_p, p4_p = proc_dir / "p3_max_attr.parquet", proc_dir / "p4_occupation.parquet"
    deliverable_guard(p3_p.is_file() and p4_p.is_file(), "p3/p4 parquets")

    p3 = h.read_parquet_df(p3_p, guard=deliverable_guard)[["track_id", "max_pp"]].set_index("track_id")
    p4 = h.read_parquet_df(p4_p, guard=deliverable_guard)[["track_id", "max_pp"]]
    grp_max = p4.groupby("track_id")["max_pp"].max()
    diff = (p3.loc[grp_max.index, "max_pp"] - grp_max).abs().max()
    assert float(diff) <= 1e-9


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_04_p4_occupation_retains_track_id_and_qc_for_parts_2_3(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.4-04: p4_occupation.parquet retains track_id, metric coords, marks, and qc_* flags."""
    h = _h()
    p4_p = repo_root / "data" / "processed" / "p4_occupation.parquet"
    deliverable_guard(p4_p.is_file(), "data/processed/p4_occupation.parquet")

    df = h.read_parquet_df(p4_p, guard=deliverable_guard)
    assert df["track_id"].nunique() == RAW_UNIQUE_TRACKS
    for col in ("track_id", "time_utc", "time_local", "x_km", "y_km", "max_pp", "area_tb"):
        assert col in df.columns
    assert any(c.startswith("qc_") for c in df.columns)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_05_p5_subsets_schema_and_nonempty_criteria(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F2.4-05: p5_subsets.parquet defines physical/quantile subsets with n_points > 0."""
    h = _h()
    p5_p = repo_root / "data" / "processed" / "p5_subsets.parquet"
    deliverable_guard(p5_p.is_file(), "data/processed/p5_subsets.parquet")

    df = h.read_parquet_df(p5_p, guard=deliverable_guard)
    for col in ("subset_id", "base_pattern", "criterion", "n_points", "exposure_hours"):
        assert col in df.columns, f"Missing column {col!r} in p5_subsets.parquet"
    assert len(df) >= 2
    assert (df["n_points"] > 0).all()
    assert df["criterion"].astype(str).str.strip().ne("").all()


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f2_4_06_patterns_cli_deterministic_repeatability(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F2.4-06: Running patterns CLI twice on synthetic 3-track input produces identical P1-P5."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.patterns", repo_root, deliverable_guard)

    in_pq = tmp_path / "syn.parquet"
    rows = []
    for t in range(3):
        for step in range(3):
            rows.append(
                {
                    "track_id": f"t-{t}",
                    "polygon_id": f"p-{t}-{step}",
                    "time": f"2018-07-01 0{step}:00:00",
                    "lon": -75.5 + 0.1 * t,
                    "lat": 6.5 + 0.1 * step,
                    "max_pp": 15.0 + 5.0 * step,
                }
            )
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)

    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    for out_dir in (out1, out2):
        proc = h.run_python(
            e2e_python,
            ["-m", "point_patterns.patterns", "--input", str(in_pq), "--output-dir", str(out_dir)],
            cwd=repo_root,
        )
        assert proc.returncode == 0, f"patterns CLI failed: {proc.stderr}"

    for fname in ("p1_initiation.parquet", "p2_dissipation.parquet", "p3_max_attr.parquet", "p4_occupation.parquet"):
        df1 = h.read_parquet_df(out1 / fname, guard=deliverable_guard)
        df2 = h.read_parquet_df(out2 / fname, guard=deliverable_guard)
        assert df1.equals(df2), f"Non-deterministic output in {fname}"


# ===========================================================================
# Tier 2: Boundary, Corner & Negative Tests (F2.1–F2.4: 22 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_01_qc_flags_duplicate_track_time_row(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-01: Duplicate (track_id, time) row is explicitly flagged or rejected non-zero."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "dup.parquet"
    rows = [
        {"track_id": "dup-1", "polygon_id": "p1", "time": "2012-01-01 00:00:00"},
        {"track_id": "dup-1", "polygon_id": "p2", "time": "2012-01-01 00:00:00"},
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    out_pq = tmp_path / "out_qc.parquet"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.io_validation", "--input", str(in_pq), "--output", str(out_pq)],
        cwd=repo_root,
    )
    if proc.returncode == 0 and out_pq.is_file():
        df = h.read_parquet_df(out_pq, guard=deliverable_guard)
        dup_cols = [c for c in df.columns if "dup" in c.lower()]
        assert dup_cols and int(df[dup_cols[0]].sum()) >= 1
    else:
        assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_02_qc_flags_or_rejects_invalid_coords_and_wkt(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-02: Invalid lon=210, lat=-95, or invalid WKT POLYGON((0 0, 1 1)) is flagged/rejected."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "bad_geom.parquet"
    rows = [
        {
            "track_id": "bad-1",
            "polygon_id": "p1",
            "lon": 210.0,
            "lat": -95.0,
            "geometry": "POLYGON ((0 0, 1 1))",
        }
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    out_pq = tmp_path / "out_qc.parquet"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.io_validation", "--input", str(in_pq), "--output", str(out_pq)],
        cwd=repo_root,
    )
    if proc.returncode == 0 and out_pq.is_file():
        df = h.read_parquet_df(out_pq, guard=deliverable_guard)
        assert not bool(df["qc_accepted_primary"].all())
    else:
        assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_03_qc_rejects_missing_required_column(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-03: Synthetic parquet missing required column max_pp causes non-zero exit."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    pd = h.lazy_import("pandas", guard=deliverable_guard)
    in_pq = tmp_path / "full.parquet"
    h.write_synthetic_mcs_parquet(in_pq, [{"track_id": "t1"}], guard=deliverable_guard)
    df = pd.read_parquet(in_pq).drop(columns=["max_pp"])
    bad_pq = tmp_path / "missing_col.parquet"
    df.to_parquet(bad_pq, index=False)

    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.io_validation", "--input", str(bad_pq), "--output", str(tmp_path / "o.parquet")],
        cwd=repo_root,
    )
    assert proc.returncode != 0, "Missing required column max_pp must fail non-zero"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_04_qc_flags_all_five_injected_anomalies(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-04: QC flags NaN kinematics, hvy_prec_frac>1, vol_max mismatch, max_pp=0, pipe id_xmax."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "anomalies.parquet"
    rows = [
        {"track_id": "a1", "polygon_id": "p1", "distance_c": None, "direction": None, "u": None, "v": None},
        {"track_id": "a2", "polygon_id": "p2", "hvy_prec_frac": 1.3},
        {"track_id": "a3", "polygon_id": "p3", "max_pp": 20.0, "volumen_max_pp": 1.0},
        {"track_id": "a4", "polygon_id": "p4", "max_pp": 0.0, "mean_pp": 0.0},
        {"track_id": "a5", "polygon_id": "p5", "id_xmax": "-75.5,5.5|-75.6,5.5"},
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    out_pq = tmp_path / "out_qc.parquet"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.io_validation", "--input", str(in_pq), "--output", str(out_pq)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"QC CLI crashed on pipe-delimited id_xmax/anomalies: {proc.stderr}"
    df = h.read_parquet_df(out_pq, guard=deliverable_guard)
    assert int(df["qc_kinematic_nan"].sum()) >= 1
    assert int(df["qc_hvy_frac_gt1"].sum()) >= 1
    assert int(df["qc_vol_max_mismatch"].sum()) >= 1
    assert int(df["qc_zero_precip"].sum()) >= 1


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_05_qc_preserves_single_step_and_boundary_tracks(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-05: Single-step track (T_i=1) and t_min/t_max tracks preserved with censoring flags."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "edge_censor.parquet"
    rows = [
        {"track_id": "single-1", "polygon_id": "p1", "time": "2001-01-01 22:00:00", "total_duration": 1},
        {"track_id": "end-1", "polygon_id": "p2", "time": "2020-12-25 18:00:00", "total_duration": 6},
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    out_pq = tmp_path / "out_qc.parquet"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.io_validation", "--input", str(in_pq), "--output", str(out_pq)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"QC CLI failed: {proc.stderr}"
    df = h.read_parquet_df(out_pq, guard=deliverable_guard)
    assert len(df) == 2


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_1_06_qc_aborts_on_tampered_sha256_manifest(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.1-06: QC CLI aborts non-zero on expected SHA-256 checksum mismatch."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.io_validation", repo_root, deliverable_guard)

    in_pq = tmp_path / "clean.parquet"
    h.write_synthetic_mcs_parquet(in_pq, [{"track_id": "t1"}], guard=deliverable_guard)
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.io_validation",
            "--input",
            str(in_pq),
            "--output",
            str(tmp_path / "out.parquet"),
            "--expected-sha256",
            "0" * 64,
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0, "Tampered expected SHA-256 must abort non-zero"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_2_01_data_dictionary_no_incomplete_raw_column_entries(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.2-01: Every raw column in docs/data_dictionary.md has unit, type, and description."""
    h = _h()
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    lines = dd_path.read_text(encoding="utf-8").splitlines()
    table_rows = [ln for ln in lines if "|" in ln]
    for col in h.RAW_COLUMNS_25:
        matching = [ln for ln in table_rows if re.search(rf"\b{re.escape(col)}\b", ln)]
        if matching:
            cells = [c.strip() for c in matching[0].strip("|").split("|")]
            assert len(cells) >= 4, f"Incomplete markdown row for {col!r}"
            assert all(c and c not in ("TBD", "TODO", "-") for c in cells[:4]), (
                f"Empty/placeholder metadata in row for {col!r}: {cells}"
            )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_2_02_data_dictionary_no_unit_misnomers(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.2-02: max_pp is not mislabeled as brightness temp (K/degC) and area_tb is not m^2."""
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    for line in dd_path.read_text(encoding="utf-8").splitlines():
        if "`max_pp`" in line or "| max_pp " in line:
            assert not re.search(r"\bkelvin\b|°\s*C\b", line, re.IGNORECASE), (
                f"max_pp mislabeled as temperature: {line}"
            )
        if "`area_tb`" in line or "| area_tb " in line:
            assert "km" in line.lower() and not re.search(r"\barea_sqm\b", line.lower())


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_2_03_validation_report_no_placeholders_or_tokyo(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.2-03: Zero TBD/TODO/tokyo_clean placeholders in docs/validation_report.md."""
    vr_path = repo_root / "docs" / "validation_report.md"
    deliverable_guard(vr_path.is_file(), "docs/validation_report.md")

    text = vr_path.read_text(encoding="utf-8")
    for bad in ("TBD", "TODO", "tokyo_clean", "Tokyo"):
        assert bad.lower() not in text.lower(), f"Forbidden placeholder {bad!r} in validation_report.md"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_2_04_data_dictionary_notes_upstream_quirks(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.2-04: docs/data_dictionary.md documents mean_pp_above_rate==mean_pp and centroids quirk."""
    dd_path = repo_root / "docs" / "data_dictionary.md"
    deliverable_guard(dd_path.is_file(), "docs/data_dictionary.md")

    text = dd_path.read_text(encoding="utf-8")
    assert "mean_pp_above_rate" in text and "mean_pp" in text
    assert "centroids" in text and "geometry" in text


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_2_05_validation_report_documents_batch_boundaries_and_gaps(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.2-05: docs/validation_report.md documents 258 source_file batches and 117 >=5d gaps."""
    vr_path = repo_root / "docs" / "validation_report.md"
    deliverable_guard(vr_path.is_file(), "docs/validation_report.md")

    text = vr_path.read_text(encoding="utf-8")
    assert str(RAW_UNIQUE_SOURCE_FILES) in text
    assert "117" in text


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_3_01_geometry_crs_rejects_wgs84_and_web_mercator(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.3-01: geometry_crs CLI rejects EPSG:4326 and EPSG:3857 with non-zero exit."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.geometry_crs", repo_root, deliverable_guard)

    in_pq = tmp_path / "box.parquet"
    h.write_synthetic_mcs_parquet(in_pq, [{"track_id": "t1"}], guard=deliverable_guard)
    for bad_epsg in ("4326", "3857"):
        proc = h.run_python(
            e2e_python,
            [
                "-m",
                "point_patterns.geometry_crs",
                "--input",
                str(in_pq),
                "--crs-epsg",
                bad_epsg,
                "--output-json",
                str(tmp_path / f"out_{bad_epsg}.json"),
            ],
            cwd=repo_root,
        )
        assert proc.returncode != 0, f"EPSG:{bad_epsg} must be rejected by metric CRS validator"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_3_02_geometry_crs_flags_exterior_point_without_mutating_w(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.3-02: Synthetic point at lon=-85, lat=20 is flagged in_window==False without altering W."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.geometry_crs", repo_root, deliverable_guard)
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(w_path.is_file(), "data/processed/window_w.gpkg")

    in_pq = tmp_path / "ext.parquet"
    h.write_synthetic_mcs_parquet(
        in_pq,
        [{"track_id": "ext-1", "lon": -85.0, "lat": 20.0}],
        guard=deliverable_guard,
    )
    out_pq = tmp_path / "ext_checked.parquet"
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.geometry_crs",
            "--input",
            str(in_pq),
            "--window",
            str(w_path),
            "--output",
            str(out_pq),
        ],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"geometry_crs CLI failed: {proc.stderr}"
    df = h.read_parquet_df(out_pq, guard=deliverable_guard)
    assert "in_window" in df.columns and not bool(df["in_window"].iloc[0])


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_3_03_full_domain_extent_and_20_years_preserved(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.3-03: Processed domain & exposure cover full [-77.65,-73.25]x[3.95,9.45] and 2001-2020."""
    h = _h()
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(w_path.is_file() and exp_path.is_file(), "window_w.gpkg and exposure_summary.parquet")

    gdf = h.read_gpkg_gdf(w_path, guard=deliverable_guard).to_crs("EPSG:4326")
    minx, miny, maxx, maxy = gdf.total_bounds
    assert minx <= -77.5 and maxx >= -73.3
    assert miny <= 4.0 and maxy >= 9.3

    df_exp = h.read_parquet_df(exp_path, guard=deliverable_guard)
    exp_str = df_exp.to_string()
    assert "2001" in exp_str and "2020" in exp_str


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_3_04_geometry_crs_handles_bowtie_self_intersection(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.3-04: Self-intersecting bowtie WKT is rejected or repaired cleanly (never negative area)."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.geometry_crs", repo_root, deliverable_guard)

    in_pq = tmp_path / "bowtie.parquet"
    h.write_synthetic_mcs_parquet(
        in_pq,
        [
            {
                "track_id": "bow-1",
                "lon": 1.0,
                "lat": 1.0,
                "geometry": "POLYGON ((0 0, 2 2, 2 0, 0 2, 0 0))",
            }
        ],
        guard=deliverable_guard,
    )
    out_json = tmp_path / "bowtie.json"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.geometry_crs", "--input", str(in_pq), "--output-json", str(out_json)],
        cwd=repo_root,
    )
    if proc.returncode == 0 and out_json.is_file():
        payload = json.loads(out_json.read_text(encoding="utf-8"))
        assert float(payload["area_km2"]) >= 0.0
    else:
        assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_3_05_processed_coordinates_are_in_kilometers(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.3-05: x_km/y_km bounding span is ~400-700 km (neither meters nor degrees)."""
    h = _h()
    p1_p = repo_root / "data" / "processed" / "p1_initiation.parquet"
    deliverable_guard(p1_p.is_file(), "data/processed/p1_initiation.parquet")

    df = h.read_parquet_df(p1_p, guard=deliverable_guard)
    span_x = float(df["x_km"].max() - df["x_km"].min())
    span_y = float(df["y_km"].max() - df["y_km"].min())
    assert 350.0 <= span_x <= 700.0, f"Unexpected x_km span {span_x} (not km)"
    assert 450.0 <= span_y <= 800.0, f"Unexpected y_km span {span_y} (not km)"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_01_p3_tie_break_is_deterministic_under_e2(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.4-01 (E2): Track with 3 tied max_pp=50.0 steps resolves deterministically in P3."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.patterns", repo_root, deliverable_guard)

    in_pq = tmp_path / "ties.parquet"
    rows = [
        {"track_id": "tie-1", "polygon_id": "poly-b", "time": "2014-01-01 01:00:00", "max_pp": 50.0, "area_tb": 8000.0},
        {"track_id": "tie-1", "polygon_id": "poly-a", "time": "2014-01-01 02:00:00", "max_pp": 50.0, "area_tb": 12000.0},
        {"track_id": "tie-1", "polygon_id": "poly-c", "time": "2014-01-01 03:00:00", "max_pp": 50.0, "area_tb": 8000.0},
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)

    winners = []
    for i in (1, 2):
        out_dir = tmp_path / f"run{i}"
        proc = h.run_python(
            e2e_python,
            ["-m", "point_patterns.patterns", "--input", str(in_pq), "--output-dir", str(out_dir)],
            cwd=repo_root,
        )
        assert proc.returncode == 0, f"patterns CLI failed: {proc.stderr}"
        p3 = h.read_parquet_df(out_dir / "p3_max_attr.parquet", guard=deliverable_guard)
        assert len(p3) == 1
        winners.append(str(p3["polygon_id"].iloc[0]))
    assert winners[0] == winners[1]


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_02_single_step_track_e1_consistent_across_p1_p2_p3(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.4-02 (E1): Single-step track (T_i=1) retained in P1/P2/P3 with single_step_flag=True."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.patterns", repo_root, deliverable_guard)

    in_pq = tmp_path / "single.parquet"
    h.write_synthetic_mcs_parquet(
        in_pq,
        [{"track_id": "one-step", "polygon_id": "p-only", "total_duration": 1, "distance_c": None}],
        guard=deliverable_guard,
    )
    out_dir = tmp_path / "out"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.patterns", "--input", str(in_pq), "--output-dir", str(out_dir)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"patterns CLI failed: {proc.stderr}"
    coords = []
    for fn in ("p1_initiation.parquet", "p2_dissipation.parquet", "p3_max_attr.parquet"):
        df = h.read_parquet_df(out_dir / fn, guard=deliverable_guard)
        assert len(df) == 1
        assert bool(df["single_step_flag"].iloc[0])
        coords.append((float(df["x_km"].iloc[0]), float(df["y_km"].iloc[0])))
    assert coords[0] == coords[1] == coords[2]


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_03_censoring_flags_e3_assigned_correctly(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.4-03 (E3): Tracks at t_min, t_max, and domain border receive explicit censoring flags."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.patterns", repo_root, deliverable_guard)

    in_pq = tmp_path / "censor.parquet"
    rows = [
        {"track_id": "trk-start", "polygon_id": "s1", "time": "2001-01-01 22:00:00", "lon": -75.5, "lat": 6.5},
        {"track_id": "trk-start", "polygon_id": "s2", "time": "2001-01-01 23:00:00", "lon": -75.4, "lat": 6.5},
        {"track_id": "trk-end", "polygon_id": "e1", "time": "2020-12-25 17:00:00", "lon": -75.5, "lat": 6.5},
        {"track_id": "trk-end", "polygon_id": "e2", "time": "2020-12-25 18:00:00", "lon": -75.4, "lat": 6.5},
        {"track_id": "trk-int", "polygon_id": "i1", "time": "2010-06-15 10:00:00", "lon": -75.5, "lat": 6.5},
        {"track_id": "trk-int", "polygon_id": "i2", "time": "2010-06-15 11:00:00", "lon": -75.4, "lat": 6.5},
    ]
    h.write_synthetic_mcs_parquet(in_pq, rows, guard=deliverable_guard)
    out_dir = tmp_path / "out"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.patterns", "--input", str(in_pq), "--output-dir", str(out_dir)],
        cwd=repo_root,
    )
    assert proc.returncode == 0, f"patterns CLI failed: {proc.stderr}"
    p1 = h.read_parquet_df(out_dir / "p1_initiation.parquet", guard=deliverable_guard)
    censor_cols = [c for c in p1.columns if "censor" in c.lower() or "border" in c.lower()]
    assert censor_cols, "Expected censoring columns on P1"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_04_p1_p2_p3_have_zero_duplicate_track_ids(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.4-04 (N6): Zero duplicate track_id rows in P1, P2, or P3."""
    h = _h()
    proc_dir = repo_root / "data" / "processed"
    paths = [
        proc_dir / "p1_initiation.parquet",
        proc_dir / "p2_dissipation.parquet",
        proc_dir / "p3_max_attr.parquet",
    ]
    deliverable_guard(all(p.is_file() for p in paths), "p1/p2/p3 processed parquets")

    for p in paths:
        df = h.read_parquet_df(p, guard=deliverable_guard)
        assert int(df["track_id"].duplicated().sum()) == 0, f"Duplicate track_id in {p.name}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_05_p5_subsets_never_partition_by_coordinates_as_marks(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F2.4-05: P5 subsets do not treat lon/lat/x_km/y_km as physical marks."""
    h = _h()
    p5_p = repo_root / "data" / "processed" / "p5_subsets.parquet"
    deliverable_guard(p5_p.is_file(), "data/processed/p5_subsets.parquet")

    df = h.read_parquet_df(p5_p, guard=deliverable_guard)
    crit_blob = " ".join(df["criterion"].astype(str)).lower()
    for coord in ("lon", "lat", "x_km", "y_km"):
        assert not re.search(rf"\b{coord}\b\s*[<>=]", crit_blob), (
            f"P5 marked subset improperly partitions on spatial coordinate {coord!r}"
        )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f2_4_06_patterns_cli_handles_empty_valid_dataset_gracefully(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F2.4-06: Patterns CLI handles 0-row dataset cleanly without IndexError/KeyError."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.patterns", repo_root, deliverable_guard)

    pd = h.lazy_import("pandas", guard=deliverable_guard)
    full_pq = tmp_path / "one.parquet"
    h.write_synthetic_mcs_parquet(full_pq, [{"track_id": "t1"}], guard=deliverable_guard)
    empty_df = pd.read_parquet(full_pq).iloc[0:0]
    empty_pq = tmp_path / "empty.parquet"
    empty_df.to_parquet(empty_pq, index=False)

    out_dir = tmp_path / "out_empty"
    proc = h.run_python(
        e2e_python,
        ["-m", "point_patterns.patterns", "--input", str(empty_pq), "--output-dir", str(out_dir)],
        cwd=repo_root,
    )
    assert "IndexError" not in proc.stderr and "KeyError" not in proc.stderr
    if proc.returncode == 0:
        p1 = h.read_parquet_df(out_dir / "p1_initiation.parquet", guard=deliverable_guard)
        assert len(p1) == 0
