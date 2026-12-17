import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap13Interpretations } from "../content/interpretations";
import { interpretLisaDeptRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap13Examples } from "../content/workedExamples";
import type {
  ArealExploratoryResponse,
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
  LisaDistanceSensitivityChart,
  LISA_COLORS,
  MoranScatterPlot,
} from "../components/charts/ArealCharts";
import { Cap13LisaLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter13Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter13ArealLisa({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter13Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [support, setSupport] = useState<"grid" | "departments">("grid");
  const [weightKey, setWeightKey] = useState<"queen" | "knn8">("queen");
  const [corrMode, setCorrMode] = useState<"fdr" | "raw" | "bonf">("fdr");
  const [quadFilter, setQuadFilter] = useState<string | null>(null);
  const [exp, setExp] = useState<ArealExploratoryResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setExp(null);
    apiClient
      .getArealExploratory(activeDataset)
      .then((res) => {
        if (!cancelled) setExp(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const lisa = exp?.data?.lisa?.supports?.[support]?.by_weight?.[weightKey] ?? null;

  const activeCats = useMemo(() => {
    if (!lisa) return [];
    return corrMode === "fdr"
      ? lisa.cat_fdr
      : corrMode === "bonf"
        ? lisa.cat_bonf
        : lisa.cat_raw;
  }, [lisa, corrMode]);

  const activeCounts = useMemo(() => {
    if (!lisa) return { HH: 0, LL: 0, HL: 0, LH: 0, NS: 0 };
    return corrMode === "fdr"
      ? lisa.counts_fdr
      : corrMode === "bonf"
        ? lisa.counts_bonf
        : lisa.counts_raw;
  }, [lisa, corrMode]);

  const lisaOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !lisa) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    return {
      mode: "lisa",
      valueLabel: "I_i de Moran local",
      legendItems: [
        { label: `HH · Alto–Alto (${activeCounts.HH ?? 0})`, color: LISA_COLORS.HH },
        { label: `LL · Bajo–Bajo (${activeCounts.LL ?? 0})`, color: LISA_COLORS.LL },
        { label: `HL · Atípico Alto (${activeCounts.HL ?? 0})`, color: LISA_COLORS.HL },
        { label: `LH · Atípico Bajo (${activeCounts.LH ?? 0})`, color: LISA_COLORS.LH },
        { label: `NS · No significativo (${activeCounts.NS ?? 0})`, color: LISA_COLORS.NS },
      ],
      polygons: polys.map((p, i) => {
        const cat = activeCats[i] ?? "NS";
        const matches = !quadFilter || cat === quadFilter;
        const lbl =
          "department" in p && !("cell_id" in p)
            ? p.department
            : `Celda ${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`;
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: lbl,
          rings: p.rings,
          value: lisa.local_i[i] ?? 0,
          category: matches ? cat : "NS",
          color: matches ? LISA_COLORS[cat] ?? LISA_COLORS.NS : LISA_COLORS.NS,
          extraText: `p_raw = ${(lisa.p_raw[i] ?? 1).toFixed(4)} · p_FDR = ${(lisa.p_fdr[i] ?? 1).toFixed(4)}`,
        };
      }),
    };
  }, [exp, lisa, support, activeCats, activeCounts, quadFilter]);

  const localIOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !lisa) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const maxAbs = Math.max(...lisa.local_i.map((v) => Math.abs(v)), 0.1);
    return {
      mode: "continuous_diverging",
      valueLabel: "Valor local I_i de Moran",
      unit: "I_i",
      minVal: -maxAbs,
      maxVal: maxAbs,
      polygons: polys.map((p, i) => ({
        id: "cell_id" in p ? p.cell_id : p.dept_id,
        label: "department" in p && !("cell_id" in p) ? p.department : `Celda ${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`,
        rings: p.rings,
        value: lisa.local_i[i] ?? 0,
        extraText: `z_i = ${(lisa.z[i] ?? 0).toFixed(2)} · Wz_i = ${(lisa.wz[i] ?? 0).toFixed(2)}`,
      })),
    };
  }, [exp, lisa, support]);

  const rawQuadOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !lisa) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    return {
      mode: "lisa",
      valueLabel: "Cuadrante LISA bruto (sin máscara p)",
      legendItems: [
        { label: "HH · Alto–Alto", color: LISA_COLORS.HH },
        { label: "LL · Bajo–Bajo", color: LISA_COLORS.LL },
        { label: "HL · Atípico Alto–Bajo", color: LISA_COLORS.HL },
        { label: "LH · Atípico Bajo–Alto", color: LISA_COLORS.LH },
      ],
      polygons: polys.map((p, i) => {
        const q = lisa.q_quadrant[i] ?? "HH";
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: "department" in p && !("cell_id" in p) ? p.department : `Celda ${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`,
          rings: p.rings,
          value: lisa.local_i[i] ?? 0,
          category: q,
          color: LISA_COLORS[q] ?? LISA_COLORS.NS,
          extraText: `I_i = ${(lisa.local_i[i] ?? 0).toFixed(3)}`,
        };
      }),
    };
  }, [exp, lisa, support]);

  const sigOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !lisa) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const nSig = activeCats.filter((c) => c !== "NS").length;
    return {
      mode: "choropleth_discrete",
      valueLabel: `Significancia (${corrMode.toUpperCase()})`,
      legendItems: [
        { label: `Significativa (${nSig})`, color: "#009e73" },
        { label: `No significativa (${activeCats.length - nSig})`, color: "#cbd5e1" },
      ],
      polygons: polys.map((p, i) => {
        const isSig = (activeCats[i] ?? "NS") !== "NS";
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: "department" in p && !("cell_id" in p) ? p.department : `Celda ${(p as { cell_id: string }).cell_id}`,
          rings: p.rings,
          value: isSig ? 1 : 0,
          category: isSig ? "Significativa (p < 0,05)" : "NS",
          color: isSig ? "#009e73" : "#cbd5e1",
          extraText: `p_raw = ${(lisa.p_raw[i] ?? 1).toFixed(4)} · p_FDR = ${(lisa.p_fdr[i] ?? 1).toFixed(4)}`,
        };
      }),
    };
  }, [exp, lisa, support, activeCats, corrMode]);

  const distSensRows = exp?.data?.lisa?.distance_sensitivity ?? [];
  type DistSensRow = (typeof distSensRows)[number];
  const distSensCols: ColumnDef<DistSensRow>[] = [
    { key: "band", label: "Banda distancia W", isRowHeader: true, render: (r) => <strong className="tnum">{r.band_km} km</strong> },
    { key: "nbrs", label: "Vecinas medio", align: "right", render: (r) => r.mean_neighbors.toFixed(2) },
    { key: "mi", label: "Moran I", align: "right", render: (r) => r.moran_i.toFixed(4) },
    { key: "hhf", label: "HH (FDR)", align: "right", render: (r) => r.hh_fdr },
    { key: "llf", label: "LL (FDR)", align: "right", render: (r) => r.ll_fdr },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) =>
        `Con radio de ${r.band_km} km (${r.mean_neighbors.toFixed(1)} vecinas promedio), Moran I = ${r.moran_i.toFixed(4)} y persisten ${r.hh_fdr} núcleos cálidos HH y ${r.ll_fdr} fríos LL tras FDR.`,
    },
  ];

  const deptRows = exp?.data?.lisa?.dept_lisa_summary ?? [];
  type DeptLisaRow = (typeof deptRows)[number];
  const deptCols: ColumnDef<DeptLisaRow>[] = [
    { key: "dept", label: "Departamento", isRowHeader: true, render: (r) => <strong>{r.department}</strong> },
    { key: "macro", label: "Macrorregión", render: (r) => r.macroregion },
    { key: "nc", label: "Celdas", align: "right", render: (r) => r.n_cells },
    { key: "hh", label: "HH (bruto)", align: "right", sortValue: (r) => r.hh, render: (r) => r.hh },
    { key: "hh_fdr", label: "HH (FDR)", align: "right", sortValue: (r) => r.hh_fdr, render: (r) => r.hh_fdr },
    { key: "ll", label: "LL", align: "right", sortValue: (r) => r.ll, render: (r) => r.ll },
    { key: "hl", label: "HL / LH", align: "right", render: (r) => `${r.hl} / ${r.lh}` },
    { key: "mi", label: "I_i medio", align: "right", sortValue: (r) => r.mean_local_i, render: (r) => r.mean_local_i.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretLisaDeptRow(r),
    },
  ];

  const copy = CHAPTERS_COPY.cap13;
  const interp = buildCap13Interpretations(activeDataset, exp, support, weightKey, corrMode);
  const worked = buildCap13Examples(activeDataset, exp, support, weightKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de autocorrelación local LISA ({activeDataset})</h2>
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
              Autocorrelación espacial local (LISA), panel 2×2 y sensibilidad por distancia
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Descomposición local I_i (#/14/23–34): cuadrantes HH/LL/HL/LH, filtro de falsos descubrimientos FDR Benjamini–Hochberg / Bonferroni y bandas métricas.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 420 }}>
            <label className="control-field">
              <span>Soporte geométrico</span>
              <select value={support} onChange={(e) => setSupport(e.target.value as "grid" | "departments")}>
                <option value="grid">Malla 20×20 km (775 celdas)</option>
                <option value="departments">Departamentos GADM (24)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Matriz W</span>
              <select value={weightKey} onChange={(e) => setWeightKey(e.target.value as "queen" | "knn8")}>
                <option value="queen">Contigüidad Queen</option>
                <option value="knn8">KNN (k = 8 vecinos)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Control de multiplicidad</span>
              <select value={corrMode} onChange={(e) => setCorrMode(e.target.value as "fdr" | "raw" | "bonf")}>
                <option value="fdr">FDR Benjamini–Hochberg (p_FDR &lt; 0,05)</option>
                <option value="raw">Sin corrección (p_sim &lt; 0,05)</option>
                <option value="bonf">Bonferroni estricto (α / n)</option>
              </select>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Núcleos cálidos (HH)"
            value={String(activeCounts.HH ?? 0)}
            unit={corrMode === "fdr" ? "tras FDR" : corrMode === "bonf" ? "Bonferroni" : "brutos"}
            note={`Brutos: ${lisa?.counts_raw.HH ?? 0} · FDR: ${lisa?.counts_fdr.HH ?? 0} · Bonf: ${lisa?.counts_bonf.HH ?? 0}`}
          />
          <KpiCard
            label="Núcleos fríos (LL)"
            value={String(activeCounts.LL ?? 0)}
            unit="unidades estables"
            note="Baja recurrencia rodeada de vecindario de baja actividad."
          />
          <KpiCard
            label="Atípicos locales (HL + LH)"
            value={String((activeCounts.HL ?? 0) + (activeCounts.LH ?? 0))}
            unit={`HL=${activeCounts.HL ?? 0} · LH=${activeCounts.LH ?? 0}`}
            note="Excepciones espaciales locales frente a su vecindario."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`1. Magnitud local I_i de Moran (${activeDataset})`}
            basemap={basemap}
            arealOverlay={localIOverlay}
          />
          <SpatialMapCanvas
            title={`2. Cuadrantes geométricos sin máscara (${activeDataset})`}
            basemap={basemap}
            arealOverlay={rawQuadOverlay}
          />
          <SpatialMapCanvas
            title={`3. Mapa binario de significancia (${corrMode.toUpperCase()} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={sigOverlay}
          />
          <SpatialMapCanvas
            title={`4. Clústeres LISA significativos (${corrMode.toUpperCase()} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={lisaOverlay}
          />
        </div>
      </div>

      <div className="panel-grid-2">
        {lisa ? (
          <MoranScatterPlot
            title={`Diagrama de dispersión de Moran (z vs. Wz · ${activeDataset})`}
            z={lisa.z}
            wz={lisa.wz}
            cats={activeCats}
            moranI={lisa.moran_i}
            activeFilter={quadFilter}
            onToggleFilter={setQuadFilter}
          />
        ) : null}
        {distSensRows.length > 0 ? (
          <LisaDistanceSensitivityChart
            title={`Sensibilidad LISA a bandas de distancia W (${activeDataset})`}
            rows={distSensRows}
          />
        ) : null}
      </div>

      {distSensRows.length > 0 ? (
        <div className="card">
          <h3 style={{ margin: "0 0 0.45rem" }}>
            Estabilidad de núcleos HH/LL al variar la banda de distancia W (25–150 km · {activeDataset})
          </h3>
          <DataTable
            caption="Efecto del radio de vecindad sobre Moran global y núcleos locales tras control FDR"
            rows={distSensRows}
            columns={distSensCols}
          />
        </div>
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Resumen departamental de focos LISA en la malla de 20 × 20 km ({activeDataset})
        </h3>
        <DataTable
          caption="Distribución de cuadrantes HH, LL, HL y LH por departamento real GADM"
          rows={deptRows}
          columns={deptCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap13_lisa_gi} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap13LisaLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
