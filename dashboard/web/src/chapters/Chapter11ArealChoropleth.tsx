import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap11Interpretations } from "../content/interpretations";
import { interpretChoroSchemeRow, interpretMaskDeptRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap11Examples } from "../content/workedExamples";
import type {
  ArealClassifierScheme,
  ArealExploratoryResponse,
  ArealMaskDeptRow,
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
  AdcmClassifierBarChart,
  CHORO_COLORS,
  ChoroplethBreaksHistogram,
} from "../components/charts/ArealCharts";
import { Cap11ChoroplethLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter11Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

const SCHEME_KEYS = [
  "FisherJenks",
  "NaturalBreaks",
  "Quantiles",
  "EqualInterval",
  "StdMean",
  "JenksCaspall",
  "BoxPlot",
  "HeadTailBreaks",
  "MaximumBreaks",
];

export function Chapter11ArealChoropleth({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter11Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [support, setSupport] = useState<"grid" | "departments">("grid");
  const [varKey, setVarKey] = useState<"mask_cov_equiv" | "mask_area_km2" | "mean_max_pp">("mask_cov_equiv");
  const [schemeKey, setSchemeKey] = useState<string>("FisherJenks");
  const [compMode, setCompMode] = useState<"var_contrast" | "scheme_contrast">("var_contrast");
  const [compSchemeKey, setCompSchemeKey] = useState<string>("Quantiles");
  const [showMasks, setShowMasks] = useState<boolean>(false);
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

  const vObj = exp?.data?.choropleth?.supports?.[support]?.variables?.[varKey] ?? null;
  const activeScheme = vObj?.schemes?.[schemeKey] ?? vObj?.schemes?.["FisherJenks"] ?? null;

  const choroOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp || !vObj || !activeScheme) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const bins = activeScheme.bins;
    const legendItems = bins.map((b, i) => {
      const prev = i === 0 ? vObj.min : bins[i - 1];
      return {
        label: `${prev.toFixed(1)} – ${b.toFixed(1)}`,
        color: CHORO_COLORS[i % CHORO_COLORS.length],
      };
    });
    return {
      mode: "choropleth_discrete",
      valueLabel: vObj.label,
      unit: vObj.unit,
      legendItems,
      sampleMasks: showMasks ? exp.data.choropleth.sample_masks : undefined,
      polygons: polys.map((p, i) => {
        const cls = activeScheme.class_idx[i] ?? 0;
        const val = vObj.values[i] ?? 0;
        const lbl =
          "department" in p && !("cell_id" in p)
            ? p.department
            : `Celda ${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`;
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: lbl,
          rings: p.rings,
          value: val,
          category: `Clase ${cls + 1}/${activeScheme.k_classes}`,
          color: CHORO_COLORS[cls % CHORO_COLORS.length],
          extraText: `A = ${p.area_km2.toFixed(0)} km²`,
        };
      }),
    };
  }, [exp, support, vObj, activeScheme, showMasks]);

  const compOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!exp) return null;
    const polys = support === "grid" ? exp.grid_cells : exp.dept_polygons;
    const altVarKey = compMode === "var_contrast"
      ? (varKey === "mask_cov_equiv" ? "mask_area_km2" : "mask_cov_equiv")
      : varKey;
    const altSchemeKey = compMode === "scheme_contrast" ? compSchemeKey : schemeKey;
    const altVar = exp.data?.choropleth?.supports?.[support]?.variables?.[altVarKey] ?? null;
    const altSch = altVar?.schemes?.[altSchemeKey] ?? altVar?.schemes?.["FisherJenks"] ?? null;
    if (!altVar || !altSch) return null;
    const legendItems = altSch.bins.map((b, i) => {
      const prev = i === 0 ? altVar.min : altSch.bins[i - 1];
      return {
        label: `${prev.toFixed(1)} – ${b.toFixed(1)}`,
        color: CHORO_COLORS[i % CHORO_COLORS.length],
      };
    });
    return {
      mode: "choropleth_discrete",
      valueLabel: `${altVar.label} (${altSch.label})`,
      unit: altVar.unit,
      legendItems,
      polygons: polys.map((p, i) => {
        const cls = altSch.class_idx[i] ?? 0;
        const val = altVar.values[i] ?? 0;
        const lbl =
          "department" in p && !("cell_id" in p)
            ? p.department
            : `Celda ${(p as { cell_id: string }).cell_id} (${(p as { department: string }).department})`;
        return {
          id: "cell_id" in p ? p.cell_id : p.dept_id,
          label: lbl,
          rings: p.rings,
          value: val,
          category: `Clase ${cls + 1}/${altSch.k_classes}`,
          color: CHORO_COLORS[cls % CHORO_COLORS.length],
          extraText: `A = ${p.area_km2.toFixed(0)} km² · GADF = ${(altSch.gadf * 100).toFixed(1)} %`,
        };
      }),
    };
  }, [exp, support, varKey, schemeKey, compMode, compSchemeKey]);

  const schemeRows: ArealClassifierScheme[] = useMemo(() => {
    if (!vObj) return [];
    return SCHEME_KEYS.map((k) => vObj.schemes[k]).filter(Boolean);
  }, [vObj]);

  const bestGadf = useMemo(
    () => (schemeRows.length ? Math.max(...schemeRows.map((r) => r.gadf)) : 1),
    [schemeRows]
  );

  const schemeCols: ColumnDef<ArealClassifierScheme>[] = [
    { key: "label", label: "Algoritmo de clasificación", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "k", label: "Clases (k)", align: "right", render: (r) => r.k_classes },
    { key: "gadf", label: "GADF (ajuste)", align: "right", sortValue: (r) => r.gadf, render: (r) => `${(r.gadf * 100).toFixed(1)} %` },
    { key: "adcm", label: "ADCM", align: "right", sortValue: (r) => r.adcm, render: (r) => r.adcm.toFixed(2) },
    {
      key: "bins",
      label: "Cortes superiores",
      render: (r) => r.bins.slice(0, 5).map((b) => b.toFixed(1)).join(" · "),
    },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretChoroSchemeRow(r, bestGadf, vObj?.unit ?? ""),
    },
  ];

  const maskStats = exp?.data?.choropleth?.mask_stats ?? null;
  const deptRanking = maskStats?.dept_ranking ?? [];
  const deptCols: ColumnDef<ArealMaskDeptRow>[] = [
    { key: "rk", label: "Puesto", align: "right", sortValue: (r) => r.rank_mask, render: (r) => <strong className="tnum">#{r.rank_mask}</strong> },
    { key: "dept", label: "Departamento", isRowHeader: true, render: (r) => <strong>{r.department}</strong> },
    { key: "area", label: "Área (km²)", align: "right", render: (r) => r.area_km2.toLocaleString("es-CO", { maximumFractionDigits: 0 }) },
    { key: "hits", label: "Intersec. másc.", align: "right", sortValue: (r) => r.mask_hits, render: (r) => r.mask_hits.toLocaleString("es-CO") },
    { key: "cov", label: "Cob. eq. (C_i)", align: "right", sortValue: (r) => r.mask_cov_equiv, render: (r) => r.mask_cov_equiv.toFixed(1) },
    { key: "pct", label: "% Conjunto", align: "right", render: (r) => `${r.mask_cov_pct.toFixed(2)} %` },
    { key: "pp", label: "max_pp medio", align: "right", render: (r) => `${r.mean_max_pp.toFixed(1)} mm/h` },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretMaskDeptRow(r) },
  ];

  const copy = CHAPTERS_COPY.cap11;
  const interp = buildCap11Interpretations(activeDataset, exp, support, varKey, schemeKey);
  const worked = buildCap11Examples(activeDataset, exp, support, varKey, schemeKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de geovisualización areal ({activeDataset})</h2>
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
              Geovisualización de datos areales: coropletas, variable extensiva vs. intensiva y clasificación de cortes
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Superposición de polígonos reales (columna geometry) sobre malla 20×20 km y 24 departamentos GADM: contraste intensivo vs. extensivo y cortes mapclassify (#/12–#/13).
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 460 }}>
            <label className="control-field">
              <span>Soporte geométrico</span>
              <select value={support} onChange={(e) => setSupport(e.target.value as "grid" | "departments")}>
                <option value="grid">Malla 20×20 km (775 celdas)</option>
                <option value="departments">Departamentos GADM (24 polígonos)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Variable de máscara (geometry)</span>
              <select value={varKey} onChange={(e) => setVarKey(e.target.value as "mask_cov_equiv" | "mask_area_km2" | "mean_max_pp")}>
                <option value="mask_cov_equiv">Cobertura areal equivalente (intensiva)</option>
                <option value="mask_area_km2">Área acumulada cubierta (km², extensiva)</option>
                <option value="mean_max_pp">Intensidad max_pp ponderada por área (mm/h)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Esquema de cortes principal</span>
              <select value={schemeKey} onChange={(e) => setSchemeKey(e.target.value)}>
                {SCHEME_KEYS.map((k) => (
                  <option key={k} value={k}>
                    {vObj?.schemes?.[k]?.label ?? k}
                  </option>
                ))}
              </select>
            </label>
            <label className="control-field">
              <span>Panel comparativo derecho</span>
              <select value={compMode} onChange={(e) => setCompMode(e.target.value as "var_contrast" | "scheme_contrast")}>
                <option value="var_contrast">Contraste Extensiva vs. Intensiva</option>
                <option value="scheme_contrast">2.º clasificador sobre la misma variable</option>
              </select>
            </label>
            {compMode === "scheme_contrast" ? (
              <label className="control-field">
                <span>Esquema comparado</span>
                <select value={compSchemeKey} onChange={(e) => setCompSchemeKey(e.target.value)}>
                  {SCHEME_KEYS.map((k) => (
                    <option key={k} value={k}>
                      {vObj?.schemes?.[k]?.label ?? k}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                <input type="checkbox" checked={showMasks} onChange={(e) => setShowMasks(e.target.checked)} />
                <span>Superponer 12 máscaras poligonales reales (geometry)</span>
              </span>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="GADF (homogeneidad intraclase)"
            value={activeScheme ? `${(activeScheme.gadf * 100).toFixed(1)} %` : "—"}
            unit={`${activeScheme?.k_classes ?? 5} clases`}
            note={`Mejor clasificador: ${schemeRows.find((r) => Math.abs(r.gadf - bestGadf) < 0.002)?.label ?? "—"}`}
          />
          <KpiCard
            label="ADCM (desviación en clase)"
            value={activeScheme ? activeScheme.adcm.toFixed(1) : "—"}
            unit={vObj?.unit ?? ""}
            note={`Rango observado: ${vObj ? `${vObj.min.toFixed(1)} a ${vObj.max.toFixed(1)}` : "—"}`}
          />
          <KpiCard
            label="Mediana vs. Media (asimetría)"
            value={vObj ? `${vObj.median.toFixed(1)} / ${vObj.mean.toFixed(1)}` : "—"}
            unit={vObj?.unit ?? ""}
            note={vObj && vObj.mean > vObj.median * 1.2 ? "Cola pesada a la derecha (asym > 0)." : "Distribución moderadamente simétrica."}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Coropleta principal (${activeScheme?.label ?? schemeKey} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={choroOverlay}
          />
          <SpatialMapCanvas
            title={
              compMode === "var_contrast"
                ? `Contraste ${varKey === "mask_cov_equiv" ? "Área acumulada extensiva (km²)" : "Cobertura intensiva C_i"} (${activeDataset})`
                : `2.º clasificador (${compSchemeKey} · ${activeDataset})`
            }
            basemap={basemap}
            arealOverlay={compOverlay}
          />
        </div>
      </div>

      {vObj && activeScheme ? (
        <div className="panel-grid-2">
          <ChoroplethBreaksHistogram
            title={`Distribución continua (KDE + rug) y cortes de ${activeScheme.label} (${activeDataset})`}
            histogram={vObj.histogram}
            kdeCurve={vObj.kde_curve}
            rugValues={vObj.rug_values}
            bins={activeScheme.bins}
            gadf={activeScheme.gadf}
            adcm={activeScheme.adcm}
            unit={vObj.unit}
            varLabel={vObj.label}
          />
          <AdcmClassifierBarChart
            title={`Ranking ADCM / GADF de 9 clasificadores (#/13/18 · ${activeDataset})`}
            ranking={vObj.classifier_ranking ?? schemeRows}
            activeScheme={schemeKey}
            unit={vObj.unit}
          />
        </div>
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Comparación cuantitativa de nueve esquemas de clasificación ({support === "grid" ? "775 celdas" : "24 departamentos"} · {activeDataset})
        </h3>
        <DataTable
          caption="Métricas GADF, ADCM y umbrales de clase generados con mapclassify"
          rows={schemeRows}
          columns={schemeCols}
        />
      </div>

      {maskStats ? (
        <div className="card">
          <h3 style={{ margin: "0 0 0.25rem" }}>
            Caracterización poligonal completa por máscaras reales geometry ({activeDataset})
          </h3>
          <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
            {maskStats.mask_definition} Fuente: {maskStats.geometry_source} (n = {maskStats.n_masks.toLocaleString("es-CO")} máscaras).
          </p>
          <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
            <KpiCard
              label="Mediana de área por máscara"
              value={`${maskStats.median_area_km2.toLocaleString("es-CO", { maximumFractionDigits: 0 })} km²`}
              unit={`Q25=${maskStats.q25_area_km2.toFixed(0)} · Máx=${maskStats.max_area_km2.toFixed(0)}`}
              note="Escala areal real de los escudos convectivos sobre malla de 400 km²."
            />
            <KpiCard
              label="Alcance espacial promedio"
              value={`${maskStats.avg_cells_per_mask.toFixed(1)} celdas`}
              unit={`${maskStats.avg_depts_per_mask.toFixed(2)} depts / máscara`}
              note="Cada escudo cubre simultáneamente varias unidades territoriales contiguas."
            />
            <KpiCard
              label="Autocorrelación areal de cobertura"
              value={`Moran I = ${maskStats.moran_mask_cov.toFixed(3)}`}
              unit="soporte departamental"
              note="Mide la continuidad espacial entre departamentos vecinos."
            />
          </div>
          <DataTable
            caption="Ranking departamental por cobertura areal equivalente (máscaras reales geometry)"
            rows={deptRanking}
            columns={deptCols}
          />
        </div>
      ) : null}

      <MathBlock {...TOPIC_FORMULAS.cap11_gadf} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap11ChoroplethLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
