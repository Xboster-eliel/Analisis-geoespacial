import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap17Interpretations } from "../content/interpretations";
import {
  interpretArealCoefRow,
  interpretSarImpactRow,
  interpretSarTournamentRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap17Examples } from "../content/workedExamples";
import type {
  ArealDependenceResponse,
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
  ResidualMoranComparisonChart,
  SarHierarchyDiagram,
  SarImpactsGroupedChart,
} from "../components/charts/ArealCharts";
import { Cap17SarSpilloverLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter17Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter17SarModels({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter17Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_cov" | "mean_max_pp">("log_cov");
  const [modelKey, setModelKey] = useState<string>("SDM");
  const [mapMetric, setMapMetric] = useState<"pred" | "resid">("pred");
  const [anchorKey, setAnchorKey] = useState<string>("choco");
  const [shockType, setShockType] = useState<"sar_global" | "slx_local" | "sem_isolated">("sar_global");
  const [dep, setDep] = useState<ArealDependenceResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setDep(null);
    apiClient
      .getArealDependence(activeDataset)
      .then((res) => {
        if (!cancelled) setDep(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const sar = dep?.data?.responses?.[respKey]?.cap17_sar ?? null;
  const activeModel = sar?.models?.[modelKey] ?? sar?.models?.["SAR"] ?? null;
  const shockObj = sar?.shock_maps?.[anchorKey] ?? null;
  const respUnit = respKey === "log_cov" ? "ln(C+1)" : "mm/h";

  const predOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!dep || !activeModel) return null;
    const isResid = mapMetric === "resid";
    const vals = isResid ? activeModel.resid : activeModel.pred;
    const minV = isResid
      ? -Math.max(...vals.map((v) => Math.abs(v)), 0.05)
      : vals.length
        ? Math.min(...vals)
        : 0;
    const maxV = isResid
      ? Math.max(...vals.map((v) => Math.abs(v)), 0.05)
      : vals.length
        ? Math.max(...vals, minV + 1e-4)
        : 1;
    return {
      mode: isResid ? "continuous_diverging" : "continuous_viridis",
      valueLabel: isResid ? `Residuo ${activeModel.key} (Y − Ŷ)` : `Predicción ${activeModel.key}`,
      unit: respUnit,
      minVal: minV,
      maxVal: maxV,
      polygons: dep.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: isResid
          ? `Predicción = ${(activeModel.pred[i] ?? 0).toFixed(3)}`
          : `Residuo = ${(activeModel.resid[i] ?? 0).toFixed(3)}`,
      })),
    };
  }, [dep, activeModel, mapMetric, respUnit]);

  const shockOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!dep || !shockObj) return null;
    const vec = shockObj[shockType];
    const anchorGeom = dep.grid_cells.find((g) => g.cell_id === shockObj.cell_id);
    return {
      mode: "shock",
      valueLabel:
        shockType === "sar_global"
          ? "Spillover global SAR (I − ρW)⁻¹"
          : shockType === "slx_local"
            ? "Spillover local SLX (I + W)"
            : "Sin spillover (SEM)",
      unit: "onda rel.",
      minVal: 0,
      maxVal: 1,
      anchorCell: {
        x_km: shockObj.x_km,
        y_km: shockObj.y_km,
        label: shockObj.label,
        rings: anchorGeom?.rings,
      },
      polygons: dep.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vec[i] ?? 0,
        extraText: `Onda relativa = ${((vec[i] ?? 0) * 100).toFixed(1)} %`,
      })),
    };
  }, [dep, shockObj, shockType]);

  const tournament = sar?.tournament ?? [];
  const bestAic = tournament.length ? Math.min(...tournament.map((t) => t.aic)) : 0;

  type TourRow = (typeof tournament)[number];
  const tourCols: ColumnDef<TourRow>[] = [
    { key: "lbl", label: "Modelo espacial", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "rho", label: "ρ (Wy)", align: "right", render: (r) => r.rho.toFixed(3) },
    { key: "lam", label: "λ (Wu)", align: "right", render: (r) => r.lambda.toFixed(3) },
    { key: "ll", label: "Log-Verosim.", align: "right", render: (r) => r.logll.toFixed(1) },
    { key: "aic", label: "AIC", align: "right", sortValue: (r) => r.aic, render: (r) => r.aic.toFixed(1) },
    { key: "r2", label: "Pseudo-R²", align: "right", render: (r) => r.r2.toFixed(4) },
    { key: "mi", label: "Moran resid.", align: "right", render: (r) => r.moran_resid_i.toFixed(4) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretSarTournamentRow(r, bestAic),
    },
  ];

  const coefs = activeModel?.coefficients ?? [];
  type CoefRow = (typeof coefs)[number];
  const coefCols: ColumnDef<CoefRow>[] = [
    { key: "lbl", label: "Parámetro", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "beta", label: "Estimado", align: "right", render: (r) => r.beta.toFixed(4) },
    { key: "se", label: "SE", align: "right", render: (r) => r.se.toFixed(4) },
    { key: "z", label: "z / t", align: "right", render: (r) => r.z_or_t.toFixed(2) },
    { key: "p", label: "p-valor", align: "right", render: (r) => (r.p_val < 0.0001 ? "< 0,0001" : r.p_val.toFixed(4)) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretArealCoefRow(r) },
  ];

  const impacts = activeModel?.impacts ?? [];
  type ImpRow = (typeof impacts)[number];
  const impCols: ColumnDef<ImpRow>[] = [
    { key: "lbl", label: "Covariable", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "dir", label: "Directo", align: "right", render: (r) => r.direct.toFixed(4) },
    { key: "ind", label: "Indirecto (Spillover)", align: "right", render: (r) => r.indirect.toFixed(4) },
    { key: "tot", label: "Total", align: "right", render: (r) => r.total.toFixed(4) },
    { key: "fb", label: "Feedback", align: "right", render: (r) => r.feedback.toFixed(4) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretSarImpactRow(r) },
  ];

  const copy = CHAPTERS_COPY.cap17;
  const interp = buildCap17Interpretations(activeDataset, dep, respKey);
  const worked = buildCap17Examples(activeDataset, dep, respKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de dependencia espacial SAR ({activeDataset})</h2>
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
              Dependencia espacial I: familia autoregresiva SAR e impactos Directo, Indirecto y Total
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Torneo ML entre las 8 especificaciones anidadas (OLS → GNS Manski · #/20/02) y simulación de propagación de choques sobre Colombia.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 460 }}>
            <label className="control-field">
              <span>Respuesta de máscaras</span>
              <select value={respKey} onChange={(e) => setRespKey(e.target.value as "log_cov" | "mean_max_pp")}>
                <option value="log_cov">Cobertura logarítmica de máscaras ln(C_i + 1)</option>
                <option value="mean_max_pp">Intensidad max_pp ponderada por área (mm/h)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Modelo inspeccionado</span>
              <select value={modelKey} onChange={(e) => setModelKey(e.target.value)}>
                {tournament.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="control-field">
              <span>Capa del mapa izquierdo</span>
              <select value={mapMetric} onChange={(e) => setMapMetric(e.target.value as "pred" | "resid")}>
                <option value="pred">Predicción espacial Ŷ</option>
                <option value="resid">Residuos (Y − Ŷ)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Celda origen de choque</span>
              <select value={anchorKey} onChange={(e) => setAnchorKey(e.target.value)}>
                {(dep?.anchors ?? []).map((a) => (
                  <option key={a.key} value={a.key}>
                    {a.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="control-field">
              <span>Alcance del choque</span>
              <select value={shockType} onChange={(e) => setShockType(e.target.value as "sar_global" | "slx_local" | "sem_isolated")}>
                <option value="sar_global">SAR global (I − ρW)⁻¹</option>
                <option value="slx_local">SLX local (solo vecinas W)</option>
                <option value="sem_isolated">SEM sin spillover</option>
              </select>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Ganador por AIC"
            value={sar?.best_aic_model ?? "—"}
            unit={activeModel ? `AIC (${activeModel.key}) = ${activeModel.aic.toFixed(1)}` : ""}
            note={`ρ = ${activeModel?.rho.toFixed(3) ?? "—"} · λ = ${activeModel?.lambda.toFixed(3) ?? "—"}${sar?.best_aic_model === "GNS" ? " · GNS débilmente identificado" : ""}`}
          />
          <KpiCard
            label="Moran residual"
            value={activeModel ? activeModel.moran_resid_i.toFixed(4) : "—"}
            unit={activeModel ? `p = ${activeModel.moran_resid_p.toFixed(4)}` : ""}
            note={`OLS = ${tournament[0]?.moran_resid_i.toFixed(4) ?? "—"} → ${activeModel?.key ?? ""}`}
          />
          <KpiCard
            label="Tipo de spillover"
            value={activeModel?.key ?? "—"}
            unit=""
            note={activeModel?.spillover_type ?? ""}
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`${mapMetric === "resid" ? "Residuos" : "Predicción espacial"} ${modelKey} (${activeDataset})`}
            basemap={basemap}
            arealOverlay={predOverlay}
          />
          <SpatialMapCanvas
            title={`Propagación espacial de choque desde ${shockObj?.label ?? anchorKey}`}
            basemap={basemap}
            arealOverlay={shockOverlay}
          />
        </div>
      </div>

      {tournament.length > 0 && sar ? (
        <div className="panel-grid-2">
          <SarHierarchyDiagram tournament={tournament} bestModel={sar.best_aic_model} />
          <ResidualMoranComparisonChart
            title={`Eliminación progresiva del Moran I residual OLS → SAR/GNS (${activeDataset})`}
            items={tournament.map((t) => ({
              key: t.key,
              label: t.label,
              moran_i: t.moran_resid_i,
              p_val: t.moran_resid_p,
            }))}
          />
        </div>
      ) : null}

      {impacts.length > 0 ? (
        <SarImpactsGroupedChart
          title={`Impactos LeSage & Pace (${modelKey} · ${activeDataset})`}
          impacts={impacts}
          unit={respUnit}
        />
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Torneo completo de la familia SAR (#/20/02 · {activeDataset})</h3>
        <DataTable caption="Comparación de verosimilitud, AIC, BIC y eliminación de autocorrelación residual" rows={tournament} columns={tourCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Impactos Directo, Indirecto (Spillover) y Total · {modelKey} ({activeDataset})</h3>
        <DataTable caption="Descomposición espacial de derivadas parciales S_k(W)" rows={impacts} columns={impCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Parámetros estimados de {modelKey} ({activeDataset})</h3>
        <DataTable caption="Coeficientes estructurales y parámetros autorregresivos" rows={coefs} columns={coefCols} />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap17_sar_impacts} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap17SarSpilloverLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
