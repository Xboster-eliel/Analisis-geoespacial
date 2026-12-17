"""Unit and integrity tests for point_patterns.config and raw dataset immutability."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
from typing import Any

import numpy as np
import pytest
import yaml

from point_patterns.config import find_project_root, load_config


@pytest.mark.unit
def test_find_project_root_from_repo_and_subdir(monkeypatch: pytest.MonkeyPatch) -> None:
    root = find_project_root()
    assert (root / "pyproject.toml").is_file()
    assert (root / "config" / "analysis.yaml").is_file()

    monkeypatch.chdir(root / "config")
    assert find_project_root() == root
    assert find_project_root(root / "src" / "point_patterns") == root


@pytest.mark.unit
def test_load_config_from_arbitrary_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected_root = find_project_root()
    monkeypatch.chdir(tmp_path)

    cfg = load_config()
    assert cfg.project_root == expected_root
    assert cfg.raw_parquet.is_absolute()
    assert cfg.raw_parquet.is_file()

    for directory in (
        cfg.interim_dir,
        cfg.processed_dir,
        cfg.outputs_dir,
        cfg.figures_dir,
        cfg.tables_dir,
        cfg.geospatial_dir,
        cfg.diagnostics_dir,
        cfg.reports_dir,
        cfg.r_scripts_dir,
        cfg.references_dir,
        cfg.docs_dir,
        cfg.book_dir,
    ):
        assert directory.is_absolute()
        assert directory.is_relative_to(cfg.project_root)

    r_grid = cfg.r_grid_km()
    assert len(r_grid) == 61
    assert np.isclose(r_grid[0], 0.0)
    assert np.isclose(r_grid[-1], 120.0)


@pytest.mark.unit
def test_seed_sequence_determinism_and_independence() -> None:
    cfg = load_config()
    draw_a = cfg.get_rng("second_order_mc").random(5)
    draw_b = cfg.get_rng("second_order_mc").random(5)
    draw_other = cfg.get_rng("quadrats_mc").random(5)

    assert np.array_equal(draw_a, draw_b)
    assert not np.array_equal(draw_a, draw_other)

    with pytest.raises(KeyError):
        cfg.get_rng("unregistered_stream")


@pytest.mark.unit
def test_get_r_seed_determinism_and_32bit_bounds() -> None:
    cfg = load_config()
    s1 = cfg.get_r_seed("second_order_mc")
    s2 = cfg.get_r_seed("second_order_mc")
    s_other = cfg.get_r_seed("marked_rlabel")

    assert s1 == s2
    assert s1 != s_other
    assert 1 <= s1 <= 2_147_483_647
    assert 1 <= s_other <= 2_147_483_647


@pytest.mark.unit
def test_rejects_mc_nsim_below_999(tmp_path: Path) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["random"]["mc_nsim"] = 998

    bad_cfg = tmp_path / "bad_mc.yaml"
    bad_cfg.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="999"):
        load_config(path=bad_cfg, project_root=cfg.project_root)


@pytest.mark.unit
def test_rejects_duplicate_stream_indices(tmp_path: Path) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["random"]["streams"]["marked_rlabel"] = raw_yaml["random"]["streams"]["quadrats_mc"]

    bad_cfg = tmp_path / "bad_streams.yaml"
    bad_cfg.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate"):
        load_config(path=bad_cfg, project_root=cfg.project_root)


@pytest.mark.integration
def test_raw_parquet_immutability_sha256() -> None:
    cfg = load_config()
    assert cfg.allow_raw_mutation is False
    assert cfg.raw_parquet.is_file()
    assert cfg.raw_parquet.stat().st_size == cfg.raw_parquet_size_bytes

    with cfg.raw_parquet.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()
    assert digest == cfg.raw_parquet_sha256


@pytest.mark.unit
def test_interface_contract_attributes_and_yaml_sections() -> None:
    cfg = load_config()

    # Path contract
    assert cfg.paths["raw_parquet"] == cfg.raw_parquet
    assert cfg.paths["interim_dir"] == cfg.interim_dir
    assert cfg.paths["processed_dir"] == cfg.processed_dir
    assert cfg.paths["outputs_dir"] == cfg.outputs_dir

    # CRS contract
    assert cfg.crs["source_crs"] == "EPSG:4326"
    assert cfg.crs["metric_crs"] == cfg.metric_crs
    assert cfg.crs["units"] == "km"
    assert "epsg_9377" in cfg.crs["candidates"]

    # Window contract (non-convex-hull policy)
    assert cfg.window["method"] == "effective_coverage_boundary"
    assert cfg.window["allow_auto_convex_hull"] is False
    assert cfg.window["buffer_km"] == 0.0
    assert cfg.window["grid_resolution_deg"] == pytest.approx(0.1)
    assert cfg.window["min_area_km2"] > 0.0

    # Patterns contract (P1..P5)
    assert set(cfg.patterns) >= {
        "P1_initiation",
        "P2_dissipation",
        "P3_max_attr",
        "P4_occupation",
        "P5_subsets",
    }
    assert cfg.patterns["P1_initiation"]["unique_per_track"] is True
    assert cfg.patterns["P2_dissipation"]["unique_per_track"] is True
    assert cfg.patterns["P3_max_attr"]["unique_per_track"] is True
    assert cfg.patterns["P3_max_attr"]["primary_attr"] == "max_pp"
    assert len(cfg.patterns["P3_max_attr"]["tie_breaker"]) >= 2
    assert cfg.patterns["P4_occupation"]["retain_track_id"] is True
    assert cfg.patterns["P4_occupation"]["unique_per_track"] is False
    assert cfg.patterns["P5_subsets"]["physical_flags"]
    assert cfg.patterns["P5_subsets"]["quantile_marks"]

    # Simulation, seed, and grid contracts
    assert cfg.mc_sims >= 999
    assert cfg.mc_sims == cfg.mc_nsim
    assert cfg.seeds["master_seed"] == cfg.master_seed
    assert cfg.seeds["streams"] == cfg.seed_streams
    assert cfg.r_grid_spec["n_steps"] == len(cfg.r_grid_km()) == 61
    assert cfg.kde_bandwidths_km == [15.0, 25.0, 40.0, 60.0]
    assert cfg.dbscan_grid["eps_km"] == [15.0, 25.0, 35.0, 50.0, 75.0, 100.0]
    assert cfg.dbscan_grid["min_samples"] == [4, 5, 8, 10, 15]
    assert cfg.dbscan_grid["metric"] == "euclidean"


@pytest.mark.unit
def test_rejects_auto_convex_hull_in_window(tmp_path: Path) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["window"]["allow_auto_convex_hull"] = True

    bad_cfg = tmp_path / "bad_window.yaml"
    bad_cfg.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="allow_auto_convex_hull"):
        load_config(path=bad_cfg, project_root=cfg.project_root)


@pytest.mark.unit
def test_rejects_invalid_pattern_contract(tmp_path: Path) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["patterns"]["P4_occupation"]["retain_track_id"] = False

    bad_cfg = tmp_path / "bad_patterns.yaml"
    bad_cfg.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="retain_track_id"):
        load_config(path=bad_cfg, project_root=cfg.project_root)


@pytest.mark.unit
def test_rejects_top_level_mc_sims_below_999_and_duplicate_seeds(tmp_path: Path) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["mc_sims"] = 500

    bad_mc = tmp_path / "bad_mc_sims.yaml"
    bad_mc.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="999"):
        load_config(path=bad_mc, project_root=cfg.project_root)

    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["seeds"]["streams"]["marked_rlabel"] = raw_yaml["seeds"]["streams"]["quadrats_mc"]
    bad_seeds = tmp_path / "bad_seeds.yaml"
    bad_seeds.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_config(path=bad_seeds, project_root=cfg.project_root)


@pytest.mark.unit
def test_rejects_absolute_or_escaping_paths_and_grid_mismatch(tmp_path: Path) -> None:
    cfg = load_config()

    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["paths"]["interim_dir"] = str(tmp_path)
    bad_abs = tmp_path / "bad_abs.yaml"
    bad_abs.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="relative"):
        load_config(path=bad_abs, project_root=cfg.project_root)

    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["paths"]["interim_dir"] = "../../outside"
    bad_escape = tmp_path / "bad_escape.yaml"
    bad_escape.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes project root"):
        load_config(path=bad_escape, project_root=cfg.project_root)

    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["r_grid_km"]["max_km"] = 100.0
    bad_grid = tmp_path / "bad_grid.yaml"
    bad_grid.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting r_grid_km"):
        load_config(path=bad_grid, project_root=cfg.project_root)


@pytest.mark.unit
@pytest.mark.parametrize("bad_val", [True, 1, 0, None, "", "false", "true"])
def test_rejects_non_boolean_and_true_allow_raw_mutation(tmp_path: Path, bad_val: Any) -> None:
    cfg = load_config()
    raw_yaml = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_yaml["data_integrity"]["allow_raw_mutation"] = bad_val

    bad_cfg = tmp_path / "bad_mut.yaml"
    bad_cfg.write_text(yaml.safe_dump(raw_yaml, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="allow_raw_mutation"):
        load_config(path=bad_cfg, project_root=cfg.project_root)


@pytest.mark.unit
def test_rejects_cross_section_contradictions(tmp_path: Path) -> None:
    cfg = load_config()
    base = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))

    # Case A: window.domain_bounds_deg vs crs.domain_bounds_deg
    raw_a = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_a["window"]["domain_bounds_deg"]["lon_min"] = -80.0
    f_a = tmp_path / "case_a.yaml"
    f_a.write_text(yaml.safe_dump(raw_a, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting lon_min"):
        load_config(path=f_a, project_root=cfg.project_root)

    # Case B: window.grid_resolution_deg vs crs.domain_bounds_deg.grid_resolution_deg
    raw_b = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_b["window"]["grid_resolution_deg"] = 0.25
    f_b = tmp_path / "case_b.yaml"
    f_b.write_text(yaml.safe_dump(raw_b, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting grid_resolution_deg"):
        load_config(path=f_b, project_root=cfg.project_root)

    # Case C: qc.p3_primary_attr vs patterns.P3_max_attr.primary_attr
    raw_c = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_c["qc"]["p3_primary_attr"] = "area_tb"
    f_c = tmp_path / "case_c.yaml"
    f_c.write_text(yaml.safe_dump(raw_c, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting qc.p3_primary_attr"):
        load_config(path=f_c, project_root=cfg.project_root)

    # Case D: qc.p3_tie_break vs patterns.P3_max_attr.tie_breaker
    raw_d = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_d["qc"]["p3_tie_break"] = [["max_pp", "desc"], ["time", "asc"]]
    f_d = tmp_path / "case_d.yaml"
    f_d.write_text(yaml.safe_dump(raw_d, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting qc.p3_tie_break"):
        load_config(path=f_d, project_root=cfg.project_root)

    # Case E: top-level alpha contradicting random.alpha
    raw_e = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_e["alpha"] = 0.01
    f_e = tmp_path / "case_e.yaml"
    f_e.write_text(yaml.safe_dump(raw_e, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="Conflicting alpha"):
        load_config(path=f_e, project_root=cfg.project_root)

    # Case F: consistent top-level alpha succeeds
    base["alpha"] = 0.05
    f_f = tmp_path / "case_f.yaml"
    f_f.write_text(yaml.safe_dump(base, sort_keys=False), encoding="utf-8")
    loaded_f = load_config(path=f_f, project_root=cfg.project_root)
    assert loaded_f.alpha == 0.05


@pytest.mark.unit
def test_rejects_drive_relative_root_relative_dot_and_junction_paths(tmp_path: Path) -> None:
    cfg = load_config()

    if os.name == "nt":
        raw_drv = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
        raw_drv["paths"]["processed_dir"] = "C:bad_relative"
        f_drv = tmp_path / "bad_drv.yaml"
        f_drv.write_text(yaml.safe_dump(raw_drv, sort_keys=False), encoding="utf-8")
        with pytest.raises(ValueError, match="relative"):
            load_config(path=f_drv, project_root=cfg.project_root)

    raw_rootrel = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_rootrel["paths"]["outputs_dir"] = "/temp/bad"
    f_rr = tmp_path / "bad_rootrel.yaml"
    f_rr.write_text(yaml.safe_dump(raw_rootrel, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="relative|escapes project root"):
        load_config(path=f_rr, project_root=cfg.project_root)

    for dot_path in (".", "data/.."):
        raw_dot = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
        raw_dot["paths"]["interim_dir"] = dot_path
        f_dot = tmp_path / f"bad_dot_{len(dot_path)}.yaml"
        f_dot.write_text(yaml.safe_dump(raw_dot, sort_keys=False), encoding="utf-8")
        with pytest.raises(ValueError, match="project root"):
            load_config(path=f_dot, project_root=cfg.project_root)

    # Symlink / NTFS junction escape inside an isolated fake project root
    fake_root = tmp_path / "fake_repo"
    (fake_root / "config").mkdir(parents=True)
    outside_dir = tmp_path / "outside_dir"
    outside_dir.mkdir()
    (fake_root / "pyproject.toml").write_text("[project]\nname='dummy'\n", encoding="utf-8")
    raw_junc = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
    raw_junc["paths"]["interim_dir"] = "data_link/sub"
    junc_cfg = fake_root / "config" / "analysis.yaml"
    junc_cfg.write_text(yaml.safe_dump(raw_junc, sort_keys=False), encoding="utf-8")

    link_path = fake_root / "data_link"
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link_path), str(outside_dir)],
            check=True,
            capture_output=True,
            text=True,
        )
    else:
        link_path.symlink_to(outside_dir, target_is_directory=True)

    with pytest.raises(ValueError, match="escapes project root"):
        load_config(path=junc_cfg, project_root=fake_root)


@pytest.mark.unit
def test_rejects_nan_inf_bool_float_truncation_and_zero_r_step(tmp_path: Path) -> None:
    cfg = load_config()

    def _run_bad(name: str, mutator: Any, match: str | None = None) -> None:
        raw = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8"))
        mutator(raw)
        path = tmp_path / f"{name}.yaml"
        path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
        with pytest.raises(ValueError, match=match):
            load_config(path=path, project_root=cfg.project_root)

    _run_bad("nan_min_area", lambda d: d["window"].__setitem__("min_area_km2", float("nan")), "finite")
    _run_bad("inf_min_area", lambda d: d["window"].__setitem__("min_area_km2", float("inf")), "finite")
    _run_bad("bool_buffer", lambda d: d["window"].__setitem__("buffer_km", True))
    _run_bad("nan_meters", lambda d: d["crs"].__setitem__("meters_per_unit", float("nan")), "finite")
    _run_bad(
        "bool_kde_bw",
        lambda d: (
            d.__setitem__("kde_bandwidths_km", [True, 25.0]),
            d["kde"].__setitem__("bandwidths_km", [True, 25.0]),
        ),
    )
    _run_bad(
        "nan_kde_bw",
        lambda d: (
            d.__setitem__("kde_bandwidths_km", [float("nan"), 25.0]),
            d["kde"].__setitem__("bandwidths_km", [float("nan"), 25.0]),
        ),
        "finite",
    )
    _run_bad(
        "bool_eps",
        lambda d: (
            d["dbscan_grid"].__setitem__("eps_km", [True, 25.0]),
            d["dbscan"].__setitem__("eps_km_grid", [True, 25.0]),
        ),
    )
    _run_bad(
        "float_min_samples",
        lambda d: d["dbscan_grid"].__setitem__("min_samples", [4.9, 5, 8, 10, 15]),
        "int",
    )
    _run_bad("float_n_steps", lambda d: d["r_grid_km"].__setitem__("n_steps", 61.9), "int")
    _run_bad(
        "zero_r_step_both",
        lambda d: (
            d["second_order"].__setitem__("r_step_km", 0.0),
            d["r_grid_km"].__setitem__("step_km", 0.0),
        ),
    )
    _run_bad(
        "zero_r_step_no_r_grid",
        lambda d: (
            d["second_order"].__setitem__("r_step_km", 0.0),
            d.pop("r_grid_km", None),
        ),
    )
    _run_bad("neg_expected_rows", lambda d: d["data_integrity"].__setitem__("expected_rows", -1))
    _run_bad("zero_expected_cols", lambda d: d["data_integrity"].__setitem__("expected_cols", 0))
    _run_bad("bool_expected_tracks", lambda d: d["data_integrity"].__setitem__("expected_tracks", True))
    _run_bad("zero_raw_size", lambda d: d["data_integrity"].__setitem__("raw_parquet_size_bytes", 0))
    _run_bad("nan_alpha", lambda d: d["random"].__setitem__("alpha", float("nan")), "finite")
    _run_bad("bool_alpha", lambda d: d["random"].__setitem__("alpha", True))


@pytest.mark.unit
def test_nested_dicts_preserve_dict_type_and_raw_isolation() -> None:
    cfg = load_config()
    for section in (
        cfg.paths,
        cfg.crs,
        cfg.window,
        cfg.patterns,
        cfg.seeds,
        cfg.qc,
        cfg.quadrats,
        cfg.kde,
        cfg.second_order,
        cfg.dbscan,
        cfg.dbscan_grid,
        cfg.r_grid_spec,
    ):
        assert isinstance(section, dict)

    cfg.window["domain_bounds_deg"]["lon_min"] = 0.0
    assert cfg.raw["window"]["domain_bounds_deg"]["lon_min"] == pytest.approx(-77.65)
    assert cfg.crs["domain_bounds_deg"]["lon_min"] == pytest.approx(-77.65)
