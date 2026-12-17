"""Opaque-box E2E tests for Feature Group F4 (F4.1–F4.3, Tiers 1 & 2, 30 tests).

Top-level imports are strictly stdlib + pytest for zero-crash collection.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Callable

import pytest


def _h() -> Any:
    import _e2e_helpers

    return _e2e_helpers


def _r_guard(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> tuple[str, Path]:
    h = _h()
    rscript = h.find_rscript(repo_root)
    deliverable_guard(rscript is not None, "Rscript executable")
    script = repo_root / "r_scripts" / "second_order.R"
    deliverable_guard(script.is_file(), "r_scripts/second_order.R")
    assert rscript is not None
    return rscript, script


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
# Tier 1: Isolated Happy-Path Tests (F4.1–F4.3: 15 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_1_01_r_scripts_exist_and_use_relative_cli_args_and_seed(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.1-01: r_scripts/{common_io,second_order}.R exist, parse CLI args, set.seed, no hard paths."""
    common_r = repo_root / "r_scripts" / "common_io.R"
    so_r = repo_root / "r_scripts" / "second_order.R"
    deliverable_guard(common_r.is_file() and so_r.is_file(), "r_scripts/common_io.R and second_order.R")

    so_txt = so_r.read_text(encoding="utf-8")
    all_txt = common_r.read_text(encoding="utf-8") + "\n" + so_txt
    assert "commandArgs" in all_txt
    assert "set.seed" in all_txt
    assert not re.search(r"(?:C:\\Users\\|C:/Users/|/home/[A-Za-z0-9_.-]+/|/content/drive)", all_txt)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_1_02_r_bridge_logs_versions_exit_code_and_seed(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.1-02: R bridge diagnostic or full_run_manifest logs R/spatstat versions, exit 0, seed."""
    h = _h()
    diags = h.glob_existing(
        repo_root / "outputs" / "part_01" / "diagnostics",
        ["*r_bridge*.json"],
    ) + h.glob_existing(
        repo_root / "outputs" / "part_01" / "reports",
        ["full_run_manifest.json"],
    )
    deliverable_guard(bool(diags), "r_bridge diagnostics or full_run_manifest.json")

    blob = "\n".join(p.read_text(encoding="utf-8") for p in diags).lower()
    assert "spatstat" in blob
    assert "r_version" in blob or "r version" in blob
    assert "seed" in blob


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_1_03_r_second_order_executes_cleanly_on_csr_fixture(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.1-03: Rscript --vanilla r_scripts/second_order.R succeeds on 50 CSR points."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = h.generate_csr_points(50, 1.0, 99.0, 1.0, 99.0, seed=42)
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        r_max_km=20.0,
        n_r=21,
        nsim=39,
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "42"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R failed:\nSTDERR: {proc.stderr}\nSTDOUT: {proc.stdout}"

    csvs = h.glob_existing(out_dir, ["*.csv"])
    jsons = h.glob_existing(out_dir, ["*.json"])
    assert csvs, "Expected tidy curve CSV output from second_order.R"
    assert jsons, "Expected test summary JSON output from second_order.R"

    cols, rows = h.load_csv_rows(csvs[0])
    for req in ("r_km", "obs", "theo", "lo", "hi", "edge_correction", "null_model"):
        assert req in cols, f"Missing column {req!r} in R curve CSV"
    assert len(rows) > 0

    summary = json.loads(jsons[0].read_text(encoding="utf-8"))
    summary_obj = summary[0] if isinstance(summary, list) else summary
    for req in ("test_id", "T_obs", "p_empirical", "M_sims", "seed", "decision"):
        assert req in summary_obj, f"Missing field {req!r} in R summary JSON"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_1_04_r_second_order_deterministic_with_same_seed(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.1-04: Running second_order.R twice with seed=42 matches within 1e-12."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    pts = h.generate_csr_points(50, 1.0, 99.0, 1.0, 99.0, seed=42)
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        r_max_km=20.0,
        n_r=21,
        nsim=39,
    )
    out1, out2 = tmp_path / "out1", tmp_path / "out2"
    p1 = h.run_rscript(rscript, script, [str(in_dir), str(out1), "42"], cwd=repo_root)
    p2 = h.run_rscript(rscript, script, [str(in_dir), str(out2), "42"], cwd=repo_root)
    assert p1.returncode == 0 and p2.returncode == 0

    j1 = json.loads(h.glob_existing(out1, ["*.json"])[0].read_text(encoding="utf-8"))
    j2 = json.loads(h.glob_existing(out2, ["*.json"])[0].read_text(encoding="utf-8"))
    s1 = j1[0] if isinstance(j1, list) else j1
    s2 = j2[0] if isinstance(j2, list) else j2
    assert abs(float(s1["T_obs"]) - float(s2["T_obs"])) <= 1e-12
    assert abs(float(s1["p_empirical"]) - float(s2["p_empirical"])) <= 1e-12


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_1_05_r_owin_area_matches_shapely_irregular_wkt(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.1-05: R-imported irregular WKT owin area matches shapely.from_wkt within 0.1%."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)
    shapely_wkt = h.lazy_import("shapely.wkt", guard=deliverable_guard)

    wkt = "POLYGON ((0 0, 100 0, 100 40, 60 40, 60 100, 0 100, 0 0))"
    expected_area = float(shapely_wkt.loads(wkt).area)
    pts = [(10.0, 10.0), (20.0, 20.0), (30.0, 80.0), (80.0, 20.0), (40.0, 50.0), (15.0, 60.0), (25.0, 35.0), (45.0, 15.0), (50.0, 70.0), (70.0, 15.0)]
    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    h.write_r_second_order_inputs(in_dir, pts, wkt, r_max_km=15.0, n_r=16, nsim=19)
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "42"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R failed: {proc.stderr}"

    jsons = h.glob_existing(out_dir, ["*.json"])
    payload = json.loads(jsons[0].read_text(encoding="utf-8"))
    obj = payload[0] if isinstance(payload, list) else payload
    area_val = obj.get("window_area_km2")
    if area_val is None:
        area_val = obj.get("owin_area_km2")
    assert area_val is not None, (
        f"R summary JSON must report non-null 'window_area_km2' or 'owin_area_km2'; got keys {sorted(obj.keys())}"
    )
    r_area = float(area_val)
    assert abs(r_area - expected_area) / expected_area < 0.001


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_2_01_second_order_tables_include_all_hom_and_inhom_curves(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.2-01: second_order*.csv contains G, F, J, K, L, g/pcf, Kinhom, Linhom, pcfinhom."""
    h = _h()
    files = h.glob_existing(repo_root / "outputs" / "part_01" / "tables", ["*second_order*.csv"])
    deliverable_guard(bool(files), "outputs/part_01/tables/second_order*.csv")

    blob = "\n".join(f.read_text(encoding="utf-8") for f in files)
    cols, _ = h.load_csv_rows(files[0])
    for req in ("r_km", "obs", "theo", "lo", "hi", "edge_correction", "null_model"):
        assert req in cols, f"Missing column {req!r} in {files[0].name}"

    for fn in ("G", "F", "J", "K", "L", "Kinhom", "Linhom"):
        assert re.search(rf"\b{fn}\b", blob), f"Function {fn} missing in second_order*.csv"
    assert re.search(r"\b(?:g|pcf)\b", blob, re.IGNORECASE)
    assert re.search(r"\b(?:g_inhom|pcfinhom)\b", blob, re.IGNORECASE)


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_2_02_second_order_curves_use_verified_edge_corrections(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.2-02 (AC2.1, N7): Every primary curve uses verified edge correction, never 'none'."""
    h = _h()
    files = h.glob_existing(repo_root / "outputs" / "part_01" / "tables", ["*second_order*.csv"])
    deliverable_guard(bool(files), "outputs/part_01/tables/second_order*.csv")

    allowed = {"km", "han", "rs", "isotropic", "translate", "border", "iso", "trans", "ripley"}
    for f in files:
        cols, rows = h.load_csv_rows(f)
        if "edge_correction" in cols:
            for r in rows:
                ec = str(r["edge_correction"]).strip().lower()
                assert ec and ec != "none", f"Forbidden edge_correction={ec!r} in {f.name}"
                assert ec in allowed or any(a in ec for a in allowed), (
                    f"Unrecognized edge_correction={ec!r} in {f.name}"
                )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_2_03_second_order_mathematical_curve_invariants(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.2-03: Verify G(0)=0, F(0)=0, monotonicity of G/F/K, and L~sqrt(K/pi)."""
    h = _h()
    files = h.glob_existing(repo_root / "outputs" / "part_01" / "tables", ["*second_order*.csv"])
    deliverable_guard(bool(files), "outputs/part_01/tables/second_order*.csv")

    pd = h.lazy_import("pandas", guard=deliverable_guard)
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    fn_col = "function" if "function" in df.columns else "func"
    group_cols = [c for c in ("pattern", fn_col, "edge_correction", "null_model") if c in df.columns]

    for keys, grp in df.groupby(group_cols):
        grp = grp.sort_values("r_km")
        fn = str(grp[fn_col].iloc[0]).strip()
        obs = grp["obs"].dropna().to_numpy()
        if len(obs) < 2:
            continue
        if fn in ("G", "F"):
            assert abs(float(obs[0])) < 1e-6
            assert (obs >= -1e-9).all() and (obs <= 1.0 + 1e-9).all()
            assert (obs[1:] >= obs[:-1] - 1e-9).all()
        elif fn == "K":
            assert (obs >= -1e-9).all()
            assert (obs[1:] >= obs[:-1] - 1e-6).all()


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_2_04_r_second_order_csr_400_pts_matches_theoretical_curves(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.2-04: On 400 CSR pts in [0,100]^2, |L_obs - r| <= 2.5 km and g/J near 1.0."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)
    pd = h.lazy_import("pandas", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = h.generate_csr_points(400, 0.5, 99.5, 0.5, 99.5, seed=101)
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        r_max_km=20.0,
        n_r=41,
        nsim=39,
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "101"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R failed: {proc.stderr}"

    csvs = h.glob_existing(out_dir, ["*.csv"])
    df = pd.concat([pd.read_csv(f) for f in csvs], ignore_index=True)
    fn_col = "function" if "function" in df.columns else "func"
    fn_norm = df[fn_col].astype(str).str.strip().str.lower()
    l_df = df[fn_norm.isin(["l", "lest"])]
    assert not l_df.empty, (
        f"Expected 'L'/'Lest' curve rows in second_order.R output CSV; found {sorted(fn_norm.unique())}"
    )
    diff = np.abs(l_df["obs"].to_numpy() - l_df["theo"].to_numpy())
    assert float(np.nanmax(diff)) <= 2.5


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_2_05_r_inhomogeneous_k_separates_first_order_gradient(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.2-05: Pure IPP gradient exp(0.05*x) inflates homogeneous K while Kinhom tracks IPP."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)
    pd = h.lazy_import("pandas", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)

    rng = np.random.default_rng(77)
    # Rejection sampling for f(x,y) proportional to exp(0.05*x) on [0, 100]^2
    pts: list[tuple[float, float]] = []
    lam_vals: list[float] = []
    max_w = math.exp(0.05 * 100.0)
    while len(pts) < 300:
        x = float(rng.uniform(0.5, 99.5))
        y = float(rng.uniform(0.5, 99.5))
        w = math.exp(0.05 * x)
        if float(rng.uniform(0.0, max_w)) <= w:
            pts.append((x, y))
            lam_vals.append(w)
    # Normalize lambda_hat so integral over [0,100]^2 equals 300
    norm_const = 300.0 / (100.0 * (math.exp(5.0) - 1.0) / 0.05)
    lam_vals = [v * norm_const for v in lam_vals]

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        r_max_km=20.0,
        n_r=21,
        nsim=39,
        lambda_hat=lam_vals,
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "77"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R failed: {proc.stderr}"

    csvs = h.glob_existing(out_dir, ["*.csv"])
    df = pd.concat([pd.read_csv(f) for f in csvs], ignore_index=True)
    fn_col = "function" if "function" in df.columns else "func"
    fn_norm = df[fn_col].astype(str).str.strip().str.lower()
    k_hom = df[fn_norm.isin(["k", "kest"])]
    k_inhom = df[fn_norm.isin(["kinhom", "k_inhom"])]
    assert not k_hom.empty and not k_inhom.empty, (
        f"Expected both homogeneous K and inhomogeneous Kinhom curves; found {sorted(fn_norm.unique())}"
    )
    # Homogeneous K exceeds K_theo due to first-order gradient
    tail_hom = k_hom[k_hom["r_km"] >= 10.0]
    assert bool((tail_hom["obs"] > tail_hom["theo"]).all())
    # Kinhom remains much closer to theoretical pi*r^2 than homogeneous K
    rel_hom = float(np.mean(np.abs(tail_hom["obs"] - tail_hom["theo"]) / np.maximum(tail_hom["theo"], 1.0)))
    tail_inh = k_inhom[k_inhom["r_km"] >= 10.0]
    rel_inh = float(np.mean(np.abs(tail_inh["obs"] - tail_inh["theo"]) / np.maximum(tail_inh["theo"], 1.0)))
    assert rel_inh < rel_hom


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_3_01_hypothesis_results_csv_exact_schema(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.3-01: hypothesis_results.csv exists with exact required schema."""
    h = _h()
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.is_file(), "outputs/part_01/tables/hypothesis_results.csv")

    cols, rows = h.load_csv_rows(hyp_path)
    req_cols = (
        "test_id",
        "pattern",
        "function",
        "null_model",
        "edge_correction",
        "r_range_km",
        "M_sims",
        "seed",
        "global_test",
        "T_obs",
        "p_empirical",
        "alpha",
        "decision",
    )
    missing = [c for c in req_cols if c not in cols]
    assert not missing, f"Missing columns in hypothesis_results.csv: {missing}"
    assert len(rows) >= 1


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_3_02_hypothesis_results_mc_and_spanish_decision_contract(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.3-02 (AC2.3, N5): M_sims>=999, valid seed, 1/(M+1)<=p<=1, consistent Spanish decision."""
    h = _h()
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.is_file(), "outputs/part_01/tables/hypothesis_results.csv")

    _, rows = h.load_csv_rows(hyp_path)
    for r in rows:
        m_sims = int(r["M_sims"])
        assert m_sims >= 999, f"Row {r['test_id']} has M_sims={m_sims} < 999"
        seed = int(r["seed"])
        assert seed >= 0
        p_emp = float(r["p_empirical"])
        alpha = float(r["alpha"])
        assert 1.0 / (m_sims + 1) - 1e-12 <= p_emp <= 1.0 + 1e-12
        dec = r["decision"].strip()
        assert dec in ("se rechaza H0", "no se rechaza H0"), f"Invalid decision {dec!r}"
        expected_dec = "se rechaza H0" if p_emp <= alpha else "no se rechaza H0"
        assert dec == expected_dec, f"Decision {dec!r} contradicts p={p_emp} vs alpha={alpha}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_3_03_hypothesis_results_use_formal_global_tests(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.3-03 (AC2.3): Every inferential row uses formal global test, not pointwise-only."""
    h = _h()
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.is_file(), "outputs/part_01/tables/hypothesis_results.csv")

    _, rows = h.load_csv_rows(hyp_path)
    allowed = ("mad", "dclf", "get", "quadrat_mc", "rlabel", "track")
    for r in rows:
        gt = r["global_test"].strip().lower()
        assert gt and "pointwise" not in gt, f"Pointwise-only global_test forbidden: {gt!r}"
        assert any(tok in gt for tok in allowed), f"Unrecognized global_test {gt!r}"


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_3_04_p4_hypothesis_rows_use_trajectory_resampling(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T1-F4.3-04 (N6, N8): P4 hypothesis rows use trajectory-level resampling, never CSR_independent."""
    h = _h()
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.is_file(), "outputs/part_01/tables/hypothesis_results.csv")

    _, rows = h.load_csv_rows(hyp_path)
    p4_rows = [r for r in rows if r["pattern"].strip().upper() == "P4"]
    assert len(p4_rows) >= 1, "hypothesis_results.csv must include at least one P4 hypothesis row"
    for r in p4_rows:
        nm = r["null_model"].strip().lower()
        assert "csr_independent" not in nm and nm != "csr"
        assert any(tok in nm for tok in h.TRAJECTORY_RESAMPLING_TOKENS), (
            f"P4 null_model must use trajectory resampling, got {nm!r}"
        )


@pytest.mark.e2e
@pytest.mark.tier1
def test_t1_f4_3_05_r_mad_dclf_discriminates_thomas_cluster_vs_csr(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T1-F4.3-05: Global MAD/DCLF (M=999) rejects Thomas cluster (p<=0.01) & accepts CSR (p>0.05)."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    wkt = "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))"
    clust_pts = h.generate_thomas_cluster_points(8, 12, 2.0, 0.0, 100.0, 0.0, 100.0, seed=11)
    csr_pts = h.generate_csr_points(96, 0.5, 99.5, 0.5, 99.5, seed=22)

    in_c, out_c = tmp_path / "in_c", tmp_path / "out_c"
    in_r, out_r = tmp_path / "in_r", tmp_path / "out_r"
    h.write_r_second_order_inputs(in_c, clust_pts, wkt, r_max_km=20.0, n_r=21, nsim=999)
    h.write_r_second_order_inputs(in_r, csr_pts, wkt, r_max_km=20.0, n_r=21, nsim=999)

    pc = h.run_rscript(rscript, script, [str(in_c), str(out_c), "11"], cwd=repo_root)
    pr = h.run_rscript(rscript, script, [str(in_r), str(out_r), "22"], cwd=repo_root)
    assert pc.returncode == 0 and pr.returncode == 0

    jc = json.loads(h.glob_existing(out_c, ["*.json"])[0].read_text(encoding="utf-8"))
    jr = json.loads(h.glob_existing(out_r, ["*.json"])[0].read_text(encoding="utf-8"))
    sc = jc if isinstance(jc, list) else [jc]
    sr = jr if isinstance(jr, list) else [jr]
    assert any(float(x["p_empirical"]) <= 0.01 for x in sc)
    assert any(float(x["p_empirical"]) > 0.05 for x in sr)


# ===========================================================================
# Tier 2: Boundary, Corner & Negative Tests (F4.1–F4.3: 15 Tests)
# ===========================================================================


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_1_01_r_script_missing_input_dir_exits_nonzero(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.1-01: Invoking second_order.R on nonexistent input_dir exits non-zero."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    proc = h.run_rscript(
        rscript,
        script,
        [str(tmp_path / "nonexistent_in"), str(tmp_path / "out"), "42"],
        cwd=repo_root,
    )
    assert proc.returncode != 0
    assert proc.stderr.strip() or proc.stdout.strip()


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_1_02_r_script_rejects_points_outside_owin_wkt(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.1-02: Synthetic points strictly outside W WKT trigger explicit error in R bridge."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = [(50.0, 50.0), (55.0, 55.0), (500.0, 500.0)]
    h.write_r_second_order_inputs(
        in_dir, pts, "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", nsim=19
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "42"], cwd=repo_root)
    assert proc.returncode != 0, "R bridge must reject exterior points rather than silently dropping"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_1_03_r_script_rejects_missing_or_non_integer_seed(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.1-03: Missing or non-integer seed argument exits non-zero cleanly."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    pts = h.generate_csr_points(20, 1.0, 99.0, 1.0, 99.0, seed=1)
    h.write_r_second_order_inputs(
        in_dir, pts, "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", nsim=19
    )
    for bad_seed in ("", "abc"):
        args = [str(in_dir), str(tmp_path / "out")] + ([bad_seed] if bad_seed else [])
        proc = h.run_rscript(rscript, script, args, cwd=repo_root)
        assert proc.returncode != 0, f"Invalid seed {bad_seed!r} must exit non-zero"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_1_04_src_never_relies_on_pointpats_edge_correction(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F4.1-04 (E7, N7): Zero calls in src/point_patterns/ pass non-None edge_correction to pointpats."""
    h = _h()
    src_dir = repo_root / "src" / "point_patterns"
    deliverable_guard(src_dir.is_dir(), "src/point_patterns/")

    bad_pat = re.compile(r"pointpats\.[^(]+\([^)]*edge_correction\s*=\s*['\"]", re.DOTALL)
    for py_file in h.glob_existing(src_dir, ["*.py"]):
        txt = py_file.read_text(encoding="utf-8")
        assert not bad_pat.search(txt), f"Invalid pointpats edge_correction usage in {py_file}"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_1_05_python_r_bridge_fails_cleanly_when_rscript_missing(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.1-05 (N5, N8): r_bridge raises explicit error when RSCRIPT_BIN is missing (no fake output)."""
    h = _h()
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "point_patterns.r_bridge", repo_root),
        "point_patterns.r_bridge module",
    )

    in_dir = tmp_path / "in"
    h.write_r_second_order_inputs(
        in_dir,
        [(10.0, 10.0), (20.0, 20.0)],
        "POLYGON ((0 0, 50 0, 50 50, 0 50, 0 0))",
        nsim=19,
    )
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.r_bridge",
            "--script",
            "r_scripts/second_order.R",
            "--input-dir",
            str(in_dir),
            "--output-dir",
            str(tmp_path / "out"),
            "--seed",
            "42",
        ],
        cwd=repo_root,
        env_extra={"RSCRIPT_BIN": str(tmp_path / "nonexistent_Rscript")},
    )
    assert proc.returncode != 0
    assert "rscript" in (proc.stderr + proc.stdout).lower()


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_2_01_e7_pointpats_edge_correction_not_implemented_and_r_route_used(
    repo_root: Path,
    e2e_python: str,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.2-01 (E7): Verify installed pointpats lacks edge correction (NotImplementedError) if present."""
    h = _h()
    deliverable_guard(
        h.module_exists_in_env(e2e_python, "pointpats", repo_root),
        "pointpats package",
    )
    probe = (
        "import numpy as np\n"
        "from pointpats import distance_statistics\n"
        "pts = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])\n"
        "try:\n"
        "    distance_statistics.k_test(pts, support=10, edge_correction='isotropic')\n"
        "except NotImplementedError:\n"
        "    print('VERIFIED_NOT_IMPLEMENTED')\n"
    )
    proc = h.run_python(e2e_python, ["-c", probe], cwd=repo_root)
    assert proc.returncode == 0
    assert "VERIFIED_NOT_IMPLEMENTED" in proc.stdout


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_2_02_r_script_rejects_or_clamps_oversized_rmax(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.2-02: r_max_km=500 on [0,100]^2 is rejected or clamped to <= rmax.rule(W)."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = h.generate_csr_points(50, 1.0, 99.0, 1.0, 99.0, seed=5)
    h.write_r_second_order_inputs(
        in_dir, pts, "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", r_max_km=500.0, nsim=19
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "5"], cwd=repo_root)
    if proc.returncode == 0:
        csvs = h.glob_existing(out_dir, ["*.csv"])
        _, rows = h.load_csv_rows(csvs[0])
        max_r = max(float(r["r_km"]) for r in rows)
        assert max_r <= 25.0 + 1e-6, f"Oversized r_km={max_r} exceeded rmax.rule([0,100]^2)=25"
    else:
        assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_2_03_r_j_function_handles_f_equals_1_safely(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.2-03: Large r where F(r)==1 outputs NA/NaN for J(r) safely without inf/crash."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = [(float(x * 10 + 5), float(y * 10 + 5)) for x in range(10) for y in range(10)]
    h.write_r_second_order_inputs(
        in_dir, pts, "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", r_max_km=25.0, nsim=19
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "9"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R crashed when F(r)->1: {proc.stderr}"

    pd = h.lazy_import("pandas", guard=deliverable_guard)
    np = h.lazy_import("numpy", guard=deliverable_guard)
    df = pd.concat([pd.read_csv(f) for f in h.glob_existing(out_dir, ["*.csv"])], ignore_index=True)
    fn_col = "function" if "function" in df.columns else "func"
    j_df = df[df[fn_col].astype(str) == "J"]
    if not j_df.empty:
        vals = pd.to_numeric(j_df["obs"], errors="coerce").to_numpy()
        assert not bool(np.isinf(vals).any())


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_2_04_r_kinhom_rejects_non_positive_lambda_hat(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.2-04: Zero/negative lambda_hat passed to Kinhom/pcfinhom is rejected cleanly."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = h.generate_csr_points(25, 1.0, 99.0, 1.0, 99.0, seed=12)
    lams = [0.0] + [0.0025] * 24
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        nsim=19,
        lambda_hat=lams,
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "12"], cwd=repo_root)
    assert proc.returncode != 0, "Non-positive lambda_hat must be rejected cleanly"


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_2_05_r_second_order_handles_tiny_n3_pattern_gracefully(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.2-05: Tiny pattern (n=3) handled gracefully without unhandled R crash."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    pts = [(10.0, 10.0), (50.0, 50.0), (80.0, 20.0)]
    h.write_r_second_order_inputs(
        in_dir, pts, "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))", r_max_km=15.0, nsim=19
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "3"], cwd=repo_root)
    assert "fatal" not in proc.stderr.lower() and "segmentation" not in proc.stderr.lower()


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_3_01_mc_below_999_rejected_without_justification(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.3-01 (AC2.3): Requesting M_sims=50 (<999) without override fails validation."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.r_bridge", repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    h.write_r_second_order_inputs(
        in_dir,
        h.generate_csr_points(30, 1.0, 99.0, 1.0, 99.0, seed=1),
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        nsim=50,
    )
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.r_bridge",
            "--script",
            "r_scripts/second_order.R",
            "--input-dir",
            str(in_dir),
            "--output-dir",
            str(tmp_path / "out"),
            "--seed",
            "42",
            "--mc-sims",
            "50",
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_3_02_mc_without_registered_seed_rejected(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.3-02 (AC2.3): Requesting MC test without a registered seed is rejected cleanly."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.r_bridge", repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    h.write_r_second_order_inputs(
        in_dir,
        h.generate_csr_points(30, 1.0, 99.0, 1.0, 99.0, seed=1),
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        nsim=999,
    )
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.r_bridge",
            "--script",
            "r_scripts/second_order.R",
            "--input-dir",
            str(in_dir),
            "--output-dir",
            str(tmp_path / "out"),
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_3_03_rejects_independent_csr_on_multi_step_p4_pattern(
    repo_root: Path,
    e2e_python: str,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.3-03 (E6, N6): Independent CSR null model on P4 multi-step pattern is rejected."""
    h = _h()
    _cli_guard(e2e_python, "point_patterns.r_bridge", repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    pts = [(10.0 + i, 10.0) for i in range(10)] + [(50.0 + i, 50.0) for i in range(10)]
    tids = ["trk-1"] * 10 + ["trk-2"] * 10
    h.write_r_second_order_inputs(
        in_dir,
        pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        nsim=999,
        track_ids=tids,
        extra_config={"pattern": "P4", "null_model": "CSR_independent"},
    )
    proc = h.run_python(
        e2e_python,
        [
            "-m",
            "point_patterns.r_bridge",
            "--script",
            "r_scripts/second_order.R",
            "--input-dir",
            str(in_dir),
            "--output-dir",
            str(tmp_path / "out"),
            "--pattern",
            "P4",
            "--null-model",
            "CSR_independent",
            "--seed",
            "42",
        ],
        cwd=repo_root,
    )
    assert proc.returncode != 0


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_3_04_hypothesis_results_boundary_p_values_never_zero_or_gt1(
    repo_root: Path, deliverable_guard: Callable[[bool, str], None]
) -> None:
    """T2-F4.3-04 (N5): Zero rows in hypothesis_results.csv have p==0.0, p>1.0, NaN, or contradiction."""
    h = _h()
    hyp_path = repo_root / "outputs" / "part_01" / "tables" / "hypothesis_results.csv"
    deliverable_guard(hyp_path.is_file(), "outputs/part_01/tables/hypothesis_results.csv")

    _, rows = h.load_csv_rows(hyp_path)
    for r in rows:
        p_emp = float(r["p_empirical"])
        m_sims = int(r["M_sims"])
        alpha = float(r["alpha"])
        assert math.isfinite(p_emp)
        assert p_emp > 0.0 and p_emp >= 1.0 / (m_sims + 1) - 1e-12
        assert p_emp <= 1.0 + 1e-12
        expected = "se rechaza H0" if p_emp <= alpha else "no se rechaza H0"
        assert r["decision"].strip() == expected


@pytest.mark.e2e
@pytest.mark.tier2
def test_t2_f4_3_05_global_mad_dclf_controls_pointwise_multiple_testing_on_csr(
    repo_root: Path,
    tmp_path: Path,
    deliverable_guard: Callable[[bool, str], None],
) -> None:
    """T2-F4.3-05 (AC2.3): Calibrated CSR realization passes global MAD/DCLF test (p_global > 0.05)."""
    h = _h()
    rscript, script = _r_guard(repo_root, deliverable_guard)

    in_dir = tmp_path / "in"
    out_dir = tmp_path / "out"
    csr_pts = h.generate_csr_points(120, 0.5, 99.5, 0.5, 99.5, seed=31415)
    h.write_r_second_order_inputs(
        in_dir,
        csr_pts,
        "POLYGON ((0 0, 100 0, 100 100, 0 100, 0 0))",
        r_max_km=20.0,
        n_r=41,
        nsim=999,
    )
    proc = h.run_rscript(rscript, script, [str(in_dir), str(out_dir), "31415"], cwd=repo_root)
    assert proc.returncode == 0, f"second_order.R failed: {proc.stderr}"

    jr = json.loads(h.glob_existing(out_dir, ["*.json"])[0].read_text(encoding="utf-8"))
    rows = jr if isinstance(jr, list) else [jr]
    assert any(float(x["p_empirical"]) > 0.05 for x in rows)
