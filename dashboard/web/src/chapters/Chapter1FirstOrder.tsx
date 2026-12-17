import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap1Interpretations } from "../content/interpretations";
import {
  interpretComparativeCentro,
  interpretExtentRow,
  interpretShiftRow,
  interpretSingleCentroMetric,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap1Examples } from "../content/workedExamples";
import type {
  BasemapData,
  CentrographyRow,
  ChapterId,
  DatasetId,
  ExtentEnvelopeItem,
  MentorExtentsResponse,
  MentorVisualResponse,
  MrdcSubtabId,
  ParametricFirstOrderResponse,
  ShiftCentrographyRow,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type ShiftMapItem,
} from "../components/charts/SpatialMapCanvas";
import { JointMarginalPlot } from "../components/charts/JointMarginalPlot";
import { Cap1CentrographyLab } from "../components/methodology/MethodologyLabs";

interface Chapter1FirstOrderProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
  onOpenFigure?: (figureId: string) => void;
}

const SHIFT_COLORS = [
  "#0072b2",
  "#d55e00",
  "#009e73",
  "#e69f00",
  "#cc79a7",
  "#56b4e9",
];

interface SingleCentroMetricRow {
  metric: string;
  value: string;
  units: string;
}

export function Chapter1FirstOrder({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter1FirstOrderProps) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [showPropVector, setShowPropVector] = useState(false);
  const [shiftMode, setShiftMode] = useState<
    "estacional" | "diurno" | "decada" | "ponderado"
  >("estacional");
  const [extentScope, setExtentScope] = useState<
    "extremos_p90" | "completo" | "anio_2010"
  >("extremos_p90");

  const [paramFo, setParamFo] =
    useState<ParametricFirstOrderResponse | null>(null);
  const [mentorVisual, setMentorVisual] =
    useState<MentorVisualResponse | null>(null);
  const [extents, setExtents] = useState<MentorExtentsResponse | null>(null);

  useEffect(() => {
    Promise.all([apiClient.getMentorVisual(), apiClient.getMentorExtents()])
      .then(([mv, ex]) => {
        setMentorVisual(mv);
        setExtents(ex);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setParamFo(null);
    apiClient
      .getParametricFirstOrder(activeDataset)
      .then((res) => {
        if (active) setParamFo(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [activeDataset]);

  const marginalData = mentorVisual?.marginals?.patterns?.[activeDataset] ?? null;
  const activeCent = paramFo?.centrography ?? null;

  const p1AndP2Endpoints = useMemo(() => {
    if (!paramFo?.centrography_all) return null;
    const p1 = paramFo.centrography_all.find((r) => r.pattern === "P1");
    const p2 = paramFo.centrography_all.find((r) => r.pattern === "P2");
    return p1 && p2 ? { p1, p2 } : null;
  }, [paramFo]);

  const singleCentroRows: SingleCentroMetricRow[] = useMemo(() => {
    if (!activeCent) return [];
    const rows: SingleCentroMetricRow[] = [
      {
        metric: `Número de eventos (${activeDataset})`,
        value: activeCent.n_points.toLocaleString("es-CO"),
        units: "registros en W",
      },
      {
        metric: "Centro medio (x̄, ȳ)",
        value: `(${activeCent.mean_x_km.toFixed(2)}, ${activeCent.mean_y_km.toFixed(2)})`,
        units: "km (EPSG:9377)",
      },
      {
        metric: "Mediana espacial (x̃, ỹ)",
        value: `(${activeCent.median_x_km.toFixed(2)}, ${activeCent.median_y_km.toFixed(2)})`,
        units: "km (L1 de Weber)",
      },
      {
        metric: "Distancia estándar (R_s)",
        value: activeCent.std_distance_km.toFixed(2),
        units: "km",
      },
      {
        metric: "Elipse SDE (semiejes a × b)",
        value:
          activeCent.sde_major_km && activeCent.sde_minor_km
            ? `${activeCent.sde_major_km.toFixed(2)} × ${activeCent.sde_minor_km.toFixed(2)}`
            : "—",
        units: "km",
      },
      {
        metric: "Orientación del eje mayor (θ)",
        value:
          activeCent.sde_angle_deg !== null
            ? `${activeCent.sde_angle_deg.toFixed(2)}°`
            : "—",
        units: "grados",
      },
      {
        metric: "Anisotropía (1 − b/a)",
        value:
          activeCent.anisotropy !== null
            ? activeCent.anisotropy.toFixed(3)
            : "—",
        units: "adimensional",
      },
      {
        metric: "Área del casco convexo",
        value:
          activeCent.hull_area_km2 !== null
            ? activeCent.hull_area_km2.toLocaleString("es-CO", {
                maximumFractionDigits: 1,
              })
            : "—",
        units: "km²",
      },
      {
        metric: "Área del rectángulo mínimo (MRR)",
        value:
          activeCent.mrr_area_km2 !== null
            ? activeCent.mrr_area_km2.toLocaleString("es-CO", {
                maximumFractionDigits: 1,
              })
            : "—",
        units: "km²",
      },
    ];
    return rows;
  }, [activeCent, activeDataset]);

  const activeShiftRows: ShiftCentrographyRow[] = useMemo(() => {
    if (!paramFo) return [];
    if (shiftMode === "ponderado") {
      return paramFo.weighted_shifts ?? [];
    }
    return (paramFo.temporal_shifts ?? []).filter((r) => r.group === shiftMode);
  }, [paramFo, shiftMode]);

  const shiftMapSeries: ShiftMapItem[] = useMemo(
    () =>
      activeShiftRows.map((r, idx) => ({
        id: `${r.group}_${r.stratum}`,
        label: r.stratum,
        mean_x_km: r.mean_x_km,
        mean_y_km: r.mean_y_km,
        sde_major_km: r.sde_major_km,
        sde_minor_km: r.sde_minor_km,
        sde_angle_deg: r.sde_angle_deg,
        color: SHIFT_COLORS[idx % SHIFT_COLORS.length],
        dashed: idx > 0 && shiftMode === "ponderado",
      })),
    [activeShiftRows, shiftMode]
  );

  const extentKey = useMemo(() => {
    if (extentScope === "extremos_p90") {
      const candidate = `${activeDataset}_extremos_p90`;
      if (extents?.subsets?.[candidate]) return candidate;
      return "P1_extremos_p90";
    }
    if (extentScope === "completo") {
      if (extents?.subsets?.[activeDataset]) return activeDataset;
      return "P1_completo";
    }
    return "P1_anio_2010";
  }, [extentScope, activeDataset, extents]);

  const activeExtentSubset =
    extents?.subsets?.[extentKey] ?? extents?.subsets?.["P1_extremos_p90"] ?? null;

  const singleCentroCols = useMemo<ColumnDef<SingleCentroMetricRow>[]>(
    () => [
      {
        key: "metric",
        label: "Parámetro centrográfico",
        isRowHeader: true,
        render: (r) => <strong>{r.metric}</strong>,
      },
      {
        key: "value",
        label: "Valor observado",
        align: "right",
        render: (r) => <span className="tnum">{r.value}</span>,
      },
      {
        key: "units",
        label: "Unidades / referencia",
        render: (r) => r.units,
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) =>
          interpretSingleCentroMetric(r.metric, activeCent, activeDataset),
      },
    ],
    [activeCent, activeDataset]
  );

  const centroCols = useMemo<ColumnDef<CentrographyRow>[]>(() => {
    const p1Ref = paramFo?.centrography_all?.find((r) => r.pattern === "P1");
    return [
      {
        key: "pattern",
        label: "Conjunto",
        isRowHeader: true,
        render: (r) => <strong className="tnum">{r.pattern}</strong>,
      },
      {
        key: "n_points",
        label: "n",
        align: "right",
        sortValue: (r) => r.n_points,
        render: (r) => r.n_points.toLocaleString("es-CO"),
      },
      {
        key: "mean_x_km",
        label: "Centro medio (km)",
        render: (r) => `${r.mean_x_km.toFixed(1)}, ${r.mean_y_km.toFixed(1)}`,
      },
      {
        key: "median_x_km",
        label: "Mediana esp. (km)",
        render: (r) => `${r.median_x_km.toFixed(1)}, ${r.median_y_km.toFixed(1)}`,
      },
      {
        key: "std_distance_km",
        label: "R_s (km)",
        align: "right",
        sortValue: (r) => r.std_distance_km,
        render: (r) => r.std_distance_km.toFixed(2),
      },
      {
        key: "sde_angle_deg",
        label: "θ SDE (°)",
        align: "right",
        sortValue: (r) => r.sde_angle_deg ?? 0,
        render: (r) =>
          r.sde_angle_deg !== null ? `${r.sde_angle_deg.toFixed(1)}°` : "—",
      },
      {
        key: "anisotropy",
        label: "Anisotropía",
        align: "right",
        sortValue: (r) => r.anisotropy ?? 0,
        render: (r) =>
          r.anisotropy !== null ? r.anisotropy.toFixed(3) : "—",
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretComparativeCentro(r, p1Ref),
      },
    ];
  }, [paramFo]);

  const shiftCols = useMemo<ColumnDef<ShiftCentrographyRow>[]>(() => {
    const baseRow = activeShiftRows[0];
    return [
      {
        key: "stratum",
        label: "Estrato / Ponderación",
        isRowHeader: true,
        render: (r) => <strong>{r.stratum}</strong>,
      },
      {
        key: "n_points",
        label: "n",
        align: "right",
        sortValue: (r) => r.n_points,
        render: (r) => r.n_points.toLocaleString("es-CO"),
      },
      {
        key: "mean_x_km",
        label: "Centro (x, y km)",
        render: (r) => `${r.mean_x_km.toFixed(1)} ; ${r.mean_y_km.toFixed(1)}`,
      },
      {
        key: "std_distance_km",
        label: "R_s (km)",
        align: "right",
        sortValue: (r) => r.std_distance_km,
        render: (r) => r.std_distance_km.toFixed(2),
      },
      {
        key: "sde_angle_deg",
        label: "θ SDE (°)",
        align: "right",
        sortValue: (r) => r.sde_angle_deg,
        render: (r) => `${r.sde_angle_deg.toFixed(1)}°`,
      },
      {
        key: "shift_from_unweighted_km",
        label: "Desplazamiento Δ (km)",
        align: "right",
        sortValue: (r) => r.shift_from_unweighted_km ?? 0,
        render: (r) =>
          typeof r.shift_from_unweighted_km === "number"
            ? r.shift_from_unweighted_km.toFixed(2)
            : "0.00",
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretShiftRow(r, baseRow, shiftMode),
      },
    ];
  }, [activeShiftRows, shiftMode]);

  const extentCols = useMemo<ColumnDef<ExtentEnvelopeItem>[]>(() => {
    const envs = activeExtentSubset?.envelopes ?? [];
    const alphaArea = envs.find((e) => e.id === "alpha_shape")?.area_km2 ?? 0;
    const mbrArea = envs.find((e) => e.id === "mbr")?.area_km2 ?? 0;
    return [
      {
        key: "label",
        label: "Geometría de extensión",
        isRowHeader: true,
        render: (r) => <strong>{r.label}</strong>,
      },
      {
        key: "area_km2",
        label: "Área (km²)",
        align: "right",
        sortValue: (r) => r.area_km2,
        render: (r) =>
          r.area_km2.toLocaleString("es-CO", { maximumFractionDigits: 1 }),
      },
      {
        key: "area_pct_of_w",
        label: "% de W",
        align: "right",
        sortValue: (r) => r.area_pct_of_w,
        render: (r) => `${r.area_pct_of_w.toFixed(1)} %`,
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretExtentRow(r, alphaArea, mbrArea),
      },
    ];
  }, [activeExtentSubset]);

  const interp = useMemo(
    () =>
      buildCap1Interpretations({
        dataset: activeDataset,
        paramFo,
        extents,
        extentKey,
        shiftMode,
      }),
    [activeDataset, paramFo, extents, extentKey, shiftMode]
  );

  const examples = useMemo(
    () =>
      buildCap1Examples({
        dataset: activeDataset,
        activeCent,
        shiftRows: activeShiftRows,
        shiftMode,
        envelopes: activeExtentSubset?.envelopes ?? [],
        p1P2Endpoints: showPropVector ? p1AndP2Endpoints : null,
      }),
    [
      activeDataset,
      activeCent,
      activeShiftRows,
      shiftMode,
      activeExtentSubset,
      showPropVector,
      p1AndP2Endpoints,
    ]
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis interpretativa de visualización y centrografía ({activeDataset})</h2>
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
      {/* 1. Visualización conjunta + Tendencia central + Dispersión (#/10/07–10) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Diagrama conjunto con histogramas marginales y centrografía ({activeDataset})
            </h2>
            <p className="kpi-note">
              Centralidad media, mediana euclidiana, distancia estándar R_s y
              elipse SDE calculadas dinámicamente para el conjunto seleccionado ({activeDataset}).
            </p>
          </div>
          <label
            className="control-field"
            style={{ flexDirection: "row", alignItems: "center", gap: "0.45rem" }}
          >
            <input
              type="checkbox"
              checked={showPropVector}
              onChange={(e) => setShowPropVector(e.target.checked)}
              style={{ minBlockSize: "auto" }}
            />
            <span>Superponer vector P1 → P2</span>
          </label>
        </div>

        <div className="panel-grid-2" style={{ marginBlockStart: "0.75rem" }}>
          <JointMarginalPlot
            pattern={activeDataset}
            data={marginalData}
            centrography={activeCent}
          />
          <SpatialMapCanvas
            title={`Centrografía de ${activeDataset}: media, mediana, R_s y elipse SDE`}
            basemap={basemap}
            centrography={activeCent ? [activeCent] : null}
            showPropagationVector={showPropVector}
            propagationEndpoints={p1AndP2Endpoints}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Métricas centrográficas del conjunto activo (${activeDataset})`}
            rows={singleCentroRows}
            columns={singleCentroCols}
            exportTable="centrography_summary"
            exportLabel="Descargar CSV base"
          />
        </div>

        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...TOPIC_FORMULAS.cap1_centro_marginal}
            workedExample={examples.centroMarginal}
            compact
          />
        </div>

        {paramFo?.centrography_all && paramFo.centrography_all.length > 1 ? (
          <details style={{ marginBlockStart: "0.85rem" }}>
            <summary style={{ cursor: "pointer", fontSize: "0.84rem", fontWeight: 600 }}>
              Ver tabla comparativa de referencia entre conjuntos (P1–P6.2)
            </summary>
            <div style={{ marginBlockStart: "0.6rem" }}>
              <DataTable
                caption="Resumen centrográfico comparativo (P1–P6.2)"
                rows={paramFo.centrography_all}
                columns={centroCols}
              />
            </div>
          </details>
        ) : null}

        <div className="interpretation-box">
          <strong>Lectura centrográfica ({activeDataset}):</strong>{" "}
          {interp.centrography}
        </div>
      </div>

      {/* 2. Desplazamientos centrográficos dinámicos (estacionales, diurnos, década, ponderados) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Desplazamientos centrográficos estacionales, día/noche y ponderados ({activeDataset})
            </h2>
            <p className="kpi-note">
              Migración del centro medio y elipse SDE sobre W según régimen
              estacional (DEF–SON), fase diaria (HL), década o ponderación por
              marcas físicas (max_pp, area_tb y duración).
            </p>
          </div>
          <label className="control-field">
            <span>Eje de desplazamiento</span>
            <select
              value={shiftMode}
              onChange={(e) =>
                setShiftMode(
                  e.target.value as
                    | "estacional"
                    | "diurno"
                    | "decada"
                    | "ponderado"
                )
              }
            >
              <option value="estacional">Estacional (DEF → MAM → JJA → SON)</option>
              <option value="diurno">Diurno (Día vs. Noche HL)</option>
              <option value="decada">Décadas (2001–2010 vs. 2011–2020)</option>
              <option value="ponderado">
                Ponderación física (Sin ponderar → marcas)
              </option>
            </select>
          </label>
        </div>

        <div className="panel-grid-asymmetric" style={{ marginBlockStart: "0.75rem" }}>
          <SpatialMapCanvas
            title={`Mapa de desplazamiento centrográfico (${shiftMode} · ${activeDataset})`}
            basemap={basemap}
            shiftSeries={shiftMapSeries}
            shiftArrowMode={
              shiftMode === "ponderado" ? "from_first" : "sequential"
            }
          />
          <div className="stack">
            <DataTable
              caption={`Métricas de desplazamiento centrográfico (${shiftMode} · ${activeDataset})`}
              rows={activeShiftRows}
              columns={shiftCols}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap1_shifts}
              workedExample={examples.shifts}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura de desplazamientos ({shiftMode} · {activeDataset}):</strong>{" "}
          {interp.shifts}
        </div>
      </div>

      {/* 3. Extensión geométrica: Casco Convexo, Forma Alfa y sensibilidad (#/10/11–12) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Extensión espacial: Casco Convexo y Forma Alfa ({activeDataset})
            </h2>
            <p className="kpi-note">
              Contraste entre Forma Alfa cóncava, Casco Convexo, MRR, MBR y MBC
              con sensibilidad de recorte sobre W ={" "}
              {(extents?.window_area_km2 ?? 296021.12).toLocaleString("es-CO", {
                maximumFractionDigits: 2,
              })}{" "}
              km².
            </p>
          </div>
          <label className="control-field">
            <span>Sensibilidad de muestra</span>
            <select
              value={extentScope}
              onChange={(e) =>
                setExtentScope(
                  e.target.value as "extremos_p90" | "completo" | "anio_2010"
                )
              }
            >
              <option value="extremos_p90">
                Extremos ≥ p90 de {activeDataset}
              </option>
              <option value="completo">
                Catálogo completo de {activeDataset}
              </option>
              <option value="anio_2010">Submuestra anual (año 2010)</option>
            </select>
          </label>
        </div>

        <div className="panel-grid-asymmetric" style={{ marginBlockStart: "0.75rem" }}>
          <SpatialMapCanvas
            title={`Envolventes geométricas: ${
              activeExtentSubset?.label ?? extentKey
            }`}
            basemap={basemap}
            extentEnvelopes={activeExtentSubset?.envelopes ?? null}
            genericPoints={activeExtentSubset?.sample_points ?? null}
            genericPointColor="#38bdf8"
            genericPointLabel="Muestra espacial"
          />
          <div className="stack">
            <DataTable
              caption={`Área y cobertura sobre W (${
                activeExtentSubset?.label ?? extentKey
              })`}
              rows={activeExtentSubset?.envelopes ?? []}
              columns={extentCols}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap1_extents}
              workedExample={examples.extents}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura de extensión geométrica ({activeDataset}):</strong>{" "}
          {interp.extents}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={CHAPTERS_COPY.cap1}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap1CentrographyLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
