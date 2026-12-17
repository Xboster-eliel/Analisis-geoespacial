import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap23Interpretations } from "../content/interpretations";
import {
  interpretGpCvRow,
  interpretGpEquivalenceRow,
  interpretGpcModelRow,
  interpretLgcpModelRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap23Examples } from "../content/workedExamples";
import type {
  ArealExploratoryResponse,
  BasemapData,
  ChapterId,
  DatasetId,
  GpCvRow,
  GpSummaryRow,
  MrdcSubtabId,
  SurfaceGpResponse,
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
import {
  CvTournamentChart,
  ObservedVsPredictedAndZScoreChart,
} from "../components/charts/SurfaceCharts";
import { GpCalibrationAndLgcpCharts } from "../components/charts/GpCharts";
import { Cap23EquivalenceLab } from "../components/methodology/GpMethodologyLabs";

interface Chapter23Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

type CvProtocolKey = "loocv" | "kfold10" | "spatial_block5";

const GP_METHOD_DISPLAY: Record<string, string> = {
  IDW: "IDW Calibrado",
  SK: "Kriging Simple (SK)",
  OK: "Kriging Ordinario (OK)",
  UK_linear: "UK Lineal [1, x, y]",
  UK_phys: "UK Fisiográfico (sin MDE)",
  GP_rbf: "GP RBF (Gaussiano)",
  GP_matern05: "GP Matérn ν=0,5",
  GP_matern15: "GP Matérn ν=1,5",
  GP_matern25: "GP Matérn ν=2,5",
  GP_ard: "GP Matérn ARD 2D",
  GP_phys_ard: "GP Matérn Espacio+Fisiografía ARD",
};

const DICTIONARY_ROWS = [
  { gp: "Kernel k(x, x')", krig: "Variograma γ(h)", desc: "Mide similitud o disimilitud espacial entre pares según h = x − x'", interp: "La covarianza decrece con h exactamente cuando la semivarianza crece hacia la meseta." },
  { gp: "Covarianza C(h) = k(x, x')", krig: "Covariograma C(h) = σ² − γ(h)", desc: "Dualidad algebraica estacionaria de segundo orden", interp: "Garantiza equivalencia exacta entre sistemas matriciales GP y Kriging." },
  { gp: "Length-scale ℓ", krig: "Rango efectivo a", desc: "Escala característica de decaimiento de correlación", interp: "Con rango práctico (95 % de meseta), Gaussiano ↔ RBF cumple a = √6·ℓ y Exponencial ↔ Matérn 0,5 cumple a = 3·ℓ." },
  { gp: "Varianza de señal σ_f²", krig: "Meseta parcial C₁ (Partial Sill)", desc: "Amplitud de variabilidad espacial estructurada", interp: "Controla cuánto varía la superficie latente suave sobre el dominio." },
  { gp: "Varianza de ruido σ_n²", krig: "Efecto pepita C₀ (Nugget)", desc: "Variabilidad no resuelta en distancia cero + error muestral", interp: "Actúa como término de regularización en la diagonal K_y = K_f + σ_n² I." },
  { gp: "Media posterior μ*(s₀)", krig: "Predicción BLUE Ẑ(s₀)", desc: "Esperanza condicional dada la muestra observada", interp: "Con media constante desconocida, μ*(s₀) coincide con OK al épsilon numérico." },
  { gp: "Varianza posterior σ*²(s₀)", krig: "Varianza Kriging σ_K²(s₀)", desc: "Incertidumbre condicional de la estimación", interp: "Crece en áreas poco muestreadas y permite evaluar la métrica probabilística NLPD." },
];

const CORRESPONDENCE_ROWS = [
  { vario: "Gaussiano", kernel: "RBF (Squared Exponential)", prop: "Realizaciones infinitamente diferenciables (C∞)", interp: "Muy suave; útil para tendencias globales pero puede suavizar en exceso picos de tormenta." },
  { vario: "Exponencial", kernel: "Matérn ν = 0,5 (Ornstein–Uhlenbeck)", prop: "Trayectorias continuas pero no diferenciables (C⁰)", interp: "Captura frentes abruptos y gradientes cortos sin suponer suavidad infinita." },
  { vario: "Esférico (aprox.)", kernel: "Matérn ν = 1,5", prop: "Trayectorias una vez diferenciables (C¹)", interp: "Equilibrio realista en precipitación convectiva: suavidad moderada y mejor NLPD." },
  { vario: "Matérn ν = 2,5", kernel: "Matérn ν = 2,5", prop: "Trayectorias dos veces diferenciables (C²)", interp: "Intermedio entre Esférico/Matérn 1,5 y la suavidad extrema del kernel RBF." },
];

export function Chapter23GpKrigingExtensions({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter23Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [protocol, setProtocol] = useState<CvProtocolKey>("loocv");
  const [cvInspectMethod, setCvInspectMethod] = useState<"GP_matern15" | "GP_phys_ard">("GP_matern15");
  const [highlightFold, setHighlightFold] = useState<number>(-1);
  const [gp, setGp] = useState<SurfaceGpResponse | null>(null);
  const [arealExp, setArealExp] = useState<ArealExploratoryResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setGp(null);
    apiClient
      .getSurfaceGp(activeDataset)
      .then((res) => {
        if (!cancelled) setGp(res);
      })
      .catch(() => {});
    apiClient
      .getArealExploratory(activeDataset)
      .then((res) => {
        if (!cancelled) setArealExp(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  useEffect(() => {
    setHighlightFold(-1);
  }, [protocol, activeDataset]);

  const data = gp?.data ?? null;
  const ext = data?.equivalence_and_extensions ?? null;
  const eq = ext?.equivalence ?? null;
  const gpc = ext?.gpc ?? null;
  const lgcp = ext?.lgcp ?? null;

  const holdoutResidualOverlay: ColoredPointsOverlay | null = useMemo(() => {
    if (!ext?.cv_points?.length) return null;
    // [x_km(0), y_km(1), obs(2), n_ev(3), n_tied(4), p_m15_lo(5), z_m15_lo(6), p_pa_lo(7), z_pa_lo(8), p_m15_k10(9), z_m15_k10(10), p_pa_k10(11), z_pa_k10(12), p_m15_b5(13), z_m15_b5(14), p_pa_b5(15), z_pa_b5(16), fold10(17), block5(18)]
    const usePhys = cvInspectMethod === "GP_phys_ard";
    const foldCol = protocol === "kfold10" ? 17 : 18;
    const predCol =
      protocol === "loocv"
        ? usePhys ? 7 : 5
        : protocol === "kfold10"
          ? usePhys ? 11 : 9
          : usePhys ? 15 : 13;
    return {
      valueLabel: `Residuo CV (${GP_METHOD_DISPLAY[cvInspectMethod]} · obs − pred)`,
      unit: "mm/h",
      palette: "diverging",
      radius: 2.7,
      highlightLabel:
        protocol !== "loocv" && highlightFold >= 0
          ? `${protocol === "kfold10" ? "Pliegue" : "Bloque espacial"} #${highlightFold + 1} apagado`
          : undefined,
      points: ext.cv_points.map((r) => ({
        x: r[0],
        y: r[1],
        value: r[2] - r[predCol],
        highlight: protocol !== "loocv" && highlightFold >= 0 ? r[foldCol] === highlightFold : false,
      })),
    };
  }, [ext, cvInspectMethod, protocol, highlightFold]);

  const scatterSeries = useMemo(() => {
    if (!ext?.cv_points?.length) return { obs: [] as number[], pred: [] as number[], zScores: [] as number[] };
    const usePhys = cvInspectMethod === "GP_phys_ard";
    const predCol =
      protocol === "loocv"
        ? usePhys ? 7 : 5
        : protocol === "kfold10"
          ? usePhys ? 11 : 9
          : usePhys ? 15 : 13;
    return {
      obs: ext.cv_points.map((r) => r[2]),
      pred: ext.cv_points.map((r) => r[predCol]),
      zScores: ext.cv_points.map((r) => r[predCol + 1]),
    };
  }, [ext, cvInspectMethod, protocol]);

  const lgcpIntensityOverlay: ArealMapOverlay | null = useMemo(() => {
    const cells = arealExp?.grid_cells;
    if (!cells?.length || !lgcp?.lambda_lgcp?.length) return null;
    return {
      mode: "continuous_viridis",
      valueLabel: "Intensidad esperada LGCP λ̂(s)",
      unit: "eventos/celda",
      polygons: cells.map((c, idx) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id}`,
        rings: c.rings,
        value: lgcp.lambda_lgcp[idx] ?? 0,
        extraText: `Obs: ${lgcp.obs_count[idx] ?? 0} | PPM: ${(lgcp.lambda_ppm[idx] ?? 0).toFixed(1)} | Ẑ=${(lgcp.z_latent[idx] ?? 0).toFixed(2)}`,
      })),
    };
  }, [arealExp, lgcp]);

  const lgcpLatentOverlay: ArealMapOverlay | null = useMemo(() => {
    const cells = arealExp?.grid_cells;
    if (!cells?.length || !lgcp?.z_latent?.length) return null;
    return {
      mode: "continuous_diverging",
      valueLabel: "Campo espacial latente Ẑ(s) (LGCP)",
      unit: "log-razón",
      polygons: cells.map((c, idx) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id}`,
        rings: c.rings,
        value: lgcp.z_latent[idx] ?? 0,
        extraText: `σ_Z = ±${(lgcp.z_std[idx] ?? 0).toFixed(2)} | Obs=${lgcp.obs_count[idx] ?? 0}`,
      })),
    };
  }, [arealExp, lgcp]);

  const tournamentRows: GpCvRow[] = ext?.cv_tournament?.[protocol] ?? [];
  const bestTourRmse = tournamentRows.length ? Math.min(...tournamentRows.map((r) => r.rmse)) : 0;
  const nlpdVals = tournamentRows.map((r) => r.nlpd).filter((v): v is number => v !== null);
  const bestTourNlpd = nlpdVals.length ? Math.min(...nlpdVals) : 0;
  const winTourRow = tournamentRows.length ? [...tournamentRows].sort((a, b) => a.rmse - b.rmse)[0] : null;

  type EqRow = NonNullable<typeof eq>["fixed_param_checks"][number];
  const eqRows: EqRow[] = eq?.fixed_param_checks ?? [];
  const eqCols: ColumnDef<EqRow>[] = [
    { key: "pr", label: "Par comparado", isRowHeader: true, render: (r) => <strong>{r.pair}</strong> },
    { key: "par", label: "Parámetros fijados", render: (r) => r.params_used },
    { key: "dp", label: "máx|Δpred|", align: "right", render: (r) => <strong>{r.max_abs_diff_pred.toExponential(2)}</strong> },
    { key: "ds", label: "máx|Δσ|", align: "right", render: (r) => r.max_abs_diff_std.toExponential(2) },
    { key: "r", label: "Correlación r", align: "right", render: (r) => r.pearson_r.toFixed(6) },
    { key: "interp", label: "Interpretación", isInterpretation: true, render: (r) => interpretGpEquivalenceRow(r) },
  ];

  const tourCols: ColumnDef<GpCvRow>[] = [
    { key: "m", label: "Método", isRowHeader: true, render: (r) => <strong>{GP_METHOD_DISPLAY[r.method] ?? r.method}</strong> },
    { key: "me", label: "ME", align: "right", render: (r) => r.me.toFixed(3) },
    { key: "mae", label: "MAE", align: "right", render: (r) => r.mae.toFixed(3) },
    { key: "rmse", label: "RMSE (mm/h)", align: "right", sortValue: (r) => r.rmse, render: (r) => <strong>{r.rmse.toFixed(3)}</strong> },
    { key: "r2", label: "R² CV", align: "right", render: (r) => r.r2_cv.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    { key: "ci95", label: "IC 95 %", align: "right", render: (r) => (r.ci95_coverage !== null ? `${r.ci95_coverage.toFixed(1)} %` : "—") },
    { key: "nlpd", label: "NLPD", align: "right", sortValue: (r) => r.nlpd ?? 999, render: (r) => (r.nlpd !== null ? r.nlpd.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretGpCvRow(r, bestTourRmse, bestTourNlpd, protocol),
    },
  ];

  type GpcRow = NonNullable<typeof gpc>["cv_comparison"][number];
  const gpcRows: GpcRow[] = gpc?.cv_comparison ?? [];
  const bestGpcAuc = gpcRows.length ? Math.max(...gpcRows.map((r) => r.auc_roc)) : 0;
  const gpcCols: ColumnDef<GpcRow>[] = [
    { key: "m", label: "Clasificador (≥ P75)", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
    { key: "auc", label: "AUC-ROC", align: "right", render: (r) => <strong>{r.auc_roc.toFixed(4)}</strong> },
    { key: "br", label: "Brier Score", align: "right", render: (r) => r.brier_score.toFixed(4) },
    { key: "ll", label: "Log-Loss", align: "right", render: (r) => r.log_loss.toFixed(4) },
    { key: "acc", label: "Exactitud", align: "right", render: (r) => `${(r.accuracy * 100).toFixed(1)} %` },
    { key: "interp", label: "Interpretación", isInterpretation: true, render: (r) => interpretGpcModelRow(r, bestGpcAuc) },
  ];

  type LgcpRow = NonNullable<typeof lgcp>["comparison"][number];
  const lgcpRows: LgcpRow[] = lgcp?.comparison ?? [];
  const lgcpCols: ColumnDef<LgcpRow>[] = [
    { key: "m", label: "Proceso de conteo (775 celdas)", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
    { key: "dev", label: "Devianza", align: "right", render: (r) => r.deviance.toFixed(1) },
    { key: "pr2", label: "Pseudo-R²", align: "right", render: (r) => `${(r.pseudo_r2 * 100).toFixed(1)} %` },
    { key: "phi", label: "Dispersión φ̂", align: "right", render: (r) => <strong>{r.pearson_dispersion.toFixed(3)}</strong> },
    { key: "mor", label: "Moran I resid.", align: "right", render: (r) => <strong>{r.moran_i_resid.toFixed(4)}</strong> },
    { key: "ll", label: "Log-Verosim.", align: "right", render: (r) => r.log_lik.toFixed(1) },
    { key: "interp", label: "Interpretación", isInterpretation: true, render: (r) => interpretLgcpModelRow(r) },
  ];

  const allDsRows: GpSummaryRow[] = gp?.all_datasets_summary ?? [];
  const allDsCols: ColumnDef<GpSummaryRow>[] = [
    { key: "ds", label: "Conjunto", isRowHeader: true, render: (r) => <strong>{r.dataset}</strong> },
    { key: "eq", label: "máx|Δpred| GP↔OK", align: "right", render: (r) => r.equiv_ok_max_diff.toExponential(2) },
    { key: "wlo", label: "Ganador LOOCV", render: (r) => `${GP_METHOD_DISPLAY[r.tournament_win_loocv] ?? r.tournament_win_loocv} (${r.tournament_win_loocv_rmse.toFixed(3)})` },
    { key: "wb5", label: "Ganador Bloques-5", render: (r) => `${GP_METHOD_DISPLAY[r.tournament_win_block5] ?? r.tournament_win_block5} (${r.tournament_win_block5_rmse.toFixed(3)})` },
    { key: "auc", label: "GPC AUC", align: "right", render: (r) => r.gpc_auc.toFixed(3) },
    { key: "phi", label: "φ̂ PPM → LGCP", render: (r) => `${r.lgcp_disp_ppm.toFixed(2)} → ${r.lgcp_disp_gp.toFixed(2)}` },
    { key: "mor", label: "Moran PPM → LGCP", render: (r) => `${r.lgcp_moran_ppm.toFixed(3)} → ${r.lgcp_moran_gp.toFixed(3)}` },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) =>
        `En ${r.dataset}, GP↔OK coincide a ${r.equiv_ok_max_diff.toExponential(1)}; GPC logra AUC = ${r.gpc_auc.toFixed(3)} y LGCP reduce Moran residual de ${r.lgcp_moran_ppm.toFixed(3)} a ${r.lgcp_moran_gp.toFixed(3)}.`,
    },
  ];

  const dictCols: ColumnDef<(typeof DICTIONARY_ROWS)[number]>[] = [
    { key: "gp", label: "Concepto en Procesos Gaussianos", isRowHeader: true, render: (r) => <strong>{r.gp}</strong> },
    { key: "kr", label: "Concepto en Kriging", render: (r) => <strong>{r.krig}</strong> },
    { key: "d", label: "Significado matemático", render: (r) => r.desc },
    { key: "interp", label: "Interpretación", isInterpretation: true, render: (r) => r.interp },
  ];

  const corrCols: ColumnDef<(typeof CORRESPONDENCE_ROWS)[number]>[] = [
    { key: "v", label: "Variograma geoestadístico", isRowHeader: true, render: (r) => <strong>{r.vario}</strong> },
    { key: "k", label: "Kernel GP equivalente", render: (r) => <strong>{r.kernel}</strong> },
    { key: "p", label: "Diferenciabilidad", render: (r) => r.prop },
    { key: "interp", label: "Interpretación", isInterpretation: true, render: (r) => r.interp },
  ];

  const foldChoices = protocol === "kfold10" ? 10 : protocol === "spatial_block5" ? 5 : 0;
  const copy = CHAPTERS_COPY.cap23_gp_kriging_ext;
  const interp = buildCap23Interpretations(activeDataset, gp, protocol);
  const worked = buildCap23Examples(activeDataset, gp, protocol);

  const methodologyExtra = (
    <div className="stack">
      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Diccionario de equivalencia GP ↔ Kriging (15_GP §Tabla 2)</h3>
        <DataTable caption="Traducción exacta entre vocabulario bayesiano y geoestadística" rows={DICTIONARY_ROWS} columns={dictCols} />
      </div>
      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Correspondencia entre modelos de variograma y kernels (15_GP §Tabla 3)</h3>
        <DataTable caption="Suavidad funcional equivalente entre ambas familias" rows={CORRESPONDENCE_ROWS} columns={corrCols} />
      </div>
      <Cap23EquivalenceLab />
    </div>
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis GP ↔ Kriging, torneo unificado y Laplace GPC/LGCP ({activeDataset})</h2>
      <ul className="plain-list">
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const resultsContent = (
    <div className="stack">
      {/* A. Exact GP <-> Kriging Equivalence & Operational Contrast */}
      <div className="card">
        <h2 style={{ margin: "0 0 0.45rem" }}>
          A · Demostración empírica de equivalencia exacta GP ↔ Kriging y contraste LML vs. WLS ({activeDataset})
        </h2>
        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Identidad fijada GP ↔ OK"
            value={eqRows[1] ? eqRows[1].max_abs_diff_pred.toExponential(2) : "—"}
            unit="mm/h máx|Δpred|"
            note={eqRows[1] ? `r = ${eqRows[1].pearson_r.toFixed(6)} bajo mismos (C₀, C₁, a)` : ""}
          />
          <KpiCard
            label="Diferencia LML vs. WLS en W"
            value={eq ? `${eq.operational_contrast.grid_mean_abs_diff.toFixed(3)} mm/h` : "—"}
            unit={eq ? `r espacial = ${eq.operational_contrast.grid_pearson_r.toFixed(4)}` : ""}
            note={eq ? `${eq.operational_contrast.gp_best_spec} (LML) vs. OK ${eq.operational_contrast.ok_vario_model} (WLS)` : ""}
          />
          <KpiCard
            label={`Ganador Torneo (${protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "Bloques-5"})`}
            value={winTourRow ? GP_METHOD_DISPLAY[winTourRow.method] ?? winTourRow.method : "—"}
            unit={winTourRow ? `RMSE = ${winTourRow.rmse.toFixed(3)} · NLPD = ${winTourRow.nlpd?.toFixed(3) ?? "—"}` : ""}
            note="Comparación justa entre 11 estimadores sobre mismos pliegues."
          />
          <KpiCard
            label="LGCP reducción Moran residual"
            value={lgcpRows.length >= 2 ? `${lgcpRows[0].moran_i_resid.toFixed(3)} → ${lgcpRows[1].moran_i_resid.toFixed(3)}` : "—"}
            unit={lgcpRows.length >= 2 ? `φ̂: ${lgcpRows[0].pearson_dispersion.toFixed(2)} → ${lgcpRows[1].pearson_dispersion.toFixed(2)}` : ""}
            note="Efecto del campo latente Z(s) sobre las 775 celdas de 20×20 km."
          />
        </div>

        <div className="panel-grid-asymmetric">
          <div className="card" style={{ margin: 0 }}>
            <h3 style={{ margin: "0 0 0.45rem" }}>Verificación algebraica a parámetros fijados</h3>
            <DataTable caption="Igualdad numérica GP vs. SK/OK compartiendo parámetros de variograma" rows={eqRows} columns={eqCols} />
          </div>
          <SpatialMapCanvas
            title={`Diferencia operacional GP (${eq?.operational_contrast.gp_best_spec ?? "LML"}) − OK (${eq?.operational_contrast.ok_vario_model ?? "WLS"})`}
            basemap={basemap}
            kdeGrid={eq?.diff_grid ?? null}
            palette="viridis"
          />
        </div>
      </div>

      {/* B. Unified 11-Method CV Tournament */}
      <div className="card">
        <div className="panel-head-row" style={{ marginBlockEnd: "0.65rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>
              B · Gran torneo unificado de validación cruzada: Kriging vs. GP ({activeDataset})
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Evaluado sobre los mismos pliegues exactos del Capítulo 21, incorporando densidad predictiva logarítmica negativa (NLPD).
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 460 }}>
            <label className="control-field">
              <span>Protocolo de validación</span>
              <select value={protocol} onChange={(e) => setProtocol(e.target.value as CvProtocolKey)}>
                <option value="loocv">LOOCV (exacto Rasmussen–Williams)</option>
                <option value="kfold10">10-Fold aleatorio (10 % apagado)</option>
                <option value="spatial_block5">5-Fold bloques espaciales (reajuste in-fold)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Modelo inspeccionado en mapa</span>
              <select
                value={cvInspectMethod}
                onChange={(e) => setCvInspectMethod(e.target.value as "GP_matern15" | "GP_phys_ard")}
              >
                <option value="GP_matern15">GP Matérn ν=1,5</option>
                <option value="GP_phys_ard">GP Espacio + Fisiografía ARD</option>
              </select>
            </label>
            {foldChoices > 0 ? (
              <label className="control-field">
                <span>Resaltar pliegue/bloque</span>
                <select value={highlightFold} onChange={(e) => setHighlightFold(Number(e.target.value))}>
                  <option value={-1}>Todos los píxeles evaluados</option>
                  {Array.from({ length: foldChoices }, (_, i) => (
                    <option key={i} value={i}>
                      Resaltar {protocol === "kfold10" ? "Pliegue" : "Bloque"} #{i + 1}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
        </div>

        <div className="panel-grid-2" style={{ marginBlockEnd: "0.85rem" }}>
          <SpatialMapCanvas
            title={`Residuo CV obs − pred (${GP_METHOD_DISPLAY[cvInspectMethod]} · ${protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "Bloques-5"})`}
            basemap={basemap}
            coloredPoints={holdoutResidualOverlay}
          />
          <div className="stack">
            <CvTournamentChart
              rows={tournamentRows}
              protocolLabel={protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "5-Fold Bloques"}
            />
            {scatterSeries.obs.length > 0 ? (
              <ObservedVsPredictedAndZScoreChart
                obs={scatterSeries.obs}
                pred={scatterSeries.pred}
                zScores={scatterSeries.zScores}
                methodLabel={GP_METHOD_DISPLAY[cvInspectMethod]}
              />
            ) : null}
          </div>
        </div>

        <DataTable
          caption="Métricas de exactitud y calibración probabilística (incluye NLPD) para 11 estimadores"
          rows={tournamentRows}
          columns={tourCols}
        />
      </div>

      {/* C. Laplace Extensions: GPC & LGCP */}
      <div className="card">
        <h2 style={{ margin: "0 0 0.45rem" }}>
          C · De regresión a filtros no gaussianos de Laplace: GPC (Bernoulli ≥ P75) y LGCP (Poisson 775 celdas)
        </h2>
        <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
          Probabilidad posterior de excedencia extrema P_max ≥ {gpc ? gpc.p75_threshold_mmh.toFixed(1) : "—"} mm/h (GPC) y proceso de Cox doblemente estocástico λ(s) = A(s) exp(Xβ + Z(s)) sobre la malla regular (LGCP).
        </p>

        <div className="panel-grid-2" style={{ marginBlockEnd: "0.85rem" }}>
          <SpatialMapCanvas
            title={`GPC Laplace · Probabilidad posterior P(P_max ≥ P75) (${activeDataset})`}
            basemap={basemap}
            kdeGrid={gpc?.prob_grid ?? null}
            palette="viridis"
          />
          <SpatialMapCanvas
            title={`GPC Laplace · Entropía predictiva H(p̂) [bits] (${activeDataset})`}
            basemap={basemap}
            kdeGrid={gpc?.entropy_grid ?? null}
            palette="inferno"
          />
        </div>

        <div className="panel-grid-2" style={{ marginBlockEnd: "0.85rem" }}>
          <SpatialMapCanvas
            title={`LGCP Laplace (775 celdas) · Intensidad esperada λ̂(s) (${activeDataset})`}
            basemap={basemap}
            arealOverlay={lgcpIntensityOverlay}
          />
          <SpatialMapCanvas
            title={`LGCP Laplace (775 celdas) · Campo espacial latente Ẑ(s) (${activeDataset})`}
            basemap={basemap}
            arealOverlay={lgcpLatentOverlay}
          />
        </div>

        {gpc?.calibration_bins?.length && lgcpRows.length ? (
          <div style={{ marginBlockEnd: "0.85rem" }}>
            <GpCalibrationAndLgcpCharts
              calBins={gpc.calibration_bins}
              lgcpRows={lgcpRows}
              datasetLabel={activeDataset}
            />
          </div>
        ) : null}

        <div className="panel-grid-2">
          <DataTable
            caption="Clasificación GPC (Laplace) vs. GLM Logístico en 5-Fold estratificado"
            rows={gpcRows}
            columns={gpcCols}
          />
          <DataTable
            caption="Conteos en 775 celdas: Poisson PPM determinístico vs. LGCP con campo latente Z(s)"
            rows={lgcpRows}
            columns={lgcpCols}
          />
        </div>
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Síntesis multi-conjunto: Equivalencia GP↔OK, Torneo CV, GPC y LGCP (P1–P6.2)
        </h3>
        <DataTable
          caption="Comparación integrada de los siete subconjuntos del catálogo"
          rows={allDsRows}
          columns={allDsCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap23_gp_equiv_ext} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={methodologyExtra}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
