//! In-memory loader for verified Part 1 CSV tables, geospatial JSONs, and metadata.

use std::collections::{BTreeMap, HashMap};
use std::fs;
use std::path::{Path, PathBuf};

use serde::de::DeserializeOwned;
use serde_json::Value;

use crate::models::{
    CentrographyRow, ContrastMethodRow, CrossTypeFunctionRow, DbscanAssignmentCsvRow,
    DbscanKdistRow, DbscanStabilityRow, HypothesisResultRow, KdeSummaryRow, MarkCorrelationRow,
    MarkFunctionRow, MarkedSummaryRow, MethodTraceCsvRaw, MethodTracePublic, NearestNeighborRow,
    P5SubsetRow, QuadratSummaryCsvRaw, QuadratSummaryRow, SecondOrderCurveRow, SensitivityRow,
    StratifiedSpatialRow, StratifiedTemporalRow,
};

pub const ALLOWED_EXPORT_TABLES: &[&str] = &[
    "centrography_summary.csv",
    "centrography_temporal_shifts.csv",
    "contrast_dbscan_kde_atrackcs.csv",
    "cross_type_functions.csv",
    "dbscan_kdist.csv",
    "dbscan_p1_assignments.csv",
    "dbscan_p2_assignments.csv",
    "dbscan_p3_assignments.csv",
    "dbscan_stability_grid.csv",
    "hypothesis_results.csv",
    "kde_summary.csv",
    "mark_correlations.csv",
    "mark_functions.csv",
    "marked_summary.csv",
    "nearest_neighbor_summary.csv",
    "p5_marked_subsets_comparison.csv",
    "quadrat_cells_p1_square_50km.csv",
    "quadrat_maup_sensitivity.csv",
    "quadrat_summary.csv",
    "second_order_curves.csv",
    "sensitivity_matrix.csv",
    "stratified_spatial_summary.csv",
    "stratified_temporal_summary.csv",
];

#[derive(Debug)]
pub struct AppState {
    pub repo_root: PathBuf,
    pub centrography_summary: Vec<CentrographyRow>,
    pub centrography_temporal_shifts: Vec<CentrographyRow>,
    pub quadrat_summary: Vec<QuadratSummaryRow>,
    pub quadrat_maup_sensitivity: Vec<QuadratSummaryRow>,
    pub kde_summary: Vec<KdeSummaryRow>,
    pub nearest_neighbor_summary: Vec<NearestNeighborRow>,
    pub second_order_curves: Vec<SecondOrderCurveRow>,
    pub hypothesis_results: Vec<HypothesisResultRow>,
    pub marked_summary: Vec<MarkedSummaryRow>,
    pub mark_correlations: Vec<MarkCorrelationRow>,
    pub mark_functions: Vec<MarkFunctionRow>,
    pub cross_type_functions: Vec<CrossTypeFunctionRow>,
    pub p5_subsets: Vec<P5SubsetRow>,
    pub dbscan_stability_grid: Vec<DbscanStabilityRow>,
    pub dbscan_kdist_decimated: HashMap<String, Vec<DbscanKdistRow>>,
    /// Compact [x_km, y_km, cluster_id_f64, max_pp] tuples per pattern (P1, P2, P3).
    pub dbscan_points: HashMap<String, Vec<[f64; 4]>>,
    pub contrast_table: Vec<ContrastMethodRow>,
    pub stratified_temporal_summary: Vec<StratifiedTemporalRow>,
    pub stratified_spatial_summary: Vec<StratifiedSpatialRow>,
    pub sensitivity_matrix: Vec<SensitivityRow>,
    pub methods: Vec<MethodTracePublic>,
    pub basemap_w: Value,
    pub quadrats_p1: Value,
    pub kde_grids: Value,
    pub references: Value,
    pub figure_metadata: Value,
    pub mentor_marginals: Value,
    pub mentor_irregular_polygons: Value,
    pub mentor_poisson_ppm: Value,
    pub mentor_extent_envelopes: Value,
    pub mentor_csr_ann_gf: Value,
    pub mentor_hdbscan: Value,
    pub mentor_marked_clustering: Value,
    pub parametric_catalog: Value,
    pub parametric_first_order: Value,
    pub parametric_dbscan: Value,
    pub parametric_marked_temporal: Value,
    pub glm_models: Value,
    pub areal_glm_models: Value,
    pub areal_exploratory: Value,
    pub areal_heterogeneity: Value,
    pub areal_dependence: Value,
    pub surface_kriging: Value,
    pub surface_gp: Value,
}

fn has_required_layout(dir: &Path) -> bool {
    dir.join("outputs/part_01/tables").is_dir() && dir.join("dashboard/data").is_dir()
}

pub fn resolve_repo_root() -> Result<PathBuf, String> {
    if let Ok(env_root) = std::env::var("DASHBOARD_REPO_ROOT") {
        let p = PathBuf::from(env_root);
        if has_required_layout(&p) {
            return Ok(p);
        }
    }

    let mut candidates = Vec::new();
    if let Ok(cwd) = std::env::current_dir() {
        candidates.push(cwd);
    }
    if let Ok(exe) = std::env::current_exe()
        && let Some(parent) = exe.parent()
    {
        candidates.push(parent.to_path_buf());
    }
    candidates.push(PathBuf::from(env!("CARGO_MANIFEST_DIR")));

    for start in candidates {
        let mut cur: Option<&Path> = Some(start.as_path());
        while let Some(dir) = cur {
            if has_required_layout(dir) {
                return Ok(dir.to_path_buf());
            }
            cur = dir.parent();
        }
    }

    Err("Could not locate repository root containing outputs/part_01/tables and dashboard/data".to_string())
}

fn read_csv_vec<T: DeserializeOwned>(path: &Path) -> Result<Vec<T>, String> {
    let mut rdr = csv::ReaderBuilder::new()
        .flexible(false)
        .from_path(path)
        .map_err(|e| format!("Failed to open {}: {e}", path.display()))?;
    let mut out = Vec::new();
    for (idx, rec) in rdr.deserialize::<T>().enumerate() {
        let row = rec.map_err(|e| format!("CSV parse error in {} row {}: {e}", path.display(), idx + 2))?;
        out.push(row);
    }
    Ok(out)
}

fn read_json_value(path: &Path) -> Result<Value, String> {
    let txt = fs::read_to_string(path).map_err(|e| format!("Failed to read {}: {e}", path.display()))?;
    serde_json::from_str(&txt).map_err(|e| format!("Invalid JSON in {}: {e}", path.display()))
}

fn decimate_kdist(rows: &[DbscanKdistRow], target_len: usize) -> HashMap<String, Vec<DbscanKdistRow>> {
    let mut by_pattern: BTreeMap<String, Vec<DbscanKdistRow>> = BTreeMap::new();
    for row in rows {
        by_pattern.entry(row.pattern.clone()).or_default().push(row.clone());
    }

    let mut out = HashMap::new();
    for (pat, mut list) in by_pattern {
        list.sort_by_key(|r| r.rank);
        if list.len() <= target_len {
            out.insert(pat, list);
            continue;
        }
        let n = list.len();
        let mut picked = Vec::with_capacity(target_len + 4);
        let step = (n - 1) as f64 / (target_len - 1) as f64;
        let mut last_idx = usize::MAX;
        for i in 0..target_len {
            let idx = ((i as f64) * step).round() as usize;
            let idx = idx.min(n - 1);
            if idx != last_idx {
                picked.push(list[idx].clone());
                last_idx = idx;
            }
        }
        // Always include the exact elbow row if present.
        if let Some(elbow) = list.iter().find(|r| r.is_elbow)
            && !picked.iter().any(|r| r.rank == elbow.rank)
        {
            picked.push(elbow.clone());
            picked.sort_by_key(|r| r.rank);
        }
        out.insert(pat, picked);
    }
    out
}

fn sanitize_method_text(input: &str) -> String {
    let mut s = input.to_string();
    for (src, dst) in [
        ("Verificación SHA-256 e ingeniería de control de calidad no destructivo", "Control de calidad e integridad no destructiva del catálogo"),
        ("Integridad criptográfica y reglas determinísticas", "Reglas determinísticas"),
        ("con auditoría de distorsión", "con evaluación de distorsión"),
        ("corrige bug de altura", "corrige estimación de altura"),
        (" (B-C1)", ""),
        (" (extendida en M_B02b)", ""),
        (" (solo sugerida como ejercicio en B-C69, nunca codificada por el profesor)", ""),
        (" (D07)", ""),
        (" (D08)", ""),
        (" (D05)", ""),
        (" (D03)", ""),
        (" (shade=True en A-C48, fill=True en B-C22)", ""),
        (" (en A-C48, B-C22)", ""),
        (" (M_C12b)", ""),
        (" (D11)", ""),
        (" (D12)", ""),
        (" (prof_original_flag=True solo para knn(1) básico sin corregir)", ""),
        (" mediante extensión M_D04b", ""),
        (" mediante extensión IMRD/MyST (M_E02b)", ""),
        (" en Parte 1", ""),
    ] {
        s = s.replace(src, dst);
    }
    s.trim().to_string()
}

fn load_public_methods(path: &Path) -> Result<Vec<MethodTracePublic>, String> {
    let raw: Vec<MethodTraceCsvRaw> = read_csv_vec(path)?;
    let excluded = ["M_A01", "M_A02", "M_F01"];
    let mut out = Vec::new();
    for r in raw {
        if excluded.contains(&r.method_id.as_str()) {
            continue;
        }
        out.push(MethodTracePublic {
            method_name: sanitize_method_text(&r.method_name),
            origin_course: r.prof_original_flag,
            source_primary: r.source_primary,
            source_type: r.source_type,
            math_basis: sanitize_method_text(&r.math_basis),
            adaptation: sanitize_method_text(&r.atrackcs_adaptation),
            implementation_lang: r.implementation_lang,
            library_fn: r.library_fn,
        });
    }
    Ok(out)
}

impl AppState {
    pub fn load_from_repo(repo_root: PathBuf) -> Result<Self, String> {
        let tables_dir = repo_root.join("outputs/part_01/tables");
        let data_dir = repo_root.join("dashboard/data");
        let mentor_dir = data_dir.join("mentor");
        let param_dir = data_dir.join("parametric");
        let figs_dir = repo_root.join("outputs/part_01/figures");

        let quadrat_summary: Vec<QuadratSummaryRow> =
            read_csv_vec::<QuadratSummaryCsvRaw>(&tables_dir.join("quadrat_summary.csv"))?
                .into_iter()
                .map(Into::into)
                .collect();
        let quadrat_maup_sensitivity: Vec<QuadratSummaryRow> =
            read_csv_vec::<QuadratSummaryCsvRaw>(&tables_dir.join("quadrat_maup_sensitivity.csv"))?
                .into_iter()
                .map(Into::into)
                .collect();

        let kdist_raw: Vec<DbscanKdistRow> = read_csv_vec(&tables_dir.join("dbscan_kdist.csv"))?;
        let dbscan_kdist_decimated = decimate_kdist(&kdist_raw, 360);

        let mut dbscan_points = HashMap::new();
        for (pat, fname) in [
            ("P1", "dbscan_p1_assignments.csv"),
            ("P2", "dbscan_p2_assignments.csv"),
            ("P3", "dbscan_p3_assignments.csv"),
        ] {
            let rows: Vec<DbscanAssignmentCsvRow> = read_csv_vec(&tables_dir.join(fname))?;
            let compact: Vec<[f64; 4]> = rows
                .into_iter()
                .map(|r| {
                    [
                        (r.x_km * 100.0).round() / 100.0,
                        (r.y_km * 100.0).round() / 100.0,
                        r.dbscan_cluster_id as f64,
                        (r.max_pp * 100.0).round() / 100.0,
                    ]
                })
                .collect();
            dbscan_points.insert(pat.to_string(), compact);
        }

        Ok(Self {
            centrography_summary: read_csv_vec(&tables_dir.join("centrography_summary.csv"))?,
            centrography_temporal_shifts: read_csv_vec(&tables_dir.join("centrography_temporal_shifts.csv"))?,
            quadrat_summary,
            quadrat_maup_sensitivity,
            kde_summary: read_csv_vec(&tables_dir.join("kde_summary.csv"))?,
            nearest_neighbor_summary: read_csv_vec(&tables_dir.join("nearest_neighbor_summary.csv"))?,
            second_order_curves: read_csv_vec(&tables_dir.join("second_order_curves.csv"))?,
            hypothesis_results: read_csv_vec(&tables_dir.join("hypothesis_results.csv"))?,
            marked_summary: read_csv_vec(&tables_dir.join("marked_summary.csv"))?,
            mark_correlations: read_csv_vec(&tables_dir.join("mark_correlations.csv"))?,
            mark_functions: read_csv_vec(&tables_dir.join("mark_functions.csv"))?,
            cross_type_functions: read_csv_vec(&tables_dir.join("cross_type_functions.csv"))?,
            p5_subsets: read_csv_vec(&tables_dir.join("p5_marked_subsets_comparison.csv"))?,
            dbscan_stability_grid: read_csv_vec(&tables_dir.join("dbscan_stability_grid.csv"))?,
            dbscan_kdist_decimated,
            dbscan_points,
            contrast_table: read_csv_vec(&tables_dir.join("contrast_dbscan_kde_atrackcs.csv"))?,
            stratified_temporal_summary: read_csv_vec(&tables_dir.join("stratified_temporal_summary.csv"))?,
            stratified_spatial_summary: read_csv_vec(&tables_dir.join("stratified_spatial_summary.csv"))?,
            sensitivity_matrix: read_csv_vec(&tables_dir.join("sensitivity_matrix.csv"))?,
            methods: load_public_methods(&repo_root.join("references/matriz_metodologica.csv"))?,
            basemap_w: read_json_value(&data_dir.join("basemap_w.json"))?,
            quadrats_p1: read_json_value(&data_dir.join("quadrats_p1.json"))?,
            kde_grids: read_json_value(&data_dir.join("kde_grids.json"))?,
            references: read_json_value(&data_dir.join("references.json"))?,
            figure_metadata: read_json_value(&figs_dir.join("figure_metadata.json"))?,
            mentor_marginals: read_json_value(&mentor_dir.join("marginals.json"))?,
            mentor_irregular_polygons: read_json_value(&mentor_dir.join("irregular_polygons.json"))?,
            mentor_poisson_ppm: read_json_value(&mentor_dir.join("poisson_ppm.json"))?,
            mentor_extent_envelopes: read_json_value(&mentor_dir.join("extent_envelopes.json"))?,
            mentor_csr_ann_gf: read_json_value(&mentor_dir.join("csr_ann_gf.json"))?,
            mentor_hdbscan: read_json_value(&mentor_dir.join("hdbscan_results.json"))?,
            mentor_marked_clustering: read_json_value(&mentor_dir.join("marked_clustering.json"))?,
            parametric_catalog: read_json_value(&param_dir.join("catalog.json"))?,
            parametric_first_order: read_json_value(&param_dir.join("first_order_all.json"))?,
            parametric_dbscan: read_json_value(&param_dir.join("dbscan_parametric.json"))?,
            parametric_marked_temporal: read_json_value(&param_dir.join("marked_temporal_parametric.json"))?,
            glm_models: read_json_value(&data_dir.join("glm").join("glm_models.json"))?,
            areal_glm_models: read_json_value(&data_dir.join("areal").join("areal_glm_models.json"))?,
            areal_exploratory: read_json_value(&data_dir.join("areal").join("areal_exploratory.json"))?,
            areal_heterogeneity: read_json_value(&data_dir.join("areal").join("areal_heterogeneity.json"))?,
            areal_dependence: read_json_value(&data_dir.join("areal").join("areal_dependence.json"))?,
            surface_kriging: read_json_value(&data_dir.join("surface").join("surface_kriging.json"))?,
            surface_gp: read_json_value(&data_dir.join("surface").join("surface_gp.json"))?,
            repo_root,
        })
    }
}
