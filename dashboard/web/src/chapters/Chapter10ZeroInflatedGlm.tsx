import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20ZiInterpretations, buildCap10Interpretations } from "../content/interpretations";
import {
  interpretZiCoefRow,
  interpretZiTournamentRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20ZiExamples, buildCap10Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  GlmDomain,
  GlmModelsResponse,
  GlmZiCoefRow,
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
import { ZeroComparisonBarChart } from "../components/charts/GlmCharts";
import { Cap10ZeroInflatedLab } from "../components/methodology/GlmMethodologyLabs";

interface Chapter10ZeroInflatedGlmProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  domain?: GlmDomain;
}

export function Chapter10ZeroInflatedGlm({
  basemap,
  activeDataset,
  onSelectChapter,
  domain = "point",
}: Chapter10ZeroInflatedGlmProps) {
  const isAreal = domain === "areal";
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [regimeKey, setRegimeKey] = useState<"extremos_p90" | "total">(
    "extremos_p90"
  );
  const [ziFamily, setZiFamily] = useState<"zinb" | "zip">("zinb");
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

  const zi =
    glm?.data?.zero_inflated?.regimes?.[regimeKey] ??
    glm?.data?.zero_inflated?.regimes?.["extremos_p90"] ??
    null;

  const piOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !zi) return null;
    const grid = glm.grid_cells;
    const pis =
      ziFamily === "zip"
        ? zi.cell_maps.prob_struct_zero_zip
        : zi.cell_maps.prob_struct_zero_zinb;
    return {
      palette: "orrd",
      valueLabel: "Prob. cero estructural π̂",
      unit: "prob.",
      minVal: 0,
      maxVal: 1,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: pis[i] ?? 0,
        label: `π̂ = ${((pis[i] ?? 0) * 100).toFixed(1)} % · Obs = ${zi.cell_maps.obs[i]}`,
        extra: `A = ${c.area_km2.toFixed(0)} km²`,
      })),
    };
  }, [glm, zi, ziFamily]);

  const predOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !zi) return null;
    const grid = glm.grid_cells;
    const pred = ziFamily === "zip" ? zi.cell_maps.pred_zip : zi.cell_maps.pred_zinb;
    const obs = zi.cell_maps.obs;
    const maxV = pred.length ? Math.max(...pred, 0.5) : 1;
    return {
      palette: "viridis",
      valueLabel: `Ŷ ${ziFamily.toUpperCase()}`,
      unit: isAreal ? "exc./celda" : "ev/celda",
      minVal: 0,
      maxVal: maxV,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: pred[i] ?? 0,
        label: `Obs = ${obs[i]} vs. Pred = ${(pred[i] ?? 0).toFixed(2)}`,
      })),
    };
  }, [glm, zi, ziFamily]);

  const tournamentCols = useMemo<
    ColumnDef<NonNullable<typeof zi>["tournament"][number]>[]
  >(() => {
    const bestAic = zi?.summary?.best_aic ?? 0;
    return [
      { key: "model", label: "Modelo de conteo", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
      { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
      { key: "bic", label: "BIC", align: "right", render: (r) => r.bic.toFixed(1) },
      { key: "pred_zeros", label: "Ceros pred. / obs.", align: "right", render: (r) => `${r.pred_zeros.toFixed(1)} / ${r.obs_zeros}` },
      { key: "zero_error", label: "Error ceros", align: "right", render: (r) => `${r.zero_error >= 0 ? "+" : ""}${r.zero_error.toFixed(1)}` },
      { key: "rmse", label: "RMSE", align: "right", render: (r) => r.rmse.toFixed(3) },
      {
        key: "vuong_z",
        label: "Vuong z",
        align: "right",
        render: (r) => (r.vuong_z !== 0 ? r.vuong_z.toFixed(2) : "—"),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretZiTournamentRow(r, bestAic),
      },
    ];
  }, [zi]);

  const buildPartCols = (isInfl: boolean): ColumnDef<GlmZiCoefRow>[] => [
    { key: "label", label: "Covariable", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "beta", label: isInfl ? "γ (Logit cero)" : "β (Conteo)", align: "right", render: (r) => r.beta.toFixed(4) },
    { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
    { key: "z_stat", label: "z", align: "right", render: (r) => r.z_stat.toFixed(2) },
    {
      key: "p_value",
      label: "p",
      align: "right",
      render: (r) => (r.p_value < 1e-4 ? "< 0,0001" : r.p_value.toFixed(4)),
    },
    {
      key: "exp_beta",
      label: isInfl ? "OR (siempre cero)" : "IRR (tasa)",
      align: "right",
      render: (r) => <strong>{r.exp_beta.toFixed(3)}</strong>,
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretZiCoefRow(r, isInfl),
    },
  ];

  const inflCols = useMemo(() => buildPartCols(true), []);
  const cntCols = useMemo(() => buildPartCols(false), []);

  const interp = useMemo(
    () =>
      isAreal
        ? buildCap20ZiInterpretations(activeDataset, glm, regimeKey)
        : buildCap10Interpretations(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );
  const example = useMemo(
    () =>
      isAreal
        ? buildCap20ZiExamples(activeDataset, glm, regimeKey)
        : buildCap10Examples(activeDataset, glm, regimeKey),
    [activeDataset, glm, regimeKey, isAreal]
  );

  const s = zi?.summary;
  const inflRows =
    ziFamily === "zip" ? zi?.zip_infl_coefs ?? [] : zi?.zinb_infl_coefs ?? [];
  const cntRows =
    ziFamily === "zip" ? zi?.zip_count_coefs ?? [] : zi?.zinb_count_coefs ?? [];

  const resultsSummary = (
    <div className="card">
      <h2>
        {isAreal
          ? `Síntesis de modelos cero-inflados areales ZIP y ZINB · geometry (${activeDataset})`
          : `Síntesis de modelos cero-inflados ZIP y ZINB (${activeDataset})`}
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
                ? `Modelos de ceros inflados areales (ZIP y ZINB · geometry): mezcla en dos partes (${activeDataset})`
                : `Modelos de ceros inflados (ZIP y ZINB): mezcla en dos partes (${activeDataset})`}
            </h2>
            <p className="kpi-note">
              {zi?.label ?? "Separa celdas estructuralmente inactivas (Logit) de las celdas activas (Poisson / NB)."}
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
            <label className="control-field">
              <span>Régimen con ceros</span>
              <select
                value={regimeKey}
                onChange={(e) => setRegimeKey(e.target.value as "extremos_p90" | "total")}
              >
                <option value="extremos_p90">
                  {isAreal
                    ? "Excedencia extrema P90 sobre mediana (~50–51 % ceros)"
                    : "Tormentas extremas P90 (~40–55 % ceros)"}
                </option>
                <option value="total">
                  {isAreal
                    ? "Excedencia de cobertura areal sobre Q25 (~25 % ceros)"
                    : "Conteo total de eventos en la celda"}
                </option>
              </select>
            </label>
            <label className="control-field">
              <span>Modelo cero-inflado mostrado</span>
              <select
                value={ziFamily}
                onChange={(e) => setZiFamily(e.target.value as "zinb" | "zip")}
              >
                <option value="zinb">ZINB (Binomial Negativa cero-inflada)</option>
                <option value="zip">ZIP (Poisson cero-inflado)</option>
              </select>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label="Ceros observados en W"
            value={s ? `${s.obs_zeros} (${s.obs_zero_pct.toFixed(1)} %)` : "—"}
            note="Suma de ceros estructurales, aleatorios y de contorno."
          />
          <KpiCard
            label="Prob. media de cero estructural π̄"
            value={s ? `${((ziFamily === "zip" ? s.mean_struct_zero_prob_zip : s.mean_struct_zero_prob_zinb) * 100).toFixed(1)} %` : "—"}
            note={`Mejor modelo del torneo: ${s?.best_model_name ?? "—"} (AIC = ${s ? s.best_aic.toFixed(1) : "—"})`}
          />
          <KpiCard
            label="Prueba de Vuong (ZINB vs. NB)"
            value={s ? s.vuong_zinb_vs_nb.toFixed(2) : "—"}
            note={s ? `ZIP vs. Poisson z = ${s.vuong_zip_vs_pois.toFixed(2)} · α_ZINB = ${s.zinb_alpha.toFixed(3)}` : undefined}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Probabilidad de cero estructural π̂ (${ziFamily.toUpperCase()} · ${activeDataset})`}
            basemap={basemap}
            glmCells={piOverlay}
          />
          <SpatialMapCanvas
            title={`Frecuencia esperada ${ziFamily.toUpperCase()} ajustada por área (${activeDataset})`}
            basemap={basemap}
            glmCells={predOverlay}
          />
        </div>

        {zi ? (
          <div style={{ marginBlockStart: "1rem" }}>
            <ZeroComparisonBarChart bars={zi.count_freq_bars} domain={domain} />
          </div>
        ) : null}

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Torneo comparativo: Poisson, Binomial Negativa, ZIP y ZINB (${activeDataset})`}
            rows={zi?.tournament ?? []}
            columns={tournamentCols}
          />
        </div>

        <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Componente 1 · Inflación de ceros Logit (${ziFamily.toUpperCase()} · ${activeDataset})`}
            rows={inflRows}
            columns={inflCols}
          />
          <DataTable
            caption={`Componente 2 · Conteo condicional (${ziFamily.toUpperCase()} · ${activeDataset})`}
            rows={cntRows}
            columns={cntCols}
          />
        </div>

        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...(isAreal ? TOPIC_FORMULAS.cap20_zi_mixture : TOPIC_FORMULAS.cap10_zi_mixture)}
            workedExample={example}
            compact
          />
        </div>

        <div className="interpretation-box">
          <strong>{isAreal ? `Lectura Zero-Inflated areal (${activeDataset}):` : `Lectura Zero-Inflated (${activeDataset}):`}</strong> {interp.mainReading}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={isAreal ? CHAPTERS_COPY.cap20_zi : CHAPTERS_COPY.cap10}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap10ZeroInflatedLab domain={domain} />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
