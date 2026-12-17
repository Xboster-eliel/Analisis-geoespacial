import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap22Interpretations } from "../content/interpretations";
import {
  interpretGpKernelRow,
  interpretGpNoiseRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap22Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  GpArdFeatureItem,
  GpKernelFitRow,
  GpKernelId,
  GpNoiseSweepRow,
  GpSummaryRow,
  MrdcSubtabId,
  SurfaceGpResponse,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type ColoredPointsOverlay,
} from "../components/charts/SpatialMapCanvas";
import {
  GpArdRelevanceChart,
  GpLmlOccamProfileChart,
  GpTransectPosteriorChart,
} from "../components/charts/GpCharts";
import {
  Cap22DimensionCholeskyLab,
  Cap22PriorPosteriorNoiseLab,
} from "../components/methodology/GpMethodologyLabs";

interface Chapter22Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

const KERNEL_OPTIONS: Array<{ id: GpKernelId; label: string }> = [
  { id: "matern15_phys_ard", label: "Matérn ν=1,5 Espacio + Fisiografía ARD" },
  { id: "matern15_ard", label: "Matérn ν=1,5 ARD (ℓx, ℓy)" },
  { id: "matern15", label: "Matérn ν=1,5 isotrópico" },
  { id: "matern25", label: "Matérn ν=2,5 (2× diferenciable)" },
  { id: "matern05", label: "Matérn ν=0,5 (Exponencial)" },
  { id: "rbf", label: "RBF (Gaussiano / Squared Exp.)" },
  { id: "rq", label: "Rational Quadratic (multiescala)" },
  { id: "rbf_linear", label: "RBF + Lineal (DotProduct)" },
];

export function Chapter22GpFoundations({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter22Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [kernelKey, setKernelKey] = useState<GpKernelId>("matern15_phys_ard");
  const [showPixels, setShowPixels] = useState(false);
  const [transectKey, setTransectKey] = useState<"best" | "rbf">("best");
  const [gp, setGp] = useState<SurfaceGpResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setGp(null);
    apiClient
      .getSurfaceGp(activeDataset)
      .then((res) => {
        if (!cancelled) {
          setGp(res);
          setKernelKey(res.data.foundations.best_lml_kernel);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const data = gp?.data ?? null;
  const f = data?.foundations ?? null;
  const sum = data?.summary ?? null;

  const activeGridPair = f?.grids?.[kernelKey] ?? null;
  const activeKernelRow = f?.kernel_comparison?.find((r) => r.spec === kernelKey) ?? null;

  const obsOverlay: ColoredPointsOverlay | null = useMemo(() => {
    const cvPts = data?.equivalence_and_extensions?.cv_points;
    if (!showPixels || !cvPts?.length) return null;
    return {
      valueLabel: "P_max observado (id_xmax)",
      unit: "mm/h",
      palette: "viridis",
      radius: 2.1,
      points: cvPts.map((r) => ({ x: r[0], y: r[1], value: r[2] })),
    };
  }, [showPixels, data]);

  const kernelRows: GpKernelFitRow[] = f?.kernel_comparison ?? [];
  const bestLml = kernelRows.length ? Math.max(...kernelRows.map((r) => r.lml)) : 0;
  const bestRmse = kernelRows.length ? Math.min(...kernelRows.map((r) => r.rmse)) : 0;

  const kernelCols: ColumnDef<GpKernelFitRow>[] = [
    { key: "lbl", label: "Kernel / Estructura", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "lml", label: "LML", align: "right", sortValue: (r) => r.lml, render: (r) => <strong>{r.lml.toFixed(1)}</strong> },
    { key: "fit", label: "Ajuste (−½yᵀα)", align: "right", render: (r) => r.data_fit.toFixed(1) },
    { key: "comp", label: "Penal. Occam", align: "right", render: (r) => r.complexity_penalty.toFixed(1) },
    { key: "sf2", label: "Señal σ_f²", align: "right", render: (r) => r.signal_var.toFixed(2) },
    { key: "sn2", label: "Ruido σ_n²", align: "right", render: (r) => r.noise_var.toFixed(2) },
    { key: "ls", label: "Escala(s) ℓ", render: (r) => r.length_scale_summary },
    { key: "rmse", label: "RMSE LOOCV", align: "right", sortValue: (r) => r.rmse, render: (r) => r.rmse.toFixed(3) },
    { key: "nlpd", label: "NLPD", align: "right", render: (r) => (r.nlpd !== null ? r.nlpd.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretGpKernelRow(r, bestLml, bestRmse),
    },
  ];

  const noiseRows: GpNoiseSweepRow[] = f?.noise_sweep ?? [];
  const bestNoiseLml = noiseRows.length ? Math.max(...noiseRows.map((r) => r.lml)) : 0;
  const noiseCols: ColumnDef<GpNoiseSweepRow>[] = [
    { key: "mul", label: "Factor σ_n²", isRowHeader: true, render: (r) => <strong>{r.noise_mult.toFixed(2)}× ({r.noise_var.toFixed(2)})</strong> },
    { key: "lml", label: "LML", align: "right", sortValue: (r) => r.lml, render: (r) => r.lml.toFixed(1) },
    { key: "rmse", label: "RMSE LOOCV", align: "right", render: (r) => r.rmse.toFixed(3) },
    { key: "msdr", label: "MSDR", align: "right", render: (r) => (r.msdr !== null ? r.msdr.toFixed(3) : "—") },
    { key: "ci95", label: "IC 95 %", align: "right", render: (r) => (r.ci95_coverage !== null ? `${r.ci95_coverage.toFixed(1)} %` : "—") },
    { key: "nlpd", label: "NLPD", align: "right", render: (r) => (r.nlpd !== null ? r.nlpd.toFixed(3) : "—") },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretGpNoiseRow(r, bestNoiseLml),
    },
  ];

  const allDsRows: GpSummaryRow[] = gp?.all_datasets_summary ?? [];
  const allDsCols: ColumnDef<GpSummaryRow>[] = [
    { key: "ds", label: "Conjunto", isRowHeader: true, render: (r) => <strong>{r.dataset}</strong> },
    { key: "bk", label: "Mejor kernel LML", render: (r) => r.best_lml_kernel },
    { key: "lml", label: "LML máx.", align: "right", render: (r) => r.best_lml_val.toFixed(1) },
    { key: "rmse", label: "RMSE GP óptimo", align: "right", render: (r) => r.best_loocv_gp_rmse.toFixed(3) },
    { key: "msdr", label: "MSDR Matérn 1,5", align: "right", render: (r) => r.matern15_msdr.toFixed(3) },
    { key: "nlpd", label: "NLPD Matérn 1,5", align: "right", render: (r) => r.matern15_nlpd.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) =>
        `En ${r.dataset} (${r.n_pixels.toLocaleString("es-CO")} píxeles), la LML favorece ${r.best_lml_kernel} (LML = ${r.best_lml_val.toFixed(1)}) y el mejor LOOCV logra ${r.best_loocv_gp_rmse.toFixed(3)} mm/h.`,
    },
  ];

  const activeTransect = useMemo(() => {
    if (!f?.transects) return null;
    if (transectKey === "rbf" && f.transects.rbf) return f.transects.rbf;
    return f.transects[f.best_lml_kernel] ?? Object.values(f.transects)[0] ?? null;
  }, [f, transectKey]);

  const ardFeatures: GpArdFeatureItem[] = f?.ard_relevance ?? [];
  const topArd = ardFeatures.length ? [...ardFeatures].sort((a, b) => b.share_pct - a.share_pct)[0] : null;

  const copy = CHAPTERS_COPY.cap22_gp_foundations;
  const interp = buildCap22Interpretations(activeDataset, gp);
  const worked = buildCap22Examples(activeDataset, gp);

  const methodologyExtra = (
    <div className="stack">
      <Cap22DimensionCholeskyLab />
      <Cap22PriorPosteriorNoiseLab />
    </div>
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de Procesos Gaussianos y optimización LML ({activeDataset})</h2>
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
              Superficies predictivas GP μ*(s₀) e incertidumbre σ*(s₀) ({activeDataset})
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Inferencia bayesiana exacta vía Cholesky (L Lᵀ = K_y) y gradientes analíticos de LML en EPSG:9377 sin MDE externo.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 420 }}>
            <label className="control-field">
              <span>Kernel optimizado (L-BFGS-B)</span>
              <select value={kernelKey} onChange={(e) => setKernelKey(e.target.value as GpKernelId)}>
                {KERNEL_OPTIONS.map((k) => (
                  <option key={k.id} value={k.id}>
                    {k.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span>Píxeles físicos id_xmax</span>
              <button
                type="button"
                className={`btn ${showPixels ? "btn-active" : ""}`}
                onClick={() => setShowPixels((v) => !v)}
              >
                {showPixels ? "Ocultar id_xmax" : "Superponer id_xmax"}
              </button>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Kernel ganador (LML)"
            value={sum ? (KERNEL_OPTIONS.find((o) => o.id === sum.best_lml_kernel)?.label ?? sum.best_lml_kernel) : "—"}
            unit={sum ? `LML = ${sum.best_lml_val.toFixed(1)}` : ""}
            note="Máxima evidencia marginal equilibrando ajuste y complejidad."
          />
          <KpiCard
            label="Exactitud LOOCV (kernel activo)"
            value={activeKernelRow ? `${activeKernelRow.rmse.toFixed(3)} mm/h` : "—"}
            unit={activeKernelRow ? `NLPD = ${activeKernelRow.nlpd?.toFixed(3) ?? "—"} · MSDR = ${activeKernelRow.msdr?.toFixed(3) ?? "—"}` : ""}
            note="LOOCV analítico exacto de Rasmussen–Williams."
          />
          <KpiCard
            label="Señal σ_f² vs. ruido σ_n²"
            value={activeKernelRow ? `${activeKernelRow.snr.toFixed(2)}× SNR` : "—"}
            unit={activeKernelRow ? `σ_f²=${activeKernelRow.signal_var.toFixed(1)} · σ_n²=${activeKernelRow.noise_var.toFixed(1)}` : ""}
            note={activeKernelRow ? `Escala: ${activeKernelRow.length_scale_summary}` : ""}
          />
          <KpiCard
            label="Covariable líder ARD"
            value={topArd ? topArd.feature : "—"}
            unit={topArd ? `${topArd.share_pct.toFixed(1)} % peso (ℓ = ${topArd.length_scale_std.toFixed(2)})` : ""}
            note="Relevancia automática inversa (1/ℓ_d) en espacio 4D."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`${KERNEL_OPTIONS.find((o) => o.id === kernelKey)?.label ?? kernelKey} · Media posterior μ*(s₀)`}
            basemap={basemap}
            kdeGrid={activeGridPair?.pred ?? null}
            palette="viridis"
            coloredPoints={obsOverlay}
          />
          <SpatialMapCanvas
            title={`${KERNEL_OPTIONS.find((o) => o.id === kernelKey)?.label ?? kernelKey} · Desv. est. σ*(s₀)`}
            basemap={basemap}
            kdeGrid={activeGridPair?.std ?? null}
            palette="inferno"
            coloredPoints={obsOverlay}
          />
        </div>
      </div>

      {activeTransect ? (
        <div className="card">
          <div className="panel-head-row" style={{ marginBlockEnd: "0.5rem" }}>
            <h3 style={{ margin: 0 }}>
              Transecto Pacífico–Andes–Magdalena con 10 realizaciones posteriores vía Cholesky ({activeDataset})
            </h3>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <button
                type="button"
                className={`btn ${transectKey === "best" ? "btn-active" : ""}`}
                onClick={() => setTransectKey("best")}
              >
                Kernel ganador ({f?.best_lml_kernel})
              </button>
              <button
                type="button"
                className={`btn ${transectKey === "rbf" ? "btn-active" : ""}`}
                onClick={() => setTransectKey("rbf")}
              >
                Contraste RBF (C∞)
              </button>
            </div>
          </div>
          <GpTransectPosteriorChart
            transect={activeTransect}
            title={`Corte zonal posterior μ*(s) ± 1,96σ y trayectorias f* = μ* + L* u (${activeTransect.kernel_spec})`}
          />
        </div>
      ) : null}

      {f?.lml_profile?.length && ardFeatures.length ? (
        <div className="panel-grid-2">
          <GpLmlOccamProfileChart
            profile={f.lml_profile}
            title={`Navaja de Occam: LML vs. RMSE entrenamiento y validación (${activeDataset})`}
          />
          <GpArdRelevanceChart
            features={ardFeatures}
            title={`Determinación Automática de Relevancia · ARD 4D (${activeDataset})`}
          />
        </div>
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Comparativa L-BFGS-B exacta de los ocho kernels GP ({activeDataset})
        </h3>
        <DataTable
          caption="Descomposición LML (Ajuste + Penalización Occam), hiperparámetros óptimos y LOOCV exacto"
          rows={kernelRows}
          columns={kernelCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Sensibilidad al nivel de ruido observacional σ_n² (Matérn ν=1,5 · {activeDataset})
        </h3>
        <DataTable
          caption="Efecto de subestimar o sobrestimar la varianza de ruido respecto al óptimo LML"
          rows={noiseRows}
          columns={noiseCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Resumen de Procesos Gaussianos entre los siete conjuntos P1–P6.2
        </h3>
        <DataTable
          caption="Kernel ganador, LML máxima y calibración probabilística (MSDR / NLPD)"
          rows={allDsRows}
          columns={allDsCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap22_gp_bayes} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={methodologyExtra}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
