import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import {
  CHAPTER_NAV_ITEMS,
  CHAPTERS_COPY,
  DATASET_OPTIONS,
  HOME_COPY,
} from "../content/chaptersCopy";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { ChapterShell } from "../components/layout/ChapterShell";
import { Chapter2DistanceCsr } from "../chapters/Chapter2DistanceCsr";
import { Chapter4MarkedRegionalization } from "../chapters/Chapter4MarkedRegionalization";
import { Chapter5MarkedTemporal } from "../chapters/Chapter5MarkedTemporal";
import { Chapter6GaussianGlm } from "../chapters/Chapter6GaussianGlm";
import { Chapter7LogisticGlm } from "../chapters/Chapter7LogisticGlm";
import { Chapter8PoissonGlm } from "../chapters/Chapter8PoissonGlm";
import { Chapter9NegBinGlm } from "../chapters/Chapter9NegBinGlm";
import { Chapter10ZeroInflatedGlm } from "../chapters/Chapter10ZeroInflatedGlm";
import { Chapter11ArealChoropleth } from "../chapters/Chapter11ArealChoropleth";
import { Chapter17SarModels } from "../chapters/Chapter17SarModels";
import { Chapter18CarModels } from "../chapters/Chapter18CarModels";
import { Chapter19SurfaceDeterministic } from "../chapters/Chapter19SurfaceDeterministic";
import { Chapter20Variography } from "../chapters/Chapter20Variography";
import { Chapter21KrigingValidation } from "../chapters/Chapter21KrigingValidation";
import { Chapter22GpFoundations } from "../chapters/Chapter22GpFoundations";
import { Chapter23GpKrigingExtensions } from "../chapters/Chapter23GpKrigingExtensions";
import { ChapterReplayMcs } from "../chapters/ChapterReplayMcs";
import {
  Cap1CentrographyLab,
  Cap4DbscanTheoryLab,
} from "../components/methodology/MethodologyLabs";
import {
  Cap11ChoroplethLab,
  Cap18CarPrecisionLab,
} from "../components/methodology/ArealMethodologyLabs";
import {
  Cap19DeterministicLab,
  Cap20VariogramLab,
  Cap21KrigingSystemLab,
} from "../components/methodology/SurfaceMethodologyLabs";
import {
  Cap22DimensionCholeskyLab,
  Cap22PriorPosteriorNoiseLab,
  Cap23EquivalenceLab,
} from "../components/methodology/GpMethodologyLabs";
import { runDbscanWithTrace } from "../utils/dbscanEngine";
import type { MrdcSubtabId } from "../types/api";
import { App } from "../App";

describe("Mentor Curriculum Parity, Scientific Interpretations & Editorial Compliance", () => {
  it("contains zero internal audit jargon, out-of-scope methods, or unhedged causal phrasing", () => {
    const serialized = JSON.stringify({
      CHAPTER_NAV_ITEMS,
      CHAPTERS_COPY,
      DATASET_OPTIONS,
      HOME_COPY,
      TOPIC_FORMULAS,
    });
    const forbidden = [
      /\bFrente\s+[A-F]\b/,
      /audit_frente_f/i,
      /\bpytest\b/i,
      /\bSHA-256\b/i,
      /\bguard\s+rows\b/i,
      /\bPASS\b/,
      /\bFAIL\b/,
      /\bgate\b/i,
      /\bT[1-4]-F\d/i,
      /\bD0[1-9]\b|\bD1[0-6]\b/,
      /\bM[1-6]\b/,
      /\bR6\b/,
      /\bHDBSCAN\b/i,
      /Subregi[oó]n/i,
      /\bmarkcorr\b|\bLcross\b|\bpcfinhom\b|\bL_inhom\b/i,
      /UTC-5/,
      /demuestra causalidad/i,
      /causa directamente/i,
    ];
    for (const pat of forbidden) {
      expect(serialized).not.toMatch(pat);
    }
  });

  it("defines all chapters across Tema 1, Tema 2, and Tema 3 aligned with mentor slides #/10-#/21 + 14_Kriging", () => {
    expect(CHAPTER_NAV_ITEMS.map((c) => c.id)).toEqual([
      "inicio",
      "replay_mcs",
      "cap1",
      "cap2",
      "cap3",
      "cap4",
      "cap5",
      "cap6",
      "cap7",
      "cap8",
      "cap9",
      "cap10",
      "cap11",
      "cap20_gauss",
      "cap20_logit",
      "cap20_pois",
      "cap20_nb",
      "cap20_zi",
      "cap12",
      "cap13",
      "cap14",
      "cap15",
      "cap16",
      "cap17",
      "cap18",
      "cap19_det",
      "cap20_vario",
      "cap21_kriging",
      "cap22_gp_foundations",
      "cap23_gp_kriging_ext",
    ]);
    expect(DATASET_OPTIONS.map((d) => d.id)).toEqual([
      "P1",
      "P2",
      "P3",
      "P4",
      "P5",
      "P6_1",
      "P6_2",
    ]);
    const keys = [
      "cap1",
      "cap2",
      "cap3",
      "cap4",
      "cap5",
      "cap6",
      "cap7",
      "cap8",
      "cap9",
      "cap10",
      "cap11",
      "cap20_gauss",
      "cap20_logit",
      "cap20_pois",
      "cap20_nb",
      "cap20_zi",
      "cap12",
      "cap13",
      "cap14",
      "cap15",
      "cap16",
      "cap17",
      "cap18",
      "cap19_det",
      "cap20_vario",
      "cap21_kriging",
      "cap22_gp_foundations",
      "cap23_gp_kriging_ext",
    ] as const;
    for (const k of keys) {
      const ch = CHAPTERS_COPY[k];
      expect(ch.methodology.summary.length).toBeGreaterThan(20);
      expect(ch.methodology.bullets.length).toBeGreaterThan(0);
      expect(ch.methodology.equations.length).toBeGreaterThan(0);
      expect(ch.discussion.length).toBeGreaterThan(0);
      expect(ch.conclusion.length).toBeGreaterThan(0);
    }
  });

  it("switches Metodología, Resultados, Discusión and Conclusión inside ChapterShell with dynamic synthesis", () => {
    function Harness() {
      const [tab, setTab] = useState<MrdcSubtabId>("metodologia");
      return (
        <ChapterShell
          copy={CHAPTERS_COPY.cap1}
          activeSubtab={tab}
          onSelectSubtab={setTab}
          onSelectChapter={() => { }}
          resultsSummary={<div>SINTESIS_RESULTADOS</div>}
          resultsContent={<div>CONTENIDO_RESULTADOS_CAP1</div>}
          discussionDynamic={["HALLAZGO_DINAMICO_1"]}
          conclusionDynamic={["CONCLUSION_DINAMICA_1"]}
        />
      );
    }
    render(<Harness />);

    expect(
      screen.getByText(/Diseño metodológico del capítulo/i)
    ).toBeInTheDocument();

    const resTab = screen.getByRole("tab", { name: "Resultados" });
    fireEvent.click(resTab);
    expect(screen.getByText("SINTESIS_RESULTADOS")).toBeInTheDocument();
    expect(screen.getByText("CONTENIDO_RESULTADOS_CAP1")).toBeInTheDocument();

    fireEvent.keyDown(resTab, { key: "ArrowRight" });
    expect(screen.getByText("HALLAZGO_DINAMICO_1")).toBeInTheDocument();
    expect(
      screen.getByText(/Discusión física y estadística/i)
    ).toBeInTheDocument();

    const discTab = screen.getByRole("tab", { name: "Discusión" });
    fireEvent.keyDown(discTab, { key: "ArrowRight" });
    expect(screen.getByText("CONCLUSION_DINAMICA_1")).toBeInTheDocument();
    expect(
      screen.getByText(/Conclusiones generales del capítulo/i)
    ).toBeInTheDocument();
  });

  it("navigates Cap. 1, Cap. 2 (real departments & QStatistic Obs vs CSR) and Cap. 3 (NN Bell #/10/27)", async () => {
    const emptyBasemap = {
      crs: "EPSG:9377",
      units: "km",
      view_bounds_km: [4430, 1940, 5025, 2660],
      window_w: {
        area_km2: 296021.12,
        perimeter_km: 2189.8,
        bounds_km: [4483, 1994, 4973, 2606],
        rings: [],
      },
      countries: [],
      coastline: [],
      admin1_lines: [],
    };
    const mockCell = {
      cell_id: "r0c0",
      area_km2: 18000,
      o_k: 450,
      e_k: 400,
      intensity_km2: 0.025,
      pearson_resid: null,
      mark_mean: null,
      mark_median: null,
      rings: [[[4500, 2100], [4600, 2100], [4600, 2200], [4500, 2200], [4500, 2100]]],
    };
    const mockFetch = vi.fn((url: string) => {
      if (url.includes("/api/overview")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            study: {
              title: "Test",
              period_utc: "2001–2020",
              crs: "EPSG:9377",
              window_bounds_deg: [-77.65, 3.95, -73.25, 9.45],
              window_area_km2: 296021.12,
              window_perimeter_km: 2189.8,
              valid_exposure_hours: 80193,
              n_tracks: 11531,
              n_observations: 108484,
              mean_propagation_shift_km: 39.12,
              p1_clark_evans_r: 0.64,
              p4_clark_evans_r_naive: 0.201,
            },
            patterns: [],
            questions: [],
          }),
        });
      }
      if (url.includes("/api/parametric/catalog")) {
        return Promise.resolve({ ok: true, json: async () => ({ datasets: [] }) });
      }
      if (url.includes("/api/maps/basemap")) {
        return Promise.resolve({ ok: true, json: async () => emptyBasemap });
      }
      if (url.includes("/api/references")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            bibliography: { count: 0, references: [] },
            figures: { figures: [] },
          }),
        });
      }
      if (url.includes("/api/parametric/first-order")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            dataset: "P6_2",
            centrography_all: [],
            centrography: {
              n_points: 21561,
              mean_x_km: 4667.6,
              mean_y_km: 2314.3,
              median_x_km: 4629.8,
              median_y_km: 2320.5,
              weighted_mean_x_km: null,
              weighted_mean_y_km: null,
              std_distance_km: 192.33,
              sde_major_km: 224.7,
              sde_minor_km: 153.2,
              sde_angle_deg: 61.3,
              anisotropy: 0.318,
              hull_area_km2: 265000,
              mrr_area_km2: 270000,
              pattern: "P6_2",
            },
            quadrat_geometries: {
              square_50km: [mockCell],
              qstat_4x4: [mockCell],
              hex_50km: [mockCell],
            },
            temporal_shifts: [
              {
                pattern: "P6_2",
                group: "estacional",
                stratum: "DEF",
                n_points: 4200,
                mean_x_km: 4650,
                mean_y_km: 2300,
                median_x_km: 4620,
                median_y_km: 2305,
                std_distance_km: 190,
                sde_major_km: 220,
                sde_minor_km: 150,
                sde_angle_deg: 61,
                anisotropy: 0.31,
                shift_from_unweighted_km: 0,
              },
              {
                pattern: "P6_2",
                group: "estacional",
                stratum: "JJA",
                n_points: 6100,
                mean_x_km: 4680,
                mean_y_km: 2340,
                median_x_km: 4660,
                median_y_km: 2345,
                std_distance_km: 185,
                sde_major_km: 215,
                sde_minor_km: 145,
                sde_angle_deg: 62,
                anisotropy: 0.32,
                shift_from_unweighted_km: 50,
              },
            ],
            weighted_shifts: [],
            quadrats_summary: [
              {
                grid_type: "square_50km",
                grid_label: "Cuadrada 50 km",
                cell_size_km: 50,
                n_cells: 130,
                n_points_total: 21561,
                n_points_in_w: 21561,
                sum_area_km2: 296021,
                window_area_km2: 296021,
                chi2: 9200.5,
                df: 129,
                p_chi2: 0,
                p_mc: 0.002,
                M_sims: 499,
                vmr: 45.2,
                morisita: 1.42,
                pct_expected_lt_5: 0,
                chi2_assumption_violated: false,
                sparse_warning: false,
                pattern: "P6_2",
              },
            ],
            quadrat_cell_values: {
              square_50km: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
              qstat_4x4: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
              hex_50km: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
            },
            kde_summary: [],
            nearest_neighbor: {
              n_points: 21561,
              window_area_km2: 296021,
              window_perimeter_km: 2189.8,
              min_d1_km: 0.5,
              mean_d1_km: 1.19,
              median_d1_km: 0.9,
              mean_d2_km: 2.0,
              mean_d3_km: 2.8,
              mean_d1_naive_km: 1.19,
              median_d1_naive_km: 0.9,
              mean_d1_intra_km: 25.0,
              median_d1_intra_km: 23.8,
              mean_d1_inter_km: 1.38,
              median_d1_inter_km: 1.1,
              expected_d1_naive_km: 1.852,
              expected_d1_donnelly_km: 1.858,
              clark_evans_R_naive: 0.643,
              clark_evans_z_naive: -99.1,
              clark_evans_p_naive: 0,
              clark_evans_R: 0.64,
              clark_evans_z: -99.5,
              clark_evans_p: 0,
              pattern: "P6_2",
              mode: "trayectoria_completa",
            },
            maup: [],
          }),
        });
      }
      if (url.includes("/api/maps/kde/")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            layer_id: "P6_2_kde_diggle_h25",
            label: "P6_2 · KDE Diggle (h = 25 km)",
            units: "eventos/km²",
            crs: "EPSG:9377",
            nx: 2,
            ny: 2,
            row_order: "top_to_bottom",
            bounds_km: [4478, 1985, 4978, 2610],
            min_val: 0.001,
            max_val: 0.145,
            mean_val: 0.042,
            values: [0.01, 0.02, 0.03, 0.04],
          }),
        });
      }
      if (url.includes("/api/mentor/visual")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            marginals: { patterns: {} },
            irregular_polygons: {
              n_regions: 3,
              total_area_km2: 107625,
              regions: [
                {
                  region_id: "DEP_01",
                  label: "Antioquia",
                  department: "Antioquia",
                  zone: "Colombia",
                  country: "Colombia",
                  lon_deg: -75.5,
                  lat_deg: 6.9,
                  area_km2: 62960.9,
                  n_p1: 2100,
                  density_p1_km2: 0.033,
                  n_p2: 2050,
                  density_p2_km2: 0.032,
                  n_p3: 20000,
                  density_p3_km2: 0.31,
                  mean_max_pp_p1: 12.1,
                  counts: { P6_2: 4100 },
                  densities: { P6_2: 0.0651 },
                  rings: [],
                },
                {
                  region_id: "DEP_09",
                  label: "Córdoba",
                  department: "Córdoba",
                  zone: "Colombia",
                  country: "Colombia",
                  lon_deg: -75.8,
                  lat_deg: 8.3,
                  area_km2: 25148.5,
                  n_p1: 1100,
                  density_p1_km2: 0.044,
                  n_p2: 1050,
                  density_p2_km2: 0.041,
                  n_p3: 9800,
                  density_p3_km2: 0.39,
                  mean_max_pp_p1: 10.5,
                  counts: { P6_2: 2200 },
                  densities: { P6_2: 0.0875 },
                  rings: [],
                },
              ],
            },
            poisson_ppm: { quadrature_cell_km: 10, n_quadrature_cells: 0, patterns: {} },
          }),
        });
      }
      if (url.includes("/api/mentor/distance")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            csr_comparison: {
              quadrat_50km_obs: { n_cells: 130, chi2: 3575, df: 129, p_chi2: 0, vmr: 35 },
              quadrat_50km_csr: { n_cells: 130, chi2: 121.6, df: 129, p_chi2: 0.66, vmr: 1.0 },
              obs_sample_points: [[4700, 2300]],
              csr_w_sample_points: [[4720, 2310]],
              csr_alpha_p90_points: [[4710, 2305]],
              by_dataset: {
                P6_2: {
                  obs_sample_points: [[4700, 2300]],
                  csr_w_sample_points: [[4720, 2310]],
                  csr_alpha_sample_points: [[4710, 2305]],
                  alpha_area_km2: 235000,
                  alpha_shape_rings: [[[4500, 2100], [4900, 2100], [4900, 2500], [4500, 2500], [4500, 2100]]],
                  qstat_comparison: {
                    qstat_4x4: {
                      grid_key: "qstat_4x4",
                      label: "Cuadrante QStatistic 4×4",
                      obs_summary: { chi2: 9200, df: 15, vmr: 510, p_mc: 0.002, p_chi2: 0, morisita: 1.35 },
                      csr_summary: { chi2: 14.2, df: 15, vmr: 0.95, p_mc: 0.51, p_chi2: 0.51, morisita: 1.0 },
                      csr_cells: [{ cell_id: "r0c0", o_k: 405, e_k: 400, intensity_km2: 0.0225 }],
                    },
                  },
                },
              },
            },
            ann_multiorder: { P6_2: [{ k: 1, obs_km: 1.19, theo_csr_km: 1.85, ratio: 0.64 }] },
            gf_envelopes: { P6_2: { G: [{ r_km: 5, obs: 0.9, theo: 0.4, lo: 0.3, hi: 0.5 }], F: [{ r_km: 10, obs: 0.3, theo: 0.6, lo: 0.5, hi: 0.7 }] } },
            ripley_dual: {
              P6_2: {
                n_total: 21561,
                n_sample: 1500,
                n_simulations: 2,
                bbox_km: [4500, 2000, 4950, 2600],
                G_W: { domain: "W", support_km: [0, 5, 10], obs: [0, 0.85, 0.96], median: [0, 0.25, 0.65], lo: [0, 0.2, 0.6], hi: [0, 0.3, 0.7], simulations: [[0, 0.22, 0.62], [0, 0.28, 0.68]] },
                F_W: { domain: "W", support_km: [0, 5, 10], obs: [0, 0.15, 0.45], median: [0, 0.26, 0.66], lo: [0, 0.21, 0.61], hi: [0, 0.31, 0.71], simulations: [[0, 0.23, 0.63], [0, 0.29, 0.69]] },
                G_bbox: { domain: "bbox", support_km: [0, 5, 10], obs: [0, 0.85, 0.96], median: [0, 0.18, 0.52], lo: [0, 0.15, 0.48], hi: [0, 0.22, 0.56], simulations: [[0, 0.17, 0.50], [0, 0.20, 0.54]] },
                F_bbox: { domain: "bbox", support_km: [0, 5, 10], obs: [0, 0.15, 0.45], median: [0, 0.19, 0.53], lo: [0, 0.16, 0.49], hi: [0, 0.23, 0.57], simulations: [[0, 0.18, 0.51], [0, 0.21, 0.55]] },
                K_W: { domain: "W", support_km: [0, 20, 40], obs: [0, 2400, 8100], median: [0, 1250, 5020], lo: [0, 1180, 4800], hi: [0, 1320, 5200], simulations: [[0, 1200, 4900], [0, 1300, 5100]] },
                L_W: { domain: "W", support_km: [0, 20, 40], obs: [0, 27.6, 50.8], median: [0, 19.9, 40.0], lo: [0, 19.4, 39.1], hi: [0, 20.5, 40.7], simulations: [[0, 19.5, 39.5], [0, 20.3, 40.4]] },
              },
            },
          }),
        });
      }
      if (url.includes("/api/mentor/extents")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({ window_area_km2: 296021.12, subsets: {} }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", mockFetch);
    vi.spyOn(window, "scrollTo").mockImplementation(() => { });

    render(<App />);
    expect((await screen.findAllByText(/11\.531|11,531/)).length).toBeGreaterThan(0);

    // Expand left sidebar drawer and switch to P6.2
    const launcher = screen.getByRole("button", { name: /Abrir panel de navegación/i });
    fireEvent.click(launcher);
    fireEvent.click(screen.getByRole("button", { name: /P6\.2 · Duración acum\./i }));

    // Cap. 1: Visualización, Desplazamientos centrográficos y Ejemplo numérico
    fireEvent.click(screen.getByRole("button", { name: "Cap. 1 · Visualización y centrografía" }));
    expect(
      await screen.findByText(/Diagrama conjunto con histogramas marginales y centrografía \(P6_2\)/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Desplazamientos centrográficos estacionales, día\/noche y ponderados \(P6_2\)/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Extensión espacial: Casco Convexo y Forma Alfa \(P6_2\)/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Ejemplo numérico paso a paso/i).length).toBeGreaterThan(0);

    // Cap. 2: CSR, Escala común × CSR, Cuadrantes 50x50 km, Departamentos Reales y Nadaraya–Watson
    fireEvent.click(launcher);
    fireEvent.click(screen.getByRole("button", { name: "Cap. 2 · CSR, cuadrantes y densidad" }));
    expect(
      await screen.findByText(/Escala común de densidad en Cap\. 2/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Estadística de cuadrantes \(QStatistic Observado vs\. CSR\)/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText(/50 × 50 km/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Superficie condicional de marcas: Nadaraya–Watson/i)).toBeInTheDocument();
    expect((await screen.findAllByText(/Córdoba/)).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Antioquia/).length).toBeGreaterThan(0);

    // Cap. 3: NN Bell Chart #/10/27 + Dual Ripley (G/F W vs bbox)
    fireEvent.click(launcher);
    fireEvent.click(screen.getByRole("button", { name: "Cap. 3 · Distancia y Ripley" }));
    expect(
      await screen.findByText(/Distribución estandarizada NN/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Agrupado \(z < −1,65\)/i)).toBeInTheDocument();
    expect(
      (await screen.findAllByText(/Función G de Ripley · G\(d\) · P6_2/i)).length
    ).toBeGreaterThan(0);
    expect(screen.getAllByText(/Mediana CSR/i).length).toBeGreaterThan(0);

    const domainSel = screen.getByLabelText(/Dominio de simulación CSR/i);
    fireEvent.change(domainSel, { target: { value: "bbox" } });
    expect(screen.getAllByText(/Caja delimitadora/i).length).toBeGreaterThan(0);
  }, 15000);

  it("renders Chapter 2 without crashing when quadrat_geometries lacks o_k and mentorDist is pending", async () => {
    const geomOnlyCell = {
      cell_id: "r0c0",
      area_km2: 18000,
      rings: [[[4500, 2100], [4600, 2100], [4600, 2200], [4500, 2200], [4500, 2100]]],
    };
    const raceFetch = vi.fn((url: string) => {
      if (url.includes("/api/parametric/first-order")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            dataset: "P1",
            centrography_all: [],
            centrography: {
              n_points: 11531,
              mean_x_km: 4680,
              mean_y_km: 2300,
              median_x_km: 4650,
              median_y_km: 2305,
              weighted_mean_x_km: null,
              weighted_mean_y_km: null,
              std_distance_km: 195,
              sde_major_km: 225,
              sde_minor_km: 155,
              sde_angle_deg: 61,
              anisotropy: 0.31,
              hull_area_km2: 265000,
              mrr_area_km2: 270000,
              pattern: "P1",
            },
            temporal_shifts: [],
            weighted_shifts: [],
            quadrat_geometries: {
              square_50km: [geomOnlyCell],
              qstat_4x4: [geomOnlyCell],
              hex_50km: [geomOnlyCell],
            },
            quadrat_cell_values: {
              square_50km: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
              qstat_4x4: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
              hex_50km: [{ cell_id: "r0c0", o_k: 450, e_k: 400, intensity_km2: 0.025 }],
            },
            quadrats_summary: [],
            kde_summary: [],
            nearest_neighbor: { n_points: 11531 },
            maup: [],
          }),
        });
      }
      if (url.includes("/api/mentor/distance")) {
        // Keep mentorDist pending intentionally to reproduce race condition
        return new Promise(() => { });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", raceFetch);

    render(
      <Chapter2DistanceCsr
        basemap={null}
        activeDataset="P1"
        onSelectChapter={() => { }}
      />
    );
    expect(
      await screen.findByText(/Escala común de densidad en Cap\. 2 \(P1\)/i)
    ).toBeInTheDocument();
  });

  it("runDbscanWithTrace identifies synthetic clusters, border/core/noise roles, BFS frames, and hulls", () => {
    const pts = [
      // Cluster 0 around (10, 10)
      { x: 10, y: 10 },
      { x: 11, y: 10 },
      { x: 10, y: 11 },
      { x: 11, y: 11 },
      { x: 14.5, y: 10 }, // reachable border point (dist = 3.5 <= 5 to (11,10))
      // Cluster 1 around (100, 100)
      { x: 100, y: 100 },
      { x: 101, y: 100 },
      { x: 100, y: 101 },
      { x: 101, y: 101 },
      // Two isolated noise points
      { x: 50, y: 50 },
      { x: 200, y: 200 },
    ];
    const res = runDbscanWithTrace(pts, 5, 4, 40);
    expect(res.nClusters).toBe(2);
    expect(res.nNoise).toBe(2);
    expect(res.nCore + res.nBorder + res.nNoise).toBe(pts.length);
    expect(res.frames.length).toBeGreaterThan(0);
    expect(res.hulls.length).toBe(2);
    expect(res.roles[9]).toBe("noise");
    expect(res.roles[10]).toBe("noise");
  });

  it("renders enriched Metodología subtab with plain-language guides and interactive labs", () => {
    function ShellWithLab() {
      const [subtab, setSubtab] = useState<MrdcSubtabId>("metodologia");
      return (
        <ChapterShell
          copy={CHAPTERS_COPY.cap1}
          activeSubtab={subtab}
          onSelectSubtab={setSubtab}
          onSelectChapter={() => {}}
          methodologyExtra={
            <div>
              <Cap1CentrographyLab />
              <Cap4DbscanTheoryLab />
            </div>
          }
          resultsSummary={<div>Resumen</div>}
          resultsContent={<div>Resultados</div>}
          discussionDynamic={["Discusión"]}
          conclusionDynamic={["Conclusión"]}
        />
      );
    }

    render(<ShellWithLab />);
    expect(screen.getByText(/¿Qué pregunta responde\?/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Guía rápida para interpretar los números y gráficos/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText(/En palabras sencillas:/i).length).toBeGreaterThan(0);
    expect(document.querySelectorAll('input[type="range"]').length).toBeGreaterThanOrEqual(2);
  });

  it("renders Cap. 4 animated DBSCAN controls, presets, and all 24 sensitivity rows with Interpretación detallada", async () => {

    const stability24 = Array.from({ length: 24 }, (_, idx) => {
      const epsList = [5, 10, 15, 20, 30, 50];
      const mptsList = [5, 10, 15, 25];
      const eps_km = epsList[Math.floor(idx / 4)];
      const min_samples = mptsList[idx % 4];
      return {
        eps_km,
        min_samples,
        n_clusters: eps_km <= 10 ? 22 : eps_km === 15 ? 7 : 2,
        noise_pct: eps_km <= 10 ? 35 : eps_km === 15 ? 8.2 : 1.1,
        largest_cluster_frac: eps_km >= 20 ? 0.97 : 0.42,
        silhouette: eps_km === 15 ? 0.34 : -0.1,
        ari_vs_baseline: eps_km === 20 && min_samples === 15 ? 1 : 0.45,
        regime_warning:
          eps_km >= 20 ? "Percolación / macrocomponente" : "Multinúcleo equilibrado",
        is_primary: eps_km === 20 && min_samples === 15,
      };
    });

    const clusterPts: Array<[number, number, number, number]> = [
      ...Array.from({ length: 18 }, (_, i): [number, number, number, number] => [
        4600 + (i % 5) * 1.5,
        2300 + Math.floor(i / 5) * 1.5,
        0,
        15 + (i % 6),
      ]),
      [4850, 2550, -1, 5],
      [4900, 2600, -1, 4],
    ];

    const cap4Fetch = vi.fn((url: string) => {
      if (url.includes("/api/parametric/clustering")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            dataset: "P1",
            n_total: 11531,
            n_evaluated: 7,
            points: clusterPts,
            kdist: [
              { k: 10, rank: 1, distance_km: 4.5, is_elbow: false, elbow_eps_km: 12.1 },
              { k: 10, rank: 2, distance_km: 12.1, is_elbow: true, elbow_eps_km: 12.1 },
              { k: 10, rank: 3, distance_km: 24.0, is_elbow: false, elbow_eps_km: 12.1 },
            ],
            stability_grid: stability24,
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", cap4Fetch);

    render(
      <Chapter4MarkedRegionalization
        basemap={null}
        activeDataset="P1"
        onSelectChapter={() => {}}
      />
    );

    expect(
      await screen.findByText(/Animar expansión/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Clústeres activos:/i)).toBeInTheDocument();
    expect(
      screen.getByLabelText(/Controles de animación DBSCAN/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/^Paso$/i).closest("button")).not.toBeNull();
    expect(screen.getByText(/^Reiniciar$/i).closest("button")).not.toBeNull();
    expect(screen.getByText(/Resultado final/i).closest("button")).not.toBeNull();
    expect(screen.getByText(/Radio ε: 12 km/i)).toBeInTheDocument();
    expect(screen.getByText(/Mínimo minPts: 15/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Interpretación detallada/i).closest("th")
    ).not.toBeNull();
    expect(document.querySelectorAll("td.interp-cell").length).toBe(24);
  });

  it("renders Cap. 5 dual K-Means PCA and Silhouette knife-edge charts alongside existing K-Means views", async () => {
    const cap5Fetch = vi.fn((url: string) => {
      if (url.includes("/api/mentor/regionalization")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            patterns: {
              P1: {
                cophenetic: [
                  { method: "Ward", cophenetic_r: 0.78 },
                  { method: "Simple", cophenetic_r: 0.62 },
                ],
                dendrogram: {
                  n_subsample: 100,
                  p_leaves: 4,
                  cut_height_k4: 12.5,
                  icoord: [[5, 5, 15, 15]],
                  dcoord: [[0, 12.5, 12.5, 0]],
                },
                ward_silhouette: [
                  { k: 2, silhouette: 0.31 },
                  { k: 4, silhouette: 0.29 },
                ],
                ward_profiles_k4: [
                  { cluster_id: 0, n_points: 900, mean_x_km: 4650, mean_y_km: 2300, mean_max_pp: 12.1, median_area_tb: 4500, mean_duration_h: 9.1 },
                ],
                kmeans_sweep: [
                  { k: 2, inertia: 18000, silhouette: 0.34 },
                  { k: 5, inertia: 11200, silhouette: 0.30 },
                ],
                kmeans_profiles_k5: [
                  { cluster_id: 0, n_points: 700, mean_x_km: 4650, mean_y_km: 2300, mean_max_pp: 14.5, median_area_tb: 5100, mean_duration_h: 10.2 },
                ],
                pca_explained_variance: [0.36, 0.21],
                kmeans_distortion_curve: [
                  { k: 1, distortion: 2.4, inertia: 24500 },
                  { k: 4, distortion: 1.72, inertia: 12900 },
                  { k: 5, distortion: 1.61, inertia: 11200 },
                  { k: 9, distortion: 1.32, inertia: 7800 },
                ],
                kmeans_pca_points: [
                  [-1.2, 0.4, 0, 0, 0, 0],
                  [1.3, -0.5, 1, 1, 1, 1],
                ],
                kmeans_pca_by_k: {
                  "4": {
                    k: 4,
                    mean_silhouette: 0.31,
                    distortion: 1.72,
                    inertia: 12900,
                    centroids_pca: [{ cluster_id: 0, pc1: -1.1, pc2: 0.3, n_points: 900, mean_sil: 0.35, neg_frac: 0.05 }],
                    silhouette_profiles: [{ cluster_id: 0, n_points: 900, mean_sil: 0.35, values: [0.6, 0.45, 0.3, 0.1] }],
                  },
                  "5": {
                    k: 5,
                    mean_silhouette: 0.30,
                    distortion: 1.61,
                    inertia: 11200,
                    centroids_pca: [{ cluster_id: 0, pc1: -1.1, pc2: 0.3, n_points: 700, mean_sil: 0.33, neg_frac: 0.06 }],
                    silhouette_profiles: [{ cluster_id: 0, n_points: 700, mean_sil: 0.33, values: [0.58, 0.4, 0.25, 0.08] }],
                  },
                },
                regionalization: {
                  k_regions: 6,
                  knn_neighbors: 15,
                  unconstrained: {
                    silhouette_marks: 0.28,
                    silhouette_space: 0.12,
                    mean_spatial_rs_km: 165.4,
                    profiles: [{ cluster_id: 0, n_points: 600, spatial_rs_km: 150, mean_max_pp: 11.2, median_area_tb: 4000, mean_duration_h: 8.5 }],
                  },
                  spatially_constrained: {
                    silhouette_marks: 0.21,
                    silhouette_space: 0.42,
                    mean_spatial_rs_km: 58.2,
                    profiles: [{ cluster_id: 0, n_points: 580, spatial_rs_km: 55, mean_max_pp: 10.9, median_area_tb: 4100, mean_duration_h: 8.6 }],
                  },
                  knn_sensitivity: [
                    { k: 8, silhouette_marks: 0.19, silhouette_space: 0.45, mean_spatial_rs_km: 52.0 },
                    { k: 15, silhouette_marks: 0.21, silhouette_space: 0.42, mean_spatial_rs_km: 58.2 },
                    { k: 25, silhouette_marks: 0.22, silhouette_space: 0.39, mean_spatial_rs_km: 64.1 },
                  ],
                },
                points: [[4650, 2300, 0, 0, 0, 0, 0, 0]],
              },
            },
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", cap5Fetch);

    render(
      <Chapter5MarkedTemporal
        basemap={null}
        activeDataset="P1"
        onSelectChapter={() => {}}
      />
    );

    expect(
      await screen.findByText(/Gráfica dual 1 · Codo por Distorsión y Plano PCA K-Means/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Gráfica dual 2 · Perfiles Silhouette «cuchillo» y Centroides PCA/i)
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/Curva de codo \(inercia WCSS\) y Silhouette K-Means/i).length
    ).toBeGreaterThan(0);
  });

  it("renders Cap. 7 Logistic and Cap. 8 Poisson GLM controls, tables with Interpretación detallada, and Metodología labs", async () => {
    const mockCell = {
      cell_id: "c_1_1",
      area_km2: 400,
      x_km: 4650,
      y_km: 2300,
      dist_coast_km: 80,
      is_maritime: 0,
      rings: [[[4640, 2290], [4660, 2290], [4660, 2310], [4640, 2310], [4640, 2290]]],
    };
    const glmFetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        json: async () => ({
          crs: "EPSG:9377",
          units: "km",
          cell_size_km: 20,
          grid_cells: [mockCell],
          dataset: "P1",
          all_datasets_summary: [],
          data: {
            summary: {
              dataset: "P1",
              n_events: 11531,
              n_cells: 1,
              p90_threshold_mmh: 24.68,
              median_cell_count: 8,
              count_total_mean: 14.9,
              count_total_var: 135.9,
              count_total_vmr: 9.13,
              count_total_zero_n: 65,
              count_total_zero_pct: 8.4,
              count_p90_mean: 1.49,
              count_p90_var: 4.71,
              count_p90_vmr: 3.16,
              count_p90_zero_n: 315,
              count_p90_zero_pct: 40.6,
              covar_stats: {},
              worked_sample_cell: {
                cell_id: "c_1_1",
                area_km2: 400,
                x_km: 4650,
                y_km: 2300,
                dist_coast_km: 80,
                is_maritime: 0,
                y_all: 14,
                y_p90: 2,
                ols_log_obs: 2.71,
                ols_log_pred: 2.52,
                logit_prob_rec: 0.72,
                logit_prob_ext: 0.58,
                poisson_pred_all: 12.4,
                nb_pred_all: 12.1,
                zinb_pred_p90: 1.8,
                zinb_pi_p90: 0.14,
                z_covs: {},
              },
            },
            gaussian: { responses: {} },
            logistic: {
              targets: {
                alta_recurrencia: {
                  key: "alta_recurrencia",
                  label: "Alta recurrencia convectiva (conteo ≥ mediana)",
                  dep_var_desc: "Celda ≥ 8 eventos",
                  is_grid: true,
                  model_summary: {
                    n_obs: 775,
                    n_pos: 390,
                    prevalence: 0.503,
                    df_model: 7,
                    df_resid: 767,
                    log_likelihood: -393.4,
                    ll_null: -535.6,
                    llr_stat: 284.4,
                    llr_pvalue: 0.0,
                    aic: 802.8,
                    bic: 840.0,
                    pseudo_r2_mcfadden: 0.2656,
                    pseudo_r2_cox_snell: 0.307,
                    pseudo_r2_nagelkerke: 0.409,
                    auc_roc: 0.8147,
                    youden_threshold: 0.52,
                    youden_j: 0.48,
                    brier_score: 0.175,
                  },
                  specs: [
                    { spec: "Modelo nulo (solo intercepto)", aic: 1073.2, bic: 1077.9, log_likelihood: -535.6, pseudo_r2_mcfadden: 0, auc_roc: 0.5 },
                    { spec: "Modelo completo cuadrático + costa + mar + área", aic: 802.8, bic: 840.0, log_likelihood: -393.4, pseudo_r2_mcfadden: 0.2656, auc_roc: 0.8147 },
                  ],
                  coefficients: [
                    { term: "const", label: "Intercepto (β₀)", beta: 0.12, se: 0.09, z_stat: 1.33, p_value: 0.18, odds_ratio: 1.127, or_ci_lo: 0.94, or_ci_hi: 1.34 },
                    { term: "dist_c", label: "Distancia a la costa (std)", beta: -0.45, se: 0.11, z_stat: -4.09, p_value: 0.0001, odds_ratio: 0.638, or_ci_lo: 0.51, or_ci_hi: 0.79 },
                  ],
                  roc_curve: [
                    { fpr: 0, tpr: 0, threshold: 1 },
                    { fpr: 0.22, tpr: 0.70, threshold: 0.52 },
                    { fpr: 1, tpr: 1, threshold: 0 },
                  ],
                  calibration: [{ bin: 1, n_bin: 77, mean_pred_prob: 0.2, obs_rate: 0.21 }],
                  cv_5fold: {
                    mean_auc: 0.8032,
                    std_auc: 0.0052,
                    mean_acc: 0.735,
                    mean_f1: 0.741,
                    folds: [{ fold: 1, auc: 0.804, accuracy: 0.74, precision: 0.75, recall: 0.73, f1: 0.74 }],
                  },
                  eval_y_bin: [1],
                  eval_prob: [0.72],
                },
              },
            },
            poisson: {
              regimes: {
                total: {
                  key: "total",
                  label: "Conteo total de eventos en la celda",
                  primary_summary: {
                    n_obs: 775,
                    df_model: 6,
                    df_resid: 768,
                    log_likelihood: -4139.1,
                    ll_null: -6500.0,
                    deviance: 4200.5,
                    null_deviance: 8900.2,
                    pseudo_r2_deviance: 0.528,
                    aic: 8292.2,
                    bic: 8324.8,
                    pearson_chi2: 4945.9,
                    pearson_dispersion: 6.44,
                    deviance_dispersion: 5.47,
                    cameron_trivedi_t: 8.42,
                    cameron_trivedi_p: 0.0,
                    obs_zeros: 65,
                    pred_zeros: 24.5,
                    rmse: 8.2,
                    mae: 4.9,
                  },
                  specs: [
                    { spec: "Enlace identidad (sin transformar)", aic: 11200.0, deviance: 7500.0, pearson_disp: 11.2, pseudo_r2: 0.15, min_pred: -3.4, n_negative_preds: 42 },
                    { spec: "Enlace log completo (cuadrático + costa + mar) + offset", aic: 8292.2, deviance: 4200.5, pearson_disp: 6.44, pseudo_r2: 0.528, min_pred: 0.3, n_negative_preds: 0 },
                  ],
                  coefficients: [
                    { term: "const", label: "Intercepto (β₀)", beta: -3.2, se: 0.04, z_stat: -80.0, p_value: 0.0, irr: 0.041, irr_ci_lo: 0.038, irr_ci_hi: 0.044 },
                    { term: "dist_c", label: "Distancia a la costa (std)", beta: -0.31, se: 0.02, z_stat: -15.5, p_value: 0.0, irr: 0.733, irr_ci_lo: 0.70, irr_ci_hi: 0.76 },
                  ],
                  mean_var_bins: [
                    { bin: 1, n_cells: 78, mean_y: 2.5, var_y: 8.1, vmr: 3.24, pois_var: 2.5, nb_var: 5.5 },
                    { bin: 2, n_cells: 78, mean_y: 25.0, var_y: 195.0, vmr: 7.8, pois_var: 25.0, nb_var: 325.0 },
                  ],
                  link_curve_1d: [
                    { x_km: 4550, obs_rate_1000: 28, identity_rate_1000: -4, log_linear_rate_1000: 20, log_quad_rate_1000: 26 },
                    { x_km: 4750, obs_rate_1000: 52, identity_rate_1000: 35, log_linear_rate_1000: 42, log_quad_rate_1000: 50 },
                  ],
                  obs_vs_pred: [[14, 12.4]],
                  cell_maps: { obs: [14], pred: [12.4], diff: [1.6], pearson_resid: [0.45] },
                },
              },
            },
            negbin: { regimes: {} },
            zero_inflated: { regimes: {} },
          },
        }),
      })
    );
    vi.stubGlobal("fetch", glmFetch);

    const { unmount } = render(
      <Chapter7LogisticGlm basemap={null} activeDataset="P1" onSelectChapter={() => {}} />
    );
    expect(
      await screen.findByText(/Matriz de confusión 2×2 en vivo/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Curva ROC y punto operativo/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Interpretación detallada/i).length).toBeGreaterThan(0);
    unmount();

    render(
      <Chapter8PoissonGlm basemap={null} activeDataset="P1" onSelectChapter={() => {}} />
    );
    expect(
      (await screen.findAllByText(/Razones de Tasas de Incidencia IRR = exp\(β\)/i)).length
    ).toBeGreaterThan(0);
    expect(
      screen.getAllByText(/Diagnóstico Media vs\. Varianza por estrato/i).length
    ).toBeGreaterThan(0);
  });

  it("groups Tema 1 (1.1 + 1.2), Tema 2 Datos Areales (Cap. 11 -> 2.0 -> Cap. 12-18), and Tema 3 (Cap. 19-21) and renders Tema 2 chapters with Interpretación detallada", async () => {
    expect(CHAPTER_NAV_ITEMS.length).toBe(30);

    render(<App />);
    expect(screen.getByText(/Tema 1 · 1\.1 Patrones de Puntos \(Cap\. 1–5\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Tema 1 · 1\.2 Modelos GLM \(Cap\. 6–10\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Tema 2 · Datos Areales · Geovisualización \(Cap\. 11\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Tema 2 · 2\.0 Modelos GLM Areales \(geometry\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Tema 2 · Estructura y Modelos Espaciales \(Cap\. 12–18\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Tema 3 · Superficies, Kriging y GP \(Cap\. 19–23\)/i)).toBeInTheDocument();

    const labRender = render(
      <div>
        <Cap11ChoroplethLab />
        <Cap18CarPrecisionLab />
      </div>
    );
    expect(screen.getByText(/Simulador interactivo 11/i)).toBeInTheDocument();
    expect(screen.getByText(/Simulador interactivo 18/i)).toBeInTheDocument();
    labRender.unmount();

    const sampleCell = {
      cell_id: "c_1_1",
      area_km2: 400,
      x_km: 4650,
      y_km: 2300,
      dist_coast_km: 80,
      is_maritime: 0,
      dept_id: "DEP_01",
      department: "Antioquia",
      macroregion: "Andes Occidentales",
      rings: [[[4640, 2290], [4660, 2290], [4660, 2310], [4640, 2310], [4640, 2290]]],
    };
    const sampleDept = {
      dept_id: "DEP_01",
      department: "Antioquia",
      country: "Colombia",
      macroregion: "Andes Occidentales",
      area_km2: 62960.9,
      x_km: 4720,
      y_km: 2290,
      rings: [[[4600, 2200], [4800, 2200], [4800, 2400], [4600, 2400], [4600, 2200]]],
    };

    const arealFetch = vi.fn().mockImplementation(async (url: string) => {
      if (url.includes("/api/areal/exploratory")) {
        const schemeObj = {
          key: "FisherJenks",
          label: "Fisher–Jenks óptimo",
          k_classes: 5,
          bins: [10, 25, 50, 100, 200],
          counts: [2, 2, 2, 1, 1],
          class_idx: [1],
          adcm: 12.4,
          gadf: 0.88,
        };
        return {
          ok: true,
          json: async () => ({
            crs: "EPSG:9377",
            units: "km",
            cell_size_km: 20,
            grid_cells: [sampleCell],
            dept_polygons: [sampleDept],
            weights_edges: { grid: { queen: [] }, departments: { queen: [] } },
            dept_w_matrices: { queen: [[0]] },
            all_datasets_summary: [],
            dataset: "P1",
            data: {
              meta: { n_masks: 11531, n_cells: 775, n_depts: 24, n_active_cells: 710, p90_thr: 20 },
              choropleth: {
                supports: {
                  grid: {
                    variables: {
                      mask_cov_equiv: {
                        label: "Cobertura areal equivalente de máscaras (intensiva)",
                        unit: "cob. eq.",
                        values: [45.0],
                        min: 0,
                        median: 20,
                        mean: 35,
                        std: 25,
                        max: 200,
                        histogram: [{ x0: 0, x1: 50, count: 5 }],
                        schemes: {
                          FisherJenks: schemeObj,
                          NaturalBreaks: { ...schemeObj, key: "NaturalBreaks", label: "Rupturas naturales (Jenks)" },
                          Quantiles: { ...schemeObj, key: "Quantiles", label: "Cuantiles" },
                          EqualInterval: { ...schemeObj, key: "EqualInterval", label: "Intervalos iguales" },
                          StdMean: { ...schemeObj, key: "StdMean", label: "Media–Desviación estándar" },
                          JenksCaspall: { ...schemeObj, key: "JenksCaspall", label: "Jenks–Caspall" },
                          BoxPlot: { ...schemeObj, key: "BoxPlot", label: "Diagrama de caja (Box-Plot)" },
                          HeadTailBreaks: { ...schemeObj, key: "HeadTailBreaks", label: "Head–Tail Breaks (cola pesada)" },
                          MaximumBreaks: { ...schemeObj, key: "MaximumBreaks", label: "Máximas rupturas (Max Breaks)" },
                        },
                      },
                    },
                  },
                  departments: {
                    variables: {
                      mask_cov_equiv: {
                        label: "Cobertura areal equivalente de máscaras (intensiva)",
                        unit: "cob. eq.",
                        values: [45.0],
                        min: 0,
                        median: 20,
                        mean: 35,
                        std: 25,
                        max: 200,
                        histogram: [{ x0: 0, x1: 50, count: 5 }],
                        schemes: { FisherJenks: schemeObj },
                      },
                    },
                  },
                },
                mask_stats: {
                  geometry_source: "data/interim/mcs_qc.parquet",
                  n_masks: 11531,
                  mask_definition: "Máscaras P1",
                  subpixel_resolution_km: 5,
                  min_area_km2: 1940,
                  q25_area_km2: 7990,
                  median_area_km2: 18127,
                  q75_area_km2: 42140,
                  max_area_km2: 273667,
                  avg_cells_per_mask: 24.7,
                  avg_depts_per_mask: 2.8,
                  moran_mask_cov: 0.933,
                  dept_ranking: [
                    {
                      dept_id: "DEP_01",
                      department: "Antioquia",
                      macroregion: "Andes Occidentales",
                      area_km2: 62960.9,
                      mask_hits: 4200,
                      mask_area_km2: 17748000,
                      mask_cov_equiv: 281.9,
                      mask_cov_pct: 2.45,
                      mean_max_pp: 22.5,
                      rank_mask: 9,
                    },
                  ],
                },
                sample_masks: [
                  {
                    id: "mask_1",
                    track_id: "04eeaf73-b24f",
                    tier: "median",
                    area_km2: 18127,
                    max_pp: 22.5,
                    duration_h: 8,
                    rings: [[[4640, 2280], [4680, 2280], [4680, 2320], [4640, 2320], [4640, 2280]]],
                  },
                ],
              },
              weights_gisa: { supports: { grid: { schemes: {} }, departments: { schemes: {} } }, correlogram: [] },
              lisa: { supports: { grid: { by_weight: {} }, departments: { by_weight: {} } }, distance_sensitivity: [], dept_lisa_summary: [] },
            },
          }),
        };
      }
      return {
        ok: true,
        json: async () => ({
          crs: "EPSG:9377",
          units: "km",
          cell_size_km: 20,
          grid_cells: [sampleCell],
          matrix_structure: {
            n_units: 1,
            labels: ["Antioquia"],
            sar_pct_nonzero: 100.0,
            car_pct_nonzero: 18.5,
            sigma_sar_corr: [[1.0]],
            q_car_precision: [[1.0]],
          },
          anchors: [{ key: "choco", label: "Pacífico–Chocó", idx: 0, cell_id: "c_1_1", x_km: 4650, y_km: 2300 }],
          all_datasets_summary: [],
          dataset: "P1",
          data: {
            responses: {
              log_cov: {
                key: "log_cov",
                label: "Cobertura logarítmica de máscaras",
                cap17_sar: {
                  best_aic_model: "SDM",
                  tournament: [
                    { key: "OLS", label: "OLS", spillover_type: "Ninguno", rho: 0, lambda: 0, logll: -500, aic: 1015, bic: 1040, r2: 0.45, rmse: 0.6, moran_resid_i: 0.35, moran_resid_p: 0.001 },
                    { key: "SAR", label: "SAR / SLM", spillover_type: "Global", rho: 0.62, lambda: 0, logll: -430, aic: 878, bic: 905, r2: 0.72, rmse: 0.42, moran_resid_i: 0.01, moran_resid_p: 0.35 },
                    { key: "SDM", label: "SDM (Durbin)", spillover_type: "Global + local", rho: 0.64, lambda: 0, logll: -420, aic: 868, bic: 910, r2: 0.75, rmse: 0.40, moran_resid_i: -0.01, moran_resid_p: 0.41 },
                  ],
                  models: {
                    SAR: {
                      key: "SAR",
                      label: "SAR / SLM",
                      spillover_type: "Global",
                      rho: 0.62,
                      lambda: 0,
                      logll: -430,
                      aic: 878,
                      bic: 905,
                      r2: 0.72,
                      rmse: 0.42,
                      moran_resid_i: 0.01,
                      moran_resid_p: 0.35,
                      coefficients: [{ name: "dist_coast_std", label: "Distancia costa", beta: -0.22, se: 0.04, z_or_t: -5.5, p_val: 0.0001 }],
                      impacts: [{ name: "dist_coast_std", label: "Distancia costa", direct: -0.24, direct_se: 0.04, indirect: -0.34, indirect_se: 0.08, total: -0.58, total_se: 0.11, feedback: -0.02 }],
                      pred: [2.5],
                      resid: [0.1],
                    },
                    SDM: {
                      key: "SDM",
                      label: "SDM (Durbin)",
                      spillover_type: "Global + local",
                      rho: 0.64,
                      lambda: 0,
                      logll: -420,
                      aic: 868,
                      bic: 910,
                      r2: 0.75,
                      rmse: 0.40,
                      moran_resid_i: -0.01,
                      moran_resid_p: 0.41,
                      coefficients: [{ name: "dist_coast_std", label: "Distancia costa", beta: -0.22, se: 0.04, z_or_t: -5.5, p_val: 0.0001 }],
                      impacts: [{ name: "dist_coast_std", label: "Distancia costa", direct: -0.24, direct_se: 0.04, indirect: -0.34, indirect_se: 0.08, total: -0.58, total_se: 0.11, feedback: -0.02 }],
                      pred: [2.5],
                      resid: [0.1],
                    },
                  },
                  shock_maps: { choco: { key: "choco", label: "Pacífico–Chocó", cell_id: "c_1_1", x_km: 4650, y_km: 2300, sar_global: [1.0], slx_local: [1.0], sem_isolated: [1.0] } },
                },
                cap18_car: {
                  best_aic_model: "BYM",
                  rho_car: 0.91,
                  leroux_lambda: 0.88,
                  leroux_profile: [{ lambda: 0.02, logll: -520 }, { lambda: 0.9, logll: -435 }],
                  bym_var_structured: 0.35,
                  bym_var_unstructured: 0.09,
                  bym_struct_share_pct: 79.5,
                  tournament: [
                    { key: "IID", label: "Gaussiano IID", param_desc: "Q = I", logll: -510, aic: 1036, bic: 1070, r2_fit: 0.45, rmse_fit: 0.6, moran_resid_i: 0.35, moran_resid_p: 0.001 },
                    { key: "BYM", label: "BYM (ICAR + IID)", param_desc: "φ_struct = 79.5 %", logll: -430, aic: 880, bic: 925, r2_fit: 0.82, rmse_fit: 0.31, moran_resid_i: -0.02, moran_resid_p: 0.45 },
                  ],
                  models: {
                    BYM: {
                      key: "BYM",
                      label: "BYM (ICAR + IID)",
                      spatial_param: 0.795,
                      param_desc: "φ_struct = 79.5 %",
                      logll: -430,
                      aic: 880,
                      bic: 925,
                      r2_fit: 0.82,
                      rmse_fit: 0.31,
                      moran_resid_i: -0.02,
                      moran_resid_p: 0.45,
                      coefficients: [{ name: "dist_coast_std", label: "Distancia costa", beta: -0.18, se: 0.05, z_stat: -3.6, p_val: 0.0003 }],
                      pred: [2.4],
                      latent_u: [0.3],
                      resid_unstruct: [-0.05],
                    },
                  },
                },
              },
            },
          },
        }),
      };
    });
    vi.stubGlobal("fetch", arealFetch);

    const c11 = render(<Chapter11ArealChoropleth basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Fisher–Jenks óptimo/i)).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Interpretación detallada/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Caracterización poligonal completa por máscaras reales/i)).toBeInTheDocument();
    c11.unmount();

    const c17 = render(<Chapter17SarModels basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Impactos LeSage & Pace/i)).length).toBeGreaterThan(0);
    c17.unmount();

    render(<Chapter18CarModels basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Síntesis conceptual y empírica: SAR vs\. SDM vs\. CAR\/BYM/i)).length).toBeGreaterThan(0);
  });

  it("renders Block 2.0 Areal GLM (2.0.1-2.0.5) via /api/areal/glm with zero point leaks", async () => {
    const mockCell = {
      cell_id: "c_1_1",
      area_km2: 400,
      x_km: 4650,
      y_km: 2300,
      dist_coast_km: 80,
      is_maritime: 0,
      rings: [[[4640, 2290], [4660, 2290], [4660, 2310], [4640, 2310], [4640, 2290]]],
    };
    const arealGlmFetch = vi.fn((_url?: RequestInfo | URL) =>
      Promise.resolve({
        ok: true,
        json: async () => ({
          crs: "EPSG:9377",
          units: "km",
          cell_size_km: 20,
          grid_cells: [mockCell],
          dataset: "P1",
          all_datasets_summary: [],
          data: {
            summary: {
              dataset: "P1",
              n_events: 11531,
              n_cells: 775,
              p90_threshold_mmh: 24.68,
              median_cell_count: 257,
              count_total_mean: 368.1,
              count_total_var: 26900.0,
              count_total_vmr: 73.1,
              count_total_zero_n: 0,
              count_total_zero_pct: 0.0,
              count_p90_mean: 19.5,
              count_p90_var: 912.0,
              count_p90_vmr: 46.8,
              count_p90_zero_n: 398,
              count_p90_zero_pct: 51.4,
              covar_stats: {},
              worked_sample_cell: {
                cell_id: "c_1_1",
                area_km2: 400,
                x_km: 4650,
                y_km: 2300,
                dist_coast_km: 80,
                is_maritime: 0,
                y_all: 349,
                y_p90: 12,
                ols_log_obs: 5.55,
                ols_log_pred: 5.42,
                logit_prob_rec: 0.78,
                logit_prob_ext: 0.61,
                poisson_pred_all: 332.0,
                nb_pred_all: 335.5,
                zinb_pred_p90: 10.4,
                zinb_pi_p90: 0.22,
                z_covs: {},
              },
            },
            gaussian: {
              responses: {
                log_count: {
                  label: "Logaritmo de cobertura areal ln(C_i + 1)",
                  n_obs: 775,
                  specs: [
                    { spec: "Modelo nulo (solo intercepto)", r2: 0, adj_r2: 0, aic: 1400, bic: 1405, rmse: 0.65, mae: 0.5, f_stat: 0, f_pvalue: 1 },
                    { spec: "Modelo completo cuadrático + costa + mar + área", r2: 0.499, adj_r2: 0.494, aic: 880, bic: 915, rmse: 0.46, mae: 0.35, f_stat: 109, f_pvalue: 0 },
                  ],
                  coefficients: [
                    { term: "const", label: "Intercepto (β₀)", beta: 5.42, se: 0.02, t_stat: 270, p_value: 0, ci_lo: 5.38, ci_hi: 5.46, vif: null },
                    { term: "area_km2", label: "Área efectiva de celda (|C ∩ W|, std)", beta: 0.14, se: 0.02, t_stat: 7, p_value: 0, ci_lo: 0.1, ci_hi: 0.18, vif: 1.2 },
                  ],
                  diagnostics: {
                    r2: 0.499,
                    adj_r2: 0.494,
                    aic: 880,
                    bic: 915,
                    rmse: 0.46,
                    mae: 0.35,
                    shapiro_w: 0.97,
                    shapiro_p: 0.001,
                    jb_stat: 15,
                    jb_p: 0.001,
                    qq_points: [[-2, -2], [0, 0], [2, 2]],
                    obs_vs_pred: [[5.55, 5.42]],
                    resid_vs_covs: { area_km2: { label: "Área efectiva de celda (km²)", points: [[400, 0.13]] } },
                  },
                  cell_indices: [0],
                  cell_maps: { obs: [5.55], pred: [5.42], resid: [0.13] },
                },
              },
            },
            logistic: {
              targets: {
                alta_recurrencia: {
                  key: "alta_recurrencia",
                  label: "Alta cobertura areal de máscaras (C_i ≥ mediana)",
                  dep_var_desc: "Celdas ≥ mediana geometry",
                  is_grid: true,
                  model_summary: {
                    n_obs: 775, n_pos: 388, prevalence: 0.501, df_model: 7, df_resid: 767,
                    log_likelihood: -350, ll_null: -535, llr_stat: 370, llr_pvalue: 0,
                    aic: 716, bic: 753, pseudo_r2_mcfadden: 0.34, pseudo_r2_cox_snell: 0.38,
                    pseudo_r2_nagelkerke: 0.50, auc_roc: 0.842, youden_threshold: 0.51, youden_j: 0.54, brier_score: 0.15,
                  },
                  specs: [
                    { spec: "Modelo nulo (solo intercepto)", aic: 1072, bic: 1077, log_likelihood: -535, pseudo_r2_mcfadden: 0, auc_roc: 0.5 },
                    { spec: "Modelo completo cuadrático + costa + mar + área", aic: 716, bic: 753, log_likelihood: -350, pseudo_r2_mcfadden: 0.34, auc_roc: 0.842 },
                  ],
                  coefficients: [
                    { term: "const", label: "Intercepto (β₀)", beta: 0.1, se: 0.08, z_stat: 1.25, p_value: 0.21, odds_ratio: 1.105, or_ci_lo: 0.94, or_ci_hi: 1.29 },
                  ],
                  roc_curve: [{ fpr: 0, tpr: 0, threshold: 1 }, { fpr: 0.2, tpr: 0.74, threshold: 0.51 }, { fpr: 1, tpr: 1, threshold: 0 }],
                  calibration: [{ bin: 1, n_bin: 77, mean_pred_prob: 0.2, obs_rate: 0.21 }],
                  cv_5fold: { mean_auc: 0.835, std_auc: 0.01, mean_acc: 0.76, mean_f1: 0.76, folds: [{ fold: 1, auc: 0.835, accuracy: 0.76, precision: 0.77, recall: 0.75, f1: 0.76 }] },
                  eval_y_bin: [1],
                  eval_prob: [0.78],
                },
              },
            },
            poisson: {
              regimes: {
                total: {
                  key: "total",
                  label: "Intersecciones totales de máscaras poligonales (mask_hits)",
                  primary_summary: {
                    n_obs: 775, df_model: 6, df_resid: 768, log_likelihood: -22000, ll_null: -38000,
                    deviance: 31000, null_deviance: 62000, pseudo_r2_deviance: 0.5, aic: 44014, bic: 44046,
                    pearson_chi2: 32125, pearson_dispersion: 41.83, deviance_dispersion: 40.3,
                    cameron_trivedi_t: 14.5, cameron_trivedi_p: 0, obs_zeros: 0, pred_zeros: 0, rmse: 95, mae: 65,
                  },
                  specs: [
                    { spec: "Enlace identidad (sin transformar)", aic: 55000, deviance: 48000, pearson_disp: 62, pseudo_r2: 0.2, min_pred: 12.0, n_negative_preds: 0 },
                    { spec: "Enlace log completo (cuadrático + costa + mar) + offset", aic: 44014, deviance: 31000, pearson_disp: 41.83, pseudo_r2: 0.5, min_pred: 45, n_negative_preds: 0 },
                  ],
                  coefficients: [{ term: "const", label: "Intercepto (β₀)", beta: -0.2, se: 0.02, z_stat: -10, p_value: 0, irr: 0.819, irr_ci_lo: 0.79, irr_ci_hi: 0.85 }],
                  mean_var_bins: [{ bin: 1, n_cells: 78, mean_y: 120, var_y: 4500, vmr: 37.5, pois_var: 120, nb_var: 1960 }],
                  link_curve_1d: [{ x_km: 4650, obs_rate_1000: 900, identity_rate_1000: 850, log_linear_rate_1000: 870, log_quad_rate_1000: 895 }],
                  obs_vs_pred: [[349, 332]],
                  cell_maps: { obs: [349], pred: [332], diff: [17], pearson_resid: [0.93] },
                },
              },
            },
            negbin: {
              regimes: {
                total: {
                  key: "total",
                  label: "Intersecciones totales de máscaras poligonales (mask_hits)",
                  summary: {
                    alpha: 0.128, alpha_se: 0.008, theta: 7.81, log_likelihood: -4800, aic: 9616, bic: 9653,
                    pseudo_r2: 0.18, delta_aic_vs_poisson: -34398, lr_stat_vs_poisson: 34400, lr_pvalue: 0,
                    obs_zeros: 0, pred_zeros: 0, rmse: 92, mae: 62, mean_se_inflation_vs_poisson: 6.4,
                  },
                  poisson_vs_nb_table: [
                    { model: "Poisson (enlace log + offset)", aic: 44014, bic: 44046, log_likelihood: -22000, dispersion_param: "φ_Pearson = 41.83", obs_zeros: 0, pred_zeros: 0, rmse: 95, mae: 65 },
                    { model: "Binomial Negativa NB2 (log + offset)", aic: 9616, bic: 9653, log_likelihood: -4800, dispersion_param: "α = 0.1280", obs_zeros: 0, pred_zeros: 0, rmse: 92, mae: 62 },
                  ],
                  coefficients: [{ term: "const", label: "Intercepto (β₀)", beta: -0.18, se: 0.09, z_stat: -2, p_value: 0.04, irr: 0.835, irr_ci_lo: 0.7, irr_ci_hi: 0.99, poisson_se: 0.02, se_ratio_nb_vs_pois: 4.5 }],
                  mean_var_bins: [{ bin: 1, n_cells: 78, mean_y: 120, var_y: 4500, vmr: 37.5, pois_var: 120, nb_var: 1960 }],
                  obs_vs_pred: [[349, 335]],
                  cell_maps: { obs: [349], pred: [335], diff: [14] },
                },
              },
            },
            zero_inflated: {
              regimes: {
                extremos_p90: {
                  key: "extremos_p90",
                  label: "Excedencia extrema P90 sobre mediana (~50 % ceros)",
                  summary: {
                    obs_zeros: 398, obs_zero_pct: 51.4, mean_struct_zero_prob_zip: 0.42, mean_struct_zero_prob_zinb: 0.35,
                    best_model_name: "ZINB (Binomial Negativa cero-inflada)", best_aic: 4200, zinb_alpha: 0.9, zinb_theta: 1.11,
                    vuong_zip_vs_pois: 5.1, vuong_zinb_vs_nb: 4.2,
                  },
                  tournament: [
                    { model: "Poisson", aic: 6200, bic: 6230, log_likelihood: -3093, obs_zeros: 398, pred_zeros: 120, zero_error: -278, rmse: 15, mae: 9, vuong_z: 0, converged: true },
                    { model: "ZINB (Binomial Negativa cero-inflada)", aic: 4200, bic: 4255, log_likelihood: -2087, obs_zeros: 398, pred_zeros: 395, zero_error: -3, rmse: 12, mae: 7, vuong_z: 4.2, converged: true },
                  ],
                  count_freq_bars: [{ k_label: "0", obs: 398, poisson: 120, negbin: 320, zip: 390, zinb: 395 }],
                  zip_infl_coefs: [], zip_count_coefs: [],
                  zinb_infl_coefs: [{ term: "const", label: "Intercepto (β₀)", component: "Inflación", beta: -0.5, se: 0.1, z_stat: -5, p_value: 0, exp_beta: 0.606, ci_lo: 0.49, ci_hi: 0.74 }],
                  zinb_count_coefs: [{ term: "const", label: "Intercepto (β₀)", component: "Conteo", beta: 1.1, se: 0.12, z_stat: 9.1, p_value: 0, exp_beta: 3.004, ci_lo: 2.37, ci_hi: 3.8 }],
                  cell_maps: { obs: [12], pred_zip: [9.5], pred_zinb: [10.4], diff_zinb: [1.6], prob_struct_zero_zinb: [0.22], prob_struct_zero_zip: [0.25] },
                },
              },
            },
          },
        }),
      })
    );
    vi.stubGlobal("fetch", arealGlmFetch);

    const leakRe = /\b(puntos?|puntual(es)?|centroides?|ev\/celda|geary|getis|cartogram|mask_audit)\b/i;

    for (const [labelRe, el] of [
      [/Regresión lineal Gaussiana areal/i, <Chapter6GaussianGlm key="g" basemap={null} activeDataset="P1" onSelectChapter={() => {}} domain="areal" />],
      [/Curva ROC y umbral operativo/i, <Chapter7LogisticGlm key="l" basemap={null} activeDataset="P1" onSelectChapter={() => {}} domain="areal" />],
      [/Regresión GLM de Poisson areal/i, <Chapter8PoissonGlm key="p" basemap={null} activeDataset="P1" onSelectChapter={() => {}} domain="areal" />],
      [/Regresión Binomial Negativa areal/i, <Chapter9NegBinGlm key="n" basemap={null} activeDataset="P1" onSelectChapter={() => {}} domain="areal" />],
      [/Modelos de ceros inflados areales/i, <Chapter10ZeroInflatedGlm key="z" basemap={null} activeDataset="P1" onSelectChapter={() => {}} domain="areal" />],
    ] as const) {
      const view = render(el);
      expect((await screen.findAllByText(labelRe)).length).toBeGreaterThan(0);
      expect(screen.getAllByText(/Interpretación detallada/i).length).toBeGreaterThan(0);
      expect(view.container.textContent ?? "").not.toMatch(leakRe);
      view.unmount();
    }

    expect(
      arealGlmFetch.mock.calls.some((c) => String(c[0]).includes("/api/areal/glm?dataset=P1"))
    ).toBe(true);
  });

  it("renders Tema 3 Chapters 19, 20, and 21 with A2.2 surfaces, variography, Kriging CV tournament, labs, and Interpretación columns", async () => {
    const mkGrid = (layerId: string, label: string, units = "mm/h") => ({
      layer_id: layerId,
      label,
      units,
      crs: "EPSG:9377",
      nx: 2,
      ny: 2,
      row_order: "top_to_bottom" as const,
      bounds_km: [4478, 1985, 4978, 2610] as [number, number, number, number],
      min_val: 5,
      max_val: 35,
      mean_val: 18,
      values: [10, 15, 22, 30],
    });
    const mkModelFit = (model: string, label: string, sse: number, rangeKm = 185.0) => ({
      model,
      label,
      nugget: 12.4,
      partial_sill: 36.2,
      total_sill: 48.6,
      range_km: rangeKm,
      nugget_ratio: 0.255,
      weighted_sse: sse,
      r2_vario: 0.912,
      curve_semivariance: [18.0, 32.0, 42.0, 47.0],
    });
    const cvRows = [
      { method: "NN", me: 0.05, mae: 6.1, rmse: 9.21, r2_cv: -0.7, pearson_r: 0.22, spearman_rho: 0.24, msdr: null, ci95_coverage: null },
      { method: "Delaunay", me: -0.04, mae: 5.3, rmse: 7.9, r2_cv: -0.25, pearson_r: 0.28, spearman_rho: 0.29, msdr: null, ci95_coverage: null },
      { method: "IDW", me: -0.08, mae: 4.4, rmse: 6.51, r2_cv: 0.148, pearson_r: 0.39, spearman_rho: 0.41, msdr: null, ci95_coverage: null },
      { method: "SK", me: -0.02, mae: 4.41, rmse: 6.52, r2_cv: 0.147, pearson_r: 0.39, spearman_rho: 0.41, msdr: 1.05, ci95_coverage: 95.1 },
      { method: "OK", me: -0.01, mae: 4.35, rmse: 6.48, r2_cv: 0.155, pearson_r: 0.4, spearman_rho: 0.42, msdr: 1.04, ci95_coverage: 95.4 },
      { method: "UK_linear", me: 0.01, mae: 4.38, rmse: 6.5, r2_cv: 0.15, pearson_r: 0.395, spearman_rho: 0.415, msdr: 1.03, ci95_coverage: 95.2 },
      { method: "UK_quad", me: 0.02, mae: 4.44, rmse: 6.58, r2_cv: 0.132, pearson_r: 0.38, spearman_rho: 0.4, msdr: 1.02, ci95_coverage: 94.9 },
      { method: "UK_phys", me: -0.01, mae: 4.37, rmse: 6.49, r2_cv: 0.152, pearson_r: 0.398, spearman_rho: 0.418, msdr: 1.03, ci95_coverage: 95.3 },
    ];
    const summaryItem = {
      dataset: "P1",
      n_pixels: 2318,
      coverage_pct: 92.0,
      exploded_steps: 11800,
      tied_steps: 522,
      zero_steps: 12,
      median_active_years: 4.0,
      mean_mmh: 11.4,
      median_mmh: 10.2,
      sd_mmh: 7.0,
      max_mmh: 58.4,
      best_vario_model: "spherical",
      best_ok_cv_model: "spherical",
      nugget: 12.4,
      sill: 48.6,
      range_km: 185.0,
      nugget_ratio: 0.255,
      anisotropy_ratio: 1.32,
      idw_best_p: 2.0,
      idw_best_k: 16,
      rmse_idw: 6.51,
      rmse_ok: 6.48,
      r2_ok: 0.155,
      msdr_ok: 1.04,
      best_loocv_method: "OK",
      best_loocv_rmse: 6.48,
      best_block5_method: "OK",
      best_block5_rmse: 6.72,
    };

    const surfaceFetch = vi.fn((url: string) => {
      if (url.includes("/api/surface/kriging")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            crs: "EPSG:9377",
            units: "km",
            target_unit: "mm/h",
            grid_meta: { nx: 2, ny: 2, dx_km: 10, dy_km: 10, n_grid_in_w: 4, bounds_km: [4478, 1985, 4978, 2610], imerg_possible_pixels_in_w: 2520 },
            all_datasets_summary: [summaryItem],
            dataset: "P1",
            data: {
              summary: summaryItem,
              monthly_regional_a10: [
                { macroregion: "Pacífico–Chocó", months: ["Ene", "Feb"], medians_mmh: [14.2, 13.8], counts: [120, 110] },
              ],
              deterministic: {
                grids: {
                  NN: mkGrid("nn", "Vecino más cercano"),
                  Delaunay: mkGrid("del", "Delaunay"),
                  IDW_opt: mkGrid("idw_opt", "IDW óptimo"),
                  IDW_p1: mkGrid("idw_p1", "IDW p=1"),
                  IDW_p2: mkGrid("idw_p2", "IDW p=2"),
                  IDW_p4: mkGrid("idw_p4", "IDW p=4"),
                },
                idw_sensitivity: [
                  { power_p: 2.0, k_neighbors: 16, me: -0.08, mae: 4.4, rmse: 6.51, r2_cv: 0.148, pearson_r: 0.39, spearman_rho: 0.41 },
                ],
                best_idw: { rmse: 6.51, p: 2.0, k: 16 },
                delaunay_edges: [[4600, 2200, 4650, 2250]],
                voronoi_edges: [[4610, 2210, 4640, 2240]],
              },
              variography: {
                sample_variance: 49.0,
                base_experimental: {
                  estimator: "matheron",
                  n_lags: 4,
                  maxlag_km: 200,
                  lag_centers_km: [25, 75, 125, 175],
                  semivariance: [18.2, 31.8, 41.9, 46.8],
                  pair_counts: [400, 800, 900, 750],
                },
                cloud_points: [[20, 15, 5.4], [60, 35, 8.2]],
                best_raw_model: "spherical",
                models_raw: {
                  spherical: mkModelFit("spherical", "Esférico", 110.0),
                  exponential: mkModelFit("exponential", "Exponencial", 130.0),
                  gaussian: mkModelFit("gaussian", "Gaussiano", 145.0),
                  cubic: mkModelFit("cubic", "Cúbico", 160.0),
                  matern: mkModelFit("matern", "Matérn (ν=1.5)", 120.0),
                },
                estimator_sensitivity: [
                  {
                    estimator: "matheron",
                    n_lags: 4,
                    maxlag_km: 200,
                    lag_centers_km: [25, 75, 125, 175],
                    semivariance: [18.2, 31.8, 41.9, 46.8],
                    pair_counts: [400, 800, 900, 750],
                    fit_best: mkModelFit("spherical", "Esférico", 110.0),
                    best_model: "spherical",
                    models: {
                      spherical: mkModelFit("spherical", "Esférico", 110.0),
                      exponential: mkModelFit("exponential", "Exponencial", 130.0),
                    },
                  },
                  {
                    estimator: "dowd",
                    n_lags: 4,
                    maxlag_km: 200,
                    lag_centers_km: [25, 75, 125, 175],
                    semivariance: [12.1, 21.4, 29.5, 32.0],
                    pair_counts: [400, 800, 900, 750],
                    fit_best: mkModelFit("exponential", "Exponencial", 98.0, 155.0),
                    best_model: "exponential",
                    models: {
                      spherical: mkModelFit("spherical", "Esférico", 140.0, 140.0),
                      exponential: mkModelFit("exponential", "Exponencial", 98.0, 155.0),
                    },
                  },
                ],
                lag_sensitivity: [{ n_lags: 20, range_km: 185, nugget: 12.4, total_sill: 48.6, r2_vario: 0.912, weighted_sse: 110 }],
                cutoff_sensitivity: [{ maxlag_km: 200, range_km: 185, nugget: 12.4, total_sill: 48.6, r2_vario: 0.912, weighted_sse: 110 }],
                anisotropy: {
                  directions: [{ angle_key: "0", label: "0° (N–S)", lag_centers_km: [25, 75], semivariance: [18, 35], pair_counts: [100, 150], sill: 48, nugget: 12, range_km: 190 }],
                  anisotropy_ratio: 1.32,
                  major_direction: "0° (N–S)",
                  min_range_km: 145,
                  max_range_km: 190,
                },
                drift_summaries: {
                  linear: { r2_trend: 0.08, resid_variance: 45.1, beta_coefs: [11, 0.4, -0.2] },
                  quad: { r2_trend: 0.14, resid_variance: 42.2, beta_coefs: [11, 0.4, -0.2, 0.1, 0.0, 0.1] },
                  phys: { r2_trend: 0.16, resid_variance: 41.0, beta_coefs: [11, 0.4, -0.2, -0.8, 1.5] },
                },
                residual_variograms: {
                  linear: {
                    experimental: { estimator: "matheron", n_lags: 4, maxlag_km: 200, lag_centers_km: [25, 75, 125, 175], semivariance: [17, 30, 39, 43], pair_counts: [400, 800, 900, 750] },
                    best_model: "spherical",
                    models: { spherical: mkModelFit("spherical", "Esférico", 95.0) },
                  },
                },
              },
              kriging: {
                grids: {
                  SK: { pred: mkGrid("sk_p", "SK Pred"), std: mkGrid("sk_s", "SK Std"), params: {} },
                  OK: { pred: mkGrid("ok_p", "OK Pred"), std: mkGrid("ok_s", "OK Std"), params: {} },
                  UK_linear: { pred: mkGrid("ukl_p", "UKL Pred"), std: mkGrid("ukl_s", "UKL Std"), params: {} },
                  UK_quad: { pred: mkGrid("ukq_p", "UKQ Pred"), std: mkGrid("ukq_s", "UKQ Std"), params: {} },
                  UK_phys: { pred: mkGrid("ukp_p", "UKP Pred"), std: mkGrid("ukp_s", "UKP Std"), params: {} },
                },
                sk_sensitivity: [{ param_group: "mu=Media muestral", mean_val: 11.4, model: "spherical", k_max: 16, me: -0.02, mae: 4.41, rmse: 6.52, r2_cv: 0.147, msdr: 1.05, ci95_coverage: 95.1 }],
                ok_sensitivity_models: [{ model: "spherical", label: "Esférico", k_max: 16, nugget_mult: 1.0, range_mult: 1.0, me: -0.01, mae: 4.35, rmse: 6.48, r2_cv: 0.155, msdr: 1.04, ci95_coverage: 95.4 }],
                ok_sensitivity_nugget_range: [{ model: "spherical", k_max: 16, nugget_mult: 1.0, range_mult: 1.0, nugget_used: 12.4, range_used: 185.0, me: -0.01, mae: 4.35, rmse: 6.48, r2_cv: 0.155, msdr: 1.04, ci95_coverage: 95.4 }],
                uk_sensitivity: [{ drift: "phys", model: "spherical", k_max: 16, me: -0.01, mae: 4.37, rmse: 6.49, r2_cv: 0.152, msdr: 1.03, ci95_coverage: 95.3 }],
                cv_tournament: {
                  loocv: cvRows,
                  kfold10: cvRows,
                  spatial_block5: cvRows,
                },
                cv_points: [
                  [4620, 2250, 14.5, 8, 2, 12.2, 0.45, 12.5, 0.41, 12.0, 0.50, 12.4, 0.42, 11.7, 0.62, 12.1, 0.51, 0, 0],
                  [4710, 2320, 9.4, 5, 1, 10.6, -0.25, 10.4, -0.20, 10.7, -0.28, 10.5, -0.22, 11.1, -0.35, 10.8, -0.30, 1, 1],
                ],
                cv_columns: [
                  "x_km", "y_km", "obs", "n_events", "n_tied",
                  "pred_ok_lo", "z_ok_lo", "pred_ukp_lo", "z_ukp_lo",
                  "pred_ok_k10", "z_ok_k10", "pred_ukp_k10", "z_ukp_k10",
                  "pred_ok_b5", "z_ok_b5", "pred_ukp_b5", "z_ukp_b5",
                  "fold10", "block5",
                ],
              },
            },
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", surfaceFetch);

    const v19View = render(<Chapter19SurfaceDeterministic basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Superficies determinísticas sobre píxeles físicos id_xmax/i)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Superficie KDE/i)).toBeNull();
    expect(screen.getAllByText(/2\.520 en W/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/12 secos excl\./i).length).toBeGreaterThan(0);
    expect(document.querySelectorAll("td.interp-cell").length).toBeGreaterThan(0);
    v19View.unmount();

    const v20View = render(<Chapter20Variography basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Variografía experimental, robustez y anisotropía/i)).length).toBeGreaterThan(0);
    expect(screen.getByText(/Gráfico distancia–diferencia \|Z\(sᵢ\) − Z\(sⱼ\)\| vs\. h/i)).toBeInTheDocument();
    const estSelect = v20View.container.querySelectorAll("select")[1] as HTMLSelectElement;
    fireEvent.change(estSelect, { target: { value: "dowd" } });
    expect(screen.getAllByText(/155\.0 km/i).length).toBeGreaterThan(0);
    v20View.unmount();

    const v21View = render(<Chapter21KrigingValidation basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Validación cruzada: apagando valores conocidos de max_pp/i)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Superficie KDE/i)).toBeNull();
    const diagSvg = v21View.container.querySelector('svg[aria-label*="Diagnóstico CV"]');
    expect(diagSvg?.querySelector("polyline")).not.toBeNull();
    const protSelect = v21View.container.querySelectorAll("select")[1] as HTMLSelectElement;
    fireEvent.change(protSelect, { target: { value: "spatial_block5" } });
    expect(screen.getByText(/Torneo completo de validación cruzada \(5-Fold bloques espaciales/i)).toBeInTheDocument();
    v21View.unmount();

    const v19 = render(<Cap19DeterministicLab />);
    expect(screen.getByText(/Vecino más cercano vs\. IDW paramétrico/i)).toBeInTheDocument();
    v19.unmount();

    const v20 = render(<Cap20VariogramLab />);
    expect(screen.getByText(/Laboratorio paramétrico de variograma/i)).toBeInTheDocument();
    v20.unmount();

    const v21 = render(<Cap21KrigingSystemLab />);
    expect(screen.getByText(/Solucionador paso a paso del sistema lineal de Kriging/i)).toBeInTheDocument();
    v21.unmount();
  });

  it("renders Tema 3 Gaussian Processes Cap. 22 and Cap. 23 with 8 kernels, Cholesky transect, equivalence, CV with NLPD, GPC, LGCP and labs", async () => {
    const mkGrid = (layerId: string, label: string, units = "mm/h") => ({
      layer_id: layerId,
      label,
      units,
      crs: "EPSG:9377",
      nx: 2,
      ny: 2,
      row_order: "top_to_bottom" as const,
      bounds_km: [4478, 1985, 4978, 2610] as [number, number, number, number],
      min_val: 0,
      max_val: 35,
      mean_val: 14,
      values: [8, 15, 22, 30],
    });
    const kernelSpecs = [
      ["rbf", "RBF (Gaussiano / Squared Exp.)", "isotropico_2d"],
      ["matern05", "Matérn ν=0.5 (Exponencial)", "isotropico_2d"],
      ["matern15", "Matérn ν=1.5", "isotropico_2d"],
      ["matern25", "Matérn ν=2.5", "isotropico_2d"],
      ["rq", "Rational Quadratic (multiescala)", "isotropico_2d"],
      ["rbf_linear", "RBF + Lineal (DotProduct)", "compuesto_2d"],
      ["matern15_ard", "Matérn ν=1.5 ARD (ℓx, ℓy)", "ard_2d"],
      ["matern15_phys_ard", "Matérn ν=1.5 Espacio + Fisiografía ARD", "ard_4d"],
    ] as const;
    const kernelComparison = kernelSpecs.map(([spec, label, family], idx) => ({
      family,
      spec,
      label,
      k_params: spec === "matern15_phys_ard" ? 7 : 4,
      signal_var: 28.5,
      noise_var: 11.2,
      snr: 2.54,
      length_scales: [85.0],
      length_scale_summary: spec === "matern15_phys_ard" ? "[0.45, 0.52, 0.78, 1.30] std" : "85.0 km",
      lml: -7420.0 + idx * 12,
      data_fit: -3500.0 + idx * 6,
      complexity_penalty: -3920.0 + idx * 6,
      aic_gp: 14800 - idx * 24,
      bic_gp: 14830 - idx * 24,
      me: -0.01,
      mae: 4.2,
      rmse: 6.45 - idx * 0.02,
      r2_cv: 0.16 + idx * 0.005,
      pearson_r: 0.41,
      spearman_rho: 0.42,
      msdr: 1.02,
      ci95_coverage: 95.1,
      nlpd: 3.18 - idx * 0.01,
    }));
    const grids = Object.fromEntries(
      kernelSpecs.map(([spec, label]) => [
        spec,
        { pred: mkGrid(`gp_${spec}_p`, `GP ${label} Media`), std: mkGrid(`gp_${spec}_s`, `GP ${label} Std`) },
      ])
    );
    const cvRows = [
      { method: "IDW", me: -0.05, mae: 4.4, rmse: 6.51, r2_cv: 0.148, pearson_r: 0.39, spearman_rho: 0.41, msdr: null, ci95_coverage: null, nlpd: null },
      { method: "OK", me: -0.01, mae: 4.35, rmse: 6.48, r2_cv: 0.155, pearson_r: 0.4, spearman_rho: 0.42, msdr: 1.04, ci95_coverage: 95.4, nlpd: 3.22 },
      { method: "GP_matern15", me: -0.01, mae: 4.28, rmse: 6.39, r2_cv: 0.175, pearson_r: 0.42, spearman_rho: 0.44, msdr: 1.01, ci95_coverage: 95.2, nlpd: 3.14 },
      { method: "GP_phys_ard", me: 0.0, mae: 4.21, rmse: 6.31, r2_cv: 0.195, pearson_r: 0.44, spearman_rho: 0.45, msdr: 1.0, ci95_coverage: 95.1, nlpd: 3.11 },
    ];
    const gpSum = {
      dataset: "P1",
      n_pixels: 2289,
      best_lml_kernel: "matern15_phys_ard",
      best_lml_val: -7336.0,
      best_loocv_kernel: "matern15_phys_ard",
      best_loocv_gp_rmse: 6.31,
      matern15_rmse: 6.39,
      matern15_msdr: 1.01,
      matern15_nlpd: 3.14,
      equiv_ok_max_diff: 2.4e-11,
      tournament_win_loocv: "GP_phys_ard",
      tournament_win_loocv_rmse: 6.31,
      tournament_win_block5: "GP_phys_ard",
      tournament_win_block5_rmse: 6.62,
      gpc_auc: 0.742,
      lgcp_disp_ppm: 6.44,
      lgcp_disp_gp: 1.12,
      lgcp_moran_ppm: 0.612,
      lgcp_moran_gp: 0.045,
    };

    const gpFetch = vi.fn((url: string) => {
      if (url.includes("/api/surface/gp")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            crs: "EPSG:9377",
            units: "km",
            target_unit: "mm/h",
            grid_meta: { nx: 2, ny: 2, dx_km: 10, dy_km: 10, n_grid_in_w: 4, bounds_km: [4478, 1985, 4978, 2610], imerg_possible_pixels_in_w: 2520 },
            all_datasets_summary: [gpSum],
            dataset: "P1",
            data: {
              summary: gpSum,
              foundations: {
                sample_variance: 49.0,
                mean_mmh: 11.4,
                best_lml_kernel: "matern15_phys_ard",
                kernel_comparison: kernelComparison,
                grids,
                transects: {
                  matern15_phys_ard: {
                    y_mid_km: 2300,
                    kernel_spec: "matern15_phys_ard",
                    x_km: [4520, 4650, 4800, 4920],
                    mean: [14.2, 11.8, 9.6, 12.1],
                    std_latent: [2.1, 1.9, 2.3, 2.6],
                    std_pred: [3.9, 3.8, 4.0, 4.2],
                    ci95_lo: [6.5, 4.3, 1.7, 3.9],
                    ci95_hi: [21.9, 19.3, 17.5, 20.3],
                    samples: [[13.8, 12.1, 9.9, 11.5], [15.1, 11.2, 8.8, 12.7]],
                    observed_band: [[4550, 15.0], [4780, 9.2]],
                  },
                  rbf: {
                    y_mid_km: 2300,
                    kernel_spec: "rbf",
                    x_km: [4520, 4650, 4800, 4920],
                    mean: [13.9, 11.7, 9.8, 11.9],
                    std_latent: [1.8, 1.7, 1.9, 2.1],
                    std_pred: [3.7, 3.6, 3.8, 4.0],
                    ci95_lo: [6.6, 4.6, 2.3, 4.1],
                    ci95_hi: [21.2, 18.8, 17.3, 19.7],
                    samples: [[13.4, 12.0, 9.7, 11.4]],
                    observed_band: [[4550, 15.0]],
                  },
                },
                lml_profile: [
                  { length_scale_km: 20, lml: -7510, data_fit: -3100, complexity_penalty: -4410, rmse_train: 4.1, rmse_test: 6.9 },
                  { length_scale_km: 90, lml: -7380, data_fit: -3480, complexity_penalty: -3900, rmse_train: 5.5, rmse_test: 6.4 },
                  { length_scale_km: 280, lml: -7460, data_fit: -3780, complexity_penalty: -3680, rmse_train: 6.3, rmse_test: 6.7 },
                ],
                noise_sweep: [
                  { noise_mult: 0.25, noise_var: 2.8, lml: -7520, me: 0.0, mae: 4.5, rmse: 6.7, r2_cv: 0.12, msdr: 1.45, ci95_coverage: 88.2, nlpd: 3.31 },
                  { noise_mult: 1.0, noise_var: 11.2, lml: -7380, me: 0.0, mae: 4.2, rmse: 6.39, r2_cv: 0.175, msdr: 1.01, ci95_coverage: 95.2, nlpd: 3.14 },
                ],
                ard_relevance: [
                  { feature: "Coordenada Este (x)", length_scale_std: 0.45, relevance_inv: 2.22, share_pct: 37.5 },
                  { feature: "Coordenada Norte (y)", length_scale_std: 0.52, relevance_inv: 1.92, share_pct: 32.4 },
                  { feature: "Distancia a costa", length_scale_std: 0.78, relevance_inv: 1.28, share_pct: 21.6 },
                  { feature: "Sector marítimo", length_scale_std: 2.0, relevance_inv: 0.5, share_pct: 8.5 },
                ],
              },
              equivalence_and_extensions: {
                equivalence: {
                  fixed_param_checks: [
                    { pair: "RBF GP vs. Kriging Simple (Gaussiano)", max_abs_diff_pred: 1.2e-11, max_abs_diff_std: 8.5e-12, pearson_r: 1.0, params_used: "C0=12, C1=35, a=180 km" },
                    { pair: "RBF GP (media desc.) vs. Kriging Ordinario (Gaussiano)", max_abs_diff_pred: 2.4e-11, max_abs_diff_std: 1.9e-11, pearson_r: 1.0, params_used: "C0=12, C1=35, a=180 km" },
                    { pair: "Matérn ν=0.5 GP (media desc.) vs. Kriging Ordinario (Exponencial)", max_abs_diff_pred: 1.9e-11, max_abs_diff_std: 1.4e-11, pearson_r: 1.0, params_used: "C0=10, C1=38, a=160 km" },
                  ],
                  operational_contrast: {
                    gp_best_spec: "matern15_phys_ard",
                    gp_signal_var: 28.5,
                    gp_noise_var: 11.2,
                    gp_rmse_loocv: 6.31,
                    gp_nlpd_loocv: 3.11,
                    gp_msdr_loocv: 1.0,
                    ok_vario_model: "spherical",
                    ok_partial_sill: 36.2,
                    ok_nugget: 12.4,
                    ok_range_km: 185.0,
                    ok_rmse_loocv: 6.48,
                    ok_msdr_loocv: 1.04,
                    grid_mean_abs_diff: 0.42,
                    grid_max_abs_diff: 2.15,
                    grid_pearson_r: 0.962,
                  },
                  diff_grid: mkGrid("gp_minus_ok", "Diferencia GP − OK"),
                },
                cv_tournament: {
                  loocv: cvRows,
                  kfold10: cvRows,
                  spatial_block5: cvRows,
                },
                cv_points: [
                  [4620, 2250, 14.5, 8, 2, 12.4, 0.42, 12.9, 0.35, 12.2, 0.45, 12.7, 0.39, 11.8, 0.52, 12.3, 0.44, 0, 0],
                  [4710, 2320, 9.4, 5, 1, 10.5, -0.22, 10.2, -0.18, 10.7, -0.25, 10.4, -0.20, 11.0, -0.32, 10.8, -0.28, 1, 1],
                ],
                cv_columns: [
                  "x_km", "y_km", "obs", "n_events", "n_tied",
                  "pred_m15_lo", "z_m15_lo", "pred_pa_lo", "z_pa_lo",
                  "pred_m15_k10", "z_m15_k10", "pred_pa_k10", "z_pa_k10",
                  "pred_m15_b5", "z_m15_b5", "pred_pa_b5", "z_pa_b5",
                  "fold10", "block5",
                ],
                gpc: {
                  p75_threshold_mmh: 15.8,
                  positive_rate: 0.251,
                  signal_var: 2.5,
                  length_scale_std: 0.75,
                  laplace_lml: -1180.0,
                  cv_comparison: [
                    { model: "GPC (Laplace Matérn ν=1.5)", auc_roc: 0.742, brier_score: 0.165, log_loss: 0.502, accuracy: 0.768 },
                    { model: "GLM Logístico lineal (base)", auc_roc: 0.651, brier_score: 0.182, log_loss: 0.551, accuracy: 0.749 },
                  ],
                  calibration_bins: [
                    { bin: 1, pred_mean: 0.12, obs_freq: 0.11, logit_mean: 0.18, count: 280 },
                    { bin: 2, pred_mean: 0.42, obs_freq: 0.44, logit_mean: 0.35, count: 280 },
                  ],
                  prob_grid: mkGrid("gpc_p", "Probabilidad GPC", "prob"),
                  entropy_grid: mkGrid("gpc_h", "Entropía GPC", "bits"),
                },
                lgcp: {
                  n_cells: 1,
                  signal_var_z: 0.65,
                  length_scale_km: 85.0,
                  laplace_lml: -2450.0,
                  effective_df_z: 142.0,
                  comparison: [
                    { model: "Poisson PPM determinístico (sin Z)", deviance: 5166.2, pseudo_r2: 0.156, pearson_dispersion: 6.44, moran_i_resid: 0.612, log_lik: -4139.1, rmse_count: 9.98 },
                    { model: "LGCP Laplace (Matérn ν=1.5 latente Z)", deviance: 820.4, pseudo_r2: 0.866, pearson_dispersion: 1.12, moran_i_resid: 0.045, log_lik: -2105.3, rmse_count: 3.12 },
                  ],
                  cell_ids: ["c_0_0"],
                  obs_count: [18],
                  lambda_ppm: [12.4],
                  lambda_lgcp: [17.2],
                  z_latent: [0.32],
                  z_std: [0.19],
                },
              },
            },
          }),
        });
      }
      if (url.includes("/api/areal/exploratory")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            grid_cells: [{ cell_id: "c_0_0", area_km2: 400, x_km: 4620, y_km: 2250, dist_coast_km: 50, is_maritime: 0, rings: [[[4610, 2240], [4630, 2240], [4630, 2260], [4610, 2260], [4610, 2240]]] }],
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", gpFetch);

    const v22View = render(<Chapter22GpFoundations basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Superficies predictivas GP μ\*\(s₀\)/i)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Superficie KDE/i)).toBeNull();
    expect(screen.getByText(/Corte zonal posterior μ\*\(s\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Navaja de Occam: LML vs\. RMSE/i)).toBeInTheDocument();
    expect(screen.getByText(/Determinación Automática de Relevancia/i)).toBeInTheDocument();
    expect(document.querySelectorAll("td.interp-cell").length).toBeGreaterThan(0);
    v22View.unmount();

    const v23View = render(<Chapter23GpKrigingExtensions basemap={null} activeDataset="P1" onSelectChapter={() => {}} />);
    expect((await screen.findAllByText(/Demostración empírica de equivalencia exacta GP/i)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Superficie KDE/i)).toBeNull();
    expect(screen.getByText(/Calibración GPC \(Bernoulli ≥ P75\) y diagnóstico espacial LGCP/i)).toBeInTheDocument();
    expect(document.querySelectorAll("td.interp-cell").length).toBeGreaterThan(0);
    v23View.unmount();

    const l22a = render(<Cap22DimensionCholeskyLab />);
    expect(screen.getByText(/Laboratorio 22A/i)).toBeInTheDocument();
    l22a.unmount();

    const l22b = render(<Cap22PriorPosteriorNoiseLab />);
    expect(screen.getByText(/Laboratorio 22B/i)).toBeInTheDocument();
    l22b.unmount();

    const l23 = render(<Cap23EquivalenceLab />);
    expect(screen.getByText(/Laboratorio 23/i)).toBeInTheDocument();
    l23.unmount();
  });

  it("renders interactive 4D replay module (ChapterReplayMcs) with episode presets, year selector, playback and Interpretación física", async () => {
    const replayFetch = vi.fn((url: string) => {
      if (url.includes("/api/replay/catalog")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            crs: "EPSG:9377",
            units: "km",
            n_tracks: 11531,
            n_observations: 108484,
            years: [2013],
            view_bounds_km: [4430, 1940, 5025, 2660],
            featured_episodes: [
              {
                id: "mam_2013",
                title: "Abril 2013 · Multi-sistema MAM (episodio README)",
                season: "MAM",
                year: 2013,
                start_utc: "2013-04-17T22:00:00Z",
                end_utc: "2013-04-18T00:00:00Z",
                highlight: "48 h continuas con hasta 4 sistemas simultáneos",
                n_tracks: 2,
                n_system_hours: 3,
                n_active_hours: 2,
                peak_pp_mmh: 41.9,
                peak_area_km2: 12500,
              },
            ],
            year_summaries: [
              {
                year: 2013,
                n_tracks: 614,
                n_steps: 5832,
                n_active_hours: 4241,
                peak_pp_mmh: 110.2,
                max_area_km2: 240000,
                first_utc: "2013-04-17T22:00:00Z",
                last_utc: "2013-04-18T00:00:00Z",
                months_active: [4],
              },
            ],
          }),
        });
      }
      if (url.includes("/api/replay/year/2013")) {
        return Promise.resolve({
          ok: true,
          json: async () => ({
            year: 2013,
            n_tracks: 614,
            n_steps: 5832,
            hours: ["2013-04-17T22:00:00Z", "2013-04-17T23:00:00Z"],
            tracks: {
              "track-alpha1": {
                id: "track-alpha1-full",
                dur: 10,
                pts: [
                  [0, 4885.0, 2145.0],
                  [1, 4870.0, 2160.0],
                ],
              },
            },
            by_hour: [
              [
                {
                  t: "track-alpha1",
                  cx: 4885.0,
                  cy: 2145.0,
                  pp: 41.9,
                  mp: 4.2,
                  a: 6200,
                  p: 0.4,
                  st: 4,
                  dur: 10,
                  bt: 0,
                  off: 5.1,
                  xm: [[4860.0, 2158.0]],
                  poly: [[[4850, 2110], [4920, 2110], [4920, 2180], [4850, 2180], [4850, 2110]]],
                },
              ],
              [
                {
                  t: "track-alpha1",
                  cx: 4870.0,
                  cy: 2160.0,
                  pp: 55.1,
                  mp: 5.4,
                  a: 12500,
                  p: 0.5,
                  st: 5,
                  dur: 10,
                  bt: 1,
                  off: 6.2,
                  xm: [[4852.0, 2170.0]],
                  poly: [[[4840, 2120], [4910, 2120], [4910, 2190], [4840, 2190], [4840, 2120]]],
                },
              ],
            ],
          }),
        });
      }
      return Promise.resolve({ ok: true, json: async () => ({}) });
    });
    vi.stubGlobal("fetch", replayFetch);

    render(<ChapterReplayMcs basemap={null} onSelectChapter={() => {}} />);
    expect(
      await screen.findByText(/Abril 2013 · Multi-sistema MAM/i)
    ).toBeInTheDocument();
    expect(await screen.findByText("track-alpha1")).toBeInTheDocument();
    expect(screen.getByText(/Reproducir/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Interpretación física/i).length).toBeGreaterThan(0);
    expect(document.querySelectorAll("td.interp-cell").length).toBeGreaterThan(0);
  });
});
