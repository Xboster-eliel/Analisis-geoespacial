import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap21Interpretations } from "../content/interpretations";
import {
  interpretOkSensitivityRow,
  interpretSkSensitivityRow,
  interpretSurfaceCvRow,
  interpretUkSensitivityRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap21Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  MrdcSubtabId,
  SurfaceCvMetricRow,
  SurfaceKrigingResponse,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type ColoredPointsOverlay,
} from "../components/charts/SpatialMapCanvas";
import {
  CvTournamentChart,
  ObservedVsPredictedAndZScoreChart,
} from "../components/charts/SurfaceCharts";
import { Cap21KrigingSystemLab } from "../components/methodology/SurfaceMethodologyLabs";

interface Chapter21Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

type KrigMethodKey = "SK" | "OK" | "UK_linear" | "UK_quad" | "UK_phys";
type CvProtocolKey = "loocv" | "kfold10" | "spatial_block5";
type SensTabKey = "ok_models" | "ok_pert" | "sk" | "uk";

const METHOD_DISPLAY: Record<string, string> = {
  NN: "Vecino más Cercano (Voronoi)",
  Delaunay: "Delaunay Lineal (A2.2)",
  IDW: "IDW Calibrado",
  SK: "Kriging Simple (SK)",
  OK: "Kriging Ordinario (OK)",
  UK_linear: "Kriging Universal · Lineal [1, x, y]",
  UK_quad: "Kriging Universal · Cuadrático",
  UK_phys: "Kriging Universal · Fisiográfico (sin MDE)",
};

export function Chapter21KrigingValidation({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter21Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [krigKey, setKrigKey] = useState<KrigMethodKey>("OK");
  const [showObsOnKrig, setShowObsOnKrig] = useState(false);
  const [protocol, setProtocol] = useState<CvProtocolKey>("loocv");
  const [cvInspectMethod, setCvInspectMethod] = useState<"OK" | "UK_phys">("OK");
  const [highlightFold, setHighlightFold] = useState<number>(-1);
  const [sensTab, setSensTab] = useState<SensTabKey>("ok_models");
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

  useEffect(() => {
    setHighlightFold(-1);
  }, [protocol, activeDataset]);

  const data = surface?.data ?? null;
  const krig = data?.kriging ?? null;
  const activeGridPair = krig?.grids?.[krigKey] ?? null;

  const obsOverlay: ColoredPointsOverlay | null = useMemo(() => {
    if (!showObsOnKrig || !krig?.cv_points?.length) return null;
    return {
      valueLabel: "Píxeles observados id_xmax",
      unit: "mm/h",
      palette: "viridis",
      radius: 2.1,
      points: krig.cv_points.map((r) => ({ x: r[0], y: r[1], value: r[2] })),
    };
  }, [showObsOnKrig, krig]);

  const holdoutResidualOverlay: ColoredPointsOverlay | null = useMemo(() => {
    if (!krig?.cv_points?.length) return null;
    // 19 cols: [x_km(0), y_km(1), obs(2), n_events(3), n_tied(4), pred_ok_lo(5), z_ok_lo(6), pred_ukp_lo(7), z_ukp_lo(8), pred_ok_k10(9), z_ok_k10(10), pred_ukp_k10(11), z_ukp_k10(12), pred_ok_b5(13), z_ok_b5(14), pred_ukp_b5(15), z_ukp_b5(16), fold10(17), block5(18)]
    const useUk = cvInspectMethod === "UK_phys";
    const foldCol = protocol === "kfold10" ? 17 : 18;
    const predCol =
      protocol === "loocv"
        ? useUk
          ? 7
          : 5
        : protocol === "kfold10"
          ? useUk
            ? 11
            : 9
          : useUk
            ? 15
            : 13;
    const pts = krig.cv_points.map((row) => {
      const obs = row[2];
      const errVal = obs - row[predCol];
      const foldId = row[foldCol];
      const isHighlighted =
        protocol !== "loocv" && highlightFold >= 0 ? foldId === highlightFold : false;
      return {
        x: row[0],
        y: row[1],
        value: errVal,
        highlight: isHighlighted,
      };
    });
    return {
      valueLabel: `Error en validación cruzada (${METHOD_DISPLAY[cvInspectMethod]} · obs − pred)`,
      unit: "mm/h",
      palette: "diverging",
      radius: 2.7,
      highlightLabel:
        protocol !== "loocv" && highlightFold >= 0
          ? `${protocol === "kfold10" ? "Pliegue" : "Bloque espacial"} #${highlightFold + 1} apagado`
          : undefined,
      points: pts,
    };
  }, [krig, cvInspectMethod, protocol, highlightFold]);

  const scatterSeries = useMemo(() => {
    if (!krig?.cv_points?.length) return { obs: [] as number[], pred: [] as number[], zScores: [] as number[] };
    const useUk = cvInspectMethod === "UK_phys";
    const predCol =
      protocol === "loocv"
        ? useUk
          ? 7
          : 5
        : protocol === "kfold10"
          ? useUk
            ? 11
            : 9
          : useUk
            ? 15
            : 13;
    const zCol = predCol + 1;
    return {
      obs: krig.cv_points.map((r) => r[2]),
      pred: krig.cv_points.map((r) => r[predCol]),
      zScores: krig.cv_points.map((r) => r[zCol]),
    };
  }, [krig, cvInspectMethod, protocol]);

  const tournamentRows: SurfaceCvMetricRow[] = krig?.cv_tournament?.[protocol] ?? [];
  const bestTourRmse = tournamentRows.length ? Math.min(...tournamentRows.map((r) => r.rmse)) : 0;
  const okTourRow = tournamentRows.find((r) => r.method === "OK");
  const idwTourRow = tournamentRows.find((r) => r.method === "IDW");
  const bestLoRow = krig?.cv_tournament?.loocv
    ? [...krig.cv_tournament.loocv].sort((a, b) => a.rmse - b.rmse)[0]
    : null;
  const bestB5Row = krig?.cv_tournament?.spatial_block5
    ? [...krig.cv_tournament.spatial_block5].sort((a, b) => a.rmse - b.rmse)[0]
    : null;

  const rmseGainPct =
    okTourRow && idwTourRow && idwTourRow.rmse > 0
      ? ((idwTourRow.rmse - okTourRow.rmse) / idwTourRow.rmse) * 100
      : 0;

  const tourCols: ColumnDef<SurfaceCvMetricRow>[] = [
    {
      key: "meth",
      label: "Método",
      isRowHeader: true,
      render: (r) => <strong>{METHOD_DISPLAY[r.method] ?? r.method}</strong>,
    },
    { key: "me", label: "ME", align: "right", render: (r) => r.me.toFixed(3) },
    { key: "mae", label: "MAE", align: "right", render: (r) => r.mae.toFixed(3) },
    {
      key: "rmse",
      label: "RMSE (mm/h)",
      align: "right",
      sortValue: (r) => r.rmse,
      render: (r) => <strong>{r.rmse.toFixed(3)}</strong>,
    },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    { key: "r", label: "r Pearson", align: "right", render: (r) => r.pearson_r.toFixed(3) },
    { key: "rho", label: "ρ Spearman", align: "right", render: (r) => r.spearman_rho.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    {
      key: "ci95",
      label: "IC 95 %",
      align: "right",
      render: (r) => (r.ci95_coverage !== null ? `${r.ci95_coverage.toFixed(1)} %` : "—"),
    },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretSurfaceCvRow(r, bestTourRmse, protocol),
    },
  ];

  // Sensitivity tables
  const okModelRows = krig?.ok_sensitivity_models ?? [];
  const bestOkModRmse = okModelRows.length ? Math.min(...okModelRows.map((r) => r.rmse)) : 0;
  type OkModRow = (typeof okModelRows)[number];
  const okModelCols: ColumnDef<OkModRow>[] = [
    { key: "lbl", label: "Modelo variográfico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "k", label: "Vecinos k", align: "right", sortValue: (r) => r.k_max, render: (r) => r.k_max },
    { key: "rmse", label: "RMSE", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretOkSensitivityRow(r, bestOkModRmse),
    },
  ];

  const okPertRows = krig?.ok_sensitivity_nugget_range ?? [];
  const bestOkPertRmse = okPertRows.length ? Math.min(...okPertRows.map((r) => r.rmse)) : 0;
  type OkPertRow = (typeof okPertRows)[number];
  const okPertCols: ColumnDef<OkPertRow>[] = [
    { key: "nm", label: "Factor pepita C₀", align: "right", render: (r) => `${r.nugget_mult.toFixed(1)}× (${r.nugget_used.toFixed(2)})` },
    { key: "rm", label: "Factor rango a", align: "right", render: (r) => `${r.range_mult.toFixed(2)}× (${r.range_used.toFixed(1)} km)` },
    { key: "rmse", label: "RMSE", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    { key: "ci", label: "IC 95 %", align: "right", render: (r) => (r.ci95_coverage !== null ? `${r.ci95_coverage.toFixed(1)} %` : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretOkSensitivityRow(r, bestOkPertRmse),
    },
  ];

  const skRows = krig?.sk_sensitivity ?? [];
  const bestSkRmse = skRows.length ? Math.min(...skRows.map((r) => r.rmse)) : 0;
  type SkRow = (typeof skRows)[number];
  const skCols: ColumnDef<SkRow>[] = [
    { key: "grp", label: "Media supuesta", isRowHeader: true, render: (r) => <strong>{r.param_group}</strong> },
    { key: "mv", label: "Valor μ (mm/h)", align: "right", render: (r) => r.mean_val.toFixed(2) },
    { key: "k", label: "Vecinos k", align: "right", render: (r) => r.k_max },
    { key: "rmse", label: "RMSE", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretSkSensitivityRow(r, bestSkRmse),
    },
  ];

  const ukRows = krig?.uk_sensitivity ?? [];
  const bestUkRmse = ukRows.length ? Math.min(...ukRows.map((r) => r.rmse)) : 0;
  const bestUkRmseByDrift = useMemo(() => {
    const out: Record<string, number> = {};
    for (const r of ukRows) {
      out[r.drift] = out[r.drift] === undefined ? r.rmse : Math.min(out[r.drift], r.rmse);
    }
    return out;
  }, [ukRows]);
  const DRIFT_DISPLAY: Record<string, string> = {
    linear: "Lineal [1, x, y]",
    quad: "Cuadrática [1, x, y, x², xy, y²]",
    phys: "Fisiográfica (sin MDE)",
  };
  const VARIO_DISPLAY: Record<string, string> = {
    spherical: "Esférico",
    exponential: "Exponencial",
    gaussian: "Gaussiano",
    cubic: "Cúbico",
    matern: "Matérn",
  };
  type UkRow = (typeof ukRows)[number];
  const ukCols: ColumnDef<UkRow>[] = [
    { key: "dr", label: "Deriva", isRowHeader: true, render: (r) => <strong>{DRIFT_DISPLAY[r.drift] ?? r.drift}</strong> },
    { key: "mod", label: "Modelo residual", render: (r) => VARIO_DISPLAY[r.model] ?? r.model },
    { key: "k", label: "Vecinos k", align: "right", render: (r) => r.k_max },
    { key: "rmse", label: "RMSE", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretUkSensitivityRow(r, bestUkRmseByDrift[r.drift] ?? bestUkRmse),
    },
  ];

  type AllDsRow = SurfaceKrigingResponse["all_datasets_summary"][number];
  const allDsRows = surface?.all_datasets_summary ?? [];
  const allDsCols: ColumnDef<AllDsRow>[] = [
    { key: "ds", label: "Conjunto", isRowHeader: true, render: (r) => <strong>{r.dataset}</strong> },
    { key: "vmod", label: "Variograma", render: (r) => `${VARIO_DISPLAY[r.best_vario_model] ?? r.best_vario_model} (a=${r.range_km.toFixed(0)} km)` },
    { key: "idw", label: "RMSE IDW", align: "right", render: (r) => r.rmse_idw.toFixed(3) },
    { key: "ok", label: "RMSE OK", align: "right", render: (r) => r.rmse_ok.toFixed(3) },
    { key: "msdr", label: "MSDR OK", align: "right", render: (r) => r.msdr_ok.toFixed(3) },
    { key: "winlo", label: "Ganador LOOCV", render: (r) => `${METHOD_DISPLAY[r.best_loocv_method] ?? r.best_loocv_method} (${r.best_loocv_rmse.toFixed(3)})` },
    { key: "winb5", label: "Ganador Bloques-5", render: (r) => `${METHOD_DISPLAY[r.best_block5_method] ?? r.best_block5_method} (${r.best_block5_rmse.toFixed(3)})` },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) =>
        `En ${r.dataset}, lidera LOOCV ${METHOD_DISPLAY[r.best_loocv_method] ?? r.best_loocv_method} (RMSE = ${r.best_loocv_rmse.toFixed(3)}) y en bloques espaciales ${METHOD_DISPLAY[r.best_block5_method] ?? r.best_block5_method} (${r.best_block5_rmse.toFixed(3)}), con MSDR OK = ${r.msdr_ok.toFixed(3)}.`,
    },
  ];

  const copy = CHAPTERS_COPY.cap21_kriging;
  const interp = buildCap21Interpretations(activeDataset, surface, protocol);
  const worked = buildCap21Examples(activeDataset, surface, protocol);

  const foldChoices = protocol === "kfold10" ? 10 : protocol === "spatial_block5" ? 5 : 0;

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis Kriging BLUE y validación cruzada ({activeDataset})</h2>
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
              Predicción geoestadística Ẑ(s₀) e incertidumbre σ_K(s₀) ({activeDataset})
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Mapas gemelos en EPSG:9377 para SK, OK y UK con derivas offline sin MDE (coordenadas, costa y dominio marítimo).
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 380 }}>
            <label className="control-field">
              <span>Familia Kriging</span>
              <select value={krigKey} onChange={(e) => setKrigKey(e.target.value as KrigMethodKey)}>
                <option value="OK">Kriging Ordinario (OK)</option>
                <option value="SK">Kriging Simple (SK)</option>
                <option value="UK_linear">Kriging Universal · Lineal [1, x, y]</option>
                <option value="UK_quad">Kriging Universal · Cuadrático</option>
                <option value="UK_phys">Kriging Universal · Fisiográfico (sin MDE)</option>
              </select>
            </label>
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span>Píxeles observados id_xmax</span>
              <button
                type="button"
                className={`btn ${showObsOnKrig ? "btn-active" : ""}`}
                onClick={() => setShowObsOnKrig((v) => !v)}
              >
                {showObsOnKrig ? "Ocultar id_xmax" : "Superponer id_xmax"}
              </button>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Ganador LOOCV"
            value={bestLoRow ? METHOD_DISPLAY[bestLoRow.method] ?? bestLoRow.method : "—"}
            unit={bestLoRow ? `RMSE = ${bestLoRow.rmse.toFixed(3)} mm/h` : ""}
            note="Apagando 1 píxel observado a la vez."
          />
          <KpiCard
            label="Ganador Bloques Espaciales"
            value={bestB5Row ? METHOD_DISPLAY[bestB5Row.method] ?? bestB5Row.method : "—"}
            unit={bestB5Row ? `RMSE = ${bestB5Row.rmse.toFixed(3)} mm/h` : ""}
            note="Extrapolación apagando bloques contiguos (~20 %)."
          />
          <KpiCard
            label={`OK calibración (${protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "Bloques-5"})`}
            value={okTourRow ? `${okTourRow.msdr?.toFixed(3) ?? "—"}` : "—"}
            unit={okTourRow ? `IC 95 % = ${okTourRow.ci95_coverage?.toFixed(1) ?? "—"} %` : ""}
            note="MSDR ≈ 1,0 indica varianza σ_K² bien calibrada."
          />
          <KpiCard
            label="Ganancia OK vs. IDW"
            value={`${rmseGainPct >= 0 ? "−" : "+"}${Math.abs(rmseGainPct).toFixed(2)} %`}
            unit={okTourRow ? `R²_CV OK = ${okTourRow.r2_cv.toFixed(3)}` : ""}
            note="Reducción de RMSE frente al mejor IDW determinístico."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`${METHOD_DISPLAY[krigKey] ?? krigKey} · Predicción Ẑ(s₀) (${activeDataset})`}
            basemap={basemap}
            kdeGrid={activeGridPair?.pred ?? null}
            palette="viridis"
            coloredPoints={obsOverlay}
          />
          <SpatialMapCanvas
            title={`${METHOD_DISPLAY[krigKey] ?? krigKey} · Incertidumbre σ_K(s₀) (${activeDataset})`}
            basemap={basemap}
            kdeGrid={activeGridPair?.std ?? null}
            palette="inferno"
            coloredPoints={obsOverlay}
          />
        </div>
      </div>

      <div className="card">
        <div className="panel-head-row" style={{ marginBlockEnd: "0.65rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>
              Validación cruzada: apagando valores conocidos de max_pp
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Inspección de errores espaciales (obs − pred) al ocultar observaciones bajo LOOCV, 10-Fold o 5 bloques contiguos.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 460 }}>
            <label className="control-field">
              <span>Protocolo de partición</span>
              <select value={protocol} onChange={(e) => setProtocol(e.target.value as CvProtocolKey)}>
                <option value="loocv">LOOCV (1 píxel apagado a la vez)</option>
                <option value="kfold10">10-Fold aleatorio (10 % apagado)</option>
                <option value="spatial_block5">5-Fold bloques espaciales contiguos</option>
              </select>
            </label>
            <label className="control-field">
              <span>Mapa e histograma z_i</span>
              <select
                value={cvInspectMethod}
                onChange={(e) => setCvInspectMethod(e.target.value as "OK" | "UK_phys")}
              >
                <option value="OK">Kriging Ordinario (OK)</option>
                <option value="UK_phys">Kriging Universal Fisiográfico</option>
              </select>
            </label>
            {foldChoices > 0 ? (
              <label className="control-field">
                <span>Resaltar fold/bloque apagado</span>
                <select
                  value={highlightFold}
                  onChange={(e) => setHighlightFold(Number(e.target.value))}
                >
                  <option value={-1}>Todos los píxeles evaluados</option>
                  {Array.from({ length: foldChoices }, (_, i) => (
                    <option key={i} value={i}>
                      Resaltar {protocol === "kfold10" ? "Pliegue" : "Bloque"} #{i + 1} apagado
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Residuo espacial obs − pred (${METHOD_DISPLAY[cvInspectMethod]} · ${protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "5-Fold Bloques"})`}
            basemap={basemap}
            coloredPoints={holdoutResidualOverlay}
          />
          <div className="stack">
            <CvTournamentChart
              rows={tournamentRows}
              protocolLabel={
                protocol === "loocv"
                  ? "LOOCV"
                  : protocol === "kfold10"
                    ? "10-Fold"
                    : "5-Fold Bloques"
              }
            />
            {scatterSeries.obs.length > 0 ? (
              <ObservedVsPredictedAndZScoreChart
                obs={scatterSeries.obs}
                pred={scatterSeries.pred}
                zScores={scatterSeries.zScores}
                methodLabel={METHOD_DISPLAY[cvInspectMethod]}
              />
            ) : null}
          </div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Torneo completo de validación cruzada ({protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold aleatorio" : "5-Fold bloques espaciales"} · {activeDataset})
        </h3>
        <DataTable
          caption="8 métodos comparados apagando píxeles físicos conocidos de max_pp"
          rows={tournamentRows}
          columns={tourCols}
        />
      </div>

      <div className="card">
        <div className="panel-head-row" style={{ marginBlockEnd: "0.55rem" }}>
          <h3 style={{ margin: 0 }}>
            Análisis de sensibilidad paramétrica en Kriging ({activeDataset})
          </h3>
          <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
            {[
              { id: "ok_models", lbl: "OK: Modelo × k" },
              { id: "ok_pert", lbl: "OK: Pepita × Rango" },
              { id: "sk", lbl: "SK: Media × k" },
              { id: "uk", lbl: "UK: Deriva × Residual × k" },
            ].map((t) => (
              <button
                key={t.id}
                type="button"
                className={`btn ${sensTab === t.id ? "btn-active" : ""}`}
                onClick={() => setSensTab(t.id as SensTabKey)}
              >
                {t.lbl}
              </button>
            ))}
          </div>
        </div>
        {sensTab === "ok_models" ? (
          <DataTable caption="Sensibilidad de OK al modelo variográfico y tamaño de vecindario k" rows={okModelRows} columns={okModelCols} />
        ) : sensTab === "ok_pert" ? (
          <DataTable caption="Sensibilidad de OK ante perturbaciones de pepita C₀ y rango a" rows={okPertRows} columns={okPertCols} />
        ) : sensTab === "sk" ? (
          <DataTable caption="Sensibilidad de Kriging Simple ante la media estacionaria supuesta" rows={skRows} columns={skCols} />
        ) : (
          <DataTable caption="Sensibilidad de Kriging Universal por deriva, variograma residual y vecindad k" rows={ukRows} columns={ukCols} />
        )}
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Síntesis multi-conjunto Tema 3: P1–P6.2
        </h3>
        <DataTable
          caption="Comparación conjunta de variografía, interpolación determinística y ganadores Kriging"
          rows={allDsRows}
          columns={allDsCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap21_kriging_sk_ok_uk} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap21KrigingSystemLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
