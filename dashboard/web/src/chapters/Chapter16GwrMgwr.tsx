import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap16Interpretations } from "../content/interpretations";
import {
  interpretGwrBetaRow,
  interpretGwrKernelRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap16Examples } from "../content/workedExamples";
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
  GwrBandwidthCurveChart,
  GwrKernelDecayChart,
  MgwrBandwidthBarChart,
} from "../components/charts/ArealCharts";
import { Cap16GwrKernelLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter16Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter16GwrMgwr({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter16Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_cov" | "mean_max_pp">("log_cov");
  const [coefVar, setCoefVar] = useState<string>("dist_coast_std");
  const [filterSig, setFilterSig] = useState<boolean>(false);
  const [diagLayer, setDiagLayer] = useState<"local_r2" | "pred_gwr" | "resid_gwr" | "pred_mgwr" | "resid_mgwr" | "local_cn">("local_r2");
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

  const gwr = het?.data?.responses?.[respKey]?.cap16_gwr_mgwr ?? null;
  const respUnit = respKey === "log_cov" ? "ln(C+1)" : "mm/h";

  const { gwrBetaOverlay, mgwrBetaOverlay } = useMemo(() => {
    if (!het || !gwr) return { gwrBetaOverlay: null, mgwrBetaOverlay: null };
    const gVals = gwr.cell_maps.gwr_betas[coefVar] ?? [];
    const mVals = gwr.cell_maps.mgwr_betas[coefVar] ?? gVals;
    const gT = gwr.cell_maps.gwr_tvals[coefVar] ?? [];
    const gSig = gwr.cell_maps.gwr_t_sig?.[coefVar];
    const mSig = gwr.cell_maps.mgwr_t_sig?.[coefVar];
    const allAbs = [...gVals, ...mVals].map((v) => Math.abs(v));
    const maxAbs = allAbs.length ? Math.max(...allAbs, 0.05) : 1;

    const buildCoefMap = (
      modeLbl: "GWR" | "MGWR",
      rawVec: number[],
      sigArr?: number[]
    ): ArealMapOverlay => ({
      mode: "continuous_diverging",
      valueLabel: `β̂_${coefVar} (${modeLbl}${filterSig ? ", sig." : ""})`,
      unit: "β est.",
      minVal: -maxAbs,
      maxVal: maxAbs,
      polygons: het.grid_cells.map((c, i) => {
        const raw = rawVec[i] ?? 0;
        const tVal = gT[i] ?? 0;
        const isSig = sigArr ? sigArr[i] === 1 : Math.abs(tVal) >= gwr.t_crit_95;
        const shown = filterSig && !isSig ? 0 : raw;
        return {
          id: c.cell_id,
          label: `Celda ${c.cell_id} (${c.department})`,
          rings: c.rings,
          value: shown,
          color: filterSig && !isSig ? "#cbd5e1" : undefined,
          extraText: `β̂ = ${raw.toFixed(3)} · ${isSig ? "Sig." : "NS"} (R²=${(gwr.cell_maps.local_r2[i] ?? 0).toFixed(2)})`,
        };
      }),
    });

    return {
      gwrBetaOverlay: buildCoefMap("GWR", gVals, gSig),
      mgwrBetaOverlay: buildCoefMap("MGWR", mVals, mSig),
    };
  }, [het, gwr, coefVar, filterSig]);

  const diagOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!het || !gwr) return null;
    const cm = gwr.cell_maps;
    const isResid = diagLayer === "resid_gwr" || diagLayer === "resid_mgwr";
    const vals =
      diagLayer === "local_r2"
        ? cm.local_r2
        : diagLayer === "local_cn"
          ? cm.local_cn
          : diagLayer === "pred_gwr"
            ? (cm.pred_gwr ?? [])
            : diagLayer === "resid_gwr"
              ? cm.resid_gwr
              : diagLayer === "pred_mgwr"
                ? (cm.pred_mgwr ?? [])
                : (cm.resid_mgwr ?? []);
    const minV = isResid
      ? -Math.max(...vals.map((v) => Math.abs(v)), 0.05)
      : diagLayer === "local_r2"
        ? 0
        : vals.length
          ? Math.min(...vals)
          : 0;
    const maxV = isResid
      ? Math.max(...vals.map((v) => Math.abs(v)), 0.05)
      : diagLayer === "local_r2"
        ? 1
        : vals.length
          ? Math.max(...vals, minV + 1e-4)
          : 1;
    const lblMap: Record<typeof diagLayer, string> = {
      local_r2: "Bondad de ajuste R² local (GWR)",
      pred_gwr: "Predicción espacial GWR Ŷ",
      resid_gwr: "Residuo local GWR (Y − Ŷ)",
      pred_mgwr: "Predicción espacial MGWR Ŷ",
      resid_mgwr: "Residuo multiescala MGWR (Y − Ŷ)",
      local_cn: "Número de condición local (CN)",
    };
    const unitMap: Record<typeof diagLayer, string> = {
      local_r2: "R²",
      pred_gwr: respUnit,
      resid_gwr: respUnit,
      pred_mgwr: respUnit,
      resid_mgwr: respUnit,
      local_cn: "CN",
    };
    return {
      mode: isResid ? "continuous_diverging" : "continuous_viridis",
      valueLabel: lblMap[diagLayer],
      unit: unitMap[diagLayer],
      minVal: minV,
      maxVal: maxV,
      polygons: het.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: `R² local = ${(cm.local_r2[i] ?? 0).toFixed(3)} · CN = ${(cm.local_cn[i] ?? 1).toFixed(1)}`,
      })),
    };
  }, [het, gwr, diagLayer, respUnit]);

  const compRows = gwr?.comparison ?? [];
  type CompRow = (typeof compRows)[number];
  const compCols: ColumnDef<CompRow>[] = [
    { key: "model", label: "Modelo espacial", isRowHeader: true, render: (r) => <strong>{r.model}</strong> },
    { key: "bw", label: "Ancho banda", render: (r) => r.bw },
    { key: "enp", label: "ENP", align: "right", render: (r) => r.enp.toFixed(1) },
    { key: "r2a", label: "R² ajust.", align: "right", sortValue: (r) => r.r2_adj, render: (r) => r.r2_adj.toFixed(4) },
    { key: "aicc", label: "AICc", align: "right", sortValue: (r) => r.aicc, render: (r) => r.aicc.toFixed(1) },
    { key: "mi", label: "Moran resid.", align: "right", render: (r) => r.moran_resid_i.toFixed(4) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) =>
        `Explica ${(r.r2_adj * 100).toFixed(1)} % ajustado con AICc = ${r.aicc.toFixed(1)} y autocorrelación residual I = ${r.moran_resid_i.toFixed(4)}.`,
    },
  ];

  const kernRows = gwr?.kernel_table ?? [];
  const bestKernAicc = kernRows.length ? Math.min(...kernRows.map((k) => k.aicc)) : 0;
  type KernRow = (typeof kernRows)[number];
  const kernCols: ColumnDef<KernRow>[] = [
    { key: "lbl", label: "Kernel GWR", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "bw", label: "b*", align: "right", render: (r) => `${r.bw.toFixed(1)} ${r.bw_unit}` },
    { key: "aicc", label: "AICc", align: "right", sortValue: (r) => r.aicc, render: (r) => r.aicc.toFixed(1) },
    { key: "r2a", label: "R² adj", align: "right", render: (r) => r.r2_adj.toFixed(4) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretGwrKernelRow(r, bestKernAicc) },
  ];

  const betaRows = gwr?.gwr_summary ?? [];
  type BetaRow = (typeof betaRows)[number];
  const betaCols: ColumnDef<BetaRow>[] = [
    { key: "lbl", label: "Covariable local β_k(u, v)", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "ols", label: "β OLS", align: "right", render: (r) => r.ols_beta.toFixed(3) },
    { key: "min", label: "Mín", align: "right", render: (r) => r.min.toFixed(3) },
    { key: "med", label: "Mediana", align: "right", render: (r) => r.median.toFixed(3) },
    { key: "max", label: "Máx", align: "right", render: (r) => r.max.toFixed(3) },
    { key: "sig", label: "% Sig.", align: "right", render: (r) => `${r.pct_sig.toFixed(1)} %` },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretGwrBetaRow(r) },
  ];

  const copy = CHAPTERS_COPY.cap16;
  const interp = buildCap16Interpretations(activeDataset, het, respKey);
  const worked = buildCap16Examples(activeDataset, het, respKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de modelado local GWR y MGWR ({activeDataset})</h2>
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
              Heterogeneidad espacial II: Regresión Geográficamente Ponderada (GWR y MGWR)
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Cartografía de pendientes locales β̂_k(u_i, v_i), calibración multiescala MGWR y contraste de kernels por AICc.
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
              <span>Coeficiente local β_k (GWR vs. MGWR)</span>
              <select value={coefVar} onChange={(e) => setCoefVar(e.target.value)}>
                <option value="dist_coast_std">β̂ Distancia a la costa</option>
                <option value="mean_duration_std">β̂ Duración convectiva</option>
                <option value="log_area_tb_std">β̂ Área nubosa</option>
                <option value="const">β̂₀ Intercepto local</option>
              </select>
            </label>
            <label className="control-field">
              <span>Superficie diagnóstica</span>
              <select value={diagLayer} onChange={(e) => setDiagLayer(e.target.value as typeof diagLayer)}>
                <option value="local_r2">Bondad de ajuste R² local (GWR)</option>
                <option value="pred_gwr">Predicción GWR Ŷ</option>
                <option value="resid_gwr">Residuo GWR (Y − Ŷ)</option>
                <option value="pred_mgwr">Predicción MGWR Ŷ</option>
                <option value="resid_mgwr">Residuo MGWR (Y − Ŷ)</option>
                <option value="local_cn">Número de condición local (CN)</option>
              </select>
            </label>
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                <input type="checkbox" checked={filterSig} onChange={(e) => setFilterSig(e.target.checked)} />
                <span>Filtrar solo celdas significativas (filter_tvals)</span>
              </span>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="R² ajustado (GWR / MGWR)"
            value={compRows[1] ? `${compRows[1].r2_adj.toFixed(3)} / ${compRows[2]?.r2_adj.toFixed(3) ?? "—"}` : "—"}
            unit={`OLS: ${compRows[0]?.r2_adj.toFixed(3) ?? "—"}`}
            note={`AICc: OLS ${compRows[0]?.aicc.toFixed(0) ?? "—"} → MGWR ${compRows[2]?.aicc.toFixed(0) ?? "—"}`}
          />
          <KpiCard
            label="Ancho óptimo GWR (Bisquare)"
            value={compRows[1]?.bw ?? "—"}
            unit={compRows[1] ? `ENP = ${compRows[1].enp.toFixed(1)}` : ""}
            note={`Umbral t crítico ajustado = ${gwr?.t_crit_95.toFixed(2) ?? "1.96"}`}
          />
          <KpiCard
            label="Moran residual OLS → MGWR"
            value={compRows[0] ? `${compRows[0].moran_resid_i.toFixed(3)} → ${compRows[2]?.moran_resid_i.toFixed(4) ?? "—"}` : "—"}
            unit=""
            note="Reducción de autocorrelación al capturar no estacionariedad."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`GWR local β̂ (${coefVar}${filterSig ? " · filter_tvals" : ""} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={gwrBetaOverlay}
          />
          <SpatialMapCanvas
            title={`MGWR multiescala β̂ (${coefVar}${filterSig ? " · filter_tvals" : ""} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={mgwrBetaOverlay}
          />
        </div>
      </div>

      <div className="panel-grid-2">
        <SpatialMapCanvas
          title={`Diagnóstico espacial local (${diagLayer} · ${activeDataset})`}
          basemap={basemap}
          arealOverlay={diagOverlay}
        />
        <GwrKernelDecayChart
          title={`Decaimiento espacial Bisquare vs. Gaussiano (#/18 · b* = ${(kernRows[0]?.bw ?? 80).toFixed(0)})`}
          optBw={kernRows[0]?.bw ?? 80}
        />
      </div>

      <div className="panel-grid-2">
        {gwr && gwr.bw_curve.length > 0 ? (
          <GwrBandwidthCurveChart
            title={`Curva de calibración AICc vs. ancho de banda k (${activeDataset})`}
            bwCurve={gwr.bw_curve}
            optBw={kernRows[0]?.bw ?? 80}
          />
        ) : null}
        {gwr && gwr.mgwr_summary.length > 0 ? (
          <MgwrBandwidthBarChart
            title={`Anchos de banda específicos por variable en MGWR (${activeDataset})`}
            summary={gwr.mgwr_summary}
          />
        ) : null}
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Comparación OLS global vs. GWR vs. MGWR ({activeDataset})</h3>
        <DataTable caption="Contraste global vs. local adaptativo y multiescala" rows={compRows} columns={compCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Distribución espacial de coeficientes locales GWR ({activeDataset})</h3>
        <DataTable caption="Cuartiles locales y porcentaje de celdas estadísticamente significativas" rows={betaRows} columns={betaCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Sensibilidad de funciones kernel en GWR ({activeDataset})</h3>
        <DataTable caption="Adaptativo vs. Fijo × Bisquare vs. Gaussiano" rows={kernRows} columns={kernCols} />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap16_gwr_mgwr} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap16GwrKernelLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
