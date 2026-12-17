import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap15Interpretations } from "../content/interpretations";
import { interpretRegimeMacroRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap15Examples } from "../content/workedExamples";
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
  MultilevelArchitecturesChart,
  MultilevelCaterpillarChart,
  SimpsonParadoxScatter,
} from "../components/charts/ArealCharts";
import { Cap15SimpsonMultilevelLab } from "../components/methodology/ArealMethodologyLabs";

const MACRO_MAP_COLORS: Record<string, string> = {
  "Pacífico–Chocó": "#0072b2",
  "Caribe–Bajo Magdalena": "#d55e00",
  "Andes Occidentales–Centrales": "#009e73",
  "Andes Orientales": "#e69f00",
  "Sector Marítimo": "#cc79a7",
};

interface Chapter15Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter15SpatialRegimesMultilevel({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter15Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_cov" | "mean_max_pp">("log_cov");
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

  const respSpec = het?.data?.responses?.[respKey] ?? null;
  const c15 = respSpec?.cap15_regimes_multilevel ?? null;
  const respUnit = respKey === "log_cov" ? "ln(C+1)" : "mm/h";
  const regimes = c15?.chow?.regimes ?? [];
  const chowVars = c15?.chow?.by_var ?? [];
  const ladder = c15?.ladder ?? [];

  const regimesMapOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het?.grid_cells?.length) return null;
    const seen = new Map<string, string>();
    het.grid_cells.forEach((c) => {
      if (!seen.has(c.macroregion)) {
        seen.set(c.macroregion, MACRO_MAP_COLORS[c.macroregion] ?? "#64748b");
      }
    });
    return {
      mode: "choropleth_discrete",
      valueLabel: "Regímenes espaciales fisiográficos (k = 5)",
      legendItems: Array.from(seen.entries()).map(([label, color]) => ({ label, color })),
      polygons: het.grid_cells.map((c) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: 1,
        category: c.macroregion,
        color: MACRO_MAP_COLORS[c.macroregion] ?? "#64748b",
        extraText: `Régimen: ${c.macroregion}`,
      })),
    };
  }, [het]);

  const deptRiOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het?.dept_polygons?.length || !c15?.multilevel?.random_intercepts?.length) return null;
    const riMap = new Map(
      c15.multilevel.random_intercepts.map((r) => [r.dept_id ?? r.department, r])
    );
    const vals = het.dept_polygons.map((d) => riMap.get(d.dept_id)?.random_intercept ?? riMap.get(d.department)?.random_intercept ?? 0);
    const maxAbs = Math.max(...vals.map((v) => Math.abs(v)), 0.05);
    return {
      mode: "continuous_diverging",
      valueLabel: "Intercepto aleatorio departamental û_j",
      unit: respUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      polygons: het.dept_polygons.map((d, i) => {
        const hit = riMap.get(d.dept_id) ?? riMap.get(d.department);
        return {
          id: d.dept_id,
          label: d.department,
          rings: d.rings,
          value: vals[i],
          extraText: hit ? `EE = ${(hit.se ?? 0).toFixed(3)} · n = ${hit.n_cells} celdas` : d.macroregion,
        };
      }),
    };
  }, [het, c15, respUnit]);

  type RegRow = (typeof regimes)[number];
  const regCols: ColumnDef<RegRow>[] = [
    { key: "macro", label: "Macrorregión fisiográfica", isRowHeader: true, render: (r) => <strong>{r.macroregion}</strong> },
    { key: "nc", label: "Celdas", align: "right", render: (r) => r.n_cells },
    { key: "mean", label: "Media Y", align: "right", render: (r) => r.mean_y.toFixed(3) },
    { key: "r2", label: "R² interno", align: "right", sortValue: (r) => r.r2, render: (r) => r.r2.toFixed(3) },
    { key: "b0", label: "β₀", align: "right", render: (r) => r.beta_const.toFixed(3) },
    { key: "bc", label: "β_costa", align: "right", render: (r) => r.beta_dist_coast.toFixed(3) },
    { key: "bd", label: "β_duración", align: "right", render: (r) => r.beta_duration.toFixed(3) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretRegimeMacroRow(r) },
  ];

  type ChowRow = (typeof chowVars)[number];
  const chowCols: ColumnDef<ChowRow>[] = [
    { key: "lbl", label: "Parámetro contrastado", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "stat", label: "Estadístico Chow", align: "right", render: (r) => r.stat.toFixed(2) },
    { key: "p", label: "p-valor", align: "right", render: (r) => (r.p_val < 0.0001 ? "< 0,0001" : r.p_val.toFixed(4)) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) =>
        r.heterogeneous
          ? `Rechaza igualdad de pendientes (p < 0,05): este factor actúa con distinta fuerza según la macrorregión.`
          : `Pendiente estadísticamente estable entre macrorregiones (p ≥ 0,05).`,
    },
  ];

  type LadRow = (typeof ladder)[number];
  const ladCols: ColumnDef<LadRow>[] = [
    { key: "model", label: "Especificación estructural", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
    { key: "r2icc", label: "R² / ICC", align: "right", render: (r) => r.r2_or_icc.toFixed(4) },
    { key: "aic", label: "AIC", align: "right", sortValue: (r) => r.aic, render: (r) => r.aic.toFixed(1) },
    { key: "ll", label: "Log-Verosim.", align: "right", render: (r) => r.logll.toFixed(1) },
    { key: "mi", label: "Moran residual", align: "right", render: (r) => r.moran_resid.toFixed(4) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) =>
        r.model.includes("Nulo")
          ? `Mide la partición basal de varianza antes de añadir predictores (ICC nulo = ${(r.r2_or_icc * 100).toFixed(1)} %).`
          : `Alcanza AIC = ${r.aic.toFixed(1)} con autocorrelación residual I = ${r.moran_resid.toFixed(4)}.`,
    },
  ];

  const copy = CHAPTERS_COPY.cap15;
  const interp = buildCap15Interpretations(activeDataset, het, respKey);
  const worked = buildCap15Examples(activeDataset, het, respKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de regímenes espaciales y multinivel ({activeDataset})</h2>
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
              Heterogeneidad espacial I: paradoja de Simpson, regímenes (Chow) y modelos multinivel (ICC)
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Comparación escalonada entre regresión agrupada, efectos fijos, regímenes por macrorregión y jerarquía departamental.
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

        <div className="kpi-grid">
          <KpiCard
            label="Prueba Global de Chow (Regímenes)"
            value={c15 ? c15.chow.global_stat.toFixed(2) : "—"}
            unit={c15 ? `p = ${c15.chow.global_p.toFixed(4)}` : ""}
            note="Contrasta estabilidad estructural entre 5 macrorregiones."
          />
          <KpiCard
            label="ICC Nulo (Nivel Departamental)"
            value={c15 ? `${(c15.multilevel.icc_null * 100).toFixed(1)} %` : "—"}
            unit={`Condicional: ${c15 ? (c15.multilevel.icc_cond * 100).toFixed(1) : "—"} %`}
            note={`σ₀² = ${c15?.multilevel.tau0_null.toFixed(3) ?? "—"} · σ² = ${c15?.multilevel.sig2_null.toFixed(3) ?? "—"}`}
          />
          <KpiCard
            label="LRT Multinivel vs. OLS"
            value={c15 ? c15.multilevel.lrt_vs_ols.toFixed(1) : "—"}
            unit={c15 ? `p = ${c15.multilevel.lrt_p.toFixed(4)}` : ""}
            note="Significancia estadística de la jerarquía territorial."
          />
        </div>
      </div>

      {regimesMapOverlay || deptRiOverlay ? (
        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Cinco regímenes fisiográficos sobre malla W (${activeDataset})`}
            basemap={basemap}
            arealOverlay={regimesMapOverlay}
          />
          <SpatialMapCanvas
            title={`Interceptos aleatorios departamentales û_j (#/17 · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={deptRiOverlay}
          />
        </div>
      ) : null}

      <div className="panel-grid-2">
        {c15 ? (
          <SimpsonParadoxScatter
            title={`Paradoja de Simpson: tendencia global vs. macrorregiones (${activeDataset})`}
            lines={c15.simpson.lines}
            samples={c15.simpson.samples}
            yLabel={respSpec?.label ?? respKey}
          />
        ) : null}
        {c15 ? (
          <MultilevelCaterpillarChart
            title={`Efectos aleatorios por departamento û_j con IC 95 % (${activeDataset})`}
            intercepts={c15.multilevel.random_intercepts}
            iccNull={c15.multilevel.icc_null}
            iccCond={c15.multilevel.icc_cond}
            unit={respUnit}
          />
        ) : null}
      </div>

      {c15?.multilevel?.arch_demo ? (
        <MultilevelArchitecturesChart
          title={`Tres arquitecturas multinivel: Intercepto fijo, Pendiente aleatoria y Ambos (#/17 · ${activeDataset})`}
          archDemo={c15.multilevel.arch_demo}
          yLabel={respSpec?.label ?? respKey}
        />
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Escalera de modelos de heterogeneidad discreta y multinivel ({activeDataset})</h3>
        <DataTable caption="Comparación OLS → Efectos Fijos → Regímenes → Multinivel" rows={ladder} columns={ladCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Regímenes espaciales por macrorregión fisiográfica ({activeDataset})</h3>
        <DataTable caption="Pendientes diferenciadas por macrorregión" rows={regimes} columns={regCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Prueba de Chow de estabilidad por variable ({activeDataset})</h3>
        <DataTable caption="Inestabilidad estructural parámetro por parámetro" rows={chowVars} columns={chowCols} />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap15_regimes_icc} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap15SimpsonMultilevelLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
