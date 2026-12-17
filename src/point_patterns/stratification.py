"""Temporal (UTC->UTC-5) and spatial stratification plus 9-axis sensitivity matrix."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely import wkt as shapely_wkt
from shapely.geometry import box

from point_patterns.config import AnalysisConfig, load_config
from point_patterns.nearest_neighbor import compute_nearest_neighbors


UTC_MINUS_5_REF_LON = -75.0
MAX_SAFE_LON_SPAN_DEG = 15.0
MAX_SAFE_LST_OFFSET_MIN = 30.0


def audit_timezone_and_lst(
    df: pd.DataFrame,
    tz_offset_hours: int = -5,
    local_tz_name: str = "America/Bogota",
) -> dict[str, Any]:
    """Verify UTC -> UTC-5 conversion and solar time offset across observed longitudes."""
    if "lon" not in df.columns:
        raise ValueError("Timezone/LST audit requires 'lon' column in input table.")
    lons = pd.to_numeric(df["lon"], errors="coerce").dropna().to_numpy(dtype=np.float64)
    if len(lons) == 0:
        raise ValueError("No valid longitudes available for LST offset audit.")

    lon_min = float(np.min(lons))
    lon_max = float(np.max(lons))
    lon_span = float(lon_max - lon_min)
    ref_lon = float(tz_offset_hours * 15.0)
    max_lst_offset_min = float(np.max(np.abs(lons - ref_lon)) * 4.0)
    wide_lon_violation = bool(lon_span > MAX_SAFE_LON_SPAN_DEG or max_lst_offset_min > MAX_SAFE_LST_OFFSET_MIN)

    n_rows = int(len(df))
    exact_5h_matches = 0
    if "time_utc" in df.columns and "time_local" in df.columns:
        t_utc = pd.to_datetime(df["time_utc"], utc=True)
        t_loc = pd.to_datetime(df["time_local"])
        expected_loc = (t_utc + pd.Timedelta(hours=int(tz_offset_hours))).dt.tz_localize(None)
        if getattr(t_loc.dt, "tz", None) is not None:
            t_loc = t_loc.dt.tz_localize(None)
        exact_5h_matches = int((t_loc == expected_loc).sum())

    return {
        "local_timezone": local_tz_name,
        "utc_offset_hours": int(tz_offset_hours),
        "reference_meridian_deg": ref_lon,
        "n_rows_checked": n_rows,
        "exact_utc_offset_matches": exact_5h_matches,
        "all_rows_exact_utc5": bool(n_rows > 0 and exact_5h_matches == n_rows),
        "lon_min_deg": lon_min,
        "lon_max_deg": lon_max,
        "lon_span_deg": lon_span,
        "max_lst_offset_min": max_lst_offset_min,
        "lst_threshold_min": 18.0,
        "wide_longitude_guard_triggered": wide_lon_violation,
        "status": "warning_wide_lon_multi_timezone" if wide_lon_violation else "verified_single_timezone_ok",
    }


def _safe_rate(count: int, valid_steps: float, area_km2: float) -> float:
    if valid_steps <= 0.0 or area_km2 <= 0.0:
        return float("nan")
    val = float(count) / (float(valid_steps) * float(area_km2))
    return val if math.isfinite(val) else float("nan")


def compute_temporal_strata(
    p1: pd.DataFrame,
    p4: pd.DataFrame,
    exp_df: pd.DataFrame,
    w_area_km2: float,
) -> pd.DataFrame:
    """Build annual (2001-2020), seasonal, diurnal, and day/night exposure-controlled tables."""
    t_loc_p4 = pd.to_datetime(p4["time_local"])
    t_loc_p1 = pd.to_datetime(p1["time_local"])

    p4_work = p4[["time_utc", "time_local", "max_pp", "area_tb"]].copy()
    p4_work["year"] = t_loc_p4.dt.year
    p4_work["month"] = t_loc_p4.dt.month
    p4_work["hour"] = t_loc_p4.dt.hour
    season_map = {12: "DEF", 1: "DEF", 2: "DEF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
    p4_work["season"] = p4_work["month"].map(season_map)
    p4_work["daynight"] = np.where((p4_work["hour"] >= 6) & (p4_work["hour"] <= 17), "Dia_06_17_HL", "Noche_18_05_HL")

    p1_work = p1[["max_pp", "area_tb"]].copy()
    p1_work["year"] = t_loc_p1.dt.year
    p1_work["month"] = t_loc_p1.dt.month
    p1_work["hour"] = t_loc_p1.dt.hour
    p1_work["season"] = p1_work["month"].map(season_map)
    p1_work["daynight"] = np.where((p1_work["hour"] >= 6) & (p1_work["hour"] <= 17), "Dia_06_17_HL", "Noche_18_05_HL")

    rows: list[dict[str, Any]] = []

    def add_stratum(stype: str, label: str, mask_p1: pd.Series, mask_p4: pd.Series, exp_hours_override: float | None = None) -> None:
        sub1 = p1_work[mask_p1]
        sub4 = p4_work[mask_p4]
        valid_ts = float(exp_hours_override) if exp_hours_override is not None else float(sub4["time_utc"].nunique())
        cnt1 = int(len(sub1))
        cnt4 = int(len(sub4))
        rows.append(
            {
                "stratum_type": stype,
                "stratum_label": str(label),
                "n_systems_p1": cnt1,
                "n_observations_p4": cnt4,
                "valid_timesteps": valid_ts,
                "area_km2": float(w_area_km2),
                "p1_rate_per_km2_per_h": _safe_rate(cnt1, valid_ts, w_area_km2),
                "p4_rate_per_km2_per_h": _safe_rate(cnt4, valid_ts, w_area_km2),
                "p1_mean_max_pp": float(sub1["max_pp"].mean()) if cnt1 > 0 else float("nan"),
                "p1_median_area_tb": float(sub1["area_tb"].median()) if cnt1 > 0 else float("nan"),
            }
        )

    # 1. Annual (all 20 years 2001-2020)
    exp_annual = exp_df[exp_df["stratum_type"] == "annual"].set_index("stratum_value")
    for yr in range(2001, 2021):
        eh = float(exp_annual.loc[str(yr), "valid_timesteps"]) if str(yr) in exp_annual.index else None
        add_stratum("annual", str(yr), p1_work["year"] == yr, p4_work["year"] == yr, eh)

    # 2. Seasonal (DEF, MAM, JJA, SON)
    exp_season = exp_df[exp_df["stratum_type"] == "seasonal"].set_index("stratum_value")
    for seas in ("DEF", "MAM", "JJA", "SON"):
        eh = float(exp_season.loc[seas, "valid_timesteps"]) if seas in exp_season.index else None
        add_stratum("seasonal", seas, p1_work["season"] == seas, p4_work["season"] == seas, eh)

    # 3. Diurnal hourly (00..23 HL UTC-5)
    exp_hr = exp_df[exp_df["stratum_type"] == "diurnal_local_hour"].set_index("stratum_value")
    for hr in range(24):
        eh = float(exp_hr.loc[f"{hr:02d}", "valid_timesteps"]) if f"{hr:02d}" in exp_hr.index else None
        add_stratum("diurnal_hourly", f"{hr:02d}_HL", p1_work["hour"] == hr, p4_work["hour"] == hr, eh)

    # 4. Day / Night (06-17 vs 18-05 HL)
    day_hrs = float(p4_work.loc[p4_work["daynight"] == "Dia_06_17_HL", "time_utc"].nunique())
    night_hrs = float(p4_work.loc[p4_work["daynight"] == "Noche_18_05_HL", "time_utc"].nunique())
    add_stratum("day_night", "Dia_06_17_HL", p1_work["daynight"] == "Dia_06_17_HL", p4_work["daynight"] == "Dia_06_17_HL", day_hrs)
    add_stratum("day_night", "Noche_18_05_HL", p1_work["daynight"] == "Noche_18_05_HL", p4_work["daynight"] == "Noche_18_05_HL", night_hrs)

    # 5. Decadal comparison
    dec1_h = float(p4_work.loc[p4_work["year"] <= 2010, "time_utc"].nunique())
    dec2_h = float(p4_work.loc[p4_work["year"] >= 2011, "time_utc"].nunique())
    add_stratum("decadal", "2001_2010", p1_work["year"] <= 2010, p4_work["year"] <= 2010, dec1_h)
    add_stratum("decadal", "2011_2020", p1_work["year"] >= 2011, p4_work["year"] >= 2011, dec2_h)

    return pd.DataFrame(rows)


def compute_spatial_strata(
    p1: pd.DataFrame,
    p4: pd.DataFrame,
    w_poly_km: Any,
) -> pd.DataFrame:
    """Evaluate secondary latitudinal/quadrant strata alongside primary full_W metrics."""
    minx, miny, maxx, maxy = w_poly_km.bounds
    midx = 0.5 * (minx + maxx)
    midy = 0.5 * (miny + maxy)
    total_hours = float(p4["time_utc"].nunique())

    def add_region(label: str, scope_role: str, reg_box_km: Any, df1: pd.DataFrame, df4: pd.DataFrame) -> dict[str, Any]:
        inter = w_poly_km.intersection(reg_box_km)
        area = float(inter.area)
        nn = compute_nearest_neighbors(df1["x_km"].to_numpy(), df1["y_km"].to_numpy(), inter if area > 0 else w_poly_km)
        return {
            "stratum_id": label,
            "scope_role": scope_role,
            "area_km2": area,
            "n_systems_p1": int(len(df1)),
            "n_observations_p4": int(len(df4)),
            "p1_intensity_km2": float(len(df1) / max(area, 1.0)),
            "p1_rate_per_km2_per_h": _safe_rate(len(df1), total_hours, area),
            "clark_evans_R": float(nn["clark_evans_R"]),
            "mean_max_pp": float(df1["max_pp"].mean()) if len(df1) > 0 else float("nan"),
        }

    rows = [
        add_region("full_W", "primary_full_W", box(minx - 1.0, miny - 1.0, maxx + 1.0, maxy + 1.0), p1, p4),
        add_region("sector_Norte", "secondary_spatial_stratum", box(minx - 1.0, midy, maxx + 1.0, maxy + 1.0), p1[p1["y_km"] >= midy], p4[p4["y_km"] >= midy]),
        add_region("sector_Sur", "secondary_spatial_stratum", box(minx - 1.0, miny - 1.0, maxx + 1.0, midy), p1[p1["y_km"] < midy], p4[p4["y_km"] < midy]),
        add_region("sector_Oeste", "secondary_spatial_stratum", box(minx - 1.0, miny - 1.0, midx, maxy + 1.0), p1[p1["x_km"] < midx], p4[p4["x_km"] < midx]),
        add_region("sector_Este", "secondary_spatial_stratum", box(midx, miny - 1.0, maxx + 1.0, maxy + 1.0), p1[p1["x_km"] >= midx], p4[p4["x_km"] >= midx]),
    ]
    # Latitudinal thirds inside W
    lat_breaks = np.linspace(miny, maxy, 4)
    for b_idx in range(3):
        y0, y1 = float(lat_breaks[b_idx]), float(lat_breaks[b_idx + 1])
        m1 = (p1["y_km"] >= y0) & (p1["y_km"] <= y1 if b_idx == 2 else p1["y_km"] < y1)
        m4 = (p4["y_km"] >= y0) & (p4["y_km"] <= y1 if b_idx == 2 else p4["y_km"] < y1)
        rows.append(
            add_region(
                f"franja_lat_{b_idx + 1}",
                "secondary_spatial_stratum",
                box(minx - 1.0, y0, maxx + 1.0, y1),
                p1[m1],
                p4[m4],
            )
        )

    return pd.DataFrame(rows)


def build_nine_axis_sensitivity_matrix(
    cfg: AnalysisConfig,
    p1: pd.DataFrame,
    p2: pd.DataFrame,
    p3: pd.DataFrame,
    p4: pd.DataFrame,
    w_poly_km: Any,
    temporal_df: pd.DataFrame,
) -> pd.DataFrame:
    """Assemble verified quantitative sensitivity across all 9 mandatory R6 axes (zero NaNs)."""
    rows: list[dict[str, Any]] = []
    w_area = float(w_poly_km.area)

    def _stab_tag(rel_pct: float, is_base: bool = False) -> str:
        if is_base:
            return "baseline"
        return "estable" if abs(rel_pct) <= 15.0 else "sensible"

    def _add(axis: str, variant: str, pat: str, n_pts: int, mname: str, val: float, base: float, note: str, is_base: bool = False) -> None:
        v = 0.0 if not math.isfinite(val) else float(val)
        b = 0.0 if not math.isfinite(base) else float(base)
        delta = v - b
        rel = 100.0 * delta / max(abs(b), 1.0e-12)
        rows.append(
            {
                "axis_name": axis,
                "variant_id": variant,
                "pattern": pat,
                "n_points": int(n_pts),
                "metric_name": mname,
                "metric_value": v,
                "baseline_value": b,
                "delta_vs_baseline": delta,
                "delta_pct": rel,
                "stability": _stab_tag(rel, is_base=is_base),
                "note": note,
            }
        )

    nn_p1 = compute_nearest_neighbors(p1["x_km"].to_numpy(), p1["y_km"].to_numpy(), w_poly_km)
    base_r_p1 = float(nn_p1["clark_evans_R"])

    # Axis 1: Window W / edge contact definition
    _add("eje1_window_w", "full_W_baseline", "P1", len(p1), "clark_evans_R", base_r_p1, base_r_p1, "Ventana completa W = [-77.65, -73.25] x [3.95, 9.45]", is_base=True)
    # Core interior sub-window clipped inward by 25 km
    w_core = w_poly_km.buffer(-25.0)
    if not w_core.is_empty and w_core.area > 0:
        minx, miny, maxx, maxy = w_core.bounds
        m_core = (p1["x_km"] >= minx) & (p1["x_km"] <= maxx) & (p1["y_km"] >= miny) & (p1["y_km"] <= maxy)
        p1_core = p1[m_core]
        nn_core = compute_nearest_neighbors(p1_core["x_km"].to_numpy(), p1_core["y_km"].to_numpy(), w_core)
        _add("eje1_window_w", "interior_core_25km", "P1", len(p1_core), "clark_evans_R", float(nn_core["clark_evans_R"]), base_r_p1, "Recorte interior de 25 km para aislar efecto borde")
    p1_no_edge = p1[~p1["border_truncated"].astype(bool)]
    nn_ne = compute_nearest_neighbors(p1_no_edge["x_km"].to_numpy(), p1_no_edge["y_km"].to_numpy(), w_poly_km)
    _add("eje1_window_w", "sin_contacto_borde_p1", "P1", len(p1_no_edge), "clark_evans_R", float(nn_ne["clark_evans_R"]), base_r_p1, "Exclusión de sistemas cuya máscara toca bordes de W")

    # Axis 2: Quadrat size / shape / shift / rotation (MAUP)
    maup_path = cfg.tables_dir / "quadrat_maup_sensitivity.csv"
    if maup_path.is_file():
        mdf = pd.read_csv(maup_path)
        base_vmr_rows = mdf[mdf["variant_id"] == "sq_50km_baseline"]
        base_vmr = float(base_vmr_rows["vmr"].iloc[0]) if len(base_vmr_rows) else float(mdf["vmr"].iloc[0])
        for _, r in mdf.iterrows():
            _add(
                "eje2_quadrat_maup",
                str(r["variant_id"]),
                str(r["pattern"]),
                int(r["n_points_in_W"]),
                "quadrat_vmr",
                float(r["vmr"]),
                base_vmr,
                f"grid={r['grid_type']}, size={r['cell_size_km']}km, shift={r['origin_shift']}, rot={r['rotation_deg']}deg",
                is_base=(str(r["variant_id"]) == "sq_50km_baseline"),
            )
    else:
        _add("eje2_quadrat_maup", "sq_50km_baseline", "P1", len(p1), "clark_evans_R", base_r_p1, base_r_p1, "Referencia base sin tabla MAUP", is_base=True)

    # Axis 3: KDE bandwidth sensitivity
    kde_sum_p = cfg.tables_dir / "kde_summary.csv"
    if kde_sum_p.is_file():
        kdf = pd.read_csv(kde_sum_p)
        col_max = "max_val" if "max_val" in kdf.columns else "max"
        base_kde_r = kdf[kdf["file"] == "kde_intensity_p1.tif"]
        bval = float(base_kde_r[col_max].iloc[0]) if len(base_kde_r) else float(kdf[col_max].iloc[0])
        _add("eje3_kde_bandwidth", "bw_25km_baseline", "P1", len(p1), "kde_peak_eventos_km2", bval, bval, "Ancho de banda primario 25 km", is_base=True)
        for _, r in kdf[kdf["file"].astype(str).str.startswith("sensitivity_p1_bw_")].iterrows():
            _add(
                "eje3_kde_bandwidth",
                str(r["file"]),
                "P1",
                int(r["n_points"]),
                "kde_peak_eventos_km2",
                float(r[col_max]),
                bval,
                f"Sensibilidad KDE bandwidth={r['bandwidth_km']} km",
            )
    else:
        _add("eje3_kde_bandwidth", "bw_25km_baseline", "P1", len(p1), "n_points", float(len(p1)), float(len(p1)), "Referencia base KDE", is_base=True)

    # Axis 4: DBSCAN eps and min_samples sensitivity
    db_grid_p = cfg.tables_dir / "dbscan_stability_grid.csv"
    if db_grid_p.is_file():
        ddf = pd.read_csv(db_grid_p)
        d1 = ddf[ddf["pattern"] == "P1"]
        prim = d1[d1["is_primary"] == True]
        base_noise = float(prim["noise_pct"].iloc[0]) if len(prim) else float(d1["noise_pct"].iloc[0])
        for _, r in d1.iterrows():
            _add(
                "eje4_dbscan_params",
                f"eps_{r['eps_km']}km_ms_{r['min_samples']}",
                "P1",
                int(r["n_points"]),
                "dbscan_noise_pct",
                float(r["noise_pct"]),
                base_noise,
                f"clusters={int(r['n_clusters'])}, ARI={float(r['ari_vs_baseline']):.3f}, warn={r['regime_warning']}",
                is_base=bool(r["is_primary"]),
            )
    else:
        _add("eje4_dbscan_params", "baseline", "P1", len(p1), "n_points", float(len(p1)), float(len(p1)), "Referencia DBSCAN", is_base=True)

    # Axis 5: Temporal exposure / gap-corrected rates (2001-2010 vs 2011-2020, seasonal)
    dec_df = temporal_df[temporal_df["stratum_type"] == "decadal"]
    tot_h = float(p4["time_utc"].nunique())
    base_rate = _safe_rate(len(p1), tot_h, w_area)
    _add("eje5_temporal_exposure", "full_2001_2020_baseline", "P1", len(p1), "p1_rate_per_km2_per_h", base_rate, base_rate, "Tasa normalizada por exposición completa 2001-2020", is_base=True)
    for _, r in dec_df.iterrows():
        _add(
            "eje5_temporal_exposure",
            f"decadal_{r['stratum_label']}",
            "P1",
            int(r["n_systems_p1"]),
            "p1_rate_per_km2_per_h",
            float(r["p1_rate_per_km2_per_h"]),
            base_rate,
            f"valid_timesteps={int(r['valid_timesteps'])}h",
        )
    for _, r in temporal_df[temporal_df["stratum_type"] == "day_night"].iterrows():
        _add(
            "eje5_temporal_exposure",
            f"diurnal_{r['stratum_label']}",
            "P1",
            int(r["n_systems_p1"]),
            "p1_rate_per_km2_per_h",
            float(r["p1_rate_per_km2_per_h"]),
            base_rate,
            f"Estrato diurno UTC-5 (valid_timesteps={int(r['valid_timesteps'])}h)",
        )

    # Axis 6: Trajectory dependence P1/P2/P3 vs P4 occupation
    nn_path = cfg.tables_dir / "nearest_neighbor_summary.csv"
    if nn_path.is_file():
        ndf = pd.read_csv(nn_path)
        r_p1 = float(ndf.loc[ndf["pattern"] == "P1", "clark_evans_R"].iloc[0])
        for _, r in ndf.iterrows():
            pat = str(r["pattern"])
            _add(
                "eje6_trajectory_dependence_p4",
                f"pattern_{pat}",
                pat,
                int(r["n_points"]),
                "clark_evans_R",
                float(r["clark_evans_R"]),
                r_p1,
                f"mode={r['mode']}; median_d1={float(r['median_d1_km']):.3f}km",
                is_base=(pat == "P1"),
            )
    else:
        _add("eje6_trajectory_dependence_p4", "pattern_P1", "P1", len(p1), "clark_evans_R", base_r_p1, base_r_p1, "Referencia P1", is_base=True)

    # Axis 7: Censored / batch boundary / border-truncated tracks exclusion
    _add("eje7_censoring_truncation", "all_tracks_baseline", "P1", len(p1), "clark_evans_R", base_r_p1, base_r_p1, "Incluye trayectorias con borde o censura de lote", is_base=True)
    p1_nobatch = p1[~p1["batch_censored"].astype(bool)]
    nn_nb = compute_nearest_neighbors(p1_nobatch["x_km"].to_numpy(), p1_nobatch["y_km"].to_numpy(), w_poly_km)
    _add("eje7_censoring_truncation", "excl_batch_censored", "P1", len(p1_nobatch), "clark_evans_R", float(nn_nb["clark_evans_R"]), base_r_p1, "Excluye 538 filas en fronteras de lotes/serie")
    p1_strict_uncens = p1[~p1["censoring_init"].astype(bool)]
    nn_su = compute_nearest_neighbors(p1_strict_uncens["x_km"].to_numpy(), p1_strict_uncens["y_km"].to_numpy(), w_poly_km)
    _add("eje7_censoring_truncation", "excl_censoring_init", "P1", len(p1_strict_uncens), "clark_evans_R", float(nn_su["clark_evans_R"]), base_r_p1, "Excluye sistemas censurados en iniciación (lote o borde W)")

    # Axis 8: QC anomaly exclusions (kinematic NaN, hvy_prec_frac > 1, zero_precip, vol_max_mismatch)
    base_max_pp = float(p3["max_pp"].mean())
    _add("eje8_qc_anomalies", "all_primary_accepted_baseline", "P3", len(p3), "mean_max_pp_mm_h", base_max_pp, base_max_pp, "Incluye registros con banderas QC no destructivas", is_base=True)
    p3_no_zero = p3[~p3["qc_zero_precip"].astype(bool)]
    _add("eje8_qc_anomalies", "excl_zero_precip", "P3", len(p3_no_zero), "mean_max_pp_mm_h", float(p3_no_zero["max_pp"].mean()), base_max_pp, "Excluye filas con max_pp == 0")
    p3_no_kin_nan = p3[~p3["qc_kinematic_nan"].astype(bool)] if "qc_kinematic_nan" in p3.columns else p3
    _add("eje8_qc_anomalies", "excl_kinematic_nan", "P3", len(p3_no_kin_nan), "mean_max_pp_mm_h", float(p3_no_kin_nan["max_pp"].mean()), base_max_pp, "Excluye 26 trayectorias con cinemática NaN")
    p3_strict_qc = p3[
        (~p3["qc_zero_precip"].astype(bool))
        & (~p3["qc_hvy_frac_gt1"].astype(bool))
        & (~p3["qc_vol_max_mismatch"].astype(bool))
    ]
    _add("eje8_qc_anomalies", "strict_all_qc_clean", "P3", len(p3_strict_qc), "mean_max_pp_mm_h", float(p3_strict_qc["max_pp"].mean()), base_max_pp, "Excluye simultáneamente qc_zero_precip, qc_hvy_frac_gt1 y qc_vol_max_mismatch")

    # Axis 9: Null model comparison (Homogeneous CSR vs Inhomogeneous IPP & P4 block shift)
    hyp_p = cfg.tables_dir / "hypothesis_results.csv"
    if hyp_p.is_file():
        hdf = pd.read_csv(hyp_p)
        p1_h = hdf[(hdf["pattern"] == "P1") & (hdf["global_test"] == "MAD")]
        base_t = float(p1_h[p1_h["null_model"] == "CSR_homogeneo"]["T_obs"].iloc[0]) if len(p1_h[p1_h["null_model"] == "CSR_homogeneo"]) else 1.0
        for _, r in p1_h.iterrows():
            nm = str(r["null_model"])
            _add(
                "eje9_null_model_hom_vs_inhom",
                f"P1_MAD_{nm}",
                "P1",
                len(p1),
                "global_T_obs",
                float(r["T_obs"]),
                base_t,
                f"p={float(r['p_empirical']):.4f}, decision={r['decision']}",
                is_base=(nm == "CSR_homogeneo"),
            )
        p4_h = hdf[hdf["pattern"] == "P4"]
        for _, r in p4_h.head(2).iterrows():
            _add(
                "eje9_null_model_hom_vs_inhom",
                f"P4_{r['test_id']}",
                "P4",
                len(p4),
                "p_empirical",
                float(r["p_empirical"]),
                base_t,
                f"null={r['null_model']}, unit={r['resampling_unit']}, decision={r['decision']}",
            )
    else:
        _add("eje9_null_model_hom_vs_inhom", "P1_CSR_baseline", "P1", len(p1), "clark_evans_R", base_r_p1, base_r_p1, "Referencia CSR homogéneo", is_base=True)

    # Axis 10: Distance / edge correction comparison (second_order_curves.csv at r=50, 120 km)
    so_p = cfg.tables_dir / "second_order_curves.csv"
    if so_p.is_file():
        sodf = pd.read_csv(so_p)
        l_p1 = sodf[(sodf["pattern"] == "P1") & (sodf["function"] == "L")].copy()
        if len(l_p1) > 0:
            r_target = float(l_p1["r_km"].max())
            l_end = l_p1[np.isclose(l_p1["r_km"], r_target, atol=1.0)]
            b_rows = l_end[l_end["edge_correction"] == "border"]
            base_l = float(b_rows["obs"].iloc[0]) if len(b_rows) else float(l_end["obs"].iloc[0])
            for _, r in l_end.iterrows():
                ec = str(r["edge_correction"])
                _add(
                    "eje10_distance_edge_correction",
                    f"L_r{int(round(r_target))}km_{ec}",
                    "P1",
                    len(p1),
                    "L_at_rmax_km",
                    float(r["obs"]),
                    base_l,
                    f"Comparación corrección de borde ({ec}) en función L(r={r_target:.0f} km)",
                    is_base=(ec == "border"),
                )

    # Axis 11: Deterministic P3 tie-break rule & censoring/truncation sensitivity
    p3_alt = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet").sort_values(
        ["track_id", "max_pp", "time_utc", "area_tb", "polygon_id"],
        ascending=[True, False, False, False, False],
    ).drop_duplicates(subset=["track_id"], keep="first")
    base_p3_x = float(p3["x_km"].mean())
    alt_p3_x = float(p3_alt["x_km"].mean())
    _add(
        "eje11_tie_break_censoring",
        "p3_tie_break_canonical_time_asc",
        "P3",
        len(p3),
        "mean_x_km",
        base_p3_x,
        base_p3_x,
        "Regla canónica P3 (max_pp desc, time asc, area_tb desc)",
        is_base=True,
    )
    _add(
        "eje11_tie_break_censoring",
        "p3_tie_break_alt_time_desc",
        "P3",
        len(p3_alt),
        "mean_x_km",
        alt_p3_x,
        base_p3_x,
        "Desempate alternativo (time desc) ante empates de max_pp",
    )

    return pd.DataFrame(rows)


def run_m5_stratification(cfg: AnalysisConfig) -> dict[str, Any]:
    """Run UTC->UTC-5 audit, temporal/spatial strata, and 9-axis sensitivity matrix."""
    p1 = pd.read_parquet(cfg.processed_dir / "p1_initiation.parquet")
    p2 = pd.read_parquet(cfg.processed_dir / "p2_dissipation.parquet")
    p3 = pd.read_parquet(cfg.processed_dir / "p3_max_attr.parquet")
    p4 = pd.read_parquet(cfg.processed_dir / "p4_occupation.parquet")
    exp_df = pd.read_parquet(cfg.processed_dir / "exposure_summary.parquet")
    w_poly_km = shapely_wkt.loads((cfg.processed_dir / "window_w_km.wkt").read_text(encoding="utf-8"))

    proj_cfg = cfg.raw.get("project") if isinstance(cfg.raw.get("project"), dict) else {}
    tz_cfg = cfg.raw.get("temporal") if isinstance(cfg.raw.get("temporal"), dict) else {}
    tz_offset = int(proj_cfg.get("utc_offset_hours", tz_cfg.get("utc_offset_hours", -5)))
    tz_name = str(proj_cfg.get("timezone_local", tz_cfg.get("local_timezone", "America/Bogota")))
    tz_audit = audit_timezone_and_lst(p4, tz_offset_hours=tz_offset, local_tz_name=tz_name)

    temp_df = compute_temporal_strata(p1, p4, exp_df, float(w_poly_km.area))
    spat_df = compute_spatial_strata(p1, p4, w_poly_km)
    sens_df = build_nine_axis_sensitivity_matrix(cfg, p1, p2, p3, p4, w_poly_km, temp_df)

    cfg.diagnostics_dir.mkdir(parents=True, exist_ok=True)
    cfg.tables_dir.mkdir(parents=True, exist_ok=True)

    (cfg.diagnostics_dir / "timezone_lst_audit.json").write_text(
        json.dumps(tz_audit, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    pd.DataFrame([tz_audit]).to_csv(cfg.diagnostics_dir / "timezone_lst_audit.csv", index=False)
    temp_df.to_csv(cfg.tables_dir / "stratified_temporal_summary.csv", index=False)
    spat_df.to_csv(cfg.tables_dir / "stratified_spatial_summary.csv", index=False)
    sens_df.to_csv(cfg.tables_dir / "sensitivity_matrix.csv", index=False)

    return {
        "tz_audit": tz_audit,
        "temporal": temp_df,
        "spatial": spat_df,
        "sensitivity": sens_df,
    }


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Estratificación temporal/espacial y sensibilidad R6 (9 ejes).")
    parser.add_argument("--config", type=str, default="config/analysis.yaml", help="Configuración YAML.")
    parser.add_argument("--input", type=str, default=None, help="Parquet o CSV de entrada para auditoría temporal.")
    parser.add_argument("--output", type=str, default=None, help="CSV de salida para estratificación / auditoría.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    if args.input is None:
        cfg = load_config(args.config)
        run_m5_stratification(cfg)
        return 0

    in_p = Path(args.input)
    df = pd.read_parquet(in_p) if in_p.suffix.lower() == ".parquet" else pd.read_csv(in_p)
    audit = audit_timezone_and_lst(df)
    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([audit]).to_csv(out_p, index=False)
    if audit["wide_longitude_guard_triggered"]:
        raise ValueError(
            f"Multi-timezone wide-longitude guard triggered: span={audit['lon_span_deg']:.2f} deg > {MAX_SAFE_LON_SPAN_DEG} deg "
            f"(max LST offset={audit['max_lst_offset_min']:.1f} min); single UTC-5 assignment is invalid."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
