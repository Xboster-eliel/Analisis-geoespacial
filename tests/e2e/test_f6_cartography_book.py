"""Opaque-box E2E tests for Features F6.1 and F6.2 (Tiers 1 & 2).

Covers:
- F6.1: Standardized Spanish cartography (dual PNG >=300 dpi + SVG/PDF,
  Spanish labels/units/CRS, comparable panel scales, offline vector basemaps),
  relative-path & zero-dense-N^2 compliance, and full_run_manifest.json.
- F6.2: Spanish IMRD Jupyter Book 2 (myst.yml, executed notebooks, static HTML
  and complete PDF builds, fig-/tab-/eq- & APA 7 references.bib resolution,
  numerical parity, non-causal prose, zero Part 2/3 scope creep).

Collection safety: top-level imports are strictly Python stdlib + pytest.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable

import pytest

RAW_PARQUET_SHA256 = "d51a7085b2741e04177f54d30b858132881a3130383add2e7804a2146dff828e"
RAW_PARQUET_BYTES = 42116969
RAW_PARQUET_ROWS = 108484
RAW_UNIQUE_TRACKS = 11531

ENGLISH_CHART_TOKEN_RE = re.compile(
    r"\b(Longitude|Latitude|Density|Cluster|Frequency|Events|Distance\s*\(km\))\b",
    re.IGNORECASE,
)
FORBIDDEN_ABS_PATH_RE = re.compile(
    r"(C:\\Users\\|/home/[^/]+/|/content/drive/|Stamen\.Toner|CartoDB\.Positron)",
    re.IGNORECASE,
)
CITE_KEY_RE = re.compile(
    r"\{cite(?::[a-z]+)?\}`([^`]+)`|(?<![A-Za-z0-9._%+\-])@([A-Za-z0-9_:\-]+)"
)
CROSS_REF_PREFIXES: tuple[str, ...] = ("fig-", "tab-", "tbl-", "eq-", "sec-", "lst-")
BIB_ENTRY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
UNHEDGED_CAUSAL_RE = re.compile(
    r"(?<!no\s)(?<!sin\s)(?<!nunca\s)\b("
    r"demuestra\s+(?:la\s+|el\s+|los\s+|las\s+)?causalidad|"
    r"causa\s+directamente|"
    r"prueba\s+que\s+[^.]{1,80}\s+produce|"
    r"confirma\s+una\s+relaci[oó]n\s+causal"
    r")\b",
    re.IGNORECASE,
)


def _h() -> Any:
    e2e_dir = str(Path(__file__).resolve().parent)
    if e2e_dir not in sys.path:
        sys.path.insert(0, e2e_dir)
    import _e2e_helpers

    return _e2e_helpers


# ---------------------------------------------------------------------------
# Lazy helpers (stdlib + optional deferred imports only)
# ---------------------------------------------------------------------------


def _load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_yaml(
    path: Path, guard: Callable[[bool, str], None] | None = None
) -> dict[str, Any]:
    yaml = _h().lazy_import("yaml", guard=guard)
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _dump_yaml(
    path: Path,
    data: dict[str, Any],
    guard: Callable[[bool, str], None] | None = None,
) -> None:
    yaml = _h().lazy_import("yaml", guard=guard)
    with path.open("w", encoding="utf-8") as fh:
        yaml.safe_dump(data, fh, sort_keys=False, allow_unicode=True)


def _run_cmd(
    cmd: list[str], cwd: Path, timeout: int = 120
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    src_dir = cwd / "src"
    if src_dir.is_dir():
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else str(src_dir)
        )
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _extract_svg_text(svg_path: Path) -> str:
    tree = ET.parse(svg_path)
    root = tree.getroot()
    chunks: list[str] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1].lower()
        if tag in {"text", "tspan", "title"}:
            txt = "".join(elem.itertext()).strip()
            if txt:
                chunks.append(txt)
    return "\n".join(chunks)


def _collect_figure_pairs(fig_dir: Path) -> dict[str, dict[str, Path]]:
    pairs: dict[str, dict[str, Path]] = {}
    if not fig_dir.exists():
        return pairs
    for p in sorted(fig_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in {".png", ".svg", ".pdf"}:
            pairs.setdefault(p.stem, {})[p.suffix.lower()] = p
    return pairs


def _strip_fenced_code_blocks(text: str) -> str:
    return re.sub(r"(?ms)^(`{3,}|~{3,})[^\n]*\n.*?\n\1[ \t]*$", "", text)


def _collect_book_text(
    book_dir: Path, guard: Callable[[bool, str], None] | None = None
) -> dict[Path, str]:
    texts: dict[Path, str] = {}
    if not book_dir.exists():
        return texts
    for p in sorted(book_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() == ".md":
            texts[p] = p.read_text(encoding="utf-8", errors="replace")
        elif p.suffix.lower() == ".ipynb":
            nbformat = _h().lazy_import("nbformat", guard=guard)
            nb = nbformat.read(p, as_version=4)
            md_parts = [c.source for c in nb.cells if c.cell_type == "markdown"]
            texts[p] = "\n\n".join(md_parts)
    return texts


def _collect_book_cross_refs(
    book_dir: Path, guard: Callable[[bool, str], None] | None = None
) -> tuple[set[str], dict[str, set[str]]]:
    """Return (defined_labels, {filename: referenced_labels}) for fig-/tab-/tbl-/eq-."""
    defined: set[str] = set()
    referenced: dict[str, set[str]] = {}
    if not book_dir.exists():
        return defined, referenced

    def_patterns = (
        re.compile(r"^\s*:(?:label|name):\s*((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)", re.MULTILINE),
        re.compile(r"^\s*#\|\s*label:\s*((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)", re.MULTILINE),
        re.compile(r"^\s*\(((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)\)\s*=", re.MULTILINE),
        re.compile(r"\$\$\s*\((eq-[A-Za-z0-9_:\-]+)\)"),
        re.compile(r"\\label\{((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)\}"),
        re.compile(r"\{#((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)\}"),
        re.compile(r"(?<!\])\(#((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)\)"),
    )
    ref_patterns = (
        re.compile(r"\{(?:numref|ref|eq)\}`(?:[^`<]*<)?((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)>?`"),
        re.compile(r"(?<![A-Za-z0-9._%+\-])@((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)"),
        re.compile(r"\]\(#((?:fig|tab|tbl|eq)-[A-Za-z0-9_:\-]+)\)"),
    )

    for p in sorted(book_dir.rglob("*")):
        if not p.is_file():
            continue
        md_chunks: list[str] = []
        all_chunks: list[str] = []
        if p.suffix.lower() == ".md":
            txt = p.read_text(encoding="utf-8", errors="replace")
            md_chunks.append(txt)
            all_chunks.append(txt)
        elif p.suffix.lower() == ".ipynb":
            nbformat = _h().lazy_import("nbformat", guard=guard)
            nb = nbformat.read(p, as_version=4)
            for cell in nb.cells:
                all_chunks.append(cell.source)
                meta = cell.get("metadata") or {}
                for mk in ("label", "name", "id"):
                    mv = meta.get(mk)
                    if isinstance(mv, str) and mv.startswith(("fig-", "tab-", "tbl-", "eq-")):
                        defined.add(mv.strip())
                if cell.cell_type == "markdown":
                    md_chunks.append(cell.source)
        else:
            continue

        merged_all = "\n".join(all_chunks)
        for pat in def_patterns:
            defined.update(pat.findall(merged_all))

        cleaned_md = _strip_fenced_code_blocks("\n\n".join(md_chunks))
        file_refs: set[str] = set()
        for pat in ref_patterns:
            file_refs.update(pat.findall(cleaned_md))
        if file_refs:
            referenced[p.name] = file_refs

    return defined, referenced


def _extract_toc_files(myst_data: dict[str, Any]) -> list[str]:
    toc = (myst_data.get("project") or {}).get("toc") or []
    files: list[str] = []

    def _walk(node: Any) -> None:
        if isinstance(node, list):
            for item in node:
                _walk(item)
        elif isinstance(node, dict):
            if "file" in node and isinstance(node["file"], str):
                files.append(node["file"])
            if "children" in node:
                _walk(node["children"])

    _walk(toc)
    return files


def _find_myst_exe(e2e_python: str) -> str | None:
    found = shutil.which("myst")
    if found:
        return found
    py_dir = Path(e2e_python).parent
    for cand in (py_dir / "myst.exe", py_dir / "Scripts" / "myst.exe", py_dir / "myst"):
        if cand.exists():
            return str(cand)
    return None


def _parse_bib_entries(bib_path: Path) -> dict[str, str]:
    raw = bib_path.read_text(encoding="utf-8", errors="replace")
    matches = list(BIB_ENTRY_RE.finditer(raw))
    entries: dict[str, str] = {}
    for idx, m in enumerate(matches):
        key = m.group(1).strip()
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        entries[key] = raw[start:end]
    return entries


# ===========================================================================
# F6.1 — Standardized Spanish Cartography & Pipeline Runner (Tier 1: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_01_pipeline_cli_execution_and_full_run_manifest(
    repo_root: Path, e2e_python: str, deliverable_guard
) -> None:
    """T1-F6.1-01: Pipeline CLI responds cleanly and full_run_manifest.json reconciles 108,484 / 11,531."""
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    deliverable_guard(
        pipeline_py.exists() and manifest_path.exists(),
        f"Pending M6 deliverable: {pipeline_py} and {manifest_path}",
    )

    help_proc = _run_cmd([e2e_python, "-m", "point_patterns.pipeline", "--help"], cwd=repo_root, timeout=30)
    assert help_proc.returncode == 0, f"pipeline --help failed: {help_proc.stderr}"

    manifest = _load_json(manifest_path)
    blob = json.dumps(manifest).lower()
    assert RAW_PARQUET_SHA256 in blob, "Manifest must record exact raw parquet SHA-256."
    assert manifest.get("is_full_run") is True, "Manifest must mark is_full_run=true."
    assert int(manifest.get("raw_row_count", -1)) == RAW_PARQUET_ROWS
    assert int(manifest.get("unique_tracks", -1)) == RAW_UNIQUE_TRACKS
    for pkey in ("p1_count", "p2_count", "p3_count"):
        assert int(manifest.get(pkey, -1)) == RAW_UNIQUE_TRACKS, f"Manifest {pkey} != {RAW_UNIQUE_TRACKS}"
    assert int(manifest.get("p4_count", -1)) > RAW_UNIQUE_TRACKS
    assert manifest.get("seeds") is not None
    assert manifest.get("python_version") and manifest.get("r_version")
    assert manifest.get("timestamp_utc")


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_02_dual_format_static_figure_export_png_and_vector(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.1-02: Every figure has PNG (>=300 dpi) AND valid SVG or PDF."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    pairs = _collect_figure_pairs(fig_dir)
    deliverable_guard(len(pairs) >= 1, f"Pending M6 deliverable: static figures in {fig_dir}")
    PIL_Image = _h().lazy_import("PIL.Image", guard=deliverable_guard)

    for fig_id, exts in pairs.items():
        assert ".png" in exts, f"Figure '{fig_id}' missing .png export"
        assert ".svg" in exts or ".pdf" in exts, f"Figure '{fig_id}' missing vector (.svg or .pdf) export"

        png_path = exts[".png"]
        assert png_path.stat().st_size > 1024, f"PNG too small/empty: {png_path}"
        with PIL_Image.open(png_path) as im:
            dpi = im.info.get("dpi")
            w, h = im.size
            if dpi is not None:
                assert min(float(dpi[0]), float(dpi[1])) >= 299.0, (
                    f"{png_path.name} DPI {dpi} < 300"
                )
            else:
                assert max(w, h) >= 1500, f"{png_path.name} missing DPI metadata and small dimensions {(w, h)}"

        if ".svg" in exts:
            svg_txt = exts[".svg"].read_text(encoding="utf-8", errors="replace")
            assert "<svg" in svg_txt and len(svg_txt) > 200
        if ".pdf" in exts:
            pdf_head = exts[".pdf"].read_bytes()[:8]
            assert pdf_head.startswith(b"%PDF-"), f"Invalid PDF header in {exts['.pdf']}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_03_spanish_only_labels_units_and_crs_metadata_on_figures(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.1-03: Figures use Spanish-only labels and include metric CRS/units."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    svgs = sorted(fig_dir.glob("*.svg")) if fig_dir.exists() else []
    deliverable_guard(len(svgs) >= 1, f"Pending M6 deliverable: SVG figures in {fig_dir}")

    all_text: list[str] = []
    for svg in svgs:
        txt = _extract_svg_text(svg)
        all_text.append(txt)
        bad = ENGLISH_CHART_TOKEN_RE.findall(txt)
        assert not bad, f"Untranslated English chart tokens {bad} found in {svg.name}"

    merged = "\n".join(all_text).lower()
    assert any(u in merged for u in ("km²", "km2", "eventos/km", "mm/h")), (
        "Figures must display explicit metric/physical units (km², eventos/km², mm/h)."
    )
    assert any(c in merged for c in ("epsg", "km", "crs", "magna", "albers", "proyecc")), (
        "Cartographic figures must include metric CRS/scale metadata."
    )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_04_comparable_color_scales_and_extents_across_panels(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.1-04: Comparative multi-panel figure metadata shares aligned vmin/vmax and spatial extents."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    meta_files = sorted(fig_dir.glob("*metadata*.json")) + sorted(fig_dir.glob("*manifest*.json"))
    if not meta_files:
        meta_files = sorted((repo_root / "outputs" / "part_01" / "diagnostics").glob("*figure*meta*.json"))
    deliverable_guard(len(meta_files) >= 1, f"Pending M6 deliverable: figure scale metadata JSON in {fig_dir}")

    payload = _load_json(meta_files[0])
    panels = payload if isinstance(payload, list) else payload.get("comparative_groups", payload.get("figures", []))
    assert panels, f"Figure metadata JSON is empty: {meta_files[0]}"

    if isinstance(panels, dict):
        groups = list(panels.values())
    else:
        groups = [p for p in panels if isinstance(p, dict) and "panels" in p]
        if not groups:
            grouped: dict[str, list[dict[str, Any]]] = {}
            for p in panels:
                if isinstance(p, dict):
                    gid = str(
                        p.get("group_id")
                        or p.get("comparable_group")
                        or p.get("group")
                        or ""
                    ).strip()
                    if gid:
                        grouped.setdefault(gid, []).append(p)
            groups = [{"group_id": gid, "panels": plist} for gid, plist in grouped.items()]

    assert groups, f"Expected comparative panel groups in {meta_files[0]}"
    for grp in groups:
        sub = grp.get("panels", []) if isinstance(grp, dict) else []
        if len(sub) >= 2 and grp.get("comparable_scale", True):
            vmins = {round(float(p["vmin"]), 6) for p in sub if "vmin" in p}
            vmaxs = {round(float(p["vmax"]), 6) for p in sub if "vmax" in p}
            assert len(vmins) <= 1 and len(vmaxs) <= 1, (
                f"Inconsistent comparative color scale in group {grp.get('group_id')}: vmin={vmins}, vmax={vmaxs}"
            )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_05_offline_vector_basemap_reproducibility(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.1-05: Plotting module renders local vector boundaries offline with zero web-tile URLs."""
    plotting_py = repo_root / "src" / "point_patterns" / "plotting.py"
    deliverable_guard(plotting_py.exists(), f"Pending M6 deliverable: {plotting_py}")

    code = plotting_py.read_text(encoding="utf-8", errors="replace")
    non_comment_lines = [
        re.sub(r"#.*$", "", line) for line in code.splitlines()
    ]
    non_comment_lower = "\n".join(non_comment_lines).lower()
    for forbidden in ("contextily", "stamen.toner", "cartodb.positron", "tile.openstreetmap.org"):
        assert forbidden not in non_comment_lower, (
            f"Forbidden online tile reference '{forbidden}' in {plotting_py}"
        )

    tree = ast.parse(code)
    docstring_ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                docstring_ids.add(id(node.body[0].value))

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstring_ids:
            val_low = node.value.lower()
            if ("http://" in val_low or "https://" in val_low) and "www.w3.org" not in val_low:
                raise AssertionError(
                    f"Potential online URL dependency {node.value!r} in executable code of {plotting_py}"
                )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_1_06_relative_path_and_zero_dense_nxn_compliance(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.1-06: Config/source use relative paths and prohibit dense N x N distance matrices."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    src_dir = repo_root / "src" / "point_patterns"
    deliverable_guard(cfg_path.exists() and src_dir.exists(), f"Pending M1 deliverable: {cfg_path} and {src_dir}")

    cfg_txt = cfg_path.read_text(encoding="utf-8", errors="replace")
    assert not FORBIDDEN_ABS_PATH_RE.search(cfg_txt), f"Hardcoded machine path found in {cfg_path}"

    for py_file in sorted(src_dir.glob("*.py")):
        txt = py_file.read_text(encoding="utf-8", errors="replace")
        assert not FORBIDDEN_ABS_PATH_RE.search(txt), f"Hardcoded path/legacy tile in {py_file.name}"
        for bad_call in ("scipy.spatial.distance.pdist", "scipy.spatial.distance.cdist", "squareform("):
            assert bad_call not in txt, f"Prohibited dense N x N distance call '{bad_call}' in {py_file.name}"


# ===========================================================================
# F6.1 — Cartography & Pipeline Runner Negative Tests (Tier 2: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_01_detect_english_labels_on_generated_figures(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.1-01: Audit all generated SVGs for untranslated English chart tokens."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    svgs = sorted(fig_dir.glob("*.svg")) if fig_dir.exists() else []
    deliverable_guard(len(svgs) >= 1, f"Pending M6 deliverable: SVG figures in {fig_dir}")

    violations: dict[str, list[str]] = {}
    for svg in svgs:
        tokens = ENGLISH_CHART_TOKEN_RE.findall(_extract_svg_text(svg))
        if tokens:
            violations[svg.name] = sorted(set(tokens))
    assert not violations, f"Untranslated English tokens detected in figures: {violations}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_02_detect_low_dpi_png_or_missing_companion_vector(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.1-02: Fail if any figure PNG is <300 DPI or lacks companion SVG/PDF."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    pairs = _collect_figure_pairs(fig_dir)
    deliverable_guard(len(pairs) >= 1, f"Pending M6 deliverable: figures in {fig_dir}")
    PIL_Image = _h().lazy_import("PIL.Image", guard=deliverable_guard)

    for fig_id, exts in pairs.items():
        assert ".png" in exts and (".svg" in exts or ".pdf" in exts), (
            f"Incomplete dual-format pair for {fig_id}: {list(exts.keys())}"
        )
        with PIL_Image.open(exts[".png"]) as im:
            dpi = im.info.get("dpi")
            w, h = im.size
            if dpi is not None:
                assert min(float(dpi[0]), float(dpi[1])) >= 299.0, f"Low DPI ({dpi}) in {exts['.png'].name}"
            else:
                assert max(w, h) >= 1500, (
                    f"{exts['.png'].name} missing DPI metadata and small dimensions {(w, h)}"
                )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_03_detect_subset_only_run_masquerading_as_full_validation(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.1-03: Manifest must never report subset counts (<108,484 / <11,531) or is_subset=True."""
    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    deliverable_guard(manifest_path.exists(), f"Pending M6 deliverable: {manifest_path}")

    manifest = _load_json(manifest_path)
    assert manifest.get("is_subset") is not True
    assert manifest.get("is_full_run") is True
    assert int(manifest.get("raw_row_count", 0)) == RAW_PARQUET_ROWS
    assert int(manifest.get("unique_tracks", 0)) == RAW_UNIQUE_TRACKS
    assert int(manifest.get("p1_count", 0)) == RAW_UNIQUE_TRACKS


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_04_detect_mismatched_color_scales_on_comparative_panels(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.1-04: Comparative panel metadata must not mix unequal vmin/vmax without explicit non_comparable flag."""
    fig_dir = repo_root / "outputs" / "part_01" / "figures"
    meta_files = sorted(fig_dir.glob("*metadata*.json"))
    deliverable_guard(len(meta_files) >= 1, f"Pending M6 deliverable: figure metadata JSON in {fig_dir}")

    payload = _load_json(meta_files[0])
    raw_items = payload.get("comparative_groups", payload.get("figures", [])) if isinstance(payload, dict) else payload
    if isinstance(raw_items, dict):
        groups = list(raw_items.values())
    else:
        groups = [g for g in raw_items if isinstance(g, dict) and "panels" in g]
        if not groups and isinstance(raw_items, list):
            grouped: dict[str, list[dict[str, Any]]] = {}
            for p in raw_items:
                if isinstance(p, dict):
                    gid = str(
                        p.get("group_id")
                        or p.get("comparable_group")
                        or p.get("group")
                        or ""
                    ).strip()
                    if gid:
                        grouped.setdefault(gid, []).append(p)
            groups = [{"group_id": gid, "panels": plist} for gid, plist in grouped.items()]

    for grp in groups:
        if isinstance(grp, dict) and "panels" in grp and not grp.get("explicit_independent_scales", False):
            vmaxs = {round(float(p["vmax"]), 6) for p in grp["panels"] if "vmax" in p}
            assert len(vmaxs) <= 1, f"Mismatched comparative vmax in {grp}: {vmaxs}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_05_detect_mutated_raw_parquet_checksum_mismatch(
    repo_root: Path, e2e_python: str, tmp_path: Path, deliverable_guard
) -> None:
    """T2-F6.1-05: Pipeline aborts immediately if raw parquet SHA-256 checksum does not match."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    pipeline_py = repo_root / "src" / "point_patterns" / "pipeline.py"
    raw_src = repo_root / "data" / "climatologia_mcs_2001_2020.parquet"
    deliverable_guard(
        cfg_path.exists() and pipeline_py.exists() and raw_src.exists(),
        f"Pending M1/M6 deliverable: {cfg_path} and {pipeline_py}",
    )

    help_proc = _run_cmd([e2e_python, "-m", "point_patterns.pipeline", "--help"], cwd=repo_root, timeout=30)
    deliverable_guard(help_proc.returncode == 0 and "--config" in help_proc.stdout, "Pipeline --config flag unavailable.")

    # Create a tiny dummy corrupted parquet in tmp_path (never copying 42MB raw file!)
    corrupted = tmp_path / "mutated_raw.parquet"
    corrupted.write_bytes(b"PAR1CORRUPTED_SHA256_TEST_BYTES_PAR1")

    cfg = _load_yaml(cfg_path, guard=deliverable_guard)
    if isinstance(cfg.get("paths"), dict):
        cfg["paths"]["raw_parquet"] = str(corrupted)
    else:
        cfg["raw_parquet"] = str(corrupted)
    tmp_cfg = tmp_path / "mutated_cfg.yaml"
    _dump_yaml(tmp_cfg, cfg, guard=deliverable_guard)

    proc = _run_cmd(
        [e2e_python, "-m", "point_patterns.pipeline", "--config", str(tmp_cfg)],
        cwd=repo_root,
        timeout=45,
    )
    assert proc.returncode != 0, "Pipeline MUST abort immediately on raw parquet SHA-256 mismatch."
    msg = f"{proc.stdout}\n{proc.stderr}".lower()
    assert any(k in msg for k in ("sha", "checksum", "hash", "corrupt", "parquet", "integridad"))


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_1_06_detect_hardcoded_absolute_paths_or_stamen_toner(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.1-06: Static audit across src/, r_scripts/, config/ finds zero hardcoded user paths or Stamen.Toner."""
    cfg_path = repo_root / "config" / "analysis.yaml"
    src_dir = repo_root / "src" / "point_patterns"
    r_dir = repo_root / "r_scripts"
    deliverable_guard(cfg_path.exists() and src_dir.exists(), f"Pending M1 deliverable: {cfg_path} and {src_dir}")

    targets = [cfg_path] + sorted(src_dir.glob("*.py"))
    if r_dir.exists():
        targets += sorted(r_dir.glob("*.R"))

    hits: list[str] = []
    for path in targets:
        txt = path.read_text(encoding="utf-8", errors="replace")
        m = FORBIDDEN_ABS_PATH_RE.search(txt)
        if m:
            hits.append(f"{path.name}: {m.group(0)}")
    assert not hits, f"Forbidden hardcoded path or legacy tile reference detected: {hits}"


# ===========================================================================
# F6.2 — Spanish IMRD Jupyter Book 2 (HTML + PDF) (Tier 1: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_01_mandatory_imrd_spanish_myst_yml_and_toc_structure(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.2-01: myst.yml specifies Spanish lang, bibliography, numbered_references=false, and IMRD TOC order."""
    myst_path = repo_root / "myst.yml"
    deliverable_guard(myst_path.exists(), f"Pending M6 deliverable: {myst_path}")

    myst = _load_yaml(myst_path, guard=deliverable_guard)
    raw_txt = myst_path.read_text(encoding="utf-8", errors="replace").lower()
    assert "lang: es" in raw_txt or "lang: \"es\"" in raw_txt or "lang: 'es'" in raw_txt, (
        "myst.yml must configure Spanish language (lang: es)."
    )

    project = myst.get("project") or {}
    assert project.get("bibliography"), "myst.yml must reference references.bib in project.bibliography."
    site_opts = (myst.get("site") or {}).get("options") or {}
    if "numbered_references" in site_opts:
        assert site_opts["numbered_references"] is False

    toc_files = _extract_toc_files(myst)
    assert len(toc_files) >= 8, f"Expected >= 8 IMRD chapters in myst.yml TOC, got {toc_files}"
    joined = " ".join(f.lower() for f in toc_files)
    for token in ("portada", "introduccion", "metodologia", "resultados", "discusion", "conclusiones", "referencias", "anexos"):
        assert token in joined, f"Missing mandatory IMRD chapter '{token}' in myst.yml TOC: {toc_files}"

    for rel in toc_files:
        assert (repo_root / rel).exists(), f"TOC file missing on disk: {rel}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_02_executed_notebooks_zero_errors_and_src_imports(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.2-02: Book notebooks are executed cleanly with zero errors and import from point_patterns."""
    book_dir = repo_root / "book"
    nbs = sorted(book_dir.glob("*.ipynb")) if book_dir.exists() else []
    deliverable_guard(len(nbs) >= 2, f"Pending M6 deliverable: executed notebooks in {book_dir}")
    nbformat = _h().lazy_import("nbformat", guard=deliverable_guard)

    all_code: list[str] = []
    for nb_path in nbs:
        nb = nbformat.read(nb_path, as_version=4)
        for idx, cell in enumerate(nb.cells):
            if cell.cell_type != "code":
                continue
            src = cell.source.strip()
            if not src:
                continue
            all_code.append(src)
            assert cell.execution_count is not None, (
                f"Unexecuted code cell {idx} in {nb_path.name}"
            )
            for out in cell.get("outputs", []):
                assert out.get("output_type") != "error", (
                    f"Execution error in {nb_path.name} cell {idx}: {out.get('ename')}: {out.get('evalue')}"
                )

    merged_code = "\n".join(all_code)
    assert "point_patterns" in merged_code, "Book notebooks must import modular code from src/point_patterns/."


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_03_static_html_build_and_asset_verification(
    repo_root: Path, e2e_python: str, deliverable_guard
) -> None:
    """T1-F6.2-03: Static HTML build exists (or builds via myst build --html) with figures & Spanish headings."""
    myst_path = repo_root / "myst.yml"
    html_dir = repo_root / "_build" / "html"
    deliverable_guard(myst_path.exists() and html_dir.exists(), f"Pending M6 deliverable: {html_dir}")

    myst_exe = _find_myst_exe(e2e_python)
    if myst_exe is not None:
        proc = _run_cmd([myst_exe, "build", "--html"], cwd=repo_root, timeout=180)
        assert proc.returncode == 0, f"myst build --html failed:\n{proc.stdout}\n{proc.stderr}"

    index_html = html_dir / "index.html"
    assert index_html.exists() and index_html.stat().st_size > 500
    html_files = sorted(html_dir.rglob("*.html"))
    assert len(html_files) >= 5, "Expected rendered chapter HTML files under _build/html/"
    combined = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in html_files)
    assert "<img" in combined, "Rendered HTML must embed static figures."
    assert any(h in combined.lower() for h in ("metodología", "metodologia", "resultados", "conclusiones"))


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_04_complete_pdf_build_and_latex_typst_verification(
    repo_root: Path, e2e_python: str, deliverable_guard
) -> None:
    """T1-F6.2-04: Complete PDF book deliverable exists (>100 KB, valid %PDF-, Spanish content)."""
    myst_path = repo_root / "myst.yml"
    pdf_candidates = (
        sorted((repo_root / "outputs" / "part_01" / "reports").glob("*.pdf"))
        if (repo_root / "outputs" / "part_01" / "reports").exists()
        else []
    ) + (
        sorted((repo_root / "_build" / "exports").glob("*.pdf"))
        if (repo_root / "_build" / "exports").exists()
        else []
    )
    deliverable_guard(
        myst_path.exists() and len(pdf_candidates) >= 1,
        "Pending M6 deliverable: compiled Jupyter Book PDF under outputs/part_01/reports/ or _build/exports/",
    )

    pdf_path = max(pdf_candidates, key=lambda p: p.stat().st_size)
    assert pdf_path.stat().st_size > 100 * 1024, f"Book PDF too small ({pdf_path.stat().st_size} bytes): {pdf_path}"
    assert pdf_path.read_bytes()[:5] == b"%PDF-"
    try:
        import pypdf
    except ImportError:
        pypdf = None
    if pypdf is not None:
        reader = pypdf.PdfReader(str(pdf_path))
        assert len(reader.pages) >= 1, f"Compiled book PDF has zero pages: {pdf_path}"
        sample_text = "\n".join(
            (page.extract_text() or "") for page in reader.pages[: min(10, len(reader.pages))]
        ).lower()
        if sample_text.strip():
            assert any(
                tok in sample_text
                for tok in ("metodolog", "resultados", "introducc", "conclus", "patrones", " de ", " la ")
            ), "Compiled PDF text does not appear to contain expected Spanish content."


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_05_cross_references_and_apa7_bibtex_resolution(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.2-05: 100% of citation keys exist in references.bib (each with DOI/URL) and HTML resolves fig-/tab-/eq-."""
    bib_path = repo_root / "references.bib"
    book_dir = repo_root / "book"
    deliverable_guard(bib_path.exists() and book_dir.exists(), f"Pending M1/M6 deliverable: {bib_path} and {book_dir}")

    entries = _parse_bib_entries(bib_path)
    assert len(entries) >= 5, "references.bib must contain verified bibliography entries."
    for key, body in entries.items():
        low = body.lower()
        assert "doi" in low or "url" in low, f"BibTeX entry '{key}' lacks DOI or URL."

    book_texts = _collect_book_text(book_dir, guard=deliverable_guard)
    deliverable_guard(len(book_texts) >= 1, f"Pending M6 deliverable: book chapters in {book_dir}")

    missing_keys: set[str] = set()
    for txt in book_texts.values():
        cleaned = _strip_fenced_code_blocks(txt)
        for m in CITE_KEY_RE.finditer(cleaned):
            raw_keys = m.group(1) or m.group(2)
            for k in raw_keys.split(","):
                ck = k.strip()
                if ck and ck not in entries and not ck.startswith(CROSS_REF_PREFIXES):
                    missing_keys.add(ck)
    assert not missing_keys, f"Citation keys missing from references.bib: {sorted(missing_keys)}"

    def_labels, ref_labels = _collect_book_cross_refs(book_dir, guard=deliverable_guard)
    unresolved_refs = {
        fname: sorted(lbls - def_labels)
        for fname, lbls in ref_labels.items()
        if lbls - def_labels
    }
    assert not unresolved_refs, (
        f"Unresolved fig-/tab-/eq- cross-references not defined in book/: {unresolved_refs}"
    )

    html_dir = repo_root / "_build" / "html"
    if html_dir.exists():
        html_blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in html_dir.rglob("*.html"))
        assert "???" not in html_blob and "undefined reference" not in html_blob.lower()


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f6_2_06_numerical_consistency_and_non_causal_spanish_prose(
    repo_root: Path, deliverable_guard
) -> None:
    """T1-F6.2-06: Book cites exact 108,484 / 11,531 counts matching manifest without causal overclaims."""
    book_dir = repo_root / "book"
    manifest_path = repo_root / "outputs" / "part_01" / "reports" / "full_run_manifest.json"
    deliverable_guard(
        book_dir.exists() and manifest_path.exists(),
        f"Pending M6 deliverable: {book_dir} and {manifest_path}",
    )

    book_texts = _collect_book_text(book_dir, guard=deliverable_guard)
    merged = "\n".join(book_texts.values())
    normalized_digits = re.sub(r"[.,\s\u00a0]", "", merged)
    assert "108484" in normalized_digits, "Book prose must report full dataset count 108,484."
    assert "11531" in normalized_digits, "Book prose must report unique track count 11,531."

    for path, txt in book_texts.items():
        m = UNHEDGED_CAUSAL_RE.search(txt)
        assert not m, f"Unhedged causal claim '{m.group(0)}' detected in {path.name}"


# ===========================================================================
# F6.2 — Spanish IMRD Jupyter Book 2 Negative Tests (Tier 2: 6 tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_01_detect_unresolved_fig_tab_eq_cross_references(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-01: Built HTML and book sources must contain zero unresolved fig-/tab-/eq- or '???' placeholders."""
    html_dir = repo_root / "_build" / "html"
    book_dir = repo_root / "book"
    deliverable_guard(html_dir.exists(), f"Pending M6 deliverable: {html_dir}")

    for html_file in sorted(html_dir.rglob("*.html")):
        txt = html_file.read_text(encoding="utf-8", errors="replace")
        low = txt.lower()
        assert "undefined reference" not in low, f"Undefined reference in {html_file.name}"
        assert "???" not in txt, f"Unresolved '???' placeholder in {html_file.name}"
        assert "reference not found" not in low, f"Missing reference marker in {html_file.name}"

    if book_dir.exists():
        def_labels, ref_labels = _collect_book_cross_refs(book_dir, guard=deliverable_guard)
        unresolved = {
            fname: sorted(lbls - def_labels)
            for fname, lbls in ref_labels.items()
            if lbls - def_labels
        }
        assert not unresolved, (
            f"Unresolved fig-/tab-/eq- cross-references in book/: {unresolved}"
        )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_02_detect_missing_bibtex_key_or_entry_lacking_doi_url(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-02: Zero missing BibTeX keys in book and zero references.bib entries lacking DOI/URL."""
    bib_path = repo_root / "references.bib"
    book_dir = repo_root / "book"
    deliverable_guard(bib_path.exists() and book_dir.exists(), f"Pending M1/M6 deliverable: {bib_path}")

    entries = _parse_bib_entries(bib_path)
    no_locator = [k for k, body in entries.items() if "doi" not in body.lower() and "url" not in body.lower()]
    assert not no_locator, f"BibTeX entries lacking DOI/URL: {no_locator}"

    book_texts = _collect_book_text(book_dir, guard=deliverable_guard)
    for path, txt in book_texts.items():
        cleaned = _strip_fenced_code_blocks(txt)
        for m in CITE_KEY_RE.finditer(cleaned):
            raw_keys = m.group(1) or m.group(2)
            for k in raw_keys.split(","):
                ck = k.strip()
                if ck and not ck.startswith(CROSS_REF_PREFIXES):
                    assert ck in entries, f"Unmapped citation '{ck}' in {path.name}"

    def_labels, ref_labels = _collect_book_cross_refs(book_dir, guard=deliverable_guard)
    unresolved = {
        fname: sorted(lbls - def_labels)
        for fname, lbls in ref_labels.items()
        if lbls - def_labels
    }
    assert not unresolved, (
        f"Unresolved fig-/tab-/eq- cross-references in book/: {unresolved}"
    )


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_03_causal_overclaim_wording_audit(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-03: Results, Discussion, and Conclusions contain zero unhedged causal-inference claims (Must NOT #6)."""
    book_dir = repo_root / "book"
    deliverable_guard(book_dir.exists(), f"Pending M6 deliverable: {book_dir}")

    book_texts = _collect_book_text(book_dir, guard=deliverable_guard)
    deliverable_guard(len(book_texts) >= 1, f"Pending M6 deliverable: book chapters in {book_dir}")

    offending: list[str] = []
    for path, txt in book_texts.items():
        for m in UNHEDGED_CAUSAL_RE.finditer(txt):
            offending.append(f"{path.name}: '{m.group(0)}'")
    assert not offending, f"Unhedged causal-overclaim wording found: {offending}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_04_reject_dashboard_or_orphaned_notebooks(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-04: No Dash/Streamlit app replaces book and zero notebooks in book/ are orphaned from myst.yml TOC."""
    myst_path = repo_root / "myst.yml"
    book_dir = repo_root / "book"
    deliverable_guard(myst_path.exists() and book_dir.exists(), f"Pending M6 deliverable: {myst_path} and {book_dir}")

    for bad_app in (repo_root / "app.py", repo_root / "dashboard.py"):
        assert not bad_app.exists(), f"Dashboard app {bad_app.name} prohibited as substitute for Jupyter Book (Must NOT #8)."

    toc_files = {Path(f).name for f in _extract_toc_files(_load_yaml(myst_path, guard=deliverable_guard))}
    book_nbs = {p.name for p in book_dir.glob("*.ipynb")}
    orphans = book_nbs - toc_files
    assert not orphans, f"Orphaned notebooks in book/ missing from myst.yml TOC: {sorted(orphans)}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_05_detect_notebook_execution_errors_or_unexecuted_cells(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-05: Zero book/*.ipynb cells have output_type=='error' or execution_count=None."""
    book_dir = repo_root / "book"
    nbs = sorted(book_dir.glob("*.ipynb")) if book_dir.exists() else []
    deliverable_guard(len(nbs) >= 1, f"Pending M6 deliverable: notebooks in {book_dir}")
    nbformat = _h().lazy_import("nbformat", guard=deliverable_guard)

    problems: list[str] = []
    for nb_path in nbs:
        nb = nbformat.read(nb_path, as_version=4)
        for idx, cell in enumerate(nb.cells):
            if cell.cell_type != "code" or not cell.source.strip():
                continue
            if cell.execution_count is None:
                problems.append(f"{nb_path.name}[{idx}]: unexecuted")
            for out in cell.get("outputs", []):
                if out.get("output_type") == "error":
                    problems.append(f"{nb_path.name}[{idx}]: error {out.get('ename')}")
    assert not problems, f"Notebook execution failures/unexecuted cells: {problems}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f6_2_06_detect_part2_or_part3_scope_creep(
    repo_root: Path, deliverable_guard
) -> None:
    """T2-F6.2-06: Zero outputs/part_02/ or part_03/ deliverables and zero Part 2/3 chapters in myst.yml (Must NOT #1)."""
    myst_path = repo_root / "myst.yml"
    outputs_dir = repo_root / "outputs"
    deliverable_guard(myst_path.exists() and outputs_dir.exists(), f"Pending M6 deliverable: {myst_path}")

    assert not (outputs_dir / "part_02").exists(), "Scope creep: outputs/part_02/ must NOT exist (Must NOT #1)."
    assert not (outputs_dir / "part_03").exists(), "Scope creep: outputs/part_03/ must NOT exist (Must NOT #1)."

    toc_files = " ".join(_extract_toc_files(_load_yaml(myst_path, guard=deliverable_guard))).lower()
    assert "parte_2" not in toc_files and "parte_3" not in toc_files and "part_02" not in toc_files
