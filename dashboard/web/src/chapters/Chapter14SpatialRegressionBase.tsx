import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap14Interpretations } from "../content/interpretations";
import { interpretArealCoefRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap14Examples } from "../content/workedExamples";
import type {
  ArealHeterogeneityResponse,
  BasemapData,
  ChapterId,
  DatasetId,
  MrdcSubtabId,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type ArealMapOverlay,
} from "../components/charts/SpatialMapCanvas";
import {
  AnselinDecisionTreeChart,
  LISA_COLORS,
  MoranScatterPlot,
  ResidualBoxplotChart,
  ZoneHistogramComparisonChart,
} from "../components/charts/ArealCharts";
import { Cap14AnselinLmLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter14Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter14SpatialRegressionBase({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter14Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_cov" | "mean_max_pp">("log_cov");
  const [boxGroupMode, setBoxGroupMode] = useState<"macro" | "dept">("macro");
  const [het, setHet] = useState<ArealHeterogeneityResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setHet(null);
    apiClient
      .getArealHeterogeneity(activeDataset)
      .then((res) => {
        if (!cancelled) setHet(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const resp = het?.data?.responses?.[respKey] ?? null;
  const ols = resp?.cap14_ols ?? null;
  const respUnit = respKey === "log_cov" ? "ln(C+1)" : "mm/h";

  const predOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het || !ols) return null;
    const vals = ols.cell_maps.pred;
    const minV = vals.length ? Math.min(...vals) : 0;
    const maxV = vals.length ? Math.max(...vals, minV + 1e-4) : 1;
    return {
      mode: "continuous_viridis",
      valueLabel: "Predicción OLS Ŷ",
      unit: respUnit,
      minVal: minV,
      maxVal: maxV,
      polygons: het.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: `Obs = ${(ols.cell_maps.obs[i] ?? 0).toFixed(2)}`,
      })),
    };
  }, [het, ols, respUnit]);

  const residOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het || !ols) return null;
    const vals = ols.cell_maps.resid;
    const maxAbs = vals.length ? Math.max(...vals.map((v) => Math.abs(v)), 0.1) : 1;
    return {
      mode: "continuous_diverging",
      valueLabel: "Residuo OLS (Y − Ŷ)",
      unit: respUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      polygons: het.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: `Pred = ${(ols.cell_maps.pred[i] ?? 0).toFixed(2)}`,
      })),
    };
  }, [het, ols, respUnit]);

  const residLisaOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het || !ols?.diagnostics?.resid_lisa) return null;
    const rl = ols.diagnostics.resid_lisa;
    const cnt = rl.counts_raw;
    return {
      mode: "lisa",
      valueLabel: "LISA sobre residuos OLS",
      legendItems: [
        { label: `HH (${cnt.HH ?? 0})`, color: LISA_COLORS.HH },
        { label: `LL (${cnt.LL ?? 0})`, color: LISA_COLORS.LL },
        { label: `HL (${cnt.HL ?? 0})`, color: LISA_COLORS.HL },
        { label: `LH (${cnt.LH ?? 0})`, color: LISA_COLORS.LH },
        { label: `NS (${cnt.NS ?? 0})`, color: LISA_COLORS.NS },
      ],
      polygons: het.grid_cells.map((c, i) => {
        const cat = rl.cat_raw[i] ?? "NS";
        return {
          id: c.cell_id,
          label: `Celda ${c.cell_id} (${c.department})`,
          rings: c.rings,
          value: rl.local_i[i] ?? 0,
          category: cat,
          color: LISA_COLORS[cat] ?? LISA_COLORS.NS,
          extraText: `Residuo est. = ${(ols.cell_maps.u_std[i] ?? 0).toFixed(2)}`,
        };
      }),
    };
  }, [het, ols]);

  const coefRows = ols?.coefficients ?? [];
  type CoefRow = (typeof coefRows)[number];
  const coefCols: ColumnDef<CoefRow>[] = [
    { key: "lbl", label: "Predictor geográfico / físico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "beta", label: "β OLS", align: "right", render: (r) => r.beta.toFixed(4) },
    { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
    { key: "t", label: "t", align: "right", render: (r) => r.t_stat.toFixed(2) },
    { key: "p", label: "p-valor", align: "right", render: (r) => (r.p_val < 0.0001 ? "< 0,0001" : r.p_val.toFixed(4)) },
    { key: "vif", label: "VIF", align: "right", render: (r) => (r.vif === null ? "—" : r.vif.toFixed(2)) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretArealCoefRow(r),
    },
  ];

  const diagRows = useMemo(() => {
    if (!ols) return [];
    const d = ols.diagnostics;
    return [
      {
        test: "Normalidad Jarque–Bera",
        stat: d.jarque_bera.stat,
        p_val: d.jarque_bera.p_val,
        role: "Evalúa simetría y curtosis normal de los residuos OLS.",
      },
      {
        test: "Heterocedasticidad Breusch–Pagan",
        stat: d.breusch_pagan.stat,
        p_val: d.breusch_pagan.p_val,
        role: "Contrasta varianza no constante en los errores.",
      },
      {
        test: "Heterocedasticidad Koenker–Bassett",
        stat: d.koenker_bassett.stat,
        p_val: d.koenker_bassett.p_val,
        role: "Versión robusta frente a no-normalidad residual.",
      },
      {
        test: `Moran I en residuos (I = ${d.moran_resid.I.toFixed(4)})`,
        stat: d.moran_resid.z,
        p_val: d.moran_resid.p_val,
        role: "Autocorrelación espacial remanente (H₀: independencia espacial).",
      },
      ...d.lm_tests.map((t) => ({
        test: t.label,
        stat: t.stat,
        p_val: t.p_val,
        role: t.significant ? "Rechaza H₀ (p < 0,05): evidencia dependencia espacial." : "No significativo (p ≥ 0,05).",
      })),
    ];
  }, [ols]);

  type DiagRow = (typeof diagRows)[number];
  const diagCols: ColumnDef<DiagRow>[] = [
    { key: "test", label: "Prueba diagnóstica", isRowHeader: true, render: (r) => <strong>{r.test}</strong> },
    { key: "stat", label: "Estadístico", align: "right", render: (r) => r.stat.toFixed(3) },
    { key: "p", label: "p-valor", align: "right", render: (r) => (r.p_val < 0.0001 ? "< 0,0001" : r.p_val.toFixed(4)) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => r.role },
  ];

  const copy = CHAPTERS_COPY.cap14;
  const interp = buildCap14Interpretations(activeDataset, het, respKey);
  const worked = buildCap14Examples(activeDataset, het, respKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de regresión espacial base OLS–LM ({activeDataset})</h2>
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
              Regresión espacial base (OLS) y diagnóstico de Multiplicadores de Lagrange (Anselin)
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Ajuste lineal con matriz Queen W y ruta diagnóstica para heterogeneidad vs. dependencia espacial.
            </p>
          </div>
          <label className="control-field" style={{ minWidth: 260 }}>
            <span>Variable dependiente (máscaras)</span>
            <select value={respKey} onChange={(e) => setRespKey(e.target.value as "log_cov" | "mean_max_pp")}>
              <option value="log_cov">Cobertura logarítmica de máscaras ln(C_i + 1)</option>
              <option value="mean_max_pp">Intensidad max_pp ponderada por área (mm/h)</option>
            </select>
          </label>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="R² / R² ajustado (OLS)"
            value={ols ? ols.fit.r2.toFixed(4) : "—"}
            unit={ols ? `adj = ${ols.fit.r2_adj.toFixed(4)}` : ""}
            note={`AIC = ${ols?.fit.aic.toFixed(1) ?? "—"} · Cond(X) = ${ols?.fit.cond_number?.toFixed(2) ?? "—"}`}
          />
          <KpiCard
            label="Moran I en residuos OLS"
            value={ols ? ols.diagnostics.moran_resid.I.toFixed(4) : "—"}
            unit={ols ? `p = ${ols.diagnostics.moran_resid.p_val.toFixed(4)}` : ""}
            note={`z = ${ols?.diagnostics.moran_resid.z.toFixed(2) ?? "—"}`}
          />
          <KpiCard
            label="Recomendación Anselin"
            value={ols?.diagnostics.decision.branch ?? "—"}
            unit=""
            note={ols?.diagnostics.decision.recommended ?? ""}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Predicción espacial OLS (${activeDataset})`}
            basemap={basemap}
            arealOverlay={predOverlay}
          />
          <SpatialMapCanvas
            title={`Residuos OLS (Y − Ŷ) sobre W (${activeDataset})`}
            basemap={basemap}
            arealOverlay={residOverlay}
          />
        </div>
      </div>

      {ols ? (
        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Clústeres LISA en residuos OLS (${activeDataset})`}
            basemap={basemap}
            arealOverlay={residLisaOverlay}
          />
          <MoranScatterPlot
            title={`Diagrama de Moran de residuos OLS (u vs. Wu · ${activeDataset})`}
            z={ols.cell_maps.u_std}
            wz={ols.cell_maps.wu_std}
            cats={ols.diagnostics.resid_lisa?.cat_raw ?? []}
            moranI={ols.diagnostics.moran_resid.I}
            activeFilter={null}
            onToggleFilter={() => {}}
            xLabel="Residuo OLS estandarizado (u)"
            yLabel="Rezago espacial del residuo (Wu)"
          />
        </div>
      ) : null}

      {ols ? (
        <AnselinDecisionTreeChart
          branch={ols.diagnostics.decision.branch}
          lmTests={ols.diagnostics.lm_tests}
        />
      ) : null}

      {ols && (ols.diagnostics.resid_boxplots_by_macro?.length || ols.diagnostics.zone_histograms?.length) ? (
        <div className="panel-grid-2">
          {ols.diagnostics.resid_boxplots_by_macro?.length ? (
            <div className="stack">
              <div style={{ display: "flex", justifyContent: "flex-end" }}>
                <label className="control-field">
                  <span>Agrupar boxplots residuales por</span>
                  <select value={boxGroupMode} onChange={(e) => setBoxGroupMode(e.target.value as "macro" | "dept")}>
                    <option value="macro">Macrorregiones (5)</option>
                    <option value="dept">Departamentos principales</option>
                  </select>
                </label>
              </div>
              <ResidualBoxplotChart
                title={`Distribución de residuos OLS por ${boxGroupMode === "macro" ? "macrorregión" : "departamento"} (${activeDataset})`}
                groups={
                  boxGroupMode === "dept" && ols.diagnostics.resid_boxplots_by_dept?.length
                    ? ols.diagnostics.resid_boxplots_by_dept
                    : ols.diagnostics.resid_boxplots_by_macro
                }
                unit={respUnit}
              />
            </div>
          ) : null}
          {ols.diagnostics.zone_histograms?.length ? (
            <ZoneHistogramComparisonChart
              title={`Histograma de densidades: Zona Costera vs. Andina (#/15/06 · ${activeDataset})`}
              bins={ols.diagnostics.zone_histograms}
              unit={respUnit}
            />
          ) : null}
        </div>
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Coeficientes OLS y colinealidad VIF ({activeDataset})</h3>
        <DataTable caption="Estimadores OLS en la malla de 775 celdas" rows={coefRows} columns={coefCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Batería de supuestos clásicos y pruebas espaciales LM ({activeDataset})</h3>
        <DataTable caption="Diagnósticos clásicos y Multiplicadores de Lagrange" rows={diagRows} columns={diagCols} />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap14_ols_lm} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap14AnselinLmLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
