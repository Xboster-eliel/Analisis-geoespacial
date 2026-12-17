"""Configuration loader, relative-path resolver, and deterministic RNG registry."""

from __future__ import annotations

import copy
from dataclasses import dataclass
import math
from pathlib import Path
from typing import Any

import numpy as np
import yaml


def find_project_root(start: Path | str | None = None) -> Path:
    """Locate the repository root containing ``pyproject.toml`` and ``config/analysis.yaml``.

    Parameters
    ----------
    start:
        Optional starting path. When omitted, searches upward from the current
        working directory first and falls back to the package installation location.
    """
    candidates: list[Path] = []
    if start is not None:
        base = Path(start).resolve()
        if base.is_file():
            base = base.parent
        candidates.extend([base, *base.parents])
    else:
        cwd = Path.cwd().resolve()
        candidates.extend([cwd, *cwd.parents])
        pkg_dir = Path(__file__).resolve().parent
        candidates.extend([pkg_dir, *pkg_dir.parents])

    seen: set[Path] = set()
    for directory in candidates:
        if directory in seen:
            continue
        seen.add(directory)
        if (directory / "pyproject.toml").is_file() and (
            directory / "config" / "analysis.yaml"
        ).is_file():
            return directory

    raise FileNotFoundError(
        "Could not locate project root containing 'pyproject.toml' and 'config/analysis.yaml'."
    )


@dataclass(frozen=True)
class AnalysisConfig:
    """Validated runtime configuration for ATRACKCS Part 1 point-pattern analyses."""

    project_root: Path
    config_path: Path
    project: dict[str, Any]
    raw_parquet: Path
    interim_dir: Path
    processed_dir: Path
    outputs_dir: Path
    figures_dir: Path
    tables_dir: Path
    geospatial_dir: Path
    diagnostics_dir: Path
    reports_dir: Path
    r_scripts_dir: Path
    references_dir: Path
    docs_dir: Path
    book_dir: Path
    raw_parquet_sha256: str
    raw_parquet_size_bytes: int
    expected_rows: int
    expected_cols: int
    expected_tracks: int
    allow_raw_mutation: bool
    source_crs: str
    metric_crs: str
    candidate_crs: dict[str, str]
    crs_units: str
    meters_per_unit: float
    domain_bounds_deg: dict[str, float]
    window: dict[str, Any]
    patterns: dict[str, Any]
    master_seed: int
    mc_nsim: int
    alpha: float
    seed_streams: dict[str, int]
    qc: dict[str, Any]
    quadrats: dict[str, Any]
    kde: dict[str, Any]
    second_order: dict[str, Any]
    dbscan: dict[str, Any]
    raw: dict[str, Any]

    @property
    def paths(self) -> dict[str, Path]:
        """Return all relative-resolved directory and file paths."""
        return {
            "raw_parquet": self.raw_parquet,
            "interim_dir": self.interim_dir,
            "processed_dir": self.processed_dir,
            "outputs_dir": self.outputs_dir,
            "figures_dir": self.figures_dir,
            "tables_dir": self.tables_dir,
            "geospatial_dir": self.geospatial_dir,
            "diagnostics_dir": self.diagnostics_dir,
            "reports_dir": self.reports_dir,
            "r_scripts_dir": self.r_scripts_dir,
            "references_dir": self.references_dir,
            "docs_dir": self.docs_dir,
            "book_dir": self.book_dir,
        }

    @property
    def crs(self) -> dict[str, Any]:
        """Return structured CRS contract metadata."""
        return {
            "source_crs": self.source_crs,
            "metric_crs": self.metric_crs,
            "candidates": dict(self.candidate_crs),
            "units": self.crs_units,
            "meters_per_unit": self.meters_per_unit,
            "domain_bounds_deg": dict(self.domain_bounds_deg),
        }

    @property
    def mc_sims(self) -> int:
        """Return Monte Carlo simulation count (>= 999)."""
        return self.mc_nsim

    @property
    def seeds(self) -> dict[str, Any]:
        """Return deterministic seed registry mapping."""
        return {
            "master_seed": self.master_seed,
            "streams": dict(self.seed_streams),
        }

    @property
    def kde_bandwidths_km(self) -> list[float]:
        """Return validated KDE bandwidths in kilometers."""
        return [float(bw) for bw in self.kde["bandwidths_km"]]

    @property
    def dbscan_grid(self) -> dict[str, Any]:
        """Return validated metric DBSCAN parameter grid."""
        return {
            "eps_km": [float(eps) for eps in self.dbscan["eps_km_grid"]],
            "min_samples": [int(ms) for ms in self.dbscan["min_samples_grid"]],
            "metric": str(self.dbscan["metric"]),
            "perturbation_frac": float(self.dbscan["perturbation_frac"]),
        }

    @property
    def r_grid_spec(self) -> dict[str, Any]:
        """Return radius grid specification aligned with ``second_order``."""
        grid = self.r_grid_km()
        return {
            "min_km": float(self.second_order["r_min_km"]),
            "max_km": float(self.second_order["r_max_km"]),
            "step_km": float(self.second_order["r_step_km"]),
            "n_steps": int(len(grid)),
        }

    def __post_init__(self) -> None:
        if isinstance(self.mc_nsim, bool) or not isinstance(self.mc_nsim, int) or self.mc_nsim < 999:
            raise ValueError(f"mc_sims / mc_nsim must be an int >= 999 (got {self.mc_nsim!r})")
        _require_finite_float(
            self.alpha, "alpha", min_value=0.0, min_inclusive=False, max_value=1.0, max_inclusive=False
        )
        if self.allow_raw_mutation is not False:
            raise ValueError("allow_raw_mutation must be False to protect raw data integrity")
        if not isinstance(self.raw_parquet_sha256, str) or not self.raw_parquet_sha256.strip():
            raise ValueError("data_integrity.raw_parquet_sha256 must be a non-empty string")
        _require_strict_int(
            self.raw_parquet_size_bytes, "data_integrity.raw_parquet_size_bytes", min_value=1
        )
        _require_strict_int(self.expected_rows, "data_integrity.expected_rows", min_value=1)
        _require_strict_int(self.expected_cols, "data_integrity.expected_cols", min_value=1)
        _require_strict_int(self.expected_tracks, "data_integrity.expected_tracks", min_value=1)

        self._validate_crs()
        self._validate_window()
        self._validate_patterns()
        self._validate_second_order_and_kde_dbscan()
        self._validate_cross_section_consistency()
        self._validate_quadrats_and_qc()

        if not isinstance(self.master_seed, int) or isinstance(self.master_seed, bool):
            raise ValueError(f"master_seed must be an int (got {self.master_seed!r})")
        if self.master_seed < 0:
            raise ValueError(f"master_seed must be non-negative (got {self.master_seed})")

        if not self.seed_streams:
            raise ValueError("seed_streams must not be empty")
        seen_indices: set[int] = set()
        for stream_name, idx in self.seed_streams.items():
            if not isinstance(idx, int) or isinstance(idx, bool) or idx < 0:
                raise ValueError(
                    f"Seed stream '{stream_name}' must map to a non-negative int (got {idx!r})"
                )
            if idx in seen_indices:
                raise ValueError(
                    f"Duplicate seed stream index {idx} detected for '{stream_name}'"
                )
            seen_indices.add(idx)

    def _validate_crs(self) -> None:
        if not isinstance(self.source_crs, str) or not self.source_crs.strip():
            raise ValueError("crs.source_crs must be a non-empty string")
        if not isinstance(self.metric_crs, str) or not self.metric_crs.strip():
            raise ValueError("crs.metric_crs must be a non-empty string")
        if not isinstance(self.candidate_crs, dict) or not self.candidate_crs:
            raise ValueError("crs.candidates must not be empty")
        if self.crs_units != "km":
            raise ValueError(f"crs.units must be 'km' (got {self.crs_units!r})")
        _require_finite_float(
            self.meters_per_unit, "crs.meters_per_unit", min_value=0.0, min_inclusive=False
        )
        _validate_bounds_deg(self.domain_bounds_deg, context="crs.domain_bounds_deg")

    def _validate_window(self) -> None:
        if not isinstance(self.window, dict):
            raise ValueError("window must be a mapping")
        required = {
            "method",
            "allow_auto_convex_hull",
            "domain_bounds_deg",
            "grid_resolution_deg",
            "buffer_km",
            "min_area_km2",
        }
        missing = required - set(self.window)
        if missing:
            raise ValueError(f"window config missing required keys: {sorted(missing)}")
        if self.window["allow_auto_convex_hull"] is not False:
            raise ValueError(
                "window.allow_auto_convex_hull must be False (automatic convex hull is prohibited)"
            )
        if not isinstance(self.window["method"], str) or not self.window["method"].strip():
            raise ValueError("window.method must be a non-empty string")
        _require_finite_float(
            self.window["buffer_km"], "window.buffer_km", min_value=0.0, min_inclusive=True
        )
        _require_finite_float(
            self.window["min_area_km2"], "window.min_area_km2", min_value=0.0, min_inclusive=False
        )
        _require_finite_float(
            self.window["grid_resolution_deg"],
            "window.grid_resolution_deg",
            min_value=0.0,
            min_inclusive=False,
        )
        _validate_bounds_deg(self.window["domain_bounds_deg"], context="window.domain_bounds_deg")

    def _validate_patterns(self) -> None:
        if not isinstance(self.patterns, dict):
            raise ValueError("patterns must be a mapping")
        required_patterns = {
            "P1_initiation",
            "P2_dissipation",
            "P3_max_attr",
            "P4_occupation",
            "P5_subsets",
        }
        missing = required_patterns - set(self.patterns)
        if missing:
            raise ValueError(f"patterns config missing required definitions: {sorted(missing)}")
        for pname in ("P1_initiation", "P2_dissipation", "P3_max_attr"):
            p_cfg = self.patterns[pname]
            if not isinstance(p_cfg, dict) or p_cfg.get("unique_per_track") is not True:
                raise ValueError(f"patterns.{pname}.unique_per_track must be True")
        p3 = self.patterns["P3_max_attr"]
        if not isinstance(p3.get("primary_attr"), str) or not p3["primary_attr"].strip():
            raise ValueError("patterns.P3_max_attr requires non-empty string primary_attr")
        if not isinstance(p3.get("tie_breaker"), (list, tuple)) or not p3["tie_breaker"]:
            raise ValueError("patterns.P3_max_attr requires non-empty list tie_breaker")
        p4 = self.patterns["P4_occupation"]
        if not isinstance(p4, dict) or p4.get("retain_track_id") is not True or p4.get("unique_per_track") is not False:
            raise ValueError(
                "patterns.P4_occupation must set retain_track_id=True and unique_per_track=False"
            )
        if not isinstance(p4.get("track_id_col"), str) or not p4["track_id_col"].strip():
            raise ValueError("patterns.P4_occupation requires non-empty track_id_col")
        p5 = self.patterns["P5_subsets"]
        if not isinstance(p5, dict) or not p5.get("physical_flags") or not p5.get("quantile_marks"):
            raise ValueError("patterns.P5_subsets requires non-empty physical_flags and quantile_marks")
        quantiles = p5.get("quantiles")
        if not isinstance(quantiles, list) or not quantiles:
            raise ValueError(f"patterns.P5_subsets.quantiles must be a non-empty list (got {quantiles!r})")
        for q in quantiles:
            _require_finite_float(
                q,
                "patterns.P5_subsets.quantiles[]",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=False,
            )

    def _validate_second_order_and_kde_dbscan(self) -> None:
        if not isinstance(self.second_order, dict):
            raise ValueError("second_order must be a mapping")
        for k in ("r_min_km", "r_max_km", "r_step_km"):
            if k not in self.second_order:
                raise ValueError(f"second_order missing required key '{k}'")
        r_min = _require_finite_float(
            self.second_order["r_min_km"], "second_order.r_min_km", min_value=0.0, min_inclusive=True
        )
        r_max = _require_finite_float(self.second_order["r_max_km"], "second_order.r_max_km")
        _require_finite_float(
            self.second_order["r_step_km"], "second_order.r_step_km", min_value=0.0, min_inclusive=False
        )
        if not (r_max > r_min >= 0.0):
            raise ValueError(
                f"second_order requires r_max_km > r_min_km >= 0.0 (got {r_min=}, {r_max=})"
            )

        if not isinstance(self.kde, dict):
            raise ValueError("kde must be a mapping")
        bws = self.kde.get("bandwidths_km")
        if not isinstance(bws, list) or not bws:
            raise ValueError(
                f"kde_bandwidths_km must be a non-empty list of positive values (got {bws!r})"
            )
        for bw in bws:
            _require_finite_float(
                bw, "kde_bandwidths_km[]", min_value=0.0, min_inclusive=False
            )
        if "grid_resolution_km" not in self.kde:
            raise ValueError("kde.grid_resolution_km is required and must be > 0")
        _require_finite_float(
            self.kde["grid_resolution_km"], "kde.grid_resolution_km", min_value=0.0, min_inclusive=False
        )
        if "bg_inhom_bandwidth_km" in self.kde:
            _require_finite_float(
                self.kde["bg_inhom_bandwidth_km"],
                "kde.bg_inhom_bandwidth_km",
                min_value=0.0,
                min_inclusive=False,
            )
        if "nw_tau_min_quantile" in self.kde:
            _require_finite_float(
                self.kde["nw_tau_min_quantile"],
                "kde.nw_tau_min_quantile",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=False,
            )

        if not isinstance(self.dbscan, dict):
            raise ValueError("dbscan must be a mapping")
        eps_list = self.dbscan.get("eps_km_grid")
        min_samples_list = self.dbscan.get("min_samples_grid")
        if not isinstance(eps_list, list) or not eps_list:
            raise ValueError(f"dbscan_grid.eps_km must contain positive values (got {eps_list!r})")
        for eps in eps_list:
            _require_finite_float(eps, "dbscan_grid.eps_km[]", min_value=0.0, min_inclusive=False)
        if not isinstance(min_samples_list, list) or not min_samples_list:
            raise ValueError(
                f"dbscan_grid.min_samples must contain integers >= 2 (got {min_samples_list!r})"
            )
        for ms in min_samples_list:
            _require_strict_int(ms, "dbscan_grid.min_samples[]", min_value=2)
        if not isinstance(self.dbscan.get("metric"), str) or not self.dbscan["metric"].strip():
            raise ValueError("dbscan.metric must be a non-empty string")
        if "perturbation_frac" not in self.dbscan:
            raise ValueError("dbscan_grid.perturbation_frac is required")
        _require_finite_float(
            self.dbscan["perturbation_frac"],
            "dbscan_grid.perturbation_frac",
            min_value=0.0,
            min_inclusive=True,
            max_value=1.0,
            max_inclusive=False,
        )

    def _validate_cross_section_consistency(self) -> None:
        win_bounds = self.window["domain_bounds_deg"]
        for key in ("lon_min", "lon_max", "lat_min", "lat_max"):
            if float(win_bounds[key]) != float(self.domain_bounds_deg[key]):
                raise ValueError(
                    f"Conflicting {key} between window.domain_bounds_deg "
                    f"({win_bounds[key]}) and crs.domain_bounds_deg ({self.domain_bounds_deg[key]})"
                )
        win_res = float(self.window["grid_resolution_deg"])
        if "grid_resolution_deg" in self.domain_bounds_deg:
            crs_res = float(self.domain_bounds_deg["grid_resolution_deg"])
            if win_res != crs_res:
                raise ValueError(
                    f"Conflicting grid_resolution_deg between window.grid_resolution_deg ({win_res}) "
                    f"and crs.domain_bounds_deg.grid_resolution_deg ({crs_res})"
                )
        if "grid_resolution_deg" in win_bounds:
            wb_res = float(win_bounds["grid_resolution_deg"])
            if wb_res != win_res:
                raise ValueError(
                    f"Conflicting grid_resolution_deg between window.domain_bounds_deg ({wb_res}) "
                    f"and window.grid_resolution_deg ({win_res})"
                )

        if not isinstance(self.qc, dict):
            raise ValueError("qc must be a mapping")
        p3 = self.patterns["P3_max_attr"]
        if "p3_primary_attr" in self.qc and self.qc["p3_primary_attr"] != p3["primary_attr"]:
            raise ValueError(
                f"Conflicting qc.p3_primary_attr ({self.qc['p3_primary_attr']!r}) "
                f"and patterns.P3_max_attr.primary_attr ({p3['primary_attr']!r})"
            )
        if "p3_tie_break" in self.qc:
            qc_tie = self.qc["p3_tie_break"]
            p3_tie = p3["tie_breaker"]
            if not isinstance(qc_tie, (list, tuple)) or [
                list(pair) if isinstance(pair, (list, tuple)) else pair for pair in qc_tie
            ] != [
                list(pair) if isinstance(pair, (list, tuple)) else pair for pair in p3_tie
            ]:
                raise ValueError(
                    f"Conflicting qc.p3_tie_break ({qc_tie!r}) "
                    f"and patterns.P3_max_attr.tie_breaker ({p3_tie!r})"
                )

    def _validate_quadrats_and_qc(self) -> None:
        if not isinstance(self.quadrats, dict):
            raise ValueError("quadrats must be a mapping")
        for list_key in ("square_sizes_km", "hex_spacings_km"):
            if list_key in self.quadrats:
                vals = self.quadrats[list_key]
                if not isinstance(vals, list) or not vals:
                    raise ValueError(f"quadrats.{list_key} must be a non-empty list")
                for v in vals:
                    _require_finite_float(v, f"quadrats.{list_key}[]", min_value=0.0, min_inclusive=False)
        if "min_cell_area_fraction" in self.quadrats:
            _require_finite_float(
                self.quadrats["min_cell_area_fraction"],
                "quadrats.min_cell_area_fraction",
                min_value=0.0,
                min_inclusive=True,
                max_value=1.0,
                max_inclusive=False,
            )
        if "mc_fallback_expected_threshold" in self.quadrats:
            _require_finite_float(
                self.quadrats["mc_fallback_expected_threshold"],
                "quadrats.mc_fallback_expected_threshold",
                min_value=0.0,
                min_inclusive=False,
            )
        if "mc_fallback_pct_cells" in self.quadrats:
            _require_finite_float(
                self.quadrats["mc_fallback_pct_cells"],
                "quadrats.mc_fallback_pct_cells",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=False,
            )
        for qc_nonneg in ("min_area_tb_km2", "min_precip_mm_h", "domain_edge_tol_deg"):
            if qc_nonneg in self.qc:
                _require_finite_float(
                    self.qc[qc_nonneg], f"qc.{qc_nonneg}", min_value=0.0, min_inclusive=True
                )
        for qc_pos in ("pp_10rate_threshold_mm_h", "vol_rel_tol", "expected_cadence_hours"):
            if qc_pos in self.qc:
                _require_finite_float(
                    self.qc[qc_pos], f"qc.{qc_pos}", min_value=0.0, min_inclusive=False
                )
        if "max_hvy_prec_frac" in self.qc:
            _require_finite_float(
                self.qc["max_hvy_prec_frac"],
                "qc.max_hvy_prec_frac",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=True,
            )

    def r_grid_km(self) -> np.ndarray:
        """Return the evaluation radius grid in kilometers."""
        r_min = float(self.second_order["r_min_km"])
        r_max = float(self.second_order["r_max_km"])
        r_step = float(self.second_order["r_step_km"])
        return np.arange(r_min, r_max + 0.5 * r_step, r_step, dtype=np.float64)

    def get_seed_sequence(self, name: str) -> np.random.SeedSequence:
        """Return an independent, deterministic SeedSequence for a registered stream."""
        if name not in self.seed_streams:
            raise KeyError(
                f"Unknown seed stream '{name}'. Available: {sorted(self.seed_streams)}"
            )
        return np.random.SeedSequence([self.master_seed, self.seed_streams[name]])

    def get_rng(self, name: str) -> np.random.Generator:
        """Return a deterministic NumPy Generator for a registered stream."""
        return np.random.default_rng(self.get_seed_sequence(name))

    def get_r_seed(self, name: str) -> int:
        """Return a deterministic positive 31-bit integer seed safe for R ``set.seed()``."""
        raw_word = int(self.get_seed_sequence(name).generate_state(1, dtype=np.uint32)[0])
        return (raw_word % 2_147_483_646) + 1


def _require_strict_int(value: Any, name: str, *, min_value: int | None = None) -> int:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an int (got {value!r})")
    val = int(value)
    if min_value is not None and val < min_value:
        raise ValueError(f"{name} must be >= {min_value} (got {val})")
    return val


def _require_finite_float(
    value: Any,
    name: str,
    *,
    min_value: float | None = None,
    min_inclusive: bool = True,
    max_value: float | None = None,
    max_inclusive: bool = True,
) -> float:
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise ValueError(
            f"{name} must be a finite number, not {type(value).__name__} (got {value!r})"
        )
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"{name} must be finite (got {value!r})")
    if min_value is not None:
        if (min_inclusive and val < min_value) or (not min_inclusive and val <= min_value):
            op = ">=" if min_inclusive else ">"
            raise ValueError(f"{name} must be {op} {min_value} (got {val})")
    if max_value is not None:
        if (max_inclusive and val > max_value) or (not max_inclusive and val >= max_value):
            op = "<=" if max_inclusive else "<"
            raise ValueError(f"{name} must be {op} {max_value} (got {val})")
    return val


def _validate_bounds_deg(bounds: Any, context: str) -> None:
    if not isinstance(bounds, dict):
        raise ValueError(f"{context} must be a mapping")
    required = {"lon_min", "lon_max", "lat_min", "lat_max"}
    missing = required - set(bounds)
    if missing:
        raise ValueError(f"{context} missing required keys: {sorted(missing)}")
    lon_min = _require_finite_float(bounds["lon_min"], f"{context}.lon_min")
    lon_max = _require_finite_float(bounds["lon_max"], f"{context}.lon_max")
    lat_min = _require_finite_float(bounds["lat_min"], f"{context}.lat_min")
    lat_max = _require_finite_float(bounds["lat_max"], f"{context}.lat_max")
    if not (-180.0 <= lon_min < lon_max <= 180.0):
        raise ValueError(f"{context} invalid longitude bounds: [{lon_min}, {lon_max}]")
    if not (-90.0 <= lat_min < lat_max <= 90.0):
        raise ValueError(f"{context} invalid latitude bounds: [{lat_min}, {lat_max}]")
    if "grid_resolution_deg" in bounds:
        _require_finite_float(
            bounds["grid_resolution_deg"],
            f"{context}.grid_resolution_deg",
            min_value=0.0,
            min_inclusive=False,
        )


def _resolve_relative_path(root: Path, raw_value: str, key: str) -> Path:
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise ValueError(f"Configured path '{key}' must be a non-empty relative path string")
    if "\x00" in raw_value:
        raise ValueError(f"Configured path '{key}' contains an embedded null byte")
    candidate = Path(raw_value)
    if candidate.is_absolute() or candidate.drive or candidate.root:
        raise ValueError(
            f"Configured path '{key}' must be a pure relative path without drive or root, got '{raw_value}'"
        )
    root_resolved = root.resolve()
    resolved = (root_resolved / candidate).resolve()
    if not resolved.is_relative_to(root_resolved):
        raise ValueError(f"Configured path '{key}' escapes project root: '{raw_value}'")
    if resolved == root_resolved:
        raise ValueError(
            f"Configured path '{key}' must point inside project root, not project root itself: '{raw_value}'"
        )
    return resolved


def _validate_seed_streams_mapping(streams: Any, context: str) -> dict[str, int]:
    if not isinstance(streams, dict) or not streams:
        raise ValueError(f"{context} must be a non-empty mapping")
    seen_indices: set[int] = set()
    validated: dict[str, int] = {}
    for stream_name, idx in streams.items():
        if isinstance(idx, bool) or not isinstance(idx, int) or idx < 0:
            raise ValueError(
                f"Seed stream '{stream_name}' in {context} must map to a non-negative int (got {idx!r})"
            )
        if idx in seen_indices:
            raise ValueError(
                f"Duplicate seed stream index {idx} detected for '{stream_name}' in {context}"
            )
        seen_indices.add(idx)
        validated[str(stream_name)] = idx
    return validated


def load_config(
    path: Path | str = "config/analysis.yaml",
    project_root: Path | str | None = None,
) -> AnalysisConfig:
    """Load and validate ``config/analysis.yaml`` using relative paths from project root."""
    root = Path(project_root).resolve() if project_root is not None else find_project_root()
    cfg_path = Path(path)
    if not cfg_path.is_absolute():
        cfg_path = (root / cfg_path).resolve()
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected mapping at root of {cfg_path}")

    paths_cfg = dict(data["paths"])
    for key in ("raw_parquet", "interim_dir", "processed_dir", "outputs_dir"):
        if key in data and key in paths_cfg and str(data[key]) != str(paths_cfg[key]):
            raise ValueError(f"Conflicting top-level '{key}' and 'paths.{key}'")

    integrity_cfg = data["data_integrity"]
    crs_cfg = data["crs"]
    window_cfg = copy.deepcopy(data["window"])
    patterns_cfg = copy.deepcopy(data["patterns"])

    random_cfg = copy.deepcopy(data.get("random", {}))
    seeds_cfg = data.get("seeds")

    # Validate mc_sims / random.mc_nsim (both supported and reconciled if both present)
    mc_candidates: list[int] = []
    if "mc_nsim" in random_cfg:
        mc_nsim_val = random_cfg["mc_nsim"]
        if isinstance(mc_nsim_val, bool) or not isinstance(mc_nsim_val, int) or mc_nsim_val < 999:
            raise ValueError(f"random.mc_nsim must be >= 999 (got {mc_nsim_val!r})")
        mc_candidates.append(mc_nsim_val)
    if "mc_sims" in data:
        mc_sims_val = data["mc_sims"]
        if isinstance(mc_sims_val, bool) or not isinstance(mc_sims_val, int) or mc_sims_val < 999:
            raise ValueError(f"mc_sims must be >= 999 (got {mc_sims_val!r})")
        mc_candidates.append(mc_sims_val)
    if not mc_candidates:
        raise ValueError("Configuration must define 'mc_sims' or 'random.mc_nsim' (>= 999)")
    if len(set(mc_candidates)) > 1:
        raise ValueError(
            f"Conflicting mc_sims ({data.get('mc_sims')}) and random.mc_nsim ({random_cfg.get('mc_nsim')})"
        )
    mc_nsim = mc_candidates[0]

    # Validate master_seed & seed streams from random and/or seeds
    master_candidates: list[int] = []
    stream_candidates: list[dict[str, int]] = []
    if "master_seed" in random_cfg:
        ms = random_cfg["master_seed"]
        if isinstance(ms, bool) or not isinstance(ms, int) or ms < 0:
            raise ValueError(f"random.master_seed must be a non-negative int (got {ms!r})")
        master_candidates.append(ms)
    if "streams" in random_cfg:
        stream_candidates.append(
            _validate_seed_streams_mapping(random_cfg["streams"], "random.streams")
        )
    if seeds_cfg is not None:
        if not isinstance(seeds_cfg, dict):
            raise ValueError("seeds must be a mapping")
        if "streams" in seeds_cfg or "master_seed" in seeds_cfg:
            if "master_seed" in seeds_cfg:
                ms = seeds_cfg["master_seed"]
                if isinstance(ms, bool) or not isinstance(ms, int) or ms < 0:
                    raise ValueError(f"seeds.master_seed must be a non-negative int (got {ms!r})")
                master_candidates.append(ms)
            if "streams" in seeds_cfg:
                stream_candidates.append(
                    _validate_seed_streams_mapping(seeds_cfg["streams"], "seeds.streams")
                )
        else:
            stream_candidates.append(_validate_seed_streams_mapping(seeds_cfg, "seeds"))

    if not master_candidates:
        raise ValueError("Configuration must define 'seeds.master_seed' or 'random.master_seed'")
    if len(set(master_candidates)) > 1:
        raise ValueError("Conflicting master_seed values between 'seeds' and 'random'")
    master_seed = master_candidates[0]

    if not stream_candidates:
        raise ValueError("Configuration must define 'seeds.streams' or 'random.streams'")
    if len(stream_candidates) > 1 and stream_candidates[0] != stream_candidates[1]:
        raise ValueError("Conflicting stream definitions between 'seeds' and 'random.streams'")
    seed_streams = stream_candidates[0]

    alpha_candidates: list[float] = []
    if "alpha" in random_cfg:
        alpha_candidates.append(
            _require_finite_float(
                random_cfg["alpha"],
                "random.alpha",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=False,
            )
        )
    if "alpha" in data:
        alpha_candidates.append(
            _require_finite_float(
                data["alpha"],
                "alpha",
                min_value=0.0,
                min_inclusive=False,
                max_value=1.0,
                max_inclusive=False,
            )
        )
    if len(set(alpha_candidates)) > 1:
        raise ValueError(
            f"Conflicting alpha ({data.get('alpha')}) and random.alpha ({random_cfg.get('alpha')})"
        )
    alpha = alpha_candidates[0] if alpha_candidates else 0.05

    # Validate and reconcile kde / kde_bandwidths_km
    kde_cfg = copy.deepcopy(data["kde"])
    if not isinstance(kde_cfg, dict):
        raise ValueError("kde must be a mapping")
    if "kde_bandwidths_km" in data:
        raw_top_bws = data["kde_bandwidths_km"]
        if not isinstance(raw_top_bws, list) or not raw_top_bws:
            raise ValueError(
                f"kde_bandwidths_km must be a non-empty list of positive values (got {raw_top_bws!r})"
            )
        top_bws = [
            _require_finite_float(x, "kde_bandwidths_km[]", min_value=0.0, min_inclusive=False)
            for x in raw_top_bws
        ]
        if "bandwidths_km" in kde_cfg:
            raw_nested_bws = kde_cfg["bandwidths_km"]
            if not isinstance(raw_nested_bws, list) or not raw_nested_bws:
                raise ValueError(
                    f"kde.bandwidths_km must be a non-empty list of positive values (got {raw_nested_bws!r})"
                )
            nested_bws = [
                _require_finite_float(x, "kde.bandwidths_km[]", min_value=0.0, min_inclusive=False)
                for x in raw_nested_bws
            ]
            if top_bws != nested_bws:
                raise ValueError(
                    f"Conflicting kde_bandwidths_km ({top_bws}) and kde.bandwidths_km ({nested_bws})"
                )
        else:
            kde_cfg["bandwidths_km"] = top_bws

    # Validate and reconcile second_order / r_grid_km
    second_order_cfg = copy.deepcopy(data["second_order"])
    if not isinstance(second_order_cfg, dict):
        raise ValueError("second_order must be a mapping")
    for k in ("r_min_km", "r_max_km", "r_step_km"):
        if k not in second_order_cfg:
            raise ValueError(f"second_order missing required key '{k}'")
    so_r_min = _require_finite_float(
        second_order_cfg["r_min_km"], "second_order.r_min_km", min_value=0.0, min_inclusive=True
    )
    so_r_max = _require_finite_float(second_order_cfg["r_max_km"], "second_order.r_max_km")
    so_r_step = _require_finite_float(
        second_order_cfg["r_step_km"], "second_order.r_step_km", min_value=0.0, min_inclusive=False
    )
    if not (so_r_max > so_r_min >= 0.0):
        raise ValueError(
            f"second_order requires r_max_km > r_min_km >= 0.0 (got r_min={so_r_min}, r_max={so_r_max})"
        )
    if "r_grid_km" in data:
        r_spec = data["r_grid_km"]
        if not isinstance(r_spec, dict):
            raise ValueError("r_grid_km must be a mapping with min_km, max_km, step_km")
        for k in ("min_km", "max_km", "step_km"):
            if k not in r_spec:
                raise ValueError(f"r_grid_km missing required key '{k}'")
        r_min_spec = _require_finite_float(
            r_spec["min_km"], "r_grid_km.min_km", min_value=0.0, min_inclusive=True
        )
        r_max_spec = _require_finite_float(r_spec["max_km"], "r_grid_km.max_km")
        r_step_spec = _require_finite_float(
            r_spec["step_km"], "r_grid_km.step_km", min_value=0.0, min_inclusive=False
        )
        if r_min_spec != so_r_min or r_max_spec != so_r_max or r_step_spec != so_r_step:
            raise ValueError("Conflicting r_grid_km and second_order radius bounds")
        expected_n = len(
            np.arange(r_min_spec, r_max_spec + 0.5 * r_step_spec, r_step_spec, dtype=np.float64)
        )
        if "n_steps" in r_spec:
            n_steps = _require_strict_int(r_spec["n_steps"], "r_grid_km.n_steps", min_value=1)
            if n_steps != expected_n:
                raise ValueError(
                    f"r_grid_km.n_steps ({n_steps}) does not match grid length ({expected_n})"
                )

    # Validate and reconcile dbscan / dbscan_grid
    dbscan_cfg = copy.deepcopy(data["dbscan"])
    if not isinstance(dbscan_cfg, dict):
        raise ValueError("dbscan must be a mapping")
    if "dbscan_grid" in data:
        dg = data["dbscan_grid"]
        if not isinstance(dg, dict):
            raise ValueError("dbscan_grid must be a mapping")
        raw_dg_eps = dg.get("eps_km")
        raw_db_eps = dbscan_cfg.get("eps_km_grid")
        if not isinstance(raw_dg_eps, list) or not raw_dg_eps:
            raise ValueError(f"dbscan_grid.eps_km must contain positive values (got {raw_dg_eps!r})")
        if not isinstance(raw_db_eps, list) or not raw_db_eps:
            raise ValueError(f"dbscan.eps_km_grid must contain positive values (got {raw_db_eps!r})")
        dg_eps = [
            _require_finite_float(x, "dbscan_grid.eps_km[]", min_value=0.0, min_inclusive=False)
            for x in raw_dg_eps
        ]
        db_eps = [
            _require_finite_float(x, "dbscan.eps_km_grid[]", min_value=0.0, min_inclusive=False)
            for x in raw_db_eps
        ]
        if dg_eps != db_eps:
            raise ValueError("Conflicting dbscan_grid.eps_km and dbscan.eps_km_grid")

        raw_dg_ms = dg.get("min_samples")
        raw_db_ms = dbscan_cfg.get("min_samples_grid")
        if not isinstance(raw_dg_ms, list) or not raw_dg_ms:
            raise ValueError(
                f"dbscan_grid.min_samples must contain integers >= 2 (got {raw_dg_ms!r})"
            )
        if not isinstance(raw_db_ms, list) or not raw_db_ms:
            raise ValueError(
                f"dbscan.min_samples_grid must contain integers >= 2 (got {raw_db_ms!r})"
            )
        dg_ms = [_require_strict_int(x, "dbscan_grid.min_samples[]", min_value=2) for x in raw_dg_ms]
        db_ms = [_require_strict_int(x, "dbscan.min_samples_grid[]", min_value=2) for x in raw_db_ms]
        if dg_ms != db_ms:
            raise ValueError("Conflicting dbscan_grid.min_samples and dbscan.min_samples_grid")

        if not isinstance(dbscan_cfg.get("metric"), str) or not dbscan_cfg["metric"].strip():
            raise ValueError("dbscan.metric must be a non-empty string")
        if "metric" in dg:
            if not isinstance(dg["metric"], str) or not dg["metric"].strip():
                raise ValueError("dbscan_grid.metric must be a non-empty string")
            if dg["metric"] != dbscan_cfg["metric"]:
                raise ValueError("Conflicting dbscan_grid.metric and dbscan.metric")

        if "perturbation_frac" in dg:
            if "perturbation_frac" not in dbscan_cfg:
                raise ValueError("dbscan.perturbation_frac is required")
            dg_pert = _require_finite_float(
                dg["perturbation_frac"],
                "dbscan_grid.perturbation_frac",
                min_value=0.0,
                min_inclusive=True,
                max_value=1.0,
                max_inclusive=False,
            )
            db_pert = _require_finite_float(
                dbscan_cfg["perturbation_frac"],
                "dbscan.perturbation_frac",
                min_value=0.0,
                min_inclusive=True,
                max_value=1.0,
                max_inclusive=False,
            )
            if dg_pert != db_pert:
                raise ValueError(
                    "Conflicting dbscan_grid.perturbation_frac and dbscan.perturbation_frac"
                )

    raw_sha256 = integrity_cfg.get("raw_parquet_sha256")
    if not isinstance(raw_sha256, str) or not raw_sha256.strip():
        raise ValueError("data_integrity.raw_parquet_sha256 must be a non-empty string")
    raw_parquet_size_bytes = _require_strict_int(
        integrity_cfg.get("raw_parquet_size_bytes"),
        "data_integrity.raw_parquet_size_bytes",
        min_value=1,
    )
    expected_rows = _require_strict_int(
        integrity_cfg.get("expected_rows"), "data_integrity.expected_rows", min_value=1
    )
    expected_cols = _require_strict_int(
        integrity_cfg.get("expected_cols"), "data_integrity.expected_cols", min_value=1
    )
    expected_tracks = _require_strict_int(
        integrity_cfg.get("expected_tracks"), "data_integrity.expected_tracks", min_value=1
    )
    meters_per_unit = _require_finite_float(
        crs_cfg["meters_per_unit"], "crs.meters_per_unit", min_value=0.0, min_inclusive=False
    )
    _validate_bounds_deg(crs_cfg["domain_bounds_deg"], context="crs.domain_bounds_deg")

    return AnalysisConfig(
        project_root=root,
        config_path=cfg_path,
        project=copy.deepcopy(data["project"]),
        raw_parquet=_resolve_relative_path(root, paths_cfg["raw_parquet"], "raw_parquet"),
        interim_dir=_resolve_relative_path(root, paths_cfg["interim_dir"], "interim_dir"),
        processed_dir=_resolve_relative_path(root, paths_cfg["processed_dir"], "processed_dir"),
        outputs_dir=_resolve_relative_path(root, paths_cfg["outputs_dir"], "outputs_dir"),
        figures_dir=_resolve_relative_path(root, paths_cfg["figures_dir"], "figures_dir"),
        tables_dir=_resolve_relative_path(root, paths_cfg["tables_dir"], "tables_dir"),
        geospatial_dir=_resolve_relative_path(root, paths_cfg["geospatial_dir"], "geospatial_dir"),
        diagnostics_dir=_resolve_relative_path(root, paths_cfg["diagnostics_dir"], "diagnostics_dir"),
        reports_dir=_resolve_relative_path(root, paths_cfg["reports_dir"], "reports_dir"),
        r_scripts_dir=_resolve_relative_path(root, paths_cfg["r_scripts_dir"], "r_scripts_dir"),
        references_dir=_resolve_relative_path(root, paths_cfg["references_dir"], "references_dir"),
        docs_dir=_resolve_relative_path(root, paths_cfg["docs_dir"], "docs_dir"),
        book_dir=_resolve_relative_path(root, paths_cfg["book_dir"], "book_dir"),
        raw_parquet_sha256=raw_sha256.lower(),
        raw_parquet_size_bytes=raw_parquet_size_bytes,
        expected_rows=expected_rows,
        expected_cols=expected_cols,
        expected_tracks=expected_tracks,
        allow_raw_mutation=integrity_cfg["allow_raw_mutation"],
        source_crs=str(crs_cfg["source_crs"]),
        metric_crs=str(crs_cfg["metric_crs"]),
        candidate_crs={str(k): str(v) for k, v in crs_cfg["candidates"].items()},
        crs_units=str(crs_cfg["units"]),
        meters_per_unit=meters_per_unit,
        domain_bounds_deg={str(k): float(v) for k, v in crs_cfg["domain_bounds_deg"].items()},
        window=window_cfg,
        patterns=patterns_cfg,
        master_seed=master_seed,
        mc_nsim=mc_nsim,
        alpha=alpha,
        seed_streams=seed_streams,
        qc=copy.deepcopy(data["qc"]),
        quadrats=copy.deepcopy(data["quadrats"]),
        kde=kde_cfg,
        second_order=second_order_cfg,
        dbscan=dbscan_cfg,
        raw=copy.deepcopy(data),
    )
