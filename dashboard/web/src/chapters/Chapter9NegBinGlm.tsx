import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20NbInterpretations, buildCap9Interpretations } from "../content/interpretations";
import {
  interpretCountCoefRow,
  interpretPoisVsNbRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20NbExamples, buildCap9Examples } from "../content/workedExamples";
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
  CountPmfComparisonChart,
  ForestEffectChart,
  MeanVarianceChart,
} from "../components/charts/GlmCharts";
import { Cap9NegBinLab } from "../components/methodology/GlmMethodologyLabs";

interface Chapter9NegBinGlmProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  domain?: GlmDomain;
}

export function Chapter9NegBinGlm({
  basemap,
  activeDataset,
  onSelectChapter,
  domain = "point",
}: Chapter9NegBinGlmProps) {
  const isAreal = domain === "areal";
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [regimeKey, setRegimeKey] = useState<"total" | "extremos_p90">("total");
  const [glm, setGlm] = useState<GlmModelsResponse | null>(null);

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

  const nb =
    glm?.data?.negbin?.regimes?.[regimeKey] ??
    glm?.data?.negbin?.regimes?.["total"] ??
    null;

  const predOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !nb) return null;
    const grid = glm.grid_cells;
    const pred = nb.cell_maps.pred;
    const obs = nb.cell_maps.obs;
    const maxV = pred.length ? Math.max(...pred, 1) : 1;
    const mapUnit = isAreal
      ? regimeKey === "total"
        ? "másc./celda"
        : "exc. P90/celda"
      : "ev/celda";
    return {
      palette: "viridis",
      valueLabel: "Ŷ Bin. Neg.",
      unit: mapUnit,
      minVal: 0,
      maxVal: maxV,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: pred[i] ?? 0,
        label: `Obs = ${obs[i]} vs. Pred NB = ${(pred[i] ?? 0).toFixed(2)}`,
        extra: `A = ${c.area_km2.toFixed(0)} km²`,
      })),
    };
  }, [glm, nb]);

  const diffOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !nb) return null;
    const grid = glm.grid_cells;
    const diff = nb.cell_maps.diff;
    const obs = nb.cell_maps.obs;
    const maxAbs = diff.length ? Math.max(...diff.map((d) => Math.abs(d)), 1) : 1;
    const mapUnit = isAreal
      ? regimeKey === "total"
        ? "másc./celda"
        : "exc. P90/celda"
      : "ev/celda";
    return {
      palette: "diverging",
      valueLabel: "Dif. NB (Y − μ̂)",
      unit: mapUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: diff[i] ?? 0,
        label: `Obs = ${obs[i]} · Dif = ${(diff[i] ?? 0).toFixed(2)}`,
      })),
    };
  }, [glm, nb]);

  const compCols = useMemo<
    ColumnDef<NonNullable<typeof nb>["poisson_vs_nb_table"][number]>[]
  >(() => {
    const poisAic = nb?.poisson_vs_nb_table?.[0]?.aic ?? 0;
    return [
      { key: "model", label: "Modelo de conteo", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
      { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
      { key: "bic", label: "BIC", align: "right", render: (r) => r.bic.toFixed(1) },
      { key: "dispersion_param", label: "Dispersión", render: (r) => r.dispersion_param },
      { key: "pred_zeros", label: "Ceros predichos", align: "right", render: (r) => `${r.pred_zeros.toFixed(1)} / ${r.obs_zeros}` },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretPoisVsNbRow(r, poisAic),
      },
    ];
  }, [nb]);

  const coefCols = useMemo<
    ColumnDef<NonNullable<typeof nb>["coefficients"][number]>[]
  >(
    () => [
      { key: "label", label: "Predictor geográfico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
      { key: "beta", label: "β", align: "right", render: (r) => r.beta.toFixed(4) },
      { key: "se", label: "SE (NB)", align: "right", render: (r) => r.se.toFixed(4) },
      { key: "poisson_se", label: "SE (Pois)", align: "right", render: (r) => r.poisson_se.toFixed(4) },
      { key: "se_ratio_nb_vs_pois", label: "SE NB/Pois", align: "right", render: (r) => <strong>{r.se_ratio_nb_vs_pois.toFixed(2)}×</strong> },
      { key: "irr", label: "IRR", align: "right", render: (r) => r.irr.toFixed(3) },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretCountCoefRow(r),
      },
    ],
    []
  );

  const interp = useMemo(
    () =>
      isAreal
        ? buildCap20NbInterpretations(activeDataset, glm, regimeKey)
        : buildCap9Interpretations(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );
  const example = useMemo(
    () =>
      isAreal
        ? buildCap20NbExamples(activeDataset, glm, regimeKey)
        : buildCap9Examples(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );

  const s = nb?.summary;

  const resultsSummary = (
    <div className="card">
      <h2>
        {isAreal
          ? `Síntesis Binomial Negativa NB2 areal · geometry (${activeDataset})`
          : `Síntesis Binomial Negativa NB2 (${activeDataset})`}
      </h2>
      <ul style={{ margin: 0, paddingInlineStart: "1.2rem", display: "grid", gap: "0.45rem" }}>
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const resultsContent = (
    <div className="stack">
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              {isAreal
                ? `Regresión Binomial Negativa areal (NB2 · geometry) para sobredispersión (${activeDataset})`
                : `Regresión Binomial Negativa (NB2) para sobredispersión (${activeDataset})`}
            </h2>
            <p className="kpi-note">
              {nb?.label ?? "Modelo NB2 con offset log(A_i) y parámetro α estimado por máxima verosimilitud."}
            </p>
          </div>
          <label className="control-field">
            <span>Conteo analizado</span>
            <select
              value={regimeKey}
              onChange={(e) => setRegimeKey(e.target.value as "total" | "extremos_p90")}
            >
              <option value="total">
                {isAreal
                  ? "Intersecciones totales de máscaras poligonales (mask_hits)"
                  : "Conteo total de eventos en la celda"}
              </option>
              <option value="extremos_p90">
                {isAreal
                  ? "Excedencia discreta extrema P90 sobre mediana"
                  : "Conteo de tormentas extremas (max_pp ≥ P90)"}
              </option>
            </select>
          </label>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label="Sobredispersión α (θ = 1/α)"
            value={s ? s.alpha.toFixed(4) : "—"}
            note={s ? `θ = ${s.theta.toFixed(2)} · SE(α) = ${s.alpha_se.toFixed(4)}` : undefined}
          />
          <KpiCard
            label="Ganancia ΔAIC frente a Poisson"
            value={s ? s.delta_aic_vs_poisson.toFixed(1) : "—"}
            note={s ? `Prueba LR = ${s.lr_stat_vs_poisson.toFixed(1)} (p < 0,0001)` : undefined}
          />
          <KpiCard
            label="Corrección media de SE"
            value={s ? `${s.mean_se_inflation_vs_poisson.toFixed(2)}×` : "—"}
            note="Relación entre el error estándar realista NB2 y el de Poisson."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Mapa de frecuencia predicha Binomial Negativa (${activeDataset})`}
            basemap={basemap}
            glmCells={predOverlay}
          />
          <SpatialMapCanvas
            title={`Mapa de diferencia (Real − Predicción Binomial Negativa · ${activeDataset})`}
            basemap={basemap}
            glmCells={diffOverlay}
          />
        </div>

        {nb ? (
          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <MeanVarianceChart
              title={`Curva cuadrática Media–Varianza NB2 vs. recta Poisson (${activeDataset})`}
              bins={nb.mean_var_bins}
              showNbCurve
            />
            <ForestEffectChart
              title={`Razones de Tasas IRR Binomial Negativa (${activeDataset})`}
              ratioLabel="Razón de Tasas (IRR)"
              items={nb.coefficients.map((c) => ({
                label: c.label,
                ratio: c.irr,
                lo: c.irr_ci_lo,
                hi: c.irr_ci_hi,
                pValue: c.p_value,
              }))}
            />
          </div>
        ) : null}

        {nb ? (
          <div style={{ marginBlockStart: "1rem" }}>
            <CountPmfComparisonChart
              title={`Ajuste de colas y masa en k = 0: Observado vs. Poisson vs. Binomial Negativa (${activeDataset})`}
              counts={nb.cell_maps.obs}
              dispersionAlpha={nb.summary.alpha}
              showNbCurve
              domain={domain}
            />
          </div>
        ) : null}

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación directa Poisson vs. Binomial Negativa (${activeDataset})`}
            rows={nb?.poisson_vs_nb_table ?? []}
            columns={compCols}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Coeficientes NB2 y corrección de errores estándar frente a Poisson (${activeDataset})`}
            rows={nb?.coefficients ?? []}
            columns={coefCols}
          />
        </div>

        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...(isAreal ? TOPIC_FORMULAS.cap20_negbin : TOPIC_FORMULAS.cap9_negbin)}
            workedExample={example}
            compact
          />
        </div>

        <div className="interpretation-box">
          <strong>{isAreal ? `Lectura Binomial Negativa areal (${activeDataset}):` : `Lectura Binomial Negativa (${activeDataset}):`}</strong> {interp.mainReading}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={isAreal ? CHAPTERS_COPY.cap20_nb : CHAPTERS_COPY.cap9}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap9NegBinLab domain={domain} />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
