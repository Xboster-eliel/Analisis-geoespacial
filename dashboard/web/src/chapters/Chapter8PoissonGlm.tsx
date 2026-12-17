import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20PoisInterpretations, buildCap8Interpretations } from "../content/interpretations";
import {
  interpretCountCoefRow,
  interpretPoissonSpecRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20PoisExamples, buildCap8Examples } from "../content/workedExamples";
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
  LinkComparisonChart,
  MeanVarianceChart,
} from "../components/charts/GlmCharts";
import { Cap8PoissonLab } from "../components/methodology/GlmMethodologyLabs";

interface Chapter8PoissonGlmProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  domain?: GlmDomain;
}

export function Chapter8PoissonGlm({
  basemap,
  activeDataset,
  onSelectChapter,
  domain = "point",
}: Chapter8PoissonGlmProps) {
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

  const reg =
    glm?.data?.poisson?.regimes?.[regimeKey] ??
    glm?.data?.poisson?.regimes?.["total"] ??
    null;

  const predOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !reg) return null;
    const grid = glm.grid_cells;
    const pred = reg.cell_maps.pred;
    const obs = reg.cell_maps.obs;
    const maxV = pred.length ? Math.max(...pred, 1) : 1;
    const mapUnit = isAreal
      ? regimeKey === "total"
        ? "másc./celda"
        : "exc. P90/celda"
      : "ev/celda";
    return {
      palette: "viridis",
      valueLabel: "Ŷ Poisson",
      unit: mapUnit,
      minVal: 0,
      maxVal: maxV,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: pred[i] ?? 0,
        label: `Obs = ${obs[i]} vs. Pred = ${(pred[i] ?? 0).toFixed(2)}`,
        extra: `A = ${c.area_km2.toFixed(0)} km²`,
      })),
    };
  }, [glm, reg]);

  const diffOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !reg) return null;
    const grid = glm.grid_cells;
    const diff = reg.cell_maps.diff;
    const obs = reg.cell_maps.obs;
    const maxAbs = diff.length ? Math.max(...diff.map((d) => Math.abs(d)), 1) : 1;
    const mapUnit = isAreal
      ? regimeKey === "total"
        ? "másc./celda"
        : "exc. P90/celda"
      : "ev/celda";
    return {
      palette: "diverging",
      valueLabel: "Diferencia (Y − μ̂)",
      unit: mapUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: diff[i] ?? 0,
        label: `Obs = ${obs[i]} · Dif = ${(diff[i] ?? 0).toFixed(2)}`,
        extra: (diff[i] ?? 0) >= 0 ? "Exceso observado sobre Poisson" : "Sobrepredicción Poisson",
      })),
    };
  }, [glm, reg]);

  const specCols = useMemo<
    ColumnDef<NonNullable<typeof reg>["specs"][number]>[]
  >(() => {
    const fullAic = reg?.specs?.[reg.specs.length - 1]?.aic ?? 0;
    return [
      { key: "spec", label: "Función de enlace / offset", isRowHeader: true, render: (r) => <strong>{r.spec}</strong> },
      { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
      { key: "deviance", label: "Devianza", align: "right", render: (r) => r.deviance.toFixed(1) },
      { key: "pearson_disp", label: "Dispersión φ̂", align: "right", render: (r) => r.pearson_disp.toFixed(2) },
      { key: "min_pred", label: "Mín. predicho", align: "right", render: (r) => r.min_pred.toFixed(2) },
      {
        key: "n_negative_preds",
        label: "Pred. negativas",
        align: "right",
        render: (r) => r.n_negative_preds.toLocaleString("es-CO"),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretPoissonSpecRow(r, fullAic, isAreal ? "máscaras" : "eventos"),
      },
    ];
  }, [reg, isAreal]);

  const coefCols = useMemo<
    ColumnDef<NonNullable<typeof reg>["coefficients"][number]>[]
  >(
    () => [
      { key: "label", label: "Predictor geográfico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
      { key: "beta", label: "β", align: "right", render: (r) => r.beta.toFixed(4) },
      { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
      { key: "z_stat", label: "z", align: "right", render: (r) => r.z_stat.toFixed(2) },
      {
        key: "p_value",
        label: "p",
        align: "right",
        render: (r) => (r.p_value < 1e-4 ? "< 0,0001" : r.p_value.toFixed(4)),
      },
      { key: "irr", label: "IRR = exp(β)", align: "right", render: (r) => <strong>{r.irr.toFixed(3)}</strong> },
      {
        key: "ci",
        label: "IC 95 % IRR",
        align: "right",
        render: (r) => `[${r.irr_ci_lo.toFixed(2)}, ${r.irr_ci_hi.toFixed(2)}]`,
      },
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
        ? buildCap20PoisInterpretations(activeDataset, glm, regimeKey)
        : buildCap8Interpretations(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );
  const example = useMemo(
    () =>
      isAreal
        ? buildCap20PoisExamples(activeDataset, glm, regimeKey)
        : buildCap8Examples(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );

  const ps = reg?.primary_summary;

  const resultsSummary = (
    <div className="card">
      <h2>
        {isAreal
          ? `Síntesis de regresión de Poisson areal · geometry (${activeDataset})`
          : `Síntesis de regresión de Poisson (${activeDataset})`}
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
                ? `Regresión GLM de Poisson areal: tasas sobre máscaras geometry y sobredispersión (${activeDataset})`
                : `Regresión GLM de Poisson: tasas ajustadas por área y diagnóstico de sobredispersión (${activeDataset})`}
            </h2>
            <p className="kpi-note">
              {reg?.label ?? "Conteo por celda 20 × 20 km con término offset log(A_i) en W."}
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
            label="AIC / Pseudo-R² devianza"
            value={ps ? ps.aic.toFixed(1) : "—"}
            note={ps ? `Pseudo-R² = ${(ps.pseudo_r2_deviance * 100).toFixed(1)} % · RMSE = ${ps.rmse.toFixed(2)}` : undefined}
          />
          <KpiCard
            label="Dispersión de Pearson (φ̂)"
            value={ps ? ps.pearson_dispersion.toFixed(2) : "—"}
            note={ps ? `Valor teórico Poisson = 1,00 · Cameron–Trivedi t = ${ps.cameron_trivedi_t.toFixed(2)}` : undefined}
          />
          <KpiCard
            label="Ceros observados vs. Poisson"
            value={ps ? `${ps.obs_zeros} / ${ps.pred_zeros.toFixed(1)}` : "—"}
            note="Comparación entre celdas vacías reales y ∑ exp(−μ̂)."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Mapa de frecuencia predicha Poisson (ajustado por área · ${activeDataset})`}
            basemap={basemap}
            glmCells={predOverlay}
          />
          <SpatialMapCanvas
            title={`Mapa de diferencia (Observado − Predicción Poisson · ${activeDataset})`}
            basemap={basemap}
            glmCells={diffOverlay}
          />
        </div>

        {reg ? (
          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <LinkComparisonChart curve={reg.link_curve_1d} domain={domain} />
            <MeanVarianceChart
              title={`Diagnóstico Media vs. Varianza por estrato (${activeDataset})`}
              bins={reg.mean_var_bins}
            />
          </div>
        ) : null}

        {reg ? (
          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <ForestEffectChart
              title={`Razones de Tasas de Incidencia IRR = exp(β) (${activeDataset})`}
              ratioLabel="Razón de Tasas (IRR)"
              items={reg.coefficients.map((c) => ({
                label: c.label,
                ratio: c.irr,
                lo: c.irr_ci_lo,
                hi: c.irr_ci_hi,
                pValue: c.p_value,
              }))}
            />
            <CountPmfComparisonChart
              title={`Frecuencia de conteos observada vs. PMF Poisson teórica (${activeDataset})`}
              counts={reg.cell_maps.obs}
              showNbCurve={false}
              domain={domain}
            />
          </div>
        ) : null}

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación de enlace identidad vs. enlace log y efecto offset (${activeDataset})`}
            rows={reg?.specs ?? []}
            columns={specCols}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Coeficientes GLM de Poisson y Razones de Tasas IRR (${activeDataset})`}
            rows={reg?.coefficients ?? []}
            columns={coefCols}
          />
        </div>

        <div className="panel-grid-2" style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...(isAreal ? TOPIC_FORMULAS.cap20_poisson_link : TOPIC_FORMULAS.cap8_poisson_link)}
            workedExample={example}
            compact
          />
          <MathBlock {...(isAreal ? TOPIC_FORMULAS.cap20_overdispersion : TOPIC_FORMULAS.cap8_overdispersion)} compact />
        </div>

        <div className="interpretation-box">
          <strong>{isAreal ? `Lectura Poisson areal (${activeDataset}):` : `Lectura de enlace y sobredispersión (${activeDataset}):`}</strong>{" "}
          {interp.linkReading} {interp.overdispReading}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={isAreal ? CHAPTERS_COPY.cap20_pois : CHAPTERS_COPY.cap8}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap8PoissonLab domain={domain} />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
