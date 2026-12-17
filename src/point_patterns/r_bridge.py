"""Reproducible Python <-> R (spatstat/GET) subprocess bridge and trajectory block tests."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely import wkt as shapely_wkt
from shapely.geometry import Point, Polygon
from shapely.prepared import prep

from point_patterns.config import AnalysisConfig, load_config


def locate_rscript(repo_root: Path | None = None) -> str:
    """Locate Rscript executable deterministically, honoring RSCRIPT_BIN overrides."""
    env_override = os.environ.get("RSCRIPT_BIN")
    if env_override is not None:
        override_str = env_override.strip()
        if not override_str or not Path(override_str).is_file():
            raise FileNotFoundError(
                f"Configured RSCRIPT_BIN Rscript executable does not exist: '{override_str}'"
            )
        return override_str

    r_rel_candidates = (
        Path("Lib/R/bin/x64/Rscript.exe"),
        Path("Lib/R/bin/Rscript.exe"),
        Path("Library/bin/Rscript.exe"),
        Path("Scripts/Rscript.exe"),
        Path("bin/Rscript"),
    )

    bases: list[Path] = []
    conda_prefix = os.environ.get("CONDA_PREFIX", "").strip()
    if conda_prefix:
        bases.append(Path(conda_prefix))
    conda_exe = os.environ.get("CONDA_EXE", "").strip()
    if conda_exe:
        bases.append(Path(conda_exe).resolve().parent.parent / "envs" / "analisis-geoespacial")
    bases.append(Path.home() / "miniconda3" / "envs" / "analisis-geoespacial")

    for base in bases:
        for rel in r_rel_candidates:
            cand = base / rel
            if cand.is_file():
                return str(cand)

    which_r = shutil.which("Rscript")
    if which_r:
        return which_r

    raise FileNotFoundError(
        "Could not locate Rscript executable in conda environment or system PATH."
    )


def _build_r_env(rscript_bin: str) -> dict[str, str]:
    env = os.environ.copy()
    r_path = Path(rscript_bin).resolve()
    extra_dirs: list[str] = []
    for parent in r_path.parents:
        for sub in (
            parent,
            parent / "Scripts",
            parent / "Library" / "bin",
            parent / "Library" / "mingw-w64" / "bin",
            parent / "Lib" / "R" / "bin" / "x64",
        ):
            if sub.is_dir():
                extra_dirs.append(str(sub))
        if (parent / "conda-meta").is_dir():
            break
    if extra_dirs:
        dedup = list(dict.fromkeys(extra_dirs))
        env["PATH"] = os.pathsep.join(dedup) + os.pathsep + env.get("PATH", "")
    return env


def invoke_r_script(
    script_path: Path | str,
    input_dir: Path | str,
    output_dir: Path | str,
    seed: int,
    *,
    diag_path: Path | str | None = None,
    timeout: int = 2400,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Execute ``Rscript --vanilla`` deterministically and log version/runtime metadata."""
    rscript_bin = locate_rscript(repo_root=repo_root)
    env = _build_r_env(rscript_bin)

    sp = Path(script_path)
    in_d = Path(input_dir)
    out_d = Path(output_dir)
    out_d.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    proc = subprocess.run(
        [rscript_bin, "--vanilla", str(sp), str(in_d), str(out_d), str(int(seed))],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    elapsed = time.perf_counter() - t0

    ver_proc = subprocess.run(
        [
            rscript_bin,
            "--vanilla",
            "-e",
            "cat(R.version.string, '|', as.character(packageVersion('spatstat')), '|', "
            "tryCatch(as.character(packageVersion('GET')), error=function(e) 'NA'))",
        ],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    r_ver, spat_ver, get_ver = ("unknown", "unknown", "unknown")
    if ver_proc.returncode == 0 and "|" in ver_proc.stdout:
        parts = [p.strip() for p in ver_proc.stdout.strip().split("|")]
        if len(parts) >= 3:
            r_ver, spat_ver, get_ver = parts[0], parts[1], parts[2]

    diag_payload: dict[str, Any] = {
        "rscript_bin": Path(rscript_bin).name,
        "script": str(sp.name),
        "seed": int(seed),
        "exit_code": int(proc.returncode),
        "runtime_s": round(elapsed, 3),
        "r_version": r_ver,
        "spatstat_version": spat_ver,
        "get_version": get_ver,
        "stdout": proc.stdout[-2000:],
        "stderr": proc.stderr[-2000:],
    }
    if diag_path is not None:
        dp = Path(diag_path)
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(json.dumps(diag_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    if proc.returncode != 0:
        raise RuntimeError(
            f"Rscript execution failed (exit={proc.returncode}): {proc.stderr}\n{proc.stdout}"
        )
    return diag_payload


def _p4_trajectory_block_shift_test(
    df_p4: pd.DataFrame,
    window_poly_km: Polygon,
    nsim: int,
    seed: int,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Run trajectory-preserving block-shift Monte Carlo test on P4 occupation (no independent CSR!)."""
    xs = df_p4["x_km"].to_numpy(dtype=np.float64)
    ys = df_p4["y_km"].to_numpy(dtype=np.float64)
    tids = df_p4["track_id"].to_numpy()
    n_pts = len(xs)

    coords = np.column_stack([xs, ys])
    tree_obs = cKDTree(coords)
    # Observed nearest-neighbor clustering statistic within 50 km via fast C count_neighbors
    r_eval = 50.0
    pairs_obs = float(tree_obs.count_neighbors(tree_obs, r=r_eval) - n_pts)
    w_area = float(window_poly_km.area)
    t_obs = float((pairs_obs / max(n_pts, 1)) * w_area / max(n_pts - 1, 1))

    minx, miny, maxx, maxy = window_poly_km.bounds
    width = maxx - minx
    height = maxy - miny

    _, track_inv = np.unique(tids, return_inverse=True)
    n_tracks = int(track_inv.max()) + 1 if n_pts > 0 else 0
    track_counts = np.bincount(track_inv, minlength=max(n_tracks, 1)).astype(np.float64)
    cx_by_track = np.bincount(track_inv, weights=xs, minlength=max(n_tracks, 1)) / np.maximum(track_counts, 1.0)
    cy_by_track = np.bincount(track_inv, weights=ys, minlength=max(n_tracks, 1)) / np.maximum(track_counts, 1.0)
    rel_dx = xs - cx_by_track[track_inv]
    rel_dy = ys - cy_by_track[track_inv]

    rng = np.random.default_rng(seed)
    t_sims = np.empty(nsim, dtype=np.float64)

    for m in range(nsim):
        new_cx = rng.uniform(minx, maxx, size=n_tracks)
        new_cy = rng.uniform(miny, maxy, size=n_tracks)
        sx = minx + np.mod((new_cx[track_inv] + rel_dx) - minx, width)
        sy = miny + np.mod((new_cy[track_inv] + rel_dy) - miny, height)
        sim_coords = np.column_stack([sx, sy])
        sim_tree = cKDTree(sim_coords)
        sim_pairs = float(sim_tree.count_neighbors(sim_tree, r=r_eval) - n_pts)
        t_sims[m] = float((sim_pairs / max(n_pts, 1)) * w_area / max(n_pts - 1, 1))

    exceed = int(np.sum(np.abs(t_sims - np.mean(t_sims)) >= abs(t_obs - np.mean(t_sims)) - 1.0e-12))
    p_emp = float((1 + exceed) / (nsim + 1))
    decision = "se rechaza H0" if p_emp <= alpha else "no se rechaza H0"

    return {
        "test_id": "P4_trajectory_block_shift_50km",
        "pattern": "P4",
        "function": "K_toroidal_block(50km)",
        "null_model": "trajectory_block_shift",
        "edge_correction": "toroidal_window_wrap",
        "r_range_km": "[0.00, 50.00]",
        "M_sims": int(nsim),
        "seed": int(seed),
        "global_test": "track_block_MC",
        "T_obs": t_obs,
        "p_empirical": p_emp,
        "alpha": float(alpha),
        "decision": decision,
        "resampling_unit": "track_id_trajectory",
    }


def run_m4_second_order(cfg: AnalysisConfig) -> dict[str, Any]:
    """Run full M4 second-order functions (R/spatstat + GET) & hypothesis registry."""
    wkt_km = (cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8")
    window_poly_km = shapely_wkt.loads(wkt_km)

    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")

    r_grid = cfg.r_grid_km()
    r_max_km = float(r_grid[-1])
    n_r = int(len(r_grid))
    bw_bg_km = float(cfg.kde.get("bg_inhom_bandwidth_km", 130.0))

    curve_frames: list[pd.DataFrame] = []
    hyp_rows: list[dict[str, Any]] = []

    # Quadrat Monte Carlo hypotheses from M3 if available
    quad_path = cfg.tables_dir / "quadrat_summary.csv"
    if quad_path.is_file():
        qdf = pd.read_csv(quad_path)
        q_p1 = qdf[(qdf["pattern"].isin(["P1", "P2", "P3"])) & (qdf["cell_size_km"] == 50.0) & (qdf["grid_type"] == "square")]
        for _, r in q_p1.iterrows():
            p_emp = float(r["p_mc"])
            hyp_rows.append(
                {
                    "test_id": f"{r['pattern']}_quadrat_sq50",
                    "pattern": str(r["pattern"]),
                    "function": "Quadrat_chi2_50km",
                    "null_model": "CSR_homogeneo",
                    "edge_correction": "partial_cell_area_W",
                    "r_range_km": "50.0 km",
                    "M_sims": int(r["M_sims"]),
                    "seed": int(r["seed"]),
                    "global_test": "quadrat_mc",
                    "T_obs": float(r["chi2"]),
                    "p_empirical": p_emp,
                    "alpha": float(cfg.alpha),
                    "decision": "se rechaza H0" if p_emp <= cfg.alpha else "no se rechaza H0",
                    "resampling_unit": "system_point",
                }
            )

    for idx_p, (pname, df) in enumerate((("P1", p1), ("P2", p2), ("P3", p3))):
        seed = cfg.get_r_seed("second_order_mc") + idx_p
        in_dir = cfg.diagnostics_dir / f"r_so_{pname.lower()}" / "in"
        out_dir = cfg.diagnostics_dir / f"r_so_{pname.lower()}" / "out"
        in_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        df[["x_km", "y_km", "track_id"]].to_csv(in_dir / "points.csv", index=False)
        (in_dir / "window.wkt").write_text(wkt_km, encoding="utf-8")
        (in_dir / "config.json").write_text(
            json.dumps(
                {
                    "pattern": pname,
                    "r_max_km": r_max_km,
                    "n_r": n_r,
                    "nsim": int(cfg.mc_nsim),
                    "alpha": float(cfg.alpha),
                    "bw_bg_km": bw_bg_km,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        invoke_r_script(
            cfg.r_scripts_dir / "second_order.R",
            input_dir=in_dir,
            output_dir=out_dir,
            seed=seed,
            diag_path=cfg.diagnostics_dir / f"r_bridge_second_order_{pname.lower()}.json",
        )

        c_df = pd.read_csv(out_dir / "second_order_curves.csv")
        curve_frames.append(c_df)

        sum_recs = json.loads((out_dir / "test_summary.json").read_text(encoding="utf-8"))
        for rec in sum_recs:
            rec["resampling_unit"] = "system_point"
            hyp_rows.append(rec)

    # P4 trajectory-level block-shift test (preserves within-track dependence)
    p4_test = _p4_trajectory_block_shift_test(
        p4,
        window_poly_km=window_poly_km,
        nsim=int(cfg.mc_nsim),
        seed=cfg.get_r_seed("p4_trajectory_mc"),
        alpha=float(cfg.alpha),
    )
    hyp_rows.append(p4_test)

    all_curves = pd.concat(curve_frames, ignore_index=True)
    hyp_df = pd.DataFrame(hyp_rows)

    cfg.tables_dir.mkdir(parents=True, exist_ok=True)
    all_curves.to_csv(cfg.tables_dir / "second_order_curves.csv", index=False)
    hyp_df.to_csv(cfg.tables_dir / "hypothesis_results.csv", index=False)

    return {"curves": all_curves, "hypotheses": hyp_df}


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Puente reproducible Python <-> R (spatstat / GET).")
    parser.add_argument("--script", type=str, default=None, help="Ruta relativa al script R a ejecutar.")
    parser.add_argument("--input-dir", type=str, default=None, help="Directorio de entrada para R.")
    parser.add_argument("--output-dir", type=str, default=None, help="Directorio de salida de R.")
    parser.add_argument("--seed", type=int, default=None, help="Semilla entera obligatoria para set.seed().")
    parser.add_argument("--mc-sims", type=int, default=None, help="Número de simulaciones Monte Carlo (>= 999).")
    parser.add_argument("--allow-low-mc-justification", type=str, default=None)
    parser.add_argument("--pattern", type=str, default=None, help="Identificador de patrón (P1, P2, P3, P4).")
    parser.add_argument("--null-model", type=str, default=None, help="Modelo nulo declarado.")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Archivo YAML.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if args.script is None:
        cfg = load_config(args.config)
        run_m4_second_order(cfg)
        return 0

    if args.seed is None:
        raise ValueError("Registered deterministic --seed is required for all Monte Carlo R bridge runs.")
    if args.mc_sims is not None and args.mc_sims < 999 and not args.allow_low_mc_justification:
        raise ValueError(
            f"mc_sims={args.mc_sims} < 999 is rejected unless explicit statistical/compute justification is given."
        )
    if args.pattern and args.pattern.strip().upper() == "P4" and args.null_model:
        if "csr_independent" in args.null_model.strip().lower():
            raise ValueError(
                "CSR_independent null model is prohibited on multi-step P4 occupation pattern."
            )

    if args.input_dir is None or args.output_dir is None:
        parser.error("--input-dir and --output-dir are required when --script is specified.")

    invoke_r_script(
        script_path=Path(args.script),
        input_dir=Path(args.input_dir),
        output_dir=Path(args.output_dir),
        seed=int(args.seed),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
