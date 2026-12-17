import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap3Interpretations } from "../content/interpretations";
import {
  interpretAnnRow,
  interpretGfSummaryRow,
  interpretHypothesisRow,
  interpretNnSensRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap3Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  HypothesisRow,
  MentorDistanceResponse,
  MrdcSubtabId,
  NearestNeighborRow,
  ParametricFirstOrderResponse,
  SecondOrderResponse,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import { NearestNeighborBellChart } from "../components/charts/NearestNeighborBellChart";
import { AnnMultiOrderChart } from "../components/charts/ElbowSilhouetteChart";
import { RipleyDualChart } from "../components/charts/RipleyDualChart";
import { Cap3DistanceRipleyLab } from "../components/methodology/MethodologyLabs";

interface Chapter3DensityClusteringProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

interface NnSensitivityRow {
  variant: string;
  obs_d1: string;
  exp_d1: string;
  r_val: string;
  z_val: string;
  extra: string;
  interpretation: string;
}

const nnSensCols: ColumnDef<NnSensitivityRow>[] = [
  { key: "variant", label: "Especificación NN", isRowHeader: true, render: (r) => <strong>{r.variant}</strong> },
  { key: "obs_d1", label: "d̄₁ obs (km)", align: "right", render: (r) => <span className="tnum">{r.obs_d1}</span> },
  { key: "exp_d1", label: "E[d₁] (km)", align: "right", render: (r) => <span className="tnum">{r.exp_d1}</span> },
  { key: "r_val", label: "Razón R", align: "right", render: (r) => <span className="tnum">{r.r_val}</span> },
  { key: "z_val", label: "z-score", align: "right", render: (r) => <span className="tnum">{r.z_val}</span> },
  { key: "extra", label: "Nota de sensibilidad / control", render: (r) => r.extra },
  {
    key: "interpretation",
    label: "Interpretación detallada",
    isInterpretation: true,
    render: (r) => r.interpretation,
  },
];

type AnnRow = { k: number; obs_km: number; theo_csr_km: number; ratio: number };
const annCols: ColumnDef<AnnRow>[] = [
  { key: "k", label: "Orden k", isRowHeader: true, render: (r) => <strong className="tnum">k = {r.k}</strong> },
  { key: "obs_km", label: "ANN obs (km)", align: "right", render: (r) => r.obs_km.toFixed(3) },
  { key: "theo_csr_km", label: "Teórico CSR (km)", align: "right", render: (r) => r.theo_csr_km.toFixed(3) },
  { key: "ratio", label: "Razón obs / CSR", align: "right", render: (r) => r.ratio.toFixed(3) },
  {
    key: "interpretacion",
    label: "Interpretación detallada",
    isInterpretation: true,
    render: (r) => interpretAnnRow(r),
  },
];

const hypCols: ColumnDef<HypothesisRow>[] = [
  { key: "pattern", label: "Patrón ref.", isRowHeader: true, render: (r) => <strong className="tnum">{r.pattern}</strong> },
  { key: "function", label: "Función", render: (r) => r.function },
  { key: "null_model", label: "Modelo nulo", render: (r) => r.null_model },
  { key: "edge_correction", label: "Borde", render: (r) => r.edge_correction },
  { key: "T_obs", label: "T_obs", align: "right", render: (r) => r.T_obs.toFixed(2) },
  { key: "p_empirical", label: "p_emp", align: "right", render: (r) => r.p_empirical.toFixed(3) },
  {
    key: "decision",
    label: "Decisión",
    render: (r) => {
      const reject = r.decision.toLowerCase().includes("rechaz");
      return (
        <span className={`badge-pill ${reject ? "badge-reject" : "badge-retain"}`}>
          {r.decision}
        </span>
      );
    },
  },
  {
    key: "interpretacion",
    label: "Interpretación detallada",
    isInterpretation: true,
    render: (r) => interpretHypothesisRow(r),
  },
];

interface GfSummaryRow {
  fn: string;
  r_km: string;
  obs: string;
  theo: string;
  band: string;
  regime: string;
  interpretation: string;
}

const gfSumCols: ColumnDef<GfSummaryRow>[] = [
  { key: "fn", label: "Función", isRowHeader: true, render: (r) => <strong>{r.fn}</strong> },
  { key: "r_km", label: "Radio r", align: "right", render: (r) => <span className="tnum">{r.r_km}</span> },
  { key: "obs", label: "Observado", align: "right", render: (r) => <span className="tnum">{r.obs}</span> },
  { key: "theo", label: "Mediana CSR", align: "right", render: (r) => <span className="tnum">{r.theo}</span> },
  { key: "band", label: "Banda [mín, máx]", align: "right", render: (r) => <span className="tnum">{r.band}</span> },
  { key: "regime", label: "Posición relativa", render: (r) => r.regime },
  {
    key: "interpretation",
    label: "Interpretación detallada",
    isInterpretation: true,
    render: (r) => r.interpretation,
  },
];

export function Chapter3DensityClustering({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter3DensityClusteringProps) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [edgeMode, setEdgeMode] = useState<"donnelly" | "naive" | "mc">(
    "donnelly"
  );
  const [gfDomain, setGfDomain] = useState<"W" | "bbox">("W");
  const [secFn, setSecFn] = useState<"L" | "K">("L");
  const [rMaxKm, setRMaxKm] = useState<60 | 90 | 120>(120);

  const [paramFo, setParamFo] =
    useState<ParametricFirstOrderResponse | null>(null);
  const [mentorDist, setMentorDist] = useState<MentorDistanceResponse | null>(
    null
  );
  const [secondOrder, setSecondOrder] = useState<SecondOrderResponse | null>(
    null
  );

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getMentorDistance()
      .then((res) => {
        if (!cancelled) setMentorDist(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getParametricFirstOrder(activeDataset)
      .then((res) => {
        if (!cancelled) setParamFo(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset]);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getParametricSecondOrder({
        dataset: activeDataset,
        fn: secFn,
        null_model: "CSR_homogeneo",
        edge: "border",
      })
      .then((res) => {
        if (!cancelled) setSecondOrder(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeDataset, secFn]);

  const nnRow: NearestNeighborRow | null = paramFo?.nearest_neighbor ?? null;

  const nnSensitivityRows: NnSensitivityRow[] = useMemo(() => {
    if (!nnRow) return [];
    const diffDonNaive = Math.abs(
      nnRow.expected_d1_donnelly_km - nnRow.expected_d1_naive_km
    );
    const zNaive =
      typeof nnRow.clark_evans_z_naive === "number"
        ? nnRow.clark_evans_z_naive
        : nnRow.clark_evans_z;
    const rows: NnSensitivityRow[] = [
      {
        variant: "Donnelly (TLC con corrección de borde)",
        obs_d1: nnRow.mean_d1_km.toFixed(3),
        exp_d1: nnRow.expected_d1_donnelly_km.toFixed(3),
        r_val: nnRow.clark_evans_R.toFixed(3),
        z_val: nnRow.clark_evans_z.toFixed(2),
        extra: "Ajusta E[d₁] y SE del TLC por área |W| y perímetro P(W) = 2.189,8 km.",
        interpretation: interpretNnSensRow(
          "donnelly",
          nnRow.clark_evans_R,
          nnRow.clark_evans_z,
          { diffDonNaive }
        ),
      },
      {
        variant: "Ingenuo (TLC sin corrección de borde)",
        obs_d1: nnRow.mean_d1_km.toFixed(3),
        exp_d1: nnRow.expected_d1_naive_km.toFixed(3),
        r_val: nnRow.clark_evans_R_naive.toFixed(3),
        z_val:
          typeof nnRow.clark_evans_z_naive === "number"
            ? nnRow.clark_evans_z_naive.toFixed(2)
            : "—",
        extra: "Referencia infinita E[d₁] = 0,5 / √λ.",
        interpretation: interpretNnSensRow(
          "naive",
          nnRow.clark_evans_R_naive,
          zNaive,
          { diffDonNaive }
        ),
      },
    ];
    if (
      typeof nnRow.mc_mean_d1_km === "number" &&
      typeof nnRow.mc_R === "number" &&
      typeof nnRow.mc_z === "number"
    ) {
      rows.push({
        variant: `Monte Carlo CSR empírico (M = ${nnRow.mc_n_simulations ?? 199} en W)`,
        obs_d1: nnRow.mean_d1_km.toFixed(3),
        exp_d1: `${nnRow.mc_mean_d1_km.toFixed(3)} [${(
          nnRow.mc_ci95_lo_km ?? nnRow.mc_mean_d1_km
        ).toFixed(3)}, ${(nnRow.mc_ci95_hi_km ?? nnRow.mc_mean_d1_km).toFixed(3)}]`,
        r_val: nnRow.mc_R.toFixed(3),
        z_val: nnRow.mc_z.toFixed(2),
        extra: `No asume normalidad TLC; p_MC = ${(nnRow.mc_p_value ?? 0).toFixed(4)}.`,
        interpretation: interpretNnSensRow("mc", nnRow.mc_R, nnRow.mc_z, {
          mcP: nnRow.mc_p_value ?? 0,
        }),
      });
    }
    if (
      typeof nnRow.boot_d1_ci95_lo_km === "number" &&
      typeof nnRow.boot_d1_ci95_hi_km === "number"
    ) {
      rows.push({
        variant: "Bootstrap 1D de distancias {d_{i,(1)}} (B = 1.000)",
        obs_d1: `${nnRow.mean_d1_km.toFixed(3)} [${nnRow.boot_d1_ci95_lo_km.toFixed(
          3
        )}, ${nnRow.boot_d1_ci95_hi_km.toFixed(3)}]`,
        exp_d1: nnRow.expected_d1_donnelly_km.toFixed(3),
        r_val: nnRow.clark_evans_R.toFixed(3),
        z_val: "—",
        extra: "Remuestrea el vector de distancias (no coordenadas) evitando ceros duplicados.",
        interpretation: interpretNnSensRow(
          "boot",
          nnRow.clark_evans_R,
          nnRow.clark_evans_z,
          {
            bootLo: nnRow.boot_d1_ci95_lo_km,
            bootHi: nnRow.boot_d1_ci95_hi_km,
          }
        ),
      });
    }
    if (nnRow.median_d1_intra_km !== null && nnRow.mean_d1_inter_km !== null) {
      const interRatio =
        nnRow.mean_d1_inter_km / nnRow.expected_d1_donnelly_km;
      rows.push({
        variant: "Control lagrangiano (intra vs. inter-trayectoria)",
        obs_d1: `${nnRow.median_d1_intra_km.toFixed(2)} / ${nnRow.mean_d1_inter_km.toFixed(3)}`,
        exp_d1: nnRow.expected_d1_donnelly_km.toFixed(3),
        r_val: interRatio.toFixed(3),
        z_val: "—",
        extra: "Mediana intra-track frente a media hacia otra trayectoria.",
        interpretation: interpretNnSensRow("lagrangian", interRatio, 0, {
          interRatio,
        }),
      });
    }
    return rows;
  }, [nnRow]);

  const annRows = mentorDist?.ann_multiorder?.[activeDataset] ?? [];
  const annSelectedRows = useMemo(
    () => annRows.filter((r) => [1, 2, 5, 10, 15, 20].includes(r.k)),
    [annRows]
  );

  const csrHypTests = useMemo(
    () =>
      (secondOrder?.hypothesis_tests ?? []).filter(
        (h) =>
          h.null_model === "CSR_homogeneo" &&
          (h.function === "L" || h.function === "K" || h.function === "G" || h.function === "F")
      ),
    [secondOrder]
  );

  const ripleyDs = mentorDist?.ripley_dual?.[activeDataset] ?? null;
  const obsPatternPts =
    mentorDist?.csr_comparison?.by_dataset?.[activeDataset]?.obs_sample_points ??
    mentorDist?.csr_comparison?.obs_sample_points ??
    null;

  const klDualCurve =
    secondOrder?.ripley_dual ??
    (secFn === "K" ? ripleyDs?.K_W : ripleyDs?.L_W) ??
    null;
  const gDualCurve =
    (gfDomain === "bbox" ? ripleyDs?.G_bbox : ripleyDs?.G_W) ?? null;
  const fDualCurve =
    (gfDomain === "bbox" ? ripleyDs?.F_bbox : ripleyDs?.F_W) ?? null;

  const gf = mentorDist?.gf_envelopes?.[activeDataset];
  const gfSummaryRows: GfSummaryRow[] = useMemo(() => {
    const rows: GfSummaryRow[] = [];
    const pushFromDual = (
      fnName: "G(d)" | "F(d)",
      c: typeof gDualCurve,
      idx: number
    ) => {
      if (!c || idx < 0 || idx >= c.support_km.length) return;
      const obs = c.obs[idx];
      const med = c.median[idx];
      const lo = c.lo[idx];
      const hi = c.hi[idx];
      let pos = "Dentro de banda CSR";
      if (fnName === "G(d)") {
        if (obs > hi) pos = "Por encima de banda CSR (agrupado)";
        else if (obs < lo) pos = "Por debajo de banda CSR (disperso)";
      } else {
        if (obs < lo) pos = "Por debajo de banda CSR (agrupado)";
        else if (obs > hi) pos = "Por encima de banda CSR (disperso)";
      }
      rows.push({
        fn: fnName,
        r_km: `${c.support_km[idx].toFixed(1)} km`,
        obs: obs.toFixed(3),
        theo: med.toFixed(3),
        band: `[${lo.toFixed(3)}, ${hi.toFixed(3)}]`,
        regime: pos,
        interpretation: interpretGfSummaryRow(
          fnName,
          c.support_km[idx],
          obs,
          med,
          lo,
          hi
        ),
      });
    };

    if (gDualCurve && fDualCurve) {
      const gLen = gDualCurve.support_km.length;
      const fLen = fDualCurve.support_km.length;
      pushFromDual("G(d)", gDualCurve, Math.max(1, Math.round(gLen * 0.25)));
      pushFromDual("G(d)", gDualCurve, Math.max(2, Math.round(gLen * 0.5)));
      pushFromDual("F(d)", fDualCurve, Math.max(1, Math.round(fLen * 0.25)));
      pushFromDual("F(d)", fDualCurve, Math.max(2, Math.round(fLen * 0.5)));
      return rows;
    }

    if (!gf) return [];
    const pick = (arr: typeof gf.G, frac: number, label: "G(d)" | "F(d)"): GfSummaryRow | null => {
      if (!arr.length) return null;
      const pt = arr[Math.min(arr.length - 1, Math.max(1, Math.round(arr.length * frac)))];
      const pos =
        label === "G(d)"
          ? pt.obs > pt.hi
            ? "Por encima de banda CSR (agrupado)"
            : pt.obs < pt.lo
              ? "Por debajo de banda CSR (disperso)"
              : "Dentro de banda CSR"
          : pt.obs < pt.lo
            ? "Por debajo de banda CSR (agrupado)"
            : pt.obs > pt.hi
              ? "Por encima de banda CSR (disperso)"
              : "Dentro de banda CSR";
      return {
        fn: label,
        r_km: `${pt.r_km.toFixed(1)} km`,
        obs: pt.obs.toFixed(3),
        theo: pt.theo.toFixed(3),
        band: `[${pt.lo.toFixed(3)}, ${pt.hi.toFixed(3)}]`,
        regime: pos,
        interpretation: interpretGfSummaryRow(
          label,
          pt.r_km,
          pt.obs,
          pt.theo,
          pt.lo,
          pt.hi
        ),
      };
    };
    return [
      pick(gf.G, 0.25, "G(d)"),
      pick(gf.G, 0.5, "G(d)"),
      pick(gf.F, 0.25, "F(d)"),
      pick(gf.F, 0.5, "F(d)"),
    ].filter((x): x is GfSummaryRow => x !== null);
  }, [gDualCurve, fDualCurve, gf]);

  const interp = useMemo(
    () =>
      buildCap3Interpretations({
        dataset: activeDataset,
        paramFo,
        mentorDist,
        secondOrder,
        edgeMode,
        gDual: gDualCurve,
        fDual: fDualCurve,
      }),
    [activeDataset, paramFo, mentorDist, secondOrder, edgeMode, gDualCurve, fDualCurve]
  );

  const examples = useMemo(
    () =>
      buildCap3Examples({
        dataset: activeDataset,
        nnRow: paramFo?.nearest_neighbor ?? null,
        edgeMode,
        annRows,
        secondOrder,
        gfData: gf ?? null,
        gDual: gDualCurve,
        fDual: fDualCurve,
      }),
    [activeDataset, paramFo, edgeMode, annRows, secondOrder, gf, gDualCurve, fDualCurve]
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de métodos basados en distancia y funciones de Ripley ({activeDataset})</h2>
      <ul
        style={{
          margin: 0,
          paddingInlineStart: "1.2rem",
          display: "grid",
          gap: "0.45rem",
        }}
      >
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const resultsContent = (
    <div className="stack">
      {/* 1. Análisis NN y gráfica z-score (#/10/26–27) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Análisis de vecino más cercano (NN) y distribución normal z ({activeDataset})
            </h2>
            <p className="kpi-note">
              Diagnóstico de Clark–Evans sobre la curva normal estándar
              (Agrupado / Aleatorio / Disperso) con sensibilidad de corrección de
              borde.
            </p>
          </div>
          <label className="control-field">
            <span>Referencia CSR / borde NN</span>
            <select
              value={edgeMode}
              onChange={(e) =>
                setEdgeMode(e.target.value as "donnelly" | "naive" | "mc")
              }
            >
              <option value="donnelly">Donnelly (TLC con borde)</option>
              <option value="naive">Sin corrección (TLC ingenuo)</option>
              <option value="mc">Monte Carlo CSR empírico en W</option>
            </select>
          </label>
        </div>

        <div className="panel-grid-2" style={{ marginBlockStart: "0.75rem" }}>
          <NearestNeighborBellChart
            title={`Distribución estandarizada NN (${activeDataset} · ${
              edgeMode === "naive"
                ? "TLC ingenuo"
                : edgeMode === "mc"
                  ? "Monte Carlo CSR"
                  : "Donnelly TLC"
            })`}
            row={nnRow}
            edgeMode={edgeMode}
          />
          <div className="stack">
            <DataTable
              caption={`Sensibilidad de Clark–Evans por borde y estructura lagrangiana (${activeDataset})`}
              rows={nnSensitivityRows}
              columns={nnSensCols}
              exportTable="nearest_neighbor_summary"
              exportLabel="Descargar CSV base"
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap3_nn}
              workedExample={examples.nn}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura de primer vecino ({activeDataset}):</strong> {interp.nn}
        </div>
      </div>

      {/* 2. ANN multi-orden k = 1..20 (#/10/28–29) */}
      <div className="card">
        <h2>
          Vecino más cercano multi-orden (ANN k = 1..20) ({activeDataset})
        </h2>
        <div className="panel-grid-2" style={{ marginBlockStart: "0.75rem" }}>
          <AnnMultiOrderChart
            title={`Curva ANN multi-orden k = 1..20 (${activeDataset})`}
            rows={annRows}
            patternLabel={activeDataset}
          />
          <div className="stack">
            <DataTable
              caption={`Hitos de distancia ANN observada frente a CSR (${activeDataset})`}
              rows={annSelectedRows}
              columns={annCols}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap3_ann}
              workedExample={examples.ann}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura multi-orden ({activeDataset}):</strong> {interp.ann}
        </div>
      </div>

      {/* 3. Función K y L de Ripley (#/10/30) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Función K y L de Ripley frente a simulación CSR ({activeDataset})
            </h2>
            <p className="kpi-note">
              Conteo acumulado de pares en radios crecientes r respecto a la
              envolvente homogénea CSR con corrección de borde.
            </p>
          </div>
          <div className="controls-row" style={{ margin: 0 }}>
            <label className="control-field">
              <span>Estadístico</span>
              <select
                value={secFn}
                onChange={(e) => setSecFn(e.target.value as "L" | "K")}
              >
                <option value="L">L(r) − r (centrada)</option>
                <option value="K">K(r) acumulada</option>
              </select>
            </label>
            <label className="control-field">
              <span>Sensibilidad radio r_max</span>
              <select
                value={rMaxKm}
                onChange={(e) =>
                  setRMaxKm(Number(e.target.value) as 60 | 90 | 120)
                }
              >
                <option value={60}>Hasta r = 60 km</option>
                <option value={90}>Hasta r = 90 km</option>
                <option value={120}>Hasta r = 120 km</option>
              </select>
            </label>
          </div>
        </div>

        <div className="stack" style={{ marginBlockStart: "0.75rem" }}>
          <RipleyDualChart
            title={`Ripley ${secFn === "L" ? "L(d) − d" : "K(d)"} · ${activeDataset} (r ≤ ${rMaxKm} km)`}
            curve={klDualCurve}
            patternPoints={obsPatternPts}
            basemap={basemap}
            bboxKm={ripleyDs?.bbox_km ?? null}
            datasetLabel={activeDataset}
            yLabel={secFn === "L" ? "L(d) − d (km)" : "K(d) (km²)"}
            xLabel="Distancia d (km)"
            centerByR={secFn === "L"}
            referenceHorizontal={secFn === "L" ? 0 : null}
            rMaxKm={rMaxKm}
            decimals={secFn === "L" ? 2 : 1}
            unitSuffix={secFn === "L" ? " km" : " km²"}
            filename={`ripley_${secFn}_${activeDataset}.svg`}
          />
          <div className="panel-grid-2">
            <DataTable
              caption="Pruebas globales CSR para K(r) y L(r)"
              rows={csrHypTests}
              columns={hypCols}
              exportTable="hypothesis_results"
              exportLabel="Descargar CSV"
              maxRows={8}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap3_kl}
              workedExample={examples.kl}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura de segundo orden ({secFn}):</strong> {interp.kl}
        </div>
      </div>

      {/* 4 & 5. Función G de Ripley (#/10/32) y Función F de Ripley (#/10/33) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Alfabeto de Ripley: Función G de Ripley y Función F de Ripley ({activeDataset})
            </h2>
            <p className="kpi-note">
              Soporte adaptativo desde d = 0 km con 99 trayectorias simuladas CSR
              (banda oscura), mediana simulada (cyan) y curva observada (roja)
              junto al patrón de dispersión evaluado.
            </p>
          </div>
          <label className="control-field">
            <span>Dominio de simulación CSR</span>
            <select
              aria-label="Dominio de simulación CSR"
              value={gfDomain}
              onChange={(e) => setGfDomain(e.target.value as "W" | "bbox")}
            >
              <option value="W">Ventana formal W (predeterminado)</option>
              <option value="bbox">Caja delimitadora (pointpats)</option>
            </select>
          </label>
        </div>
        <div className="stack" style={{ marginBlockStart: "0.75rem" }}>
          <RipleyDualChart
            title={`Función G de Ripley · G(d) · ${activeDataset}`}
            curve={gDualCurve}
            patternPoints={obsPatternPts}
            basemap={basemap}
            bboxKm={ripleyDs?.bbox_km ?? null}
            datasetLabel={activeDataset}
            yLabel="G(d) · proporción NN ≤ d"
            xLabel="Distancia d (km)"
            decimals={3}
            filename={`ripley_G_${activeDataset}_${gfDomain}.svg`}
          />
          <RipleyDualChart
            title={`Función F de Ripley · F(d) · ${activeDataset}`}
            curve={fDualCurve}
            patternPoints={obsPatternPts}
            basemap={basemap}
            bboxKm={ripleyDs?.bbox_km ?? null}
            datasetLabel={activeDataset}
            yLabel="F(d) · espacio vacío ≤ d"
            xLabel="Distancia d (km)"
            decimals={3}
            filename={`ripley_F_${activeDataset}_${gfDomain}.svg`}
          />
        </div>
        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación de G(d) y F(d) observados frente a banda CSR (${activeDataset})`}
            rows={gfSummaryRows}
            columns={gfSumCols}
          />
        </div>
        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...TOPIC_FORMULAS.cap3_gf}
            workedExample={examples.gf}
            compact
          />
        </div>
        <div className="interpretation-box">
          <strong>Lectura de G(r) y F(r):</strong> {interp.gf}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={CHAPTERS_COPY.cap3}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap3DistanceRipleyLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}

