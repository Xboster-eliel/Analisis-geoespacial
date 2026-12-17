import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap2Interpretations } from "../content/interpretations";
import {
  interpretCsrSupportRow,
  interpretDepartmentRow,
  interpretKdeRow,
  interpretNwRow,
  interpretPpmCoefRow,
  interpretPpmModelRow,
  interpretQuadratRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import {
  WINDOW_AREA_KM2,
  buildCap2Examples,
  formatDensityValue,
} from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  ExtentEnvelopeItem,
  IrregularPolygonRegion,
  KdeGridData,
  KdeSummaryRow,
  MentorDistanceResponse,
  MentorVisualResponse,
  MrdcSubtabId,
  ParametricFirstOrderResponse,
  PpmModelSpec,
  QuadratCellGeometry,
  QuadratGridCell,
  QuadratRow,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import {
  SpatialMapCanvas,
  type DensityScaleMode,
} from "../components/charts/SpatialMapCanvas";
import { Cap2DensityCsrLab } from "../components/methodology/MethodologyLabs";

interface Chapter2DistanceCsrProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

interface CsrSupportRow {
  support: string;
  area_km2: string;
  n_points: string;
  lambda_km2: string;
  interpretation: string;
}

const csrSupportCols: ColumnDef<CsrSupportRow>[] = [
  {
    key: "support",
    label: "Soporte de simulación CSR",
    isRowHeader: true,
    render: (r) => <strong>{r.support}</strong>,
  },
  {
    key: "area_km2",
    label: "Área (km²)",
    align: "right",
    render: (r) => <span className="tnum">{r.area_km2}</span>,
  },
  {
    key: "n_points",
    label: "Puntos (n)",
    align: "right",
    render: (r) => <span className="tnum">{r.n_points}</span>,
  },
  {
    key: "lambda_km2",
    label: "λ (ev/km²)",
    align: "right",
    render: (r) => <span className="tnum">{r.lambda_km2}</span>,
  },
  {
    key: "interpretation",
    label: "Interpretación detallada",
    isInterpretation: true,
    render: (r) => r.interpretation,
  },
];

type PpmCoefRow = PpmModelSpec["coefficients"][number];

function mergeQuadratCells(
  geoms: Array<QuadratCellGeometry | QuadratGridCell> | undefined,
  vals:
    | Array<{
        cell_id: string;
        area_km2?: number;
        o_k: number;
        e_k: number;
        intensity_km2: number | null;
      }>
    | undefined
): QuadratGridCell[] {
  if (!geoms || geoms.length === 0 || !vals || vals.length === 0) return [];
  const valMap = new Map(vals.map((v) => [v.cell_id, v]));
  const merged: QuadratGridCell[] = [];
  for (const g of geoms) {
    const v = valMap.get(g.cell_id);
    if (!v || !Number.isFinite(v.o_k)) continue;
    merged.push({
      cell_id: g.cell_id,
      area_km2: v.area_km2 ?? g.area_km2,
      rings: g.rings,
      o_k: v.o_k,
      e_k: Number.isFinite(v.e_k) ? v.e_k : 0,
      intensity_km2: v.intensity_km2 ?? 0,
      pearson_resid: null,
      mark_mean: null,
      mark_median: null,
    });
  }
  return merged;
}

export function Chapter2DistanceCsr({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter2DistanceCsrProps) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [densityMode, setDensityMode] = useState<DensityScaleMode>("relative");
  const [unifyColorScale, setUnifyColorScale] = useState<boolean>(true);
  const [qstatKey, setQstatKey] = useState<
    "qstat_2x2" | "qstat_4x4" | "qstat_6x6" | "square_50km"
  >("qstat_4x4");
  const [polyViewMode, setPolyViewMode] = useState<"choropleth" | "boundaries">(
    "choropleth"
  );
  const [hexKey, setHexKey] = useState<"hex_25km" | "hex_50km" | "hex_75km">(
    "hex_50km"
  );
  const [kdeBandwidth, setKdeBandwidth] = useState<15 | 25 | 40 | 60>(25);
  const [nwSuffix, setNwSuffix] = useState<
    "nw_max_pp_h25" | "nw_area_tb_h25" | "nw_duration_h25"
  >("nw_max_pp_h25");

  const [paramFo, setParamFo] =
    useState<ParametricFirstOrderResponse | null>(null);
  const [mentorVisual, setMentorVisual] =
    useState<MentorVisualResponse | null>(null);
  const [mentorDist, setMentorDist] = useState<MentorDistanceResponse | null>(
    null
  );
  const [kdeGrid, setKdeGrid] = useState<KdeGridData | null>(null);
  const [nwGrid, setNwGrid] = useState<KdeGridData | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([apiClient.getMentorVisual(), apiClient.getMentorDistance()])
      .then(([mv, md]) => {
        if (cancelled) return;
        setMentorVisual(mv);
        setMentorDist(md);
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

  const activeKdeLayerId = `${activeDataset}_kde_diggle_h${kdeBandwidth}`;
  useEffect(() => {
    let cancelled = false;
    apiClient
      .getKdeLayer(activeKdeLayerId)
      .then((res) => {
        if (!cancelled) setKdeGrid(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [activeKdeLayerId]);

  const activeNwLayerId = `${activeDataset}_${nwSuffix}`;
  useEffect(() => {
    let cancelled = false;
    apiClient
      .getKdeLayer(activeNwLayerId)
      .then((res) => {
        if (!cancelled) setNwGrid(res);
      })
      .catch(() => {
        if (!cancelled) setNwGrid(null);
      });
    return () => {
      cancelled = true;
    };
  }, [activeNwLayerId]);

  const nPoints = paramFo?.centrography?.n_points ?? 0;
  const baselineLambdaKm2 = nPoints > 0 ? nPoints / WINDOW_AREA_KM2 : 0;
  const fixedColorMax =
    densityMode === "relative" && unifyColorScale ? 3.5 : null;

  const csr = mentorDist?.csr_comparison;
  const dsCsr = csr?.by_dataset?.[activeDataset];

  const alphaEnvelopeList: ExtentEnvelopeItem[] | null = useMemo(() => {
    if (!dsCsr?.alpha_shape_rings || dsCsr.alpha_shape_rings.length === 0) {
      return null;
    }
    return [
      {
        id: "alpha_shape",
        label: `Forma Alfa (${activeDataset})`,
        area_km2: dsCsr.alpha_area_km2 ?? 0,
        area_pct_of_w: 0,
        rings: dsCsr.alpha_shape_rings,
      },
    ];
  }, [dsCsr, activeDataset]);

  const csrSupportRows: CsrSupportRow[] = useMemo(() => {
    const alphaA = dsCsr?.alpha_area_km2 ?? 0;
    const lamW = nPoints / WINDOW_AREA_KM2;
    const rows: CsrSupportRow[] = [
      {
        support: `CSR uniforme en dominio W (${activeDataset})`,
        area_km2: WINDOW_AREA_KM2.toLocaleString("es-CO", {
          maximumFractionDigits: 1,
        }),
        n_points: nPoints.toLocaleString("es-CO"),
        lambda_km2: `${lamW.toFixed(5)} (${(lamW * 1000).toFixed(1)} / 1.000 km²)`,
        interpretation: interpretCsrSupportRow(false, nPoints, alphaA),
      },
    ];
    if (alphaA > 0) {
      const lamA = nPoints / alphaA;
      rows.push({
        support: `CSR uniforme en Forma Alfa (${activeDataset})`,
        area_km2: alphaA.toLocaleString("es-CO", { maximumFractionDigits: 1 }),
        n_points: nPoints.toLocaleString("es-CO"),
        lambda_km2: `${lamA.toFixed(5)} (${(lamA / Math.max(lamW, 1e-9)).toFixed(2)}× CSR)`,
        interpretation: interpretCsrSupportRow(true, nPoints, alphaA),
      });
    }
    return rows;
  }, [nPoints, dsCsr, activeDataset]);

  const sq50Merged = useMemo(
    () =>
      mergeQuadratCells(
        paramFo?.quadrat_geometries?.["square_50km"],
        paramFo?.quadrat_cell_values?.["square_50km"]
      ),
    [paramFo]
  );

  const sq50Summary = useMemo(
    () =>
      (paramFo?.quadrats_summary ?? []).filter(
        (q) => q.grid_type === "square_50km"
      ),
    [paramFo]
  );

  const qstatObsMerged = useMemo(
    () =>
      mergeQuadratCells(
        paramFo?.quadrat_geometries?.[qstatKey],
        paramFo?.quadrat_cell_values?.[qstatKey]
      ),
    [paramFo, qstatKey]
  );

  const activeQComp = dsCsr?.qstat_comparison?.[qstatKey] ?? null;
  const qstatCsrMerged = useMemo(
    () =>
      mergeQuadratCells(
        paramFo?.quadrat_geometries?.[qstatKey],
        activeQComp?.csr_cells
      ),
    [paramFo, qstatKey, activeQComp]
  );

  const hexMerged = useMemo(
    () =>
      mergeQuadratCells(
        paramFo?.quadrat_geometries?.[hexKey],
        paramFo?.quadrat_cell_values?.[hexKey]
      ),
    [paramFo, hexKey]
  );

  const hexSensitivityRows = useMemo(
    () =>
      (paramFo?.quadrats_summary ?? []).filter((q) =>
        q.grid_type.startsWith("hex_")
      ),
    [paramFo]
  );

  const sortedDepartments = useMemo(() => {
    const regs = [...(mentorVisual?.irregular_polygons?.regions ?? [])];
    return regs.sort(
      (a, b) =>
        (b.densities?.[activeDataset] ?? b.density_p1_km2) -
        (a.densities?.[activeDataset] ?? a.density_p1_km2)
    );
  }, [mentorVisual, activeDataset]);

  const deptCols: ColumnDef<IrregularPolygonRegion>[] = useMemo(() => {
    const densColLabel =
      densityMode === "relative"
        ? `Razón × CSR (${activeDataset})`
        : densityMode === "per1000"
          ? `ev / 1.000 km² (${activeDataset})`
          : `λ_${activeDataset} (ev/km²)`;
    return [
      {
        key: "department",
        label: "Departamento / Sector",
        isRowHeader: true,
        render: (r) => <strong>{r.department ?? r.label}</strong>,
      },
      {
        key: "country",
        label: "Jurisdicción",
        render: (r) => r.country ?? r.zone,
      },
      {
        key: "area_km2",
        label: "Área en W (km²)",
        align: "right",
        sortValue: (r) => r.area_km2,
        render: (r) =>
          r.area_km2.toLocaleString("es-CO", { maximumFractionDigits: 1 }),
      },
      {
        key: "cnt",
        label: `n (${activeDataset})`,
        align: "right",
        sortValue: (r) => r.counts?.[activeDataset] ?? r.n_p1,
        render: (r) =>
          (r.counts?.[activeDataset] ?? r.n_p1).toLocaleString("es-CO"),
      },
      {
        key: "dens",
        label: densColLabel,
        align: "right",
        sortValue: (r) => r.densities?.[activeDataset] ?? r.density_p1_km2,
        render: (r) => {
          const raw = r.densities?.[activeDataset] ?? r.density_p1_km2;
          return formatDensityValue(raw, baselineLambdaKm2, densityMode).text;
        },
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) =>
          interpretDepartmentRow(r, activeDataset, baselineLambdaKm2, nPoints),
      },
    ];
  }, [activeDataset, densityMode, baselineLambdaKm2, nPoints]);

  const quadratCols: ColumnDef<QuadratRow>[] = useMemo(
    () => [
      {
        key: "grid_label",
        label: "Partición / escala (MAUP)",
        isRowHeader: true,
        render: (r) => <strong>{r.grid_label ?? r.grid_type}</strong>,
      },
      {
        key: "n_cells",
        label: "Celdas",
        align: "right",
        sortValue: (r) => r.n_cells ?? 0,
        render: (r) => (r.n_cells ?? 0).toLocaleString("es-CO"),
      },
      {
        key: "chi2",
        label: "χ²",
        align: "right",
        sortValue: (r) => r.chi2 ?? 0,
        render: (r) =>
          (r.chi2 ?? 0).toLocaleString("es-CO", { maximumFractionDigits: 1 }),
      },
      {
        key: "vmr",
        label: "VMR",
        align: "right",
        sortValue: (r) => r.vmr ?? 0,
        render: (r) => (r.vmr ?? 0).toFixed(2),
      },
      {
        key: "morisita",
        label: "Morisita I_d",
        align: "right",
        sortValue: (r) => r.morisita ?? 0,
        render: (r) => (r.morisita ?? 0).toFixed(3),
      },
      {
        key: "p_mc",
        label: "p (MC)",
        align: "right",
        sortValue: (r) => r.p_mc ?? 1,
        render: (r) => (r.p_mc ?? 0).toFixed(3),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretQuadratRow(r, activeDataset),
      },
    ],
    [activeDataset]
  );

  const kdeCountRows = useMemo(
    () =>
      (paramFo?.kde_summary ?? []).filter(
        (r) => !r.mark_col || r.mark_col === "intensidad"
      ),
    [paramFo]
  );

  const kdeMarkRows = useMemo(
    () =>
      (paramFo?.kde_summary ?? []).filter(
        (r) => r.mark_col && r.mark_col !== "intensidad"
      ),
    [paramFo]
  );

  const kdeCols: ColumnDef<KdeSummaryRow>[] = useMemo(
    () => [
      {
        key: "estimator",
        label: "Ancho de banda h",
        isRowHeader: true,
        sortValue: (r) => r.bandwidth_km,
        render: (r) => <strong>{r.estimator}</strong>,
      },
      {
        key: "max_val",
        label:
          densityMode === "relative"
            ? "Pico (× CSR)"
            : densityMode === "per1000"
              ? "Pico (ev/1.000 km²)"
              : "Máx. (ev/km²)",
        align: "right",
        sortValue: (r) => r.max_val,
        render: (r) =>
          formatDensityValue(r.max_val, baselineLambdaKm2, densityMode).text,
      },
      {
        key: "mean_val",
        label:
          densityMode === "relative"
            ? "Media (× CSR)"
            : densityMode === "per1000"
              ? "Media (ev/1.000 km²)"
              : "Media (ev/km²)",
        align: "right",
        sortValue: (r) => r.mean_val,
        render: (r) =>
          formatDensityValue(r.mean_val, baselineLambdaKm2, densityMode).text,
      },
      {
        key: "integral_over_W",
        label: "Integral en W",
        align: "right",
        sortValue: (r) => r.integral_over_W,
        render: (r) =>
          r.integral_over_W.toLocaleString("es-CO", {
            maximumFractionDigits: 0,
          }),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretKdeRow(r, baselineLambdaKm2),
      },
    ],
    [densityMode, baselineLambdaKm2]
  );

  const nwCols: ColumnDef<KdeSummaryRow>[] = [
    {
      key: "estimator",
      label: "Superficie condicional (h = 25 km)",
      isRowHeader: true,
      render: (r) => <strong>{r.estimator}</strong>,
    },
    {
      key: "units",
      label: "Unidades físicas",
      render: (r) => r.units,
    },
    {
      key: "min_val",
      label: "Mínimo",
      align: "right",
      render: (r) => r.min_val.toFixed(2),
    },
    {
      key: "mean_val",
      label: "Media espacial",
      align: "right",
      render: (r) => r.mean_val.toFixed(2),
    },
    {
      key: "max_val",
      label: "Máximo",
      align: "right",
      render: (r) => r.max_val.toFixed(2),
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretNwRow(r),
    },
  ];

  const ppmPat = mentorVisual?.poisson_ppm?.patterns?.[activeDataset];
  const fullPpmModel =
    ppmPat?.models?.[ppmPat.models.length - 1] ?? null;
  const nullPpmAic = ppmPat?.models?.[0]?.aic ?? 0;

  const ppmModelCols: ColumnDef<PpmModelSpec>[] = useMemo(
    () => [
      {
        key: "label",
        label: "Especificación Poisson",
        isRowHeader: true,
        render: (r) => <strong>{r.label}</strong>,
      },
      {
        key: "aic",
        label: "AIC",
        align: "right",
        sortValue: (r) => r.aic,
        render: (r) =>
          r.aic.toLocaleString("es-CO", { maximumFractionDigits: 1 }),
      },
      {
        key: "deviance",
        label: "Devianza",
        align: "right",
        sortValue: (r) => r.deviance,
        render: (r) =>
          r.deviance.toLocaleString("es-CO", { maximumFractionDigits: 1 }),
      },
      {
        key: "pseudo_r2_deviance",
        label: "Pseudo-R²",
        align: "right",
        sortValue: (r) => r.pseudo_r2_deviance,
        render: (r) => `${(r.pseudo_r2_deviance * 100).toFixed(2)} %`,
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretPpmModelRow(r, nullPpmAic),
      },
    ],
    [nullPpmAic]
  );

  const ppmCoefCols: ColumnDef<PpmCoefRow>[] = [
    {
      key: "label",
      label: "Término",
      isRowHeader: true,
      render: (r) => <strong>{r.label}</strong>,
    },
    {
      key: "estimate",
      label: "β",
      align: "right",
      sortValue: (r) => r.estimate,
      render: (r) => r.estimate.toFixed(4),
    },
    {
      key: "exp_estimate",
      label: "exp(β)",
      align: "right",
      sortValue: (r) => r.exp_estimate,
      render: (r) => r.exp_estimate.toFixed(4),
    },
    {
      key: "z",
      label: "z",
      align: "right",
      sortValue: (r) => Math.abs(r.z),
      render: (r) => r.z.toFixed(2),
    },
    {
      key: "p_value",
      label: "p",
      align: "right",
      sortValue: (r) => r.p_value,
      render: (r) => (r.p_value < 1e-4 ? "< 0,0001" : r.p_value.toFixed(4)),
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretPpmCoefRow(r),
    },
  ];

  const interp = useMemo(
    () =>
      buildCap2Interpretations({
        dataset: activeDataset,
        paramFo,
        mentorVisual,
        mentorDist,
        kdeGrid,
        nwGrid,
        qstatKey,
        hexKey,
        kdeBandwidth,
        nwSuffix,
      }),
    [
      activeDataset,
      paramFo,
      mentorVisual,
      mentorDist,
      kdeGrid,
      nwGrid,
      qstatKey,
      hexKey,
      kdeBandwidth,
      nwSuffix,
    ]
  );

  const examples = useMemo(
    () =>
      buildCap2Examples({
        dataset: activeDataset,
        nPoints,
        baselineLambda: baselineLambdaKm2,
        densityMode,
        alphaAreaKm2: dsCsr?.alpha_area_km2 ?? 0,
        sq50Merged,
        sq50Summary: sq50Summary[0] ?? null,
        qstatKey,
        qstatObsCells: qstatObsMerged,
        qstatPair: activeQComp,
        departments: sortedDepartments,
        hexKey,
        hexMerged,
        kdeGrid,
        kdeBandwidth,
        nwGrid,
        nwSuffix,
        fullPpmModel,
      }),
    [
      activeDataset,
      nPoints,
      baselineLambdaKm2,
      densityMode,
      dsCsr,
      sq50Merged,
      sq50Summary,
      qstatKey,
      qstatObsMerged,
      activeQComp,
      sortedDepartments,
      hexKey,
      hexMerged,
      kdeGrid,
      kdeBandwidth,
      nwGrid,
      nwSuffix,
      fullPpmModel,
    ]
  );

  const qstatDimDesc =
    qstatKey === "qstat_2x2"
      ? "Grilla 2 × 2 (~245 × 306 km/celda nominal antes de recorte)"
      : qstatKey === "qstat_4x4"
        ? "Grilla 4 × 4 (~122,5 × 153 km/celda nominal antes de recorte)"
        : qstatKey === "qstat_6x6"
          ? "Grilla 6 × 6 (~81,7 × 102 km/celda nominal antes de recorte)"
          : "Celdas cuadradas de 50 × 50 km (= 2.500 km² interiores)";

  const hexDimDesc =
    hexKey === "hex_25km"
      ? "Diámetro d = 25 km · área interior A_hex = 541,3 km²"
      : hexKey === "hex_75km"
        ? "Diámetro d = 75 km · área interior A_hex = 4.871,4 km²"
        : "Diámetro d = 50 km · área interior A_hex = 2.165,1 km²";

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de primer orden, CSR, cuadrantes y densidad ({activeDataset})</h2>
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
      {/* Barra superior de estandarización de densidades */}
      <div className="density-toolbar" role="region" aria-label="Estandarización de densidad del Capítulo 2">
        <div>
          <strong style={{ fontSize: "0.9rem" }}>
            Escala común de densidad en Cap. 2 ({activeDataset})
          </strong>
          <p className="kpi-note" style={{ margin: "0.18rem 0 0" }}>
            Referencia global: λ̄ = {nPoints.toLocaleString("es-CO")} / 296.021,1 km² ={" "}
            <strong className="tnum">{baselineLambdaKm2.toFixed(5)} ev/km²</strong> (
            <span className="tnum">{(baselineLambdaKm2 * 1000).toFixed(1)} ev/1.000 km²</span>) ≡{" "}
            <strong>1,00× CSR</strong>. 1,0× = densidad homogénea; &gt; 1,0× = concentración.
          </p>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.75rem" }}>
          <label className="control-field">
            <span>Unidad de densidad</span>
            <select
              aria-label="Unidad de densidad"
              value={densityMode}
              onChange={(e) =>
                setDensityMode(e.target.value as DensityScaleMode)
              }
            >
              <option value="relative">
                Relativa a CSR (múltiplos × CSR)
              </option>
              <option value="per1000">
                Tasa por 1.000 km² (ev / 1.000 km²)
              </option>
              <option value="raw">Original (eventos / km²)</option>
            </select>
          </label>

          {densityMode === "relative" ? (
            <label
              className="control-field"
              style={{ flexDirection: "row", alignItems: "center", gap: "0.45rem" }}
            >
              <input
                type="checkbox"
                checked={unifyColorScale}
                onChange={(e) => setUnifyColorScale(e.target.checked)}
                style={{ minBlockSize: "auto" }}
              />
              <span>Unificar barra de color (0× – 3,5× CSR)</span>
            </label>
          ) : null}
        </div>
      </div>

      {/* 1. Simulación de un patrón aleatorio (CSR) (#/10/17) */}
      <div className="card">
        <h2>
          Simulación de un patrón aleatorio (CSR) sobre W y Forma Alfa ({activeDataset})
        </h2>
        <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
          Proceso de Poisson homogéneo N(A) ~ Poisson(λ|A|) con n ={" "}
          {nPoints.toLocaleString("es-CO")} puntos, contrastando toda la ventana W
          (296.021,1 km²) frente a la Forma Alfa cóncava.
        </p>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Observado (${activeDataset}) + CSR uniforme en W`}
            basemap={basemap}
            genericPoints={dsCsr?.obs_sample_points ?? csr?.obs_sample_points ?? null}
            genericPointColor="#38bdf8"
            genericPointLabel={`Observado (${activeDataset})`}
            secondaryPoints={dsCsr?.csr_w_sample_points ?? csr?.csr_w_sample_points ?? null}
            secondaryPointColor="#f97316"
            secondaryPointLabel="Aleatorio CSR en W"
          />
          <SpatialMapCanvas
            title={`Observado (${activeDataset}) + CSR en Forma Alfa`}
            basemap={basemap}
            extentEnvelopes={alphaEnvelopeList}
            genericPoints={dsCsr?.obs_sample_points ?? csr?.obs_sample_points ?? null}
            genericPointColor="#38bdf8"
            genericPointLabel={`Observado (${activeDataset})`}
            secondaryPoints={
              dsCsr?.csr_alpha_sample_points ?? csr?.csr_alpha_p90_points ?? null
            }
            secondaryPointColor="#f97316"
            secondaryPointLabel="Aleatorio CSR en Forma Alfa"
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Comparación cuantitativa de soportes de simulación CSR (${activeDataset})`}
            rows={csrSupportRows}
            columns={csrSupportCols}
          />
        </div>
        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...TOPIC_FORMULAS.cap2_csr}
            workedExample={examples.csr}
            compact
          />
        </div>
        <div className="interpretation-box">
          <strong>Lectura de la simulación CSR ({activeDataset}):</strong>{" "}
          {interp.csrDual}
        </div>
      </div>

      {/* 2. Quadrant density (#/10/18) */}
      <div className="card">
        <h2>
          Densidad de cuadrantes (Quadrant density) · 50 × 50 km ({activeDataset})
        </h2>
        <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
          Malla cuadrada regular de celdas de <strong>50 × 50 km (= 2.500,0 km² en el interior)</strong>{" "}
          recortadas en el borde ∂W (entre 305,7 y 2.500,0 km²; 130 celdas válidas).
          Dividir O_k entre |A_k ∩ W| corrige el recorte de borde y permite comparar
          todas las celdas en la escala elegida.
        </p>
        <div className="panel-grid-asymmetric">
          <SpatialMapCanvas
            title={`Quadrant density O_k / |A_k ∩ W| (50 × 50 km · ${activeDataset})`}
            basemap={basemap}
            quadrats={sq50Merged}
            quadratMetric="intensity"
            densityScaleMode={densityMode}
            baselineLambdaKm2={baselineLambdaKm2}
            fixedColorMax={fixedColorMax}
          />
          <div className="stack">
            <DataTable
              caption={`Métricas de densidad de cuadrantes (50 × 50 km · ${activeDataset})`}
              rows={sq50Summary}
              columns={quadratCols}
              exportTable="quadrat_summary"
              exportLabel="Descargar CSV"
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap2_quadrant_density}
              workedExample={examples.quadrantDensity}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura de densidad por cuadrante ({activeDataset}):</strong>{" "}
          {interp.quadrantDensity}
        </div>
      </div>

      {/* 3. Estadística de cuadrantes QStatistic Observado vs CSR + MAUP (#/10/19) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Estadística de cuadrantes (QStatistic Observado vs. CSR) y sensibilidad MAUP ({activeDataset})
            </h2>
            <p className="kpi-note">
              {qstatDimDesc}. Conteos enteros O_k comparados frente a una
              realización aleatoria CSR equivalente sobre la misma partición.
            </p>
          </div>
          <label className="control-field">
            <span>Partición de cuadrantes</span>
            <select
              value={qstatKey}
              onChange={(e) =>
                setQstatKey(
                  e.target.value as
                    | "qstat_2x2"
                    | "qstat_4x4"
                    | "qstat_6x6"
                    | "square_50km"
                )
              }
            >
              <option value="qstat_2x2">QStatistic 2 × 2 (~245 × 306 km)</option>
              <option value="qstat_4x4">QStatistic 4 × 4 (~122,5 × 153 km)</option>
              <option value="qstat_6x6">QStatistic 6 × 6 (~81,7 × 102 km)</option>
              <option value="square_50km">Malla cuadrada 50 × 50 km</option>
            </select>
          </label>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label={`Observado (${activeDataset}) · ${activeQComp?.label ?? qstatKey}`}
            value={
              activeQComp && Number.isFinite(activeQComp.obs_summary?.chi2)
                ? activeQComp.obs_summary.chi2.toLocaleString("es-CO", {
                    maximumFractionDigits: 1,
                  })
                : "—"
            }
            unit={
              activeQComp && Number.isFinite(activeQComp.obs_summary?.df)
                ? `χ² (gl = ${activeQComp.obs_summary.df})`
                : "χ²"
            }
            note={
              activeQComp &&
              Number.isFinite(activeQComp.obs_summary?.vmr) &&
              Number.isFinite(activeQComp.obs_summary?.p_mc)
                ? `VMR = ${activeQComp.obs_summary.vmr.toFixed(2)} · p_mc = ${activeQComp.obs_summary.p_mc.toFixed(3)}`
                : undefined
            }
          />
          <KpiCard
            label="Patrón aleatorio simulado (CSR)"
            value={
              activeQComp && Number.isFinite(activeQComp.csr_summary?.chi2)
                ? activeQComp.csr_summary.chi2.toLocaleString("es-CO", {
                    maximumFractionDigits: 1,
                  })
                : "—"
            }
            unit={
              activeQComp && Number.isFinite(activeQComp.csr_summary?.df)
                ? `χ² (gl = ${activeQComp.csr_summary.df})`
                : "χ²"
            }
            note={
              activeQComp &&
              Number.isFinite(activeQComp.csr_summary?.vmr) &&
              Number.isFinite(activeQComp.csr_summary?.p_chi2)
                ? `VMR = ${activeQComp.csr_summary.vmr.toFixed(2)} · p = ${activeQComp.csr_summary.p_chi2.toFixed(4)}`
                : undefined
            }
          />
        </div>

        <div className="panel-grid-2">
          <SpatialMapCanvas
            title={`Conteo observado O_k (${activeDataset} · ${activeQComp?.label ?? qstatKey})`}
            basemap={basemap}
            quadrats={qstatObsMerged}
            quadratMetric="count"
            showQuadratCounts={true}
          />
          <SpatialMapCanvas
            title={`Conteo aleatorio CSR (${activeQComp?.label ?? qstatKey})`}
            basemap={basemap}
            quadrats={qstatCsrMerged}
            quadratMetric="count"
            showQuadratCounts={true}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Sensibilidad MAUP multiescala sobre particiones de cuadrantes (${activeDataset})`}
            rows={paramFo?.quadrats_summary ?? []}
            columns={quadratCols}
            maxRows={9}
          />
        </div>
        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...TOPIC_FORMULAS.cap2_qstat}
            workedExample={examples.qstat}
            compact
          />
        </div>
        <div className="interpretation-box">
          <strong>Inferencia QStatistic y MAUP ({activeDataset}):</strong>{" "}
          {interp.qstat}
        </div>
      </div>

      {/* 4. Densidad en mallas irregulares: Departamentos reales GADM 4.1 (#/10/20) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Densidad en mallas irregulares: Departamentos reales en W ({activeDataset})
            </h2>
            <p className="kpi-note">
              Límites departamentales oficiales GADM 4.1 recortados a W (24 unidades,
              desde 136,9 km² hasta Antioquia 62.960,9 km²), normalizados por área
              efectiva y mostrados en la escala común del capítulo.
            </p>
          </div>
          <label className="control-field">
            <span>Visualización departamental</span>
            <select
              value={polyViewMode}
              onChange={(e) =>
                setPolyViewMode(e.target.value as "choropleth" | "boundaries")
              }
            >
              <option value="choropleth">Coropleta normalizada</option>
              <option value="boundaries">Puntos sobre límites departamentales</option>
            </select>
          </label>
        </div>

        <div className="panel-grid-asymmetric" style={{ marginBlockStart: "0.75rem" }}>
          <SpatialMapCanvas
            title={`Departamentos en W (${
              polyViewMode === "boundaries"
                ? `Eventos ${activeDataset} + límites`
                : `Densidad ${activeDataset}`
            })`}
            basemap={basemap}
            irregularPolygons={sortedDepartments}
            polygonDensityDataset={activeDataset}
            polygonDisplayMode={polyViewMode}
            densityScaleMode={densityMode}
            baselineLambdaKm2={baselineLambdaKm2}
            fixedColorMax={fixedColorMax}
            genericPoints={
              polyViewMode === "boundaries"
                ? (dsCsr?.obs_sample_points ?? csr?.obs_sample_points ?? null)
                : null
            }
            genericPointColor="#38bdf8"
            genericPointLabel={`Eventos ${activeDataset}`}
          />
          <div className="stack">
            <DataTable
              caption={`Conteos y densidad por departamento real en W (${activeDataset})`}
              rows={sortedDepartments}
              columns={deptCols}
              maxRows={12}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap2_departments}
              workedExample={examples.departments}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura departamental ({activeDataset}):</strong>{" "}
          {interp.departments}
        </div>
      </div>

      {/* 5. Densidad en mallas regulares: Hex-binning (#/10/21) */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Densidad en mallas regulares: Hex-binning ({activeDataset})
            </h2>
            <p className="kpi-note">
              {hexDimDesc}. Teselación hexagonal uniforme y sensibilidad de escala
              entre d = 25, 50 y 75 km.
            </p>
          </div>
          <label className="control-field">
            <span>Sensibilidad tamaño hexagonal</span>
            <select
              value={hexKey}
              onChange={(e) =>
                setHexKey(
                  e.target.value as "hex_25km" | "hex_50km" | "hex_75km"
                )
              }
            >
              <option value="hex_25km">Hexágonos d = 25 km (541,3 km²)</option>
              <option value="hex_50km">Hexágonos d = 50 km (2.165,1 km²)</option>
              <option value="hex_75km">Hexágonos d = 75 km (4.871,4 km²)</option>
            </select>
          </label>
        </div>

        <div className="panel-grid-asymmetric" style={{ marginBlockStart: "0.75rem" }}>
          <SpatialMapCanvas
            title={`Hex-binning (${hexKey.replace("hex_", "")} · ${activeDataset})`}
            basemap={basemap}
            quadrats={hexMerged}
            quadratMetric="intensity"
            densityScaleMode={densityMode}
            baselineLambdaKm2={baselineLambdaKm2}
            fixedColorMax={fixedColorMax}
          />
          <div className="stack">
            <DataTable
              caption={`Sensibilidad hexagonal multiescala (${activeDataset})`}
              rows={hexSensitivityRows}
              columns={quadratCols}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap2_hexbin}
              workedExample={examples.hexbin}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura Hex-binning ({activeDataset}):</strong> {interp.hexbin}
        </div>
      </div>

      {/* 6. KDE multi-h (#/10/22–24) + Regresión espacial Nadaraya–Watson revivida */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Estimación de Densidad de Kernel (KDE) · Píxeles 5 × 5 km ({activeDataset})
            </h2>
            <p className="kpi-note">
              Superficie continua suavizada sobre grilla de 5 × 5 km (= 25 km²/píxel)
              con corrección de borde de Diggle en h = 15, 25, 40 y 60 km.
            </p>
          </div>
          <label className="control-field">
            <span>Ancho de banda (h)</span>
            <select
              value={kdeBandwidth}
              onChange={(e) =>
                setKdeBandwidth(Number(e.target.value) as 15 | 25 | 40 | 60)
              }
            >
              <option value={15}>h = 15 km (detalle local)</option>
              <option value={25}>h = 25 km (referencia)</option>
              <option value={40}>h = 40 km (mesoescala)</option>
              <option value={60}>h = 60 km (gradiente regional)</option>
            </select>
          </label>
        </div>

        <div className="panel-grid-asymmetric" style={{ marginBlockStart: "0.75rem" }}>
          <SpatialMapCanvas
            title={`${activeDataset} · Densidad KDE Diggle (h = ${kdeBandwidth} km)`}
            basemap={basemap}
            kdeGrid={kdeGrid}
            palette="viridis"
            densityScaleMode={densityMode}
            baselineLambdaKm2={baselineLambdaKm2}
            fixedColorMax={fixedColorMax}
          />
          <div className="stack">
            <DataTable
              caption={`Sensibilidad de KDE Diggle según ancho de banda h (${activeDataset})`}
              rows={kdeCountRows}
              columns={kdeCols}
              exportTable="kde_summary"
              exportLabel="Descargar CSV base"
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap2_kde}
              workedExample={examples.kde}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura KDE multi-escala ({activeDataset}):</strong>{" "}
          {interp.kde}
        </div>

        {/* Sub-sección revivida: Regresión espacial Nadaraya–Watson */}
        <div
          style={{
            marginBlockStart: "1.35rem",
            paddingBlockStart: "1.15rem",
            borderBlockStart: "1px solid var(--border)",
          }}
        >
          <div className="table-header-bar">
            <div>
              <h3>
                Superficie condicional de marcas: Nadaraya–Watson (h = 25 km · {activeDataset})
              </h3>
              <p className="kpi-note">
                Promedio espacial ponderado por núcleo gaussiano h = 25 km (píxeles
                5 × 5 km) conservando unidades físicas propias (mm/h, km², h).
              </p>
            </div>
            <label className="control-field">
              <span>Marca física condicionada</span>
              <select
                value={nwSuffix}
                onChange={(e) =>
                  setNwSuffix(
                    e.target.value as
                      | "nw_max_pp_h25"
                      | "nw_area_tb_h25"
                      | "nw_duration_h25"
                  )
                }
              >
                <option value="nw_max_pp_h25">
                  Lluvia máxima max_pp (mm/h)
                </option>
                <option value="nw_area_tb_h25">
                  Área nubosa fría area_tb (km²)
                </option>
                <option value="nw_duration_h25">
                  {activeDataset === "P6_2"
                    ? "Duración acumulada (h)"
                    : "Duración total (h)"}
                </option>
              </select>
            </label>
          </div>

          <div
            className="panel-grid-asymmetric"
            style={{ marginBlockStart: "0.75rem" }}
          >
            <SpatialMapCanvas
              title={
                nwGrid?.label ??
                `${activeDataset} · Nadaraya–Watson (h = 25 km)`
              }
              basemap={basemap}
              kdeGrid={nwGrid}
              palette="inferno"
            />
            <div className="stack">
              <DataTable
                caption={`Resumen de superficies condicionales Nadaraya–Watson (${activeDataset})`}
                rows={kdeMarkRows}
                columns={nwCols}
              />
              <MathBlock
                {...TOPIC_FORMULAS.cap2_nadaraya}
                workedExample={examples.nadaraya}
                compact
              />
            </div>
          </div>
          <div className="interpretation-box">
            <strong>Lectura Nadaraya–Watson ({activeDataset}):</strong>{" "}
            {interp.nadaraya}
          </div>
        </div>
      </div>

      {/* 7. Modelo paramétrico: Poisson log-lineal (#/10/25) */}
      <div className="card">
        <h2>
          Modelo paramétrico: Poisson log-lineal · Cuadratura 10 × 10 km ({activeDataset})
        </h2>
        <p className="kpi-note" style={{ marginBlockEnd: "0.85rem" }}>
          Regresión espacial log λ(u) = α + β·Z(u) sobre grilla de cuadratura
          Berman–Turner de <strong>10 × 10 km (= 100 km²/celda)</strong> en W con
          sensibilidad de especificación.
        </p>

        <div className="panel-grid-asymmetric">
          <SpatialMapCanvas
            title={`Intensidad predicha Poisson con covariables (${activeDataset})`}
            basemap={basemap}
            kdeGrid={ppmPat?.predicted_grid ?? null}
            palette="viridis"
            densityScaleMode={densityMode}
            baselineLambdaKm2={baselineLambdaKm2}
            fixedColorMax={fixedColorMax}
          />
          <div className="stack">
            <DataTable
              caption={`Sensibilidad entre especificaciones de Poisson (${activeDataset})`}
              rows={ppmPat?.models ?? []}
              columns={ppmModelCols}
            />
            <DataTable
              caption={`Parámetros del modelo con gradiente y distancia a costa (${activeDataset})`}
              rows={fullPpmModel?.coefficients ?? []}
              columns={ppmCoefCols}
            />
            <MathBlock
              {...TOPIC_FORMULAS.cap2_ppm}
              workedExample={examples.ppm}
              compact
            />
          </div>
        </div>
        <div className="interpretation-box">
          <strong>Lectura del modelo Poisson ({activeDataset}):</strong>{" "}
          {interp.ppm}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={CHAPTERS_COPY.cap2}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap2DensityCsrLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}
