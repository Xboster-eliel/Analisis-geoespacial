export type ChapterId =
  | "inicio"
  | "replay_mcs"
  | "cap1"
  | "cap2"
  | "cap3"
  | "cap4"
  | "cap5"
  | "cap6"
  | "cap7"
  | "cap8"
  | "cap9"
  | "cap10"
  | "cap11"
  | "cap20_gauss"
  | "cap20_logit"
  | "cap20_pois"
  | "cap20_nb"
  | "cap20_zi"
  | "cap12"
  | "cap13"
  | "cap14"
  | "cap15"
  | "cap16"
  | "cap17"
  | "cap18"
  | "cap19_det"
  | "cap20_vario"
  | "cap21_kriging"
  | "cap22_gp_foundations"
  | "cap23_gp_kriging_ext";

export type DatasetId = "P1" | "P2" | "P3" | "P4" | "P5" | "P6_1" | "P6_2";

export type GlmDomain = "point" | "areal";

export type MrdcSubtabId =
  | "metodologia"
  | "resultados"
  | "discusion"
  | "conclusion";

export interface DatasetCatalogItem {
  id: DatasetId;
  short_label: string;
  label: string;
  n_points: number;
  n_tracks: number;
  is_lagrangian: boolean;
  primary_mark: string;
  primary_mark_label: string;
  primary_mark_unit: string;
  description: string;
}

export interface ShiftCentrographyRow {
  pattern: string;
  group: string;
  stratum: string;
  n_points: number;
  mean_x_km: number;
  mean_y_km: number;
  median_x_km: number;
  median_y_km: number;
  std_distance_km: number;
  sde_major_km: number;
  sde_minor_km: number;
  sde_angle_deg: number;
  anisotropy: number;
  weighted_mean_x_km?: number;
  weighted_mean_y_km?: number;
  shift_from_unweighted_km?: number;
}

export interface QuadratCellGeometry {
  cell_id: string;
  area_km2: number;
  rings: number[][][];
}

export interface ParametricFirstOrderResponse {
  dataset: DatasetId;
  centrography_all: CentrographyRow[];
  centrography: CentrographyRow;
  temporal_shifts: ShiftCentrographyRow[];
  weighted_shifts: ShiftCentrographyRow[];
  quadrats_summary: QuadratRow[];
  quadrat_geometries: Record<string, QuadratCellGeometry[]>;
  quadrat_cell_values: Record<
    string,
    Array<{ cell_id: string; area_km2?: number; o_k: number; e_k: number; intensity_km2: number }>
  >;
  kde_summary: KdeSummaryRow[];
  nearest_neighbor: NearestNeighborRow;
  maup: QuadratRow[];
}

export interface ParametricClusteringResponse {
  dataset: DatasetId;
  n_total: number;
  n_evaluated: number;
  stability_grid: DbscanStabilityRow[];
  kdist: DbscanKdistRow[];
  points: Array<[number, number, number, number]>;
  contrast_table: ContrastMethodRow[];
}

export interface ParametricMarkedTemporalResponse {
  dataset: DatasetId;
  r_reference_pattern: string;
  summary: MarkedSummaryRow[];
  correlations: MarkCorrelationRow[];
  temporal: StratifiedTemporalRow[];
  cumulative_age_profile: Array<{
    hour_step: number;
    n_steps: number;
    mean_max_pp: number;
    median_area_tb: number;
    mean_hvy_frac: number;
  }>;
  spatial: StratifiedSpatialRow[];
  mark_functions: MarkFunctionRow[];
  cross_type_functions: CrossTypeFunctionRow[];
  p5_subsets: P5SubsetRow[];
}

export interface OverviewResponse {
  study: {
    title: string;
    period_utc: string;
    crs: string;
    window_bounds_deg: [number, number, number, number];
    window_area_km2: number;
    window_perimeter_km: number;
    valid_exposure_hours: number;
    n_tracks: number;
    n_observations: number;
    mean_propagation_shift_km: number;
    p1_clark_evans_r: number;
    p4_clark_evans_r_naive: number;
  };
  patterns: Array<{
    id: string;
    label: string;
    n: number;
    unit: string;
    description: string;
  }>;
  questions: Array<{
    id: string;
    subtab: string;
    title: string;
    summary: string;
  }>;
}

export interface MethodTraceItem {
  method_name: string;
  origin_course: boolean;
  source_primary: string;
  source_type: string;
  math_basis: string;
  adaptation: string;
  implementation_lang: string;
  library_fn: string;
}

export interface CentrographyRow {
  n_points: number;
  mean_x_km: number;
  mean_y_km: number;
  median_x_km: number;
  median_y_km: number;
  manhattan_x_km?: number;
  manhattan_y_km?: number;
  weighted_mean_x_km: number | null;
  weighted_mean_y_km: number | null;
  weighted_area_x_km?: number | null;
  weighted_area_y_km?: number | null;
  weighted_dur_x_km?: number | null;
  weighted_dur_y_km?: number | null;
  std_distance_km: number;
  sde_major_km: number | null;
  sde_minor_km: number | null;
  sde_angle_deg: number | null;
  anisotropy: number | null;
  hull_area_km2: number | null;
  mrr_area_km2: number | null;
  pattern: string;
  weight_col?: string | null;
  occupation_note?: string | null;
  stratum?: string | null;
}

export interface QuadratRow {
  grid_type: string;
  grid_label?: string;
  cell_size_km: number;
  n_cells: number;
  n_points_total: number;
  n_points_in_w: number;
  sum_area_km2: number;
  window_area_km2: number;
  chi2: number;
  df: number;
  p_chi2: number;
  p_mc: number;
  M_sims: number;
  vmr: number;
  morisita: number;
  pct_expected_lt_5: number;
  chi2_assumption_violated: boolean;
  sparse_warning: boolean;
  pattern: string;
  occupation_note?: string | null;
  variant_id?: string | null;
  origin_shift?: string | null;
  rotation_deg?: number | null;
}

export interface KdeSummaryRow {
  estimator: string;
  bandwidth_km: number;
  n_points: number;
  grid_res_km: number;
  nx: number;
  ny: number;
  n_valid_pixels: number;
  integral_over_W: number;
  min_val: number;
  max_val: number;
  mean_val: number;
  file: string;
  pattern: string;
  mark_col: string;
  units: string;
  denominator: string;
}

export interface NearestNeighborRow {
  n_points: number;
  window_area_km2: number;
  window_perimeter_km: number;
  min_d1_km: number;
  mean_d1_km: number;
  median_d1_km: number;
  mean_d2_km: number;
  mean_d3_km: number;
  mean_d1_naive_km: number;
  median_d1_naive_km: number;
  mean_d1_intra_km: number | null;
  median_d1_intra_km: number | null;
  mean_d1_inter_km: number | null;
  median_d1_inter_km: number | null;
  expected_d1_naive_km: number;
  expected_d1_donnelly_km: number;
  clark_evans_R_naive: number;
  clark_evans_z_naive?: number;
  clark_evans_p_naive?: number;
  clark_evans_R: number;
  clark_evans_z: number;
  clark_evans_p: number;
  mc_n_simulations?: number;
  mc_mean_d1_km?: number;
  mc_sd_d1_km?: number;
  mc_ci95_lo_km?: number;
  mc_ci95_hi_km?: number;
  mc_R?: number;
  mc_z?: number;
  mc_p_value?: number;
  mc_d1_samples?: number[];
  boot_d1_ci95_lo_km?: number;
  boot_d1_ci95_hi_km?: number;
  boot_d1_se_km?: number;
  pattern: string;
  mode: string;
}

export interface HypothesisRow {
  test_id: string;
  pattern: string;
  function: string;
  null_model: string;
  edge_correction: string;
  r_range_km: string;
  M_sims: number;
  seed: number;
  global_test: string;
  T_obs: number;
  p_empirical: number;
  alpha: number;
  decision: string;
  resampling_unit: string;
  window_area_km2: number | null;
  mark_col?: string | null;
}

export interface FirstOrderResponse {
  centrography: CentrographyRow[];
  temporal_shifts: CentrographyRow[];
  quadrats: QuadratRow[];
  maup: QuadratRow[];
  kde: KdeSummaryRow[];
  nearest_neighbor: NearestNeighborRow[];
  p4_hypothesis_tests: HypothesisRow[];
}

export interface CurvePoint {
  pattern: string;
  function: string;
  r_km: number;
  obs: number | null;
  theo: number | null;
  lo: number | null;
  hi: number | null;
  edge_correction: string;
  null_model: string;
}

export interface RipleyDualCurve {
  domain: "W" | "bbox";
  support_km: number[];
  obs: number[];
  median: number[];
  lo: number[];
  hi: number[];
  simulations: number[][];
}

export interface RipleyDualDataset {
  n_total: number;
  n_sample: number;
  n_simulations: number;
  bbox_km: [number, number, number, number];
  G_W: RipleyDualCurve;
  F_W: RipleyDualCurve;
  G_bbox: RipleyDualCurve;
  F_bbox: RipleyDualCurve;
  K_W: RipleyDualCurve;
  L_W: RipleyDualCurve;
}

export interface SecondOrderResponse {
  pattern: string;
  fn: string;
  null_model: string;
  edge_correction: string;
  available_patterns: string[];
  available_functions: string[];
  available_null_models: string[];
  available_edges: string[];
  points: CurvePoint[];
  ripley_dual?: RipleyDualCurve | null;
  hypothesis_tests: HypothesisRow[];
}

export interface MarkedSummaryRow {
  pattern: string;
  mark_col: string;
  units: string;
  n_total: number;
  n_valid: number;
  n_nan: number;
  mean: number;
  std: number;
  min: number;
  q25: number;
  median: number;
  q75: number;
  q90: number;
  max: number;
  iqr: number;
}

export interface MarkCorrelationRow {
  pattern: string;
  mark_x: string;
  mark_y: string;
  n_pairs: number;
  spearman_rho: number;
  spearman_p: number;
  pearson_r: number;
  pearson_p: number;
}

export interface MarkFunctionRow {
  pattern: string;
  mark_col: string;
  function: string;
  r_km: number;
  obs: number | null;
  theo: number | null;
  lo: number | null;
  hi: number | null;
  edge_correction: string;
  rlabel_mode: string;
}

export interface CrossTypeFunctionRow {
  pattern: string;
  mark_col: string;
  type_i: boolean;
  type_j: boolean;
  function: string;
  r_km: number;
  obs: number | null;
  theo: number | null;
  lo: number | null;
  hi: number | null;
  edge_correction: string;
  rlabel_mode: string;
}

export interface P5SubsetRow {
  subset_id: string;
  base_pattern: string;
  mark_col: string;
  criterion: string;
  threshold_low: number;
  threshold_high: number;
  n_points: number;
  exposure_hours: number;
  area_km2: number;
  events_per_km2_per_valid_step: number;
  exposure_controlled_rate: number;
}

export interface MarkedResponse {
  pattern: string;
  summary: MarkedSummaryRow[];
  correlations: MarkCorrelationRow[];
  mark_functions: MarkFunctionRow[];
  cross_type_functions: CrossTypeFunctionRow[];
  p5_subsets: P5SubsetRow[];
  hypothesis_tests: HypothesisRow[];
}

export interface DbscanStabilityRow {
  pattern: string;
  eps_km: number;
  min_samples: number;
  n_points: number;
  n_clusters: number;
  n_noise: number;
  noise_pct: number;
  largest_cluster_frac: number;
  silhouette: number | null;
  ari_vs_baseline: number | null;
  regime_warning: string;
  elbow_eps_km: number;
  is_primary: boolean;
}

export interface DbscanKdistRow {
  pattern: string;
  rank: number;
  k: number;
  distance_km: number;
  is_elbow: boolean;
  elbow_eps_km: number;
}

export interface ContrastMethodRow {
  method: string;
  concept: string;
  output_variable: string;
  spatial_support: string;
  cardinality_p1_or_total: string;
  noise_concept: string;
  edge_treatment: string;
  interpretation: string;
}

export interface ClusteringResponse {
  pattern: string;
  stability_grid: DbscanStabilityRow[];
  kdist: DbscanKdistRow[];
  points: Array<[number, number, number, number]>;
  contrast_table: ContrastMethodRow[];
}

export interface StratifiedTemporalRow {
  stratum_type: string;
  stratum_label: string;
  n_systems_p1: number;
  n_observations_p4: number;
  valid_timesteps: number;
  area_km2: number;
  p1_rate_per_km2_per_h: number;
  p4_rate_per_km2_per_h: number;
  p1_mean_max_pp: number;
  p1_median_area_tb: number;
}

export interface StratifiedSpatialRow {
  stratum_id: string;
  scope_role: string;
  area_km2: number;
  n_systems_p1: number;
  n_observations_p4: number;
  p1_intensity_km2: number;
  p1_rate_per_km2_per_h: number;
  clark_evans_R: number;
  mean_max_pp: number;
}

export interface TemporalResponse {
  temporal: StratifiedTemporalRow[];
  spatial: StratifiedSpatialRow[];
}

export interface SensitivityRow {
  axis_name: string;
  variant_id: string;
  pattern: string;
  n_points: number;
  metric_name: string;
  metric_value: number;
  baseline_value: number;
  delta_vs_baseline: number;
  delta_pct: number;
  stability: string;
  note: string;
}

export interface SensitivityResponse {
  axis: string;
  axes: string[];
  rows: SensitivityRow[];
}

export interface BasemapData {
  crs: string;
  units: string;
  view_bounds_km: [number, number, number, number];
  window_w: {
    area_km2: number;
    perimeter_km: number;
    bounds_km: [number, number, number, number];
    rings: number[][][];
  };
  countries: Array<{ name: string; iso_a3: string; rings: number[][][] }>;
  coastline: number[][][];
  admin1_lines: number[][][];
}

export interface KdeGridData {
  layer_id: string;
  label: string;
  units: string;
  crs: string;
  nx: number;
  ny: number;
  row_order: string;
  bounds_km: [number, number, number, number];
  min_val: number;
  max_val: number;
  mean_val: number;
  values: Array<number | null>;
}

export interface QuadratGridCell {
  cell_id: string;
  area_km2: number;
  o_k: number;
  e_k: number;
  intensity_km2: number | null;
  pearson_resid: number | null;
  mark_mean: number | null;
  mark_median: number | null;
  rings: number[][][];
}

export interface QuadratGridResponse {
  grid_type: string;
  crs: string;
  units: string;
  cells: QuadratGridCell[];
}

export interface ReferenceItem {
  key: string;
  entry_type: string;
  authors: string;
  year: string;
  title: string;
  venue: string;
  doi: string;
  url: string;
  apa_citation: string;
  category: string;
}

export interface FigureMetaItem {
  figure_id: string;
  title_es: string;
  png_path: string;
  svg_path: string;
  pdf_path: string;
  dpi: number;
  crs: string;
  units: string;
}

export interface ReferencesPayload {
  bibliography: {
    count: number;
    references: ReferenceItem[];
  };
  figures: {
    figures: FigureMetaItem[];
  };
}

// Mentor curriculum extensions
export interface MarginalPatternData {
  n_total: number;
  x_hist: {
    edges_km: number[];
    counts: number[];
    mean_km: number;
    median_km: number;
    std_km: number;
  };
  y_hist: {
    edges_km: number[];
    counts: number[];
    mean_km: number;
    median_km: number;
    std_km: number;
  };
  sample_points: Array<[number, number, number]>;
}

export interface IrregularPolygonRegion {
  region_id: string;
  dept_id?: string;
  label: string;
  department?: string;
  zone: string;
  country?: string;
  lon_deg: number;
  lat_deg: number;
  area_km2: number;
  n_p1: number;
  density_p1_km2: number;
  n_p2: number;
  density_p2_km2: number;
  n_p3: number;
  density_p3_km2: number;
  mean_max_pp_p1: number;
  counts?: Record<string, number>;
  densities?: Record<string, number>;
  mean_max_pp?: Record<string, number>;
  rings: number[][][];
}

export interface PpmModelSpec {
  model_id: string;
  label: string;
  aic: number;
  deviance: number;
  log_likelihood: number;
  pseudo_r2_deviance: number;
  coefficients: Array<{
    term: string;
    label: string;
    estimate: number;
    exp_estimate: number;
    std_err: number;
    z: number;
    p_value: number;
  }>;
}

export interface MentorVisualResponse {
  marginals: {
    patterns: Record<string, MarginalPatternData>;
  };
  irregular_polygons: {
    n_regions: number;
    total_area_km2: number;
    regions: IrregularPolygonRegion[];
  };
  poisson_ppm: {
    quadrature_cell_km: number;
    n_quadrature_cells: number;
    patterns: Record<
      string,
      {
        models: PpmModelSpec[];
        predicted_grid: KdeGridData;
      }
    >;
  };
}

export interface ExtentEnvelopeItem {
  id: string;
  label: string;
  area_km2: number;
  area_pct_of_w: number;
  rings: number[][][];
}

export interface MentorExtentsResponse {
  window_area_km2: number;
  subsets: Record<
    string,
    {
      subset_id: string;
      label: string;
      n_points: number;
      n_unique_locations: number;
      envelopes: ExtentEnvelopeItem[];
      sample_points: Array<[number, number]>;
    }
  >;
}

export interface MentorDistanceResponse {
  csr_comparison: {
    quadrat_50km_obs: {
      n_cells: number;
      chi2: number;
      df: number;
      p_chi2: number;
      vmr: number;
    };
    quadrat_50km_csr: {
      n_cells: number;
      chi2: number;
      df: number;
      p_chi2: number;
      vmr: number;
    };
    obs_sample_points: Array<[number, number]>;
    csr_w_sample_points: Array<[number, number]>;
    csr_alpha_p90_points: Array<[number, number]>;
    by_dataset?: Record<
      string,
      {
        obs_sample_points: Array<[number, number]>;
        csr_w_sample_points: Array<[number, number]>;
        csr_alpha_sample_points?: Array<[number, number]>;
        alpha_shape_rings?: number[][][];
        alpha_area_km2?: number;
        qstat_comparison?: Record<
          string,
          {
            grid_key: string;
            label: string;
            obs_summary: QuadratRow;
            csr_summary: QuadratRow;
            csr_cells: Array<{
              cell_id: string;
              area_km2?: number;
              o_k: number;
              e_k: number;
              intensity_km2: number;
            }>;
          }
        >;
      }
    >;
  };
  ann_multiorder: Record<
    string,
    Array<{ k: number; obs_km: number; theo_csr_km: number; ratio: number }>
  >;
  gf_envelopes: Record<
    string,
    {
      G: Array<{ r_km: number; obs: number; theo: number; lo: number; hi: number }>;
      F: Array<{ r_km: number; obs: number; theo: number; lo: number; hi: number }>;
    }
  >;
  ripley_dual?: Record<string, RipleyDualDataset>;
}

export interface FiveNumStats {
  min: number;
  q25: number;
  median: number;
  q75: number;
  max: number;
  mean: number;
}

export interface MentorHdbscanResponse {
  min_samples: number;
  patterns: Record<
    string,
    {
      runs: Record<
        string,
        {
          min_cluster_size: number;
          n_clusters: number;
          n_noise: number;
          noise_pct: number;
          clusters: Array<{
            cluster_id: number;
            n_points: number;
            hull_area_km2: number;
            hull_rings: number[][][];
            max_pp_stats: FiveNumStats;
            area_tb_stats: FiveNumStats;
            duration_stats?: FiveNumStats;
          }>;
        }
      >;
      primary_mcs: number;
      primary_points: Array<[number, number, number, number]>;
    }
  >;
}

export interface MentorRegionalizationResponse {
  patterns: Record<
    string,
    {
      cophenetic: Array<{ method: string; cophenetic_r: number }>;
      dendrogram: {
        n_subsample: number;
        p_leaves: number;
        cut_height_k4: number;
        icoord: number[][];
        dcoord: number[][];
      };
      ward_silhouette: Array<{ k: number; silhouette: number }>;
      ward_profiles_k4: Array<{
        cluster_id: number;
        n_points: number;
        mean_x_km: number;
        mean_y_km: number;
        mean_max_pp: number;
        median_area_tb: number;
        mean_duration_h: number;
      }>;
      kmeans_sweep: Array<{ k: number; inertia: number; silhouette: number }>;
      kmeans_profiles_k5: Array<{
        cluster_id: number;
        n_points: number;
        mean_x_km: number;
        mean_y_km: number;
        mean_max_pp: number;
        median_area_tb: number;
        mean_duration_h: number;
      }>;
      pca_explained_variance?: [number, number];
      kmeans_distortion_curve?: Array<{
        k: number;
        distortion: number;
        inertia: number;
      }>;
      // [pc1, pc2, k3, k4, k5, k6]
      kmeans_pca_points?: number[][];
      kmeans_pca_by_k?: Record<
        string,
        {
          k: number;
          mean_silhouette: number;
          distortion: number;
          inertia: number;
          centroids_pca: Array<{
            cluster_id: number;
            pc1: number;
            pc2: number;
            n_points: number;
            mean_sil: number;
            neg_frac: number;
          }>;
          silhouette_profiles: Array<{
            cluster_id: number;
            n_points: number;
            mean_sil: number;
            values: number[];
          }>;
        }
      >;
      regionalization: {
        k_regions: number;
        knn_neighbors: number;
        unconstrained: {
          silhouette_marks: number;
          silhouette_space: number;
          mean_spatial_rs_km: number;
          profiles: Array<{
            cluster_id: number;
            n_points: number;
            spatial_rs_km: number;
            mean_max_pp: number;
            median_area_tb: number;
            mean_duration_h: number;
          }>;
        };
        spatially_constrained: {
          silhouette_marks: number;
          silhouette_space: number;
          mean_spatial_rs_km: number;
          profiles: Array<{
            cluster_id: number;
            n_points: number;
            spatial_rs_km: number;
            mean_max_pp: number;
            median_area_tb: number;
            mean_duration_h: number;
          }>;
        };
        knn_sensitivity?: Array<{
          k: number;
          silhouette_marks: number;
          silhouette_space: number;
          mean_spatial_rs_km: number;
        }>;
      };
      // [x_km, y_km, ward_k4, km_k5, reg_nsp, reg_sp, knn_k8?, knn_k25?]
      points: number[][];
    }
  >;
}

export interface GlmGridCell {
  cell_id: string;
  area_km2: number;
  x_km: number;
  y_km: number;
  dist_coast_km: number;
  is_maritime: number;
  rings: number[][][];
}

export interface GlmGaussianResponseSpec {
  label: string;
  n_obs: number;
  specs: Array<{
    spec: string;
    r2: number;
    adj_r2: number;
    aic: number;
    bic: number;
    rmse: number;
    mae: number;
    f_stat: number;
    f_pvalue: number;
  }>;
  coefficients: Array<{
    term: string;
    label: string;
    beta: number;
    se: number;
    t_stat: number;
    p_value: number;
    ci_lo: number;
    ci_hi: number;
    vif: number | null;
  }>;
  diagnostics: {
    r2: number;
    adj_r2: number;
    aic: number;
    bic: number;
    rmse: number;
    mae: number;
    shapiro_w: number;
    shapiro_p: number;
    jb_stat: number;
    jb_p: number;
    qq_points: Array<[number, number]>;
    obs_vs_pred: Array<[number, number]>;
    resid_vs_covs: Record<
      string,
      { label: string; points: Array<[number, number]> }
    >;
  };
  cell_indices: number[];
  cell_maps: {
    obs: number[];
    pred: number[];
    resid: number[];
  };
}

export interface GlmLogisticTarget {
  key: string;
  label: string;
  dep_var_desc: string;
  is_grid: boolean;
  model_summary: {
    n_obs: number;
    n_pos: number;
    prevalence: number;
    df_model: number;
    df_resid: number;
    log_likelihood: number;
    ll_null: number;
    llr_stat: number;
    llr_pvalue: number;
    aic: number;
    bic: number;
    pseudo_r2_mcfadden: number;
    pseudo_r2_cox_snell: number;
    pseudo_r2_nagelkerke: number;
    auc_roc: number;
    youden_threshold: number;
    youden_j: number;
    brier_score: number;
  };
  specs: Array<{
    spec: string;
    aic: number;
    bic: number;
    log_likelihood: number;
    pseudo_r2_mcfadden: number;
    auc_roc: number;
  }>;
  coefficients: Array<{
    term: string;
    label: string;
    beta: number;
    se: number;
    z_stat: number;
    p_value: number;
    odds_ratio: number;
    or_ci_lo: number;
    or_ci_hi: number;
  }>;
  roc_curve: Array<{ fpr: number; tpr: number; threshold: number }>;
  calibration: Array<{
    bin: number;
    n_bin: number;
    mean_pred_prob: number;
    obs_rate: number;
  }>;
  cv_5fold: {
    mean_auc: number;
    std_auc: number;
    mean_acc: number;
    mean_f1: number;
    folds: Array<{
      fold: number;
      auc: number;
      accuracy: number;
      precision: number;
      recall: number;
      f1: number;
    }>;
  };
  eval_y_bin: number[];
  eval_prob: number[];
}

export interface GlmMeanVarBin {
  bin: number;
  n_cells: number;
  mean_y: number;
  var_y: number;
  vmr: number;
  pois_var: number;
  nb_var: number;
}

export interface GlmPoissonRegime {
  key: string;
  label: string;
  primary_summary: {
    n_obs: number;
    df_model: number;
    df_resid: number;
    log_likelihood: number;
    ll_null: number;
    deviance: number;
    null_deviance: number;
    pseudo_r2_deviance: number;
    aic: number;
    bic: number;
    pearson_chi2: number;
    pearson_dispersion: number;
    deviance_dispersion: number;
    cameron_trivedi_t: number;
    cameron_trivedi_p: number;
    obs_zeros: number;
    pred_zeros: number;
    rmse: number;
    mae: number;
  };
  specs: Array<{
    spec: string;
    aic: number;
    deviance: number;
    pearson_disp: number;
    pseudo_r2: number;
    min_pred: number;
    n_negative_preds: number;
  }>;
  coefficients: Array<{
    term: string;
    label: string;
    beta: number;
    se: number;
    z_stat: number;
    p_value: number;
    irr: number;
    irr_ci_lo: number;
    irr_ci_hi: number;
  }>;
  mean_var_bins: GlmMeanVarBin[];
  link_curve_1d: Array<{
    x_km: number;
    obs_rate_1000: number;
    identity_rate_1000: number;
    log_linear_rate_1000: number;
    log_quad_rate_1000: number;
  }>;
  obs_vs_pred: Array<[number, number]>;
  cell_maps: {
    obs: number[];
    pred: number[];
    diff: number[];
    pearson_resid: number[];
  };
}

export interface GlmNegBinRegime {
  key: string;
  label: string;
  summary: {
    alpha: number;
    alpha_se: number;
    theta: number;
    log_likelihood: number;
    aic: number;
    bic: number;
    pseudo_r2: number;
    delta_aic_vs_poisson: number;
    lr_stat_vs_poisson: number;
    lr_pvalue: number;
    obs_zeros: number;
    pred_zeros: number;
    rmse: number;
    mae: number;
    mean_se_inflation_vs_poisson: number;
  };
  poisson_vs_nb_table: Array<{
    model: string;
    aic: number;
    bic: number;
    log_likelihood: number;
    dispersion_param: string;
    obs_zeros: number;
    pred_zeros: number;
    rmse: number;
    mae: number;
  }>;
  coefficients: Array<{
    term: string;
    label: string;
    beta: number;
    se: number;
    z_stat: number;
    p_value: number;
    irr: number;
    irr_ci_lo: number;
    irr_ci_hi: number;
    poisson_se: number;
    se_ratio_nb_vs_pois: number;
  }>;
  mean_var_bins: GlmMeanVarBin[];
  obs_vs_pred: Array<[number, number]>;
  cell_maps: {
    obs: number[];
    pred: number[];
    diff: number[];
  };
}

export interface GlmZiCoefRow {
  term: string;
  label: string;
  component: string;
  beta: number;
  se: number;
  z_stat: number;
  p_value: number;
  exp_beta: number;
  ci_lo: number;
  ci_hi: number;
}

export interface GlmZeroInflatedRegime {
  key: string;
  label: string;
  summary: {
    obs_zeros: number;
    obs_zero_pct: number;
    mean_struct_zero_prob_zip: number;
    mean_struct_zero_prob_zinb: number;
    best_model_name: string;
    best_aic: number;
    zinb_alpha: number;
    zinb_theta: number;
    vuong_zip_vs_pois: number;
    vuong_zinb_vs_nb: number;
  };
  tournament: Array<{
    model: string;
    aic: number;
    bic: number;
    log_likelihood: number;
    obs_zeros: number;
    pred_zeros: number;
    zero_error: number;
    rmse: number;
    mae: number;
    vuong_z: number;
    converged: boolean;
  }>;
  count_freq_bars: Array<{
    k_label: string;
    obs: number;
    poisson: number;
    negbin: number;
    zip: number;
    zinb: number;
  }>;
  zip_infl_coefs: GlmZiCoefRow[];
  zip_count_coefs: GlmZiCoefRow[];
  zinb_infl_coefs: GlmZiCoefRow[];
  zinb_count_coefs: GlmZiCoefRow[];
  cell_maps: {
    obs: number[];
    pred_zip: number[];
    pred_zinb: number[];
    diff_zinb: number[];
    prob_struct_zero_zinb: number[];
    prob_struct_zero_zip: number[];
  };
}

export interface GlmModelsResponse {
  crs: string;
  units: string;
  cell_size_km: number;
  grid_cells: GlmGridCell[];
  dataset: DatasetId;
  all_datasets_summary: Array<{
    dataset: string;
    ols_r2: number;
    logit_auc: number;
    poisson_disp: number;
    nb_alpha: number;
    zinb_best_aic: number;
    zinb_best_model: string;
  }>;
  data: {
    summary: {
      dataset: string;
      n_events: number;
      n_cells: number;
      p90_threshold_mmh: number;
      median_cell_count: number;
      count_total_mean: number;
      count_total_var: number;
      count_total_vmr: number;
      count_total_zero_n: number;
      count_total_zero_pct: number;
      count_p90_mean: number;
      count_p90_var: number;
      count_p90_vmr: number;
      count_p90_zero_n: number;
      count_p90_zero_pct: number;
      covar_stats: Record<string, { mean: number; std: number }>;
      worked_sample_cell: {
        cell_id: string;
        area_km2: number;
        x_km: number;
        y_km: number;
        dist_coast_km: number;
        is_maritime: number;
        y_all: number;
        y_p90: number;
        ols_log_obs: number;
        ols_log_pred: number;
        logit_prob_rec: number;
        logit_prob_ext: number;
        poisson_pred_all: number;
        nb_pred_all: number;
        zinb_pred_p90: number;
        zinb_pi_p90: number;
        z_covs: Record<string, number>;
      };
    };
    gaussian: { responses: Record<string, GlmGaussianResponseSpec> };
    logistic: { targets: Record<string, GlmLogisticTarget> };
    poisson: { regimes: Record<string, GlmPoissonRegime> };
    negbin: { regimes: Record<string, GlmNegBinRegime> };
    zero_inflated: { regimes: Record<string, GlmZeroInflatedRegime> };
  };
}

/* ---------------- Tema 2 · Datos Areales (Cap. 11–18) ---------------- */

export interface ArealGridCell {
  cell_id: string;
  area_km2: number;
  x_km: number;
  y_km: number;
  dist_coast_km: number;
  is_maritime: number;
  dept_id: string;
  department: string;
  macroregion: string;
  rings: Array<Array<[number, number]>>;
}

export interface ArealDeptPolygon {
  dept_id: string;
  department: string;
  country: string;
  macroregion: string;
  area_km2: number;
  x_km: number;
  y_km: number;
  rings: Array<Array<[number, number]>>;
}

export interface ArealClassifierScheme {
  key: string;
  label: string;
  k_classes: number;
  bins: number[];
  counts: number[];
  class_idx: number[];
  adcm: number;
  gadf: number;
}

export interface ArealChoroplethVar {
  label: string;
  unit: string;
  values: number[];
  min: number;
  median: number;
  mean: number;
  std: number;
  max: number;
  histogram: Array<{ x0: number; x1: number; count: number }>;
  kde_curve?: Array<{ x: number; density: number }>;
  rug_values?: number[];
  classifier_ranking?: Array<{
    key: string;
    label: string;
    k_classes: number;
    adcm: number;
    gadf: number;
  }>;
  schemes: Record<string, ArealClassifierScheme>;
}

export interface ArealWeightSchemeStats {
  key: string;
  label: string;
  summary: {
    n_units: number;
    raw_islands_bridged: number;
    mean_neighbors: number;
    min_neighbors: number;
    max_neighbors: number;
    pct_nonzero: number;
  };
  cardinality_hist: Array<{ k: number; count: number }>;
  wy_log_cov: number[];
  wy_cov: number[];
  moran: {
    I: number;
    EI: number;
    z_sim: number;
    p_sim: number;
    perm_hist: Array<{ x0: number; x1: number; count: number }>;
  };
  moran_scatter?: {
    z: number[];
    wz: number[];
    slope?: number;
    q?: string[];
    y_bin_median?: number[];
  };
  join_counts: {
    bb: number;
    ww: number;
    bw: number;
    mean_bb: number;
    mean_bw: number;
    p_sim_bb: number;
    p_sim_bw: number;
  };
}

export interface ArealLisaWeightResult {
  moran_i: number;
  z: number[];
  wz: number[];
  local_i: number[];
  q_quadrant: Array<"HH" | "LL" | "HL" | "LH">;
  p_raw: number[];
  p_fdr: number[];
  cat_raw: string[];
  cat_fdr: string[];
  cat_bonf: string[];
  counts_raw: Record<string, number>;
  counts_fdr: Record<string, number>;
  counts_bonf: Record<string, number>;
}

export interface ArealMaskDeptRow {
  dept_id: string;
  department: string;
  macroregion: string;
  area_km2: number;
  mask_hits: number;
  mask_area_km2: number;
  mask_cov_equiv: number;
  mask_cov_pct: number;
  mean_max_pp: number;
  rank_mask: number;
}

export interface ArealMaskStats {
  geometry_source: string;
  n_masks: number;
  mask_definition: string;
  subpixel_resolution_km: number;
  min_area_km2: number;
  q25_area_km2: number;
  median_area_km2: number;
  q75_area_km2: number;
  max_area_km2: number;
  avg_cells_per_mask: number;
  avg_depts_per_mask: number;
  moran_mask_cov: number;
  dept_ranking: ArealMaskDeptRow[];
}

export interface ArealSampleMask {
  id: string;
  track_id: string;
  tier: "compact" | "median" | "large";
  area_km2: number;
  max_pp: number;
  duration_h: number;
  rings: Array<Array<[number, number]>>;
}

export interface ArealExploratoryResponse {
  crs: string;
  units: string;
  cell_size_km: number;
  grid_cells: ArealGridCell[];
  dept_polygons: ArealDeptPolygon[];
  weights_edges: {
    grid: Record<string, Array<[number, number, number, number]>>;
    departments: Record<string, Array<[number, number, number, number]>>;
  };
  focal_neighbors?: Record<
    "grid" | "departments",
    {
      items: Array<{
        id: string;
        label: string;
        neighbors: Record<string, string[]>;
      }>;
      raw_islands?: Record<string, string[]>;
    }
  >;
  dept_w_matrices: Record<string, number[][]>;
  all_datasets_summary: Array<Record<string, number | string>>;
  dataset: DatasetId;
  data: {
    meta: {
      n_masks: number;
      n_cells: number;
      n_depts: number;
      n_active_cells: number;
      p90_thr: number;
    };
    choropleth: {
      supports: Record<"grid" | "departments", { variables: Record<string, ArealChoroplethVar> }>;
      mask_stats: ArealMaskStats;
      sample_masks?: ArealSampleMask[];
    };
    weights_gisa: {
      supports: Record<"grid" | "departments", { schemes: Record<string, ArealWeightSchemeStats> }>;
      correlogram: Array<{
        lag_km: number;
        range_label: string;
        n_pairs: number;
        moran_i: number;
        p_val: number;
        significant: boolean;
      }>;
    };
    lisa: {
      supports: Record<"grid" | "departments", { by_weight: Record<"queen" | "knn8", ArealLisaWeightResult> }>;
      distance_sensitivity?: Array<{
        band_km: number;
        n_bridges: number;
        mean_neighbors: number;
        moran_i: number;
        moran_p: number;
        hh_raw: number;
        ll_raw: number;
        hl_raw: number;
        lh_raw: number;
        hh_fdr: number;
        ll_fdr: number;
        cat_fdr: string[];
      }>;
      dept_lisa_summary: Array<{
        dept_id: string;
        department: string;
        macroregion: string;
        n_cells: number;
        hh: number;
        ll: number;
        hl: number;
        lh: number;
        hh_fdr: number;
        mean_local_i: number;
      }>;
    };
  };
}

export interface ArealHeterogeneityResponseSpec {
  key: string;
  label: string;
  cap14_ols: {
    fit: {
      n: number;
      r2: number;
      r2_adj: number;
      aic: number;
      bic: number;
      logll: number;
      f_stat: number;
      f_pval: number;
      rmse: number;
      cond_number: number;
    };
    coefficients: Array<{
      name: string;
      label: string;
      beta: number;
      se: number;
      t_stat: number;
      p_val: number;
      vif: number | null;
    }>;
    diagnostics: {
      jarque_bera: { stat: number; p_val: number };
      breusch_pagan: { stat: number; p_val: number };
      koenker_bassett: { stat: number; p_val: number };
      white: { stat: number; p_val: number };
      moran_resid: { I: number; z: number; p_val: number };
      lm_tests: Array<{ key: string; label: string; stat: number; p_val: number; significant: boolean }>;
      decision: { branch: string; recommended: string; explanation: string };
      resid_lisa?: {
        cat_raw: string[];
        local_i: number[];
        counts_raw: Record<string, number>;
      };
      resid_boxplots_by_macro?: Array<{
        group: string;
        n: number;
        min: number;
        q1: number;
        median: number;
        q3: number;
        max: number;
        mean: number;
      }>;
      resid_boxplots_by_dept?: Array<{
        group: string;
        n: number;
        min: number;
        q1: number;
        median: number;
        q3: number;
        max: number;
        mean: number;
      }>;
      zone_histograms?: Array<{
        x0: number;
        x1: number;
        coastal_density: number;
        andean_density: number;
      }>;
    };
    cell_maps: { obs: number[]; pred: number[]; resid: number[]; u_std: number[]; wu_std: number[] };
  };
  cap15_regimes_multilevel: {
    simpson: {
      lines: Array<{ group: string; n: number; slope: number; intercept: number; r2: number; p_val: number; x_min: number; x_max: number }>;
      samples: Array<{ x: number; y: number; group: string }>;
    };
    chow: {
      global_stat: number;
      global_p: number;
      by_var: Array<{ name: string; label: string; stat: number; p_val: number; heterogeneous: boolean }>;
      regimes: Array<{
        macroregion: string;
        n_cells: number;
        mean_y: number;
        r2: number;
        beta_const: number;
        beta_dist_coast: number;
        beta_duration: number;
        beta_area_tb: number;
      }>;
    };
    multilevel: {
      icc_null: number;
      tau0_null: number;
      sig2_null: number;
      icc_cond: number;
      tau0_cond: number;
      sig2_cond: number;
      tau1_slope: number;
      lrt_vs_ols: number;
      lrt_p: number;
      random_intercepts: Array<{
        dept_id?: string;
        department: string;
        macroregion: string;
        n_cells: number;
        random_intercept: number;
        se?: number;
      }>;
      arch_demo?: {
        x_min: number;
        x_max: number;
        y_min: number;
        y_max: number;
        global_line: { x1: number; x2: number; y1: number; y2: number };
        fixed_intercept: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
        random_slope: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
        random_both: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
      };
    };
    ladder: Array<{ model: string; r2_or_icc: number; aic: number; logll: number; moran_resid: number }>;
    fe_moran_resid?: { I: number; z: number; p_val: number };
    reg_moran_resid?: { I: number; z: number; p_val: number };
  };
  cap16_gwr_mgwr: {
    comparison: Array<{
      model: string;
      bw: string;
      enp: number;
      r2: number;
      r2_adj: number;
      aicc: number;
      rss: number;
      moran_resid_i: number;
      moran_resid_p: number;
    }>;
    kernel_table: Array<{
      key: string;
      label: string;
      bw: number;
      bw_unit: string;
      enp: number;
      aicc: number;
      r2: number;
      r2_adj: number;
      rss: number;
      moran_resid_i: number;
      moran_resid_p: number;
    }>;
    bw_curve: Array<{ bw: number; aicc: number; r2_adj: number }>;
    t_crit_95: number;
    gwr_summary: Array<{
      key: string;
      label: string;
      ols_beta: number;
      min: number;
      q25: number;
      median: number;
      q75: number;
      max: number;
      pct_sig: number;
      pct_pos: number;
    }>;
    mgwr_summary: Array<{
      key: string;
      label: string;
      bw_opt: number;
      scale_regime: string;
      enp_j: number;
      median: number;
      iqr: number;
      pct_sig: number;
    }>;
    cell_maps: {
      local_r2: number[];
      local_cn: number[];
      pred_gwr?: number[];
      resid_gwr: number[];
      pred_mgwr?: number[];
      resid_mgwr?: number[];
      gwr_betas: Record<string, number[]>;
      gwr_tvals: Record<string, number[]>;
      gwr_t_sig?: Record<string, number[]>;
      mgwr_betas: Record<string, number[]>;
      mgwr_t_sig?: Record<string, number[]>;
    };
  };
}

export interface ArealHeterogeneityResponse {
  crs: string;
  units: string;
  cell_size_km: number;
  grid_cells: ArealGridCell[];
  dept_polygons?: ArealDeptPolygon[];
  all_datasets_summary: Array<Record<string, number | string>>;
  dataset: DatasetId;
  data: { responses: Record<string, ArealHeterogeneityResponseSpec> };
}

export interface ArealSarModelSpec {
  key: string;
  label: string;
  spillover_type: string;
  rho: number;
  lambda: number;
  logll: number;
  aic: number;
  bic: number;
  r2: number;
  rmse: number;
  moran_resid_i: number;
  moran_resid_p: number;
  weakly_identified?: boolean;
  coefficients: Array<{ name: string; label: string; beta: number; se: number; z_or_t: number; p_val: number }>;
  impacts: Array<{
    name: string;
    label: string;
    direct: number;
    direct_se: number;
    indirect: number;
    indirect_se: number;
    total: number;
    total_se: number;
    feedback: number;
  }>;
  pred: number[];
  resid: number[];
}

export interface ArealCarModelSpec {
  key: string;
  label: string;
  spatial_param: number;
  param_desc: string;
  logll: number;
  aic: number;
  bic: number;
  r2_fit: number;
  rmse_fit: number;
  moran_resid_i: number;
  moran_resid_p: number;
  coefficients: Array<{ name: string; label: string; beta: number; se: number; z_stat: number; p_val: number }>;
  pred: number[];
  latent_u: number[];
  resid_unstruct: number[];
}

export interface ArealDependenceResponseSpec {
  key: string;
  label: string;
  cap17_sar: {
    best_aic_model: string;
    tournament: Array<Omit<ArealSarModelSpec, "coefficients" | "impacts" | "pred" | "resid">>;
    models: Record<string, ArealSarModelSpec>;
    shock_maps: Record<
      string,
      {
        key: string;
        label: string;
        cell_id: string;
        x_km: number;
        y_km: number;
        sar_global: number[];
        slx_local: number[];
        sem_isolated: number[];
      }
    >;
  };
  cap18_car: {
    best_aic_model: string;
    rho_car: number;
    leroux_lambda: number;
    leroux_profile: Array<{ lambda: number; logll: number }>;
    bym_var_structured: number;
    bym_var_unstructured: number;
    bym_struct_share_pct: number;
    tournament: Array<{
      key: string;
      label: string;
      param_desc: string;
      logll: number;
      aic: number;
      bic: number;
      r2_fit: number;
      rmse_fit: number;
      moran_resid_i: number;
      moran_resid_p: number;
    }>;
    models: Record<string, ArealCarModelSpec>;
    moran_sequence?: Array<{
      key: string;
      label: string;
      moran_i: number;
      p_val: number;
    }>;
    resid_boxplots_by_macro?: {
      iid: Array<{
        group: string;
        n: number;
        min: number;
        q1: number;
        median: number;
        q3: number;
        max: number;
        mean: number;
      }>;
      bym: Array<{
        group: string;
        n: number;
        min: number;
        q1: number;
        median: number;
        q3: number;
        max: number;
        mean: number;
      }>;
    };
  };
}

export interface ArealDependenceResponse {
  crs: string;
  units: string;
  cell_size_km: number;
  grid_cells: ArealGridCell[];
  matrix_structure: {
    n_units: number;
    labels: string[];
    sar_pct_nonzero: number;
    car_pct_nonzero: number;
    sigma_sar_corr: number[][];
    q_car_precision: number[][];
  };
  anchors: Array<{ key: string; label: string; idx: number; cell_id: string; x_km: number; y_km: number }>;
  all_datasets_summary: Array<Record<string, number | string>>;
  dataset: DatasetId;
  data: { responses: Record<string, ArealDependenceResponseSpec> };
}

export interface SurfaceIdwSensRow {
  power_p: number;
  k_neighbors: number;
  me: number;
  mae: number;
  rmse: number;
  r2_cv: number;
  pearson_r: number;
  spearman_rho: number;
}

export interface VariogramExperimentalData {
  estimator: string;
  n_lags: number;
  maxlag_km: number;
  lag_centers_km: number[];
  semivariance: number[];
  pair_counts: number[];
  fit_best?: VariogramModelFit;
  best_model?: string;
  models?: Record<string, VariogramModelFit>;
}

export interface VariogramModelFit {
  model: string;
  label: string;
  nugget: number;
  partial_sill: number;
  total_sill: number;
  range_km: number;
  nugget_ratio: number;
  weighted_sse: number;
  r2_vario: number;
  curve_semivariance: number[];
}

export interface SurfaceCvMetricRow {
  method: string;
  me: number;
  mae: number;
  rmse: number;
  r2_cv: number;
  pearson_r: number;
  spearman_rho: number;
  msdr: number | null;
  ci95_coverage: number | null;
}

export interface SurfacePatternData {
  summary: {
    dataset: string;
    n_pixels: number;
    coverage_pct: number;
    exploded_steps: number;
    tied_steps: number;
    zero_steps: number;
    median_active_years: number;
    mean_mmh: number;
    median_mmh: number;
    sd_mmh: number;
    max_mmh: number;
    best_vario_model: string;
    best_ok_cv_model?: string;
    nugget: number;
    sill: number;
    range_km: number;
    nugget_ratio: number;
    anisotropy_ratio: number;
    idw_best_p: number;
    idw_best_k: number;
    rmse_idw: number;
    rmse_ok: number;
    r2_ok: number;
    msdr_ok: number;
    best_loocv_method: string;
    best_loocv_rmse: number;
    best_block5_method: string;
    best_block5_rmse: number;
  };
  monthly_regional_a10: Array<{
    macroregion: string;
    months: string[];
    medians_mmh: Array<number | null>;
    counts: number[];
  }>;
  deterministic: {
    grids: Record<"NN" | "Delaunay" | "IDW_opt" | "IDW_p1" | "IDW_p2" | "IDW_p4", KdeGridData>;
    idw_sensitivity: SurfaceIdwSensRow[];
    best_idw: { rmse: number; p: number; k: number };
    delaunay_edges: Array<[number, number, number, number]>;
    voronoi_edges: Array<[number, number, number, number]>;
  };
  variography: {
    sample_variance: number;
    base_experimental: VariogramExperimentalData;
    cloud_points: Array<[number, number, number]>;
    best_raw_model: string;
    models_raw: Record<string, VariogramModelFit>;
    estimator_sensitivity: VariogramExperimentalData[];
    lag_sensitivity: Array<{ n_lags: number; range_km: number; nugget: number; total_sill: number; r2_vario: number; weighted_sse: number }>;
    cutoff_sensitivity: Array<{ maxlag_km: number; range_km: number; nugget: number; total_sill: number; r2_vario: number; weighted_sse: number }>;
    anisotropy: {
      directions: Array<{
        angle_key: string;
        label: string;
        lag_centers_km: number[];
        semivariance: number[];
        pair_counts: number[];
        sill: number;
        nugget: number;
        range_km: number;
      }>;
      anisotropy_ratio: number;
      major_direction: string;
      min_range_km: number;
      max_range_km: number;
    };
    drift_summaries: Record<string, { r2_trend: number; resid_variance: number; beta_coefs: number[] }>;
    residual_variograms: Record<
      string,
      {
        experimental: VariogramExperimentalData;
        best_model: string;
        models: Record<string, VariogramModelFit>;
      }
    >;
  };
  kriging: {
    grids: Record<
      "SK" | "OK" | "UK_linear" | "UK_quad" | "UK_phys",
      {
        pred: KdeGridData;
        std: KdeGridData;
        params: Record<string, number | string>;
      }
    >;
    sk_sensitivity: Array<{ param_group: string; mean_val: number; model: string; k_max: number; me: number; mae: number; rmse: number; r2_cv: number; msdr: number | null; ci95_coverage: number | null }>;
    ok_sensitivity_models: Array<{ model: string; label: string; k_max: number; nugget_mult: number; range_mult: number; me: number; mae: number; rmse: number; r2_cv: number; msdr: number | null; ci95_coverage: number | null }>;
    ok_sensitivity_nugget_range: Array<{ model: string; k_max: number; nugget_mult: number; range_mult: number; nugget_used: number; range_used: number; me: number; mae: number; rmse: number; r2_cv: number; msdr: number | null; ci95_coverage: number | null }>;
    uk_sensitivity: Array<{ drift: string; model: string; k_max: number; me: number; mae: number; rmse: number; r2_cv: number; msdr: number | null; ci95_coverage: number | null }>;
    cv_tournament: Record<"loocv" | "kfold10" | "spatial_block5", SurfaceCvMetricRow[]>;
    // 19 cols: [x_km, y_km, obs, n_events, n_tied, pred_ok_lo, z_ok_lo, pred_ukp_lo, z_ukp_lo, pred_ok_k10, z_ok_k10, pred_ukp_k10, z_ukp_k10, pred_ok_b5, z_ok_b5, pred_ukp_b5, z_ukp_b5, fold10, block5]
    cv_points: number[][];
    cv_columns: string[];
  };
}

export interface SurfaceKrigingResponse {
  crs: string;
  units: string;
  target_unit: string;
  grid_meta: {
    nx: number;
    ny: number;
    dx_km: number;
    dy_km: number;
    n_grid_in_w: number;
    bounds_km: [number, number, number, number];
    imerg_possible_pixels_in_w: number;
  };
  all_datasets_summary: Array<SurfacePatternData["summary"]>;
  dataset: DatasetId;
  data: SurfacePatternData;
}

export type GpKernelId =
  | "rbf"
  | "matern05"
  | "matern15"
  | "matern25"
  | "rq"
  | "rbf_linear"
  | "matern15_ard"
  | "matern15_phys_ard";

export interface GpKernelFitRow {
  family: string;
  spec: GpKernelId;
  label: string;
  k_params: number;
  signal_var: number;
  noise_var: number;
  snr: number;
  length_scales: number[];
  length_scale_summary: string;
  lml: number;
  data_fit: number;
  complexity_penalty: number;
  aic_gp: number;
  bic_gp: number;
  me: number;
  mae: number;
  rmse: number;
  r2_cv: number;
  pearson_r: number;
  spearman_rho: number;
  msdr: number | null;
  ci95_coverage: number | null;
  nlpd: number | null;
}

export interface GpTransectData {
  y_mid_km: number;
  kernel_spec: string;
  x_km: number[];
  mean: number[];
  std_latent: number[];
  std_pred: number[];
  ci95_lo: number[];
  ci95_hi: number[];
  samples: number[][];
  observed_band: Array<[number, number]>;
}

export interface GpLmlProfilePoint {
  length_scale_km: number;
  lml: number;
  data_fit: number;
  complexity_penalty: number;
  rmse_train: number;
  rmse_test: number;
}

export interface GpNoiseSweepRow {
  noise_mult: number;
  noise_var: number;
  lml: number;
  me: number;
  mae: number;
  rmse: number;
  r2_cv: number;
  msdr: number | null;
  ci95_coverage: number | null;
  nlpd: number | null;
}

export interface GpArdFeatureItem {
  feature: string;
  length_scale_std: number;
  relevance_inv: number;
  share_pct: number;
}

export interface GpCalibrationBin {
  bin: number;
  pred_mean: number;
  obs_freq: number;
  logit_mean: number;
  count: number;
}

export interface GpCvRow extends SurfaceCvMetricRow {
  nlpd: number | null;
}

export interface GpSummaryRow {
  dataset: DatasetId;
  n_pixels: number;
  best_lml_kernel: GpKernelId;
  best_lml_val: number;
  best_loocv_kernel: GpKernelId;
  best_loocv_gp_rmse: number;
  matern15_rmse: number;
  matern15_msdr: number;
  matern15_nlpd: number;
  equiv_ok_max_diff: number;
  tournament_win_loocv: string;
  tournament_win_loocv_rmse: number;
  tournament_win_block5: string;
  tournament_win_block5_rmse: number;
  gpc_auc: number;
  lgcp_disp_ppm: number;
  lgcp_disp_gp: number;
  lgcp_moran_ppm: number;
  lgcp_moran_gp: number;
}

export interface SurfaceGpPatternData {
  summary: GpSummaryRow;
  foundations: {
    sample_variance: number;
    mean_mmh: number;
    best_lml_kernel: GpKernelId;
    kernel_comparison: GpKernelFitRow[];
    grids: Record<GpKernelId, { pred: KdeGridData; std: KdeGridData }>;
    transects: Record<string, GpTransectData>;
    lml_profile: GpLmlProfilePoint[];
    noise_sweep: GpNoiseSweepRow[];
    ard_relevance: GpArdFeatureItem[];
  };
  equivalence_and_extensions: {
    equivalence: {
      fixed_param_checks: Array<{
        pair: string;
        max_abs_diff_pred: number;
        max_abs_diff_std: number;
        pearson_r: number;
        params_used: string;
      }>;
      operational_contrast: {
        gp_best_spec: string;
        gp_signal_var: number;
        gp_noise_var: number;
        gp_rmse_loocv: number;
        gp_nlpd_loocv: number;
        gp_msdr_loocv: number;
        ok_vario_model: string;
        ok_partial_sill: number;
        ok_nugget: number;
        ok_range_km: number;
        ok_rmse_loocv: number;
        ok_msdr_loocv: number;
        grid_mean_abs_diff: number;
        grid_max_abs_diff: number;
        grid_pearson_r: number;
      };
      diff_grid: KdeGridData;
    };
    cv_tournament: Record<"loocv" | "kfold10" | "spatial_block5", GpCvRow[]>;
    cv_points: number[][];
    cv_columns: string[];
    gpc: {
      p75_threshold_mmh: number;
      positive_rate: number;
      signal_var: number;
      length_scale_std: number;
      laplace_lml: number;
      cv_comparison: Array<{
        model: string;
        auc_roc: number;
        brier_score: number;
        log_loss: number;
        accuracy: number;
      }>;
      calibration_bins: GpCalibrationBin[];
      prob_grid: KdeGridData;
      entropy_grid: KdeGridData;
    };
    lgcp: {
      n_cells: number;
      signal_var_z: number;
      length_scale_km: number;
      laplace_lml: number;
      effective_df_z: number;
      comparison: Array<{
        model: string;
        deviance: number;
        pseudo_r2: number;
        pearson_dispersion: number;
        moran_i_resid: number;
        log_lik: number;
        rmse_count: number;
      }>;
      cell_ids: string[];
      obs_count: number[];
      lambda_ppm: number[];
      lambda_lgcp: number[];
      z_latent: number[];
      z_std: number[];
    };
  };
}

export interface SurfaceGpResponse {
  crs: string;
  units: string;
  target_unit: string;
  grid_meta: SurfaceKrigingResponse["grid_meta"];
  all_datasets_summary: GpSummaryRow[];
  dataset: DatasetId;
  data: SurfaceGpPatternData;
}

export interface ReplayFeaturedEpisode {
  id: string;
  title: string;
  season: string;
  year: number;
  start_utc: string;
  end_utc: string;
  highlight: string;
  n_tracks: number;
  n_system_hours: number;
  n_active_hours: number;
  peak_pp_mmh: number;
  peak_area_km2: number;
}

export interface ReplayYearSummary {
  year: number;
  n_tracks: number;
  n_steps: number;
  n_active_hours: number;
  peak_pp_mmh: number;
  max_area_km2: number;
  first_utc: string;
  last_utc: string;
  months_active: number[];
}

export interface ReplayCatalogResponse {
  crs: string;
  units: string;
  n_tracks: number;
  n_observations: number;
  years: number[];
  view_bounds_km: [number, number, number, number];
  featured_episodes: ReplayFeaturedEpisode[];
  year_summaries: ReplayYearSummary[];
}

export interface ReplayTrackMeta {
  id: string;
  dur: number;
  pts: Array<[number, number, number]>;
}

export interface ReplayStepItem {
  t: string;
  cx: number;
  cy: number;
  pp: number;
  mp: number;
  a: number;
  p: number;
  st: number;
  dur: number;
  bt: number;
  off: number;
  xm: Array<[number, number]>;
  poly: Array<Array<[number, number]>>;
}

export interface ReplayYearResponse {
  year: number;
  n_tracks: number;
  n_steps: number;
  hours: string[];
  tracks: Record<string, ReplayTrackMeta>;
  by_hour: ReplayStepItem[][];
}
