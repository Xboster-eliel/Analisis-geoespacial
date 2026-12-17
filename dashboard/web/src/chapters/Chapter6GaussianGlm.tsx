import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20GaussInterpretations, buildCap6Interpretations } from "../content/interpretations";
import {
  interpretGlmSpecRow,
  interpretOlsCoefRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20GaussExamples, buildCap6Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  GlmDomain,
  GlmModelsResponse,
  MrdcSubtabId,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type GlmMapOverlay,
} from "../components/charts/SpatialMapCanvas";
import {
  GaussianDistributionChart,
  ObsVsPredScatterChart,
  ResidualDiagnosticsGrid,
} from "../components/charts/GlmCharts";
import { Cap6GaussianLab } from "../components/methodology/GlmMethodologyLabs";

interface Chapter6GaussianGlmProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  domain?: GlmDomain;
}

export function Chapter6GaussianGlm({
  basemap,
  activeDataset,
  onSelectChapter,
  domain = "point",
}: Chapter6GaussianGlmProps) {
  const isAreal = domain === "areal";
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_count" | "raw_count" | "mean_max_pp">(
    "log_count"
  );
  const [activeCov, setActiveCov] = useState<string>("area_km2");
  const [glm, setGlm] = useState<GlmModelsResponse | null>(null);

  const respUnit =
    respKey === "mean_max_pp"
      ? "mm/h"
      : respKey === "raw_count"
        ? isAreal
          ? "cob. eq."
          : "ev."
        : isAreal
          ? "ln(cob.+1)"
          : "log(Y+1)";

  useEffect(() => {
    let cancelled = false;
    setGlm(null);
    const req = isAreal
      ? apiClient.getArealGlmModels(activeDataset)
      : apiClient.getGlmModels(activeDataset);
    req
      .then((res) => {
        if (!cancelled) setGlm(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset, isAreal]);

  const activeResp =
    glm?.data?.gaussian?.responses?.[respKey] ??
    glm?.data?.gaussian?.responses?.["log_count"] ??
    null;

  const predOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !activeResp) return null;
    const grid = glm.grid_cells;
    const pred = activeResp.cell_maps.pred;
    const obs = activeResp.cell_maps.obs;
    const idxs = activeResp.cell_indices;
    const minV = pred.length ? Math.min(...pred) : 0;
    const maxV = pred.length ? Math.max(...pred) : 1;
    return {
      palette: "viridis",
      valueLabel: "Ŷ OLS",
      unit: respUnit,
      minVal: minV,
      maxVal: maxV,
      cells: idxs.map((gi, k) => ({
        cell_id: grid[gi].cell_id,
        rings: grid[gi].rings,
        value: pred[k],
        label: `Obs: ${obs[k].toFixed(2)}`,
        extra: `A = ${grid[gi].area_km2.toFixed(0)} km²`,
      })),
    };
  }, [glm, activeResp, respKey]);

  const residOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !activeResp) return null;
    const grid = glm.grid_cells;
    const resid = activeResp.cell_maps.resid;
    const obs = activeResp.cell_maps.obs;
    const idxs = activeResp.cell_indices;
    const maxAbs = resid.length
      ? Math.max(...resid.map((v) => Math.abs(v)), 0.1)
      : 1;
    return {
      palette: "diverging",
      valueLabel: "Residuo (Y − Ŷ)",
      unit: respUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      cells: idxs.map((gi, k) => ({
        cell_id: grid[gi].cell_id,
        rings: grid[gi].rings,
        value: resid[k],
        label: `Obs: ${obs[k].toFixed(2)}`,
        extra: resid[k] >= 0 ? "Subestimado por OLS" : "Sobreestimado por OLS",
      })),
    };
  }, [glm, activeResp]);

  const specCols = useMemo<
    ColumnDef<NonNullable<typeof activeResp>["specs"][number]>[]
  >(() => {
    const nullAic = activeResp?.specs?.[0]?.aic ?? 0;
    return [
      { key: "spec", label: "Especificación OLS", isRowHeader: true, render: (r) => <strong>{r.spec}</strong> },
      { key: "r2", label: "R²", align: "right", render: (r) => r.r2.toFixed(4) },
      { key: "adj_r2", label: "R² aj.", align: "right", render: (r) => r.adj_r2.toFixed(4) },
      { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
      { key: "rmse", label: "RMSE", align: "right", render: (r) => r.rmse.toFixed(3) },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretGlmSpecRow(r, nullAic),
      },
    ];
  }, [activeResp]);

  const coefCols = useMemo<
    ColumnDef<NonNullable<typeof activeResp>["coefficients"][number]>[]
  >(
    () => [
      { key: "label", label: "Predictor geográfico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
      { key: "beta", label: "β", align: "right", render: (r) => r.beta.toFixed(4) },
      { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
      { key: "t_stat", label: "t", align: "right", render: (r) => r.t_stat.toFixed(2) },
      {
        key: "p_value",
        label: "p",
        align: "right",
        render: (r) => (r.p_value < 1e-4 ? "< 0,0001" : r.p_value.toFixed(4)),
      },
      {
        key: "vif",
        label: "VIF",
        align: "right",
        render: (r) => (r.vif !== null ? r.vif.toFixed(2) : "—"),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretOlsCoefRow(r),
      },
    ],
    []
  );

  const interp = useMemo(
    () =>
      isAreal
        ? buildCap20GaussInterpretations(activeDataset, glm, respKey)
        : buildCap6Interpretations(activeDataset, glm, respKey),
    [activeDataset, glm, respKey, isAreal]
  );
  const example = useMemo(
    () =>
      isAreal
        ? buildCap20GaussExamples(activeDataset, glm, respKey)
        : buildCap6Examples(activeDataset, glm, respKey),
    [activeDataset, glm, respKey, isAreal]
  );

  const resultsSummary = (
    <div className="card">
      <h2>
        {isAreal
          ? `Síntesis de regresión lineal Gaussiana areal OLS · geometry (${activeDataset})`
          : `Síntesis de regresión lineal Gaussiana OLS (${activeDataset})`}
      </h2>
      <ul style={{ margin: 0, paddingInlineStart: "1.2rem", display: "grid", gap: "0.45rem" }}>
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const diag = activeResp?.diagnostics;

  const resultsContent = (
    <div className="stack">
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              {isAreal
                ? `Regresión lineal Gaussiana areal (OLS · geometry) sobre malla 20 × 20 km (${activeDataset})`
                : `Regresión lineal Gaussiana (OLS) sobre malla 20 × 20 km (${activeDataset})`}
            </h2>
            <p className="kpi-note">
              {isAreal
                ? "Ajuste continuo por mínimos cuadrados sobre 775 celdas válidas en W (EPSG:9377) derivadas de superposición poligonal de máscaras geometry."
                : "Ajuste continuo por mínimos cuadrados sobre 775 celdas válidas en W (EPSG:9377) con covariables estandarizadas."}
            </p>
          </div>
          <label className="control-field">
            <span>Variable respuesta (Y)</span>
            <select
              value={respKey}
              onChange={(e) =>
                setRespKey(e.target.value as "log_count" | "raw_count" | "mean_max_pp")
              }
            >
              <option value="log_count">
                {isAreal ? "log(Cobertura areal + 1) · escala log-lineal" : "log(Conteo + 1) · escala log-lineal"}
              </option>
              <option value="raw_count">
                {isAreal ? "Cobertura areal equivalente de máscaras (geometry)" : "Conteo bruto Y (eventos/celda)"}
              </option>
              <option value="mean_max_pp">
                {isAreal ? "Intensidad máxima media ponderada por área (mm/h)" : "Intensidad media max_pp (mm/h)"}
              </option>
            </select>
          </label>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label="R² ajustado (modelo completo)"
            value={diag ? diag.adj_r2.toFixed(4) : "—"}
            note={diag ? `R² sin ajustar = ${diag.r2.toFixed(4)}` : undefined}
          />
          <KpiCard
            label="AIC / RMSE"
            value={diag ? diag.aic.toFixed(1) : "—"}
            note={diag ? `RMSE = ${diag.rmse.toFixed(3)} · MAE = ${diag.mae.toFixed(3)}` : undefined}
          />
          <KpiCard
            label="Normalidad Shapiro–Wilk (W)"
            value={diag ? diag.shapiro_w.toFixed(4) : "—"}
            note={diag ? `p = ${diag.shapiro_p < 1e-4 ? "< 0,0001" : diag.shapiro_p.toFixed(4)}` : undefined}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Predicción espacial OLS · ${activeResp?.label ?? respKey}`}
            basemap={basemap}
            glmCells={predOverlay}
          />
          <SpatialMapCanvas
            title={`Mapa de residuos OLS (Observado − Predicho · ${activeDataset})`}
            basemap={basemap}
            glmCells={residOverlay}
          />
        </div>

        {diag && activeResp ? (
          <>
            <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
              <GaussianDistributionChart
                title={`Histograma empírico vs. ajuste Normal N(μ, σ²) (${activeDataset})`}
                values={activeResp.cell_maps.obs}
                unit={respUnit}
                varLabel={activeResp.label}
              />
              <ObsVsPredScatterChart
                title={`Observado vs. Predicho OLS (${activeDataset})`}
                points={diag.obs_vs_pred}
                xLabel={`Observado (${respUnit})`}
                yLabel={`Predicho Ŷ (${respUnit})`}
                subtitle="La diagonal punteada indica coincidencia perfecta Y = Ŷ."
              />
            </div>
            <div style={{ marginBlockStart: "1rem" }}>
              <ResidualDiagnosticsGrid
                qqPoints={diag.qq_points}
                residVsCovs={diag.resid_vs_covs}
                activeCov={activeCov}
                onSelectCov={setActiveCov}
              />
            </div>
          </>
        ) : null}

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación progresiva de especificaciones OLS (${activeDataset})`}
            rows={activeResp?.specs ?? []}
            columns={specCols}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Coeficientes estimados y colinealidad VIF (${activeDataset})`}
            rows={activeResp?.coefficients ?? []}
            columns={coefCols}
          />
        </div>

        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...(isAreal ? TOPIC_FORMULAS.cap20_ols : TOPIC_FORMULAS.cap6_ols)}
            workedExample={example}
            compact
          />
        </div>

        <div className="interpretation-box">
          <strong>{isAreal ? `Lectura Gaussiana areal (${activeDataset}):` : `Lectura Gaussiana (${activeDataset}):`}</strong> {interp.mainReading}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={isAreal ? CHAPTERS_COPY.cap20_gauss : CHAPTERS_COPY.cap6}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap6GaussianLab domain={domain} />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
