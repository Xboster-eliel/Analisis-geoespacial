import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap18Interpretations } from "../content/interpretations";
import {
  interpretArealCoefRow,
  interpretCarTournamentRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap18Examples } from "../content/workedExamples";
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
  CarVarianceDecompositionChart,
  ResidualBoxplotChart,
  ResidualMoranComparisonChart,
  WeightMatrixHeatmap,
} from "../components/charts/ArealCharts";
import { Cap18CarPrecisionLab } from "../components/methodology/ArealMethodologyLabs";

interface Chapter18Props {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

export function Chapter18CarModels({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter18Props) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [respKey, setRespKey] = useState<"log_cov" | "mean_max_pp">("log_cov");
  const [carKey, setCarKey] = useState<string>("BYM");
  const [latentMode, setLatentMode] = useState<"u_struct" | "resid_unstruct">("u_struct");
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

  const car = dep?.data?.responses?.[respKey]?.cap18_car ?? null;
  const sarBest = dep?.data?.responses?.[respKey]?.cap17_sar?.models?.["SDM"] ?? null;
  const activeCar = car?.models?.[carKey] ?? car?.models?.["BYM"] ?? null;
  const respUnit = respKey === "log_cov" ? "ln(C+1)" : "mm/h";

  const latentOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!dep || !activeCar) return null;
    const isUnstruct = latentMode === "resid_unstruct";
    const vals = isUnstruct ? activeCar.resid_unstruct : activeCar.latent_u;
    const maxAbs = vals.length ? Math.max(...vals.map((v) => Math.abs(v)), 0.05) : 1;
    return {
      mode: "continuous_diverging",
      valueLabel: isUnstruct
        ? `Ruido no estructurado v̂_i (${activeCar.key})`
        : `Campo espacial estructurado û_i (${activeCar.key})`,
      unit: respUnit,
      minVal: -maxAbs,
      maxVal: maxAbs,
      polygons: dep.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: isUnstruct
          ? `Estructurado û_i = ${(activeCar.latent_u[i] ?? 0).toFixed(3)}`
          : `Residuo IID v̂_i = ${(activeCar.resid_unstruct[i] ?? 0).toFixed(3)}`,
      })),
    };
  }, [dep, activeCar, latentMode, respUnit]);

  const predOverlay: ArealMapOverlay | null = useMemo(() => {
    if (!dep || !activeCar) return null;
    const vals = activeCar.pred;
    const minV = vals.length ? Math.min(...vals) : 0;
    const maxV = vals.length ? Math.max(...vals, minV + 1e-4) : 1;
    return {
      mode: "continuous_viridis",
      valueLabel: `Ajuste condicional ${activeCar.key}`,
      unit: respUnit,
      minVal: minV,
      maxVal: maxV,
      polygons: dep.grid_cells.map((c, i) => ({
        id: c.cell_id,
        label: `Celda ${c.cell_id} (${c.department})`,
        rings: c.rings,
        value: vals[i] ?? 0,
        extraText: `û_i = ${(activeCar.latent_u[i] ?? 0).toFixed(3)}`,
      })),
    };
  }, [dep, activeCar, respUnit]);

  const tournament = car?.tournament ?? [];
  const bestAic = tournament.length ? Math.min(...tournament.map((t) => t.aic)) : 0;

  type CarTourRow = (typeof tournament)[number];
  const tourCols: ColumnDef<CarTourRow>[] = [
    { key: "lbl", label: "Modelo condicional", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "par", label: "Parámetro", render: (r) => r.param_desc },
    { key: "ll", label: "Log-Verosim.", align: "right", render: (r) => r.logll.toFixed(1) },
    { key: "aic", label: "AIC", align: "right", sortValue: (r) => r.aic, render: (r) => r.aic.toFixed(1) },
    { key: "r2", label: "R² ajuste", align: "right", render: (r) => r.r2_fit.toFixed(4) },
    { key: "mi", label: "Moran resid.", align: "right", render: (r) => r.moran_resid_i.toFixed(4) },
    {
      key: "interp",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretCarTournamentRow(r, bestAic),
    },
  ];

  const sarVsCarRows = useMemo(() => {
    if (!car || !dep) return [];
    const ms = dep.matrix_structure;
    const bymM = car.models["BYM"];
    return [
      {
        family: "SAR (Global simultáneo ρWy)",
        depType: "Interacción global entre unidades vecinas",
        spillover: "Sí (propagación (I − ρW)⁻¹)",
        matrixType: `Covarianza Σ densa (${ms.sar_pct_nonzero.toFixed(1)} % no ceros)`,
        aic: dep.data.responses[respKey].cap17_sar.models["SAR"].aic,
        moran: dep.data.responses[respKey].cap17_sar.models["SAR"].moran_resid_i,
        interp: "Ideal cuando el fenómeno se difunde físicamente entre celdas vecinas en cascada.",
      },
      {
        family: "SDM (Durbin Espacial ρWy + WXθ)",
        depType: "Dependencia global + local en covariables",
        spillover: "Sí (global + directo de vecinos)",
        matrixType: `Covarianza Σ densa (${ms.sar_pct_nonzero.toFixed(1)} % no ceros)`,
        aic: sarBest?.aic ?? 0,
        moran: sarBest?.moran_resid_i ?? 0,
        interp: "Controla simultáneamente variables vecinas omitidas y rezago endógeno.",
      },
      {
        family: "CAR / Leroux / BYM (Condicional)",
        depType: "Propiedad local de Markov (y_i | y_{−i})",
        spillover: "No causal directo (campo latente)",
        matrixType: `Precisión Q = D − W dispersa (${ms.car_pct_nonzero.toFixed(1)} % no ceros)`,
        aic: bymM?.aic ?? 0,
        moran: bymM?.moran_resid_i ?? 0,
        interp: `Separa suavizado espacial latente (${car.bym_struct_share_pct.toFixed(1)} % estructurado) de ruido local IID con Q dispersa.`,
      },
    ];
  }, [car, dep, respKey, sarBest]);

  type CompareRow = (typeof sarVsCarRows)[number];
  const compCols: ColumnDef<CompareRow>[] = [
    { key: "fam", label: "Enfoque de modelado", isRowHeader: true, render: (r) => <strong>{r.family}</strong> },
    { key: "dep", label: "Tipo de dependencia", render: (r) => r.depType },
    { key: "sp", label: "Spillover observable", render: (r) => r.spillover },
    { key: "mat", label: "Estructura matricial", render: (r) => r.matrixType },
    { key: "aic", label: "AIC", align: "right", render: (r) => r.aic.toFixed(1) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => r.interp },
  ];

  const coefs = activeCar?.coefficients ?? [];
  type CoefRow = (typeof coefs)[number];
  const coefCols: ColumnDef<CoefRow>[] = [
    { key: "lbl", label: "Efecto fijo X", isRowHeader: true, render: (r) => <strong>{r.label}</strong> },
    { key: "beta", label: "β estimado", align: "right", render: (r) => r.beta.toFixed(4) },
    { key: "se", label: "SE GLS", align: "right", render: (r) => r.se.toFixed(4) },
    { key: "z", label: "z", align: "right", render: (r) => r.z_stat.toFixed(2) },
    { key: "p", label: "p-valor", align: "right", render: (r) => (r.p_val < 0.0001 ? "< 0,0001" : r.p_val.toFixed(4)) },
    { key: "interp", label: "Interpretación detallada", isInterpretation: true, render: (r) => interpretArealCoefRow(r) },
  ];

  const copy = CHAPTERS_COPY.cap18;
  const interp = buildCap18Interpretations(activeDataset, dep, respKey);
  const worked = buildCap18Examples(activeDataset, dep, respKey);

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de modelos condicionales CAR / BYM ({activeDataset})</h2>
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
              Dependencia espacial II: modelos condicionales CAR, ICAR, Leroux y BYM
            </h2>
            <p className="kpi-note" style={{ margin: 0 }}>
              Campos aleatorios de Markov sobre matriz de precisión dispersa Q = D − W y comparación directa frente a SAR.
            </p>
          </div>
          <div className="controls-grid" style={{ minWidth: 420 }}>
            <label className="control-field">
              <span>Respuesta de máscaras</span>
              <select value={respKey} onChange={(e) => setRespKey(e.target.value as "log_cov" | "mean_max_pp")}>
                <option value="log_cov">Cobertura logarítmica de máscaras ln(C_i + 1)</option>
                <option value="mean_max_pp">Intensidad max_pp ponderada por área (mm/h)</option>
              </select>
            </label>
            <label className="control-field">
              <span>Especificación CAR</span>
              <select value={carKey} onChange={(e) => setCarKey(e.target.value)}>
                {tournament.map((t) => (
                  <option key={t.key} value={t.key}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="control-field">
              <span>Componente latente (mapa izq.)</span>
              <select value={latentMode} onChange={(e) => setLatentMode(e.target.value as "u_struct" | "resid_unstruct")}>
                <option value="u_struct">Efecto estructurado û_i (CAR/ICAR)</option>
                <option value="resid_unstruct">Ruido local v̂_i (no estructurado IID)</option>
              </select>
            </label>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockEnd: "0.85rem" }}>
          <KpiCard
            label="Mezcla Leroux λ̂"
            value={car ? car.leroux_lambda.toFixed(3) : "—"}
            unit={car ? `ρ_CAR = ${car.rho_car.toFixed(3)}` : ""}
            note="λ = 1 equivale a ICAR puro; λ = 0 equivale a independencia IID."
          />
          <KpiCard
            label="Fracción espacial BYM"
            value={car ? `${car.bym_struct_share_pct.toFixed(1)} %` : "—"}
            unit="varianza estructurada"
            note={`Var(u) = ${car?.bym_var_structured.toFixed(3) ?? "—"} · Var(v) = ${car?.bym_var_unstructured.toFixed(3) ?? "—"}`}
          />
          <KpiCard
            label="Dispersión matricial Q vs. Σ"
            value={dep ? `${dep.matrix_structure.car_pct_nonzero.toFixed(1)} %` : "—"}
            unit={`vs. ${dep?.matrix_structure.sar_pct_nonzero.toFixed(1) ?? "—"} % en SAR`}
            note="Q solo conecta vecinas inmediatas; Σ acopla todo el mapa."
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`${latentMode === "resid_unstruct" ? "Ruido no estructurado v̂_i" : "Campo espacial latente û_i"} (${carKey} · ${activeDataset})`}
            basemap={basemap}
            arealOverlay={latentOverlay}
          />
          <SpatialMapCanvas
            title={`Ajuste espacial condicional ${carKey} (${activeDataset})`}
            basemap={basemap}
            arealOverlay={predOverlay}
          />
        </div>
      </div>

      {car ? (
        <div className="panel-grid-2">
          <CarVarianceDecompositionChart
            title={`Perfil de verosimilitud Leroux λ y partición BYM (${activeDataset})`}
            lerouxProfile={car.leroux_profile}
            lerouxLambda={car.leroux_lambda}
            structSharePct={car.bym_struct_share_pct}
          />
          {car.moran_sequence?.length ? (
            <ResidualMoranComparisonChart
              title={`Autocorrelación residual I de Moran: IID vs. CAR Propio vs. BYM (${activeDataset})`}
              items={car.moran_sequence}
            />
          ) : null}
        </div>
      ) : null}

      {car?.resid_boxplots_by_macro?.iid?.length && car?.resid_boxplots_by_macro?.bym?.length ? (
        <ResidualBoxplotChart
          title={`Comparación de residuos por macrorregión: OLS/IID vs. CAR/BYM (#/21 · ${activeDataset})`}
          subtitle="Las cajas BYM colapsan alrededor de 0 al absorber la heterogeneidad espacial latente."
          groups={car.resid_boxplots_by_macro.iid}
          compareGroups={car.resid_boxplots_by_macro.bym}
          compareLabels={["IID (OLS)", "BYM (CAR)"]}
          unit={respUnit}
        />
      ) : null}

      {dep ? (
        <div className="panel-grid-2">
          <WeightMatrixHeatmap
            title={`Matriz de correlación SAR Σ densa (${dep.matrix_structure.sar_pct_nonzero.toFixed(1)} % no ceros)`}
            subtitle="Cada unidad influye sobre todas las demás vía (I − ρW)⁻¹ (#/20/08)."
            matrix={dep.matrix_structure.sigma_sar_corr}
            labels={dep.matrix_structure.labels}
            mode="diverging"
          />
          <WeightMatrixHeatmap
            title={`Matriz de precisión CAR Q = D − W dispersa (${dep.matrix_structure.car_pct_nonzero.toFixed(1)} % no ceros)`}
            subtitle="Ceros exactos fuera del vecindario directo de primer orden (#/21/03)."
            matrix={dep.matrix_structure.q_car_precision}
            labels={dep.matrix_structure.labels}
            mode="precision"
          />
        </div>
      ) : null}

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Torneo de modelos condicionales CAR ({activeDataset})</h3>
        <DataTable caption="IID vs. CAR Propio vs. ICAR vs. Leroux vs. BYM" rows={tournament} columns={tourCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Síntesis conceptual y empírica: SAR vs. SDM vs. CAR/BYM (#/21/17 · {activeDataset})</h3>
        <DataTable caption="Comparación de interpretación, spillover y estructura matricial" rows={sarVsCarRows} columns={compCols} />
      </div>

      <div className="card">
        <h3 style={{ margin: "0 0 0.45rem" }}>Efectos fijos X estimados bajo {carKey} ({activeDataset})</h3>
        <DataTable caption="Pendientes GLS bajo covarianza espacial condicional" rows={coefs} columns={coefCols} />
      </div>

      <MathBlock {...TOPIC_FORMULAS.cap18_car_bym} workedExample={worked} compact />
    </div>
  );

  return (
    <ChapterShell
      copy={copy}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap18CarPrecisionLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
