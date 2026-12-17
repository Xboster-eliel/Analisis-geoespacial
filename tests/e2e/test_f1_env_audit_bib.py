"""Opaque-box E2E tests for Feature Group F1 (F1.1–F1.3, Tiers 1 & 2, 30 tests).

Top-level imports are strictly stdlib + pytest for zero-crash collection.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

import pytest


def _h() -> Any:
    import _e2e_helpers

    return _e2e_helpers


def _find_audit_doc(repo_root: Path) -> Path | None:
    h = _h()
    candidates = [
        repo_root / "docs" / "notebook_audit.md",
        repo_root / "docs" / "professor_notebooks_audit.md",
        repo_root / "docs" / "auditoria_cuadernos.md",
        repo_root / "references" / "notebook_audit.md",
        repo_root / "references" / "professor_notebooks_audit.md",
        repo_root / "references" / "auditoria_cuadernos.md",
    ]
    found = h.find_first_existing(candidates)
    if found is not None:
        return found
    for folder in (repo_root / "docs", repo_root / "references"):
        matches = h.glob_existing(folder, ["*audit*.md", "*notebook*.md", "*cuaderno*.md"])
        if matches:
            return matches[0]
    return None


def _iter_strings(obj: Any) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            out.extend(_iter_strings(v))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out.extend(_iter_strings(v))
    return out


# ===========================================================================
# Tier 1: Isolated Happy-Path Tests (F1.1–F1.3: 15 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_1_01_pyproject_toml_contract(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.1-01: pyproject.toml defines project metadata, pinned deps, and pytest config."""
    h = _h()
    pyproject = repo_root / "pyproject.toml"
    deliverable_guard(pyproject.is_file(), "pyproject.toml")

    data = h.load_toml(pyproject)
    proj = data.get("project", {})
    assert proj.get("name"), "[project].name must be non-empty"

    req_py = str(proj.get("requires-python", ""))
    assert req_py, "[project].requires-python must be defined"
    m = re.search(r"3\.(\d+)", req_py)
    assert m and int(m.group(1)) >= 10, f"requires-python must be >= 3.10, got {req_py!r}"

    deps: list[str] = list(proj.get("dependencies", []))
    for opt_list in proj.get("optional-dependencies", {}).values():
        deps.extend(opt_list)
    dep_blob = "\n".join(deps).lower()
    for pkg in ("pointpats", "scikit-learn", "geopandas", "shapely", "pyproj", "scipy", "pyarrow"):
        assert pkg in dep_blob, f"Missing required dependency {pkg!r} in pyproject.toml"

    pytest_opts = data.get("tool", {}).get("pytest", {}).get("ini_options")
    assert isinstance(pytest_opts, dict), "[tool.pytest.ini_options] must be present"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_1_02_environment_yml_contract(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.1-02: environment.yml includes conda-forge, Python, R/spatstat/GET, and Jupyter Book 2."""
    h = _h()
    env_yml = repo_root / "environment.yml"
    deliverable_guard(env_yml.is_file(), "environment.yml")

    data = h.load_yaml(env_yml, guard=deliverable_guard)
    assert isinstance(data, dict), "environment.yml must parse as a mapping"
    channels = [str(c).lower() for c in data.get("channels", [])]
    assert "conda-forge" in channels, "environment.yml channels must include conda-forge"

    deps_raw = data.get("dependencies", [])
    flat_deps: list[str] = []
    for item in deps_raw:
        if isinstance(item, str):
            flat_deps.append(item.lower())
        elif isinstance(item, dict) and "pip" in item:
            flat_deps.extend(str(p).lower() for p in item["pip"])
    dep_blob = "\n".join(flat_deps)
    assert "python" in dep_blob, "environment.yml must specify python"
    assert "r-base" in dep_blob, "environment.yml must include r-base"
    assert "r-spatstat" in dep_blob, "environment.yml must include r-spatstat"

    raw_text = env_yml.read_text(encoding="utf-8")
    has_conda_r_get = bool(re.search(r"(?:^|\n)\s*r-get\b", dep_blob))
    has_cran_get_setup = bool(
        re.search(r"\bGET\b", raw_text)
        and re.search(r"\bCRAN\b", raw_text, re.IGNORECASE)
        and re.search(r"(?:install\.packages|Rscript)", raw_text, re.IGNORECASE)
    )
    assert has_conda_r_get or has_cran_get_setup, (
        "environment.yml must include r-get in dependencies or document reproducible CRAN GET setup"
    )
    assert ("jupyter-book" in dep_blob) or ("mystmd" in dep_blob), (
        "environment.yml must include jupyter-book or mystmd"
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_1_03_analysis_yaml_contract(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.1-03: config/analysis.yaml has required keys, mc_sims >= 999, and relative paths."""
    h = _h()
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(cfg_path.is_file(), "config/analysis.yaml")

    cfg = h.load_yaml(cfg_path, guard=deliverable_guard)
    assert isinstance(cfg, dict), "config/analysis.yaml must parse as a mapping"

    required_keys = (
        "paths",
        "crs",
        "qc",
        "window",
        "patterns",
        "mc_sims",
        "seeds",
        "r_grid_km",
        "kde_bandwidths_km",
        "dbscan_grid",
    )
    missing = [k for k in required_keys if k not in cfg]
    assert not missing, f"Missing required keys in config/analysis.yaml: {missing}"
    assert int(cfg["mc_sims"]) >= 999, f"mc_sims must be >= 999, got {cfg['mc_sims']}"

    forbidden = re.compile(r"(?:[A-Za-z]:[/\\]|^/Users/|^/home/|/content/drive)", re.IGNORECASE)
    for s in _iter_strings(cfg.get("paths", {})):
        assert not forbidden.search(s), f"Non-relative path in config/analysis.yaml: {s!r}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_1_04_canonical_part1_layout_no_part2_3(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.1-04: Canonical Part 1 layout exists and no Part 2/3 output directories exist."""
    outputs_dir = repo_root / "outputs"
    deliverable_guard(outputs_dir.is_dir(), "outputs/ directory")

    required_dirs = [
        repo_root / "src" / "point_patterns",
        repo_root / "r_scripts",
        repo_root / "tests",
        repo_root / "references",
        repo_root / "docs",
        repo_root / "outputs" / "part_01" / "figures",
        repo_root / "outputs" / "part_01" / "tables",
        repo_root / "outputs" / "part_01" / "geospatial",
        repo_root / "outputs" / "part_01" / "diagnostics",
        repo_root / "outputs" / "part_01" / "reports",
    ]
    missing = [str(d.relative_to(repo_root)) for d in required_dirs if not d.is_dir()]
    assert not missing, f"Missing canonical Part 1 directories: {missing}"

    assert not (outputs_dir / "part_02").exists(), "Part 2 outputs must not exist (N1)"
    assert not (outputs_dir / "part_03").exists(), "Part 3 outputs must not exist (N1)"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_1_05_config_loader_relative_paths_and_deterministic_rng(
    repo_root: Path,
    e2e_python: str,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F1.1-05: point_patterns.config resolves relative paths and deterministic RNG draws."""
    h = _h()
    cfg_file = repo_root / "config" / "analysis.yaml"
    deliverable_guard(cfg_file.is_file(), "config/analysis.yaml")
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.config", repo_root),
        "point_patterns.config module",
    )

    script = "\n".join(
        [
            "import json",
            "from pathlib import Path",
            "from point_patterns.config import load_config",
            "cfg = load_config('config/analysis.yaml')",
            "seeds_obj = getattr(cfg, 'seeds', None)",
            "if isinstance(seeds_obj, dict) and isinstance(seeds_obj.get('streams'), dict) and seeds_obj['streams']:",
            "    streams = list(seeds_obj['streams'].keys())",
            "elif isinstance(seeds_obj, dict) and any(k != 'master_seed' for k in seeds_obj):",
            "    streams = [k for k in seeds_obj.keys() if k != 'master_seed']",
            "elif isinstance(getattr(cfg, 'seed_streams', None), dict) and cfg.seed_streams:",
            "    streams = list(cfg.seed_streams.keys())",
            "else:",
            "    raise AssertionError(f'No configured RNG streams found on cfg: {seeds_obj!r}')",
            "stream_name = streams[0]",
            "draws = [float(x) for x in cfg.get_rng(stream_name).random(5)]",
            "other_draws = [float(x) for x in cfg.get_rng(streams[1]).random(5)] if len(streams) >= 2 else None",
            "paths = {",
            "    k: str(Path(v).resolve())",
            "    for k, v in vars(cfg).items()",
            "    if isinstance(v, (Path, str)) and ('dir' in k or 'parquet' in k or 'path' in k or 'root' in k)",
            "}",
            "print(json.dumps({'stream_name': stream_name, 'streams': streams, 'draws': draws, 'other_draws': other_draws, 'paths': paths}))",
        ]
    )
    r1 = h.run_python(e2e_python, ["-c", script], cwd=repo_root)
    r2 = h.run_python(e2e_python, ["-c", script], cwd=repo_root)
    assert r1.returncode == 0, f"Run 1 failed: {r1.stderr}"
    assert r2.returncode == 0, f"Run 2 failed: {r2.stderr}"

    import json

    d1 = json.loads(r1.stdout.strip().splitlines()[-1])
    d2 = json.loads(r2.stdout.strip().splitlines()[-1])
    stream_name = d1["stream_name"]
    assert d1["draws"] == d2["draws"], f"get_rng({stream_name!r}) must be deterministic across runs"
    assert len(d1["draws"]) == 5
    if d1["other_draws"] is not None:
        assert d1["draws"] != d1["other_draws"], (
            f"Distinct configured streams {d1['streams'][:2]} must yield distinct RNG draws"
        )
    root_resolved = repo_root.resolve()
    for name, p_str in d1["paths"].items():
        assert Path(p_str).resolve().is_relative_to(root_resolved), (
            f"Resolved path {name}={p_str!r} escapes repo_root {root_resolved}"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_2_01_notebook_audit_references_both_sources(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.2-01: Professor notebook audit doc explicitly references sources A and B."""
    audit_path = _find_audit_doc(repo_root)
    deliverable_guard(audit_path is not None, "notebook audit document in docs/ or references/")
    assert audit_path is not None
    text = audit_path.read_text(encoding="utf-8")
    assert "10_PointPatternAnalysis.ipynb" in text, "Audit doc must cite 10_PointPatternAnalysis.ipynb"
    assert "03_PointPattern.ipynb" in text, "Audit doc must cite 03_PointPattern.ipynb"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_2_02_matrix_marks_professor_original_methods_true(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.2-02: Methods present in Aristizabal notebooks have prof_original_flag truthy."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    _, rows = h.load_csv_rows(matrix_path)
    prof_tokens = (
        "hexbin",
        "kdeplot",
        "mean_center",
        "euclidean_median",
        "std_distance",
        "ellipse",
        "qstatistic",
        "g_test",
        "f_test",
        "dbscan",
    )
    matched = []
    prof_token_pats = tuple(re.compile(rf"\b{re.escape(tok)}\b") for tok in prof_tokens)
    excluded_pats = (
        re.compile(r"inhom"),
        re.compile(r"nadaraya"),
        re.compile(r"diggle"),
        re.compile(r"partial"),
        re.compile(r"parcial"),
        re.compile(r"trajectory"),
        re.compile(r"(?<!\bun)(?<!\bnon-)(?<!\bnon\s)\bweighted"),
        re.compile(r"(?<!\bno\s)\bponderad"),
    )
    for row in rows:
        blob = f"{row.get('method_name', '')} {row.get('library_fn', '')}".lower()
        if any(pat.search(blob) for pat in prof_token_pats) and not any(
            pat.search(blob) for pat in excluded_pats
        ):
            matched.append(row)
    assert len(matched) >= 5, "Expected at least 5 professor-original method rows in matrix"
    for row in matched:
        assert h.truthy_flag(row.get("prof_original_flag")), (
            f"Professor method {row.get('method_id')}/{row.get('method_name')} "
            f"must have prof_original_flag=True, got {row.get('prof_original_flag')!r}"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_2_03_matrix_marks_atrackcs_extensions_false(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.2-03: ATRACKCS Part 1 extensions absent from notebooks have prof_original_flag falsy."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    _, rows = h.load_csv_rows(matrix_path)
    ext_tokens = (
        "kest",
        "lest",
        "jest",
        "pcf",
        "kinhom",
        "linhom",
        "pcfinhom",
        "markcorr",
        "markvario",
        "kmark",
        "kcross",
        "mad.test",
        "dclf.test",
        "nadaraya",
    )
    matched = []
    for row in rows:
        blob = f"{row.get('method_name', '')} {row.get('library_fn', '')}".lower()
        if any(tok in blob for tok in ext_tokens):
            matched.append(row)
    assert len(matched) >= 5, "Expected at least 5 ATRACKCS Part 1 extension rows in matrix"
    for row in matched:
        assert h.falsy_flag(row.get("prof_original_flag")), (
            f"Extension {row.get('method_id')}/{row.get('method_name')} "
            f"must have prof_original_flag=False, got {row.get('prof_original_flag')!r}"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_2_04_audit_doc_documents_notebook_defects(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.2-04: Audit doc documents avoidance/correction of key original notebook defects."""
    audit_path = _find_audit_doc(repo_root)
    deliverable_guard(audit_path is not None, "notebook audit document")
    assert audit_path is not None

    text = audit_path.read_text(encoding="utf-8")
    defect_groups = {
        "EPSG:3857": r"3857",
        "QStatistic": r"QStatistic",
        "edge_correction": r"edge_correction",
        "poisson": r"poisson",
        "area_sqm": r"area_sqm",
        "min_rect_height": r"min_rect_height",
        "Stamen": r"Stamen",
        "descartes_or_cv2": r"(?:descartes|OpenCV|cv2)",
    }
    found = [name for name, pat in defect_groups.items() if re.search(pat, text, re.IGNORECASE)]
    assert len(found) >= 6, (
        f"Audit doc must document at least 6 key notebook defects; found only {found}"
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_2_05_no_deprecated_libraries_or_epsg3857_in_src_or_book(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.2-05: src/point_patterns/*.py and book/ avoid descartes, cv2, Stamen.Toner, EPSG:3857."""
    h = _h()
    src_dir = repo_root / "src" / "point_patterns"
    book_dir = repo_root / "book"
    deliverable_guard(
        src_dir.is_dir() or book_dir.is_dir(),
        "src/point_patterns/ or book/ directory",
    )

    bad_patterns = (
        re.compile(r"^\s*(?:import|from)\s+descartes\b", re.MULTILINE),
        re.compile(r"^\s*(?:import|from)\s+cv2\b", re.MULTILINE),
        re.compile(r"Stamen\.Toner"),
        re.compile(r"(?:to_crs|epsg\s*=|CRS\.from_epsg)\s*\(\s*['\"]?(?:EPSG:)?3857['\"]?", re.IGNORECASE),
    )
    for py_file in h.glob_existing(src_dir, ["*.py"]):
        txt = py_file.read_text(encoding="utf-8")
        for pat in bad_patterns:
            assert not pat.search(txt), f"Forbidden pattern {pat.pattern!r} in {py_file}"

    for md_file in h.glob_existing(book_dir, ["*.md"]):
        txt = md_file.read_text(encoding="utf-8")
        for pat in bad_patterns[:3]:
            assert not pat.search(txt), f"Forbidden pattern {pat.pattern!r} in {md_file}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_3_01_matriz_metodologica_schema_and_frentes(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.3-01: references/matriz_metodologica.csv has required schema and >= 15 rows across Frentes."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    fieldnames, rows = h.load_csv_rows(matrix_path)
    required_cols = (
        "method_id",
        "frente",
        "method_name",
        "source_primary",
        "source_type",
        "prof_original_flag",
        "math_basis",
        "atrackcs_adaptation",
        "implementation_lang",
        "library_fn",
    )
    missing = [c for c in required_cols if c not in fieldnames]
    assert not missing, f"Missing columns in matriz_metodologica.csv: {missing}"
    assert len(rows) >= 15, f"Expected >= 15 rows in matriz_metodologica.csv, got {len(rows)}"

    frentes_blob = " ".join(r.get("frente", "") for r in rows).upper()
    for letra in ("A", "B", "C", "D"):
        assert letra in frentes_blob, f"Frente {letra} missing from matriz_metodologica.csv"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_3_02_references_bib_valid_and_unique_keys(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.3-02: references.bib has balanced braces, >= 8 entries, and unique citation keys."""
    h = _h()
    bib_path = repo_root / "references.bib"
    deliverable_guard(bib_path.is_file(), "references.bib")

    text = bib_path.read_text(encoding="utf-8")
    balanced, depth = h.check_bibtex_braces(text)
    assert balanced, f"Unbalanced braces in references.bib (final depth={depth})"

    entries = h.parse_bibtex_entries(bib_path)
    assert len(entries) >= 8, f"Expected >= 8 BibTeX entries, got {len(entries)}"
    keys = [e["key"] for e in entries]
    assert len(keys) == len(set(keys)), f"Duplicate BibTeX keys found: {keys}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_3_03_references_bib_mandatory_dois_and_urls(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.3-03: references.bib contains all 8 mandatory DOIs/URLs."""
    h = _h()
    bib_path = repo_root / "references.bib"
    deliverable_guard(bib_path.is_file(), "references.bib")

    text = bib_path.read_text(encoding="utf-8")
    for label, pat in h.MANDATORY_SOURCE_PATTERNS:
        assert re.search(pat, text, re.IGNORECASE), (
            f"Mandatory source {label!r} (pattern {pat!r}) missing in references.bib"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_3_04_bibliografia_md_apa7_format(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.3-04: references/bibliografia.md is non-empty APA 7 covering mandatory sources."""
    bib_md = repo_root / "references" / "bibliografia.md"
    deliverable_guard(bib_md.is_file(), "references/bibliografia.md")

    text = bib_md.read_text(encoding="utf-8").strip()
    assert len(text) > 200, "references/bibliografia.md appears unexpectedly empty"
    assert re.search(r"\(\d{4}[a-z]?\)", text), "APA 7 year format '(YYYY)' missing"
    assert re.search(r"https?://", text), "APA 7 URL/DOI links missing"
    for surname in ("Robledo", "Feng", "Houze", "Wasserstein", "Baddeley", "Aristiz"):
        assert re.search(surname, text, re.IGNORECASE), (
            f"Mandatory author {surname!r} missing in references/bibliografia.md"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f1_3_05_matrix_sources_match_bib_and_bibliografia(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F1.3-05: Every source cited in matriz_metodologica.csv resolves in references.bib & bibliografia.md."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    bib_path = repo_root / "references.bib"
    bib_md = repo_root / "references" / "bibliografia.md"
    deliverable_guard(
        matrix_path.is_file() and bib_path.is_file() and bib_md.is_file(),
        "matriz_metodologica.csv, references.bib, and bibliografia.md",
    )

    _, rows = h.load_csv_rows(matrix_path)
    entries = h.parse_bibtex_entries(bib_path)
    bib_keys = {e["key"].lower() for e in entries}
    bib_text = bib_path.read_text(encoding="utf-8").lower()
    md_text = bib_md.read_text(encoding="utf-8").lower()

    for row in rows:
        src = (row.get("source_primary") or "").strip()
        assert src, f"Empty source_primary in row {row.get('method_id')}"
        # Match either exact bib_key or primary surname/token
        token = re.split(r"[\s,;(/]+", src)[0].lower()
        in_bib = (src.lower() in bib_keys) or (token in bib_text)
        in_md = token in md_text
        assert in_bib and in_md, (
            f"Source {src!r} (token={token!r}) in row {row.get('method_id')} "
            f"not matched in references.bib ({in_bib}) and bibliografia.md ({in_md})"
        )


# ===========================================================================
# Tier 2: Boundary, Corner & Negative Tests (F1.1–F1.3: 15 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_1_01_config_missing_file_fails_nonzero(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F1.1-01: Missing config YAML raises FileNotFoundError / non-zero exit."""
    h = _h()
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.config", repo_root),
        "point_patterns.config module",
    )
    missing_cfg = tmp_path / "missing.yaml"
    proc = h.run_python(
        e2e_python,
        ["-c", f"from point_patterns.config import load_config; load_config({str(missing_cfg)!r})"],
        cwd=repo_root,
    )
    assert proc.returncode != 0, "load_config on missing file must fail non-zero"
    assert "FileNotFoundError" in proc.stderr or "missing" in proc.stderr.lower()


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_1_02_config_malformed_or_missing_keys_rejected(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F1.1-02: Malformed YAML or YAML missing crs/paths is rejected cleanly."""
    h = _h()
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.config", repo_root),
        "point_patterns.config module",
    )
    bad_yaml = tmp_path / "malformed.yaml"
    bad_yaml.write_text("paths: [\n  unclosed", encoding="utf-8")
    proc1 = h.run_python(
        e2e_python,
        ["-c", f"from point_patterns.config import load_config; load_config({str(bad_yaml)!r})"],
        cwd=repo_root,
    )
    assert proc1.returncode != 0, "Malformed YAML must fail non-zero"

    incomplete_yaml = tmp_path / "incomplete.yaml"
    incomplete_yaml.write_text("mc_sims: 999\n", encoding="utf-8")
    proc2 = h.run_python(
        e2e_python,
        ["-c", f"from point_patterns.config import load_config; load_config({str(incomplete_yaml)!r})"],
        cwd=repo_root,
    )
    assert proc2.returncode != 0, "YAML missing required keys (crs/paths) must fail non-zero"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_1_03_config_mc_sims_below_999_rejected(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F1.1-03: Config validator rejects mc_sims < 999."""
    h = _h()
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(cfg_path.is_file(), "config/analysis.yaml")
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.config", repo_root),
        "point_patterns.config module",
    )

    yaml = h.lazy_import("yaml", guard=deliverable_guard)
    cfg = h.load_yaml(cfg_path, guard=deliverable_guard)
    cfg["mc_sims"] = 99
    bad_cfg = tmp_path / "low_mc.yaml"
    bad_cfg.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    proc = h.run_python(
        e2e_python,
        ["-c", f"from point_patterns.config import load_config; load_config({str(bad_cfg)!r})"],
        cwd=repo_root,
    )
    assert proc.returncode != 0, "mc_sims=99 (< 999) must be rejected by config validator"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_1_04_no_hardcoded_machine_paths_anywhere(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.1-04: Zero hardcoded machine paths across src/, r_scripts/, config/, and book/."""
    h = _h()
    targets = [
        repo_root / "src",
        repo_root / "r_scripts",
        repo_root / "config",
        repo_root / "book",
    ]
    existing = [d for d in targets if d.is_dir()]
    deliverable_guard(bool(existing), "src/, r_scripts/, config/, or book/ directories")

    forbidden = re.compile(
        r"(?:C:\\Users\\|C:/Users/|G:/My Drive|/content/drive|/home/[A-Za-z0-9_.-]+/)",
        re.IGNORECASE,
    )
    for folder in existing:
        for fpath in h.glob_existing(folder, ["**/*.py", "**/*.R", "**/*.yaml", "**/*.yml", "**/*.md", "**/*.ipynb"]):
            txt = fpath.read_text(encoding="utf-8", errors="ignore")
            assert not forbidden.search(txt), f"Hardcoded machine path found in {fpath}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_1_05_config_invalid_r_grid_or_kde_bandwidth_rejected(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F1.1-05: Non-positive KDE bandwidths or invalid r_grid_km rejected by load_config."""
    h = _h()
    cfg_path = repo_root / "config" / "analysis.yaml"
    deliverable_guard(cfg_path.is_file(), "config/analysis.yaml")
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.config", repo_root),
        "point_patterns.config module",
    )

    yaml = h.lazy_import("yaml", guard=deliverable_guard)
    cfg = h.load_yaml(cfg_path, guard=deliverable_guard)
    cfg["kde_bandwidths_km"] = [0, -5]
    bad_cfg = tmp_path / "bad_bw.yaml"
    bad_cfg.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    proc = h.run_python(
        e2e_python,
        ["-c", f"from point_patterns.config import load_config; load_config({str(bad_cfg)!r})"],
        cwd=repo_root,
    )
    assert proc.returncode != 0, "Non-positive kde_bandwidths_km=[0, -5] must fail validation"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_2_01_matrix_blocks_false_attribution_to_professor(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.2-01: Zero extension methods (Kinhom/markcorr/GET/etc.) carry prof_original_flag=True."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    _, rows = h.load_csv_rows(matrix_path)
    pat = re.compile(
        r"(?:Kinhom|Linhom|pcfinhom|markcorr|markvario|Kmark|Kcross|mad\.test|dclf\.test|\bGET\b)",
        re.IGNORECASE,
    )
    for row in rows:
        blob = f"{row.get('method_name', '')} {row.get('library_fn', '')}"
        if pat.search(blob):
            assert not h.truthy_flag(row.get("prof_original_flag")), (
                f"False attribution to Aristizabal on extension row {row.get('method_id')}: {blob!r}"
            )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_2_02_no_remote_tutorial_urls_in_src(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.2-02: Zero remote tutorial URLs (geographicdata.science, darribas, etc.) in src/."""
    h = _h()
    src_dir = repo_root / "src" / "point_patterns"
    deliverable_guard(src_dir.is_dir(), "src/point_patterns/")

    bad_urls = re.compile(
        r"(?:geographicdata\.science|darribas\.org|gdsbook|carto\.com)",
        re.IGNORECASE,
    )
    for py_file in h.glob_existing(src_dir, ["*.py"]):
        txt = py_file.read_text(encoding="utf-8")
        assert not bad_urls.search(txt), f"Remote tutorial URL found in {py_file}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_2_03_no_unseeded_stochastic_calls_in_src(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.2-03: Zero unseeded stochastic RNG calls in src/point_patterns/."""
    h = _h()
    src_dir = repo_root / "src" / "point_patterns"
    deliverable_guard(src_dir.is_dir(), "src/point_patterns/")

    unseeded_pats = (
        re.compile(r"pointpats\.random\.poisson"),
        re.compile(r"np\.random\.default_rng\(\s*\)"),
        re.compile(r"random\.Random\(\s*\)"),
    )
    for py_file in h.glob_existing(src_dir, ["*.py"]):
        txt = py_file.read_text(encoding="utf-8")
        for pat in unseeded_pats:
            assert not pat.search(txt), f"Unseeded stochastic call {pat.pattern!r} in {py_file}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_2_04_analysis_crs_never_web_mercator_or_wgs84(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.2-04: Neither EPSG:3857 nor EPSG:4326 is configured as metric analysis CRS."""
    h = _h()
    cfg_path = repo_root / "config" / "analysis.yaml"
    w_gpkg = repo_root / "data" / "processed" / "window_w.gpkg"
    deliverable_guard(
        cfg_path.is_file() or w_gpkg.is_file(),
        "config/analysis.yaml or data/processed/window_w.gpkg",
    )

    if cfg_path.is_file():
        cfg = h.load_yaml(cfg_path, guard=deliverable_guard)
        crs_blob = str(cfg.get("crs", ""))
        assert "3857" not in crs_blob, f"EPSG:3857 forbidden as analysis CRS: {crs_blob!r}"
        # Check metric_epsg specifically is not 4326
        crs_dict = cfg.get("crs", {})
        if isinstance(crs_dict, dict):
            for k, v in crs_dict.items():
                if "metric" in k.lower() or "projected" in k.lower() or k.lower() == "epsg":
                    assert str(v).replace("EPSG:", "") not in ("3857", "4326"), (
                        f"Non-metric CRS {v!r} in config crs.{k}"
                    )

    if w_gpkg.is_file():
        gdf = h.read_gpkg_gdf(w_gpkg, guard=deliverable_guard)
        assert gdf.crs is not None and gdf.crs.is_projected, "window_w.gpkg must be projected"
        assert gdf.crs.to_epsg() not in (3857, 4326)


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_2_05_all_mandatory_sources_present_in_matrix(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.2-05: All 6 mandatory papers plus pointpats and spatstat appear in matriz_metodologica.csv."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    blob = matrix_path.read_text(encoding="utf-8").lower()
    for token in ("aristiz", "robledo", "feng", "houze", "baddeley", "wasserstein", "pointpats", "spatstat"):
        assert token in blob, f"Mandatory source/tool {token!r} missing from matriz_metodologica.csv"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_3_01_matrix_no_empty_required_cells(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.3-01: Zero rows in matriz_metodologica.csv have empty critical metadata cells."""
    h = _h()
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(matrix_path.is_file(), "references/matriz_metodologica.csv")

    _, rows = h.load_csv_rows(matrix_path)
    required_non_empty = (
        "method_id",
        "method_name",
        "source_primary",
        "prof_original_flag",
        "math_basis",
        "atrackcs_adaptation",
    )
    for row in rows:
        for col in required_non_empty:
            val = (row.get(col) or "").strip()
            assert val and val.lower() != "nan", (
                f"Empty/NaN {col!r} in row {row.get('method_id')}: {row}"
            )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_3_02_references_bib_no_placeholders_and_all_have_doi_or_url(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.3-02: Every BibTeX entry has a doi or url and zero placeholder tokens."""
    h = _h()
    bib_path = repo_root / "references.bib"
    deliverable_guard(bib_path.is_file(), "references.bib")

    text = bib_path.read_text(encoding="utf-8")
    for placeholder in ("10.xxxx", "TODO", "TBD", "example.com"):
        assert placeholder.lower() not in text.lower(), (
            f"Placeholder {placeholder!r} found in references.bib"
        )

    entries = h.parse_bibtex_entries(bib_path)
    for entry in entries:
        fields = entry["fields"]
        has_link = bool(fields.get("doi") or fields.get("url"))
        assert has_link, f"BibTeX entry {entry['key']!r} lacks both 'doi' and 'url'"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_3_03_no_known_notebook_citation_typos(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.3-03: Zero known notebook citation typos (Ripley 1991, Sullivanb) in bibliography."""
    bib_path = repo_root / "references.bib"
    bib_md = repo_root / "references" / "bibliografia.md"
    deliverable_guard(
        bib_path.is_file() or bib_md.is_file(),
        "references.bib or references/bibliografia.md",
    )

    ripley_typo_pat = re.compile(r"Ripley\s*\(?\s*1991", re.IGNORECASE)
    typo_pats = (
        ripley_typo_pat,
        re.compile(r"Sullivanb", re.IGNORECASE),
        re.compile(r"Silvestan", re.IGNORECASE),
        re.compile(r"Rypple", re.IGNORECASE),
    )
    editorial_errata_pat = re.compile(
        r"(?:nota editorial|errata|corrig|en lugar de)", re.IGNORECASE
    )

    if bib_path.is_file():
        bib_txt = bib_path.read_text(encoding="utf-8")
        for pat in typo_pats:
            assert not pat.search(bib_txt), f"Known notebook typo {pat.pattern!r} in {bib_path}"

    if bib_md.is_file():
        md_txt = bib_md.read_text(encoding="utf-8")
        for lineno, line in enumerate(md_txt.splitlines(), start=1):
            is_editorial_ripley_note = (
                not line.lstrip().startswith(("-", "*"))
                and bool(editorial_errata_pat.search(line))
                and "ripley1988" in line.lower()
            )
            for pat in typo_pats:
                if pat is ripley_typo_pat and is_editorial_ripley_note:
                    continue
                assert not pat.search(line), (
                    f"Known notebook typo {pat.pattern!r} in {bib_md}:{lineno}"
                )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_3_04_references_bib_syntax_clean(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.3-04: references.bib has balanced braces and no stray unescaped % or & outside URLs."""
    h = _h()
    bib_path = repo_root / "references.bib"
    deliverable_guard(bib_path.is_file(), "references.bib")

    text = bib_path.read_text(encoding="utf-8")
    balanced, depth = h.check_bibtex_braces(text)
    assert balanced, f"Unbalanced braces in references.bib (depth={depth})"

    for entry in h.parse_bibtex_entries(bib_path):
        for fname, fval in entry["fields"].items():
            if fname in ("url", "doi", "howpublished"):
                continue
            assert not re.search(r"(?<!\\)[%&]", fval), (
                f"Unescaped % or & in {entry['key']}.{fname}: {fval!r}"
            )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f1_3_05_pyproject_deps_traceable_to_matrix(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F1.3-05: Declared statistical dependencies in pyproject.toml are documented in matrix."""
    h = _h()
    pyproject = repo_root / "pyproject.toml"
    matrix_path = repo_root / "references" / "matriz_metodologica.csv"
    deliverable_guard(
        pyproject.is_file() and matrix_path.is_file(),
        "pyproject.toml and references/matriz_metodologica.csv",
    )

    data = h.load_toml(pyproject)
    deps: list[str] = list(data.get("project", {}).get("dependencies", []))
    matrix_blob = matrix_path.read_text(encoding="utf-8").lower()

    stat_pkgs = ("pointpats", "scikit-learn", "scipy", "statsmodels", "esda", "libpysal")
    for dep in deps:
        pkg_name = re.split(r"[<>=!~\s;\[]", dep.strip())[0].lower()
        if pkg_name in stat_pkgs:
            alias = "sklearn" if pkg_name == "scikit-learn" else pkg_name
            assert (pkg_name in matrix_blob) or (alias in matrix_blob), (
                f"Statistical dependency {pkg_name!r} in pyproject.toml lacks entry in matriz_metodologica.csv"
            )
