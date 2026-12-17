import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap12Interpretations } from "../content/interpretations";
import { interpretWeightSchemeRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap12Examples } from "../content/workedExamples";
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
  MoranCorrelogramChart,
  MoranNormalBellChart,
  MoranPermutationChart,
  MoranScatterPlot,
  WeightCardinalityChart,
  WeightMatrixHeatmap,
} from "../components/charts/ArealCharts";
import { Cap12WeightsMoranLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter12Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

const WEIGHT_KEYS = ["queen", "rook", "knn4", "knn8", "dist", "kernel"];

export function Chapter12ArealWeightsGisa({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter12Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [support, setSupport] = useState<"grid" | "departments">("grid");
  const [weightKey, setWeightKey] = useState<string>("queen");
  const [showEdges, setShowEdges] = useState<boolean>(true);
  const [focalId, setFocalId] = useState<string>("");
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

  const gisa = exp?.data?.weights_gisa ?? null;
  const activeScheme = gisa?.supports?.[support]?.schemes?.[weightKey] ?? null;
  const deptMatrix = exp?.dept_w_matrices?.[weightKey] ?? null;
  const focalItems = exp?.focal_neighbors?.[support]?.items ?? [];
  const activeFocal =
    focalItems.find((it) => it.id === focalId) ?? focalItems[0] ?? null;

  const edgesOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !activeScheme) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const nbrSet = new Set(activeFocal?.neighbors?.[weightKey] ?? []);
    const edges = showEdges ? exp.weights_edges[support]?.[weightKey] ?? [] : [];
    const nFocalNbrs = nbrSet.size;
    return {
      mode: "choropleth_discrete",
      valueLabel: `Vecindario de ${activeFocal?.label ?? "unidad focal"}`,
      unit: `${weightKey.toUpperCase()} · ${nFocalNbrs} vecinas`,
      edges,
      legendItems: [
        { label: "Unidad focal (i)", color: "#d55e00" },
        { label: `Vecinas activas W (${nFocalNbrs})`, color: "#0072b2" },
        { label: "Otras unidades (w = 0)", color: "#cbd5e1" },
      ],
      polygons: polys.map((p) => {
        const pid = "cell_id" in p ? p.cell_id : p.dept_id;
        const isF = activeFocal && pid === activeFocal.id;
        const isN = nbrSet.has(pid);
        return {
          id: pid,
          label: "department" in p && !("cell_id" in p) ? p.department : `${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`,
          rings: p.rings,
          value: isF ? 2 : isN ? 1 : 0,
          category: isF ? "Focal (i)" : isN ? `Vecina (${weightKey})` : "No vecina",
          color: isF ? "#d55e00" : isN ? "#0072b2" : "#cbd5e1",
          extraText: isF ? `Grado k = ${nFocalNbrs}` : isN ? `Peso estandarizado = ${(1 / Math.max(1, nFocalNbrs)).toFixed(3)}` : "Peso = 0",
        };
      }),
    };
  }, [exp, activeScheme, support, weightKey, showEdges, activeFocal]);

  const joinBinaryOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !activeScheme) return null;
    const covVar = exp.data.choropleth.supports[support]?.variables?.mask_cov_equiv;
    if (!covVar) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const rawVals = covVar.values;
    const med = covVar.median;
    const bins = activeScheme.moran_scatter?.y_bin_median ?? rawVals.map((v) => (v >= med ? 1 : 0));
    return {
      mode: "choropleth_discrete",
      valueLabel: "Clasificación binaria sobre la mediana (Join Counts)",
      unit: `mediana = ${med.toFixed(1)}`,
      legendItems: [
        { label: "Negro (B ≥ mediana)", color: "#0f172a" },
        { label: "Blanco (W < mediana)", color: "#f1f5f9" },
      ],
      polygons: polys.map((p, i) => {
        const b = bins[i] ?? 0;
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: "department" in p && !("cell_id" in p) ? p.department : `${(p as { cell_id: string }).cell_id}`,
          rings: p.rings,
          value: b,
          category: b === 1 ? "Negro (≥ mediana)" : "Blanco (< mediana)",
          color: b === 1 ? "#0f172a" : "#f1f5f9",
          extraText: `Cobertura = ${(rawVals[i] ?? 0).toFixed(2)}`,
        };
      }),
    };
  }, [exp, activeScheme, support]);

  const lagOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !activeScheme) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const wy = activeScheme.wy_cov;
    const minWy = wy.length ? Math.min(...wy) : 0;
    const maxWy = wy.length ? Math.max(...wy, minWy + 1e-4) : 1;
    return {
      mode: "continuous_viridis",
      valueLabel: "Rezago espacial Wy (promedio de vecinas)",
      unit: "cob. eq.",
      minVal: minWy,
      maxVal: maxWy,
      polygons: polys.map((p, i) => ({
        id: "cell_id" in p ? p.cell_id : p.dept_id,
        label: "department" in p && !("cell_id" in p) ? p.department : `${(p as { cell_id: string }).cell_id}`,
        rings: p.rings,
        value: wy[i] ?? 0,
      })),
    };
  }, [exp, activeScheme, support]);

  const tableRows = useMemo(() => {
    if (!gisa) return [];
    return WEIGHT_KEYS.map((k) => {
      const s = gisa.supports[support].schemes[k];
      return {
        key: k,
        label: s.label,
        mean_neighbors: s.summary.mean_neighbors,
        pct_nonzero: s.summary.pct_nonzero,
        moran_i: s.moran.I,
        moran_z: s.moran.z_sim,
        moran_p: s.moran.p_sim,
        jc_bb: s.join_counts.bb,
        jc_bw: s.join_counts.bw,
      };
    });
  }, [gisa, support]);

  type WRow = (typeof tableRows)[number];
  const cols: ColumnDef<WRow>[] = [
    { key: "label", label: "Esquema W", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "mean_n", label: "Vecinas medio", align: "right", render: (r) => r.mean_neighbors.toFixed(2) },
    { key: "nz", label: "% no ceros", align: "right", render: (r) => `${r.pct_nonzero.toFixed(2)} %` },
    { key: "moran", label: "Moran I", align: "right", sortValue: (r) => r.moran_i, render: (r) => r.moran_i.toFixed(4) },
    { key: "mz", label: "z_sim", align: "right", render: (r) => r.moran_z.toFixed(2) },
    { key: "mp", label: "p_sim", align: "right", render: (r) => r.moran_p.toFixed(4) },
    { key: "jc", label: "Join BB / BW", align: "right", render: (r) => `${r.jc_bb.toFixed(0)} / ${r.jc_bw.toFixed(0)}` },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretWeightSchemeRow(r),
    },
  ];

  const copy = CHAPTERS_COPY.cap12;
  const interp = buildCap12Interpretations(activeDataset, exp, support, weightKey);
  const worked = buildCap12Examples(activeDataset, exp, support, weightKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de vecindad W y GISA ({activeDataset})</h2>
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
              Matriz de pesos espaciales W, rezago espacial y autocorrelación global (GISA)
            </h2>
              <p className="kpi-note" style={{ margin: 0 }}>
                Alterne la matriz W, inspeccione las vecinas activas de una unidad focal, visualice el mapa binario Join Counts y contraste la I de Moran (#/14/00–25).
              </p>
            </div>
            <div className="controls-grid" style={{ minWidth: 460 }}>
              <label className="control-field">
                <span>Soporte espacial</span>
                <select value={support} onChange={(e) => { setSupport(e.target.value as "grid" | "departments"); setFocalId(""); }}>
                  <option value="grid">Malla 20×20 km (775 celdas)</option>
                  <option value="departments">Departamentos GADM (24)</option>
                </select>
              </label>
              <label className="control-field">
                <span>Definición de vecindad W</span>
                <select value={weightKey} onChange={(e) => setWeightKey(e.target.value)}>
                  {WEIGHT_KEYS.map((k) => (
                    <option key={k} value={k}>
                      {gisa?.supports?.[support]?.schemes?.[k]?.label ?? k}
                    </option>
                  ))}
                </select>
              </label>
              {focalItems.length > 0 ? (
                <label className="control-field">
                  <span>Unidad focal (inspección vecinal)</span>
                  <select value={activeFocal?.id ?? ""} onChange={(e) => setFocalId(e.target.value)}>
                    {focalItems.map((it) => (
                      <option key={it.id} value={it.id}>
                        {it.label}
                      </option>
                    ))}
                  </select>
                </label>
              ) : null}
              <label className="control-field" style={{ justifyContent: "flex-end" }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                  <input type="checkbox" checked={showEdges} onChange={(e) => setShowEdges(e.target.checked)} />
                  <span>Dibujar aristas del grafo W</span>
                </span>
              </label>
            </div>
          </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Índice Global I de Moran"
            value={activeScheme ? activeScheme.moran.I.toFixed(4) : "—"}
            unit={activeScheme ? `p = ${activeScheme.moran.p_sim.toFixed(4)}` : ""}
            note={`z = ${activeScheme?.moran.z_sim.toFixed(2) ?? "—"} (999 permutaciones)`}
          />
          <KpiCard
            label="Grado vecinal medio k̄"
            value={activeScheme ? activeScheme.summary.mean_neighbors.toFixed(2) : "—"}
            unit={`mín=${activeScheme?.summary.min_neighbors ?? "—"} · máx=${activeScheme?.summary.max_neighbors ?? "—"}`}
            note={`Densidad de W = ${activeScheme?.summary.pct_nonzero.toFixed(2) ?? "—"} %`}
          />
          <KpiCard
            label="Join Counts (BB observado vs. E[BB])"
            value={activeScheme ? `${activeScheme.join_counts.bb.toFixed(0)} / ${activeScheme.join_counts.mean_bb.toFixed(1)}` : "—"}
            unit={`p = ${activeScheme?.join_counts.p_sim_bb.toFixed(4) ?? "—"}`}
            note={`Pares mixtos BW = ${activeScheme?.join_counts.bw.toFixed(0) ?? "—"} (cobertura ≥ mediana).`}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Grafo W y vecindario focal (${activeFocal?.label ?? weightKey} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={edgesOverlay}
          />
          <SpatialMapCanvas
            title={`Superficie de rezago espacial Wy (${activeDataset})`}
            basemap={basemap}
            arealOverlay={lagOverlay}
          />
        </div>
      </div>

      <div className="panel-grid-2">
        <SpatialMapCanvas
          title={`Mapa binario sobre la mediana · Join Counts (#/14/14 · ${activeDataset})`}
          basemap={basemap}
          arealOverlay={joinBinaryOverlay}
        />
        {activeScheme?.moran_scatter ? (
          <MoranScatterPlot
            title={`Diagrama de Moran (z vs. Wz · I = ${activeScheme.moran.I.toFixed(4)})`}
            z={activeScheme.moran_scatter.z}
            wz={activeScheme.moran_scatter.wz}
            cats={
              activeScheme.moran_scatter.q ??
              activeScheme.moran_scatter.z.map((zv, idx) => {
                const wzv = activeScheme.moran_scatter!.wz[idx] ?? 0;
                return zv >= 0 ? (wzv >= 0 ? "HH" : "HL") : (wzv >= 0 ? "LH" : "LL");
              })
            }
            moranI={activeScheme.moran.I}
            activeFilter={quadFilter}
            onToggleFilter={setQuadFilter}
          />
        ) : null}
      </div>

      <div className="panel-grid-2">
        {activeScheme ? (
          <MoranPermutationChart
            title={`Prueba de permutaciones Monte Carlo (999 réplicas · ${activeDataset})`}
            observedI={activeScheme.moran.I}
            expectedI={activeScheme.moran.EI}
            pSim={activeScheme.moran.p_sim}
            hist={activeScheme.moran.perm_hist}
          />
        ) : null}
        {activeScheme ? (
          <MoranNormalBellChart
            title={`Aproximación Normal N(0,1) bajo H₀ (#/14/21 · ${activeDataset})`}
            zSim={activeScheme.moran.z_sim}
            moranI={activeScheme.moran.I}
            pSim={activeScheme.moran.p_sim}
          />
        ) : null}
      </div>

      <div className="panel-grid-2">
        {gisa ? (
          <MoranCorrelogramChart
            title={`Correlograma espacial de Moran en anillos de 50 km (${activeDataset})`}
            correlogram={gisa.correlogram}
          />
        ) : null}
        {activeScheme ? (
          <WeightCardinalityChart
            title={`Cardinalidad de vecinas k (${activeScheme.label})`}
            hist={activeScheme.cardinality_hist}
          />
        ) : null}
      </div>

      {deptMatrix && exp ? (
        <WeightMatrixHeatmap
          title={`Matriz estandarizada W_std (24 departamentos GADM · ${weightKey})`}
          subtitle="Cada fila suma 1,00; muestra conexiones directas entre departamentos vecinos."
          matrix={deptMatrix}
          labels={exp.dept_polygons.map((d) => d.department)}
          mode="sequential"
        />
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Sensibilidad de autocorrelación global GISA según definición de vecindad ({activeDataset})
        </h3>
        <DataTable
          caption="Comparación de 6 matrices de pesos espaciales W sobre soporte areal"
          rows={tableRows}
          columns={cols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap12_weights_moran} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap12WeightsMoranLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
