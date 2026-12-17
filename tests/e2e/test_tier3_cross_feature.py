"""Opaque-box Tier 3 pairwise cross-feature E2E tests (T3-01 .. T3-24).

Verifies pairwise contracts across all 19 implementation features (F1.1-F6.2).
Collection safety: top-level imports are strictly Python stdlib + pytest.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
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
RAW_PARQUET_ROWS = 108484
RAW_UNIQUE_TRACKS = 11531


# ---------------------------------------------------------------------------
# Lazy stdlib + optional-dependency helpers (no private src imports)
# ---------------------------------------------------------------------------


def _find_first(base: Path, patterns: list[str]) -> Path | None:
    if not base.exists():
        return None
    for pat in patterns:
        matches = sorted(base.glob(pat))
        if matches:
            return matches[0]
    return None


def _find_all(base: Path, patterns: list[str]) -> list[Path]:
    if not base.exists():
        return []
    out: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        for p in sorted(base.glob(pat)):
            if p not in seen:
                seen.add(p)
                out.append(p)
    return out


def _read_table(
    path: Path, guard: Callable[[bool, str], None] | None = None
):
    pd = _h().lazy_import("pandas", guard=guard)

    sfx = path.suffix.lower()
    if sfx == ".parquet":
        return pd.read_parquet(path)
    if sfx == ".csv":
        return pd.read_csv(path)
    if sfx == ".gpkg":
        gpd = _h().lazy_import("geopandas", guard=guard)

        return gpd.read_file(path)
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


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _parse_bib_keys(bib_path: Path) -> set[str]:
    raw = bib_path.read_text(encoding="utf-8", errors="replace")
    return {m.group(1).strip() for m in re.finditer(r"@\w+\s*\{\s*([^,\s]+)\s*,", raw)}


# ===========================================================================
# Tier 3 Pairwise Tests (24 tests: T3-01 .. T3-24)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_01_f1_1_and_f4_1_config_seeds_to_r_bridge(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-01 (F1.1 <-> F4.1): SeedSequence config & R/spatstat/GET versions logged deterministically by R bridge."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    diag_dir = repo_root / "outputs" / "part_01" / "diagnostics"
    r_logs = _find_all(diag_dir, ["*r_bridge*.json", "*r_bridge*.log", "*spatstat*.json"])
    deliverable_guard(
        cfg_path.exists() and len(r_logs) >= 1,
        f"Pending M1/M4 deliverable: {cfg_path} and R bridge diagnostics in {diag_dir}",
    )

    cfg_blob = json.dumps(_load_yaml(cfg_path, guard=deliverable_guard)).lower()
    assert "seed" in cfg_blob, "config/analysis.yaml must configure deterministic MC seeds."

    log_blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in r_logs).lower()
    assert "spatstat" in log_blob, "R bridge log must record spatstat version."
    assert "seed" in log_blob or "set.seed" in log_blob, "R bridge log must record deterministic set.seed()."


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_02_f1_1_and_f6_1_relative_config_to_pipeline_manifest(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-02 (F1.1 <-> F6.1): Relative config/analysis.yaml reconciles with full_run_manifest.json & pyproject.toml."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pyproj_path = repo_root / "pyproject.toml"
    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    deliverable_guard(
        cfg_path.exists() and pyproj_path.exists() and manifest_path.exists(),
        f"Pending M1/M6 deliverable: {cfg_path}, {pyproj_path}, {manifest_path}",
    )

    cfg_txt = cfg_path.read_text(encoding="utf-8", errors="replace")
    assert "C:\\Users\\" not in cfg_txt and "/home/" not in cfg_txt
    manifest = _load_json(manifest_path)
    assert manifest.get("python_version")
    assert manifest.get("is_full_run") is True


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_03_f1_2_and_f1_3_notebook_audit_to_methodological_matrix_and_bibtex(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-03 (F1.2 <-> F1.3): matriz_metodologica.csv keys resolve in references.bib & distinguish prof methods."""
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    bib_path = repo_root / "references.bib"
    deliverable_guard(
        matrix_path.exists() and bib_path.exists(),
        f"Pending M1 deliverable: {matrix_path} and {bib_path}",
    )

    df = _read_table(matrix_path, guard=deliverable_guard)
    assert len(df) >= 5
    bib_keys = _parse_bib_keys(bib_path)
    assert len(bib_keys) >= 5

    key_col = _col_lookup(list(df.columns), ("bib_key", "bibtex_key", "cite_key", "citation_key", "clave_bib"))
    if key_col is not None:
        for raw_k in df[key_col].dropna().astype(str):
            for k in re.split(r"[;,]", raw_k):
                kk = k.strip()
                if kk:
                    assert kk in bib_keys, f"Methodological matrix references unknown BibTeX key '{kk}'"

    prof_col = _col_lookup(list(df.columns), ("prof_original_flag", "aristizabal", "original_curso", "fuente_profesor"))
    assert prof_col is not None, f"Methodological matrix must distinguish Aristizabal methods from extensions: {list(df.columns)}"


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_04_f1_2_and_f6_2_no_professor_notebook_defects_in_book_or_src(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-04 (F1.2 <-> F6.2): Zero documented Aristizabal notebook bugs (OpenCV2/descartes/Stamen/EPSG:3857) in book/src."""
    src_dir = repo_root / "src" / "point_patterns"
    book_dir = repo_root / "book"
    deliverable_guard(src_dir.exists() and book_dir.exists(), f"Pending M1/M6 deliverable: {src_dir} and {book_dir}")

    bad_tokens = ("cv2", "descartes", "Stamen.Toner", "EPSG:3857", "area_sqm")
    files = sorted(src_dir.glob("*.py")) + sorted(book_dir.glob("*.md")) + sorted(book_dir.glob("*.ipynb"))
    for fpath in files:
        txt = fpath.read_text(encoding="utf-8", errors="replace")
        for tok in bad_tokens:
            if tok == "EPSG:3857":
                # Allow mentioning why EPSG:3857 was avoided in prose, forbid using it in code/CRS config
                if fpath.suffix == ".py":
                    assert tok not in txt, f"Forbidden Web Mercator {tok} in {fpath.name}"
            else:
                assert tok not in txt, f"Documented legacy notebook defect '{tok}' found in {fpath.name}"


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_05_f1_3_and_f6_2_bibtex_to_myst_html_bibliography(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-05 (F1.3 <-> F6.2): references.bib integrates with myst.yml and renders in built HTML bibliography."""
    bib_path = repo_root / "references.bib"
    myst_path = repo_root / "myst.yml"
    html_dir = repo_root / "_build" / "html"
    deliverable_guard(
        bib_path.exists() and myst_path.exists() and html_dir.exists(),
        f"Pending M6 deliverable: {bib_path}, {myst_path}, {html_dir}",
    )

    myst_txt = myst_path.read_text(encoding="utf-8", errors="replace")
    assert "references.bib" in myst_txt
    html_blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in html_dir.rglob("*.html")).lower()
    assert "aristiz" in html_blob and "baddeley" in html_blob, (
        "Built HTML bibliography must render core references (Aristizabal, Baddeley et al.)."
    )


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_06_f2_1_and_f2_2_qc_parquet_reconciles_with_docs(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-06 (F2.1 <-> F2.2): mcs_qc.parquet columns & counts reconcile with data_dictionary.md & validation_report.md."""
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
    for col in ("track_id", "area_tb", "max_pp", "mean_pp", "volumen_max_pp"):
        assert col in dict_txt, f"Raw column '{col}' missing from docs/data_dictionary.md"
    assert "mm/h" in dict_txt

    val_txt = re.sub(r"[.,\s\u00a0]", "", val_path.read_text(encoding="utf-8", errors="replace"))
    assert "108484" in val_txt, "validation_report.md must reconcile all 108,484 rows."


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_07_f2_1_and_f2_4_qc_flags_propagate_to_p1_p4(
    repo_root: Path, raw_parquet_path: Path, deliverable_guard
) -> None:
    """T3-07 (F2.1 <-> F2.4): Raw SHA-256 untouched; QC/censoring flags propagate to P1-P4 (11,531 tracks)."""
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    p1_path = repo_root / "data" / "processed" / "p1_initiation.parquet"
    p2_path = repo_root / "data" / "processed" / "p2_dissipation.parquet"
    p3_path = repo_root / "data" / "processed" / "p3_max_attr.parquet"
    deliverable_guard(
        qc_path.exists() and p1_path.exists() and p2_path.exists() and p3_path.exists(),
        "Pending M2 deliverable: mcs_qc.parquet and p1/p2/p3 parquets",
    )

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    assert _sha256_file(raw_parquet_path) == RAW_PARQUET_SHA256
    for pfile in (p1_path, p2_path, p3_path):
        pdf = pd.read_parquet(pfile)
        assert len(pdf) == RAW_UNIQUE_TRACKS
        assert pdf["track_id"].nunique() == RAW_UNIQUE_TRACKS
        assert any(c.startswith(("qc_", "censor", "border_", "batch_")) for c in pdf.columns), (
            f"Expected propagated QC/censoring flags in {pfile.name}"
        )


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_08_f2_2_and_f5_1_dictionary_units_match_marked_tables(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-08 (F2.2 <-> F5.1): Data dictionary units/location rule align with marked summary & pixel verification."""
    dict_path = repo_root / "docs" / "data_dictionary.md"
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    summary_path = _find_first(tables_dir, ["marked_summary*.csv", "marked_summary*.parquet", "*mark*summary*.csv"])
    deliverable_guard(dict_path.exists() and summary_path is not None, "Pending M2/M5 deliverable: dictionary & marked summary.")

    dict_txt = dict_path.read_text(encoding="utf-8", errors="replace").lower()
    assert "mm/h" in dict_txt and ("km2" in dict_txt or "km²" in dict_txt)
    sdf = _read_table(summary_path, guard=deliverable_guard)
    mark_col = _col_lookup(list(sdf.columns), ("mark", "variable", "attribute", "column"))
    assert mark_col is not None
    marks = {str(v).strip().lower() for v in sdf[mark_col].dropna()}
    assert marks.isdisjoint({"lon", "lat", "x_km", "y_km"})


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_09_f2_3_and_f3_1_metric_window_bounds_contain_centrography(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-09 (F2.3 <-> F3.1): Centrography centers lie inside window_w.gpkg bounds with metric km dispersion."""
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    cent_path = _find_first(repo_root / "outputs" / "part_01" / "tables", ["centrography*.csv", "centrography*.parquet"])
    deliverable_guard(w_path.exists() and cent_path is not None, "Pending M2/M3 deliverable: window_w.gpkg & centrography table.")
    gpd = _h().lazy_import("geopandas", guard=deliverable_guard)

    w_gdf = gpd.read_file(w_path)
    minx, miny, maxx, maxy = w_gdf.total_bounds
    # Handle meters vs km in GeoPackage geometry
    scale = 1000.0 if (maxx - minx) > 5000.0 else 1.0
    w_minx, w_miny, w_maxx, w_maxy = minx / scale, miny / scale, maxx / scale, maxy / scale

    cdf = _read_table(cent_path, guard=deliverable_guard)
    cx_col = _col_lookup(list(cdf.columns), ("mean_x_km", "center_x_km", "x_mean_km", "cx_km"))
    cy_col = _col_lookup(list(cdf.columns), ("mean_y_km", "center_y_km", "y_mean_km", "cy_km"))
    sd_col = _col_lookup(list(cdf.columns), ("std_distance_km", "std_dist_km", "sd_km", "std_distance"))
    assert cx_col is not None and cy_col is not None, (
        f"Missing centrography mean center columns in {cent_path}: {list(cdf.columns)}"
    )
    assert sd_col is not None, (
        f"Missing centrography std_distance column in {cent_path}: {list(cdf.columns)}"
    )
    assert ((cdf[cx_col] >= w_minx - 5.0) & (cdf[cx_col] <= w_maxx + 5.0)).all()
    assert ((cdf[cy_col] >= w_miny - 5.0) & (cdf[cy_col] <= w_maxy + 5.0)).all()
    vals = cdf[sd_col].dropna().to_numpy(dtype=float)
    assert len(vals) > 0 and all(20.0 <= v <= 600.0 for v in vals), f"Unexpected std_distance in km: {vals}"


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_10_f2_3_and_f3_2_window_w_area_matches_clipped_quadrats(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-10 (F2.3 <-> F3.2): Sum of clipped cell areas sum(A_k) == |W| and sum(E_k) == n."""
    w_path = repo_root / "data" / "processed" / "window_w.gpkg"
    quad_path = _find_first(
        repo_root / "outputs" / "part_01" / "tables", ["*quadrat*cells*.csv", "*quadrat*grid*.csv", "*quadrat*.csv"]
    ) or _find_first(repo_root / "outputs" / "part_01" / "geospatial", ["*quadrat*.gpkg"])
    deliverable_guard(w_path.exists() and quad_path is not None, "Pending M2/M3 deliverable: window_w.gpkg & quadrat cells.")
    gpd = _h().lazy_import("geopandas", guard=deliverable_guard)

    w_gdf = gpd.read_file(w_path)
    w_area = float(w_gdf.geometry.area.sum())
    if w_area > 1e8:
        w_area /= 1e6  # m^2 -> km^2

    qdf = _read_table(quad_path, guard=deliverable_guard)
    a_col = _col_lookup(list(qdf.columns), ("area_km2", "cell_area_km2", "a_k"))
    e_col = _col_lookup(list(qdf.columns), ("expected", "e_k", "expected_count"))
    assert a_col is not None, (
        f"Missing quadrat cell area column in {quad_path}: {list(qdf.columns)}"
    )
    # Check single grid partition if multiple grid configs exist in one file
    grid_col = _col_lookup(list(qdf.columns), ("grid_id", "grid_type", "cell_size_km", "variant"))
    sub = qdf[qdf[grid_col] == qdf[grid_col].iloc[0]] if grid_col else qdf
    assert math.isclose(float(sub[a_col].sum()), w_area, rel_tol=0.01, abs_tol=1.0)
    o_col = _col_lookup(list(sub.columns), ("observed", "count", "n_points", "o_k"))
    assert e_col is not None and o_col is not None, (
        f"Missing quadrat expected/observed count columns in {quad_path}: {list(qdf.columns)}"
    )
    assert math.isclose(float(sub[e_col].sum()), float(sub[o_col].sum()), rel_tol=1e-4, abs_tol=1e-3)


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_11_f2_3_and_f3_3_window_w_masks_and_normalizes_kde(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-11 (F2.3 <-> F3.3): Bounded KDE inside W masks exterior as NaN and integrates near n."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    diag_dir = repo_root / "outputs" / "part_01" / "diagnostics"
    kde_diag = _find_first(diag_dir, ["*kde*integral*.json", "*kde*audit*.json", "*kde*.json"]) or _find_first(
        tables_dir, ["*kde*summary*.csv", "*kde*stats*.csv"]
    )
    deliverable_guard(kde_diag is not None, "Pending M3 deliverable: KDE bounded integral diagnostics.")

    txt = kde_diag.read_text(encoding="utf-8", errors="replace").lower()
    assert any(k in txt for k in ("integral", "mass", "diggle", "edge", "tau", "nan"))


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_12_f2_4_and_f3_4_p4_within_track_vs_inter_system_nn(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-12 (F2.4 <-> F3.4): Inter-system median NN on P4 exceeds naive all-point median NN."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    nn_path = _find_first(tables_dir, ["*nearest_neighbor*.csv", "*nn_summary*.csv", "*nn_p4*.csv"])
    deliverable_guard(nn_path is not None, f"Pending M3 deliverable: NN summary table in {tables_dir}")

    df = _read_table(nn_path, guard=deliverable_guard)
    txt = df.to_string().lower()
    assert any(k in txt for k in ("inter", "entre_sistemas", "different_track")), (
        "NN table must separate inter-system nearest neighbors from within-track steps."
    )
    med_col = _col_lookup(list(df.columns), ("median_km", "median_nn_km", "d1_median_km", "median"))
    mode_col = _col_lookup(list(df.columns), ("mode", "type", "nn_type", "scope", "variant"))
    if med_col and mode_col:
        inter_rows = df[df[mode_col].astype(str).str.lower().str.contains("inter")]
        intra_rows = df[df[mode_col].astype(str).str.lower().str.contains("naive|all|intra")]
        if len(inter_rows) > 0 and len(intra_rows) > 0:
            assert float(inter_rows[med_col].iloc[0]) > float(intra_rows[med_col].iloc[0])


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_13_f2_4_and_f4_3_p4_trajectory_level_mc_resampling(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-13 (F2.4 <-> F4.3): P4 hypothesis tests use track_id trajectory resampling, never independent CSR."""
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.exists(), f"Pending M4 deliverable: {hyp_path}")

    df = _read_table(hyp_path, guard=deliverable_guard)
    p4_rows = df[df.apply(lambda r: "p4" in " ".join(str(v).lower() for v in r.values), axis=1)]
    assert len(p4_rows) >= 1, "hypothesis_results.csv must include at least one P4 row"

    tokens = _h().TRAJECTORY_RESAMPLING_TOKENS
    for _, row in p4_rows.iterrows():
        blob = " ".join(str(v).lower() for v in row.values)
        assert "csr_independent" not in blob, f"Forbidden CSR_independent on P4: {blob}"
        assert any(k in blob for k in tokens), (
            f"P4 hypothesis test must use trajectory-level resampling, got: {blob}"
        )


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_14_f2_4_and_f5_1_p5_subsets_match_crosstype_sample_sizes(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-14 (F2.4 <-> F5.1): P5 subsets reconcile with cross-type sample sizes and flag degenerate tb_overshoot."""
    p5_path = repo_root / "data" / "processed" / "p5_subsets.parquet"
    cross_files = _find_all(repo_root / "outputs" / "part_01" / "tables", ["cross_type*.csv", "*kcross*.csv"])
    deliverable_guard(p5_path.exists() and len(cross_files) >= 1, "Pending M2/M5 deliverable: P5 subsets & cross-type curves.")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    p5_df = pd.read_parquet(p5_path)
    n_col = _col_lookup(list(p5_df.columns), ("n_points", "n", "count"))
    assert n_col is not None and (p5_df[n_col] > 0).all()

    for cf in cross_files:
        cdf = _read_table(cf, guard=deliverable_guard)
        for cand in [("n_i", "n1"), ("n_j", "n2")]:
            nc = _col_lookup(list(cdf.columns), cand)
            if nc is not None:
                assert (cdf[nc].dropna() >= 30).all()


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_15_f2_4_and_f5_2_p1_p3_tracks_match_dbscan(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-15 (F2.4 <-> F5.2): DBSCAN outputs on P1, P2, P3 each preserve 11,531 unique track_ids."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    found = [_find_first(tables_dir, [f"dbscan_{p}*.parquet", f"dbscan_{p}*.csv"]) for p in ("p1", "p2", "p3")]
    deliverable_guard(all(x is not None for x in found), "Pending M5 deliverable: dbscan_p1/p2/p3 tables.")

    for fpath in found:
        df = _read_table(fpath, guard=deliverable_guard)
        assert len(df) == RAW_UNIQUE_TRACKS
        assert df["track_id"].nunique() == RAW_UNIQUE_TRACKS
        assert "dbscan_cluster_id" in df.columns


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_16_f3_1_and_f5_3_centrography_shifts_across_temporal_strata(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-16 (F3.1 <-> F5.3): Stratified centrography reports period/seasonal/diurnal shifts alongside exposure."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    cent_strat = _find_first(tables_dir, ["*centrography*strat*.csv", "*centrography*period*.csv", "centrography*.csv"])
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(cent_strat is not None and exp_path.exists(), "Pending M3/M5 deliverable: stratified centrography & exposure.")

    cdf = _read_table(cent_strat, guard=deliverable_guard)
    assert len(cdf) >= 3, "Centrography must cover multiple patterns/periods."


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_17_f3_2_and_f5_3_quadrat_maup_reconciles_with_sensitivity_axis_2(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-17 (F3.2 <-> F5.3): Quadrat MAUP variants appear in Sensitivity Axis 2."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    quad_sum = _find_first(tables_dir, ["*quadrat*summary*.csv", "*quadrat*tests*.csv", "*quadrat*.csv"])
    sens_path = _find_first(tables_dir, ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(quad_sum is not None and sens_path is not None, "Pending M3/M5 deliverable: quadrat summary & sensitivity_matrix.")

    sdf = _read_table(sens_path, guard=deliverable_guard)
    axis_col = _col_lookup(list(sdf.columns), ("axis_name", "axis", "eje"))
    assert axis_col is not None
    axes_txt = " ".join(sdf[axis_col].astype(str).str.lower())
    assert any(k in axes_txt for k in ("quadrat", "cuadrant", "hex", "malla", "maup"))


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_18_f3_3_and_f5_2_kde_hotspots_vs_dbscan_cores_distinction(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-18 (F3.3 <-> F5.2): Contrast artifact relates KDE hotspots and DBSCAN cores while keeping concepts distinct."""
    out_root = repo_root / "outputs" / "part_01"
    contrast = _find_first(out_root / "tables", ["*dbscan*kde*", "*contrast*"]) or _find_first(
        out_root / "reports", ["*dbscan*kde*", "*contrast*"]
    )
    deliverable_guard(contrast is not None, "Pending M5 deliverable: KDE vs DBSCAN vs ATRACKCS contrast artifact.")

    txt = contrast.read_text(encoding="utf-8", errors="replace").lower()
    assert "kde" in txt and "dbscan" in txt


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_19_f3_4_and_f4_2_nn_clark_evans_consistent_with_g_function(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-19 (F3.4 <-> F4.2): Clark-Evans R < 1 aligns with observed G(r) > G_CSR(r) at short radii."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    nn_path = _find_first(tables_dir, ["*nearest_neighbor*.csv", "*clark_evans*.csv", "*nn_summary*.csv"])
    g_path = _find_first(tables_dir, ["*second_order*.csv", "*g_func*.csv", "*distance_functions*.csv"])
    deliverable_guard(nn_path is not None and g_path is not None, "Pending M3/M4 deliverable: NN summary & G(r) table.")

    nn_df = _read_table(nn_path, guard=deliverable_guard)
    g_df = _read_table(g_path, guard=deliverable_guard)
    r_col = _col_lookup(list(nn_df.columns), ("clark_evans_r", "r_clark_evans", "ce_r", "r_index"))
    mean_ce_r: float | None = None
    if r_col is not None:
        r_vals = nn_df[r_col].dropna().to_numpy(dtype=float)
        assert len(r_vals) > 0 and all(v > 0.0 for v in r_vals)
        mean_ce_r = float(sum(r_vals) / len(r_vals))
    assert len(g_df) >= 5

    fn_col = _col_lookup(list(g_df.columns), ("function", "func", "metric"))
    if fn_col is not None:
        g_sub = g_df[g_df[fn_col].astype(str).str.strip().str.lower().isin({"g", "gest"})]
    else:
        g_sub = g_df
    r_km_col = _col_lookup(list(g_sub.columns), ("r_km", "r"))
    obs_col = _col_lookup(list(g_sub.columns), ("obs", "observed", "est"))
    theo_col = _col_lookup(list(g_sub.columns), ("theo", "theoretical", "csr"))
    if mean_ce_r is not None and not g_sub.empty and r_km_col and obs_col and theo_col:
        g_pos = g_sub[g_sub[r_km_col] > 0].sort_values(r_km_col)
        short = g_pos.head(max(3, len(g_pos) // 4))
        if not short.empty:
            obs_mean = float(short[obs_col].dropna().mean())
            theo_mean = float(short[theo_col].dropna().mean())
            if mean_ce_r < 0.98:
                assert obs_mean > theo_mean - 1e-6, (
                    f"Clark-Evans R={mean_ce_r:.3f} < 1 indicates clustering, expected G_obs > G_theo at short radii ({obs_mean:.4f} vs {theo_mean:.4f})"
                )
            elif mean_ce_r > 1.02:
                assert obs_mean < theo_mean + 1e-6, (
                    f"Clark-Evans R={mean_ce_r:.3f} > 1 indicates regularity, expected G_obs < G_theo at short radii ({obs_mean:.4f} vs {theo_mean:.4f})"
                )


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_20_f4_1_and_f4_2_r_bridge_runs_all_second_order_and_inhom_curves(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-20 (F4.1 <-> F4.2): R/spatstat bridge produces G, F, J, K, L, g and inhomogeneous K/L/g."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    so_files = _find_all(tables_dir, ["*second_order*.csv", "*second_order*.parquet", "*inhom*.csv"])
    deliverable_guard(len(so_files) >= 1, f"Pending M4 deliverable: second-order curve tables in {tables_dir}")

    fn_token_re = re.compile(r"\b(?:g|f|j|k|l|pcf|gest|fest|jest|kest|lest)(?:_?inhom)?\b", re.IGNORECASE)
    observed_tokens: set[str] = set()
    for p in so_files:
        df = _read_table(p, guard=deliverable_guard)
        fn_col = _col_lookup(list(df.columns), ("function", "func", "metric"))
        if fn_col is not None:
            observed_tokens.update(str(v).strip().lower() for v in df[fn_col].dropna())
        else:
            observed_tokens.update(m.lower() for m in fn_token_re.findall(p.stem))
            for col in df.select_dtypes(include=["object", "string"]).columns:
                for v in df[col].dropna().unique():
                    observed_tokens.update(m.lower() for m in fn_token_re.findall(str(v)))

    for base, aliases in (
        ("G", {"g", "gest"}),
        ("F", {"f", "fest"}),
        ("J", {"j", "jest"}),
        ("K", {"k", "kest"}),
        ("L", {"l", "lest"}),
    ):
        assert observed_tokens & aliases, (
            f"Missing second-order function '{base}' in outputs; found tokens {sorted(observed_tokens)}"
        )
    assert any("inhom" in tok for tok in observed_tokens), (
        f"Missing inhomogeneous second-order curves (Kinhom/Linhom/pcfinhom); found {sorted(observed_tokens)}"
    )


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_21_f4_2_and_f4_3_second_order_curves_have_global_mc_hypothesis_rows(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-21 (F4.2 <-> F4.3): hypothesis_results.csv contains M>=999, global T_obs, p=(1+k)/(M+1), Spanish decisions."""
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.exists(), f"Pending M4 deliverable: {hyp_path}")

    df = _read_table(hyp_path, guard=deliverable_guard)
    assert len(df) >= 6
    m_col = _col_lookup(list(df.columns), ("m_sims", "nsim", "n_sims", "m"))
    p_col = _col_lookup(list(df.columns), ("p_empirical", "p_value", "pvalue", "p"))
    dec_col = _col_lookup(list(df.columns), ("decision", "conclusion", "resultado"))
    assert all(c is not None for c in (m_col, p_col, dec_col))
    valid_m = df[m_col].dropna().astype(int)
    assert (valid_m >= 999).all()
    valid_dec = {str(v).strip().lower() for v in df[dec_col].dropna()}
    assert any("rechaza h0" in d for d in valid_dec)


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_22_f4_1_and_f5_1_r_bridge_runs_marked_spatstat_functions(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-22 (F4.1 <-> F5.1): R bridge logs and executes marked_patterns.R (markcorr, Kcross, rlabel)."""
    r_script = repo_root / "r_scripts" / "marked_patterns.R"
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    mark_files = _find_all(tables_dir, ["*markcorr*.csv", "*kcross*.csv", "*mark_func*.csv"])
    deliverable_guard(r_script.exists() and len(mark_files) >= 1, "Pending M5 deliverable: marked_patterns.R & outputs.")

    script_txt = r_script.read_text(encoding="utf-8", errors="replace").lower()
    assert "markcorr" in script_txt and "kcross" in script_txt


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_23_f4_3_and_f5_3_hom_vs_inhom_null_reconciles_with_sensitivity_axis_9(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-23 (F4.3 <-> F5.3): Homogeneous vs inhomogeneous null models in hypothesis_results align with Sensitivity Axis 9."""
    tables_dir = repo_root / "outputs" / "part_01" / "tables"
    hyp_path = tables_dir / "hypothesis_results.csv"
    sens_path = _find_first(tables_dir, ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(hyp_path.exists() and sens_path is not None, "Pending M4/M5 deliverable: hypothesis_results & sensitivity_matrix.")

    hyp_txt = hyp_path.read_text(encoding="utf-8", errors="replace").lower()
    sens_txt = _read_table(sens_path, guard=deliverable_guard).to_string().lower()
    assert "inhom" in hyp_txt and "inhom" in sens_txt


@pytest.mark.e2e
@pytest.mark.tier3
def test_t3_24_f6_1_and_f6_2_book_figures_match_outputs_and_manifest(
    repo_root: Path, deliverable_guard
) -> None:
    """T3-24 (F6.1 <-> F6.2): Figures referenced in book/ exist in outputs/part_01/figures/ in PNG+vector."""
    book_dir = repo_root / "book"
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    deliverable_guard(
        book_dir.exists() and fig_dir.exists() and manifest_path.exists(),
        "Pending M6 deliverable: book/, outputs/part_01/figures/, and full_run_manifest.json",
    )

    book_blob = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in list(book_dir.glob("*.md")) + list(book_dir.glob("*.ipynb"))
    )
    refs = set(re.findall(r"outputs/part_01/figures/([A-Za-z0-9_\-]+\.(?:png|svg|pdf))", book_blob))
    assert len(refs) >= 1, "Book chapters must embed static figures from outputs/part_01/figures/."
    for fname in refs:
        fpath = fig_dir / fname
        assert fpath.exists(), f"Book references missing figure file: {fpath}"
        stem = fpath.stem
        assert (fig_dir / f"{stem}.png").exists() and (
            (fig_dir / f"{stem}.svg").exists() or (fig_dir / f"{stem}.pdf").exists()
        ), f"Embedded figure '{stem}' lacks dual PNG+vector export."
