import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap19Interpretations } from "../content/interpretations";
import {
  interpretDetCvRow,
  interpretIdwSensitivityRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap19Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  MrdcSubtabId,
  SurfaceCvMetricRow,
  SurfaceIdwSensRow,
  SurfaceKrigingResponse,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type ArealMapOverlay,
  type ColoredPointsOverlay,
} from "../components/charts/SpatialMapCanvas";
import { MonthlyRegionalHeatmap } from "../components/charts/SurfaceCharts";
import { Cap19DeterministicLab } from "../components/methodology/SurfaceMethodologyLabs";

interface Chapter19Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

type DetSurfaceKey = "NN" | "Delaunay" | "IDW_opt" | "IDW_p1" | "IDW_p2" | "IDW_p4";
type TessEdgeKey = "none" | "voronoi" | "delaunay";

export function Chapter19SurfaceDeterministic({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter19Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [surfaceKey, setSurfaceKey] = useState<DetSurfaceKey>("IDW_opt");
  const [showPixels, setShowPixels] = useState(true);
  const [tessMode, setTessMode] = useState<TessEdgeKey>("none");
  const [surface, setSurface] = useState<SurfaceKrigingResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setSurface(null);
    apiClient
      .getSurfaceKriging(activeDataset)
      .then((res) => {
        if (!cancelled) setSurface(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const data = surface?.data ?? null;
  const sum = data?.summary ?? null;
  const det = data?.deterministic ?? null;

  const activeGrid = det?.grids?.[surfaceKey] ?? null;

  const observedPixelsOverlay: ColoredPointsOverlay | null = useMemo(() => {
    if (!showPixels || !data?.kriging?.cv_points?.length) return null;
    return {
      valueLabel: "P_max físico observado (id_xmax, Ec. A7–A8)",
      unit: "mm/h",
      palette: "viridis",
      radius: 2.3,
      points: data.kriging.cv_points.map((row) => ({
        x: row[0],
        y: row[1],
        value: row[2],
      })),
    };
  }, [showPixels, data]);

  const tessOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!det || tessMode === "none") return null;
    const edges = tessMode === "voronoi" ? det.voronoi_edges : det.delaunay_edges;
    return {
      mode: "categorical",
      polygons: [],
      valueLabel:
        tessMode === "voronoi"
          ? "Polígonos de Voronoi / Thiessen"
          : "Triangulación de Delaunay",
      edges,
    };
  }, [det, tessMode]);

  const detCvRows: SurfaceCvMetricRow[] = useMemo(() => {
    if (!data) return [];
    return data.kriging.cv_tournament.loocv.filter((r) =>
      r.method === "NN" || r.method === "Delaunay" || r.method === "IDW"
    );
  }, [data]);

  const bestDetRmse = useMemo(
    () => (detCvRows.length ? Math.min(...detCvRows.map((r) => r.rmse)) : 0),
    [detCvRows]
  );

  const idwSensRows: SurfaceIdwSensRow[] = det?.idw_sensitivity ?? [];
  const bestIdwRmse = det?.best_idw?.rmse ?? 0;

  const detCvCols: ColumnDef<SurfaceCvMetricRow>[] = [
    {
      key: "method",
      label: "Interpolador",
      isRowHeader: true,
      render: (r) => (
        <strong>
          {r.method === "NN"
            ? "Vecino más Cercano (Voronoi)"
            : r.method === "Delaunay"
              ? "Delaunay lineal (A2.2)"
              : `IDW óptimo (p=${det?.best_idw.p ?? 2}, k=${det?.best_idw.k ?? 12})`}
        </strong>
      ),
    },
    { key: "me", label: "Sesgo ME", align: "right", render: (r) => r.me.toFixed(3) },
    { key: "mae", label: "MAE (mm/h)", align: "right", render: (r) => r.mae.toFixed(3) },
    {
      key: "rmse",
      label: "RMSE (mm/h)",
      align: "right",
      sortValue: (r) => r.rmse,
      render: (r) => <strong>{r.rmse.toFixed(3)}</strong>,
    },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    { key: "rho", label: "ρ Spearman", align: "right", render: (r) => r.spearman_rho.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretDetCvRow(r, bestDetRmse),
    },
  ];

  const idwCols: ColumnDef<SurfaceIdwSensRow>[] = [
    { key: "p", label: "Potencia p", align: "right", sortValue: (r) => r.power_p, render: (r) => <strong>{r.power_p.toFixed(1)}</strong> },
    { key: "k", label: "Vecinos k", align: "right", sortValue: (r) => r.k_neighbors, render: (r) => r.k_neighbors },
    { key: "me", label: "ME", align: "right", render: (r) => r.me.toFixed(3) },
    { key: "mae", label: "MAE", align: "right", render: (r) => r.mae.toFixed(3) },
    { key: "rmse", label: "RMSE (mm/h)", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretIdwSensitivityRow(r, bestIdwRmse),
    },
  ];

  type SummaryDatasetRow = SurfaceKrigingResponse["all_datasets_summary"][number];
  const allDsRows = surface?.all_datasets_summary ?? [];
  const allDsCols: ColumnDef<SummaryDatasetRow>[] = [
    { key: "ds", label: "Conjunto", isRowHeader: true, render: (r) => <strong>{r.dataset}</strong> },
    { key: "npix", label: "Píxeles id_xmax", align: "right", render: (r) => `${r.n_pixels.toLocaleString("es-CO")} (${r.coverage_pct.toFixed(1)} %)` },
    { key: "tied", label: "Pasos empatados", align: "right", render: (r) => r.tied_steps.toLocaleString("es-CO") },
    { key: "mean", label: "Media (mm/h)", align: "right", render: (r) => r.mean_mmh.toFixed(2) },
    { key: "med", label: "Mediana (mm/h)", align: "right", render: (r) => r.median_mmh.toFixed(2) },
    { key: "idw", label: "IDW óptimo", render: (r) => `p=${r.idw_best_p.toFixed(1)}, k=${r.idw_best_k}` },
    { key: "rmse", label: "RMSE IDW", align: "right", render: (r) => r.rmse_idw.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) =>
        `${r.dataset} retiene max_pp en ${r.n_pixels.toLocaleString("es-CO")} píxeles físicos (${r.tied_steps.toLocaleString("es-CO")} empates sin dividir, ${r.zero_steps.toLocaleString("es-CO")} secos excluidos); IDW p=${r.idw_best_p.toFixed(1)} alcanza RMSE = ${r.rmse_idw.toFixed(3)} mm/h.`,
    },
  ];

  const copy = CHAPTERS_COPY.cap19_det;
  const interp = buildCap19Interpretations(activeDataset, surface);
  const worked = buildCap19Examples(activeDataset, surface);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis A2.2 e interpolación determinística ({activeDataset})</h2>
      <ul className="plain-list">
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const resultsContent = (
    <div className="stack">
      <div className="card">
        <div className="panel-head-row" style={{ marginBlockEnd: "0.65rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>
              Superficies determinísticas sobre píxeles físicos id_xmax (A2.2)
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Retención íntegra de max_pp en su ubicación IMERG original (Ec. A7–A10) en EPSG:9377 sin dividir empates múltiples.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 440 }}>
            <label className="control-field">
              <span>Superficie determinística</span>
              <select value={surfaceKey} onChange={(e) => setSurfaceKey(e.target.value as DetSurfaceKey)}>
                <option value="IDW_opt">
                  IDW óptimo (p={det?.best_idw.p ?? 2}, k={det?.best_idw.k ?? 12})
                </option>
                <option value="NN">Vecino más cercano / Thiessen (Voronoi)</option>
                <option value="Delaunay">Triangulación de Delaunay (lineal A2.2)</option>
                <option value="IDW_p1">IDW suave (p=1.0, k=12)</option>
                <option value="IDW_p2">IDW estándar (p=2.0, k=12)</option>
                <option value="IDW_p4">IDW local agudo (p=4.0, k=12)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Red geométrica superpuesta</span>
              <select value={tessMode} onChange={(e) => setTessMode(e.target.value as TessEdgeKey)}>
                <option value="none">Ocultar aristas geométricas</option>
                <option value="voronoi">Mostrar celdas de Voronoi (Thiessen)</option>
                <option value="delaunay">Mostrar triángulos de Delaunay</option>
              </select>
            </label>
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span>Píxeles físicos observados</span>
              <button
                type="button"
                className={`btn ${showPixels ? "btn-active" : ""}`}
                onClick={() => setShowPixels((v) => !v)}
              >
                {showPixels ? "Ocultar id_xmax" : "Mostrar id_xmax"}
              </button>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Píxeles físicos id_xmax"
            value={sum ? sum.n_pixels.toLocaleString("es-CO") : "—"}
            unit={sum ? `${sum.coverage_pct.toFixed(1)} % de ${(surface?.grid_meta?.imerg_possible_pixels_in_w ?? 2520).toLocaleString("es-CO")} en W` : ""}
            note={sum ? `${sum.exploded_steps.toLocaleString("es-CO")} registros · ${sum.zero_steps.toLocaleString("es-CO")} secos excl. · med. ${sum.median_active_years.toFixed(0)} años` : ""}
          />
          <KpiCard
            label="Pasos empatados A2.2"
            value={sum ? sum.tied_steps.toLocaleString("es-CO") : "—"}
            unit="n_xmax_pixels > 1"
            note="P_max retenido completo sin prorrateo entre píxeles empatados."
          />
          <KpiCard
            label="Media / Mediana / Máx"
            value={sum ? `${sum.mean_mmh.toFixed(2)} mm/h` : "—"}
            unit={sum ? `Med = ${sum.median_mmh.toFixed(2)} · Máx = ${sum.max_mmh.toFixed(1)}` : ""}
            note={sum ? `Desv. estándar σ = ${sum.sd_mmh.toFixed(2)} mm/h` : ""}
          />
          <KpiCard
            label="Mejor IDW (LOOCV)"
            value={det ? `p=${det.best_idw.p.toFixed(1)}, k=${det.best_idw.k}` : "—"}
            unit={det ? `RMSE = ${det.best_idw.rmse.toFixed(3)} mm/h` : ""}
            note="Calibrado minimizando error cuadrático al apagar cada píxel."
          />
        </div>

        <SpatialMapCanvas
          title={`${activeGrid?.label ?? "Superficie determinística"} (${activeDataset})`}
          basemap={basemap}
          kdeGrid={activeGrid}
          palette="viridis"
          coloredPoints={observedPixelsOverlay}
          arealOverlay={tessOverlay}
          edgesLegendLabel={
            tessMode === "voronoi"
              ? "Aristas de Voronoi (Thiessen)"
              : "Triangulación de Delaunay"
          }
        />
      </div>

      {data?.monthly_regional_a10?.length ? (
        <MonthlyRegionalHeatmap
          rows={data.monthly_regional_a10}
          title={`Climatología mensual regional CPmax por macrorregión (Ec. A10 · ${activeDataset})`}
        />
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Comparativa LOOCV de métodos determinísticos ({activeDataset})
        </h3>
        <DataTable
          caption="Evaluación dejando un píxel id_xmax fuera a la vez"
          rows={detCvRows}
          columns={detCvCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Análisis de sensibilidad IDW: potencia p × vecindad k ({activeDataset})
        </h3>
        <DataTable
          caption="Barrido paramétrico completo en validación cruzada LOOCV"
          rows={idwSensRows}
          columns={idwCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Cobertura física A2.2 e IDW óptimo entre conjuntos P1–P6.2
        </h3>
        <DataTable
          caption="Resumen comparativo en los siete subconjuntos del catálogo"
          rows={allDsRows}
          columns={allDsCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap19_a22_idw} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap19DeterministicLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
