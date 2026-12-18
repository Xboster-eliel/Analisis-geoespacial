//! Axum HTTP server for the IMRDC MCS Spatial Point Pattern Dashboard.

mod loader;
mod models;
mod routes;

use std::net::SocketAddr;
use std::path::Path;
use std::sync::Arc;

use axum::Router;
use axum::body::Body;
use axum::extract::Request;
use axum::http::{HeaderValue, StatusCode, header};
use axum::middleware::{self, Next};
use axum::response::Response;
use axum::routing::get;
use tower::ServiceExt;
use tower_http::compression::CompressionLayer;
use tower_http::cors::{Any, CorsLayer};
use tower_http::services::{ServeDir, ServeFile};

use crate::loader::{ALLOWED_EXPORT_TABLES, AppState, resolve_repo_root};

async fn no_cache_html(req: Request, next: Next) -> Response {
    let mut res = next.run(req).await;
    let is_html = res
        .headers()
        .get(header::CONTENT_TYPE)
        .and_then(|v| v.to_str().ok())
        .map(|ct| ct.starts_with("text/html"))
        .unwrap_or(false);
    if is_html {
        res.headers_mut().insert(
            header::CACHE_CONTROL,
            HeaderValue::from_static("no-cache, no-store, must-revalidate"),
        );
    }
    res
}

pub fn build_router(state: Arc<AppState>) -> Router {
    let figures_dir = state.repo_root.join("outputs/part_01/figures");
    let reports_dir = state.repo_root.join("outputs/part_01/reports");
    let web_dist_dir = state.repo_root.join("dashboard/web/dist");
    let web_index = web_dist_dir.join("index.html");

    let api_router = Router::new()
        .route("/health", get(routes::health))
        .route("/overview", get(routes::overview))
        .route("/methodology", get(routes::methodology))
        .route("/first-order", get(routes::first_order))
        .route("/second-order", get(routes::second_order))
        .route("/marked", get(routes::marked))
        .route("/clustering", get(routes::clustering))
        .route("/temporal", get(routes::temporal))
        .route("/sensitivity", get(routes::sensitivity))
        .route("/maps/basemap", get(routes::map_basemap))
        .route("/maps/basemap-satellite.jpg", get(routes::map_basemap_satellite))
        .route("/maps/basemap-labels.png", get(routes::map_basemap_labels))
        .route("/maps/kde/{layer}", get(routes::map_kde))
        .route("/maps/quadrats/{grid}", get(routes::map_quadrats))
        .route("/references", get(routes::references))
        .route("/parametric/catalog", get(routes::parametric_catalog))
        .route("/parametric/first-order", get(routes::parametric_first_order))
        .route("/parametric/second-order", get(routes::parametric_second_order))
        .route("/parametric/clustering", get(routes::parametric_clustering))
        .route("/parametric/marked-temporal", get(routes::parametric_marked_temporal))
        .route("/mentor/visual", get(routes::mentor_visual))
        .route("/mentor/extents", get(routes::mentor_extents))
        .route("/mentor/distance", get(routes::mentor_distance))
        .route("/mentor/hdbscan", get(routes::mentor_hdbscan))
        .route("/mentor/regionalization", get(routes::mentor_regionalization))
        .route("/glm/models", get(routes::glm_models))
        .route("/areal/glm", get(routes::areal_glm))
        .route("/areal/exploratory", get(routes::areal_exploratory))
        .route("/areal/heterogeneity", get(routes::areal_heterogeneity))
        .route("/areal/dependence", get(routes::areal_dependence))
        .route("/surface/kriging", get(routes::surface_kriging))
        .route("/surface/gp", get(routes::surface_gp))
        .route("/replay/catalog", get(routes::replay_catalog))
        .route("/replay/year/{year}", get(routes::replay_year))
        .route("/export/{table}", get(routes::export_csv));

    let cors = CorsLayer::new()
        .allow_origin(Any)
        .allow_methods(Any)
        .allow_headers(Any);

    let mut app = Router::new()
        .nest("/api", api_router)
        .nest_service("/figures", ServeDir::new(figures_dir))
        .nest_service("/reports", ServeDir::new(reports_dir))
        .with_state(state)
        .layer(CompressionLayer::new())
        .layer(cors);

    if web_dist_dir.is_dir() && web_index.is_file() {
        app = app
            .fallback_service(
                ServeDir::new(web_dist_dir).not_found_service(ServeFile::new(web_index)),
            )
            .layer(middleware::from_fn(no_cache_html));
    }

    app
}

const EXPORT_DATASETS: &[&str] = &["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"];
const EXPORT_LEGACY_PATTERNS: &[&str] = &["P1", "P2", "P3", "P4"];

async fn fetch_router_bytes(app: &Router, uri: &str) -> Result<Vec<u8>, String> {
    let req = Request::builder()
        .uri(uri)
        .body(Body::empty())
        .map_err(|e| format!("Invalid request URI {uri}: {e}"))?;
    let res = app
        .clone()
        .oneshot(req)
        .await
        .map_err(|e| format!("Router error on {uri}: {e}"))?;
    if res.status() != StatusCode::OK {
        return Err(format!("Expected 200 OK on {uri}, got {}", res.status()));
    }
    let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
        .await
        .map_err(|e| format!("Body read error on {uri}: {e}"))?;
    Ok(bytes.to_vec())
}

fn write_static_file(dest: &Path, bytes: &[u8]) -> Result<(), String> {
    if let Some(parent) = dest.parent() {
        std::fs::create_dir_all(parent)
            .map_err(|e| format!("Failed to create dir {}: {e}", parent.display()))?;
    }
    std::fs::write(dest, bytes)
        .map_err(|e| format!("Failed to write {}: {e}", dest.display()))
}

fn copy_dir_files(src_dir: &Path, dst_dir: &Path) -> Result<usize, String> {
    if !src_dir.is_dir() {
        return Ok(0);
    }
    std::fs::create_dir_all(dst_dir)
        .map_err(|e| format!("Failed to create {}: {e}", dst_dir.display()))?;
    let mut copied = 0usize;
    for entry in std::fs::read_dir(src_dir)
        .map_err(|e| format!("Failed to read {}: {e}", src_dir.display()))?
    {
        let entry = entry.map_err(|e| e.to_string())?;
        let p = entry.path();
        if p.is_file() {
            let target = dst_dir.join(entry.file_name());
            std::fs::copy(&p, &target)
                .map_err(|e| format!("Failed to copy {} -> {}: {e}", p.display(), target.display()))?;
            copied += 1;
        }
    }
    Ok(copied)
}

pub async fn export_static_snapshot(state: Arc<AppState>, out_dir: &Path) -> Result<(usize, u64), String> {
    let app = build_router(state.clone());
    let static_api = out_dir.join("static-api");
    let mut count = 0usize;
    let mut total_bytes = 0u64;

    let singleton_routes = [
        ("/api/overview", "overview.json"),
        ("/api/methodology", "methodology.json"),
        ("/api/first-order", "first-order.json"),
        ("/api/temporal", "temporal.json"),
        ("/api/sensitivity?axis=all", "sensitivity/all.json"),
        ("/api/maps/basemap", "maps/basemap.json"),
        ("/api/maps/basemap-satellite.jpg", "maps/basemap-satellite.jpg"),
        ("/api/maps/basemap-labels.png", "maps/basemap-labels.png"),
        ("/api/maps/quadrats/square_50km", "maps/quadrats/square_50km.json"),
        ("/api/maps/quadrats/hex_50km", "maps/quadrats/hex_50km.json"),
        ("/api/references", "references.json"),
        ("/api/mentor/visual", "mentor/visual.json"),
        ("/api/mentor/extents", "mentor/extents.json"),
        ("/api/mentor/distance", "mentor/distance.json"),
        ("/api/mentor/hdbscan", "mentor/hdbscan.json"),
        ("/api/mentor/regionalization", "mentor/regionalization.json"),
        ("/api/parametric/catalog", "parametric/catalog.json"),
    ];

    for (uri, rel) in singleton_routes {
        let bytes = fetch_router_bytes(&app, uri).await?;
        total_bytes += bytes.len() as u64;
        write_static_file(&static_api.join(rel), &bytes)?;
        count += 1;
    }

    if let Some(layers) = state.kde_grids.get("layers").and_then(|v| v.as_object()) {
        for layer in layers.keys() {
            let uri = format!("/api/maps/kde/{layer}");
            let rel = format!("maps/kde/{layer}.json");
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
    }

    for ds in EXPORT_DATASETS {
        for (uri, rel) in [
            (format!("/api/parametric/first-order?dataset={ds}"), format!("parametric/first-order/{ds}.json")),
            (format!("/api/parametric/clustering?dataset={ds}"), format!("parametric/clustering/{ds}.json")),
            (format!("/api/parametric/marked-temporal?dataset={ds}"), format!("parametric/marked-temporal/{ds}.json")),
            (format!("/api/glm/models?dataset={ds}"), format!("glm/models/{ds}.json")),
            (format!("/api/areal/glm?dataset={ds}"), format!("areal/glm/{ds}.json")),
            (format!("/api/areal/exploratory?dataset={ds}"), format!("areal/exploratory/{ds}.json")),
            (format!("/api/areal/heterogeneity?dataset={ds}"), format!("areal/heterogeneity/{ds}.json")),
            (format!("/api/areal/dependence?dataset={ds}"), format!("areal/dependence/{ds}.json")),
            (format!("/api/surface/kriging?dataset={ds}"), format!("surface/kriging/{ds}.json")),
            (format!("/api/surface/gp?dataset={ds}"), format!("surface/gp/{ds}.json")),
        ] {
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
        for func in ["K", "L", "pcf"] {
            let uri = format!("/api/parametric/second-order?dataset={ds}&fn={func}");
            let rel = format!("parametric/second-order/{ds}_{func}.json");
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
    }

    for pat in EXPORT_LEGACY_PATTERNS {
        for (uri, rel) in [
            (format!("/api/marked?pattern={pat}"), format!("marked/{pat}.json")),
            (format!("/api/clustering?pattern={pat}"), format!("clustering/{pat}.json")),
        ] {
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
    }
    for pat in ["P1", "P2", "P3"] {
        for func in ["K", "L", "g", "G", "F", "Linhom"] {
            let uri = format!("/api/second-order?pattern={pat}&fn={func}");
            let rel = format!("second-order/{pat}_{func}.json");
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
    }

    for table in ALLOWED_EXPORT_TABLES {
        let uri = format!("/api/export/{table}");
        let rel = format!("export/{table}");
        let bytes = fetch_router_bytes(&app, &uri).await?;
        total_bytes += bytes.len() as u64;
        write_static_file(&static_api.join(rel), &bytes)?;
        count += 1;
    }

    if state.repo_root.join("dashboard/data/replay/catalog.json").is_file() {
        let bytes = fetch_router_bytes(&app, "/api/replay/catalog").await?;
        total_bytes += bytes.len() as u64;
        write_static_file(&static_api.join("replay/catalog.json"), &bytes)?;
        count += 1;

        for yr in 2001u16..=2020u16 {
            let uri = format!("/api/replay/year/{yr}");
            let rel = format!("replay/year/{yr}.json");
            let bytes = fetch_router_bytes(&app, &uri).await?;
            total_bytes += bytes.len() as u64;
            write_static_file(&static_api.join(rel), &bytes)?;
            count += 1;
        }
    }

    count += copy_dir_files(&state.repo_root.join("outputs/part_01/figures"), &out_dir.join("figures"))?;
    let report_src = state.repo_root.join("outputs/part_01/reports/libro_patrones_puntos_mcs_parte_01.pdf");
    if report_src.is_file() {
        let bytes = std::fs::read(&report_src).map_err(|e| e.to_string())?;
        total_bytes += bytes.len() as u64;
        write_static_file(&out_dir.join("reports/libro_patrones_puntos_mcs_parte_01.pdf"), &bytes)?;
        count += 1;
    }

    Ok((count, total_bytes))
}

#[tokio::main]
async fn main() {
    let args: Vec<String> = std::env::args().collect();
    let export_dir = args
        .windows(2)
        .find(|w| w[0] == "--export-static")
        .map(|w| w[1].clone());

    let repo_root = resolve_repo_root().expect("Failed to locate repository root");
    let state = Arc::new(
        AppState::load_from_repo(repo_root.clone())
            .expect("Failed to load Part 1 verified artifacts"),
    );

    if let Some(dir) = export_dir {
        let out = Path::new(&dir);
        let (count, api_bytes) = export_static_snapshot(state, out)
            .await
            .expect("Static dashboard export failed");
        println!(
            "STATIC EXPORT COMPLETE: files={count}, api_mb={:.2}, out={}",
            (api_bytes as f64) / 1_048_576.0,
            out.display()
        );
        return;
    }

    let port: u16 = std::env::var("PORT")
        .ok()
        .and_then(|s| s.parse().ok())
        .unwrap_or(3200);
    let addr = SocketAddr::from(([127, 0, 0, 1], port));
    println!(
        "MCS IMRDC Dashboard server listening on http://{addr} (repo={})",
        repo_root.display()
    );

    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .expect("Failed to bind HTTP listener");

    axum::serve(listener, build_router(state))
        .with_graceful_shutdown(shutdown_signal())
        .await
        .expect("HTTP server failed");
}

async fn shutdown_signal() {
    let _ = tokio::signal::ctrl_c().await;
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::body::Body;
    use axum::http::{Request, StatusCode};
    use serde_json::Value;
    use tower::ServiceExt;

    fn test_state() -> Arc<AppState> {
        let root = resolve_repo_root().expect("repo root");
        Arc::new(AppState::load_from_repo(root).expect("load state"))
    }

    #[test]
    fn loads_all_verified_tables_with_expected_cardinality() {
        let state = test_state();
        assert_eq!(state.centrography_summary.len(), 4);
        assert_eq!(state.centrography_summary[0].n_points, 11531);
        assert_eq!(state.hypothesis_results.len(), 41);
        assert_eq!(state.sensitivity_matrix.len(), 77);
        assert_eq!(state.nearest_neighbor_summary.len(), 5);
        assert_eq!(state.dbscan_points["P1"].len(), 11531);
        assert!(state.dbscan_kdist_decimated["P1"].len() >= 300);
        assert!(state.methods.iter().all(|m| {
            let blob = format!("{} {} {}", m.method_name, m.math_basis, m.adaptation);
            !blob.contains("Frente") && !blob.contains("pytest") && !blob.contains("audit")
        }));
    }

    #[tokio::test]
    async fn api_second_order_returns_filtered_curve_with_envelopes() {
        let app = build_router(test_state());
        let res = app
            .oneshot(
                Request::builder()
                    .uri("/api/second-order?pattern=P1&fn=L&null_model=CSR_homogeneo&edge=border")
                    .body(Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();
        assert_eq!(res.status(), StatusCode::OK);
        let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
            .await
            .unwrap();
        let json: Value = serde_json::from_slice(&bytes).unwrap();
        let pts = json["points"].as_array().unwrap();
        assert_eq!(pts.len(), 61);
        assert!(pts[10]["lo"].is_number());
        assert!(pts[10]["hi"].is_number());
    }

    #[tokio::test]
    async fn api_export_blocks_path_traversal_and_allows_whitelisted_csv() {
        let app = build_router(test_state());
        let bad = app
            .clone()
            .oneshot(
                Request::builder()
                    .uri("/api/export/..%2F..%2FCargo.toml")
                    .body(Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();
        assert_eq!(bad.status(), StatusCode::NOT_FOUND);

        let ok = app
            .clone()
            .oneshot(
                Request::builder()
                    .uri("/api/export/centrography_summary.csv")
                    .body(Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();
        assert_eq!(ok.status(), StatusCode::OK);
    }

    #[tokio::test]
    async fn api_mentor_routes_return_200_and_expected_keys() {
        let app = build_router(test_state());
        let expected: [(&str, &[&str]); 5] = [
            ("/api/mentor/visual", &["marginals", "irregular_polygons", "poisson_ppm"]),
            ("/api/mentor/extents", &["window_area_km2", "subsets"]),
            ("/api/mentor/distance", &["csr_comparison", "ann_multiorder", "gf_envelopes"]),
            ("/api/mentor/hdbscan", &["min_samples", "patterns"]),
            ("/api/mentor/regionalization", &["patterns"]),
        ];

        for (uri, keys) in expected {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            for key in keys {
                assert!(json.get(key).is_some(), "missing {key} in {uri}");
            }
        }
    }

    #[tokio::test]
    async fn api_glm_route_returns_200_and_all_five_families() {
        let app = build_router(test_state());
        for uri in ["/api/glm/models?dataset=P1", "/api/glm/models?dataset=P6_2"] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            let grid_len = json["grid_cells"].as_array().map(|a| a.len()).unwrap_or(0);
            assert!(grid_len >= 500, "expected >= 500 GLM grid cells for {uri}, got {grid_len}");
            for fam in ["gaussian", "logistic", "poisson", "negbin", "zero_inflated"] {
                assert!(
                    json["data"].get(fam).is_some(),
                    "missing GLM family {fam} in {uri}"
                );
            }
        }
    }

    #[tokio::test]
    async fn api_areal_routes_return_200_and_all_sections() {
        let app = build_router(test_state());
        for (uri, keys) in [
            (
                "/api/areal/exploratory?dataset=P1",
                &["choropleth", "weights_gisa", "lisa"][..],
            ),
            (
                "/api/areal/heterogeneity?dataset=P6_2",
                &["responses"][..],
            ),
            (
                "/api/areal/dependence?dataset=P1",
                &["responses"][..],
            ),
        ] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            let grid_len = json["grid_cells"].as_array().map(|a| a.len()).unwrap_or(0);
            assert!(grid_len >= 500, "expected >= 500 areal grid cells for {uri}");
            for key in keys {
                assert!(json["data"].get(key).is_some(), "missing {key} in {uri}");
            }
            if uri.contains("/exploratory") {
                assert!(json["data"]["choropleth"].get("mask_stats").is_some(), "missing mask_stats in {uri}");
                assert!(json["data"]["choropleth"].get("mask_audit").is_none(), "forbidden mask_audit in {uri}");
                assert!(json.get("focal_neighbors").is_some(), "missing focal_neighbors in {uri}");
                assert!(json["data"]["choropleth"].get("sample_masks").is_some(), "missing sample_masks in {uri}");
            } else {
                assert!(json["data"]["responses"].get("log_cov").is_some(), "missing log_cov in {uri}");
            }
        }
    }

    #[tokio::test]
    async fn api_areal_glm_route_returns_200_and_all_five_families_without_leaks() {
        let app = build_router(test_state());
        for uri in ["/api/areal/glm?dataset=P1", "/api/areal/glm?dataset=P6_2"] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let raw_text = std::str::from_utf8(&bytes).unwrap().to_lowercase();
            assert!(!raw_text.contains("centroid"), "forbidden centroid leak in {uri}");
            assert!(!raw_text.contains("mask_audit"), "forbidden mask_audit leak in {uri}");
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            let grid_len = json["grid_cells"].as_array().map(|a| a.len()).unwrap_or(0);
            assert_eq!(grid_len, 775, "expected 775 areal grid cells for {uri}");
            for fam in ["gaussian", "logistic", "poisson", "negbin", "zero_inflated"] {
                assert!(
                    json["data"].get(fam).is_some(),
                    "missing areal GLM family {fam} in {uri}"
                );
            }
            for reg in ["extremos_p90", "total"] {
                let obs_z = json["data"]["zero_inflated"]["regimes"][reg]["summary"]["obs_zeros"]
                    .as_u64()
                    .unwrap_or(0);
                assert!(obs_z > 0, "expected obs_zeros > 0 in {uri} regime {reg}");
            }
        }
    }

    #[tokio::test]
    async fn api_parametric_and_satellite_routes_return_200() {
        let app = build_router(test_state());
        for uri in [
            "/api/maps/basemap-satellite.jpg",
            "/api/maps/basemap-labels.png",
            "/api/maps/kde/P1_kde_diggle_h25",
            "/api/maps/kde/P1_nw_max_pp_h25",
            "/api/maps/kde/P6_2_kde_diggle_h40",
            "/api/maps/kde/P6_2_nw_duration_h25",
            "/api/parametric/catalog",
            "/api/parametric/first-order?dataset=P6_2",
            "/api/parametric/second-order?dataset=P5&fn=L",
            "/api/parametric/clustering?dataset=P5",
            "/api/parametric/marked-temporal?dataset=P6_2",
        ] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
        }

        let fo_res = app
            .clone()
            .oneshot(
                Request::builder()
                    .uri("/api/parametric/first-order?dataset=P1")
                    .body(Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();
        assert_eq!(fo_res.status(), StatusCode::OK);
        let fo_bytes = axum::body::to_bytes(fo_res.into_body(), usize::MAX)
            .await
            .unwrap();
        let fo_json: Value = serde_json::from_slice(&fo_bytes).unwrap();
        assert!(
            fo_json["temporal_shifts"]
                .as_array()
                .map(|a| a.len() >= 8)
                .unwrap_or(false),
            "expected >= 8 temporal_shifts in P1"
        );
        assert_eq!(
            fo_json["weighted_shifts"]
                .as_array()
                .map(|a| a.len())
                .unwrap_or(0),
            4
        );
        assert!(fo_json["nearest_neighbor"]["mc_mean_d1_km"].is_number());
        assert!(fo_json["nearest_neighbor"]["boot_d1_ci95_lo_km"].is_number());

        for uri in [
            "/api/parametric/second-order?dataset=P3&fn=K",
            "/api/parametric/second-order?dataset=P1&fn=K",
        ] {
            let sec_res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(sec_res.status(), StatusCode::OK);
            let sec_bytes = axum::body::to_bytes(sec_res.into_body(), usize::MAX)
                .await
                .unwrap();
            let sec_json: Value = serde_json::from_slice(&sec_bytes).unwrap();
            let pts = sec_json["points"].as_array().unwrap();
            assert!(!pts.is_empty(), "expected non-empty points for {uri}");
            assert!(pts[5]["lo"].is_number(), "expected lo envelope in {uri}");
            assert!(pts[5]["hi"].is_number(), "expected hi envelope in {uri}");
            assert_eq!(
                sec_json["ripley_dual"]["simulations"]
                    .as_array()
                    .map(|a| a.len())
                    .unwrap_or(0),
                99,
                "expected 99 trajectories in {uri}"
            );
        }

        let md_res = app
            .clone()
            .oneshot(
                Request::builder()
                    .uri("/api/mentor/distance")
                    .body(Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap();
        assert_eq!(md_res.status(), StatusCode::OK);
        let md_bytes = axum::body::to_bytes(md_res.into_body(), usize::MAX)
            .await
            .unwrap();
        let md_json: Value = serde_json::from_slice(&md_bytes).unwrap();
        assert_eq!(
            md_json["ripley_dual"]["P1"]["G_W"]["simulations"]
                .as_array()
                .map(|a| a.len())
                .unwrap_or(0),
            99
        );
        assert_eq!(
            md_json["ripley_dual"]["P1"]["G_bbox"]["simulations"]
                .as_array()
                .map(|a| a.len())
                .unwrap_or(0),
            99
        );

        let root_res = app
            .clone()
            .oneshot(Request::builder().uri("/").body(Body::empty()).unwrap())
            .await
            .unwrap();
        if root_res.status() == StatusCode::OK {
            let cc = root_res
                .headers()
                .get(header::CACHE_CONTROL)
                .and_then(|v| v.to_str().ok())
                .unwrap_or("");
            assert!(cc.contains("no-cache"), "expected no-cache on /, got {cc}");
        }
    }

    #[tokio::test]
    async fn api_surface_kriging_route_returns_200_for_all_datasets() {
        let app = build_router(test_state());
        for uri in [
            "/api/surface/kriging?dataset=P1",
            "/api/surface/kriging?dataset=P2",
            "/api/surface/kriging?dataset=P3",
            "/api/surface/kriging?dataset=P4",
            "/api/surface/kriging?dataset=P5",
            "/api/surface/kriging?dataset=P6_1",
            "/api/surface/kriging?dataset=P6_2",
        ] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            assert!(json["data"]["deterministic"].is_object(), "missing deterministic in {uri}");
            assert!(json["data"]["variography"].is_object(), "missing variography in {uri}");
            let loocv = json["data"]["kriging"]["cv_tournament"]["loocv"]
                .as_array()
                .unwrap();
            assert_eq!(loocv.len(), 8, "expected 8 methods in {uri}");
            let cv_cols = json["data"]["kriging"]["cv_columns"].as_array().unwrap();
            assert_eq!(cv_cols.len(), 19, "expected 19 cv_columns in {uri}");
        }
    }

    #[tokio::test]
    async fn api_surface_gp_route_returns_200_for_all_datasets() {
        let app = build_router(test_state());
        for uri in [
            "/api/surface/gp?dataset=P1",
            "/api/surface/gp?dataset=P2",
            "/api/surface/gp?dataset=P3",
            "/api/surface/gp?dataset=P4",
            "/api/surface/gp?dataset=P5",
            "/api/surface/gp?dataset=P6_1",
            "/api/surface/gp?dataset=P6_2",
        ] {
            let res = app
                .clone()
                .oneshot(Request::builder().uri(uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(res.status(), StatusCode::OK, "failed {uri}");
            let bytes = axum::body::to_bytes(res.into_body(), usize::MAX)
                .await
                .unwrap();
            let json: Value = serde_json::from_slice(&bytes).unwrap();
            let k_rows = json["data"]["foundations"]["kernel_comparison"]
                .as_array()
                .unwrap();
            assert_eq!(k_rows.len(), 8, "expected 8 GP kernels in {uri}");
            let eq_checks = json["data"]["equivalence_and_extensions"]["equivalence"]["fixed_param_checks"]
                .as_array()
                .unwrap();
            assert!(eq_checks.len() >= 3, "expected 3 equivalence checks in {uri}");
            let max_diff_ok = eq_checks[1]["max_abs_diff_pred"].as_f64().unwrap();
            assert!(max_diff_ok < 1e-5, "GP-OK fixed-param diff {max_diff_ok} in {uri}");
            assert!(json["data"]["equivalence_and_extensions"]["gpc"]["cv_comparison"].is_array());
            assert!(json["data"]["equivalence_and_extensions"]["lgcp"]["comparison"].is_array());
        }
    }

    #[tokio::test]
    async fn export_static_snapshot_writes_complete_api_bundle() {
        let state = test_state();
        let out_dir = std::env::temp_dir().join(format!("mcs_static_test_{}", std::process::id()));
        if out_dir.exists() {
            let _ = std::fs::remove_dir_all(&out_dir);
        }
        let (count, bytes) = export_static_snapshot(state, &out_dir)
            .await
            .expect("static export should succeed");
        assert!(count >= 120, "expected >= 120 exported files, got {count}");
        assert!(bytes > 1_000_000, "expected >1 MB exported data");
        for rel in [
            "static-api/overview.json",
            "static-api/maps/basemap-satellite.jpg",
            "static-api/parametric/first-order/P1.json",
            "static-api/areal/exploratory/P1.json",
            "static-api/surface/kriging/P6_2.json",
            "static-api/surface/gp/P1.json",
            "static-api/replay/catalog.json",
            "static-api/replay/year/2013.json",
            "static-api/export/sensitivity_matrix.csv",
            "reports/libro_patrones_puntos_mcs_parte_01.pdf",
        ] {
            assert!(out_dir.join(rel).is_file(), "missing exported artifact {rel}");
        }
        let _ = std::fs::remove_dir_all(&out_dir);
    }

    #[tokio::test]
    async fn api_replay_catalog_and_year_routes_return_200_and_block_invalid_year() {
        let app = build_router(test_state());
        let cat = app
            .clone()
            .oneshot(Request::builder().uri("/api/replay/catalog").body(Body::empty()).unwrap())
            .await
            .unwrap();
        assert_eq!(cat.status(), StatusCode::OK);

        let y2013 = app
            .clone()
            .oneshot(Request::builder().uri("/api/replay/year/2013").body(Body::empty()).unwrap())
            .await
            .unwrap();
        assert_eq!(y2013.status(), StatusCode::OK);

        for bad_uri in ["/api/replay/year/1999", "/api/replay/year/..%2Fcatalog"] {
            let bad = app
                .clone()
                .oneshot(Request::builder().uri(bad_uri).body(Body::empty()).unwrap())
                .await
                .unwrap();
            assert_eq!(bad.status(), StatusCode::NOT_FOUND, "expected 404 on {bad_uri}");
        }
    }
}
