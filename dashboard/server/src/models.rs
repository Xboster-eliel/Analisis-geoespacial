//! Typed data models and resilient CSV deserializers for Part 1 scientific outputs.

use serde::{Deserialize, Deserializer, Serialize};

pub fn de_opt_f64<'de, D>(deserializer: D) -> Result<Option<f64>, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    let trimmed = raw.trim();
    if trimmed.is_empty()
        || trimmed.eq_ignore_ascii_case("nan")
        || trimmed.eq_ignore_ascii_case("na")
        || trimmed.eq_ignore_ascii_case("null")
        || trimmed.eq_ignore_ascii_case("inf")
        || trimmed.eq_ignore_ascii_case("-inf")
    {
        return Ok(None);
    }
    match trimmed.parse::<f64>() {
        Ok(val) if val.is_finite() => Ok(Some(val)),
        Ok(_) => Ok(None),
        Err(err) => Err(serde::de::Error::custom(format!(
            "invalid f64 '{trimmed}': {err}"
        ))),
    }
}

pub fn de_f64_lenient<'de, D>(deserializer: D) -> Result<f64, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    let trimmed = raw.trim();
    if trimmed.is_empty() || trimmed.eq_ignore_ascii_case("nan") {
        return Ok(0.0);
    }
    trimmed
        .parse::<f64>()
        .map_err(|err| serde::de::Error::custom(format!("invalid f64 '{trimmed}': {err}")))
}

pub fn de_opt_u64<'de, D>(deserializer: D) -> Result<Option<u64>, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    let trimmed = raw.trim();
    if trimmed.is_empty() || trimmed.eq_ignore_ascii_case("nan") {
        return Ok(None);
    }
    if let Ok(v) = trimmed.parse::<u64>() {
        return Ok(Some(v));
    }
    if let Ok(f) = trimmed.parse::<f64>()
        && f.is_finite()
        && f >= 0.0
    {
        return Ok(Some(f.round() as u64));
    }
    Err(serde::de::Error::custom(format!("invalid u64 '{trimmed}'")))
}

pub fn de_u64_lenient<'de, D>(deserializer: D) -> Result<u64, D::Error>
where
    D: Deserializer<'de>,
{
    de_opt_u64(deserializer).map(|v| v.unwrap_or(0))
}

pub fn de_i64_lenient<'de, D>(deserializer: D) -> Result<i64, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return Ok(0);
    }
    if let Ok(v) = trimmed.parse::<i64>() {
        return Ok(v);
    }
    if let Ok(f) = trimmed.parse::<f64>()
        && f.is_finite()
    {
        return Ok(f.round() as i64);
    }
    Err(serde::de::Error::custom(format!("invalid i64 '{trimmed}'")))
}

pub fn de_py_bool<'de, D>(deserializer: D) -> Result<bool, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    let trimmed = raw.trim();
    if trimmed.eq_ignore_ascii_case("true") || trimmed == "1" {
        Ok(true)
    } else if trimmed.eq_ignore_ascii_case("false") || trimmed == "0" || trimmed.is_empty() {
        Ok(false)
    } else {
        Err(serde::de::Error::custom(format!(
            "invalid bool '{trimmed}'"
        )))
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CentrographyRow {
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_x_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_y_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub median_x_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub median_y_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub manhattan_x_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub manhattan_y_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub weighted_mean_x_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub weighted_mean_y_km: Option<f64>,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub std_distance_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub sde_major_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub sde_minor_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub sde_angle_deg: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub anisotropy: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub hull_area_km2: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub mrr_area_km2: Option<f64>,
    pub pattern: String,
    #[serde(default)]
    pub weight_col: Option<String>,
    #[serde(default, deserialize_with = "de_opt_f64")]
    pub weighted_area_x_km: Option<f64>,
    #[serde(default, deserialize_with = "de_opt_f64")]
    pub weighted_area_y_km: Option<f64>,
    #[serde(default)]
    pub occupation_note: Option<String>,
    #[serde(default)]
    pub stratum: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct QuadratSummaryRow {
    pub grid_type: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub cell_size_km: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_cells: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points_total: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points_in_w: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub sum_area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub window_area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub chi2: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub df: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p_chi2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p_mc: f64,
    #[serde(rename = "M_sims", deserialize_with = "de_u64_lenient")]
    pub m_sims: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub vmr: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub morisita: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub pct_expected_lt_5: f64,
    #[serde(deserialize_with = "de_py_bool")]
    pub chi2_assumption_violated: bool,
    #[serde(deserialize_with = "de_py_bool")]
    pub sparse_warning: bool,
    pub pattern: String,
    #[serde(default)]
    pub occupation_note: Option<String>,
    #[serde(default)]
    pub variant_id: Option<String>,
    #[serde(default)]
    pub origin_shift: Option<String>,
    #[serde(default, deserialize_with = "de_opt_f64")]
    pub rotation_deg: Option<f64>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct QuadratSummaryCsvRaw {
    pub grid_type: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub cell_size_km: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_cells: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points_total: u64,
    #[serde(rename = "n_points_in_W", deserialize_with = "de_u64_lenient")]
    pub n_points_in_w: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub sum_area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub window_area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub chi2: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub df: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p_chi2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p_mc: f64,
    #[serde(rename = "M_sims", deserialize_with = "de_u64_lenient")]
    pub m_sims: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub vmr: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub morisita: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub pct_expected_lt_5: f64,
    #[serde(deserialize_with = "de_py_bool")]
    pub chi2_assumption_violated: bool,
    #[serde(deserialize_with = "de_py_bool")]
    pub sparse_warning: bool,
    pub pattern: String,
    #[serde(default)]
    pub occupation_note: Option<String>,
    #[serde(default)]
    pub variant_id: Option<String>,
    #[serde(default)]
    pub origin_shift: Option<String>,
    #[serde(default, deserialize_with = "de_opt_f64")]
    pub rotation_deg: Option<f64>,
}

impl From<QuadratSummaryCsvRaw> for QuadratSummaryRow {
    fn from(r: QuadratSummaryCsvRaw) -> Self {
        Self {
            grid_type: r.grid_type,
            cell_size_km: r.cell_size_km,
            n_cells: r.n_cells,
            n_points_total: r.n_points_total,
            n_points_in_w: r.n_points_in_w,
            sum_area_km2: r.sum_area_km2,
            window_area_km2: r.window_area_km2,
            chi2: r.chi2,
            df: r.df,
            p_chi2: r.p_chi2,
            p_mc: r.p_mc,
            m_sims: r.m_sims,
            vmr: r.vmr,
            morisita: r.morisita,
            pct_expected_lt_5: r.pct_expected_lt_5,
            chi2_assumption_violated: r.chi2_assumption_violated,
            sparse_warning: r.sparse_warning,
            pattern: r.pattern,
            occupation_note: r.occupation_note,
            variant_id: r.variant_id,
            origin_shift: r.origin_shift,
            rotation_deg: r.rotation_deg,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct KdeSummaryRow {
    pub estimator: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub bandwidth_km: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub grid_res_km: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub nx: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub ny: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_valid_pixels: u64,
    #[serde(rename = "integral_over_W", deserialize_with = "de_f64_lenient")]
    pub integral_over_w: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub min_val: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub max_val: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_val: f64,
    pub file: String,
    pub pattern: String,
    pub mark_col: String,
    pub units: String,
    pub denominator: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NearestNeighborRow {
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub window_area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub window_perimeter_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub min_d1_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_d1_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub median_d1_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_d2_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_d3_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_d1_naive_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub median_d1_naive_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub mean_d1_intra_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub median_d1_intra_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub mean_d1_inter_km: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub median_d1_inter_km: Option<f64>,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub expected_d1_naive_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub expected_d1_donnelly_km: f64,
    #[serde(rename = "clark_evans_R_naive", deserialize_with = "de_f64_lenient")]
    pub clark_evans_r_naive: f64,
    #[serde(rename = "clark_evans_R", deserialize_with = "de_f64_lenient")]
    pub clark_evans_r: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub clark_evans_z: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub clark_evans_p: f64,
    pub pattern: String,
    pub mode: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SecondOrderCurveRow {
    pub pattern: String,
    pub function: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub r_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub obs: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub theo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub lo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub hi: Option<f64>,
    pub edge_correction: String,
    pub null_model: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HypothesisResultRow {
    pub test_id: String,
    pub pattern: String,
    pub function: String,
    pub null_model: String,
    pub edge_correction: String,
    pub r_range_km: String,
    #[serde(rename = "M_sims", deserialize_with = "de_u64_lenient")]
    pub m_sims: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub seed: u64,
    pub global_test: String,
    #[serde(rename = "T_obs", deserialize_with = "de_f64_lenient")]
    pub t_obs: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p_empirical: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub alpha: f64,
    pub decision: String,
    pub resampling_unit: String,
    #[serde(deserialize_with = "de_opt_f64")]
    pub window_area_km2: Option<f64>,
    #[serde(default)]
    pub mark_col: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MarkedSummaryRow {
    pub pattern: String,
    pub mark_col: String,
    pub units: String,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_total: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_valid: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_nan: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub std: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub min: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub q25: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub median: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub q75: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub q90: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub max: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub iqr: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MarkCorrelationRow {
    pub pattern: String,
    pub mark_x: String,
    pub mark_y: String,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_pairs: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub spearman_rho: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub spearman_p: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub pearson_r: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub pearson_p: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MarkFunctionRow {
    pub pattern: String,
    pub mark_col: String,
    pub function: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub r_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub obs: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub theo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub lo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub hi: Option<f64>,
    pub edge_correction: String,
    pub rlabel_mode: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CrossTypeFunctionRow {
    pub pattern: String,
    pub mark_col: String,
    #[serde(deserialize_with = "de_py_bool")]
    pub type_i: bool,
    #[serde(deserialize_with = "de_py_bool")]
    pub type_j: bool,
    pub function: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub r_km: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub obs: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub theo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub lo: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub hi: Option<f64>,
    pub edge_correction: String,
    pub rlabel_mode: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct P5SubsetRow {
    pub subset_id: String,
    pub base_pattern: String,
    pub mark_col: String,
    pub criterion: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub threshold_low: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub threshold_high: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub exposure_hours: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub events_per_km2_per_valid_step: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub exposure_controlled_rate: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DbscanStabilityRow {
    pub pattern: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub eps_km: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub min_samples: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_clusters: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_noise: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub noise_pct: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub largest_cluster_frac: f64,
    #[serde(deserialize_with = "de_opt_f64")]
    pub silhouette: Option<f64>,
    #[serde(deserialize_with = "de_opt_f64")]
    pub ari_vs_baseline: Option<f64>,
    pub regime_warning: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub elbow_eps_km: f64,
    #[serde(deserialize_with = "de_py_bool")]
    pub is_primary: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DbscanKdistRow {
    pub pattern: String,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub rank: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub k: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub distance_km: f64,
    #[serde(deserialize_with = "de_py_bool")]
    pub is_elbow: bool,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub elbow_eps_km: f64,
}

#[derive(Debug, Clone, Deserialize)]
pub struct DbscanAssignmentCsvRow {
    #[serde(deserialize_with = "de_f64_lenient")]
    pub x_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub y_km: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub max_pp: f64,
    #[serde(deserialize_with = "de_i64_lenient")]
    pub dbscan_cluster_id: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ContrastMethodRow {
    pub method: String,
    pub concept: String,
    pub output_variable: String,
    pub spatial_support: String,
    pub cardinality_p1_or_total: String,
    pub noise_concept: String,
    pub edge_treatment: String,
    pub interpretation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StratifiedTemporalRow {
    pub stratum_type: String,
    pub stratum_label: String,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_systems_p1: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_observations_p4: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub valid_timesteps: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub area_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p1_rate_per_km2_per_h: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p4_rate_per_km2_per_h: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p1_mean_max_pp: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p1_median_area_tb: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StratifiedSpatialRow {
    pub stratum_id: String,
    pub scope_role: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub area_km2: f64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_systems_p1: u64,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_observations_p4: u64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p1_intensity_km2: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub p1_rate_per_km2_per_h: f64,
    #[serde(rename = "clark_evans_R", deserialize_with = "de_f64_lenient")]
    pub clark_evans_r: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub mean_max_pp: f64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SensitivityRow {
    pub axis_name: String,
    pub variant_id: String,
    pub pattern: String,
    #[serde(deserialize_with = "de_u64_lenient")]
    pub n_points: u64,
    pub metric_name: String,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub metric_value: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub baseline_value: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub delta_vs_baseline: f64,
    #[serde(deserialize_with = "de_f64_lenient")]
    pub delta_pct: f64,
    pub stability: String,
    pub note: String,
}

#[derive(Debug, Clone, Deserialize)]
pub struct MethodTraceCsvRaw {
    pub method_id: String,
    pub method_name: String,
    pub source_primary: String,
    pub source_type: String,
    #[serde(deserialize_with = "de_py_bool")]
    pub prof_original_flag: bool,
    pub math_basis: String,
    pub atrackcs_adaptation: String,
    pub implementation_lang: String,
    pub library_fn: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct MethodTracePublic {
    pub method_name: String,
    pub origin_course: bool,
    pub source_primary: String,
    pub source_type: String,
    pub math_basis: String,
    pub adaptation: String,
    pub implementation_lang: String,
    pub library_fn: String,
}
