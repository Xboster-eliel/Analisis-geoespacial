import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap20Interpretations } from "../content/interpretations";
import {
  interpretVarioEstimatorRow,
  interpretVarioLagRow,
  interpretVarioModelRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap20Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  MrdcSubtabId,
  SurfaceKrigingResponse,
  VariogramExperimentalData,
  VariogramModelFit,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  AnisotropyDirectionalChart,
  DistanceDifferenceChart,
  VariogramPlotWithHistogram,
} from "../components/charts/SurfaceCharts";
import { Cap20VariogramLab } from "../components/methodology/SurfaceMethodologyLabs";

interface Chapter20Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

type FieldMode = "raw" | "linear" | "quad" | "phys";
type EstKey = "matheron" | "cressie" | "dowd" | "genton";

const ALL_THEO_MODELS = ["spherical", "exponential", "gaussian", "cubic", "matern"] as const;

export function Chapter20Variography({
  activeDataset,
  onSelectChapter,
}: Chapter20Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [fieldMode, setFieldMode] = useState<FieldMode>("raw");
  const [estKey, setEstKey] = useState<EstKey>("matheron");
  const [showCloud, setShowCloud] = useState(false);
  const [selectedModels, setSelectedModels] = useState<string[]>([
    "spherical",
    "exponential",
    "matern",
  ]);
  const [surface, setSurface] = useState<SurfaceKrigingResponse | null>(null);

  useEffect(() => {
    let cancelled = false;
    setSurface(null);
    apiClient
      .getSurfaceKriging(activeDataset)
      .then((res) => {
        if (!cancelled) setSurface(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  const vario = surface?.data?.variography ?? null;
  const sum = surface?.data?.summary ?? null;

  const activeExperimental: VariogramExperimentalData | null = useMemo(() => {
    if (!vario) return null;
    if (fieldMode !== "raw") {
      return vario.residual_variograms[fieldMode]?.experimental ?? vario.base_experimental;
    }
    return (
      vario.estimator_sensitivity.find((e) => e.estimator === estKey) ??
      vario.base_experimental
    );
  }, [vario, fieldMode, estKey]);

  const activeModels: Record<string, VariogramModelFit> = useMemo(() => {
    if (!vario) return {};
    if (fieldMode !== "raw") {
      return vario.residual_variograms[fieldMode]?.models ?? vario.models_raw;
    }
    const estObj = vario.estimator_sensitivity.find((e) => e.estimator === estKey);
    return estObj?.models ?? vario.models_raw;
  }, [vario, fieldMode, estKey]);

  const activeBestModel = useMemo(() => {
    if (!vario) return "spherical";
    if (fieldMode !== "raw") {
      return vario.residual_variograms[fieldMode]?.best_model ?? vario.best_raw_model;
    }
    const estObj = vario.estimator_sensitivity.find((e) => e.estimator === estKey);
    return estObj?.best_model ?? estObj?.fit_best?.model ?? vario.best_raw_model;
  }, [vario, fieldMode, estKey]);

  const activeSampleVar = useMemo(() => {
    if (!vario) return 1;
    if (fieldMode !== "raw") {
      return vario.drift_summaries[fieldMode]?.resid_variance ?? vario.sample_variance;
    }
    return vario.sample_variance;
  }, [vario, fieldMode]);

  const toggleModel = (m: string) => {
    setSelectedModels((prev) =>
      prev.includes(m)
        ? prev.length > 1
          ? prev.filter((x) => x !== m)
          : prev
        : [...prev, m]
    );
  };

  const modelRows: VariogramModelFit[] = useMemo(
    () => ALL_THEO_MODELS.map((m) => activeModels[m]).filter((x): x is VariogramModelFit => Boolean(x)),
    [activeModels]
  );

  const modelCols: ColumnDef<VariogramModelFit>[] = [
    { key: "lbl", label: "Modelo teórico", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "c0", label: "Pepita C₀", align: "right", render: (r) => r.nugget.toFixed(3) },
    { key: "c1", label: "Meseta parcial C₁", align: "right", render: (r) => r.partial_sill.toFixed(3) },
    { key: "sill", label: "Meseta total", align: "right", render: (r) => r.total_sill.toFixed(3) },
    { key: "ratio", label: "C₀/(C₀+C₁)", align: "right", render: (r) => `${(r.nugget_ratio * 100).toFixed(1)} %` },
    { key: "range", label: "Rango a (km)", align: "right", render: (r) => r.range_km.toFixed(1) },
    { key: "r2", label: "R² vario", align: "right", render: (r) => r.r2_vario.toFixed(3) },
    { key: "sse", label: "SSE pond.", align: "right", sortValue: (r) => r.weighted_sse, render: (r) => r.weighted_sse.toFixed(1) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretVarioModelRow(r, activeBestModel),
    },
  ];

  const estRows = vario?.estimator_sensitivity ?? [];
  const estNames: Record<string, string> = {
    matheron: "Matheron (clásico)",
    cressie: "Cressie–Hawkins (robusto)",
    dowd: "Dowd (mediana)",
    genton: "Genton Q_n",
  };
  const estCols: ColumnDef<VariogramExperimentalData>[] = [
    {
      key: "est",
      label: "Estimador empírico",
      isRowHeader: true,
      render: (r) => <strong>{estNames[r.estimator] ?? r.estimator}</strong>,
    },
    { key: "g1", label: "γ(lag 1)", align: "right", render: (r) => (r.semivariance[0] ?? 0).toFixed(3) },
    { key: "g_end", label: "γ(lag final)", align: "right", render: (r) => (r.semivariance[r.semivariance.length - 1] ?? 0).toFixed(3) },
    { key: "range", label: "Rango aj. (km)", align: "right", render: (r) => r.fit_best ? r.fit_best.range_km.toFixed(1) : "—" },
    { key: "sill", label: "Meseta aj.", align: "right", render: (r) => r.fit_best ? r.fit_best.total_sill.toFixed(2) : "—" },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretVarioEstimatorRow(r, vario?.sample_variance ?? 1),
    },
  ];

  type LagSensItem = {
    paramLabel: string;
    range_km: number;
    nugget: number;
    total_sill: number;
    r2_vario: number;
    weighted_sse: number;
  };
  const lagCutRows: LagSensItem[] = useMemo(() => {
    if (!vario) return [];
    const lRows = vario.lag_sensitivity.map((l) => ({
      paramLabel: `${l.n_lags} intervalos (cutoff 200 km)`,
      range_km: l.range_km,
      nugget: l.nugget,
      total_sill: l.total_sill,
      r2_vario: l.r2_vario,
      weighted_sse: l.weighted_sse,
    }));
    const cRows = vario.cutoff_sensitivity.map((c) => ({
      paramLabel: `Cutoff ${c.maxlag_km} km (20 lags)`,
      range_km: c.range_km,
      nugget: c.nugget,
      total_sill: c.total_sill,
      r2_vario: c.r2_vario,
      weighted_sse: c.weighted_sse,
    }));
    return [...lRows, ...cRows];
  }, [vario]);

  const lagCols: ColumnDef<LagSensItem>[] = [
    { key: "par", label: "Discretización", isRowHeader: true, render: (r) => <strong>{r.paramLabel}</strong> },
    { key: "c0", label: "Pepita C₀", align: "right", render: (r) => r.nugget.toFixed(3) },
    { key: "sill", label: "Meseta total", align: "right", render: (r) => r.total_sill.toFixed(3) },
    { key: "rng", label: "Rango a (km)", align: "right", render: (r) => r.range_km.toFixed(1) },
    { key: "r2", label: "R² vario", align: "right", render: (r) => r.r2_vario.toFixed(3) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) => interpretVarioLagRow(r),
    },
  ];

  type DriftRow = {
    key: string;
    label: string;
    r2_trend: number;
    resid_variance: number;
    best_model: string;
    range_km: number;
  };
  const driftRows: DriftRow[] = useMemo(() => {
    if (!vario) return [];
    const labels: Record<string, string> = {
      linear: "Deriva lineal espacial [1, x, y]",
      quad: "Deriva cuadrática [1, x, y, x², xy, y²]",
      phys: "Deriva fisiográfica sin MDE [1, x, y, d_costa, marítimo]",
    };
    return (["linear", "quad", "phys"] as const).map((k) => {
      const ds = vario.drift_summaries[k];
      const rv = vario.residual_variograms[k];
      const bf = rv?.models?.[rv.best_model];
      return {
        key: k,
        label: labels[k],
        r2_trend: ds?.r2_trend ?? 0,
        resid_variance: ds?.resid_variance ?? 0,
        best_model: rv?.best_model ?? "spherical",
        range_km: bf?.range_km ?? 0,
      };
    });
  }, [vario]);

  const driftCols: ColumnDef<DriftRow>[] = [
    { key: "lbl", label: "Especificación de deriva", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "r2", label: "R² tendencia", align: "right", render: (r) => `${(r.r2_trend * 100).toFixed(1)} %` },
    { key: "rv", label: "Varianza residual", align: "right", render: (r) => r.resid_variance.toFixed(3) },
    { key: "bm", label: "Modelo residual", render: (r) => activeModels[r.best_model]?.label ?? r.best_model },
    { key: "rng", label: "Rango res. (km)", align: "right", render: (r) => r.range_km.toFixed(1) },
    {
      key: "interp",
      label: "Interpretación",
      isInterpretation: true,
      render: (r) =>
        `Explica ${(r.r2_trend * 100).toFixed(1)} % de la media regional dejando varianza residual ${r.resid_variance.toFixed(2)} mm²/h² con correlación ${r.best_model} hasta ${r.range_km.toFixed(1)} km (sin MDE externo).`,
    },
  ];

  const copy = CHAPTERS_COPY.cap20_vario;
  const interp = buildCap20Interpretations(activeDataset, surface);
  const worked = buildCap20Examples(activeDataset, surface);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis variográfica y anisotropía ({activeDataset})</h2>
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
              Variografía experimental, robustez y anisotropía ({activeDataset})
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Comparación de cuatro estimadores empíricos, cinco modelos teóricos, sensibilidad a lags/cutoff y derivas offline sin MDE.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 460 }}>
            <label className="control-field">
              <span>Campo analizado</span>
              <select value={fieldMode} onChange={(e) => setFieldMode(e.target.value as FieldMode)}>
                <option value="raw">Campo bruto Z(s) = max_pp (OK / SK)</option>
                <option value="linear">Residuos deriva lineal [1, x, y] (UK)</option>
                <option value="quad">Residuos deriva cuadrática (UK)</option>
                <option value="phys">Residuos deriva fisiográfica sin MDE (UK)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Estimador empírico</span>
              <select
                value={estKey}
                disabled={fieldMode !== "raw"}
                onChange={(e) => setEstKey(e.target.value as EstKey)}
              >
                <option value="matheron">Matheron (clásico)</option>
                <option value="cressie">Cressie–Hawkins (robusto)</option>
                <option value="dowd">Dowd (mediana)</option>
                <option value="genton">Genton (cuantil Q_n)</option>
              </select>
            </label>
            <label className="control-field" style={{ justifyContent: "flex-end" }}>
              <span>Nube de pares γ_ij</span>
              <button
                type="button"
                className={`btn ${showCloud ? "btn-active" : ""}`}
                disabled={fieldMode !== "raw"}
                onClick={() => setShowCloud((v) => !v)}
              >
                {showCloud ? "Ocultar nube" : "Superponer nube"}
              </button>
            </label>
          </div>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", marginBlockEnd: "0.8rem" }}>
          <span className="badge-pill">Curvas teóricas visibles:</span>
          {ALL_THEO_MODELS.map((m) => (
            <button
              key={m}
              type="button"
              className={`btn ${selectedModels.includes(m) ? "btn-active" : ""}`}
              onClick={() => toggleModel(m)}
            >
              {activeModels[m]?.label ?? m}
            </button>
          ))}
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Varianza de referencia s²"
            value={activeSampleVar.toFixed(2)}
            unit="mm²/h²"
            note={fieldMode === "raw" ? "Varianza total del campo bruto" : "Varianza residual tras remover deriva"}
          />
          <KpiCard
            label="Modelo teórico ganador"
            value={activeModels[activeBestModel]?.label ?? activeBestModel}
            unit={`R²_vario = ${activeModels[activeBestModel]?.r2_vario.toFixed(3) ?? "—"}`}
            note="Seleccionado por mínimo SSE ponderado de Cressie."
          />
          <KpiCard
            label="Pepita C₀ y meseta"
            value={activeModels[activeBestModel] ? activeModels[activeBestModel].nugget.toFixed(2) : "—"}
            unit={
              activeModels[activeBestModel]
                ? `Meseta = ${activeModels[activeBestModel].total_sill.toFixed(2)} · ${(activeModels[activeBestModel].nugget_ratio * 100).toFixed(1)} %`
                : ""
            }
            note="Proporción de variabilidad no resuelta a escala < 11 km."
          />
          <KpiCard
            label="Rango y anisotropía"
            value={activeModels[activeBestModel] ? `${activeModels[activeBestModel].range_km.toFixed(1)} km` : "—"}
            unit={sum ? `Anis. = ${sum.anisotropy_ratio.toFixed(2)} (${vario?.anisotropy.major_direction ?? ""})` : ""}
            note="Alcance de autocorrelación y elongación direccional."
          />
        </div>

        {activeExperimental && vario ? (
          <div className="panel-grid-2">
            <VariogramPlotWithHistogram
              experimental={activeExperimental}
              models={activeModels}
              sampleVariance={activeSampleVar}
              selectedModels={selectedModels}
              cloudPoints={fieldMode === "raw" ? vario.cloud_points : undefined}
              showCloud={showCloud && fieldMode === "raw"}
              title={
                fieldMode === "raw"
                  ? `Semivariograma empírico (${estNames[estKey]}) + modelos teóricos`
                  : `Semivariograma residual (${fieldMode})`
              }
            />
            <AnisotropyDirectionalChart
              directions={vario.anisotropy.directions}
              anisotropyRatio={vario.anisotropy.anisotropy_ratio}
              majorDirection={vario.anisotropy.major_direction}
              title={`Variogramas direccionales sobre Z(s) bruto: 0°, 45°, 90°, 135° (${activeDataset})`}
            />
          </div>
        ) : null}
        {fieldMode === "raw" && vario?.cloud_points?.length ? (
          <div style={{ marginBlockStart: "0.85rem" }}>
            <DistanceDifferenceChart
              cloudPoints={vario.cloud_points}
              title={`Gráfico distancia–diferencia |Z(sᵢ) − Z(sⱼ)| vs. h (${activeDataset})`}
            />
          </div>
        ) : null}
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Ajuste comparativo de los cinco modelos teóricos ({fieldMode === "raw" ? "campo bruto" : `residuos ${fieldMode}`})
        </h3>
        <DataTable
          caption="Mínimos cuadrados ponderados por conteo de pares N(h)"
          rows={modelRows}
          columns={modelCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Robustez entre estimadores empíricos ({activeDataset})
        </h3>
        <DataTable
          caption="Sensibilidad de γ(h) ante atípicos convectivos extremos"
          rows={estRows}
          columns={estCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Sensibilidad al tamaño de paso (lags) y distancia límite (cutoff)
        </h3>
        <DataTable
          caption="Estabilidad de pepita, meseta y rango frente a discretización de Matheron"
          rows={lagCutRows}
          columns={lagCols}
        />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>
          Derivas externas offline (sin MDE externo) para Kriging Universal
        </h3>
        <DataTable
          caption="Porcentaje de varianza absorbido por la tendencia antes de modelar residuos"
          rows={driftRows}
          columns={driftCols}
        />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap20_variograma} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap20VariogramLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
