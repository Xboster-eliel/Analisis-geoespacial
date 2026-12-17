import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20LogitInterpretations, buildCap7Interpretations } from "../content/interpretations";
import {
  interpretCvFoldRow,
  interpretGlmSpecRow,
  interpretLogitCoefRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20LogitExamples, buildCap7Examples } from "../content/workedExamples";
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
  ConfusionMatrixVisual,
  CvFoldBarChart,
  ForestEffectChart,
  LogisticSigmoidCalibrationChart,
  RocCurveChart,
} from "../components/charts/GlmCharts";
import { Cap7LogisticLab } from "../components/methodology/GlmMethodologyLabs";

interface Chapter7LogisticGlmProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  domain?: GlmDomain;
}

type TargetKey = "alta_recurrencia" | "presencia_extrema" | "escala_evento";

export function Chapter7LogisticGlm({
  basemap,
  activeDataset,
  onSelectChapter,
  domain = "point",
}: Chapter7LogisticGlmProps) {
  const isAreal = domain === "areal";
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [targetKey, setTargetKey] = useState<TargetKey>("alta_recurrencia");
  const [threshold, setThreshold] = useState<number>(0.5);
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

  const activeTarget =
    glm?.data?.logistic?.targets?.[targetKey] ??
    glm?.data?.logistic?.targets?.["alta_recurrencia"] ??
    null;

  const confStats = useMemo(() => {
    if (!activeTarget) return { tp: 0, tn: 0, fp: 0, fn: 0 };
    const y = activeTarget.eval_y_bin;
    const p = activeTarget.eval_prob;
    let tp = 0;
    let tn = 0;
    let fp = 0;
    let fn = 0;
    for (let i = 0; i < y.length; i++) {
      const pred = p[i] >= threshold ? 1 : 0;
      if (y[i] === 1 && pred === 1) tp++;
      else if (y[i] === 0 && pred === 0) tn++;
      else if (y[i] === 0 && pred === 1) fp++;
      else fn++;
    }
    return { tp, tn, fp, fn };
  }, [activeTarget, threshold]);

  const probOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !activeTarget || !activeTarget.is_grid) return null;
    const grid = glm.grid_cells;
    return {
      palette: "orrd",
      valueLabel: "P(Y=1)",
      unit: "prob.",
      minVal: 0,
      maxVal: 1,
      cells: grid.map((c, i) => ({
        cell_id: c.cell_id,
        rings: c.rings,
        value: activeTarget.eval_prob[i] ?? 0,
        label: `Obs = ${activeTarget.eval_y_bin[i]} · p̂ = ${((activeTarget.eval_prob[i] ?? 0) * 100).toFixed(1)} %`,
        extra: `A = ${c.area_km2.toFixed(0)} km²`,
      })),
    };
  }, [glm, activeTarget]);

  const classOverlay: GlmMapOverlay | null = useMemo(() => {
    if (!glm || !activeTarget || !activeTarget.is_grid) return null;
    const grid = glm.grid_cells;
    return {
      palette: "classification",
      valueLabel: "Clase τ",
      unit: "clase",
      cells: grid.map((c, i) => {
        const yt = activeTarget.eval_y_bin[i] ?? 0;
        const pt = activeTarget.eval_prob[i] ?? 0;
        const yp = pt >= threshold ? 1 : 0;
        const code =
          yt === 1 && yp === 1 ? 0 : yt === 0 && yp === 0 ? 1 : yt === 0 && yp === 1 ? 2 : 3;
        const lbl =
          code === 0 ? "TP (Acierto +)" : code === 1 ? "TN (Acierto −)" : code === 2 ? "FP (Alarma)" : "FN (Omisión)";
        return {
          cell_id: c.cell_id,
          rings: c.rings,
          value: code,
          label: lbl,
          extra: `p̂ = ${(pt * 100).toFixed(1)} % vs. τ = ${(threshold * 100).toFixed(0)} %`,
        };
      }),
    };
  }, [glm, activeTarget, threshold]);

  const specCols = useMemo<
    ColumnDef<NonNullable<typeof activeTarget>["specs"][number]>[]
  >(() => {
    const nullAic = activeTarget?.specs?.[0]?.aic ?? 0;
    return [
      { key: "spec", label: "Especificación Logit", isRowHeader: true, render: (r) => <strong>{r.spec}</strong> },
      { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
      { key: "bic", label: "BIC", align: "right", render: (r) => r.bic.toFixed(1) },
      { key: "pseudo_r2_mcfadden", label: "Pseudo-R² McFadden", align: "right", render: (r) => r.pseudo_r2_mcfadden.toFixed(4) },
      { key: "auc_roc", label: "AUC-ROC", align: "right", render: (r) => r.auc_roc.toFixed(4) },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretGlmSpecRow(r, nullAic),
      },
    ];
  }, [activeTarget]);

  const coefCols = useMemo<
    ColumnDef<NonNullable<typeof activeTarget>["coefficients"][number]>[]
  >(
    () => [
      { key: "label", label: "Covariable", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
      { key: "beta", label: "β (log-odds)", align: "right", render: (r) => r.beta.toFixed(4) },
      { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
      { key: "z_stat", label: "z", align: "right", render: (r) => r.z_stat.toFixed(2) },
      {
        key: "p_value",
        label: "p",
        align: "right",
        render: (r) => (r.p_value < 1e-4 ? "< 0,0001" : r.p_value.toFixed(4)),
      },
      { key: "odds_ratio", label: "Odds Ratio (OR)", align: "right", render: (r) => <strong>{r.odds_ratio.toFixed(3)}</strong> },
      {
        key: "ci",
        label: "IC 95 % OR",
        align: "right",
        render: (r) => `[${r.or_ci_lo.toFixed(2)}, ${r.or_ci_hi.toFixed(2)}]`,
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretLogitCoefRow(r),
      },
    ],
    []
  );

  const cvCols = useMemo<
    ColumnDef<NonNullable<typeof activeTarget>["cv_5fold"]["folds"][number]>[]
  >(() => {
    const mAuc = activeTarget?.cv_5fold?.mean_auc ?? 0.5;
    return [
      { key: "fold", label: "Pliegue CV", isRowHeader: true, render: (r) => <strong>Pliegue {r.fold}</strong> },
      { key: "auc", label: "AUC-ROC", align: "right", render: (r) => r.auc.toFixed(4) },
      { key: "accuracy", label: "Exactitud", align: "right", render: (r) => `${(r.accuracy * 100).toFixed(1)} %` },
      { key: "precision", label: "Precisión", align: "right", render: (r) => `${(r.precision * 100).toFixed(1)} %` },
      { key: "recall", label: "Sensibilidad", align: "right", render: (r) => `${(r.recall * 100).toFixed(1)} %` },
      { key: "f1", label: "F1", align: "right", render: (r) => `${(r.f1 * 100).toFixed(1)} %` },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretCvFoldRow(r, mAuc),
      },
    ];
  }, [activeTarget]);

  const interp = useMemo(
    () =>
      isAreal
        ? buildCap20LogitInterpretations(activeDataset, glm, targetKey, threshold)
        : buildCap7Interpretations(activeDataset, glm, targetKey, threshold),
    [activeDataset, glm, targetKey, threshold, isAreal]
  );
  const example = useMemo(
    () =>
      isAreal
        ? buildCap20LogitExamples(activeDataset, glm, targetKey, threshold)
        : buildCap7Examples(activeDataset, glm, targetKey, threshold),
    [activeDataset, glm, targetKey, threshold, isAreal]
  );

  const ms = activeTarget?.model_summary;

  const resultsSummary = (
    <div className="card">
      <h2>
        {isAreal
          ? `Síntesis de regresión logística binomial areal · geometry (${activeDataset})`
          : `Síntesis de regresión logística binomial (${activeDataset})`}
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
                ? `Regresión logística binomial areal: probabilidad, Odds Ratios y clasificación · geometry (${activeDataset})`
                : `Regresión logística binomial: probabilidad, Odds Ratios y clasificación (${activeDataset})`}
            </h2>
            <p className="kpi-note">
              {activeTarget?.dep_var_desc ?? "Modelo Binomial MLE con enlace Logit sobre malla 20 × 20 km."}
            </p>
          </div>
          <label className="control-field">
            <span>{isAreal ? "Objetivo binario areal (geometry)" : "Evento binario analizado"}</span>
            <select
              value={targetKey}
              onChange={(e) => setTargetKey(e.target.value as TargetKey)}
            >
              <option value="alta_recurrencia">
                {isAreal ? "Alta cobertura areal de máscaras (C_i ≥ mediana)" : "Alta recurrencia espacial (conteo ≥ mediana)"}
              </option>
              <option value="presencia_extrema">
                {isAreal ? "Alta exposición extrema P90 (cuartil superior Q75)" : "Presencia de tormentas extremas P90 (≥ 1 evento)"}
              </option>
              <option value="escala_evento">
                {isAreal ? "Escala de máscara poligonal (max_pp ≥ 10 mm/h)" : "Escala evento individual (max_pp ≥ 10 mm/h)"}
              </option>
            </select>
          </label>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label="Discriminación AUC-ROC"
            value={ms ? ms.auc_roc.toFixed(4) : "—"}
            note={ms ? `Prevalencia positiva: ${(ms.prevalence * 100).toFixed(1)} % (n = ${ms.n_obs.toLocaleString("es-CO")})` : undefined}
          />
          <KpiCard
            label="Pseudo-R² Nagelkerke / McFadden"
            value={ms ? ms.pseudo_r2_nagelkerke.toFixed(4) : "—"}
            note={ms ? `McFadden = ${ms.pseudo_r2_mcfadden.toFixed(4)} · Cox–Snell = ${ms.pseudo_r2_cox_snell.toFixed(4)}` : undefined}
          />
          <KpiCard
            label="Verosimilitud (LLR / AIC)"
            value={ms ? ms.aic.toFixed(1) : "—"}
            note={ms ? `LL = ${ms.log_likelihood.toFixed(1)} vs. LL₀ = ${ms.ll_null.toFixed(1)} (p < 0,0001)` : undefined}
          />
          <KpiCard
            label="Validación cruzada 5-Fold AUC"
            value={activeTarget ? `${activeTarget.cv_5fold.mean_auc.toFixed(3)} ± ${activeTarget.cv_5fold.std_auc.toFixed(3)}` : "—"}
            note={ms ? `Óptimo Youden τ* = ${ms.youden_threshold.toFixed(2)} (J = ${ms.youden_j.toFixed(3)})` : undefined}
          />
        </div>

        <div className="dbscan-anim-bar" aria-label="Control de umbral de clasificación logística">
          <label className="control-field" style={{ flex: "1 1 260px" }}>
            <span>Umbral de decisión clínica/climática τ: {(threshold * 100).toFixed(0)} % ({threshold.toFixed(2)})</span>
            <input
              type="range"
              min={0.1}
              max={0.9}
              step={0.02}
              value={threshold}
              onChange={(e) => setThreshold(Number(e.target.value))}
            />
          </label>
          <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap" }}>
            <button type="button" className={`btn ${Math.abs(threshold - 0.5) < 0.01 ? "btn-primary" : ""}`} onClick={() => setThreshold(0.5)}>
              Umbral clásico (0,50)
            </button>
            {ms ? (
              <button
                type="button"
                className={`btn ${Math.abs(threshold - ms.youden_threshold) < 0.01 ? "btn-primary" : ""}`}
                onClick={() => setThreshold(Number(ms.youden_threshold.toFixed(2)))}
              >
                Óptimo Youden ({ms.youden_threshold.toFixed(2)})
              </button>
            ) : null}
          </div>
        </div>

        {activeTarget?.is_grid ? (
          <div className="panel-grid-2">
            <SpatialMapCanvas
              title={`Mapa de probabilidad predicha P(Y=1) · ${activeDataset}`}
              basemap={basemap}
              glmCells={probOverlay}
            />
            <SpatialMapCanvas
              title={`Mapa espacial de aciertos y errores (τ = ${threshold.toFixed(2)})`}
              basemap={basemap}
              glmCells={classOverlay}
            />
          </div>
        ) : (
          <div className="plain-callout" style={{ marginBlockEnd: "0.75rem" }}>
            {isAreal ? (
              <>
                <strong>Modo escala de máscara poligonal:</strong> evalúa {ms?.n_obs.toLocaleString("es-CO")} máscaras poligonales reales (geometry) usando predictores geométricos y físicos (área del polígono, duración, distancia poligonal a costa, condición marítima y nocturnidad); los mapas de celda 20 × 20 km se muestran en los dos objetivos de malla.
              </>
            ) : (
              <>
                <strong>Modo escala de evento individual:</strong> evalúa {ms?.n_obs.toLocaleString("es-CO")} sistemas convectivos muestreados usando predictores físicos (área nubosa, duración, velocidad, costa y nocturnidad); los mapas de celda 20 × 20 km se muestran en los dos objetivos areales.
              </>
            )}
          </div>
        )}

        {activeTarget ? (
          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <RocCurveChart
              title={
                isAreal
                  ? `Curva ROC y umbral operativo (${activeDataset})`
                  : `Curva ROC y punto operativo (${activeDataset})`
              }
              rocCurve={activeTarget.roc_curve}
              auc={ms?.auc_roc ?? 0.5}
              threshold={threshold}
              youdenThreshold={ms?.youden_threshold ?? 0.5}
            />
            <ConfusionMatrixVisual
              tp={confStats.tp}
              tn={confStats.tn}
              fp={confStats.fp}
              fn={confStats.fn}
              threshold={threshold}
            />
          </div>
        ) : null}

        {activeTarget ? (
          <div style={{ marginBlockStart: "1rem" }}>
            <LogisticSigmoidCalibrationChart
              title={`Curva sigmoide logística y calibración empírica por deciles (${activeDataset})`}
              evalY={activeTarget.eval_y_bin}
              evalProb={activeTarget.eval_prob}
              threshold={threshold}
            />
          </div>
        ) : null}

        {activeTarget ? (
          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <ForestEffectChart
              title={`Odds Ratios (OR) e IC 95 % (${activeDataset})`}
              ratioLabel="Odds Ratio (OR)"
              items={activeTarget.coefficients.map((c) => ({
                label: c.label,
                ratio: c.odds_ratio,
                lo: c.or_ci_lo,
                hi: c.or_ci_hi,
                pValue: c.p_value,
              }))}
            />
            <CvFoldBarChart
              folds={activeTarget.cv_5fold.folds}
              meanAuc={activeTarget.cv_5fold.mean_auc}
              stdAuc={activeTarget.cv_5fold.std_auc}
            />
          </div>
        ) : null}

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Coeficientes Logit y Odds Ratios (${activeDataset})`}
            rows={activeTarget?.coefficients ?? []}
            columns={coefCols}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación de especificaciones Logit y Pseudo-R² (${activeDataset})`}
            rows={activeTarget?.specs ?? []}
            columns={specCols}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Validación cruzada estratificada 5-Fold (${activeDataset})`}
            rows={activeTarget?.cv_5fold?.folds ?? []}
            columns={cvCols}
          />
        </div>

        <div className="panel-grid-2" style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...(isAreal ? TOPIC_FORMULAS.cap20_logit_odds : TOPIC_FORMULAS.cap7_logit_odds)}
            workedExample={example}
            compact
          />
          <MathBlock {...(isAreal ? TOPIC_FORMULAS.cap20_roc_pseudor2 : TOPIC_FORMULAS.cap7_roc_pseudor2)} compact />
        </div>

        <div className="interpretation-box">
          <strong>{isAreal ? `Lectura Logística areal (${activeDataset}):` : `Lectura Logística (${activeDataset}):`}</strong> {interp.mainReading}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={isAreal ? CHAPTERS_COPY.cap20_logit : CHAPTERS_COPY.cap7}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap7LogisticLab domain={domain} />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
