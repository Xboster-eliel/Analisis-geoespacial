//! Axum REST API handlers and static export routes.

use std::collections::BTreeSet;
use std::sync::Arc;

use axum::Json;
use axum::extract::{Path as AxumPath, Query, State};
use axum::http::{HeaderValue, StatusCode, header};
use axum::response::{IntoResponse, Response};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use tokio::fs;

use crate::loader::{ALLOWED_EXPORT_TABLES, AppState};
use crate::models::{
    CentrographyRow, ContrastMethodRow, CrossTypeFunctionRow, DbscanKdistRow, DbscanStabilityRow,
    HypothesisResultRow, KdeSummaryRow, MarkCorrelationRow, MarkFunctionRow, MarkedSummaryRow,
    MethodTracePublic, NearestNeighborRow, P5SubsetRow, QuadratSummaryRow, SecondOrderCurveRow,
    SensitivityRow, StratifiedSpatialRow, StratifiedTemporalRow,
};

#[derive(Debug, Deserialize)]
pub struct SecondOrderQuery {
    pub pattern: Option<String>,
    #[serde(rename = "fn")]
    pub func: Option<String>,
    pub null_model: Option<String>,
    pub edge: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct PatternQuery {
    pub pattern: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct DatasetQuery {
    pub dataset: Option<String>,
    #[serde(rename = "fn")]
    pub func: Option<String>,
    pub null_model: Option<String>,
    pub edge: Option<String>,
}

#[derive(Debug, Deserialize)]
pub struct SensitivityQuery {
    pub axis: Option<String>,
}

#[derive(Debug, Serialize)]
pub struct SecondOrderResponse {
    pub pattern: String,
    #[serde(rename = "fn")]
    pub func: String,
    pub null_model: String,
    pub edge_correction: String,
    pub available_patterns: Vec<String>,
    pub available_functions: Vec<String>,
    pub available_null_models: Vec<String>,
    pub available_edges: Vec<String>,
    pub points: Vec<SecondOrderCurveRow>,
    pub hypothesis_tests: Vec<HypothesisResultRow>,
}

#[derive(Debug, Serialize)]
pub struct MarkedResponse {
    pub pattern: String,
    pub summary: Vec<MarkedSummaryRow>,
    pub correlations: Vec<MarkCorrelationRow>,
    pub mark_functions: Vec<MarkFunctionRow>,
    pub cross_type_functions: Vec<CrossTypeFunctionRow>,
    pub p5_subsets: Vec<P5SubsetRow>,
    pub hypothesis_tests: Vec<HypothesisResultRow>,
}

#[derive(Debug, Serialize)]
pub struct ClusteringResponse {
    pub pattern: String,
    pub stability_grid: Vec<DbscanStabilityRow>,
    pub kdist: Vec<DbscanKdistRow>,
    pub points: Vec<[f64; 4]>,
    pub contrast_table: Vec<ContrastMethodRow>,
}

#[derive(Debug, Serialize)]
pub struct FirstOrderResponse {
    pub centrography: Vec<CentrographyRow>,
    pub temporal_shifts: Vec<CentrographyRow>,
    pub quadrats: Vec<QuadratSummaryRow>,
    pub maup: Vec<QuadratSummaryRow>,
    pub kde: Vec<KdeSummaryRow>,
    pub nearest_neighbor: Vec<NearestNeighborRow>,
    pub p4_hypothesis_tests: Vec<HypothesisResultRow>,
}

#[derive(Debug, Serialize)]
pub struct TemporalResponse {
    pub temporal: Vec<StratifiedTemporalRow>,
    pub spatial: Vec<StratifiedSpatialRow>,
}

#[derive(Debug, Serialize)]
pub struct SensitivityResponse {
    pub axis: String,
    pub axes: Vec<String>,
    pub rows: Vec<SensitivityRow>,
}

#[derive(Debug, Serialize)]
pub struct MethodologyResponse {
    pub methods: Vec<MethodTracePublic>,
}

pub async fn health(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(json!({
        "status": "ok",
        "crs": "EPSG:9377",
        "units": "km",
        "n_systems": 11531,
        "n_observations": 108484,
        "tables_loaded": ALLOWED_EXPORT_TABLES.len(),
        "references_count": state.references.get("count").cloned().unwrap_or(json!(0)),
    }))
}

pub async fn overview(State(state): State<Arc<AppState>>) -> Json<Value> {
    let p1_ce = state
        .nearest_neighbor_summary
        .iter()
        .find(|r| r.pattern == "P1");
    let p4_ce = state
        .nearest_neighbor_summary
        .iter()
        .find(|r| r.pattern == "P4");
    let p1_cent = state
        .centrography_summary
        .iter()
        .find(|r| r.pattern == "P1");
    let p2_cent = state
        .centrography_summary
        .iter()
        .find(|r| r.pattern == "P2");

    let shift_km = match (p1_cent, p2_cent) {
        (Some(p1), Some(p2)) => ((p2.mean_x_km - p1.mean_x_km).powi(2)
            + (p2.mean_y_km - p1.mean_y_km).powi(2))
        .sqrt(),
        _ => 39.12,
    };

    Json(json!({
        "study": {
            "title": "Organización espacial y procesos puntuales marcados de sistemas convectivos de mesoescala",
            "period_utc": "2001-01-01 22:00 UTC – 2020-12-25 18:00 UTC",
            "crs": "EPSG:9377 (MAGNA-SIRGAS / Origen Nacional, km)",
            "window_bounds_deg": [-77.65, 3.95, -73.25, 9.45],
            "window_area_km2": 296021.12,
            "window_perimeter_km": 2189.80,
            "valid_exposure_hours": 80193,
            "n_tracks": 11531,
            "n_observations": 108484,
            "mean_propagation_shift_km": (shift_km * 100.0).round() / 100.0,
            "p1_clark_evans_r": p1_ce.map(|r| r.clark_evans_r).unwrap_or(0.640),
            "p4_clark_evans_r_naive": p4_ce.map(|r| r.clark_evans_r).unwrap_or(0.201),
        },
        "patterns": [
            { "id": "P1", "label": "Iniciación observada", "n": 11531, "unit": "sistemas únicos", "description": "Primer registro cronológico de cada trayectoria convectiva." },
            { "id": "P2", "label": "Disipación observada", "n": 11531, "unit": "sistemas únicos", "description": "Último registro horario seguido dentro de la trayectoria." },
            { "id": "P3", "label": "Máxima intensidad convectiva", "n": 11531, "unit": "sistemas únicos", "description": "Instante de tasa máxima de precipitación (max_pp) por sistema." },
            { "id": "P4", "label": "Ocupación espacio-temporal", "n": 108484, "unit": "registros horarios", "description": "Secuencia lagrangiana completa normalizada por exposición horaria efectiva." },
            { "id": "P5", "label": "Subconjuntos marcados", "n": 57, "unit": "estratos físicos", "description": "Particiones por cuantiles y umbrales de max_pp, area_tb, volumen y proporción intensa." }
        ],
        "questions": [
            { "id": "Q1", "subtab": "primer-orden", "title": "Intensidad de primer orden y desplazamiento espacial", "summary": "Gradientes regionales, focos de densidad KDE con corrección de Diggle y traslación media oeste-noroeste entre iniciación y disipación." },
            { "id": "Q2", "subtab": "segundo-orden", "title": "Dependencia espacial multiescala más allá de la inhomogeneidad", "summary": "Pruebas funcionales globales CSR e IPP (h = 130 km) sobre las funciones G, F, J, K, L y g hasta 120 km." },
            { "id": "Q3", "subtab": "lagrangiano", "title": "Control de dependencia intra-trayectoria en la ocupación horaria", "summary": "Efecto de la pseudorreplicación en vecindad e inferencia mediante desplazamiento toroidal y permutaciones en bloques de trayectoria." },
            { "id": "Q4", "subtab": "marcados", "title": "Procesos puntuales marcados y regímenes convectivos", "summary": "Asociación entre extensión nubosa y precipitación máxima, funciones de correlación de marcas y contraste bivariado según intensidad." },
            { "id": "Q5", "subtab": "densidad-ciclos", "title": "Partición por densidad, ciclos temporales y estabilidad", "summary": "Conglomerados DBSCAN métricos, variación estacional y ciclo diurno (UTC-5) normalizado por exposición, y sensibilidad en once dimensiones." }
        ]
    }))
}

pub async fn methodology(State(state): State<Arc<AppState>>) -> Json<MethodologyResponse> {
    Json(MethodologyResponse {
        methods: state.methods.clone(),
    })
}

pub async fn first_order(State(state): State<Arc<AppState>>) -> Json<FirstOrderResponse> {
    let p4_tests = state
        .hypothesis_results
        .iter()
        .filter(|r| r.pattern == "P4")
        .cloned()
        .collect();
    Json(FirstOrderResponse {
        centrography: state.centrography_summary.clone(),
        temporal_shifts: state.centrography_temporal_shifts.clone(),
        quadrats: state.quadrat_summary.clone(),
        maup: state.quadrat_maup_sensitivity.clone(),
        kde: state.kde_summary.clone(),
        nearest_neighbor: state.nearest_neighbor_summary.clone(),
        p4_hypothesis_tests: p4_tests,
    })
}

pub async fn second_order(
    State(state): State<Arc<AppState>>,
    Query(q): Query<SecondOrderQuery>,
) -> Json<SecondOrderResponse> {
    let pattern = q.pattern.unwrap_or_else(|| "P1".to_string());
    let func = q.func.unwrap_or_else(|| "L".to_string());

    let default_null = if func.contains("inhom") {
        "IPP_inhomogeneo".to_string()
    } else {
        "CSR_homogeneo".to_string()
    };
    let null_model = q.null_model.unwrap_or(default_null);

    let available_patterns: Vec<String> = state
        .second_order_curves
        .iter()
        .map(|r| r.pattern.clone())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let available_functions: Vec<String> = state
        .second_order_curves
        .iter()
        .map(|r| r.function.clone())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let available_null_models: Vec<String> = state
        .second_order_curves
        .iter()
        .filter(|r| r.pattern == pattern && r.function == func)
        .map(|r| r.null_model.clone())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let effective_null = if available_null_models.contains(&null_model) {
        null_model
    } else {
        available_null_models.first().cloned().unwrap_or(null_model)
    };

    let available_edges: Vec<String> = state
        .second_order_curves
        .iter()
        .filter(|r| r.pattern == pattern && r.function == func && r.null_model == effective_null)
        .map(|r| r.edge_correction.clone())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();

    let preferred_edge = q.edge.unwrap_or_else(|| {
        if available_edges.iter().any(|e| e == "border") {
            "border".to_string()
        } else if available_edges.iter().any(|e| e == "isotropic") {
            "isotropic".to_string()
        } else {
            available_edges.first().cloned().unwrap_or_default()
        }
    });
    let effective_edge = if available_edges.contains(&preferred_edge) {
        preferred_edge
    } else {
        available_edges.first().cloned().unwrap_or(preferred_edge)
    };

    let points: Vec<SecondOrderCurveRow> = state
        .second_order_curves
        .iter()
        .filter(|r| {
            r.pattern == pattern
                && r.function == func
                && r.null_model == effective_null
                && r.edge_correction == effective_edge
        })
        .cloned()
        .collect();

    let hypothesis_tests: Vec<HypothesisResultRow> = state
        .hypothesis_results
        .iter()
        .filter(|r| {
            (r.pattern == "P1" || r.pattern == "P2" || r.pattern == "P3")
                && (r.function == "L" || r.function == "Linhom" || r.function.starts_with("Quadrat"))
        })
        .cloned()
        .collect();

    Json(SecondOrderResponse {
        pattern,
        func,
        null_model: effective_null,
        edge_correction: effective_edge,
        available_patterns,
        available_functions,
        available_null_models,
        available_edges,
        points,
        hypothesis_tests,
    })
}

pub async fn marked(
    State(state): State<Arc<AppState>>,
    Query(q): Query<PatternQuery>,
) -> Json<MarkedResponse> {
    let pattern = q.pattern.unwrap_or_else(|| "P1".to_string());
    let summary = state
        .marked_summary
        .iter()
        .filter(|r| r.pattern == pattern)
        .cloned()
        .collect();
    let correlations = state
        .mark_correlations
        .iter()
        .filter(|r| r.pattern == pattern)
        .cloned()
        .collect();
    let mark_functions = state
        .mark_functions
        .iter()
        .filter(|r| r.pattern == pattern)
        .cloned()
        .collect();
    let cross_type_functions = state
        .cross_type_functions
        .iter()
        .filter(|r| r.pattern == pattern)
        .cloned()
        .collect();
    let p5_subsets = state
        .p5_subsets
        .iter()
        .filter(|r| r.base_pattern == pattern)
        .cloned()
        .collect();
    let hypothesis_tests = state
        .hypothesis_results
        .iter()
        .filter(|r| r.null_model.contains("random_labeling") || r.null_model.contains("rlabel"))
        .cloned()
        .collect();

    Json(MarkedResponse {
        pattern,
        summary,
        correlations,
        mark_functions,
        cross_type_functions,
        p5_subsets,
        hypothesis_tests,
    })
}

pub async fn clustering(
    State(state): State<Arc<AppState>>,
    Query(q): Query<PatternQuery>,
) -> Json<ClusteringResponse> {
    let pattern = q.pattern.unwrap_or_else(|| "P1".to_string());
    let stability_grid = state
        .dbscan_stability_grid
        .iter()
        .filter(|r| r.pattern == pattern)
        .cloned()
        .collect();
    let kdist = state
        .dbscan_kdist_decimated
        .get(&pattern)
        .cloned()
        .unwrap_or_default();
    let points = state
        .dbscan_points
        .get(&pattern)
        .cloned()
        .unwrap_or_default();

    Json(ClusteringResponse {
        pattern,
        stability_grid,
        kdist,
        points,
        contrast_table: state.contrast_table.clone(),
    })
}

pub async fn temporal(State(state): State<Arc<AppState>>) -> Json<TemporalResponse> {
    Json(TemporalResponse {
        temporal: state.stratified_temporal_summary.clone(),
        spatial: state.stratified_spatial_summary.clone(),
    })
}

pub async fn sensitivity(
    State(state): State<Arc<AppState>>,
    Query(q): Query<SensitivityQuery>,
) -> Json<SensitivityResponse> {
    let axis = q.axis.unwrap_or_else(|| "all".to_string());
    let axes: Vec<String> = state
        .sensitivity_matrix
        .iter()
        .map(|r| r.axis_name.clone())
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();
    let rows = if axis == "all" {
        state.sensitivity_matrix.clone()
    } else {
        state
            .sensitivity_matrix
            .iter()
            .filter(|r| r.axis_name == axis)
            .cloned()
            .collect()
    };

    Json(SensitivityResponse { axis, axes, rows })
}

pub async fn map_basemap(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.basemap_w.clone())
}

pub async fn map_kde(
    State(state): State<Arc<AppState>>,
    AxumPath(layer): AxumPath<String>,
) -> Result<Json<Value>, StatusCode> {
    state
        .kde_grids
        .get("layers")
        .and_then(|layers| layers.get(&layer))
        .cloned()
        .map(Json)
        .ok_or(StatusCode::NOT_FOUND)
}

pub async fn map_quadrats(
    State(state): State<Arc<AppState>>,
    AxumPath(grid): AxumPath<String>,
) -> Result<Json<Value>, StatusCode> {
    let cells = state
        .quadrats_p1
        .get("grids")
        .and_then(|g| g.get(&grid))
        .cloned()
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "grid_type": grid,
        "crs": "EPSG:9377",
        "units": "km",
        "cells": cells,
    })))
}

pub async fn references(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(json!({
        "bibliography": state.references,
        "figures": state.figure_metadata,
    }))
}

pub async fn mentor_visual(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(json!({
        "marginals": state.mentor_marginals,
        "irregular_polygons": state.mentor_irregular_polygons,
        "poisson_ppm": state.mentor_poisson_ppm,
    }))
}

pub async fn mentor_extents(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.mentor_extent_envelopes.clone())
}

pub async fn mentor_distance(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.mentor_csr_ann_gf.clone())
}

pub async fn mentor_hdbscan(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.mentor_hdbscan.clone())
}

pub async fn mentor_regionalization(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.mentor_marked_clustering.clone())
}

pub async fn glm_models(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .glm_models
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.glm_models.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.glm_models.get("units").cloned().unwrap_or(json!("km")),
        "cell_size_km": state.glm_models.get("cell_size_km").cloned().unwrap_or(json!(20)),
        "grid_cells": state.glm_models.get("grid_cells").cloned().unwrap_or(json!([])),
        "all_datasets_summary": state.glm_models.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn areal_glm(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .areal_glm_models
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.areal_glm_models.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.areal_glm_models.get("units").cloned().unwrap_or(json!("km")),
        "cell_size_km": state.areal_glm_models.get("cell_size_km").cloned().unwrap_or(json!(20)),
        "grid_cells": state.areal_glm_models.get("grid_cells").cloned().unwrap_or(json!([])),
        "all_datasets_summary": state.areal_glm_models.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn areal_exploratory(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .areal_exploratory
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.areal_exploratory.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.areal_exploratory.get("units").cloned().unwrap_or(json!("km")),
        "cell_size_km": state.areal_exploratory.get("cell_size_km").cloned().unwrap_or(json!(20)),
        "grid_cells": state.areal_exploratory.get("grid_cells").cloned().unwrap_or(json!([])),
        "dept_polygons": state.areal_exploratory.get("dept_polygons").cloned().unwrap_or(json!([])),
        "weights_edges": state.areal_exploratory.get("weights_edges").cloned().unwrap_or(json!({})),
        "focal_neighbors": state.areal_exploratory.get("focal_neighbors").cloned().unwrap_or(json!({})),
        "dept_w_matrices": state.areal_exploratory.get("dept_w_matrices").cloned().unwrap_or(json!({})),
        "all_datasets_summary": state.areal_exploratory.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn areal_heterogeneity(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .areal_heterogeneity
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.areal_heterogeneity.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.areal_heterogeneity.get("units").cloned().unwrap_or(json!("km")),
        "cell_size_km": state.areal_heterogeneity.get("cell_size_km").cloned().unwrap_or(json!(20)),
        "grid_cells": state.areal_exploratory.get("grid_cells").cloned().unwrap_or(json!([])),
        "dept_polygons": state.areal_exploratory.get("dept_polygons").cloned().unwrap_or(json!([])),
        "all_datasets_summary": state.areal_heterogeneity.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn areal_dependence(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .areal_dependence
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.areal_dependence.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.areal_dependence.get("units").cloned().unwrap_or(json!("km")),
        "cell_size_km": state.areal_dependence.get("cell_size_km").cloned().unwrap_or(json!(20)),
        "grid_cells": state.areal_exploratory.get("grid_cells").cloned().unwrap_or(json!([])),
        "matrix_structure": state.areal_dependence.get("matrix_structure").cloned().unwrap_or(json!({})),
        "anchors": state.areal_dependence.get("anchors").cloned().unwrap_or(json!([])),
        "all_datasets_summary": state.areal_dependence.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn surface_kriging(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .surface_kriging
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.surface_kriging.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.surface_kriging.get("units").cloned().unwrap_or(json!("km")),
        "target_unit": state.surface_kriging.get("target_unit").cloned().unwrap_or(json!("mm/h")),
        "grid_meta": state.surface_kriging.get("grid_meta").cloned().unwrap_or(json!({})),
        "all_datasets_summary": state.surface_kriging.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

pub async fn surface_gp(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Result<Json<Value>, StatusCode> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let pat = state
        .surface_gp
        .get("patterns")
        .and_then(|p| p.get(&ds))
        .ok_or(StatusCode::NOT_FOUND)?;
    Ok(Json(json!({
        "crs": state.surface_gp.get("crs").cloned().unwrap_or(json!("EPSG:9377")),
        "units": state.surface_gp.get("units").cloned().unwrap_or(json!("km")),
        "target_unit": state.surface_gp.get("target_unit").cloned().unwrap_or(json!("mm/h")),
        "grid_meta": state.surface_gp.get("grid_meta").cloned().unwrap_or(json!({})),
        "all_datasets_summary": state.surface_gp.get("all_datasets_summary").cloned().unwrap_or(json!([])),
        "dataset": ds,
        "data": pat.clone(),
    })))
}

fn normalize_dataset_id(raw: Option<&str>) -> String {
    match raw.unwrap_or("P1") {
        "P1" => "P1".to_string(),
        "P2" => "P2".to_string(),
        "P3" => "P3".to_string(),
        "P4" => "P4".to_string(),
        "P5" => "P5".to_string(),
        "P6_1" => "P6_1".to_string(),
        "P6_2" => "P6_2".to_string(),
        _ => "P1".to_string(),
    }
}

pub async fn map_basemap_satellite(State(state): State<Arc<AppState>>) -> Response {
    let path = state.repo_root.join("dashboard/data/basemap_satellite_9377.jpg");
    match fs::read(&path).await {
        Ok(bytes) => {
            let mut resp = Response::new(axum::body::Body::from(bytes));
            let headers = resp.headers_mut();
            headers.insert(header::CONTENT_TYPE, HeaderValue::from_static("image/jpeg"));
            headers.insert(
                header::CACHE_CONTROL,
                HeaderValue::from_static("public, max-age=86400"),
            );
            resp
        }
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

pub async fn map_basemap_labels(State(state): State<Arc<AppState>>) -> Response {
    let path = state.repo_root.join("dashboard/data/basemap_labels_9377.png");
    match fs::read(&path).await {
        Ok(bytes) => {
            let mut resp = Response::new(axum::body::Body::from(bytes));
            let headers = resp.headers_mut();
            headers.insert(header::CONTENT_TYPE, HeaderValue::from_static("image/png"));
            headers.insert(
                header::CACHE_CONTROL,
                HeaderValue::from_static("public, max-age=86400"),
            );
            resp
        }
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

pub async fn parametric_catalog(State(state): State<Arc<AppState>>) -> Json<Value> {
    Json(state.parametric_catalog.clone())
}

pub async fn parametric_first_order(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Json<Value> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let ds_obj = state
        .parametric_first_order
        .get("datasets")
        .and_then(|d| d.get(&ds))
        .cloned()
        .unwrap_or(Value::Null);

    Json(json!({
        "dataset": ds,
        "centrography_all": state.parametric_first_order.get("centrography_all").cloned().unwrap_or(Value::Array(vec![])),
        "quadrat_geometries": state.parametric_first_order.get("quadrat_geometries").cloned().unwrap_or(Value::Null),
        "centrography": ds_obj.get("centrography").cloned().unwrap_or(Value::Null),
        "temporal_shifts": ds_obj.get("temporal_shifts").cloned().unwrap_or(Value::Array(vec![])),
        "weighted_shifts": ds_obj.get("weighted_shifts").cloned().unwrap_or(Value::Array(vec![])),
        "quadrats_summary": ds_obj.get("quadrats_summary").cloned().unwrap_or(Value::Array(vec![])),
        "quadrat_cell_values": ds_obj.get("quadrat_cell_values").cloned().unwrap_or(Value::Null),
        "kde_summary": ds_obj.get("kde_summary").cloned().unwrap_or(Value::Array(vec![])),
        "nearest_neighbor": ds_obj.get("nearest_neighbor").cloned().unwrap_or(Value::Null),
        "maup": state.quadrat_maup_sensitivity,
    }))
}

pub async fn parametric_second_order(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Json<Value> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let func_req = q.func.unwrap_or_else(|| "L".to_string());
    let eff_fn = if func_req == "K" {
        "K"
    } else if func_req == "pcf" {
        "pcf"
    } else {
        "L"
    };

    let sec = state
        .mentor_csr_ann_gf
        .get("second_order_curves")
        .and_then(|m| m.get(&ds))
        .cloned()
        .unwrap_or(Value::Null);
    let pts = sec.get(eff_fn).cloned().unwrap_or(Value::Array(vec![]));

    let dual_key = if eff_fn == "K" { "K_W" } else { "L_W" };
    let ripley_dual = state
        .mentor_csr_ann_gf
        .get("ripley_dual")
        .and_then(|m| m.get(&ds))
        .and_then(|d| d.get(dual_key))
        .cloned()
        .unwrap_or(Value::Null);

    let csv_pat = match ds.as_str() {
        "P1" => "P1",
        "P2" => "P2",
        "P4" => "P3",
        _ => "P1",
    };
    let hypothesis_tests: Vec<HypothesisResultRow> = state
        .hypothesis_results
        .iter()
        .filter(|r| {
            r.pattern == csv_pat
                && r.null_model == "CSR_homogeneo"
                && (r.function == "L" || r.function == "K" || r.function == "G" || r.function == "F")
        })
        .cloned()
        .collect();

    Json(json!({
        "pattern": ds,
        "fn": eff_fn,
        "null_model": "CSR_homogeneo",
        "edge_correction": "border",
        "available_functions": ["K", "L"],
        "available_null_models": ["CSR_homogeneo"],
        "available_edges": ["border"],
        "points": pts,
        "ripley_dual": ripley_dual,
        "hypothesis_tests": hypothesis_tests,
    }))
}

pub async fn parametric_clustering(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Json<Value> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let ds_obj = state
        .parametric_dbscan
        .get("datasets")
        .and_then(|d| d.get(&ds))
        .cloned()
        .unwrap_or(Value::Null);
    Json(json!({
        "dataset": ds,
        "n_total": ds_obj.get("n_total").cloned().unwrap_or(json!(0)),
        "n_evaluated": ds_obj.get("n_evaluated").cloned().unwrap_or(json!(0)),
        "stability_grid": ds_obj.get("stability_grid").cloned().unwrap_or(json!([])),
        "kdist": ds_obj.get("kdist").cloned().unwrap_or(json!([])),
        "points": ds_obj.get("points").cloned().unwrap_or(json!([])),
        "contrast_table": state.contrast_table,
    }))
}

pub async fn parametric_marked_temporal(
    State(state): State<Arc<AppState>>,
    Query(q): Query<DatasetQuery>,
) -> Json<Value> {
    let ds = normalize_dataset_id(q.dataset.as_deref());
    let ds_obj = state
        .parametric_marked_temporal
        .get("datasets")
        .and_then(|d| d.get(&ds))
        .cloned()
        .unwrap_or(Value::Null);

    // Verified R mark/cross curves exist for P1 and old P3 (new P4 = max_pp)
    let r_pat = if ds == "P4" { "P3" } else { "P1" };
    let mark_functions: Vec<MarkFunctionRow> = state
        .mark_functions
        .iter()
        .filter(|r| r.pattern == r_pat)
        .cloned()
        .collect();
    let cross_type_functions: Vec<CrossTypeFunctionRow> = state
        .cross_type_functions
        .iter()
        .filter(|r| r.pattern == r_pat)
        .cloned()
        .collect();
    let p5_subsets: Vec<P5SubsetRow> = state
        .p5_subsets
        .iter()
        .filter(|r| r.base_pattern == if ds == "P2" { "P2" } else { r_pat })
        .cloned()
        .collect();

    Json(json!({
        "dataset": ds,
        "r_reference_pattern": if ds == "P1" || ds == "P4" { ds.clone() } else { "P1 (referencia)".to_string() },
        "summary": ds_obj.get("summary").cloned().unwrap_or(json!([])),
        "correlations": ds_obj.get("correlations").cloned().unwrap_or(json!([])),
        "temporal": ds_obj.get("temporal").cloned().unwrap_or(json!([])),
        "cumulative_age_profile": ds_obj.get("cumulative_age_profile").cloned().unwrap_or(json!([])),
        "spatial": state.stratified_spatial_summary,
        "mark_functions": mark_functions,
        "cross_type_functions": cross_type_functions,
        "p5_subsets": p5_subsets,
    }))
}

pub async fn replay_catalog(State(state): State<Arc<AppState>>) -> Response {
    let path = state.repo_root.join("dashboard/data/replay/catalog.json");
    match fs::read(&path).await {
        Ok(bytes) => {
            let mut resp = Response::new(axum::body::Body::from(bytes));
            let headers = resp.headers_mut();
            headers.insert(header::CONTENT_TYPE, HeaderValue::from_static("application/json; charset=utf-8"));
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=86400"));
            resp
        }
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

pub async fn replay_year(
    State(state): State<Arc<AppState>>,
    AxumPath(year): AxumPath<String>,
) -> Response {
    let Ok(parsed_year) = year.parse::<u16>() else {
        return StatusCode::NOT_FOUND.into_response();
    };
    if !(2001..=2020).contains(&parsed_year) {
        return StatusCode::NOT_FOUND.into_response();
    }
    let path = state
        .repo_root
        .join(format!("dashboard/data/replay/year_{parsed_year}.json"));
    match fs::read(&path).await {
        Ok(bytes) => {
            let mut resp = Response::new(axum::body::Body::from(bytes));
            let headers = resp.headers_mut();
            headers.insert(header::CONTENT_TYPE, HeaderValue::from_static("application/json; charset=utf-8"));
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("public, max-age=86400"));
            resp
        }
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}

pub async fn export_csv(
    State(state): State<Arc<AppState>>,
    AxumPath(table): AxumPath<String>,
) -> Response {
    if !ALLOWED_EXPORT_TABLES.contains(&table.as_str()) {
        return StatusCode::NOT_FOUND.into_response();
    }
    let path = state.repo_root.join("outputs/part_01/tables").join(&table);
    match fs::read(&path).await {
        Ok(bytes) => {
            let mut resp = Response::new(axum::body::Body::from(bytes));
            let headers = resp.headers_mut();
            headers.insert(
                header::CONTENT_TYPE,
                HeaderValue::from_static("text/csv; charset=utf-8"),
            );
            if let Ok(disp) = HeaderValue::from_str(&format!("attachment; filename=\"{table}\"")) {
                headers.insert(header::CONTENT_DISPOSITION, disp);
            }
            resp
        }
        Err(_) => StatusCode::NOT_FOUND.into_response(),
    }
}
