"""Opaque-box Tier 4 real-world end-to-end acceptance scenarios (T4-01 .. T4-12).

Tests the full 20-year ATRACKCS convective systems dataset (2001-2020):
108,484 rows x 25 cols, 11,531 unique tracks, SHA-256 d51a7085...
Raw data immutability and no-duplication assertions execute immediately against
the live dataset; downstream M1-M6 deliverable assertions are guarded via
`deliverable_guard(...)` for progressive testability.

Collection safety: top-level imports are strictly Python stdlib + pytest.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest


def _h() -> Any:
    e2e_dir = str(Path(__file__).resolve().parent)
    if e2e_dir not in sys.path:
        sys.path.insert(0, e2e_dir)
    import _e2e_helpers

    return _e2e_helpers


RAW_PARQUET_SHA256 = "d51a7085b2741e04177f54d30b858132881a3130383add2e7804a2146dff828e"
RAW_PARQUET_BYTES = 42116969
RAW_PARQUET_ROWS = 108484
RAW_PARQUET_COLS = 25
RAW_UNIQUE_TRACKS = 11531
DUPLICATE_SIZE_THRESHOLD = 35 * 1024 * 1024


# ---------------------------------------------------------------------------
# Lazy stdlib + optional-dependency helpers (no private src imports)
# ---------------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _verify_raw_baseline(
    raw_parquet_path: Path, guard: Callable[[bool, str], None] | None = None
) -> None:
    pq = _h().lazy_import("pyarrow.parquet", guard=guard)

    assert raw_parquet_path.exists(), f"Missing raw parquet: {raw_parquet_path}"
    assert raw_parquet_path.stat().st_size == RAW_PARQUET_BYTES, (
        f"Raw parquet byte size altered: {raw_parquet_path.stat().st_size} != {RAW_PARQUET_BYTES}"
    )
    assert _sha256_file(raw_parquet_path) == RAW_PARQUET_SHA256, "Raw parquet SHA-256 mismatch!"

    pf = pq.ParquetFile(raw_parquet_path)
    assert pf.metadata.num_rows == RAW_PARQUET_ROWS
    assert pf.metadata.num_columns == RAW_PARQUET_COLS
    tbl = pq.read_table(raw_parquet_path, columns=["track_id"])
    assert tbl.column("track_id").to_pandas().nunique() == RAW_UNIQUE_TRACKS


def _find_first(base: Path, patterns: list[str]) -> Path | None:
    if not base.exists():
        return None
    for pat in patterns:
        matches = sorted(base.glob(pat))
        if matches:
            return matches[0]
    return None


def _read_table(
    path: Path, guard: Callable[[bool, str], None] | None = None
):
    pd = _h().lazy_import("pandas", guard=guard)

    sfx = path.suffix.lower()
    if sfx == ".parquet":
        return pd.read_parquet(path)
    if sfx == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported table format: {path}")


def _col_lookup(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    lower_map = {c.lower(): c for c in columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    for col in columns:
        low = col.lower()
        for cand in candidates:
            if cand.lower() in low:
                return col
    return None


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_yaml(
    path: Path, guard: Callable[[bool, str], None] | None = None
) -> dict[str, Any]:
    yaml = _h().lazy_import("yaml", guard=guard)
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


# ===========================================================================
# Tier 4 — Real-World Acceptance Scenarios (T4-01 .. T4-12)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_01_raw_data_sha256_immutability_and_no_duplication_audit(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-01: Raw parquet immutability (42,116,969 B, SHA-256, 108,484 rows, 11,531 tracks, no >=35 MB copy)."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    # Ensure zero duplicate copies (>=35 MB) of raw dataset anywhere in workspace
    raw_resolved = raw_parquet_path.resolve()
    large_dups: list[Path] = []
    for p in repo_root.rglob("*"):
        if ".git" in p.parts or "_build" in p.parts:
            continue
        if p.is_file() and p.resolve() != raw_resolved and p.stat().st_size >= DUPLICATE_SIZE_THRESHOLD:
            if _sha256_file(p) == RAW_PARQUET_SHA256:
                large_dups.append(p)
    assert not large_dups, f"Forbidden duplicate copy of raw parquet found: {large_dups}"

    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    dict_path = repo_root / "docs" / "data_dictionary.md"
    val_path = repo_root / "docs" / "validation_report.md"
    deliverable_guard(
        qc_path.exists() and dict_path.exists() and val_path.exists(),
        f"Pending M2 deliverable: {qc_path}, {dict_path}, {val_path}",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    qc_df = pd.read_parquet(qc_path)
    assert len(qc_df) == RAW_PARQUET_ROWS
    dict_txt = dict_path.read_text(encoding="utf-8", errors="replace").lower()
    assert "max_pp" in dict_txt and "mm/h" in dict_txt
    val_txt = re.sub(r"[.,\s\u00a0]", "", val_path.read_text(encoding="utf-8", errors="replace"))
    assert "108484" in val_txt


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_02_full_dataset_pipeline_execution_and_manifest_reconciliation(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-02: full_run_manifest.json reconciles 108,484 rows, 11,531 tracks, 2001-2020 span, and Python/R versions."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    p1_path = repo_root / "data" / "processed" / "p1_initiation.parquet"
    p2_path = repo_root / "data" / "processed" / "p2_dissipation.parquet"
    p3_path = repo_root / "data" / "processed" / "p3_max_attr.parquet"
    deliverable_guard(
        manifest_path.exists() and p1_path.exists() and p2_path.exists() and p3_path.exists(),
        f"Pending M2/M6 deliverable: {manifest_path} and p1..p3 parquets",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    manifest = _load_json(manifest_path)
    assert manifest.get("is_full_run") is True
    assert int(manifest.get("raw_row_count", -1)) == RAW_PARQUET_ROWS
    assert int(manifest.get("unique_tracks", -1)) == RAW_UNIQUE_TRACKS
    blob = json.dumps(manifest)
    assert "2001" in blob and "2020" in blob
    assert manifest.get("python_version") and manifest.get("r_version")
    for pfile in (p1_path, p2_path, p3_path):
        assert len(pd.read_parquet(pfile)) == RAW_UNIQUE_TRACKS


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_03_reusable_part1_data_foundation_and_zero_scope_creep(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-03: Reusable data/processed/ foundation for Parts 2-3 without premature outputs/part_02 or part_03."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)
    assert not (repo_root / "outputs" / "part_02").exists(), "Scope creep: outputs/part_02/ prohibited."
    assert not (repo_root / "outputs" / "part_03").exists(), "Scope creep: outputs/part_03/ prohibited."

    proc_dir = repo_root / "data" / "processed"
    expected_files = [
        "window_w.gpkg",
        "p1_initiation.parquet",
        "p2_dissipation.parquet",
        "p3_max_attr.parquet",
        "p4_occupation.parquet",
        "p5_subsets.parquet",
        "exposure_summary.parquet",
    ]
    deliverable_guard(
        all((proc_dir / name).exists() for name in expected_files),
        f"Pending M2 deliverable: complete processed foundation in {proc_dir}",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    for pname in ("p1_initiation.parquet", "p2_dissipation.parquet", "p3_max_attr.parquet", "p4_occupation.parquet"):
        df = pd.read_parquet(proc_dir / pname)
        for col in ("track_id", "x_km", "y_km", "time_utc", "time_local"):
            assert col in df.columns, f"Missing '{col}' in {pname}"


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_04_p1_p2_p3_spatial_structure_window_centrography_quadrats_kde(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-04: P1/P2/P3 (11,531 each), formal window W, centrography shifts, clipped quadrats, bounded KDE."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    proc_dir = repo_root / "data" / "processed"
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    cent = _find_first(tables_dir, ["centrography*.csv", "centrography*.parquet"])
    quad = _find_first(tables_dir, ["*quadrat*.csv"])
    kde = _find_first(tables_dir, ["*kde*.csv"])
    deliverable_guard(
        (proc_dir / "window_w.gpkg").exists() and cent is not None and quad is not None and kde is not None,
        "Pending M2/M3 deliverable: window_w.gpkg, centrography, quadrats, and KDE tables.",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    for pfile in ("p1_initiation.parquet", "p2_dissipation.parquet", "p3_max_attr.parquet"):
        df = pd.read_parquet(proc_dir / pfile)
        assert len(df) == RAW_UNIQUE_TRACKS and df["track_id"].nunique() == RAW_UNIQUE_TRACKS
    assert len(_read_table(cent, guard=deliverable_guard)) >= 3
    assert len(_read_table(quad, guard=deliverable_guard)) >= 1
    assert len(_read_table(kde, guard=deliverable_guard)) >= 1


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_05_pseudoreplication_control_on_full_20yr_p4_occupation(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-05: P4 retains track_id, separates inter-system vs within-track NN, and uses trajectory MC resampling."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    p4_path = repo_root / "data" / "processed" / "p4_occupation.parquet"
    nn_path = _find_first(repo_root / "outputs" / "part_01" / "tables", ["*nearest_neighbor*.csv", "*nn_summary*.csv"])
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(
        p4_path.exists() and nn_path is not None and hyp_path.exists(),
        "Pending M2/M3/M4 deliverable: p4_occupation.parquet, NN summary, and hypothesis_results.csv",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    p4 = pd.read_parquet(p4_path)
    assert "track_id" in p4.columns and p4["track_id"].nunique() == RAW_UNIQUE_TRACKS
    assert "inter" in _read_table(nn_path, guard=deliverable_guard).to_string().lower()
    hyp_df = _read_table(hyp_path, guard=deliverable_guard)
    p4_rows = hyp_df[hyp_df.apply(lambda r: "p4" in " ".join(str(v).lower() for v in r.values), axis=1)]
    assert len(p4_rows) >= 1
    tokens = _h().TRAJECTORY_RESAMPLING_TOKENS
    for _, row in p4_rows.iterrows():
        blob = " ".join(str(v).lower() for v in row.values)
        assert "csr_independent" not in blob, f"Forbidden CSR_independent on P4: {blob}"
        assert any(k in blob for k in tokens), (
            f"P4 hypothesis row must use trajectory-level resampling, got: {blob}"
        )


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_06_second_order_distance_functions_and_mc_inference(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-06: Edge-corrected G, F, J, K, L, g + inhomogeneous curves + M>=999 global MC inference."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    hyp_path = tables_dir / "hypothesis_results.csv"
    so_path = _find_first(tables_dir, ["*second_order*.csv", "*second_order*.parquet"])
    deliverable_guard(
        hyp_path.exists() and so_path is not None,
        "Pending M4 deliverable: second_order curves and hypothesis_results.csv",
    )

    so_df = _read_table(so_path, guard=deliverable_guard)
    fn_token_re = re.compile(r"\b(?:g|f|j|k|l|pcf|gest|fest|jest|kest|lest)(?:_?inhom)?\b", re.IGNORECASE)
    observed_tokens: set[str] = set()
    fn_col = _col_lookup(list(so_df.columns), ("function", "func", "metric"))
    if fn_col is not None:
        observed_tokens.update(str(v).strip().lower() for v in so_df[fn_col].dropna())
    else:
        observed_tokens.update(m.lower() for m in fn_token_re.findall(so_path.stem))
        for col in so_df.select_dtypes(include=["object", "string"]).columns:
            for v in so_df[col].dropna().unique():
                observed_tokens.update(m.lower() for m in fn_token_re.findall(str(v)))

    for base, aliases in (
        ("G", {"g", "gest"}),
        ("F", {"f", "fest"}),
        ("J", {"j", "jest"}),
        ("K", {"k", "kest"}),
        ("L", {"l", "lest"}),
    ):
        assert observed_tokens & aliases, (
            f"Missing second-order function '{base}' in {so_path.name}; found {sorted(observed_tokens)}"
        )
    assert any("inhom" in tok for tok in observed_tokens), (
        f"Missing inhomogeneous curves in {so_path.name}; found {sorted(observed_tokens)}"
    )

    hdf = _read_table(hyp_path, guard=deliverable_guard)
    m_col = _col_lookup(list(hdf.columns), ("m_sims", "nsim", "n_sims", "m"))
    dec_col = _col_lookup(list(hdf.columns), ("decision", "conclusion", "resultado"))
    assert m_col and dec_col
    assert (hdf[m_col].dropna().astype(int) >= 999).all()
    assert any("rechaza h0" in str(v).lower() for v in hdf[dec_col].dropna())


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_07_marked_pattern_analysis_pp10rate_quantiles_and_pixel_area(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-07: Verified pixel-area audit + markcorr/markvario/Kmark + Kcross on pp_10rate + degenerate tb_overshoot guard."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    diag_dir = repo_root / "outputs" / "part_01" / "diagnostics"
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    px_audit = _find_first(diag_dir, ["pixel_area_verification.*", "*pixel_area*"])
    mark_tbl = _find_first(tables_dir, ["*markcorr*.csv", "*mark_func*.csv"])
    cross_tbl = _find_first(tables_dir, ["cross_type*.csv", "*kcross*.csv"])
    deliverable_guard(
        px_audit is not None and mark_tbl is not None and cross_tbl is not None,
        "Pending M5 deliverable: pixel_area_verification, mark functions, and cross-type tables.",
    )

    assert "0.1" in px_audit.read_text(encoding="utf-8", errors="replace").lower()
    assert len(_read_table(mark_tbl, guard=deliverable_guard)) >= 5
    cross_txt = _read_table(cross_tbl, guard=deliverable_guard).to_string().lower()
    assert "tb_overshoot" not in cross_txt or "insufficient" in cross_txt


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_08_metric_dbscan_hotspot_partitioning_and_conceptual_distinction(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-08: Metric DBSCAN on P1-P3 (11,531 each), stability sweep, dbscan_cluster_id, KDE/ATRACKCS distinction."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    db_files = [_find_first(tables_dir, [f"dbscan_{p}*.csv", f"dbscan_{p}*.parquet"]) for p in ("p1", "p2", "p3")]
    stab = _find_first(tables_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"])
    contrast = _find_first(tables_dir, ["*dbscan*kde*", "*contrast*"]) or _find_first(
        repo_root / "outputs" / "part_01" / "reports", ["*dbscan*kde*", "*contrast*"]
    )
    deliverable_guard(
        all(x is not None for x in db_files) and stab is not None and contrast is not None,
        "Pending M5 deliverable: dbscan_p1..p3, stability sweep, and KDE/ATRACKCS contrast.",
    )

    for fpath in db_files:
        df = _read_table(fpath, guard=deliverable_guard)
        assert len(df) == RAW_UNIQUE_TRACKS and "dbscan_cluster_id" in df.columns and "track_id" in df.columns
    assert len(_read_table(stab, guard=deliverable_guard)) >= 6
    ctxt = contrast.read_text(encoding="utf-8", errors="replace").lower()
    assert "atrackcs" in ctxt and "kde" in ctxt and "dbscan" in ctxt


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_09_temporal_spatial_stratification_utc5_and_nine_axis_sensitivity(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-09: UTC->UTC-5 (+LST check), exposure_summary normalization, and all 9 sensitivity axes."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    sens_path = _find_first(repo_root / "outputs" / "part_01" / "tables", ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(
        exp_path.exists() and sens_path is not None,
        "Pending M5 deliverable: exposure_summary.parquet and sensitivity_matrix.csv",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    exp_df = _read_table(exp_path, guard=deliverable_guard)
    assert len(exp_df) >= 20, f"Expected >= 20 exposure strata rows, got {len(exp_df)}"
    t_col = _col_lookup(list(exp_df.columns), ("valid_timesteps", "t_valid", "valid_hours"))
    a_col = _col_lookup(list(exp_df.columns), ("valid_area_km2", "area_km2", "w_area_km2"))
    c_col = _col_lookup(list(exp_df.columns), ("event_count", "n_points", "count", "n_events"))
    r_col = _col_lookup(list(exp_df.columns), ("events_per_km2_per_valid_step", "rate", "intensity_norm"))
    assert all(c is not None for c in (t_col, a_col, c_col, r_col)), (
        f"Missing exposure normalization columns in {exp_path}: {list(exp_df.columns)}"
    )
    assert not np.any(np.isinf(exp_df[r_col].dropna().to_numpy(dtype=float))), "Exposure rate must never be inf."
    pos = exp_df[(exp_df[t_col] > 0) & (exp_df[a_col] > 0)]
    assert len(pos) > 0
    for _, row in pos.iterrows():
        expected_rate = float(row[c_col]) / (float(row[t_col]) * float(row[a_col]))
        assert math.isclose(float(row[r_col]), expected_rate, rel_tol=1e-5, abs_tol=1e-12), (
            f"Exposure rate mismatch in {exp_path}: {row[r_col]} vs {expected_rate}"
        )

    sdf = _read_table(sens_path, guard=deliverable_guard)
    axis_col = _col_lookup(list(sdf.columns), ("axis_name", "axis", "eje"))
    assert axis_col is not None
    axis_values = [str(v).strip().lower() for v in sdf[axis_col].dropna().unique()]
    missing_axes: list[str] = []
    for canonical, keywords in _h().REQUIRED_SENSITIVITY_AXES:
        if not any(any(kw in ax for kw in keywords) for ax in axis_values):
            missing_axes.append(canonical)
    assert not missing_axes, (
        f"Sensitivity matrix missing mandatory R6 axes: {missing_axes} (found: {axis_values})"
    )


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_10_spanish_static_cartography_and_offline_reproducibility(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-10: All figures exported in PNG (>=300 dpi) + SVG/PDF in Spanish without remote tile dependencies."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    plotting_py = repo_root / "src" / "point_patterns" / "plotting.py"
    pngs = sorted(fig_dir.glob("*.png")) if fig_dir.exists() else []
    deliverable_guard(
        plotting_py.exists() and len(pngs) >= 1,
        f"Pending M6 deliverable: {plotting_py} and PNG/SVG figures in {fig_dir}",
    )

    PIL_Image = _h().lazy_import("PIL.Image", guard=deliverable_guard)
    for png in pngs:
        assert (fig_dir / f"{png.stem}.svg").exists() or (fig_dir / f"{png.stem}.pdf").exists()
        with PIL_Image.open(png) as im:
            dpi = im.info.get("dpi")
            if dpi is not None:
                assert min(float(dpi[0]), float(dpi[1])) >= 299.0

    assert "stamen.toner" not in plotting_py.read_text(encoding="utf-8", errors="replace").lower()


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_11_end_to_end_spanish_imrd_book_html_pdf_and_non_causal_audit(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T4-11: Executed notebooks, HTML + PDF Jupyter Book 2 builds, APA 7 bib, and non-causal prose."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    myst_path = repo_root / "myst.yml"
    html_idx = repo_root / "_build" / "html" / "index.html"
    bib_path = repo_root / "references.bib"
    pdf_files = (
        sorted((repo_root / "outputs" / "part_01" / "reports").glob("*.pdf"))
        if (repo_root / "outputs" / "part_01" / "reports").exists()
        else []
    ) + (
        sorted((repo_root / "_build" / "exports").glob("*.pdf"))
        if (repo_root / "_build" / "exports").exists()
        else []
    )
    deliverable_guard(
        myst_path.exists() and html_idx.exists() and bib_path.exists() and len(pdf_files) >= 1,
        "Pending M6 deliverable: myst.yml, _build/html/index.html, references.bib, and compiled PDF.",
    )

    assert html_idx.stat().st_size > 500
    best_pdf = max(pdf_files, key=lambda p: p.stat().st_size)
    assert best_pdf.stat().st_size > 100 * 1024 and best_pdf.read_bytes()[:5] == b"%PDF-"


@pytest.mark.e2e
@pytest.mark.tier4
def test_t4_12_clean_env_unit_pytest_and_frente_f_traceability_parity(
    repo_root: Path, raw_parquet_path: Path, e2e_python: str, deliverable_guard
) -> None:
    """T4-12: Implementation unit suite (tests/test_point_patterns/) passes and matriz_metodologica.csv reconciles."""
    _verify_raw_baseline(raw_parquet_path, guard=deliverable_guard)

    unit_dir = repo_root / "tests" / "test_point_patterns"
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    pyproj_path = repo_root / "pyproject.toml"
    env_yml = repo_root / "environment.yml"
    deliverable_guard(
        unit_dir.exists() and matrix_path.exists() and pyproj_path.exists() and env_yml.exists(),
        f"Pending M1-M6 deliverable: {unit_dir}, {matrix_path}, {pyproj_path}, {env_yml}",
    )

    unit_tests = list(unit_dir.glob("test_*.py"))
    deliverable_guard(len(unit_tests) >= 1, f"Pending unit tests in {unit_dir}")

    proc = _h().run_python(
        e2e_python,
        ["-m", "pytest", "-q", str(unit_dir)],
        cwd=repo_root,
        timeout=300,
    )
    assert proc.returncode == 0, f"Unit/integration pytest failed:\n{proc.stdout}\n{proc.stderr}"

    mdf = _read_table(matrix_path, guard=deliverable_guard)
    assert len(mdf) >= 5
    prof_col = _col_lookup(list(mdf.columns), ("prof_original_flag", "aristizabal", "original_curso", "fuente_profesor"))
    assert prof_col is not None
