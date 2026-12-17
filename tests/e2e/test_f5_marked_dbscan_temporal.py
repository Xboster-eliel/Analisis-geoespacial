"""Opaque-box E2E tests for Features F5.1, F5.2, and F5.3 (Tiers 1 & 2).

Covers:
- F5.1: Marked point patterns, verified pixel-area recovery, P5 subsets,
  markcorr/markvario/Kmark, Kcross/Lcross/pcfcross, rlabel & track-restricted MC.
- F5.2: Metric DBSCAN on P1-P3, k-distance elbow, stability grid, noise
  preservation, conceptual contrast vs. KDE & ATRACKCS, reproducibility.
- F5.3: UTC->UTC-5 & LST audit, exposure normalization, annual/seasonal/diurnal/
  day-night & spatial strata, 9-axis sensitivity suite.

Collection safety: top-level imports are strictly Python stdlib + pytest.
"""

from __future__ import annotations

import json
import math
import os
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


RAW_PARQUET_ROWS = 108484
RAW_UNIQUE_TRACKS = 11531
FORBIDDEN_COORD_MARKS = {"lon", "lat", "longitude", "latitude", "x_km", "y_km", "x", "y"}

REQUIRED_SENSITIVITY_AXES = [
    ("window", ("window", "ventana", "domain", "w_")),
    ("quadrat", ("quadrat", "cuadrant", "hex", "grid", "malla", "maup")),
    ("kde", ("kde", "bandwidth", "ancho_banda", "bw")),
    ("distance_edge", ("radi", "edge", "borde", "r_max", "second_order")),
    ("dbscan", ("dbscan", "eps", "min_samples")),
    ("censored", ("censor", "censura", "incomplete", "incomplet")),
    ("tie_break", ("tie", "desempate", "p3")),
    ("qc_missing", ("qc", "strict", "missing", "faltante")),
    ("null_model", ("null", "nulo", "inhom", "hom")),
]


# ---------------------------------------------------------------------------
# Lazy stdlib + optional-dependency helpers (no private src imports)
# ---------------------------------------------------------------------------


def _outputs_root(repo_root: Path) -> Path:
    return repo_root / "outputs" / "part_01"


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
    found: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        for p in sorted(base.glob(pat)):
            if p not in seen:
                seen.add(p)
                found.append(p)
    return found


def _read_table(
    path: Path, guard: Callable[[bool, str], None] | None = None
):
    pd = _h().lazy_import("pandas", guard=guard)

    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix in {".csv", ".tsv"}:
        sep = "\t" if suffix == ".tsv" else ","
        return pd.read_csv(path, sep=sep)
    if suffix == ".gpkg":
        gpd = _h().lazy_import("geopandas", guard=guard)
        return gpd.read_file(path)
    if suffix == ".json":
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            return pd.DataFrame(data)
        return pd.DataFrame([data])
    raise ValueError(f"Unsupported table format: {path}")


def _read_json_or_table(
    path: Path, guard: Callable[[bool, str], None] | None = None
) -> Any:
    if path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    return _read_table(path, guard=guard)


def _load_yaml(
    path: Path, guard: Callable[[bool, str], None] | None = None
) -> dict[str, Any]:
    yaml = _h().lazy_import("yaml", guard=guard)
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    return data or {}


def _dump_yaml(
    path: Path,
    data: dict[str, Any],
    guard: Callable[[bool, str], None] | None = None,
) -> None:
    yaml = _h().lazy_import("yaml", guard=guard)
    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=True)


def _run_module(
    e2e_python: str,
    repo_root: Path,
    module_name: str,
    args: list[str],
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    src_dir = repo_root / "src"
    if src_dir.is_dir():
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else str(src_dir)
        )
    return subprocess.run(
        [e2e_python, "-m", module_name, *args],
        cwd=str(repo_root),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _probe_cli_help(
    e2e_python: str,
    repo_root: Path,
    module_name: str,
) -> tuple[bool, str]:
    try:
        proc = _run_module(e2e_python, repo_root, module_name, ["--help"], timeout=30)
    except Exception as exc:
        return False, str(exc)
    combined = f"{proc.stdout}\n{proc.stderr}"
    return proc.returncode == 0, combined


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


_TZ_STRIP_KEYS: frozenset[str] = frozenset(
    {
        "timezone",
        "timezone_source",
        "timezone_local",
        "utc_offset_hours",
        "local_timezone",
    }
)


def _strip_timezone_keys(node: Any, *, _is_root: bool = True) -> None:
    """Recursively remove timezone configuration keys across nested mappings."""
    if isinstance(node, dict):
        for k in list(node.keys()):
            kl = str(k).lower()
            if kl in _TZ_STRIP_KEYS:
                node.pop(k, None)
            elif _is_root and ("time" in kl or "tz" in kl or "temporal" in kl):
                if isinstance(node[k], dict):
                    _strip_timezone_keys(node[k], _is_root=False)
                    if not node[k]:
                        node.pop(k, None)
                else:
                    node.pop(k, None)
            else:
                _strip_timezone_keys(node[k], _is_root=False)
    elif isinstance(node, list):
        for item in node:
            _strip_timezone_keys(item, _is_root=False)


def _is_finite_series(
    series, guard: Callable[[bool, str], None] | None = None
) -> bool:
    np = _h().lazy_import("numpy", guard=guard)

    vals = series.dropna().to_numpy(dtype=float)
    return len(vals) > 0 and bool(np.all(np.isfinite(vals)))


# ===========================================================================
# F5.1 — Marked Point Patterns & Cross-Type Analysis (Tier 1: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_01_marginal_mark_statistics_and_physical_correlations(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-01: Marginal mark statistics & physical correlations exclude coordinates."""
    tables_dir = _outputs_root(repo_root) / "tables"
    processed_dir = repo_root / "data" / "processed"
    summary_path = _find_first(
        tables_dir, ["marked_summary*.csv", "marked_summary*.parquet", "*mark*summary*.csv"]
    )
    corr_path = _find_first(
        tables_dir, ["mark_correlations*.csv", "mark_correlations*.parquet", "*mark*corr*.csv"]
    )
    deliverable_guard(
        summary_path is not None and corr_path is not None,
        f"Pending M5 deliverable: marked summary/correlation tables under {tables_dir}",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    summary_df = _read_table(summary_path, guard=deliverable_guard)
    corr_df = _read_table(corr_path, guard=deliverable_guard)
    assert len(summary_df) >= 3, "Marked summary table must cover physical mark attributes."
    assert len(corr_df) >= 1, "Mark correlation table must be non-empty."

    mark_col = _col_lookup(list(summary_df.columns), ("mark", "variable", "attribute", "column"))
    assert mark_col is not None, f"Missing mark identifier column in {summary_path}"
    evaluated_marks = {str(v).strip().lower() for v in summary_df[mark_col].dropna()}
    assert evaluated_marks.isdisjoint(FORBIDDEN_COORD_MARKS), (
        f"Coordinates must NOT be treated as marks: {evaluated_marks & FORBIDDEN_COORD_MARKS}"
    )

    expected_physical = {"area_tb", "max_pp", "mean_pp"}
    assert evaluated_marks & expected_physical, (
        f"Expected physical marks {expected_physical}, found {evaluated_marks}"
    )

    for col_candidates in [("n", "count", "n_valid"), ("mean", "media"), ("median", "mediana")]:
        c = _col_lookup(list(summary_df.columns), col_candidates)
        assert c is not None, f"Missing statistic column matching {col_candidates} in {summary_path}"
        assert _is_finite_series(summary_df[c], guard=deliverable_guard), f"Non-finite values in {c}"

    # Verify numerical parity against p1..p4 if pattern column + parquet exist
    pattern_col = _col_lookup(list(summary_df.columns), ("pattern", "patron", "dataset"))
    mean_col = _col_lookup(list(summary_df.columns), ("mean", "media"))
    n_col = _col_lookup(list(summary_df.columns), ("n", "count", "n_valid"))
    p_map = {
        "p1": processed_dir / "p1_initiation.parquet",
        "p2": processed_dir / "p2_dissipation.parquet",
        "p3": processed_dir / "p3_max_attr.parquet",
        "p4": processed_dir / "p4_occupation.parquet",
    }
    if pattern_col and mean_col and n_col:
        for _, row in summary_df.iterrows():
            pkey = str(row[pattern_col]).strip().lower()
            mname = str(row[mark_col]).strip()
            for tag, pfile in p_map.items():
                if tag in pkey and pfile.exists():
                    pdf = pd.read_parquet(pfile)
                    if mname in pdf.columns:
                        vals = pdf[mname].dropna().astype(float)
                        assert int(row[n_col]) == len(vals), (
                            f"Sample size mismatch for {tag}/{mname}: {row[n_col]} vs {len(vals)}"
                        )
                        assert math.isclose(
                            float(row[mean_col]), float(vals.mean()), rel_tol=1e-6, abs_tol=1e-6
                        ), f"Mean mismatch for {tag}/{mname}"

    rho_cols = [c for c in corr_df.columns if any(k in c.lower() for k in ("pearson", "spearman", "rho", "corr"))]
    assert rho_cols, f"No correlation coefficient column found in {corr_path}"
    for rc in rho_cols:
        vals = pd.to_numeric(corr_df[rc], errors="coerce").dropna().to_numpy(dtype=float)
        assert len(vals) > 0 and np.all(np.isfinite(vals))
        assert np.all((vals >= -1.0 - 1e-9) & (vals <= 1.0 + 1e-9))


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_02_pixel_area_verification_before_physical_area_recovery(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-02: Pixel-area verification records 0.1 deg spacing, cos(phi), equal-area, verified=true."""
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    p4_path = repo_root / "data" / "processed" / "p4_occupation.parquet"
    audit_path = _find_first(
        diag_dir,
        [
            "pixel_area_verification.json",
            "pixel_area_verification.csv",
            "*pixel_area*.json",
            "*pixel_area*.csv",
        ],
    )
    deliverable_guard(
        audit_path is not None and p4_path.exists(),
        f"Pending M5/M2 deliverable: pixel_area_verification.* in {diag_dir} and {p4_path}",
    )

    payload = _read_json_or_table(audit_path, guard=deliverable_guard)
    text_blob = (
        json.dumps(payload, ensure_ascii=False).lower()
        if isinstance(payload, (dict, list))
        else payload.to_string().lower()
    )
    assert "0.1" in text_blob, "Audit must explicitly document 0.1 degree grid resolution."
    assert any(k in text_blob for k in ("cos", "latitud", "3.95", "9.45")), (
        "Audit must record latitudinal cos(phi) pixel area variation across [3.95, 9.45]."
    )
    assert any(k in text_blob for k in ("equal", "albers", "9377", "laea", "cea", "metric", "proyecci")), (
        "Audit must record metric/equal-area projection verification."
    )
    if isinstance(payload, dict):
        verified_val = payload.get("verified")
        assert verified_val is True, f"Expected verified=True, got {verified_val!r}"
        if "max_rel_discrepancy" in payload or "discrepancy_pct" in payload:
            disc = float(payload.get("max_rel_discrepancy", payload.get("discrepancy_pct", 0.0)))
            assert math.isfinite(disc) and disc >= 0.0
    else:
        vcol = _col_lookup(list(payload.columns), ("verified", "verificado", "passed"))
        assert vcol is not None and bool(payload[vcol].iloc[0]) is True


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_03_p5_exposure_controlled_marked_subset_comparisons(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-03: P5 subsets partition cleanly with subset_id, criterion, n_points, exposure_hours."""
    p5_path = repo_root / "data" / "processed" / "p5_subsets.parquet"
    tables_dir = _outputs_root(repo_root) / "tables"
    deliverable_guard(p5_path.exists(), f"Pending M2/M5 deliverable: {p5_path}")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    p5_df = pd.read_parquet(p5_path)
    assert len(p5_df) >= 2, "p5_subsets.parquet must define multiple marked subsets."

    for required_cand in [
        ("subset_id", "id_subconjunto"),
        ("base_pattern", "patron_base", "pattern"),
        ("criterion", "criterio", "rule"),
        ("n_points", "n", "count"),
        ("exposure_hours", "exposure", "valid_timesteps", "horas_exposicion"),
    ]:
        col = _col_lookup(list(p5_df.columns), required_cand)
        assert col is not None, f"Missing P5 metadata column matching {required_cand}"

    n_col = _col_lookup(list(p5_df.columns), ("n_points", "n", "count"))
    exp_col = _col_lookup(list(p5_df.columns), ("exposure_hours", "exposure", "valid_timesteps", "horas_exposicion"))
    assert (p5_df[n_col] > 0).all(), "Every documented P5 subset must have positive n_points."
    assert (p5_df[exp_col] > 0).all(), "Every documented P5 subset must have positive exposure."

    # Check if exposure-normalized P5 summary table exists
    p5_summary = _find_first(tables_dir, ["p5_*summary*.csv", "*p5*compar*.csv", "marked_subsets*.csv"])
    if p5_summary is not None:
        sdf = _read_table(p5_summary, guard=deliverable_guard)
        rate_col = _col_lookup(list(sdf.columns), ("rate", "intensity", "tasa", "intensidad"))
        assert rate_col is not None and _is_finite_series(sdf[rate_col], guard=deliverable_guard)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_04_spatial_mark_dependence_markcorr_markvario_kmark(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-04: markcorr (>0), markvario (>=0), Kmark finite over metric r_km + R bridge log."""
    tables_dir = _outputs_root(repo_root) / "tables"
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    mark_files = _find_all(
        tables_dir,
        ["*markcorr*.csv", "*markvario*.csv", "*kmark*.csv", "*mark_func*.csv", "*mark_func*.parquet"],
    )
    r_logs = _find_all(diag_dir, ["*r_bridge*.json", "*r_bridge*.log", "*marked*r*.log", "*spatstat*.json"])
    deliverable_guard(
        len(mark_files) >= 1 and len(r_logs) >= 1,
        f"Pending M5/M4 deliverable: marked function tables in {tables_dir} and R bridge logs in {diag_dir}",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    found_funcs: set[str] = set()
    for fpath in mark_files:
        df = _read_table(fpath, guard=deliverable_guard)
        assert len(df) >= 5, f"Marked curve table too short: {fpath}"
        r_col = _col_lookup(list(df.columns), ("r_km", "r"))
        obs_col = _col_lookup(list(df.columns), ("obs", "observed", "est", "iso", "trans"))
        assert r_col is not None and obs_col is not None, f"Missing r_km/obs columns in {fpath}"
        r_vals = df[r_col].to_numpy(dtype=float)
        obs_vals = df[obs_col].dropna().to_numpy(dtype=float)
        assert np.all(r_vals >= 0.0) and np.max(r_vals) > 0.0
        assert len(obs_vals) > 0 and np.all(np.isfinite(obs_vals))

        func_col = _col_lookup(list(df.columns), ("function", "func", "metric", "test_type"))
        if func_col is not None:
            for fn_val, grp in df.groupby(func_col):
                fn_low = str(fn_val).lower()
                vals = grp[obs_col].dropna().to_numpy(dtype=float)
                if "markcorr" in fn_low:
                    found_funcs.add("markcorr")
                    assert np.all(vals > 0.0), f"markcorr must be strictly positive in {fpath}"
                elif "markvario" in fn_low:
                    found_funcs.add("markvario")
                    assert np.all(vals >= -1e-12), f"markvario must be >= 0 in {fpath}"
                elif "kmark" in fn_low:
                    found_funcs.add("kmark")
        else:
            fname = fpath.name.lower()
            if "markcorr" in fname:
                found_funcs.add("markcorr")
                assert np.all(obs_vals > 0.0)
            elif "markvario" in fname:
                found_funcs.add("markvario")
                assert np.all(obs_vals >= -1e-12)
            elif "kmark" in fname:
                found_funcs.add("kmark")

    assert {"markcorr", "markvario", "kmark"}.issubset(found_funcs), (
        f"Expected markcorr, markvario, and Kmark outputs; found {found_funcs}"
    )

    log_blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in r_logs).lower()
    assert "spatstat" in log_blob and ("rscript" in log_blob or "seed" in log_blob), (
        "R bridge logs must record Rscript/spatstat version and deterministic seed."
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_05_cross_type_functions_kcross_lcross_pcfcross(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-05: Kcross, Lcross, pcfcross on well-populated classes (n_i, n_j >= 30) with edge correction."""
    tables_dir = _outputs_root(repo_root) / "tables"
    cross_files = _find_all(
        tables_dir,
        ["cross_type*.csv", "cross_type*.parquet", "*kcross*.csv", "*lcross*.csv", "*pcfcross*.csv"],
    )
    deliverable_guard(
        len(cross_files) >= 1,
        f"Pending M5 deliverable: cross-type curve tables in {tables_dir}",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    seen_funcs: set[str] = set()
    for fpath in cross_files:
        df = _read_table(fpath, guard=deliverable_guard)
        r_col = _col_lookup(list(df.columns), ("r_km", "r"))
        obs_col = _col_lookup(list(df.columns), ("obs", "observed", "iso", "trans"))
        edge_col = _col_lookup(list(df.columns), ("edge_correction", "correction", "edge"))
        assert r_col is not None and obs_col is not None
        assert edge_col is not None, f"Edge correction must be recorded in {fpath}"
        assert df[edge_col].dropna().astype(str).str.strip().ne("").all()

        for cand in [("n_i", "n1"), ("n_j", "n2")]:
            nc = _col_lookup(list(df.columns), cand)
            if nc is not None:
                assert (df[nc].dropna() >= 30).all(), f"Cross-type sample size < 30 in {fpath}"

        func_col = _col_lookup(list(df.columns), ("function", "func", "metric"))
        if func_col is not None:
            for fn_val, grp in df.groupby(func_col):
                fn_low = str(fn_val).lower()
                vals = grp[obs_col].dropna().to_numpy(dtype=float)
                if "kcross" in fn_low:
                    seen_funcs.add("kcross")
                    assert np.all(vals >= -1e-9)
                elif "lcross" in fn_low:
                    seen_funcs.add("lcross")
                    assert np.all(np.isfinite(vals))
                elif "pcfcross" in fn_low:
                    seen_funcs.add("pcfcross")
                    pos = grp[grp[r_col] > 0][obs_col].dropna().to_numpy(dtype=float)
                    assert len(pos) > 0 and np.all(pos >= -1e-9)
        else:
            fname = fpath.name.lower()
            vals = df[obs_col].dropna().to_numpy(dtype=float)
            if "kcross" in fname:
                seen_funcs.add("kcross")
                assert np.all(vals >= -1e-9)
            elif "lcross" in fname:
                seen_funcs.add("lcross")
                assert np.all(np.isfinite(vals))
            elif "pcfcross" in fname:
                seen_funcs.add("pcfcross")
                assert np.all(vals >= -1e-9)

    assert {"kcross", "lcross", "pcfcross"}.issubset(seen_funcs), (
        f"Expected Kcross, Lcross, and pcfcross outputs; found {seen_funcs}"
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_1_06_random_labeling_and_track_restricted_permutations(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.1-06: rlabel & track-restricted MC tests have M>=999, valid empirical p, Spanish decision."""
    hyp_path = _outputs_root(repo_root) / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.exists(), f"Pending M4/M5 deliverable: {hyp_path}")

    df = _read_table(hyp_path, guard=deliverable_guard)
    test_col = _col_lookup(list(df.columns), ("test_id", "function", "null_model", "method", "hypothesis"))
    assert test_col is not None

    marked_mask = df.apply(
        lambda r: any(
            k in " ".join(str(v).lower() for v in r.values)
            for k in ("rlabel", "markcorr", "markvario", "kmark", "kcross", "track_restricted", "track_id")
        ),
        axis=1,
    )
    mdf = df[marked_mask]
    deliverable_guard(len(mdf) >= 1, "Pending M5 deliverable: marked hypothesis rows in hypothesis_results.csv")

    m_col = _col_lookup(list(mdf.columns), ("m_sims", "nsim", "n_sims", "m"))
    p_col = _col_lookup(list(mdf.columns), ("p_empirical", "p_value", "pvalue", "p"))
    seed_col = _col_lookup(list(mdf.columns), ("seed", "semilla"))
    dec_col = _col_lookup(list(mdf.columns), ("decision", "conclusion", "resultado"))
    assert all(c is not None for c in (m_col, p_col, seed_col, dec_col))

    for _, row in mdf.iterrows():
        m_val = int(row[m_col])
        p_val = float(row[p_col])
        assert m_val >= 999, f"M_sims must be >= 999, got {m_val}"
        assert (1.0 / (m_val + 1.0)) - 1e-12 <= p_val <= 1.0 + 1e-12, f"Invalid empirical p={p_val}"
        assert str(row[seed_col]).strip() != "", "Seed must be logged."
        dec = str(row[dec_col]).strip().lower()
        assert dec in {"se rechaza h0", "no se rechaza h0"}, (
            f"Decision must use Spanish convention 'se rechaza H0'/'no se rechaza H0', got {dec!r}"
        )

    resamp_col = _col_lookup(list(mdf.columns), ("resampling_unit", "unidad_remuestreo", "permutation_mode"))
    if resamp_col is not None:
        units = {str(v).lower() for v in mdf[resamp_col].dropna()}
        assert any("track" in u or "stratum" in u or "estrato" in u for u in units)


# ===========================================================================
# F5.1 — Marked Patterns Boundary & Negative Tests (Tier 2: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_01_reject_pixel_area_recovery_without_verification(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.1-01: Reject pixel-area recovery if verification flag/projection check is disabled."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    deliverable_guard(
        cfg_path.exists() and pipeline_py.exists(),
        f"Pending M1/M5 deliverable: {cfg_path} and {pipeline_py}",
    )

    ok_help, help_txt = _probe_cli_help(e2e_python, repo_root, "point_patterns.marked")
    if ok_help and "--config" in help_txt:
        mod = "point_patterns.marked"
    else:
        ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
        deliverable_guard(ok_pipe and "--config" in pipe_help, "CLI lacks --config entrypoint for marked validation.")
        mod = "point_patterns.pipeline"

    cfg = _load_yaml(cfg_path, guard=deliverable_guard)
    marked_sec = cfg.setdefault("marked", cfg.setdefault("f5", {}))
    marked_sec["pixel_area_verification"] = False
    marked_sec["verify_pixel_area"] = False
    marked_sec["recover_pixel_area"] = True
    tmp_cfg = tmp_path / "bad_pixel_area.yaml"
    _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)

    proc = _run_module(e2e_python, repo_root, mod, ["--config", str(tmp_cfg)], timeout=45)
    assert proc.returncode != 0, (
        "Marked pixel-area recovery with verification disabled must fail non-zero, not silently proceed."
    )
    msg = f"{proc.stdout}\n{proc.stderr}".lower()
    assert any(k in msg for k in ("pixel", "area", "verif", "proyec", "project", "resol")), (
        f"Expected clear pixel-area verification error message, got: {msg[:400]}"
    )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_02_degenerate_binary_class_guard_tb_overshoot(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.1-02: Degenerate binary class tb_overshoot (n_false=1) must not yield spurious Kcross p-value."""
    tables_dir = _outputs_root(repo_root) / "tables"
    hyp_path = tables_dir / "hypothesis_results.csv"
    deliverable_guard(hyp_path.exists(), f"Pending M5 deliverable: {hyp_path}")

    hyp_df = _read_table(hyp_path, guard=deliverable_guard)
    tb_rows = hyp_df[
        hyp_df.apply(lambda r: "tb_overshoot" in " ".join(str(v).lower() for v in r.values), axis=1)
    ]
    if len(tb_rows) > 0:
        status_col = _col_lookup(list(tb_rows.columns), ("status", "estado", "note", "nota", "decision"))
        p_col = _col_lookup(list(tb_rows.columns), ("p_empirical", "p_value", "pvalue", "p"))
        assert status_col is not None
        for _, row in tb_rows.iterrows():
            status_txt = str(row[status_col]).lower()
            assert any(
                k in status_txt for k in ("insufficient", "insuficiente", "skip", "omit", "degenerate", "degener")
            ), f"tb_overshoot (n_false=1) must be flagged insufficient/skipped, got {status_txt!r}"
            if p_col is not None and row[p_col] == row[p_col]:
                raise AssertionError(f"Fabricated p-value emitted for degenerate tb_overshoot: {row[p_col]}")

    cross_files = _find_all(
        tables_dir,
        ["cross_type*.csv", "cross_type*.parquet", "*kcross*.csv", "*kcross*.parquet"],
    )
    for cf in cross_files:
        cdf = _read_table(cf, guard=deliverable_guard)
        has_tb = cdf.apply(lambda r: "tb_overshoot" in " ".join(str(v).lower() for v in r.values), axis=1).any()
        assert not has_tb, f"Degenerate tb_overshoot class must not produce Kcross curves in {cf}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_03_reject_naive_rlabel_on_p4_track_autocorrelated_marks(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.1-03: Naive ungrouped rlabel on P4 must be rejected or blocked in favor of track_restricted."""
    tables_dir = _outputs_root(repo_root) / "tables"
    hyp_path = tables_dir / "hypothesis_results.csv"
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(hyp_path.exists() and cfg_path.exists(), f"Pending M5 deliverable: {hyp_path}")

    hyp_df = _read_table(hyp_path, guard=deliverable_guard)
    p4_marked = hyp_df[
        hyp_df.apply(
            lambda r: "p4" in " ".join(str(v).lower() for v in r.values)
            and any(k in " ".join(str(v).lower() for v in r.values) for k in ("rlabel", "mark", "kcross")),
            axis=1,
        )
    ]
    for _, row in p4_marked.iterrows():
        blob = " ".join(str(v).lower() for v in row.values)
        assert "naive_rlabel" not in blob, "Naive ungrouped rlabel must NEVER be used on P4!"
        assert any(k in blob for k in ("track_id", "track_restricted", "trayectoria", "insufficient", "skip")), (
            f"P4 marked permutation must enforce track-restricted resampling, got: {blob}"
        )

    # Also test CLI rejection if marked CLI accepts mode=naive_rlabel on P4
    ok_help, help_txt = _probe_cli_help(e2e_python, repo_root, "point_patterns.marked")
    out_flag = "--output-dir" if "--output-dir" in help_txt else ("--output" if "--output" in help_txt else None)
    if ok_help and "--pattern" in help_txt and "--mode" in help_txt and out_flag is not None:
        args = ["--pattern", "P4", "--mode", "naive_rlabel", out_flag, str(tmp_path)]
        if "--input" in help_txt:
            pd = _h().lazy_import("pandas", guard=deliverable_guard)
            syn_pq = tmp_path / "p4_syn.parquet"
            pd.DataFrame(
                {
                    "track_id": ["t1", "t1", "t2", "t2"],
                    "x_km": [10.0, 11.0, 50.0, 51.0],
                    "y_km": [10.0, 11.0, 50.0, 51.0],
                    "max_pp": [20.0, 22.0, 30.0, 31.0],
                }
            ).to_parquet(syn_pq, index=False)
            args.extend(["--input", str(syn_pq)])
        proc = _run_module(
            e2e_python,
            repo_root,
            "point_patterns.marked",
            args,
            timeout=30,
        )
        assert proc.returncode != 0, "CLI must reject mode=naive_rlabel on P4."
        msg = f"{proc.stdout}\n{proc.stderr}".lower()
        assert "unrecognized arguments" not in msg and "arguments are required" not in msg, (
            f"CLI rejected due to argparse mismatch rather than P4 naive_rlabel guard: {msg[:400]}"
        )
        assert any(
            k in msg
            for k in (
                "naive",
                "rlabel",
                "track",
                "trayector",
                "p4",
                "pseudorep",
                "restring",
                "restricted",
                "prohib",
                "invalid",
                "unsupported",
            )
        ), f"Expected domain-relevant rejection message for naive_rlabel on P4, got: {msg[:400]}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_04_reject_coordinates_configured_as_marks(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.1-04: Reject lon/lat or x_km/y_km when listed in mark_columns in config."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    deliverable_guard(cfg_path.exists() and pipeline_py.exists(), f"Pending M1/M5 deliverable: {pipeline_py}")

    ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
    deliverable_guard(ok_pipe and "--config" in pipe_help, "pipeline CLI does not expose --config yet.")

    cfg = _load_yaml(cfg_path, guard=deliverable_guard)
    # Inject forbidden coordinate column into any existing mark_columns list or marked section
    injected = False
    for sec in cfg.values():
        if isinstance(sec, dict) and "mark_columns" in sec:
            sec["mark_columns"] = ["lat", "x_km", "max_pp"]
            injected = True
    if not injected:
        cfg["mark_columns"] = ["lat", "x_km", "max_pp"]

    tmp_cfg = tmp_path / "coord_as_mark.yaml"
    _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)
    proc = _run_module(e2e_python, repo_root, "point_patterns.pipeline", ["--config", str(tmp_cfg)], timeout=45)
    assert proc.returncode != 0, "Config listing lat/x_km as mark_columns must fail non-zero."
    msg = f"{proc.stdout}\n{proc.stderr}".lower()
    assert "unrecognized arguments" not in msg, f"Unexpected argparse failure: {msg[:400]}"
    assert any(
        k in msg for k in ("mark", "marca", "coord", "lat", "lon", "x_km", "y_km", "ubica", "forbid", "invalid")
    ), f"Expected coordinate-as-mark validation error message, got: {msg[:400]}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_05_nan_zero_variance_negative_mark_guard(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.1-05: Real all-NaN kinematic rows (qc_kinematic_nan) produce no inf/NaN markcorr/summary."""
    qc_path = repo_root / "data" / "interim" / "mcs_qc.parquet"
    tables_dir = _outputs_root(repo_root) / "tables"
    summary_path = _find_first(tables_dir, ["marked_summary*.csv", "marked_summary*.parquet", "*mark*summary*.csv"])
    deliverable_guard(
        qc_path.exists() and summary_path is not None,
        f"Pending M2/M5 deliverable: {qc_path} and marked summary table in {tables_dir}",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    qc_df = pd.read_parquet(qc_path)
    if "qc_kinematic_nan" in qc_df.columns:
        nan_count = int(qc_df["qc_kinematic_nan"].sum())
        assert nan_count >= 174, f"Expected >= 174 kinematic NaN rows flagged, got {nan_count}"

    sdf = _read_table(summary_path, guard=deliverable_guard)
    for col in sdf.select_dtypes(include=["number"]).columns:
        vals = sdf[col].to_numpy(dtype=float)
        assert not np.any(np.isinf(vals)), f"Infinite value found in {summary_path} column {col}"

    mark_files = _find_all(tables_dir, ["*markcorr*.csv", "*markvario*.csv", "*kmark*.csv"])
    for mf in mark_files:
        mdf = _read_table(mf, guard=deliverable_guard)
        obs_col = _col_lookup(list(mdf.columns), ("obs", "observed", "est"))
        if obs_col:
            vals = mdf[obs_col].dropna().to_numpy(dtype=float)
            assert not np.any(np.isinf(vals)), f"Infinite value in {mf}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_1_06_ultra_sparse_stratum_mark_dependence_guard(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.1-06: Ultra-sparse subset (n=3) skips markcorr/Kmark with insufficient_n instead of crashing."""
    marked_py = repo_root / "src" / "point_patterns" / "marked.py"
    deliverable_guard(marked_py.exists(), f"Pending M5 deliverable: {marked_py}")

    ok_help, help_txt = _probe_cli_help(e2e_python, repo_root, "point_patterns.marked")
    if ok_help and "--input" in help_txt and "--output-dir" in help_txt:
        pd = _h().lazy_import("pandas", guard=deliverable_guard)
        tiny_parquet = tmp_path / "tiny_3pts.parquet"
        pd.DataFrame(
            {
                "track_id": ["t1", "t2", "t3"],
                "x_km": [10.0, 20.0, 30.0],
                "y_km": [10.0, 25.0, 15.0],
                "max_pp": [12.0, 18.0, 25.0],
            }
        ).to_parquet(tiny_parquet, index=False)
        proc = _run_module(
            e2e_python,
            repo_root,
            "point_patterns.marked",
            ["--input", str(tiny_parquet), "--output-dir", str(tmp_path)],
            timeout=30,
        )
        # Either exits cleanly with insufficient_n status file OR raises clean non-R-crash guard
        if proc.returncode == 0:
            out_files = list(tmp_path.glob("*"))
            assert out_files, "Expected status/diagnostic output for n=3 sparse stratum"
        else:
            msg = f"{proc.stdout}\n{proc.stderr}".lower()
            assert any(k in msg for k in ("insufficient", "min", "sample", "n=3", "sparse"))
    else:
        # Check persisted diagnostics/tables have no NaN/crash artifacts for low-n strata
        tables_dir = _outputs_root(repo_root) / "tables"
        hyp_path = tables_dir / "hypothesis_results.csv"
        deliverable_guard(hyp_path.exists(), f"Pending M5 deliverable: {hyp_path}")
        df = _read_table(hyp_path, guard=deliverable_guard)
        n_col = _col_lookup(list(df.columns), ("n_points", "n", "sample_size"))
        status_col = _col_lookup(list(df.columns), ("status", "estado", "decision"))
        if n_col and status_col:
            low_n = df[df[n_col].fillna(999) < 5]
            for _, row in low_n.iterrows():
                assert any(k in str(row[status_col]).lower() for k in ("insufficient", "skip", "omit"))


# ===========================================================================
# F5.2 — Metric DBSCAN & Stability Analysis (Tier 1: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_01_metric_dbscan_execution_on_p1_p2_p3(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.2-01: Separate DBSCAN outputs for P1, P2, P3 with n=11,531, metric km, dbscan_cluster_id."""
    tables_dir = _outputs_root(repo_root) / "tables"
    geo_dir = _outputs_root(repo_root) / "geospatial"

    per_pattern: dict[str, Path] = {}
    for ptag in ("p1", "p2", "p3"):
        found = _find_first(
            tables_dir, [f"dbscan_{ptag}*.parquet", f"dbscan_{ptag}*.csv", f"*{ptag}*dbscan*.parquet", f"*{ptag}*dbscan*.csv"]
        ) or _find_first(geo_dir, [f"dbscan_{ptag}*.gpkg", f"*{ptag}*dbscan*.gpkg"])
        if found is not None:
            per_pattern[ptag] = found

    deliverable_guard(
        len(per_pattern) == 3,
        f"Pending M5 deliverable: separate DBSCAN outputs for p1, p2, p3 in {tables_dir} / {geo_dir}",
    )

    for ptag, fpath in per_pattern.items():
        df = _read_table(fpath, guard=deliverable_guard)
        assert len(df) == RAW_UNIQUE_TRACKS, f"{ptag} DBSCAN rows={len(df)} != {RAW_UNIQUE_TRACKS}"
        assert "dbscan_cluster_id" in df.columns, f"Missing 'dbscan_cluster_id' in {fpath}"
        assert "track_id" in df.columns, f"Missing preserved 'track_id' in {fpath}"
        assert df["track_id"].nunique() == RAW_UNIQUE_TRACKS
        assert (df["dbscan_cluster_id"] >= -1).all()
        assert any(c in df.columns for c in ("x_km", "geometry")), f"Metric coordinates missing in {fpath}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_02_k_distance_elbow_justification_for_eps(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.2-02: Sorted k-distance curve is non-decreasing and documents mesoscale elbow eps_km."""
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    kdist_files = _find_all(diag_dir, ["dbscan_kdist*.csv", "dbscan_kdist*.parquet", "*kdist*.csv", "*k_dist*.csv"])
    deliverable_guard(len(kdist_files) >= 1, f"Pending M5 deliverable: DBSCAN k-dist diagnostics in {diag_dir}")

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    for kf in kdist_files:
        df = _read_table(kf, guard=deliverable_guard)
        assert len(df) >= 100
        dist_col = _col_lookup(list(df.columns), ("k_dist_km", "kdist_km", "distance_km", "dist_km", "distance"))
        assert dist_col is not None, f"Missing k-distance km column in {kf}"
        vals = df[dist_col].dropna().to_numpy(dtype=float)
        assert np.all(np.isfinite(vals)) and np.all(vals >= 0.0)
        # Allow either ascending or descending sorted order, must be monotonic
        diffs = np.diff(vals)
        assert np.all(diffs >= -1e-9) or np.all(diffs <= 1e-9), f"k-distance curve not sorted monotonically in {kf}"

    cfg_path = repo_root / "config" / "analysis.yaml"
    if cfg_path.exists():
        cfg = _load_yaml(cfg_path, guard=deliverable_guard)
        blob = json.dumps(cfg).lower()
        assert "dbscan" in blob or "eps" in blob


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_03_dbscan_parameter_grid_sweep_and_stability_metrics(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.2-03: DBSCAN parameter grid (>=6 combos/pattern) with n_clusters, noise_pct, silhouette, ARI."""
    tables_dir = _outputs_root(repo_root) / "tables"
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    stab_path = _find_first(tables_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"]) or _find_first(
        diag_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"]
    )
    deliverable_guard(stab_path is not None, f"Pending M5 deliverable: dbscan_stability*.csv in {tables_dir}/{diag_dir}")

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    df = _read_table(stab_path, guard=deliverable_guard)
    assert len(df) >= 6, f"Expected >= 6 parameter grid rows, got {len(df)}"

    for cand in [
        ("eps_km", "eps"),
        ("min_samples",),
        ("n_clusters", "clusters"),
        ("noise_pct", "pct_noise", "noise_fraction"),
    ]:
        col = _col_lookup(list(df.columns), cand)
        assert col is not None, f"Missing column {cand} in {stab_path}"

    ncl_col = _col_lookup(list(df.columns), ("n_clusters", "clusters"))
    npct_col = _col_lookup(list(df.columns), ("noise_pct", "pct_noise", "noise_fraction"))
    sil_col = _col_lookup(list(df.columns), ("silhouette",))
    ari_col = _col_lookup(list(df.columns), ("ari", "ari_vs_baseline"))
    assert sil_col is not None and ari_col is not None, "Missing silhouette or ARI column in DBSCAN stability table."

    assert (df[ncl_col] >= 0).all()
    npct = df[npct_col].to_numpy(dtype=float)
    assert np.all((npct >= 0.0) & (npct <= 100.0))

    multi = df[df[ncl_col] >= 2][sil_col].dropna().to_numpy(dtype=float)
    if len(multi) > 0:
        assert np.all((multi >= -1.0 - 1e-6) & (multi <= 1.0 + 1e-6))
    ari_vals = df[ari_col].dropna().to_numpy(dtype=float)
    assert len(ari_vals) > 0 and np.all((ari_vals >= -1.0 - 1e-6) & (ari_vals <= 1.0 + 1e-6))


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_04_dbscan_noise_point_preservation(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.2-04: Noise points (dbscan_cluster_id == -1) are preserved with valid coords & QC flags."""
    tables_dir = _outputs_root(repo_root) / "tables"
    p1_db = _find_first(tables_dir, ["dbscan_p1*.parquet", "dbscan_p1*.csv", "*p1*dbscan*.csv"])
    deliverable_guard(p1_db is not None, f"Pending M5 deliverable: P1 DBSCAN table in {tables_dir}")

    df = _read_table(p1_db, guard=deliverable_guard)
    assert len(df) == RAW_UNIQUE_TRACKS
    assert "dbscan_cluster_id" in df.columns
    noise = df[df["dbscan_cluster_id"] == -1]
    assert len(noise) >= 0  # May be 0 for generous eps, but if >0 must have valid coords
    if len(noise) > 0:
        x_col = _col_lookup(list(noise.columns), ("x_km",))
        y_col = _col_lookup(list(noise.columns), ("y_km",))
        if x_col and y_col:
            assert noise[x_col].notna().all() and noise[y_col].notna().all()


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_05_explicit_contrast_table_dbscan_kde_atrackcs(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.2-05: Contrast artifact differentiates ATRACKCS track_id, KDE intensity, and DBSCAN clusters."""
    out_root = _outputs_root(repo_root)
    contrast_path = _find_first(out_root / "tables", ["*dbscan*kde*atrackcs*", "*contrast*dbscan*", "*conceptual*"]) or _find_first(
        out_root / "reports", ["*dbscan*kde*", "*contrast*"]
    )
    deliverable_guard(
        contrast_path is not None,
        f"Pending M5 deliverable: DBSCAN vs KDE vs ATRACKCS contrast artifact in {out_root}",
    )

    text = contrast_path.read_text(encoding="utf-8", errors="replace").lower()
    assert "atrackcs" in text and "kde" in text and "dbscan" in text
    assert any(k in text for k in ("eventos/km", "intensidad", "continua", "superficie"))
    assert any(k in text for k in ("track_id", "trayectoria", "ciclo de vida", "lifecycle"))


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_2_06_deterministic_dbscan_cli_reproducibility(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T1-F5.2-06: Running DBSCAN entrypoint twice on identical synthetic projected data yields identical output."""
    clust_py = repo_root / "src" / "point_patterns" / "clustering.py"
    deliverable_guard(clust_py.exists(), f"Pending M5 deliverable: {clust_py}")

    ok_help, help_txt = _probe_cli_help(e2e_python, repo_root, "point_patterns.clustering")
    deliverable_guard(
        ok_help and "--input" in help_txt and "--output" in help_txt,
        "point_patterns.clustering CLI does not expose --input/--output flags; testing persisted reproducibility instead.",
    )

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    rng = np.random.default_rng(42)
    c1 = rng.normal(loc=[100.0, 100.0], scale=5.0, size=(90, 2))
    c2 = rng.normal(loc=[250.0, 250.0], scale=5.0, size=(90, 2))
    noise = rng.uniform(low=0.0, high=400.0, size=(20, 2))
    pts = np.vstack([c1, c2, noise])
    in_parquet = tmp_path / "synth_dbscan.parquet"
    pd.DataFrame(
        {"track_id": [f"t_{i}" for i in range(len(pts))], "x_km": pts[:, 0], "y_km": pts[:, 1]}
    ).to_parquet(in_parquet, index=False)

    out1 = tmp_path / "run1.csv"
    out2 = tmp_path / "run2.csv"
    p1 = _run_module(
        e2e_python, repo_root, "point_patterns.clustering", ["--input", str(in_parquet), "--output", str(out1)]
    )
    p2 = _run_module(
        e2e_python, repo_root, "point_patterns.clustering", ["--input", str(in_parquet), "--output", str(out2)]
    )
    assert p1.returncode == 0 and p2.returncode == 0
    assert out1.read_bytes() == out2.read_bytes(), "DBSCAN CLI output must be 100% deterministic across runs."


# ===========================================================================
# F5.2 — Metric DBSCAN Boundary & Negative Tests (Tier 2: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_01_reject_dbscan_on_unprojected_degrees(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.2-01: Reject DBSCAN executed on geographic degrees (EPSG:4326 / lon-lat)."""
    clust_py = repo_root / "src" / "point_patterns" / "clustering.py"
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(clust_py.exists() and cfg_path.exists(), f"Pending M5 deliverable: {clust_py}")
    pd = _h().lazy_import("pandas", guard=deliverable_guard)

    ok_help, help_txt = _probe_cli_help(e2e_python, repo_root, "point_patterns.clustering")
    out_flag = "--output-dir" if "--output-dir" in help_txt else ("--output" if "--output" in help_txt else None)
    if ok_help and "--input" in help_txt and out_flag is not None:
        deg_parquet = tmp_path / "degrees.parquet"
        pd.DataFrame(
            {
                "track_id": [f"t{i}" for i in range(20)],
                "lon": [-75.0 + 0.05 * i for i in range(20)],
                "lat": [6.0 + 0.05 * i for i in range(20)],
            }
        ).to_parquet(deg_parquet, index=False)
        out_target = tmp_path / "out_dir" if out_flag == "--output-dir" else tmp_path / "out.csv"
        args = ["--input", str(deg_parquet), out_flag, str(out_target)]
        if "--crs" in help_txt:
            args.extend(["--crs", "EPSG:4326"])
        proc = _run_module(e2e_python, repo_root, "point_patterns.clustering", args, timeout=30)
        assert proc.returncode != 0, "DBSCAN must reject unprojected EPSG:4326 degree coordinates."
        msg = f"{proc.stdout}\n{proc.stderr}".lower()
        assert "unrecognized arguments" not in msg and "arguments are required" not in msg, (
            f"CLI rejected due to argparse mismatch rather than CRS guard: {msg[:400]}"
        )
        assert any(
            k in msg
            for k in ("crs", "4326", "degree", "grado", "unproject", "project", "proyec", "metric", "x_km", "y_km")
        ), f"Expected unprojected-CRS rejection message, got: {msg[:400]}"
    else:
        ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
        deliverable_guard(ok_pipe and "--config" in pipe_help, "No CLI available for CRS validation check.")
        cfg = _load_yaml(cfg_path, guard=deliverable_guard)
        for k in ("crs", "metric_crs", "epsg"):
            if k in cfg and not isinstance(cfg[k], dict):
                cfg[k] = "EPSG:4326"
        if isinstance(cfg.get("crs"), dict):
            cfg["crs"]["metric_crs"] = "EPSG:4326"
            cfg["crs"]["metric_epsg"] = 4326
            cfg["crs"]["epsg"] = 4326
        tmp_cfg = tmp_path / "deg_crs.yaml"
        _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)
        proc = _run_module(e2e_python, repo_root, "point_patterns.pipeline", ["--config", str(tmp_cfg)], timeout=45)
        assert proc.returncode != 0, "Pipeline must reject EPSG:4326 as metric CRS."
        msg = f"{proc.stdout}\n{proc.stderr}".lower()
        assert "unrecognized arguments" not in msg, f"Unexpected argparse failure: {msg[:400]}"
        assert any(
            k in msg for k in ("crs", "4326", "degree", "grado", "project", "proyec", "metric")
        ), f"Expected metric-CRS rejection message, got: {msg[:400]}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_02_tiny_eps_high_noise_warning_preserving_rows(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.2-02: Stability grid documents high-noise regime (>80% noise) without dropping points."""
    tables_dir = _outputs_root(repo_root) / "tables"
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    stab_path = _find_first(tables_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"]) or _find_first(
        diag_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"]
    )
    deliverable_guard(stab_path is not None, f"Pending M5 deliverable: DBSCAN stability grid in {tables_dir}")

    df = _read_table(stab_path, guard=deliverable_guard)
    npct_col = _col_lookup(list(df.columns), ("noise_pct", "pct_noise", "noise_fraction"))
    npts_col = _col_lookup(list(df.columns), ("n_points", "n_total", "total_points"))
    assert npct_col is not None
    if npts_col is not None:
        assert (df[npts_col] == RAW_UNIQUE_TRACKS).all(), "Noise rows must never be dropped in grid runs."

    high_noise = df[df[npct_col] > 80.0]
    if len(high_noise) > 0:
        warn_col = _col_lookup(list(df.columns), ("warning", "flag", "regime", "diag", "status"))
        assert warn_col is not None, "High-noise (>80%) regime must have a diagnostic warning/regime column."


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_03_oversized_eps_single_giant_cluster_guard(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.2-03: Oversized eps collapsing into 1 giant cluster is flagged and not chosen as primary."""
    tables_dir = _outputs_root(repo_root) / "tables"
    stab_path = _find_first(tables_dir, ["dbscan_stability*.csv", "dbscan_grid*.csv"])
    p1_db = _find_first(tables_dir, ["dbscan_p1*.parquet", "dbscan_p1*.csv"])
    deliverable_guard(stab_path is not None and p1_db is not None, "Pending M5 DBSCAN stability & P1 outputs.")

    p1_df = _read_table(p1_db, guard=deliverable_guard)
    primary_clusters = int(p1_df.loc[p1_df["dbscan_cluster_id"] >= 0, "dbscan_cluster_id"].nunique())
    assert primary_clusters >= 2, (
        f"Primary DBSCAN must not collapse into single giant cluster (n_clusters={primary_clusters})."
    )

    sdf = _read_table(stab_path, guard=deliverable_guard)
    ncl_col = _col_lookup(list(sdf.columns), ("n_clusters", "clusters"))
    one_cluster = sdf[sdf[ncl_col] == 1]
    if len(one_cluster) > 0:
        sil_col = _col_lookup(list(sdf.columns), ("silhouette",))
        if sil_col is not None:
            assert one_cluster[sil_col].isna().all(), "Silhouette must be NaN/undefined when n_clusters == 1."


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_04_reject_invalid_min_samples_or_non_positive_eps(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.2-04: Reject invalid DBSCAN parameters min_samples < 3 or eps_km <= 0."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(cfg_path.exists(), f"Pending M1 deliverable: {cfg_path}")

    ok_clust, clust_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.clustering")
    eps_flag = "--eps-km" if "--eps-km" in clust_help else ("--eps" if "--eps" in clust_help else None)
    out_flag = "--output-dir" if "--output-dir" in clust_help else ("--output" if "--output" in clust_help else None)
    if (
        ok_clust
        and eps_flag is not None
        and "--min-samples" in clust_help
        and "--input" in clust_help
        and out_flag is not None
    ):
        pd = _h().lazy_import("pandas", guard=deliverable_guard)
        in_pq = tmp_path / "valid_pts.parquet"
        pd.DataFrame(
            {
                "track_id": [f"t{i}" for i in range(10)],
                "x_km": [float(i * 5) for i in range(10)],
                "y_km": [float(i * 5) for i in range(10)],
            }
        ).to_parquet(in_pq, index=False)
        out_target = tmp_path / "out_dir" if out_flag == "--output-dir" else tmp_path / "out.csv"
        proc = _run_module(
            e2e_python,
            repo_root,
            "point_patterns.clustering",
            ["--input", str(in_pq), out_flag, str(out_target), eps_flag, "-5.0", "--min-samples", "2"],
            timeout=30,
        )
        assert proc.returncode != 0, "DBSCAN CLI must reject eps <= 0 and min_samples < 3."
        msg = f"{proc.stdout}\n{proc.stderr}".lower()
        assert "unrecognized arguments" not in msg and "arguments are required" not in msg, (
            f"CLI rejected due to missing/unknown args rather than eps/min_samples validation: {msg[:400]}"
        )
        assert any(
            k in msg for k in ("eps", "min_samples", "min-samples", "positive", "positiv", "invalid", "3")
        ), f"Expected DBSCAN parameter validation error message, got: {msg[:400]}"
    else:
        ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
        deliverable_guard(ok_pipe and "--config" in pipe_help, "No CLI available for DBSCAN parameter guard.")
        cfg = _load_yaml(cfg_path, guard=deliverable_guard)
        cfg.setdefault("dbscan", {})
        if isinstance(cfg["dbscan"], dict):
            cfg["dbscan"]["eps_km"] = -5.0
            cfg["dbscan"]["min_samples"] = 2
        tmp_cfg = tmp_path / "bad_dbscan.yaml"
        _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)
        proc = _run_module(e2e_python, repo_root, "point_patterns.pipeline", ["--config", str(tmp_cfg)], timeout=45)
        assert proc.returncode != 0, "Pipeline must reject eps_km <= 0 and min_samples < 3."
        msg = f"{proc.stdout}\n{proc.stderr}".lower()
        assert "unrecognized arguments" not in msg, f"Unexpected argparse failure: {msg[:400]}"
        assert any(
            k in msg for k in ("eps", "min_samples", "positive", "positiv", "invalid", "dbscan")
        ), f"Expected DBSCAN parameter validation error message, got: {msg[:400]}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_05_reject_primary_dbscan_on_p4_without_track_caveat(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.2-05: Primary DBSCAN reports P1/P2/P3 (11,531 systems), never unfiltered P4 as system count."""
    tables_dir = _outputs_root(repo_root) / "tables"
    db_files = _find_all(tables_dir, ["dbscan_*.csv", "dbscan_*.parquet"])
    deliverable_guard(len(db_files) >= 1, f"Pending M5 deliverable: DBSCAN outputs in {tables_dir}")

    for df_path in db_files:
        name = df_path.name.lower()
        if "p4" in name and "stability" not in name and "kdist" not in name:
            df = _read_table(df_path, guard=deliverable_guard)
            caveat_col = _col_lookup(list(df.columns), ("caveat", "scope", "note", "pattern_role"))
            assert caveat_col is not None, f"Any P4 DBSCAN artifact ({df_path}) must carry explicit occupation caveat."


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_2_06_schema_separation_guard_dbscan_cluster_id_ne_track_id(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.2-06: dbscan_cluster_id never overwrites track_id and n_clusters != 11,531."""
    tables_dir = _outputs_root(repo_root) / "tables"
    db_files = _find_all(tables_dir, ["dbscan_p[123]*.csv", "dbscan_p[123]*.parquet"])
    deliverable_guard(len(db_files) >= 3, f"Pending M5 deliverable: dbscan_p1/p2/p3 in {tables_dir}")

    for df_path in db_files:
        df = _read_table(df_path, guard=deliverable_guard)
        assert "track_id" in df.columns and "dbscan_cluster_id" in df.columns
        assert not df["track_id"].astype(str).equals(df["dbscan_cluster_id"].astype(str))
        n_cl = int(df.loc[df["dbscan_cluster_id"] >= 0, "dbscan_cluster_id"].nunique())
        assert n_cl < RAW_UNIQUE_TRACKS, "DBSCAN clusters must not be confused 1-to-1 with ATRACKCS tracks."


# ===========================================================================
# F5.3 — Temporal/Spatial Stratification & 9-Axis Sensitivity (Tier 1: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_01_documented_utc_to_local_time_conversion_and_lst_check(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-01: time_local == time_utc - 5h across all 108,484 rows + LST check <= 18 min."""
    p4_path = repo_root / "data" / "processed" / "p4_occupation.parquet"
    diag_dir = _outputs_root(repo_root) / "diagnostics"
    tz_diag = _find_first(diag_dir, ["*timezone*.json", "*timezone*.csv", "*lst*.json", "*temporal_audit*.json"])
    deliverable_guard(p4_path.exists(), f"Pending M2 deliverable: {p4_path}")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    df = pd.read_parquet(p4_path)
    assert "time_utc" in df.columns and "time_local" in df.columns
    utc = pd.to_datetime(df["time_utc"], utc=True)
    # Handle tz-naive or tz-aware UTC-5 local timestamps cleanly
    loc = pd.to_datetime(df["time_local"])
    if loc.dt.tz is not None:
        loc_wall = loc.dt.tz_localize(None)
    else:
        loc_wall = loc
    utc_wall = utc.dt.tz_localize(None)
    diff_hours = (utc_wall - loc_wall).dt.total_seconds() / 3600.0
    assert (diff_hours == 5.0).all(), "Every row must convert UTC -> Colombia UTC-5 exactly."

    deliverable_guard(tz_diag is not None, f"Pending M5 deliverable: timezone/LST diagnostic in {diag_dir}")
    txt = tz_diag.read_text(encoding="utf-8", errors="replace").lower()
    assert "utc-5" in txt or "bogota" in txt or "-5" in txt
    assert any(k in txt for k in ("lst", "solar", "77.65", "73.25")), (
        "Timezone diagnostic must explicitly document LST / solar time check across [-77.65, -73.25]."
    )
    lst_match = re.search(
        r"(?:max_lst|lst_diff|solar_offset|max_offset)[^0-9]{0,20}(\d+(?:\.\d+)?)",
        txt,
    )
    if lst_match:
        assert float(lst_match.group(1)) <= 18.0


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_02_exposure_normalization_table_reconciliation(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-02: exposure_summary.parquet verifies rate == count / (valid_timesteps * valid_area_km2)."""
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(exp_path.exists(), f"Pending M2/M5 deliverable: {exp_path}")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    df = pd.read_parquet(exp_path)
    assert len(df) >= 20
    t_col = _col_lookup(list(df.columns), ("valid_timesteps", "t_valid", "valid_hours"))
    a_col = _col_lookup(list(df.columns), ("valid_area_km2", "area_km2", "w_area_km2"))
    c_col = _col_lookup(list(df.columns), ("event_count", "n_points", "count", "n_events"))
    r_col = _col_lookup(list(df.columns), ("events_per_km2_per_valid_step", "rate", "intensity_norm"))
    assert all(c is not None for c in (t_col, a_col, c_col, r_col)), (
        f"Missing exposure normalization columns in {exp_path}: {list(df.columns)}"
    )

    pos = df[(df[t_col] > 0) & (df[a_col] > 0)]
    assert len(pos) > 0
    for _, row in pos.iterrows():
        expected = float(row[c_col]) / (float(row[t_col]) * float(row[a_col]))
        observed = float(row[r_col])
        assert math.isclose(observed, expected, rel_tol=1e-6, abs_tol=1e-12), (
            f"Exposure rate mismatch: {observed} vs {expected}"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_03_complete_temporal_strata_suite(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-03: Stratified temporal tables cover Annual (20y), Seasonal, Diurnal, and Day/Night."""
    tables_dir = _outputs_root(repo_root) / "tables"
    strat_files = _find_all(tables_dir, ["stratified_*.csv", "stratified_*.parquet", "*temporal_strata*.csv"])
    deliverable_guard(len(strat_files) >= 1, f"Pending M5 deliverable: stratified_*.csv in {tables_dir}")

    dfs = [_read_table(f, guard=deliverable_guard) for f in strat_files]
    combined_txt = "\n".join(df.to_string().lower() for df in dfs)
    combined_names = " ".join(f.name.lower() for f in strat_files)
    all_txt = f"{combined_names}\n{combined_txt}"

    # Annual 2001..2020
    for yr in ("2001", "2010", "2020"):
        assert yr in all_txt, f"Missing annual stratum {yr}"
    # Seasonal
    assert any(s in all_txt for s in ("djf", "mam", "jja", "son", "def", "trimestre"))
    # Diurnal + Day/Night
    assert any(k in all_txt for k in ("diurn", "hour", "hora", "00", "12", "18"))
    assert any(k in all_txt for k in ("day", "night", "dia", "día", "noche"))
    assert sum(len(df) for df in dfs) >= 26


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_04_spatial_stratification_alongside_full_w_primary(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-04: Spatial strata reported separately while primary results retain full_W scope."""
    tables_dir = _outputs_root(repo_root) / "tables"
    sp_path = _find_first(tables_dir, ["stratified_spatial*.csv", "stratified_spatial*.parquet", "*spatial_strata*.csv"])
    deliverable_guard(sp_path is not None, f"Pending M5 deliverable: spatial stratification table in {tables_dir}")

    df = _read_table(sp_path, guard=deliverable_guard)
    assert len(df) >= 2, "Spatial stratification must define >= 2 subregions inside W."
    scope_col = _col_lookup(list(df.columns), ("scope", "stratum", "region", "subregion"))
    assert scope_col is not None
    # Verify no primary file silently cropped full W
    p1_path = repo_root / "data" / "processed" / "p1_initiation.parquet"
    if p1_path.exists():
        pd = _h().lazy_import("pandas", guard=deliverable_guard)

        assert len(pd.read_parquet(p1_path)) == RAW_UNIQUE_TRACKS


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_05_complete_nine_axis_sensitivity_suite(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-05: sensitivity_matrix.csv covers all 9 mandatory R6 sensitivity axes."""
    tables_dir = _outputs_root(repo_root) / "tables"
    sens_path = _find_first(tables_dir, ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(sens_path is not None, f"Pending M5 deliverable: {tables_dir / 'sensitivity_matrix.csv'}")

    df = _read_table(sens_path, guard=deliverable_guard)
    axis_col = _col_lookup(list(df.columns), ("axis_name", "axis", "eje"))
    assert axis_col is not None, f"Missing axis_name column in {sens_path}"
    axis_values = [str(v).strip().lower() for v in df[axis_col].dropna().unique()]

    missing: list[str] = []
    for canonical, keywords in REQUIRED_SENSITIVITY_AXES:
        if not any(any(kw in ax for kw in keywords) for ax in axis_values):
            missing.append(canonical)
    assert not missing, f"Missing mandatory R6 sensitivity axes: {missing} (found: {axis_values})"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f5_3_06_sensitivity_delta_quantification_and_stability(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F5.3-06: Every sensitivity row reports delta_vs_baseline and stability flag with no unexplained NaNs."""
    tables_dir = _outputs_root(repo_root) / "tables"
    sens_path = _find_first(tables_dir, ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(sens_path is not None, f"Pending M5 deliverable: {tables_dir / 'sensitivity_matrix.csv'}")

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    df = _read_table(sens_path, guard=deliverable_guard)
    for cand in [
        ("axis_name", "axis", "eje"),
        ("variant_id", "variant", "variante"),
        ("n_points", "n", "count"),
        ("delta_vs_baseline", "delta"),
        ("stability", "robustness", "conclusion_stability", "estado"),
    ]:
        col = _col_lookup(list(df.columns), cand)
        assert col is not None, f"Missing sensitivity column {cand} in {sens_path}"

    delta_col = _col_lookup(list(df.columns), ("delta_vs_baseline", "delta"))
    stab_col = _col_lookup(list(df.columns), ("stability", "robustness", "conclusion_stability", "estado"))
    vals = df[delta_col].dropna().to_numpy(dtype=float)
    assert len(vals) == len(df) and np.all(np.isfinite(vals)), "delta_vs_baseline must have zero NaNs/Infs."

    stab_vals = {str(v).strip().lower() for v in df[stab_col].dropna()}
    assert all(
        any(k in sv for k in ("robust", "sensit", "estable", "sensible", "baseline", "invariante"))
        for sv in stab_vals
    ), f"Unexpected stability tags: {stab_vals}"


# ===========================================================================
# F5.3 — Temporal/Spatial Stratification Boundary & Negative Tests (Tier 2: 6)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_01_multi_timezone_wide_lon_or_missing_timezone_guard(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.3-01 (E9): Missing timezone config fails explicitly AND wide-longitude (>15 deg) triggers guard."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    deliverable_guard(cfg_path.exists() and pipeline_py.exists(), f"Pending M1/M5 deliverable: {pipeline_py}")

    ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
    deliverable_guard(ok_pipe and "--config" in pipe_help, "pipeline CLI does not expose --config.")

    cfg = _load_yaml(cfg_path, guard=deliverable_guard)
    _strip_timezone_keys(cfg)
    tmp_cfg = tmp_path / "missing_tz.yaml"
    _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)
    proc = _run_module(e2e_python, repo_root, "point_patterns.pipeline", ["--config", str(tmp_cfg)], timeout=45)
    assert proc.returncode != 0, "Missing timezone configuration must fail explicitly."
    msg = f"{proc.stdout}\n{proc.stderr}".lower()
    assert "unrecognized arguments" not in msg, f"Unexpected argparse failure: {msg[:400]}"
    assert any(k in msg for k in ("time", "tz", "zone", "zona", "utc", "offset", "local")), (
        f"Expected timezone configuration error message, got: {msg[:400]}"
    )

    # E9 wide-longitude (> 15 deg) multi-timezone check
    ok_strat, strat_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.stratification")
    if ok_strat and "--input" in strat_help:
        pd = _h().lazy_import("pandas", guard=deliverable_guard)
        wide_pq = tmp_path / "wide_lon.parquet"
        pd.DataFrame(
            {
                "track_id": [f"w{i}" for i in range(10)],
                "lon": [-85.0 + 2.2 * i for i in range(10)],
                "lat": [6.0] * 10,
                "x_km": [float(i * 200) for i in range(10)],
                "y_km": [500.0] * 10,
                "time_utc": [f"2010-06-15 0{i}:00:00" for i in range(10)],
            }
        ).to_parquet(wide_pq, index=False)
        args = ["--input", str(wide_pq)]
        if "--output-dir" in strat_help:
            args.extend(["--output-dir", str(tmp_path / "strat_out")])
        elif "--output" in strat_help:
            args.extend(["--output", str(tmp_path / "strat_out.csv")])
        wproc = _run_module(e2e_python, repo_root, "point_patterns.stratification", args, timeout=30)
        wmsg = f"{wproc.stdout}\n{wproc.stderr}".lower()
        out_blob = ""
        for p in tmp_path.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".json", ".csv", ".txt", ".log"}:
                out_blob += "\n" + p.read_text(encoding="utf-8", errors="replace").lower()
        combined_w = f"{wmsg}\n{out_blob}"
        if wproc.returncode != 0:
            assert any(k in wmsg for k in ("timezone", "zona", "lst", "lon", "15", "solar", "multi")), (
                f"Expected wide-longitude/multi-timezone error, got: {wmsg[:400]}"
            )
        else:
            assert any(k in combined_w for k in ("lst", "multi", "15", "warning", "advertencia", "zona")), (
                "Wide-longitude (>15 deg) input must warn or switch to LST when spanning > 1 timezone."
            )
    else:
        strat_py = repo_root / "src" / "point_patterns" / "stratification.py"
        deliverable_guard(strat_py.exists(), f"Pending M5 deliverable: {strat_py}")
        stxt = strat_py.read_text(encoding="utf-8", errors="replace").lower()
        assert ("15" in stxt and ("lst" in stxt or "solar" in stxt or "lon" in stxt)), (
            "stratification.py must implement longitudinal-span (>15 deg) / LST timezone guard (E9)."
        )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_02_unequal_observational_exposure_bias_detection(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.3-02: Stratified comparison includes valid_timesteps and separates raw counts from exposure rates."""
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(exp_path.exists(), f"Pending M2/M5 deliverable: {exp_path}")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    df = pd.read_parquet(exp_path)
    t_col = _col_lookup(list(df.columns), ("valid_timesteps", "t_valid", "valid_hours"))
    c_col = _col_lookup(list(df.columns), ("event_count", "n_points", "count", "n_events"))
    r_col = _col_lookup(list(df.columns), ("events_per_km2_per_valid_step", "rate", "intensity_norm"))
    assert all(c is not None for c in (t_col, c_col, r_col))
    # Verify valid_timesteps actually varies across strata (reflecting real 117 gaps >= 5 days)
    assert df[t_col].nunique() > 1, "Exposure summary must capture unequal valid_timesteps across strata."


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_03_empty_zero_exposure_temporal_stratum_handling(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.3-03: Zero-exposure strata record rate=NaN (never ZeroDivisionError or inf)."""
    exp_path = repo_root / "data" / "processed" / "exposure_summary.parquet"
    deliverable_guard(exp_path.exists(), f"Pending M2/M5 deliverable: {exp_path}")

    np = _h().lazy_import("numpy", guard=deliverable_guard)
    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    df = pd.read_parquet(exp_path)
    t_col = _col_lookup(list(df.columns), ("valid_timesteps", "t_valid", "valid_hours"))
    r_col = _col_lookup(list(df.columns), ("events_per_km2_per_valid_step", "rate", "intensity_norm"))
    assert not np.any(np.isinf(df[r_col].dropna().to_numpy(dtype=float))), "Exposure rate must never be inf."

    zero_exp = df[df[t_col] == 0]
    if len(zero_exp) > 0:
        assert zero_exp[r_col].isna().all(), "Zero valid_timesteps must produce NaN rate, not 0 or inf."


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_04_reject_arbitrary_temporal_or_geographic_truncation(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F5.3-04: Reject arbitrary temporal/bbox truncation configured as primary scope (Must NOT #3)."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    deliverable_guard(cfg_path.exists() and pipeline_py.exists(), f"Pending M1/M6 deliverable: {pipeline_py}")

    ok_pipe, pipe_help = _probe_cli_help(e2e_python, repo_root, "point_patterns.pipeline")
    deliverable_guard(ok_pipe and "--config" in pipe_help, "pipeline CLI does not expose --config.")

    cfg = _load_yaml(cfg_path, guard=deliverable_guard)
    cfg["primary_years"] = [2010, 2015]
    if isinstance(cfg.get("scope"), dict):
        cfg["scope"]["primary_years"] = [2010, 2015]
    tmp_cfg = tmp_path / "truncated_scope.yaml"
    _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)
    proc = _run_module(e2e_python, repo_root, "point_patterns.pipeline", ["--config", str(tmp_cfg)], timeout=45)
    assert proc.returncode != 0, "Arbitrary primary_years truncation must fail validation (Must NOT #3)."
    msg = f"{proc.stdout}\n{proc.stderr}".lower()
    assert "unrecognized arguments" not in msg, f"Unexpected argparse failure: {msg[:400]}"
    assert any(
        k in msg for k in ("year", "año", "truncat", "scope", "alcance", "primary", "primar", "temporal", "bbox", "2001", "2020")
    ), f"Expected scope-truncation validation error message, got: {msg[:400]}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_05_missing_sensitivity_axis_detection(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.3-05: Real sensitivity_matrix.csv must not omit any of the 9 mandatory R6 axes."""
    tables_dir = _outputs_root(repo_root) / "tables"
    sens_path = _find_first(tables_dir, ["sensitivity_matrix.csv", "sensitivity_matrix.parquet"])
    deliverable_guard(sens_path is not None, f"Pending M5 deliverable: {tables_dir / 'sensitivity_matrix.csv'}")

    df = _read_table(sens_path, guard=deliverable_guard)
    axis_col = _col_lookup(list(df.columns), ("axis_name", "axis", "eje"))
    assert axis_col is not None
    axes = [str(v).strip().lower() for v in df[axis_col].dropna().unique()]
    assert len(axes) >= 9, f"Expected >= 9 sensitivity axes in {sens_path}, found {len(axes)}: {axes}"

    for canonical, keywords in REQUIRED_SENSITIVITY_AXES:
        assert any(any(kw in ax for kw in keywords) for ax in axes), (
            f"Sensitivity matrix is missing mandatory axis '{canonical}'."
        )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f5_3_06_single_step_track_exclusion_in_velocity_check(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F5.3-06: Single-step/zero-disp tracks remain in P1-P3 occurrence but are flagged in propagation checks."""
    p1_path = repo_root / "data" / "processed" / "p1_initiation.parquet"
    p4_path = repo_root / "data" / "processed" / "p4_occupation.parquet"
    deliverable_guard(p1_path.exists() and p4_path.exists(), f"Pending M2 deliverable: {p1_path} and {p4_path}")

    pd = _h().lazy_import("pandas", guard=deliverable_guard)
    p1 = pd.read_parquet(p1_path)
    p4 = pd.read_parquet(p4_path)
    assert len(p1) == RAW_UNIQUE_TRACKS, "Single-step tracks must remain counted in P1 occurrence."
    flag_col = _col_lookup(list(p4.columns), ("single_step_flag", "qc_zero_disp", "qc_kinematic_nan"))
    assert flag_col is not None, "P4 must preserve single-step / zero-displacement / kinematic QC flags."
