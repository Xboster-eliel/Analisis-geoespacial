"""Shared opaque-box helpers for the E2E test suite (tests/e2e/).

Top-level imports are strictly Python stdlib + pytest so that collection
(`pytest --collect-only`) never fails when optional libraries or milestone
deliverables are not yet installed/built.
"""

from __future__ import annotations

import csv
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any, Callable

import pytest

RAW_PARQUET_RELPATH = "data/climatologia_mcs_2001_2020.parquet"
RAW_PARQUET_SHA256 = (
    "d51a7085b2741e04177f54d30b858132881a3130383add2e7804a2146dff828e"
)
RAW_PARQUET_BYTES = 42116969
RAW_PARQUET_ROWS = 108484
RAW_PARQUET_COLS = 25
RAW_UNIQUE_TRACKS = 11531
RAW_UNIQUE_SOURCE_FILES = 258

TRAJECTORY_RESAMPLING_TOKENS: tuple[str, ...] = (
    "track",
    "trayector",
    "trajectory",
    "block",
    "shift",
)

REQUIRED_SENSITIVITY_AXES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("window", ("window", "ventana", "domain", "w_")),
    ("quadrat", ("quadrat", "cuadrant", "hex", "grid", "malla", "maup")),
    ("kde", ("kde", "bandwidth", "ancho_banda", "bw")),
    ("distance_edge", ("radi", "edge", "borde", "r_max", "second_order")),
    ("dbscan", ("dbscan", "eps", "min_samples")),
    ("censored", ("censor", "censura", "incomplete", "incomplet")),
    ("tie_break", ("tie", "desempate", "p3")),
    ("qc_missing", ("qc", "strict", "missing", "faltante")),
    ("null_model", ("null", "nulo", "inhom", "hom")),
)

RAW_COLUMNS_25: tuple[str, ...] = (
    "track_id",
    "polygon_id",
    "time",
    "geometry",
    "area_tb",
    "tb_overshoot",
    "pp_10rate",
    "volumen_mean_pp",
    "volumen_max_pp",
    "mean_pp",
    "max_pp",
    "id_xmax",
    "n_xmax_pixels",
    "mean_pp_above_rate",
    "hvy_prec_frac",
    "centroids",
    "distance_c",
    "direction",
    "u",
    "v",
    "total_duration",
    "total_distance",
    "mean_velocity",
    "year_source",
    "source_file",
)

MANDATORY_SOURCE_PATTERNS: tuple[tuple[str, str], ...] = (
    ("Robledo et al. (2024)", r"10\.1029/2024JD041159"),
    ("Feng et al. (2021)", r"10\.1029/2020JD034202"),
    ("Houze (2004)", r"10\.1029/2004RG000150"),
    ("Wasserstein & Lazar (2016)", r"10\.1080/00031305\.2016\.1154108"),
    ("Baddeley et al. (2015)", r"(?:book\.spatstat\.org|978-?1-?4822-?1020-?0)"),
    ("Baddeley & Turner (2005)", r"10\.18637/jss\.v012\.i06"),
    ("ATRACKCS", r"(?:ATRACKCS|github\.com/ATRACKCS)"),
    ("Aristizabal (AnalisisGeoespacial)", r"edieraristizabal/AnalisisGeoespacial"),
)


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute lowercase hexadecimal SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest().lower()


def lazy_import(
    module_name: str,
    guard: Callable[[bool, str], None] | None = None,
) -> Any:
    """Import an optional third-party dependency lazily inside test bodies."""
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        msg = f"Python package '{module_name}' not installed ({exc})"
        if guard is not None:
            guard(False, msg)
        if os.environ.get("E2E_STRICT", "0") == "1":
            pytest.fail(f"[E2E_STRICT] Missing required deliverable/dependency: {msg}")
        pytest.skip(f"Optional dependency '{module_name}' unavailable: {exc}")


def load_toml(path: Path) -> dict[str, Any]:
    """Load and parse a TOML file using stdlib tomllib."""
    with path.open("rb") as fh:
        return tomllib.load(fh)


def load_yaml(
    path: Path,
    guard: Callable[[bool, str], None] | None = None,
) -> Any:
    """Load and parse a YAML file lazily via PyYAML."""
    yaml = lazy_import("yaml", guard=guard)
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_csv_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read a CSV file via stdlib csv.DictReader and return (fieldnames, rows)."""
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    return fieldnames, rows


def read_parquet_df(
    path: Path,
    guard: Callable[[bool, str], None] | None = None,
) -> Any:
    """Read a Parquet file lazily via pandas (with pyarrow engine)."""
    pd = lazy_import("pandas", guard=guard)
    lazy_import("pyarrow", guard=guard)
    return pd.read_parquet(path)


def read_parquet_metadata(
    path: Path,
    guard: Callable[[bool, str], None] | None = None,
) -> Any:
    """Read ParquetFile metadata lazily via pyarrow.parquet."""
    pq = lazy_import("pyarrow.parquet", guard=guard)
    return pq.ParquetFile(path)


def read_gpkg_gdf(
    path: Path,
    guard: Callable[[bool, str], None] | None = None,
) -> Any:
    """Read a GeoPackage file lazily via geopandas."""
    gpd = lazy_import("geopandas", guard=guard)
    return gpd.read_file(path)


def find_first_existing(candidates: list[Path]) -> Path | None:
    """Return the first existing file path from candidates, or None."""
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def glob_existing(base_dir: Path, patterns: list[str]) -> list[Path]:
    """Collect sorted unique files matching any glob pattern inside base_dir."""
    if not base_dir.is_dir():
        return []
    found: set[Path] = set()
    for pat in patterns:
        for match in base_dir.glob(pat):
            if match.is_file():
                found.add(match)
    return sorted(found)


def run_python(
    e2e_python: str,
    args: list[str],
    cwd: Path,
    env_extra: dict[str, str] | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess with the resolved Python executable (never bare 'python')."""
    env = os.environ.copy()
    src_dir = cwd / "src"
    if src_dir.is_dir():
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else str(src_dir)
        )
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [e2e_python, *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def module_exists_in_env(
    e2e_python: str,
    module_name: str,
    cwd: Path,
) -> bool:
    """Return True if `module_name` can be imported in `e2e_python`."""
    proc = run_python(
        e2e_python,
        ["-c", f"import importlib.util, sys; sys.exit(0 if importlib.util.find_spec({module_name!r}) else 1)"],
        cwd=cwd,
        timeout=30,
    )
    return proc.returncode == 0


def module_cli_ready(
    e2e_python: str,
    module_name: str,
    cwd: Path,
) -> bool:
    """Return True if `python -m <module_name> --help` succeeds with exit code 0."""
    if not module_exists_in_env(e2e_python, module_name, cwd):
        return False
    proc = run_python(e2e_python, ["-m", module_name, "--help"], cwd=cwd, timeout=30)
    return proc.returncode == 0


def find_rscript(repo_root: Path) -> str | None:
    """Locate Rscript executable across RSCRIPT_BIN, CONDA_PREFIX, conda envs, PATH, or Program Files."""
    env_bin = os.environ.get("RSCRIPT_BIN", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin

    r_rel_candidates = (
        Path("Lib/R/bin/x64/Rscript.exe"),
        Path("Lib/R/bin/Rscript.exe"),
        Path("Library/bin/Rscript.exe"),
        Path("Scripts/Rscript.exe"),
        Path("bin/Rscript"),
    )

    conda_prefix = os.environ.get("CONDA_PREFIX", "").strip()
    if conda_prefix:
        cp_root = Path(conda_prefix)
        for rel in r_rel_candidates:
            cand = cp_root / rel
            if cand.is_file():
                return str(cand)

    conda_bases: list[Path] = []
    conda_exe = os.environ.get("CONDA_EXE", "").strip()
    if conda_exe:
        conda_bases.append(Path(conda_exe).resolve().parent.parent)
    conda_bases.append(Path.home() / "miniconda3")

    env_yml = repo_root / "environment.yml"
    if env_yml.is_file():
        try:
            text = env_yml.read_text(encoding="utf-8")
            m = re.search(r"^\s*name\s*:\s*['\"]?([^'\"\s#]+)['\"]?", text, re.MULTILINE)
            if m:
                env_name = m.group(1)
                for base in conda_bases:
                    conda_root = base / "envs" / env_name
                    for rel in r_rel_candidates:
                        cand = conda_root / rel
                        if cand.is_file():
                            return str(cand)
        except OSError:
            pass

    which_r = shutil.which("Rscript")
    if which_r:
        return which_r

    for base in conda_bases:
        for rel in r_rel_candidates:
            base_cand = base / rel
            if base_cand.is_file():
                return str(base_cand)

    prog_r = Path(r"C:\Program Files\R")
    if prog_r.is_dir():
        for exe in sorted(prog_r.glob("R-*/bin/x64/Rscript.exe"), reverse=True):
            if exe.is_file():
                return str(exe)

    return None


def run_rscript(
    rscript_bin: str,
    script_path: Path,
    args: list[str],
    cwd: Path,
    timeout: int = 180,
) -> subprocess.CompletedProcess[str]:
    """Execute `Rscript --vanilla <script_path> <args...>` reproducibly."""
    return subprocess.run(
        [rscript_bin, "--vanilla", str(script_path), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


def check_bibtex_braces(text: str) -> tuple[bool, int]:
    """Verify balanced curly braces in BibTeX text (ignoring escaped \\{ and \\})."""
    depth = 0
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in ("{", "}"):
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False, depth
        i += 1
    return depth == 0, depth


def parse_bibtex_entries(bib_path: Path) -> list[dict[str, Any]]:
    """Parse BibTeX entries into dicts with entry_type, key, fields, and raw text."""
    text = bib_path.read_text(encoding="utf-8")
    entries: list[dict[str, Any]] = []
    pattern = re.compile(r"@([A-Za-z]+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
    matches = list(pattern.finditer(text))
    for idx, match in enumerate(matches):
        entry_type = match.group(1).lower()
        if entry_type in ("comment", "preamble", "string"):
            continue
        key = match.group(2).strip()
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        block = text[start:end]
        fields: dict[str, str] = {}
        for fmatch in re.finditer(
            r"^\s*([A-Za-z0-9_-]+)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|\"([^\"]*)\"|([^,\s}]+))",
            block,
            re.MULTILINE,
        ):
            fname = fmatch.group(1).lower()
            fval = (
                fmatch.group(2)
                if fmatch.group(2) is not None
                else (fmatch.group(3) if fmatch.group(3) is not None else fmatch.group(4))
            )
            fields[fname] = (fval or "").strip()
        entries.append(
            {
                "entry_type": entry_type,
                "key": key,
                "fields": fields,
                "raw": block,
            }
        )
    return entries


def truthy_flag(val: Any) -> bool:
    """Interpret CSV/boolean truthy values consistently."""
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    return s in {"1", "true", "t", "yes", "y", "si", "sí"}


def falsy_flag(val: Any) -> bool:
    """Interpret CSV/boolean falsy values consistently."""
    if isinstance(val, bool):
        return not val
    s = str(val).strip().lower()
    return s in {"0", "false", "f", "no", "n"}


def write_synthetic_mcs_parquet(
    dest: Path,
    rows: list[dict[str, Any]],
    guard: Callable[[bool, str], None] | None = None,
) -> Path:
    """Write a schema-compliant synthetic 25-column MCS Parquet file for L3 tests."""
    pd = lazy_import("pandas", guard=guard)
    pa = lazy_import("pyarrow", guard=guard)
    pq = lazy_import("pyarrow.parquet", guard=guard)

    normalized: list[dict[str, Any]] = []
    for idx, r in enumerate(rows):
        lon = float(r.get("lon", -75.5))
        lat = float(r.get("lat", 6.5))
        area_tb = float(r.get("area_tb", 5000.0))
        mean_pp = float(r.get("mean_pp", 8.0))
        max_pp = float(r.get("max_pp", 25.0))
        vol_mean = float(r.get("volumen_mean_pp", area_tb * mean_pp * 1000.0))
        vol_max = float(r.get("volumen_max_pp", max_pp * 100.0 * 1000.0))
        wkt_poly = r.get(
            "geometry",
            f"POLYGON (({lon - 0.1} {lat - 0.1}, {lon + 0.1} {lat - 0.1}, "
            f"{lon + 0.1} {lat + 0.1}, {lon - 0.1} {lat + 0.1}, {lon - 0.1} {lat - 0.1}))",
        )
        wkt_cent = r.get("centroids", f"POINT ({lon} {lat})")
        normalized.append(
            {
                "track_id": str(r.get("track_id", f"trk-{idx:04d}")),
                "polygon_id": str(r.get("polygon_id", f"poly-{idx:04d}")),
                "time": str(r.get("time", "2010-06-15 12:00:00")),
                "geometry": str(wkt_poly),
                "area_tb": area_tb,
                "tb_overshoot": bool(r.get("tb_overshoot", True)),
                "pp_10rate": bool(r.get("pp_10rate", max_pp >= 10.0)),
                "volumen_mean_pp": vol_mean,
                "volumen_max_pp": vol_max,
                "mean_pp": mean_pp,
                "max_pp": max_pp,
                "id_xmax": str(r.get("id_xmax", f"{lon:.2f},{lat:.2f}")),
                "n_xmax_pixels": float(r.get("n_xmax_pixels", 1.0)),
                "mean_pp_above_rate": float(r.get("mean_pp_above_rate", mean_pp)),
                "hvy_prec_frac": float(r.get("hvy_prec_frac", 0.4)),
                "centroids": str(wkt_cent),
                "distance_c": r.get("distance_c", 15.0),
                "direction": r.get("direction", 90.0),
                "u": r.get("u", 10.0),
                "v": r.get("v", 0.0),
                "total_duration": int(r.get("total_duration", 6)),
                "total_distance": float(r.get("total_distance", 60.0)),
                "mean_velocity": float(r.get("mean_velocity", 10.0)),
                "year_source": int(r.get("year_source", 2010)),
                "source_file": str(r.get("source_file", "resume_DeepConvection_test.csv")),
            }
        )

    df = pd.DataFrame(normalized, columns=list(RAW_COLUMNS_25))
    float_nullable_cols = ("distance_c", "direction", "u", "v")
    for col in float_nullable_cols:
        df[col] = df[col].astype("float64")
    schema = pa.schema(
        [
            ("track_id", pa.large_string()),
            ("polygon_id", pa.large_string()),
            ("time", pa.large_string()),
            ("geometry", pa.large_string()),
            ("area_tb", pa.float64()),
            ("tb_overshoot", pa.bool_()),
            ("pp_10rate", pa.bool_()),
            ("volumen_mean_pp", pa.float64()),
            ("volumen_max_pp", pa.float64()),
            ("mean_pp", pa.float64()),
            ("max_pp", pa.float64()),
            ("id_xmax", pa.large_string()),
            ("n_xmax_pixels", pa.float64()),
            ("mean_pp_above_rate", pa.float64()),
            ("hvy_prec_frac", pa.float64()),
            ("centroids", pa.large_string()),
            ("distance_c", pa.float64()),
            ("direction", pa.float64()),
            ("u", pa.float64()),
            ("v", pa.float64()),
            ("total_duration", pa.int64()),
            ("total_distance", pa.float64()),
            ("mean_velocity", pa.float64()),
            ("year_source", pa.int64()),
            ("source_file", pa.large_string()),
        ]
    )
    table = pa.Table.from_pandas(df, schema=schema, preserve_index=False)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, dest)
    return dest


def write_r_second_order_inputs(
    input_dir: Path,
    points: list[tuple[float, float]],
    wkt_polygon: str,
    r_max_km: float = 20.0,
    n_r: int = 41,
    nsim: int = 39,
    edge_corrections: list[str] | None = None,
    marks: list[float] | None = None,
    track_ids: list[str] | None = None,
    lambda_hat: list[float] | None = None,
    extra_config: dict[str, Any] | None = None,
) -> Path:
    """Write standardized R bridge inputs (points.csv, window.wkt, config.json)."""
    input_dir.mkdir(parents=True, exist_ok=True)
    points_csv = input_dir / "points.csv"
    with points_csv.open("w", encoding="utf-8", newline="") as fh:
        header = ["x_km", "y_km"]
        if marks is not None:
            header.append("mark")
        if track_ids is not None:
            header.append("track_id")
        if lambda_hat is not None:
            header.append("lambda_hat")
        writer = csv.writer(fh)
        writer.writerow(header)
        for i, (x, y) in enumerate(points):
            row: list[Any] = [f"{x:.8f}", f"{y:.8f}"]
            if marks is not None:
                row.append(f"{marks[i]:.8f}")
            if track_ids is not None:
                row.append(str(track_ids[i]))
            if lambda_hat is not None:
                row.append(f"{lambda_hat[i]:.8f}")
            writer.writerow(row)

    (input_dir / "window.wkt").write_text(wkt_polygon, encoding="utf-8")
    cfg: dict[str, Any] = {
        "r_max_km": r_max_km,
        "n_r": n_r,
        "nsim": nsim,
        "edge_corrections": edge_corrections
        or ["km", "han", "rs", "isotropic", "translate", "border"],
        "bw_method": "diggle",
    }
    if extra_config:
        cfg.update(extra_config)
    (input_dir / "config.json").write_text(
        json.dumps(cfg, indent=2), encoding="utf-8"
    )
    return input_dir


def generate_csr_points(
    n: int,
    xmin: float,
    xmax: float,
    ymin: float,
    ymax: float,
    seed: int = 42,
) -> list[tuple[float, float]]:
    """Deterministic uniform CSR points inside a rectangle using stdlib random."""
    import random

    rng = random.Random(seed)
    return [
        (rng.uniform(xmin, xmax), rng.uniform(ymin, ymax))
        for _ in range(n)
    ]


def generate_thomas_cluster_points(
    n_parents: int,
    children_per_parent: int,
    sigma_km: float,
    xmin: float,
    xmax: float,
    ymin: float,
    ymax: float,
    seed: int = 123,
) -> list[tuple[float, float]]:
    """Deterministic clustered points wrapped/clamped inside [xmin, xmax] x [ymin, ymax]."""
    import random

    rng = random.Random(seed)
    pts: list[tuple[float, float]] = []
    margin = max(sigma_km * 3.0, 1.0)
    for _ in range(n_parents):
        px = rng.uniform(xmin + margin, xmax - margin)
        py = rng.uniform(ymin + margin, ymax - margin)
        for _ in range(children_per_parent):
            cx = min(max(px + rng.gauss(0.0, sigma_km), xmin + 0.01), xmax - 0.01)
            cy = min(max(py + rng.gauss(0.0, sigma_km), ymin + 0.01), ymax - 0.01)
            pts.append((cx, cy))
    return pts


def is_finite_float(val: Any) -> bool:
    """Return True if val converts to a finite float."""
    try:
        f = float(val)
    except (TypeError, ValueError):
        return False
    return math.isfinite(f)
