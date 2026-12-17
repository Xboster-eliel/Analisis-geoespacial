"""Shared pytest configuration, fixtures, and ground-truth constants for E2E tests.

All top-level imports are strictly Python stdlib + pytest so that collection
(`pytest --collect-only`) always succeeds regardless of partial milestone state.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from typing import Callable

import pytest

_E2E_DIR = str(Path(__file__).resolve().parent)
if _E2E_DIR not in sys.path:
    sys.path.insert(0, _E2E_DIR)

# ---------------------------------------------------------------------------
# Re-exported ground-truth constants (canonical definitions live in _e2e_helpers)
# ---------------------------------------------------------------------------
from _e2e_helpers import (  # noqa: E402
    RAW_PARQUET_BYTES,
    RAW_PARQUET_COLS,
    RAW_PARQUET_RELPATH,
    RAW_PARQUET_ROWS,
    RAW_PARQUET_SHA256,
    RAW_UNIQUE_SOURCE_FILES,
    RAW_UNIQUE_TRACKS,
)


def pytest_configure(config: pytest.Config) -> None:
    """Register E2E tier and suite markers for --strict-markers compliance."""
    if config.getoption("--e2e-strict", default=False):
        os.environ["E2E_STRICT"] = "1"
    markers = [
        "e2e: Opaque-box end-to-end test suite (F7.1)",
        "tier1: Tier 1 isolated happy-path E2E tests",
        "tier2: Tier 2 boundary, corner, and negative E2E tests",
        "tier3: Tier 3 pairwise cross-feature E2E tests",
        "tier4: Tier 4 real-world end-to-end acceptance scenarios",
    ]
    for marker in markers:
        config.addinivalue_line("markers", marker)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register --e2e-strict option to fail instead of skip on missing deliverables."""
    parser.addoption(
        "--e2e-strict",
        action="store_true",
        default=False,
        help=(
            "Fail instead of skip when required milestone deliverables or "
            "optional runtime dependencies are absent (also settable via E2E_STRICT=1)."
        ),
    )


@pytest.fixture(scope="session")
def repo_root() -> Path:
    """Return the repository root directory."""
    return Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def raw_parquet_path(repo_root: Path) -> Path:
    """Return the path to the immutable raw MCS climatology Parquet file."""
    return repo_root / "data" / "climatologia_mcs_2001_2020.parquet"


@pytest.fixture(scope="session")
def e2e_strict(request: pytest.FixtureRequest) -> bool:
    """Return True when strict E2E mode is active (--e2e-strict or E2E_STRICT=1)."""
    return bool(
        request.config.getoption("--e2e-strict")
        or os.environ.get("E2E_STRICT", "0") == "1"
    )


def _extract_env_name_from_environment_yml(env_yml: Path) -> str | None:
    """Parse conda environment name from environment.yml using stdlib only."""
    try:
        text = env_yml.read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(r"^\s*name\s*:\s*['\"]?([^'\"\s#]+)['\"]?", text, re.MULTILINE)
    return match.group(1) if match else None


@pytest.fixture(scope="session")
def e2e_python(repo_root: Path) -> str:
    """Resolve Python executable safely without ever invoking bare 'python' on PATH.

    Resolution order:
    1. E2E_PYTHON environment variable (if set and non-empty).
    2. Matching conda env from environment.yml under <conda_root>/envs/<name>/python.exe.
    3. sys.executable (never bare 'python', which Inkscape shadows on Windows PATH).
    """
    env_override = os.environ.get("E2E_PYTHON", "").strip()
    if env_override:
        return env_override

    env_yml = repo_root / "environment.yml"
    if env_yml.is_file():
        env_name = _extract_env_name_from_environment_yml(env_yml)
        if env_name:
            conda_roots = [Path.home() / "miniconda3"]
            conda_exe = os.environ.get("CONDA_EXE", "").strip()
            if conda_exe:
                conda_roots.insert(0, Path(conda_exe).resolve().parent.parent)
            for root in conda_roots:
                conda_candidates = [
                    root / "envs" / env_name / "python.exe",
                    root / "envs" / env_name / "bin" / "python",
                ]
                for candidate in conda_candidates:
                    if candidate.is_file():
                        return str(candidate)

    return sys.executable


@pytest.fixture(scope="session")
def deliverable_guard(e2e_strict: bool) -> Callable[[bool, str], None]:
    """Return guard(condition, message) that skips pre-M6 or fails under E2E_STRICT=1."""

    def _guard(condition: bool, message: str) -> None:
        if not condition:
            if e2e_strict:
                pytest.fail(
                    f"[E2E_STRICT] Missing required deliverable/dependency: {message}"
                )
            pytest.skip(f"Pending deliverable/dependency: {message}")

    return _guard
