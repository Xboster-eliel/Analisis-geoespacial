import type {
  ArealDependenceResponse,
  ArealExploratoryResponse,
  ArealHeterogeneityResponse,
  CentrographyRow,
  DatasetId,
  ExtentEnvelopeItem,
  GlmModelsResponse,
  IrregularPolygonRegion,
  KdeGridData,
  MentorDistanceResponse,
  MentorRegionalizationResponse,
  NearestNeighborRow,
  ParametricClusteringResponse,
  PpmModelSpec,
  QuadratGridCell,
  QuadratRow,
  RipleyDualCurve,
  SecondOrderResponse,
  ShiftCentrographyRow,
  SurfaceKrigingResponse,
  SurfaceGpResponse,
} from "../types/api";
import type { WorkedExampleSpec } from "../components/common/MathBlock";
import type { DensityScaleMode } from "../components/charts/SpatialMapCanvas";

export const WINDOW_AREA_KM2 = 296021.12;

function fNum(v: number, digits = 2): string {
  if (!Number.isFinite(v)) return "—";
  return v.toLocaleString("es-CO", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function fInt(v: number): string {
  if (!Number.isFinite(v)) return "—";
  return Math.round(v).toLocaleString("es-CO");
}

export function formatDensityValue(
  rawKm2: number,
  baselineLambdaKm2: number,
  mode: DensityScaleMode
): { value: number; text: string; unit: string; shortUnit: string } {
  if (mode === "relative" && baselineLambdaKm2 > 0) {
    const rel = rawKm2 / baselineLambdaKm2;
    return {
      value: rel,
      text: `${fNum(rel, 2)}×`,
      unit: "× CSR (relativa)",
      shortUnit: "× CSR",
    };
  }
  if (mode === "per1000") {
    const perK = rawKm2 * 1000;
    return {
      value: perK,
      text: fNum(perK, 1),
      unit: "ev / 1.000 km²",
      shortUnit: "ev/1.000 km²",
    };
  }
  return {
    value: rawKm2,
    text: fNum(rawKm2, 4),
    unit: "eventos / km²",
    shortUnit: "ev/km²",
  };
}

export function buildCap1Examples(params: {
  dataset: DatasetId;
  activeCent: CentrographyRow | null;
  shiftRows: ShiftCentrographyRow[];
  shiftMode: "estacional" | "diurno" | "decada" | "ponderado";
  envelopes: ExtentEnvelopeItem[];
  p1P2Endpoints: { p1: CentrographyRow; p2: CentrographyRow } | null;
}): {
  centroMarginal: WorkedExampleSpec | null;
  shifts: WorkedExampleSpec | null;
  extents: WorkedExampleSpec | null;
} {
  const { dataset, activeCent, shiftRows, shiftMode, envelopes, p1P2Endpoints } =
    params;

  let centroMarginal: WorkedExampleSpec | null = null;
  if (activeCent && activeCent.sde_major_km && activeCent.sde_minor_km) {
    const a = activeCent.sde_major_km;
    const b = activeCent.sde_minor_km;
    const aniso = 1 - b / a;
    const steps = [
      `Muestra activa ${dataset}: n = ${fInt(activeCent.n_points)} puntos en EPSG:9377.`,
      `Centro medio s̄ = (${fNum(activeCent.mean_x_km, 2)}; ${fNum(
        activeCent.mean_y_km,
        2
      )}) km vs. mediana espacial s̃ = (${fNum(activeCent.median_x_km, 2)}; ${fNum(
        activeCent.median_y_km,
        2
      )}) km; distancia estándar R_s = ${fNum(activeCent.std_distance_km, 2)} km.`,
      `Sustituyendo los semiejes SDE en A_SDE = 1 − b / a = 1 − (${fNum(
        b,
        2
      )} / ${fNum(a, 2)}) = ${fNum(aniso, 3)} con orientación θ = ${fNum(
        activeCent.sde_angle_deg ?? 0,
        2
      )}°.`,
    ];
    if (p1P2Endpoints) {
      const dx = p1P2Endpoints.p2.mean_x_km - p1P2Endpoints.p1.mean_x_km;
      const dy = p1P2Endpoints.p2.mean_y_km - p1P2Endpoints.p1.mean_y_km;
      const d = Math.hypot(dx, dy);
      steps.push(
        `Vector ciclo de vida P1 → P2: Δ = √((${fNum(dx, 2)})² + (${fNum(
          dy,
          2
        )})²) = ${fNum(d, 2)} km hacia el ONO.`
      );
    }
    centroMarginal = {
      title: `Cálculo directo en ${dataset} (EPSG:9377)`,
      geometryNote:
        "Unidades proyectadas en kilómetros planos sobre el dominio formal W.",
      steps,
      interpretation: `La diferencia de ${fNum(
        Math.hypot(
          activeCent.mean_x_km - activeCent.median_x_km,
          activeCent.mean_y_km - activeCent.median_y_km
        ),
        1
      )} km entre media y mediana mide asimetría; la elipse SDE alargada (${fNum(
        aniso,
        3
      )}) refleja el corredor convectivo principal.`,
    };
  }

  let shifts: WorkedExampleSpec | null = null;
  if (shiftRows.length >= 2) {
    const base = shiftRows[0];
    const maxRow = [...shiftRows].sort(
      (x, y) =>
        (y.shift_from_unweighted_km ?? 0) - (x.shift_from_unweighted_km ?? 0)
    )[0];
    const dx = maxRow.mean_x_km - base.mean_x_km;
    const dy = maxRow.mean_y_km - base.mean_y_km;
    const delta = Math.hypot(dx, dy);
    shifts = {
      title: `Desplazamiento máximo en eje "${shiftMode}" (${dataset})`,
      geometryNote: `Referencia s̄_A = "${base.stratum}" (n = ${fInt(base.n_points)}) → estrato s̄_B = "${maxRow.stratum}" (n = ${fInt(maxRow.n_points)}).`,
      steps: [
        `Centroide base s̄_A = (${fNum(base.mean_x_km, 2)}; ${fNum(
          base.mean_y_km,
          2
        )}) km.`,
        `Centroide comparado s̄_B = (${fNum(maxRow.mean_x_km, 2)}; ${fNum(
          maxRow.mean_y_km,
          2
        )}) km.`,
        `Desplazamiento Δ = √((${fNum(maxRow.mean_x_km, 2)} − ${fNum(
          base.mean_x_km,
          2
        )})² + (${fNum(maxRow.mean_y_km, 2)} − ${fNum(base.mean_y_km, 2)})²) = ${fNum(
          delta,
          2
        )} km (Δx = ${dx >= 0 ? "+" : ""}${fNum(dx, 1)} km, Δy = ${
          dy >= 0 ? "+" : ""
        }${fNum(dy, 1)} km).`,
      ],
      interpretation: `En el eje ${shiftMode}, la migración neta de ${fNum(
        delta,
        1
      )} km desplaza el baricentro hacia el ${dy >= 0 ? "norte" : "sur"}-${
        dx >= 0 ? "este" : "oeste"
      }.`,
    };
  }

  let extents: WorkedExampleSpec | null = null;
  if (envelopes.length > 0) {
    const alpha = envelopes.find((e) => e.id === "alpha_shape") ?? envelopes[0];
    const mbr =
      envelopes.find((e) => e.id === "mbr") ?? envelopes[envelopes.length - 1];
    const pctAlpha = (100 * alpha.area_km2) / WINDOW_AREA_KM2;
    const pctMbr = (100 * mbr.area_km2) / WINDOW_AREA_KM2;
    extents = {
      title: `Cobertura %W: Forma Alfa frente a MBR`,
      geometryNote: `Referencia fija: |W| = ${fNum(WINDOW_AREA_KM2, 2)} km².`,
      steps: [
        `Forma Alfa: %W = 100 × (${fNum(alpha.area_km2, 1)} / ${fNum(
          WINDOW_AREA_KM2,
          2
        )}) = ${fNum(pctAlpha, 1)} %.`,
        `MBR (caja delimitadora): %W = 100 × (${fNum(mbr.area_km2, 1)} / ${fNum(
          WINDOW_AREA_KM2,
          2
        )}) = ${fNum(pctMbr, 1)} %.`,
        `Exceso de área rectangular no ocupada = ${fNum(
          mbr.area_km2 - alpha.area_km2,
          1
        )} km² (+${fNum(pctMbr - pctAlpha, 1)} puntos porcentuales).`,
      ],
      interpretation: `La Forma Alfa descarta ${fNum(
        mbr.area_km2 - alpha.area_km2,
        0
      )} km² de espacios vacíos que la MBR incluye artificialmente.`,
    };
  }

  return { centroMarginal, shifts, extents };
}

export function buildCap2Examples(params: {
  dataset: DatasetId;
  nPoints: number;
  baselineLambda: number;
  densityMode: DensityScaleMode;
  alphaAreaKm2: number;
  sq50Merged: QuadratGridCell[];
  sq50Summary: QuadratRow | null;
  qstatKey: string;
  qstatObsCells: QuadratGridCell[];
  qstatPair: { obs_summary: QuadratRow; csr_summary: QuadratRow } | null;
  departments: IrregularPolygonRegion[];
  hexKey: "hex_25km" | "hex_50km" | "hex_75km";
  hexMerged: QuadratGridCell[];
  kdeGrid: KdeGridData | null;
  kdeBandwidth: number;
  nwGrid: KdeGridData | null;
  nwSuffix: string;
  fullPpmModel: PpmModelSpec | null;
}): {
  csr: WorkedExampleSpec | null;
  quadrantDensity: WorkedExampleSpec | null;
  qstat: WorkedExampleSpec | null;
  departments: WorkedExampleSpec | null;
  hexbin: WorkedExampleSpec | null;
  kde: WorkedExampleSpec | null;
  nadaraya: WorkedExampleSpec | null;
  ppm: WorkedExampleSpec | null;
} {
  const {
    dataset,
    nPoints,
    baselineLambda,
    densityMode,
    alphaAreaKm2,
    sq50Merged,
    sq50Summary,
    qstatKey,
    qstatObsCells,
    qstatPair,
    departments,
    hexKey,
    hexMerged,
    kdeGrid,
    kdeBandwidth,
    nwGrid,
    nwSuffix,
    fullPpmModel,
  } = params;

  const csr: WorkedExampleSpec | null =
    nPoints > 0
      ? {
          title: `Intensidad uniforme esperada λ_Ω en ${dataset}`,
          geometryNote: `W = ${fNum(WINDOW_AREA_KM2, 2)} km²; Forma Alfa = ${fNum(
            alphaAreaKm2 > 0 ? alphaAreaKm2 : WINDOW_AREA_KM2 * 0.85,
            1
          )} km².`,
          steps: [
            `En la ventana W: λ_W = ${fInt(nPoints)} / ${fNum(
              WINDOW_AREA_KM2,
              2
            )} = ${fNum(baselineLambda, 5)} ev/km² (${fNum(
              baselineLambda * 1000,
              2
            )} ev / 1.000 km²) ≡ 1,00× CSR.`,
            alphaAreaKm2 > 0
              ? `En Forma Alfa: λ_α = ${fInt(nPoints)} / ${fNum(
                  alphaAreaKm2,
                  1
                )} = ${fNum(nPoints / alphaAreaKm2, 5)} ev/km² (${fNum(
                  nPoints / alphaAreaKm2 / baselineLambda,
                  2
                )}× CSR sobre W).`
              : `Subregión ejemplo B = cuadro interior de 50 × 50 km (2.500 km²): E[N(B)] = ${fNum(
                  baselineLambda,
                  5
                )} × 2.500 = ${fNum(baselineLambda * 2500, 1)} eventos esperados.`,
            `Un cuadrante estándar de 50 × 50 km (2.500 km²) bajo CSR recibiría en promedio E_k = ${fNum(
              baselineLambda * 2500,
              2
            )} eventos.`,
          ],
          interpretation: `Cualquier celda con densidad superior a ${fNum(
            baselineLambda * 1000,
            1
          )} ev/1.000 km² supera el nivel base 1,00× CSR.`,
        }
      : null;

  let quadrantDensity: WorkedExampleSpec | null = null;
  if (sq50Merged.length > 0 && baselineLambda > 0) {
    const fullCells = sq50Merged.filter((c) => c.area_km2 >= 2490);
    const peakFull =
      [...(fullCells.length ? fullCells : sq50Merged)].sort(
        (a, b) => (b.intensity_km2 ?? 0) - (a.intensity_km2 ?? 0)
      )[0] ?? sq50Merged[0];
    const smallestEdge = [...sq50Merged].sort((a, b) => a.area_km2 - b.area_km2)[0];
    const counts = sq50Merged.map((c) => c.o_k);
    const oBar = counts.reduce((acc, x) => acc + x, 0) / counts.length;
    const s2 =
      counts.length > 1
        ? counts.reduce((acc, x) => acc + (x - oBar) ** 2, 0) /
          (counts.length - 1)
        : 0;
    const vmrCalc = s2 / Math.max(oBar, 1e-9);
    const lamPeak = peakFull.o_k / Math.max(peakFull.area_km2, 1);
    const rhoPeak = lamPeak / baselineLambda;
    const activeFmt = formatDensityValue(lamPeak, baselineLambda, densityMode);

    quadrantDensity = {
      title: `Sustitución real en cuadrante de 50 × 50 km (${dataset})`,
      geometryNote: `Cada celda interior mide exactamente 50 × 50 km = 2.500,0 km²; las celdas sobre ∂W están recortadas desde ${fNum(
        smallestEdge.area_km2,
        1
      )} km² hasta 2.500,0 km².`,
      steps: [
        `Celda interior pico (#${peakFull.cell_id}): O_k = ${fInt(
          peakFull.o_k
        )} eventos en |A_k ∩ W| = ${fNum(peakFull.area_km2, 1)} km² → λ̂_k = ${fInt(
          peakFull.o_k
        )} / ${fNum(peakFull.area_km2, 1)} = ${fNum(lamPeak, 4)} ev/km² (= ${fNum(
          lamPeak * 1000,
          1
        )} ev / 1.000 km²).`,
        `Estandarización relativa al promedio global λ̄ = ${fNum(
          baselineLambda,
          5
        )} ev/km²: ρ_k = ${fNum(lamPeak, 4)} / ${fNum(
          baselineLambda,
          5
        )} = ${fNum(rhoPeak, 2)}× CSR (= O_k / E_k = ${fInt(
          peakFull.o_k
        )} / ${fNum(peakFull.e_k, 2)}). En escala activa (${activeFmt.shortUnit}): ${activeFmt.text}.`,
        `Control de borde en celda más recortada (#${smallestEdge.cell_id}): aunque solo tiene O_k = ${fInt(
          smallestEdge.o_k
        )} eventos, su área es ${fNum(
          smallestEdge.area_km2,
          1
        )} km² → λ̂ = ${fInt(smallestEdge.o_k)} / ${fNum(
          smallestEdge.area_km2,
          1
        )} = ${fNum(smallestEdge.intensity_km2 ?? 0, 4)} ev/km² (${fNum(
          (smallestEdge.intensity_km2 ?? 0) / baselineLambda,
          2
        )}× CSR).`,
        `Sobredispersión sobre K = ${counts.length} celdas: Ō = ${fNum(
          oBar,
          2
        )}, s_O² = ${fNum(s2, 1)} → VMR = ${fNum(s2, 1)} / ${fNum(
          oBar,
          2
        )} = ${fNum(vmrCalc, 2)} (tabla oficial: ${fNum(
          sq50Summary?.vmr ?? vmrCalc,
          2
        )}).`,
      ],
      interpretation: `Dividir entre |A_k ∩ W| iguala celdas recortadas e interiores, y ρ_k = ${fNum(
        rhoPeak,
        2
      )}× CSR traduce inmediatamente la densidad en cuántas veces supera la uniformidad.`,
    };
  }

  let qstat: WorkedExampleSpec | null = null;
  if (qstatObsCells.length > 0 && qstatPair) {
    const domCell = [...qstatObsCells].sort(
      (a, b) =>
        (b.o_k - b.e_k) ** 2 / Math.max(b.e_k, 1) -
        (a.o_k - a.e_k) ** 2 / Math.max(a.e_k, 1)
    )[0];
    const contrib = (domCell.o_k - domCell.e_k) ** 2 / Math.max(domCell.e_k, 1);
    const dimLabel =
      qstatKey === "qstat_2x2"
        ? "malla 2×2 (~245 × 306 km/celda)"
        : qstatKey === "qstat_4x4"
          ? "malla 4×4 (~122,5 × 153 km/celda)"
          : qstatKey === "qstat_6x6"
            ? "malla 6×6 (~81,7 × 102 km/celda)"
            : "malla 50 × 50 km";
    qstat = {
      title: `Aporte de un cuadrante al estadístico χ² (${dimLabel})`,
      geometryNote: `Evaluando K = ${qstatPair.obs_summary.n_cells} cuadrantes sobre W.`,
      steps: [
        `Cuadrante de mayor aporte (#${domCell.cell_id}, área = ${fNum(
          domCell.area_km2,
          1
        )} km²): E_k = ${fNum(baselineLambda, 5)} × ${fNum(
          domCell.area_km2,
          1
        )} = ${fNum(domCell.e_k, 1)} eventos esperados.`,
        `Conteo observado O_k = ${fInt(domCell.o_k)} → razón ρ_k = ${fInt(
          domCell.o_k
        )} / ${fNum(domCell.e_k, 1)} = ${fNum(
          domCell.o_k / Math.max(domCell.e_k, 1),
          2
        )}× CSR.`,
        `Aporte individual = (${fInt(domCell.o_k)} − ${fNum(
          domCell.e_k,
          1
        )})² / ${fNum(domCell.e_k, 1)} = ${fNum(contrib, 1)} (${fNum(
          (100 * contrib) / Math.max(qstatPair.obs_summary.chi2, 1),
          1
        )} % del χ² total = ${fNum(qstatPair.obs_summary.chi2, 1)} vs. CSR = ${fNum(
          qstatPair.csr_summary.chi2,
          1
        )}).`,
      ],
      interpretation: `Un solo cuadrante con exceso o déficit aporta una fracción sustancial del χ² observado, mientras el patrón CSR simulado oscila alrededor de χ² ≈ gl = ${qstatPair.csr_summary.df}.`,
    };
  }

  let departmentsSpec: WorkedExampleSpec | null = null;
  if (departments.length >= 2 && baselineLambda > 0) {
    const sorted = [...departments].sort(
      (a, b) =>
        (b.densities?.[dataset] ?? b.density_p1_km2) -
        (a.densities?.[dataset] ?? a.density_p1_km2)
    );
    const topD = sorted[0];
    const ant =
      departments.find((d) =>
        (d.department ?? d.label).toLowerCase().includes("antioquia")
      ) ?? sorted[1];
    const dTop = topD.densities?.[dataset] ?? topD.density_p1_km2;
    const nTop = topD.counts?.[dataset] ?? topD.n_p1;
    const dAnt = ant.densities?.[dataset] ?? ant.density_p1_km2;
    const nAnt = ant.counts?.[dataset] ?? ant.n_p1;
    departmentsSpec = {
      title: `Comparación justa entre departamentos de distinta superficie (${dataset})`,
      geometryNote: `Contraste directo entre ${topD.department ?? topD.label} y ${
        ant.department ?? ant.label
      } dentro de W.`,
      steps: [
        `${topD.department ?? topD.label}: n_j = ${fInt(nTop)} en ${fNum(
          topD.area_km2,
          1
        )} km² → λ̂ = ${fNum(dTop, 4)} ev/km² (${fNum(
          dTop * 1000,
          1
        )} ev/1.000 km² = ${fNum(dTop / baselineLambda, 2)}× CSR).`,
        `${ant.department ?? ant.label}: n_j = ${fInt(nAnt)} en ${fNum(
          ant.area_km2,
          1
        )} km² → λ̂ = ${fNum(dAnt, 4)} ev/km² (${fNum(
          dAnt * 1000,
          1
        )} ev/1.000 km² = ${fNum(dAnt / baselineLambda, 2)}× CSR).`,
      ],
      interpretation: `Aunque ${
        ant.area_km2 > topD.area_km2
          ? `${ant.department ?? ant.label} tiene mayor área`
          : "sus áreas difieren"
      }, dividir por |D_j ∩ W| y expresar en × CSR revela qué territorio concentra más sistemas por kilómetro cuadrado.`,
    };
  }

  let hexbin: WorkedExampleSpec | null = null;
  if (hexMerged.length > 0 && baselineLambda > 0) {
    const dKm = hexKey === "hex_25km" ? 25 : hexKey === "hex_75km" ? 75 : 50;
    const aTheo = (Math.sqrt(3) / 2) * dKm * dKm;
    const topHex = [...hexMerged].sort(
      (a, b) => (b.intensity_km2 ?? 0) - (a.intensity_km2 ?? 0)
    )[0];
    const hDens = topHex.o_k / Math.max(topHex.area_km2, 1);
    hexbin = {
      title: `Geometría y pico en Hex-binning d = ${dKm} km (${dataset})`,
      geometryNote: `Área teórica interior A_hex = (√3 / 2) × ${dKm}² = ${fNum(
        aTheo,
        1
      )} km².`,
      steps: [
        `Hexágono máximo (#${topHex.cell_id}): O_k = ${fInt(
          topHex.o_k
        )} eventos sobre ${fNum(topHex.area_km2, 1)} km².`,
        `Densidad λ̂_k = ${fInt(topHex.o_k)} / ${fNum(topHex.area_km2, 1)} = ${fNum(
          hDens,
          4
        )} ev/km² (= ${fNum(hDens * 1000, 1)} ev/1.000 km² = ${fNum(
          hDens / baselineLambda,
          2
        )}× CSR).`,
      ],
      interpretation: `En resolución d = ${dKm} km, la densidad máxima equivale a ${fNum(
        hDens / baselineLambda,
        2
      )} veces el promedio homogéneo del dominio W.`,
    };
  }

  let kde: WorkedExampleSpec | null = null;
  if (kdeGrid && baselineLambda > 0) {
    const rhoMax = kdeGrid.max_val / baselineLambda;
    const rhoMean = kdeGrid.mean_val / baselineLambda;
    kde = {
      title: `Lectura del pico KDE (h = ${kdeBandwidth} km · ${dataset})`,
      geometryNote: `Píxeles regulares de 5 × 5 km = 25 km² (100 × 125 celdas sobre la grilla de W).`,
      steps: [
        `Pico continuo observado: λ̂_máx = ${fNum(
          kdeGrid.max_val,
          4
        )} ev/km² (= ${fNum(kdeGrid.max_val * 1000, 1)} ev/1.000 km²).`,
        `En múltiplos CSR: ρ_máx = ${fNum(kdeGrid.max_val, 4)} / ${fNum(
          baselineLambda,
          5
        )} = ${fNum(rhoMax, 2)}× CSR (media sobre W = ${fNum(rhoMean, 2)}× CSR).`,
      ],
      interpretation: `En un ancho de banda h = ${kdeBandwidth} km, los focos más activos concentran casi ${fNum(
        rhoMax,
        1
      )} veces la densidad promedio de W.`,
    };
  }

  let nadaraya: WorkedExampleSpec | null = null;
  if (nwGrid) {
    const markName =
      nwSuffix === "nw_max_pp_h25"
        ? "lluvia máxima (max_pp)"
        : nwSuffix === "nw_area_tb_h25"
          ? "área nubosa fría (area_tb)"
          : dataset === "P6_2"
            ? "duración acumulada"
            : "duración total";
    nadaraya = {
      title: `Esperanza condicional Nadaraya–Watson (${markName} · ${dataset})`,
      geometryNote: `Núcleo gaussiano h = 25 km evaluado en píxeles de 5 × 5 km dentro del soporte con eventos.`,
      steps: [
        `Superficie física de ${markName}: mínimo = ${fNum(
          nwGrid.min_val,
          2
        )} ${nwGrid.units}, media espacial = ${fNum(nwGrid.mean_val, 2)} ${
          nwGrid.units
        }, máximo = ${fNum(nwGrid.max_val, 2)} ${nwGrid.units}.`,
        `Diferencia frente a KDE: Nadaraya–Watson divide la suma ponderada de marcas entre la suma de pesos K_h, por lo que no depende del área de píxel ni de la frecuencia total.`,
      ],
      interpretation: `Una zona puede tener menor densidad de eventos en KDE y aun así exhibir altos promedios condicionales de ${markName} (hasta ${fNum(
        nwGrid.max_val,
        1
      )} ${nwGrid.units}).`,
    };
  }

  let ppm: WorkedExampleSpec | null = null;
  if (fullPpmModel && fullPpmModel.coefficients.length > 0) {
    const coast =
      fullPpmModel.coefficients.find((c) => c.term.includes("coast")) ??
      fullPpmModel.coefficients[fullPpmModel.coefficients.length - 1];
    const pctPerUnit = (coast.exp_estimate - 1) * 100;
    ppm = {
      title: `Efecto multiplicativo exp(β) en modelo Poisson (${dataset})`,
      geometryNote: `Cuadratura Berman–Turner con celdas de 10 × 10 km = 100 km².`,
      steps: [
        `Término "${coast.label}": β = ${fNum(coast.estimate, 4)} → exp(β) = ${fNum(
          coast.exp_estimate,
          4
        )}.`,
        `Un incremento unitario (+1) en esta covariable multiplica λ(u) por ${fNum(
          coast.exp_estimate,
          4
        )} (variación relativa de ${pctPerUnit >= 0 ? "+" : ""}${fNum(
          pctPerUnit,
          2
        )} %).`,
      ],
      interpretation: `El ajuste log-lineal explica ${fNum(
        fullPpmModel.pseudo_r2_deviance * 100,
        2
      )} % de la devianza espacial con AIC = ${fNum(fullPpmModel.aic, 1)}.`,
    };
  }

  return {
    csr,
    quadrantDensity,
    qstat,
    departments: departmentsSpec,
    hexbin,
    kde,
    nadaraya,
    ppm,
  };
}

export function buildCap3Examples(params: {
  dataset: DatasetId;
  nnRow: NearestNeighborRow | null;
  edgeMode: "donnelly" | "naive" | "mc";
  annRows: Array<{ k: number; obs_km: number; theo_csr_km: number; ratio: number }>;
  secondOrder: SecondOrderResponse | null;
  gfData: MentorDistanceResponse["gf_envelopes"][string] | null;
  gDual?: RipleyDualCurve | null;
  fDual?: RipleyDualCurve | null;
}): {
  nn: WorkedExampleSpec | null;
  ann: WorkedExampleSpec | null;
  kl: WorkedExampleSpec | null;
  gf: WorkedExampleSpec | null;
} {
  const { dataset, nnRow, edgeMode, annRows, secondOrder, gfData, gDual, fDual } = params;

  let nn: WorkedExampleSpec | null = null;
  if (nnRow) {
    const expVal =
      edgeMode === "naive"
        ? nnRow.expected_d1_naive_km
        : edgeMode === "mc"
          ? (nnRow.mc_mean_d1_km ?? nnRow.expected_d1_donnelly_km)
          : nnRow.expected_d1_donnelly_km;
    const rVal =
      edgeMode === "naive"
        ? nnRow.clark_evans_R_naive
        : edgeMode === "mc"
          ? (nnRow.mc_R ?? nnRow.clark_evans_R)
          : nnRow.clark_evans_R;
    const zVal =
      edgeMode === "naive"
        ? (nnRow.clark_evans_z_naive ?? nnRow.clark_evans_z)
        : edgeMode === "mc"
          ? (nnRow.mc_z ?? nnRow.clark_evans_z)
          : nnRow.clark_evans_z;
    const modeTitle =
      edgeMode === "naive"
        ? "Naive sin borde (TLC)"
        : edgeMode === "mc"
          ? `Monte Carlo CSR empírico (M = ${nnRow.mc_n_simulations ?? 199})`
          : "Donnelly con corrección de borde (TLC)";
    const steps = [
      `Distancia media observada d̄₁ = ${fNum(nnRow.mean_d1_km, 3)} km${
        typeof nnRow.boot_d1_ci95_lo_km === "number" &&
        typeof nnRow.boot_d1_ci95_hi_km === "number"
          ? ` (IC 95 % bootstrap 1D sobre {d_{i,(1)}}: [${fNum(
              nnRow.boot_d1_ci95_lo_km,
              3
            )}, ${fNum(nnRow.boot_d1_ci95_hi_km, 3)}] km)`
          : ""
      }; referencia CSR = ${fNum(expVal, 3)} km.`,
      `Razón R = ${fNum(nnRow.mean_d1_km, 3)} / ${fNum(expVal, 3)} = ${fNum(
        rVal,
        3
      )} (< 1 → los vecinos están más cerca de lo esperado bajo CSR).`,
      edgeMode === "mc" && typeof nnRow.mc_p_value === "number"
        ? `Contraste empírico CSR en W: p_MC = ${fNum(
            nnRow.mc_p_value,
            4
          )} (z empírico = ${fNum(zVal, 2)}; ningún sorteo CSR alcanzó un promedio tan bajo).`
        : `Puntaje normal TLC z = ${fNum(
            zVal,
            2
          )} (cae muy a la izquierda del umbral crítico z = −1,65).`,
    ];
    nn = {
      title: `Cálculo Clark–Evans (${modeTitle} · ${dataset})`,
      steps,
      interpretation: `El valor R = ${fNum(
        rVal,
        3
      )} indica que los eventos en ${dataset} están en promedio un ${fNum(
        (1 - rVal) * 100,
        1
      )} % más próximos entre sí que bajo aleatoriedad completa; el bootstrap se aplica al vector {d_{i,(1)}} porque remuestrear coordenadas crearía duplicados con distancia cero.`,
    };
  }

  let ann: WorkedExampleSpec | null = null;
  if (annRows.length > 0) {
    const k1 = annRows[0];
    const k10 = annRows.find((r) => r.k === 10) ?? annRows[annRows.length - 1];
    ann = {
      title: `Razón multi-orden k = ${k1.k} vs. k = ${k10.k} (${dataset})`,
      steps: [
        `Orden k = ${k1.k}: d̄₁ obs = ${fNum(k1.obs_km, 2)} km vs. CSR = ${fNum(
          k1.theo_csr_km,
          2
        )} km → razón = ${fNum(k1.ratio, 3)}.`,
        `Orden k = ${k10.k}: d̄₁₀ obs = ${fNum(
          k10.obs_km,
          2
        )} km vs. CSR = ${fNum(k10.theo_csr_km, 2)} km → razón = ${fNum(
          k10.ratio,
          3
        )}.`,
      ],
      interpretation: `Permanecer por debajo de 1,00 hasta k = ${k10.k} demuestra que los conglomerados agrupan decenas de eventos, no solo parejas.`,
    };
  }

  let kl: WorkedExampleSpec | null = null;
  if (secondOrder?.points?.length) {
    const valid = secondOrder.points.filter((p) => p.obs !== null);
    if (valid.length > 0) {
      const pt = valid[Math.floor(valid.length / 2)];
      const isL = secondOrder.fn === "L";
      const val = isL ? (pt.obs ?? 0) - pt.r_km : pt.obs ?? 0;
      const ref = isL ? 0 : pt.theo ?? 0;
      kl = {
        title: `Lectura a radio r = ${fNum(pt.r_km, 0)} km (${secondOrder.fn} · ${dataset})`,
        steps: [
          `Para r = ${fNum(pt.r_km, 0)} km: ${
            isL ? "L(r) − r" : "K(r)"
          } observado = ${fNum(val, 2)} vs. teórico CSR = ${fNum(ref, 2)}.`,
          pt.hi !== null && pt.lo !== null
            ? `Envolvente CSR en r = ${fNum(pt.r_km, 0)} km: [${fNum(
                isL ? pt.lo - pt.r_km : pt.lo,
                2
              )}, ${fNum(isL ? pt.hi - pt.r_km : pt.hi, 2)}].`
            : `Supera claramente la línea teórica CSR.`,
        ],
        interpretation: `Valores por encima de la banda CSR a r = ${fNum(
          pt.r_km,
          0
        )} km confirman exceso de vecinos dentro de discos de ese radio.`,
      };
    }
  }

  let gf: WorkedExampleSpec | null = null;
  if (gDual?.support_km?.length && fDual?.support_km?.length) {
    const gIdx = Math.max(1, Math.floor(gDual.support_km.length * 0.25));
    const fIdx = Math.max(1, Math.floor(fDual.support_km.length * 0.4));
    gf = {
      title: `Lectura simultánea de G(d) y F(d) en la transición (${dataset})`,
      steps: [
        `Función G(${fNum(gDual.support_km[gIdx], 1)} km) = ${fNum(gDual.obs[gIdx], 3)} (${fNum(
          gDual.obs[gIdx] * 100,
          1
        )} % de eventos con primer vecino ≤ ${fNum(
          gDual.support_km[gIdx],
          1
        )} km) vs. mediana CSR = ${fNum(gDual.median[gIdx], 3)} (banda [${fNum(
          gDual.lo[gIdx],
          3
        )}, ${fNum(gDual.hi[gIdx], 3)}]).`,
        `Función F(${fNum(fDual.support_km[fIdx], 1)} km) = ${fNum(fDual.obs[fIdx], 3)} vs. mediana CSR = ${fNum(
          fDual.median[fIdx],
          3
        )} (banda [${fNum(fDual.lo[fIdx], 3)}, ${fNum(fDual.hi[fIdx], 3)}]).`,
      ],
      interpretation: `Cuando la curva roja de G(d) asciende por encima de la mediana cyan y F(d) permanece por debajo de su banda simulada, coexisten núcleos muy compactos con amplios claros entre focos.`,
    };
  } else if (gfData?.G?.length && gfData?.F?.length) {
    const gMid = gfData.G[Math.max(1, Math.floor(gfData.G.length * 0.25))] ?? gfData.G[0];
    const fMid = gfData.F[Math.max(1, Math.floor(gfData.F.length * 0.4))] ?? gfData.F[0];
    gf = {
      title: `Lectura simultánea de G(d) y F(d) (${dataset})`,
      steps: [
        `Función G(${fNum(gMid.r_km, 1)} km) = ${fNum(gMid.obs, 3)} (${fNum(
          gMid.obs * 100,
          1
        )} % de los eventos tienen su primer vecino ≤ ${fNum(
          gMid.r_km,
          1
        )} km) vs. mediana CSR = ${fNum(gMid.theo, 3)}.`,
        `Función F(${fNum(fMid.r_km, 1)} km) = ${fNum(fMid.obs, 3)} vs. mediana CSR = ${fNum(
          fMid.theo,
          3
        )} (espacio vacío entre focos).`,
      ],
      interpretation: `Cuando G sube más rápido que CSR y F sube más lento, coexisten núcleos muy densos con amplias zonas despejadas.`,
    };
  }

  return { nn, ann, kl, gf };
}

export function buildCap4Examples(params: {
  dataset: DatasetId;
  clustering: ParametricClusteringResponse | null;
}): WorkedExampleSpec | null {
  const { dataset, clustering } = params;
  const grid = clustering?.stability_grid ?? [];
  if (grid.length === 0) return null;
  const prim = grid.find((r) => r.is_primary) ?? grid[0];
  const elbow = clustering?.kdist?.[0]?.elbow_eps_km;
  const minAreaKm2 = Math.PI * prim.eps_km * prim.eps_km;
  const reqDensity = prim.min_samples / minAreaKm2;
  return {
    title: `Criterio de densidad núcleo DBSCAN en configuración base (${dataset})`,
    geometryNote: `Disco métrico de radio ε = ${fNum(prim.eps_km, 0)} km → área = π · ${fNum(
      prim.eps_km,
      0
    )}² = ${fNum(minAreaKm2, 1)} km².`,
    steps: [
      `Requisito núcleo |N_ε(p)| ≥ ${prim.min_samples} puntos en ${fNum(
        minAreaKm2,
        1
      )} km² equivale a exigir densidad local ≥ ${fNum(reqDensity, 4)} ev/km² (${fNum(
        reqDensity * 1000,
        1
      )} ev/1.000 km²).`,
      `Partición resultante: ${prim.n_clusters} clúster(es), ${fNum(
        prim.noise_pct,
        1
      )} % de puntos de ruido y codo k-dist en ε ≈ ${
        typeof elbow === "number" ? fNum(elbow, 2) : "—"
      } km.`,
    ],
    interpretation: `Fijar (ε, minPts) traduce el algoritmo en un umbral explícito de densidad mínima física por kilómetro cuadrado.`,
  };
}

export function buildCap5Examples(params: {
  dataset: DatasetId;
  regData: MentorRegionalizationResponse | null;
  selectedKnn: 8 | 15 | 25;
}): {
  ward: WorkedExampleSpec | null;
  kmeans: WorkedExampleSpec | null;
  regionalization: WorkedExampleSpec | null;
} {
  const { dataset, regData, selectedKnn } = params;
  const pat = regData?.patterns?.[dataset];
  if (!pat) return { ward: null, kmeans: null, regionalization: null };

  const cophWard = pat.cophenetic.find((c) => c.method.toLowerCase().includes("ward"));
  const sil4 = pat.ward_silhouette.find((s) => s.k === 4);
  const wSorted = [...pat.ward_profiles_k4].sort((a, b) => b.mean_max_pp - a.mean_max_pp);
  const ward: WorkedExampleSpec = {
    title: `Evaluación Ward K = 4 (${dataset})`,
    steps: [
      `Correlación cofenética de Ward r_coph = ${fNum(
        cophWard?.cophenetic_r ?? 0,
        4
      )}; Silhouette en el corte K = 4: s = ${fNum(sil4?.silhouette ?? 0, 4)}.`,
      wSorted.length >= 2
        ? `Régimen más intenso G${wSorted[0].cluster_id} (n = ${fInt(
            wSorted[0].n_points
          )}, max_pp = ${fNum(wSorted[0].mean_max_pp, 2)} mm/h) frente a régimen moderado G${
            wSorted[wSorted.length - 1].cluster_id
          } (${fNum(wSorted[wSorted.length - 1].mean_max_pp, 2)} mm/h).`
        : `Perfiles calculados sobre marcas estandarizadas z = (x − x̄)/s.`,
    ],
    interpretation: `Estandarizar z_ij evita que area_tb (miles de km²) domine sobre max_pp (decenas de mm/h) al calcular la distancia de Ward.`,
  };

  const k2 = pat.kmeans_sweep[0];
  const k5 = pat.kmeans_sweep.find((x) => x.k === 5) ?? pat.kmeans_sweep[pat.kmeans_sweep.length - 1];
  const drop = k2 && k5 ? (100 * (k2.inertia - k5.inertia)) / Math.max(k2.inertia, 1) : 0;
  const kmeans: WorkedExampleSpec = {
    title: `Caída de inercia WCSS K = ${k2?.k ?? 2} → K = ${k5?.k ?? 5} (${dataset})`,
    steps: [
      `WCSS(${k2?.k ?? 2}) = ${fNum(k2?.inertia ?? 0, 0)} → WCSS(${
        k5?.k ?? 5
      }) = ${fNum(k5?.inertia ?? 0, 0)} (−${fNum(drop, 1)} % de varianza intragrupo).`,
      `Silhouette en K = ${k5?.k ?? 5}: s = ${fNum(k5?.silhouette ?? 0, 4)}.`,
    ],
    interpretation: `A partir de K = 5 la ganancia adicional en WCSS se atenúa (codo), marcando un equilibrio parsimonioso de regímenes.`,
  };

  const un = pat.regionalization.unconstrained;
  const knnRow =
    pat.regionalization.knn_sensitivity?.find((x) => x.k === selectedKnn) ??
    ({
      k: selectedKnn,
      silhouette_marks: pat.regionalization.spatially_constrained.silhouette_marks,
      silhouette_space: pat.regionalization.spatially_constrained.silhouette_space,
      mean_spatial_rs_km: pat.regionalization.spatially_constrained.mean_spatial_rs_km,
    });
  const red =
    (100 * (un.mean_spatial_rs_km - knnRow.mean_spatial_rs_km)) /
    Math.max(un.mean_spatial_rs_km, 1);

  const regionalization: WorkedExampleSpec = {
    title: `Compromiso atributos vs. compacidad espacial KNN(${knnRow.k})`,
    steps: [
      `Sin restricción espacial: dispersión territorial R̄_s = ${fNum(
        un.mean_spatial_rs_km,
        1
      )} km (Silhouette marcas = ${fNum(un.silhouette_marks, 4)}).`,
      `Con grafo KNN(${knnRow.k}): R̄_s = ${fNum(
        knnRow.mean_spatial_rs_km,
        1
      )} km (−${fNum(red, 1)} % más compacto; Silhouette marcas = ${fNum(
        knnRow.silhouette_marks,
        4
      )}).`,
    ],
    interpretation: `La contigüidad espacial KNN(${knnRow.k}) reduce en ${fNum(
      red,
      1
    )} % la dispersión geográfica para obtener regiones operativas conexas.`,
  };

  return { ward, kmeans, regionalization };
}

export function buildCap6Examples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  respKey: "log_count" | "raw_count" | "mean_max_pp"
): WorkedExampleSpec | null {
  const resp = glm?.data?.gaussian?.responses?.[respKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!resp || !cell) return null;
  const spec = resp.specs[resp.specs.length - 1];
  const coefArea = resp.coefficients.find((c) => c.term === "area_km2");
  const obsVal = respKey === "log_count" ? cell.ols_log_obs : cell.y_all;
  const predVal = respKey === "log_count" ? cell.ols_log_pred : Math.max(0, Math.expm1(cell.ols_log_pred));
  return {
    title: `Predicción OLS y diagnóstico en celda real ${cell.cell_id} (${dataset})`,
    geometryNote: `Malla regular de 20 × 20 km en W (A = ${fNum(cell.area_km2, 1)} km²; x = ${fNum(cell.x_km, 0)} km, y = ${fNum(cell.y_km, 0)} km).`,
    steps: [
      `Respuesta activa "${resp.label}": R² = ${fNum(spec.r2, 4)}, R² ajustado = ${fNum(spec.adj_r2, 4)}, RMSE = ${fNum(spec.rmse, 3)}.`,
      coefArea
        ? `Pendiente del área estandarizada: β = ${fNum(coefArea.beta, 4)} (t = ${fNum(coefArea.t_stat, 2)}, VIF = ${fNum(coefArea.vif ?? 1, 2)}).`
        : `Pendientes estimadas sobre ${fInt(resp.n_obs)} celdas válidas.`,
      respKey !== "mean_max_pp"
        ? `En la celda testigo ${cell.cell_id} (conteo real = ${fInt(cell.y_all)}): observado = ${fNum(obsVal, 3)} vs. predicho OLS = ${fNum(predVal, 3)}.`
        : `Normalidad de residuos Shapiro–Wilk W = ${fNum(resp.diagnostics.shapiro_w, 4)}.`,
    ],
    interpretation: `La transformación log(Y + 1) reduce la asimetría extrema de los conteos, pero deja residuos que motivan modelos probabilísticos discretos.`,
  };
}

export function buildCap7Examples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  targetKey: "alta_recurrencia" | "presencia_extrema" | "escala_evento",
  threshold: number
): WorkedExampleSpec | null {
  const tgt = glm?.data?.logistic?.targets?.[targetKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!tgt || !cell) return null;
  const ms = tgt.model_summary;
  const b0 = tgt.coefficients.find((c) => c.term === "const");
  const topCov = tgt.coefficients
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const probCell = targetKey === "alta_recurrencia" ? cell.logit_prob_rec : cell.logit_prob_ext;
  const etaCell = Math.log(Math.max(1e-4, probCell) / Math.max(1e-4, 1 - probCell));
  const oddsCell = Math.exp(etaCell);
  return {
    title: `Cálculo paso a paso Logit → Odds → Probabilidad (${dataset})`,
    geometryNote:
      targetKey === "escala_evento"
        ? `Muestra estratificada n = ${fInt(ms.n_obs)} sistemas individuales (criterio max_pp ≥ 10 mm/h).`
        : `Celda testigo ${cell.cell_id} (A = ${fNum(cell.area_km2, 1)} km², dist. costa = ${fNum(cell.dist_coast_km, 1)} km).`,
    steps: [
      `Intercepto β₀ = ${fNum(b0?.beta ?? 0, 3)}; covariable más influyente "${topCov?.label ?? ""}" con β = ${fNum(topCov?.beta ?? 0, 3)} → Odds Ratio = ${fNum(topCov?.odds_ratio ?? 1, 3)} [IC 95 %: ${fNum(topCov?.or_ci_lo ?? 1, 2)}, ${fNum(topCov?.or_ci_hi ?? 1, 2)}].`,
      targetKey === "escala_evento"
        ? `Discriminación global AUC-ROC = ${fNum(ms.auc_roc, 3)} y Validación Cruzada 5-Fold = ${fNum(tgt.cv_5fold.mean_auc, 3)} ± ${fNum(tgt.cv_5fold.std_auc, 3)}.`
        : `En la celda ${cell.cell_id}: η = ${fNum(etaCell, 3)} → Odds = exp(${fNum(etaCell, 3)}) = ${fNum(oddsCell, 2)} → p = ${fNum(probCell * 100, 1)} % (${probCell >= threshold ? "clasificada POSITIVA" : "clasificada NEGATIVA"} con umbral τ = ${fNum(threshold, 2)}).`,
      `Pseudo-R² McFadden = ${fNum(ms.pseudo_r2_mcfadden, 4)} · Nagelkerke = ${fNum(ms.pseudo_r2_nagelkerke, 4)} · LLR p = ${ms.llr_pvalue < 1e-4 ? "< 0,0001" : fNum(ms.llr_pvalue, 4)}.`,
    ],
    interpretation: `Incluso manteniendo un umbral τ = ${fNum(threshold, 2)} editable en tiempo real, el modelo Logit ordena consistentemente las celdas por riesgo convectivo (AUC = ${fNum(ms.auc_roc, 3)}).`,
  };
}

export function buildCap8Examples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
): WorkedExampleSpec | null {
  const reg = glm?.data?.poisson?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!reg || !cell) return null;
  const ps = reg.primary_summary;
  const idSpec = reg.specs[0];
  const topCov = reg.coefficients
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const obsC = regimeKey === "total" ? cell.y_all : cell.y_p90;
  const predC = regimeKey === "total" ? cell.poisson_pred_all : ps.n_obs > 0 ? reg.cell_maps.pred[0] : 0;
  return {
    title: `Tasa Poisson con offset log(A_i) y prueba de sobredispersión (${dataset})`,
    geometryNote: `Celda ${cell.cell_id}: A = ${fNum(cell.area_km2, 1)} km² → offset ln(${fNum(cell.area_km2, 1)}) = ${fNum(Math.log(cell.area_km2), 3)}.`,
    steps: [
      `Comparación de enlaces: el enlace identidad generó ${fInt(idSpec?.n_negative_preds ?? 0)} predicciones negativas (mín. = ${fNum(idSpec?.min_pred ?? 0, 2)}), mientras el enlace log garantiza μ_i > 0 en las ${fInt(ps.n_obs)} celdas.`,
      `Mayor efecto geográfico "${topCov?.label ?? ""}": β = ${fNum(topCov?.beta ?? 0, 3)} → IRR = exp(β) = ${fNum(topCov?.irr ?? 1, 3)} (cambio multiplicativo sobre la tasa esperada).`,
      regimeKey === "total"
        ? `En celda ${cell.cell_id}: conteo real = ${fInt(obsC)}, predicción Poisson = ${fNum(predC, 2)} (residuo = ${fNum(obsC - predC, 2)}). Dispersión global φ̂ = ${fNum(ps.pearson_dispersion, 2)}.`
        : `Conteo P90 en W: ceros observados = ${fInt(ps.obs_zeros)} frente a ceros predichos por Poisson = ${fNum(ps.pred_zeros, 1)}; dispersión φ̂ = ${fNum(ps.pearson_dispersion, 2)}.`,
    ],
    interpretation: `Una dispersión de Pearson φ̂ = ${fNum(ps.pearson_dispersion, 2)} (muy superior a 1,0) advierte sobredispersión estadística y justifica pasar a Binomial Negativa (Cap. 9).`,
  };
}

export function buildCap9Examples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
): WorkedExampleSpec | null {
  const nb = glm?.data?.negbin?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!nb || !cell) return null;
  const s = nb.summary;
  const muSample = regimeKey === "total" ? cell.nb_pred_all : Math.max(0.5, nb.cell_maps.pred[0] ?? 1);
  const varPois = muSample;
  const varNb = muSample + s.alpha * muSample * muSample;
  return {
    title: `Varianza Binomial Negativa NB2 y corrección sobre Poisson (${dataset})`,
    geometryNote: `Parámetros estimados: α = ${fNum(s.alpha, 4)} (θ = 1/α = ${fNum(s.theta, 2)}).`,
    steps: [
      `Reducción de AIC frente a Poisson: ΔAIC = ${fNum(s.delta_aic_vs_poisson, 1)} (LR = ${fNum(s.lr_stat_vs_poisson, 1)}, p < 0,0001).`,
      `Para una celda con esperanza μ = ${fNum(muSample, 2)}: Poisson supone Var = ${fNum(varPois, 2)}, mientras NB2 permite Var = ${fNum(muSample, 2)} + ${fNum(s.alpha, 3)}·(${fNum(muSample, 2)})² = ${fNum(varNb, 2)}.`,
      `Razón media de errores estándar SE_NB / SE_Poisson = ${fNum(s.mean_se_inflation_vs_poisson, 2)}×.`,
    ],
    interpretation: `La Binomial Negativa conserva las tasas esperadas de la región pero amplía los errores estándar en ~${fNum(s.mean_se_inflation_vs_poisson, 2)}× para evitar falsos positivos.`,
  };
}

export function buildCap10Examples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "extremos_p90" | "total"
): WorkedExampleSpec | null {
  const zi = glm?.data?.zero_inflated?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!zi || !cell) return null;
  const poisRow = zi.tournament.find((t) => t.model === "Poisson");
  const zinbRow = zi.tournament.find((t) => t.model.includes("ZINB"));
  return {
    title: `Mezcla Zero-Inflated y reconstrucción de ceros (${dataset})`,
    geometryNote: `Ceros observados en W: ${fInt(zi.summary.obs_zeros)} celdas (${fNum(zi.summary.obs_zero_pct, 1)} %).`,
    steps: [
      `Poisson predijo ${fNum(poisRow?.pred_zeros ?? 0, 1)} ceros (error = ${fNum(poisRow?.zero_error ?? 0, 1)}); ZINB predijo ${fNum(zinbRow?.pred_zeros ?? 0, 1)} ceros (error = ${fNum(zinbRow?.zero_error ?? 0, 1)}).`,
      `Probabilidad promedio de cero estructural en ZINB: π̄ = ${fNum(zi.summary.mean_struct_zero_prob_zinb * 100, 1)} %.`,
      `En la celda testigo ${cell.cell_id}: π̂_i = ${fNum(cell.zinb_pi_p90 * 100, 1)} % de pertenecer al régimen siempre-cero y media global esperada Ŷ_ZINB = ${fNum(cell.zinb_pred_p90, 2)}.`,
    ],
    interpretation: `El torneo ubica como ganador a ${zi.summary.best_model_name} (AIC = ${fNum(zi.summary.best_aic, 1)}; Vuong ZINB vs. NB = ${fNum(zi.summary.vuong_zinb_vs_nb, 2)}).`,
  };
}

export function buildCap20GaussExamples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  respKey: "log_count" | "raw_count" | "mean_max_pp"
): WorkedExampleSpec | null {
  const resp = glm?.data?.gaussian?.responses?.[respKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!resp || !cell) return null;
  const spec = resp.specs[resp.specs.length - 1];
  const coefArea = resp.coefficients.find((c) => c.term === "area_km2");
  const sIdx = Math.max(0, resp.cell_indices.indexOf(resp.cell_indices[0] ?? 0));
  const posIdx = glm?.grid_cells?.findIndex((c) => c.cell_id === cell.cell_id) ?? sIdx;
  const obsCell = resp.cell_maps.obs[posIdx] ?? cell.ols_log_obs;
  const predCell = resp.cell_maps.pred[posIdx] ?? cell.ols_log_pred;
  return {
    title: `Predicción OLS areal (geometry) en celda ${cell.cell_id} (${dataset})`,
    geometryNote: `Malla regular 20 × 20 km recortada a W (A = ${fNum(cell.area_km2, 1)} km²; x = ${fNum(cell.x_km, 0)} km, y = ${fNum(cell.y_km, 0)} km; mask_hits = ${fInt(cell.y_all)}).`,
    steps: [
      `Respuesta areal "${resp.label}": R² = ${fNum(spec.r2, 4)}, R² ajustado = ${fNum(spec.adj_r2, 4)}, RMSE = ${fNum(spec.rmse, 3)}.`,
      coefArea
        ? `Efecto del área de celda estandarizada: β = ${fNum(coefArea.beta, 4)} (t = ${fNum(coefArea.t_stat, 2)}, VIF = ${fNum(coefArea.vif ?? 1, 2)}).`
        : `Pendientes estimadas sobre ${fInt(resp.n_obs)} celdas válidas.`,
      `En la celda testigo ${cell.cell_id}: observado = ${fNum(obsCell, 3)} vs. predicho OLS = ${fNum(predCell, 3)} (Shapiro–Wilk W = ${fNum(resp.diagnostics.shapiro_w, 4)}).`,
    ],
    interpretation: `La transformación ln(C_i + 1) reduce la asimetría de la cobertura equivalente poligonal, dejando residuos agrupados por regiones que justifican incorporar matrices W en el Capítulo 12.`,
  };
}

export function buildCap20LogitExamples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  targetKey: "alta_recurrencia" | "presencia_extrema" | "escala_evento",
  threshold: number
): WorkedExampleSpec | null {
  const tgt = glm?.data?.logistic?.targets?.[targetKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!tgt || !cell) return null;
  const ms = tgt.model_summary;
  const b0 = tgt.coefficients.find((c) => c.term === "const");
  const topCov = tgt.coefficients
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const probCell = targetKey === "alta_recurrencia" ? cell.logit_prob_rec : cell.logit_prob_ext;
  const etaCell = Math.log(Math.max(1e-4, probCell) / Math.max(1e-4, 1 - probCell));
  const oddsCell = Math.exp(etaCell);
  return {
    title: `Cálculo areal Logit → Odds → Probabilidad (${dataset})`,
    geometryNote:
      targetKey === "escala_evento"
        ? `Muestra estratificada de n = ${fInt(ms.n_obs)} máscaras poligonales geometry (criterio max_pp ≥ 10 mm/h).`
        : `Celda testigo ${cell.cell_id} (A = ${fNum(cell.area_km2, 1)} km², dist. costa = ${fNum(cell.dist_coast_km, 1)} km).`,
    steps: [
      `Intercepto β₀ = ${fNum(b0?.beta ?? 0, 3)}; mayor predictor "${topCov?.label ?? ""}" con β = ${fNum(topCov?.beta ?? 0, 3)} → OR = ${fNum(topCov?.odds_ratio ?? 1, 3)} [IC 95 %: ${fNum(topOrSafe(topCov?.or_ci_lo), 2)}, ${fNum(topOrSafe(topCov?.or_ci_hi), 2)}].`,
      targetKey === "escala_evento"
        ? `AUC-ROC = ${fNum(ms.auc_roc, 3)} y Validación Cruzada 5-Fold = ${fNum(tgt.cv_5fold.mean_auc, 3)} ± ${fNum(tgt.cv_5fold.std_auc, 3)}.`
        : `En la celda ${cell.cell_id}: η = ${fNum(etaCell, 3)} → Odds = ${fNum(oddsCell, 2)} → p̂ = ${fNum(probCell * 100, 1)} % (${probCell >= threshold ? "POSITIVA" : "NEGATIVA"} frente a τ = ${fNum(threshold, 2)}).`,
      `Pseudo-R² McFadden = ${fNum(ms.pseudo_r2_mcfadden, 4)} · Nagelkerke = ${fNum(ms.pseudo_r2_nagelkerke, 4)} · LLR p = ${ms.llr_pvalue < 1e-4 ? "< 0,0001" : fNum(ms.llr_pvalue, 4)}.`,
    ],
    interpretation: `El modelo Logit areal ordena consistentemente las coberturas poligonales y su discriminación ROC–AUC permanece estable bajo umbral móvil τ = ${fNum(threshold, 2)}.`,
  };
}

function topOrSafe(v: number | undefined): number {
  return typeof v === "number" && Number.isFinite(v) ? v : 1;
}

export function buildCap20PoisExamples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
): WorkedExampleSpec | null {
  const reg = glm?.data?.poisson?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!reg || !cell) return null;
  const ps = reg.primary_summary;
  const idSpec = reg.specs[0];
  const topCov = reg.coefficients
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const posIdx = Math.max(0, glm?.grid_cells?.findIndex((c) => c.cell_id === cell.cell_id) ?? 0);
  const obsC = reg.cell_maps.obs[posIdx] ?? (regimeKey === "total" ? cell.y_all : cell.y_p90);
  const predC = reg.cell_maps.pred[posIdx] ?? cell.poisson_pred_all;
  return {
    title: `Tasa Poisson areal con offset ln(A_i) sobre máscaras geometry (${dataset})`,
    geometryNote: `Celda ${cell.cell_id}: A = ${fNum(cell.area_km2, 1)} km² → offset ln(${fNum(cell.area_km2, 1)}) = ${fNum(Math.log(cell.area_km2), 3)}.`,
    steps: [
      `Comparación de enlaces: identidad obtuvo ${fInt(idSpec?.n_negative_preds ?? 0)} predicciones negativas (mín. = ${fNum(idSpec?.min_pred ?? 0, 2)}), mientras enlace log garantiza μ_i > 0 en las ${fInt(ps.n_obs)} celdas.`,
      `Mayor efecto geográfico "${topCov?.label ?? ""}": β = ${fNum(topCov?.beta ?? 0, 3)} → IRR = ${fNum(topCov?.irr ?? 1, 3)}.`,
      `En ${cell.cell_id}: observado = ${fInt(obsC)}, predicho Poisson = ${fNum(predC, 2)} (residuo = ${fNum(obsC - predC, 2)}). Dispersión global φ̂ = ${fNum(ps.pearson_dispersion, 2)}.`,
    ],
    interpretation: `La dispersión de Pearson φ̂ = ${fNum(ps.pearson_dispersion, 2)} (> 1,0) confirma sobredispersión areal por solapamiento de polígonos y justifica NB2 (2.0.4).`,
  };
}

export function buildCap20NbExamples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
): WorkedExampleSpec | null {
  const nb = glm?.data?.negbin?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!nb || !cell) return null;
  const s = nb.summary;
  const posIdx = Math.max(0, glm?.grid_cells?.findIndex((c) => c.cell_id === cell.cell_id) ?? 0);
  const muSample = Math.max(0.5, nb.cell_maps.pred[posIdx] ?? cell.nb_pred_all);
  const varPois = muSample;
  const varNb = muSample + s.alpha * muSample * muSample;
  return {
    title: `Varianza Binomial Negativa NB2 areal y corrección sobre Poisson (${dataset})`,
    geometryNote: `Parámetros NB2 sobre máscaras geometry: α = ${fNum(s.alpha, 4)} (θ = 1/α = ${fNum(s.theta, 2)}).`,
    steps: [
      `Mejora frente a Poisson: ΔAIC = ${fNum(s.delta_aic_vs_poisson, 1)} (LR = ${fNum(s.lr_stat_vs_poisson, 1)}, p < 0,0001).`,
      `Para celda testigo con μ = ${fNum(muSample, 2)}: Poisson asume Var = ${fNum(varPois, 2)}, mientras NB2 estima Var = ${fNum(muSample, 2)} + ${fNum(s.alpha, 3)}·(${fNum(muSample, 2)})² = ${fNum(varNb, 2)}.`,
      `Inflación media de errores estándar SE_NB / SE_Poisson = ${fNum(s.mean_se_inflation_vs_poisson, 2)}×.`,
    ],
    interpretation: `NB2 preserva la tasa areal esperada ajustando la incertidumbre en ~${fNum(s.mean_se_inflation_vs_poisson, 2)}× para evitar errores tipo I sobre el mapa.`,
  };
}

export function buildCap20ZiExamples(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "extremos_p90" | "total"
): WorkedExampleSpec | null {
  const zi = glm?.data?.zero_inflated?.regimes?.[regimeKey];
  const cell = glm?.data?.summary?.worked_sample_cell;
  if (!zi || !cell) return null;
  const poisRow = zi.tournament.find((t) => t.model === "Poisson");
  const zinbRow = zi.tournament.find((t) => t.model.includes("ZINB"));
  const posIdx = Math.max(0, glm?.grid_cells?.findIndex((c) => c.cell_id === cell.cell_id) ?? 0);
  const piCell = zi.cell_maps.prob_struct_zero_zinb[posIdx] ?? cell.zinb_pi_p90;
  const predCell = zi.cell_maps.pred_zinb[posIdx] ?? cell.zinb_pred_p90;
  return {
    title: `Mezcla Zero-Inflated areal sobre excedencia de máscaras (${dataset})`,
    geometryNote: `Ceros observados en W: ${fInt(zi.summary.obs_zeros)} de 775 celdas (${fNum(zi.summary.obs_zero_pct, 1)} %) bajo "${zi.label}".`,
    steps: [
      `Poisson predijo ${fNum(poisRow?.pred_zeros ?? 0, 1)} ceros (error = ${fNum(poisRow?.zero_error ?? 0, 1)}); ZINB predijo ${fNum(zinbRow?.pred_zeros ?? 0, 1)} ceros (error = ${fNum(zinbRow?.zero_error ?? 0, 1)}).`,
      `Probabilidad media de cero estructural ZINB: π̄ = ${fNum(zi.summary.mean_struct_zero_prob_zinb * 100, 1)} %.`,
      `En celda ${cell.cell_id}: π̂_i = ${fNum(piCell * 100, 1)} % y excedencia esperada Ŷ_ZINB = ${fNum(predCell, 2)}.`,
    ],
    interpretation: `Sobre idéntica excedencia discreta, el ganador del torneo es ${zi.summary.best_model_name} (AIC = ${fNum(zi.summary.best_aic, 1)}; Vuong ZINB vs. NB = ${fNum(zi.summary.vuong_zinb_vs_nb, 2)}).`,
  };
}

export function buildCap11Examples(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  varKey: string,
  schemeKey: string
): WorkedExampleSpec | null {
  const ch = exp?.data?.choropleth;
  const vObj = ch?.supports?.[support]?.variables?.[varKey];
  const sc = vObj?.schemes?.[schemeKey];
  if (!exp || !ch || !vObj || !sc) return null;
  const d0 = exp.dept_polygons[0];
  const dVal = ch.supports.departments.variables[varKey]?.values?.[0] ?? 0;
  return {
    title: `Cobertura por máscara geometry y ajuste ${sc.label} (${dataset})`,
    geometryNote: `${support === "grid" ? "775 celdas 20×20 km" : "24 departamentos GADM"} · Unidad ejemplo: ${d0?.department ?? "Antioquia"} (A = ${fNum(d0?.area_km2 ?? 62960.9, 1)} km²).`,
    steps: [
      `Superposición areal de máscaras: C_i = ∑_m Area(G_m ∩ U_i) / Area(U_i) (en ${d0?.department ?? "Antioquia"} = ${fNum(dVal, 1)} ${vObj.unit}).`,
      `Clasificación ${sc.label}: particiona la variable en ${sc.k_classes} rangos con cortes [${sc.bins.slice(0, 4).map((b) => fNum(b, 1)).join(", ")}${sc.bins.length > 4 ? ", ..." : ""}].`,
      `Evaluación de homogeneidad: GADF = ${fNum(sc.gadf, 3)} (${fNum(sc.gadf * 100, 1)} % de desviación absorbida; ADCM = ${fNum(sc.adcm, 1)} ${vObj.unit}).`,
    ],
    interpretation: `Al ponderar por intersección poligonal real, cada tormenta contribuye proporcionalmente a todos los territorios que cubre y GADF próximo a 1,0 minimiza la mezcla interna de clases.`,
  };
}

export function buildCap12Examples(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  weightKey: string
): WorkedExampleSpec | null {
  const gisa = exp?.data?.weights_gisa;
  const sc = gisa?.supports?.[support]?.schemes?.[weightKey];
  if (!gisa || !sc) return null;
  return {
    title: `Estandarización de pesos ${sc.label} y estadístico I de Moran (${dataset})`,
    geometryNote: `${sc.summary.n_units} unidades · promedio k̄ = ${fNum(sc.summary.mean_neighbors, 2)} vecinos por unidad.`,
    steps: [
      `Si una unidad tiene k = ${Math.round(sc.summary.mean_neighbors)} vecinos, cada peso estandarizado vale w*_{ij} = 1/${Math.max(1, Math.round(sc.summary.mean_neighbors))} = ${fNum(1 / Math.max(1, Math.round(sc.summary.mean_neighbors)), 3)} y ∑_j w*_{ij} = 1.`,
      `Moran I observado = ${fNum(sc.moran.I, 4)} frente al valor esperado bajo aleatoriedad E[I] = −1/(n−1) = ${fNum(sc.moran.EI, 4)}.`,
      `Contraste con 999 permutaciones: z = ${fNum(sc.moran.z_sim, 2)} (p = ${fNum(sc.moran.p_sim, 4)}) y Join Counts BB = ${fNum(sc.join_counts.bb, 1)}.`,
    ],
    interpretation: `Moran I > E[I] con p ≤ 0,05 confirma autocorrelación espacial positiva: valores similares tienden a colindar.`,
  };
}

export function buildCap13Examples(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  weightKey: "queen" | "knn8"
): WorkedExampleSpec | null {
  const lisa = exp?.data?.lisa?.supports?.[support]?.by_weight?.[weightKey];
  if (!lisa || !lisa.z.length) return null;
  let hhIdx = lisa.cat_raw.findIndex((c) => c === "HH");
  if (hhIdx < 0) hhIdx = 0;
  const z0 = lisa.z[hhIdx];
  const wz0 = lisa.wz[hhIdx];
  return {
    title: `Cálculo local I_i = z_i · Wz_i y filtro FDR (${dataset})`,
    geometryNote: `Unidad índice #${hhIdx + 1} (${lisa.cat_raw[hhIdx] || "NS"} · ${weightKey === "queen" ? "Queen" : "KNN-8"}).`,
    steps: [
      `Puntaje z_i = ${fNum(z0, 3)}, rezago de vecinos Wz_i = ${fNum(wz0, 3)} → I_i = (${fNum(z0, 2)})·(${fNum(wz0, 2)}) = ${fNum(lisa.local_i[hhIdx], 3)}.`,
      `Significancia individual p_raw = ${fNum(lisa.p_raw[hhIdx], 4)}; tras ajustar pruebas simultáneas por FDR, p_FDR = ${fNum(lisa.p_fdr[hhIdx], 4)}.`,
      `Conteo en el dominio: HH = ${fInt(lisa.counts_raw.HH ?? 0)} crudos → ${fInt(lisa.counts_fdr.HH ?? 0)} tras FDR.`,
    ],
    interpretation: `Aplicar corrección FDR evita reportar núcleos cálidos espurios al realizar cientos de pruebas locales simultáneas.`,
  };
}

export function buildCap14Examples(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
): WorkedExampleSpec | null {
  const ols = het?.data?.responses?.[respKey]?.cap14_ols;
  if (!ols) return null;
  const d = ols.diagnostics;
  const lmLag = d.lm_tests.find((t) => t.key === "lm_lag");
  const lmErr = d.lm_tests.find((t) => t.key === "lm_error");
  return {
    title: `Lectura de residuos OLS y Multiplicadores de Lagrange (${dataset})`,
    geometryNote: `${ols.fit.n} celdas 20×20 km · R² OLS = ${fNum(ols.fit.r2, 4)} · AIC = ${fNum(ols.fit.aic, 1)}.`,
    steps: [
      `Moran I sobre residuos OLS: I = ${fNum(d.moran_resid.I, 4)} (z = ${fNum(d.moran_resid.z, 2)}, p = ${fNum(d.moran_resid.p_val, 4)}).`,
      `LM-Lag = ${fNum(lmLag?.stat ?? 0, 2)} (p = ${fNum(lmLag?.p_val ?? 1, 4)}) vs. LM-Error = ${fNum(lmErr?.stat ?? 0, 2)} (p = ${fNum(lmErr?.p_val ?? 1, 4)}).`,
      `Ruta decidida por el árbol de Anselin: ${d.decision.recommended}.`,
    ],
    interpretation: `Un residuo OLS con Moran I significativo indica que falta modelar estructura espacial en la media, en la vecindad o en los errores.`,
  };
}

export function buildCap15Examples(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
): WorkedExampleSpec | null {
  const c15 = het?.data?.responses?.[respKey]?.cap15_regimes_multilevel;
  if (!c15) return null;
  const mlm = c15.multilevel;
  const sumVar = mlm.tau0_null + mlm.sig2_null;
  return {
    title: `Descomposición jerárquica ICC y prueba de Chow (${dataset})`,
    geometryNote: `775 celdas anidadas en 24 departamentos GADM y 5 macrorregiones fisiográficas.`,
    steps: [
      `Modelo multinivel nulo: varianza entre departamentos σ₀² = ${fNum(mlm.tau0_null, 4)} y varianza residual interna σ² = ${fNum(mlm.sig2_null, 4)}.`,
      `ICC = ${fNum(mlm.tau0_null, 3)} / (${fNum(mlm.tau0_null, 3)} + ${fNum(mlm.sig2_null, 3)}) = ${fNum(mlm.tau0_null / (sumVar || 1), 4)} (${fNum(mlm.icc_null * 100, 1)} %).`,
      `Prueba de Chow entre regímenes: estadístico global = ${fNum(c15.chow.global_stat, 2)} (p = ${fNum(c15.chow.global_p, 4)}).`,
    ],
    interpretation: `El ICC mide la correlación esperada entre dos celdas ubicadas dentro del mismo departamento frente a celdas de departamentos distintos.`,
  };
}

export function buildCap16Examples(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
): WorkedExampleSpec | null {
  const gwr = het?.data?.responses?.[respKey]?.cap16_gwr_mgwr;
  if (!gwr || !gwr.comparison.length) return null;
  const mGwr = gwr.comparison[1];
  const mMgwr = gwr.comparison[2];
  const distRow = gwr.gwr_summary.find((r) => r.key === "dist_coast_std") ?? gwr.gwr_summary[1];
  return {
    title: `Calibración local GWR y escalas MGWR (${dataset})`,
    geometryNote: `Kernel Bisquare adaptativo · umbral t crítico ajustado = ${fNum(gwr.t_crit_95, 2)}.`,
    steps: [
      `Ancho de banda óptimo GWR = ${mGwr.bw} (ENP = ${fNum(mGwr.enp, 1)}, R² adj = ${fNum(mGwr.r2_adj, 3)}, AICc = ${fNum(mGwr.aicc, 1)}).`,
      `Rango de la pendiente local "${distRow?.label ?? ""}": desde ${fNum(distRow?.min ?? 0, 3)} hasta ${fNum(distRow?.max ?? 0, 3)} (significativa en ${fNum(distRow?.pct_sig ?? 0, 1)} % de W).`,
      `MGWR permite anchos propios [${mMgwr.bw}] con R² adj = ${fNum(mMgwr.r2_adj, 3)} y Moran residual = ${fNum(mMgwr.moran_resid_i, 4)}.`,
    ],
    interpretation: `Cuando el coeficiente cambia de signo o magnitud entre regiones, un único β global oculta relaciones físicas locales opuestas.`,
  };
}

export function buildCap17Examples(
  dataset: DatasetId,
  dep: ArealDependenceResponse | null,
  respKey: "log_cov" | "mean_max_pp"
): WorkedExampleSpec | null {
  const sar = dep?.data?.responses?.[respKey]?.cap17_sar;
  if (!sar) return null;
  const sarM = sar.models["SAR"];
  const sdmM = sar.models["SDM"];
  const topImp = sdmM.impacts[0] ?? sarM.impacts[0];
  return {
    title: `Multiplicador SAR y descomposición LeSage & Pace (${dataset})`,
    geometryNote: `Modelo SAR ρ = ${fNum(sarM.rho, 4)} · Mejor AIC del torneo = ${sar.best_aic_model}.`,
    steps: [
      `Con ρ = ${fNum(sarM.rho, 4)}, la continuidad de las máscaras convectivas amplifica un choque local según (I − ρW)⁻¹ (factor asintótico ≈ ${fNum(1 / Math.max(0.01, 1 - sarM.rho), 1)}×).`,
      `Para "${topImp?.label ?? ""}": impacto Directo = ${fNum(topImp?.direct ?? 0, 4)}, Indirecto (spillover) = ${fNum(topImp?.indirect ?? 0, 4)} → Total = ${fNum(topImp?.total ?? 0, 4)}.`,
      `Diferencia Directo − β (retroalimentación vecinal feedback) = ${fNum(topImp?.feedback ?? 0, 4)}.`,
    ],
    interpretation: `En SDM y SAR, las pendientes crudas β ya no representan el efecto marginal total porque las retroalimentaciones entre vecinos amplifican cada cambio.`,
  };
}

export function buildCap18Examples(
  dataset: DatasetId,
  dep: ArealDependenceResponse | null,
  respKey: "log_cov" | "mean_max_pp"
): WorkedExampleSpec | null {
  const car = dep?.data?.responses?.[respKey]?.cap18_car;
  if (!car || !dep) return null;
  const ms = dep.matrix_structure;
  return {
    title: `Matriz dispersa Q = D − W, mezcla Leroux y fracción BYM (${dataset})`,
    geometryNote: `Densidad de matriz: Q CAR = ${fNum(ms.car_pct_nonzero, 1)} % no ceros vs. Σ SAR = ${fNum(ms.sar_pct_nonzero, 1)} %.`,
    steps: [
      `CAR Propio estima ρ_CAR = ${fNum(car.rho_car, 3)}, mientras Leroux mezcla dependencia vecinal e IID con λ̂ = ${fNum(car.leroux_lambda, 3)}.`,
      `Descomposición BYM: Var(u_ICAR) = ${fNum(car.bym_var_structured, 4)} frente a Var(v_IID + ε) = ${fNum(car.bym_var_unstructured, 4)}.`,
      `Fracción espacial estructurada = ${fNum(car.bym_struct_share_pct, 1)} % (ganador AIC: ${car.best_aic_model}).`,
    ],
    interpretation: `Una fracción estructurada alta confirma que gran parte de la variabilidad no explicada por X sigue una estructura espacial latente suave.`,
  };
}

export function buildCap19Examples(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null
): WorkedExampleSpec | null {
  const s = surface?.data;
  if (!s) return null;
  const sum = s.summary;
  const best = s.deterministic.best_idw;
  const cv = s.kriging.cv_tournament.loocv;
  const nn = cv.find((r) => r.method === "NN");
  const del = cv.find((r) => r.method === "Delaunay");
  return {
    title: `Retención física A2.2 e interpolación determinística (${dataset})`,
    geometryNote: `${fInt(sum.n_pixels)} píxeles IMERG activos (${fNum(sum.coverage_pct, 1)} % de W; mediana = ${fNum(sum.median_active_years, 0)} años activos), ${fInt(sum.tied_steps)} empates sin dividir y ${fInt(sum.zero_steps)} pasos secos excluidos.`,
    steps: [
      `Climatología física sobre id_xmax: promedio = ${fNum(sum.mean_mmh, 2)} mm/h, mediana = ${fNum(sum.median_mmh, 2)} mm/h y pico máximo = ${fNum(sum.max_mmh, 2)} mm/h.`,
      `Métodos geométricos puros en LOOCV: Vecino más Cercano (Voronoi) RMSE = ${fNum(nn?.rmse ?? 0, 3)} mm/h; Triangulación Lineal Delaunay RMSE = ${fNum(del?.rmse ?? 0, 3)} mm/h.`,
      `Barrido IDW óptimo en p = ${fNum(best.p, 1)}, k = ${fInt(best.k)} vecinos: RMSE = ${fNum(best.rmse, 3)} mm/h (${nn ? fNum(((nn.rmse - best.rmse) / nn.rmse) * 100, 1) : "0,0"} % menor error frente a Voronoi).`,
    ],
    interpretation: `Conservar max_pp completo en sus píxeles físicos evita subestimar la intensidad convectiva por empates, mientras IDW p = ${fNum(best.p, 1)} equilibra suavizado y contraste local.`,
  };
}

export function buildCap20Examples(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null
): WorkedExampleSpec | null {
  const s = surface?.data;
  if (!s) return null;
  const sum = s.summary;
  const vario = s.variography;
  const bestFit = vario.models_raw[vario.best_raw_model];
  const linR2 = vario.drift_summaries.linear?.r2_trend ?? 0;
  const physR2 = vario.drift_summaries.phys?.r2_trend ?? 0;
  return {
    title: `Lectura del semivariograma experimental y deriva fisiográfica (${dataset})`,
    geometryNote: `Varianza muestral s² = ${fNum(vario.sample_variance, 2)} mm²/h² · razón de anisotropía = ${fNum(sum.anisotropy_ratio, 2)} (eje ${vario.anisotropy.major_direction}).`,
    steps: [
      `Modelo ganador en Z(s) bruto: ${bestFit?.label ?? vario.best_raw_model} con pepita C₀ = ${fNum(sum.nugget, 3)}, meseta C₀+C₁ = ${fNum(sum.sill, 3)} y rango a = ${fNum(sum.range_km, 1)} km.`,
      `Razón pepita/meseta C₀/(C₀+C₁) = ${fNum(sum.nugget_ratio * 100, 1)} % (${sum.nugget_ratio < 0.35 ? "dependencia espacial fuerte" : sum.nugget_ratio < 0.7 ? "continuidad moderada con variación local" : "alta varianza a microescala subgrilla"}).`,
      `Remoción de deriva sin MDE: tendencia lineal R² = ${fNum(linR2 * 100, 1)} % frente a fisiográfica [x, y, costa, marítimo] R² = ${fNum(physR2 * 100, 1)} %.`,
    ],
    interpretation: `Con rango efectivo de ${fNum(sum.range_km, 1)} km y meseta ${fNum(sum.sill, 2)} mm²/h², los píxeles separados más allá de ~${fNum(sum.range_km, 0)} km aportan poca correlación lineal directa.`,
  };
}

export function buildCap21Examples(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null,
  protocol: "loocv" | "kfold10" | "spatial_block5" = "loocv"
): WorkedExampleSpec | null {
  const s = surface?.data;
  if (!s) return null;
  const rows = s.kriging.cv_tournament[protocol];
  const okRow = rows.find((r) => r.method === "OK");
  const idwRow = rows.find((r) => r.method === "IDW");
  const bestRow = [...rows].sort((a, b) => a.rmse - b.rmse)[0];
  const methNames: Record<string, string> = {
    NN: "Vecino más Cercano",
    Delaunay: "Delaunay Lineal",
    IDW: "IDW Calibrado",
    SK: "Kriging Simple",
    OK: "Kriging Ordinario",
    UK_linear: "Kriging Universal Lineal",
    UK_quad: "Kriging Universal Cuadrático",
    UK_phys: "Kriging Universal Fisiográfico",
  };
  const protLbl = protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "5-Fold bloques";
  const okStd = s.kriging.grids.OK?.std;
  return {
    title: `Balance Kriging BLUE y validación cruzada ${protLbl} (${dataset})`,
    geometryNote: `${fInt(s.summary.n_pixels)} píxeles evaluados apagando observaciones reales de max_pp bajo protocolo ${protLbl}.`,
    steps: [
      `Línea base geométrica IDW: RMSE = ${fNum(idwRow?.rmse ?? 0, 3)} mm/h, R²_CV = ${fNum(idwRow?.r2_cv ?? 0, 3)}.`,
      `Kriging Ordinario (OK): RMSE = ${fNum(okRow?.rmse ?? 0, 3)} mm/h, R²_CV = ${fNum(okRow?.r2_cv ?? 0, 3)}, MSDR = ${fNum(okRow?.msdr ?? 0, 3)} e IC 95 % empírico = ${fNum(okRow?.ci95_coverage ?? 0, 1)} %.`,
      `Ganador ${protLbl}: ${methNames[bestRow?.method ?? "OK"] ?? bestRow?.method ?? "OK"} (RMSE = ${fNum(bestRow?.rmse ?? 0, 3)} mm/h, ρ Spearman = ${fNum(bestRow?.spearman_rho ?? 0, 3)}).`,
    ],
    interpretation: `Un MSDR cercano a 1,0 y cobertura empírica próxima al 95 % validan la exactitud media y el rango de incertidumbre local σ_K(s₀) (entre ${fNum(okStd?.min_val ?? 0, 2)} y ${fNum(okStd?.max_val ?? 0, 2)} mm/h sobre W).`,
  };
}

export function buildCap22Examples(
  dataset: DatasetId,
  gp: SurfaceGpResponse | null
): WorkedExampleSpec | null {
  const f = gp?.data?.foundations;
  const s = gp?.data?.summary;
  if (!f || !s) return null;
  const best = f.kernel_comparison.find((r) => r.spec === f.best_lml_kernel) ?? f.kernel_comparison[0];
  const lmlWin = [...f.lml_profile].sort((a, b) => b.lml - a.lml)[0];
  return {
    title: `Descomposición LML, Cholesky e inferencia ARD (${dataset})`,
    geometryNote: `${fInt(s.n_pixels)} píxeles id_xmax · varianza muestral s² = ${fNum(f.sample_variance, 2)} mm²/h² · media constante centrada = ${fNum(f.mean_mmh, 2)} mm/h.`,
    steps: [
      `Kernel ganador por LML (${best?.label ?? s.best_lml_kernel}): LML = ${fNum(best?.lml ?? 0, 2)} = Ajuste (${fNum(best?.data_fit ?? 0, 2)}) + Penalización Occam (${fNum(best?.complexity_penalty ?? 0, 2)}).`,
      `Balance señal/ruido optimizado: varianza señal σ_f² = ${fNum(best?.signal_var ?? 0, 2)} mm²/h², ruido σ_n² = ${fNum(best?.noise_var ?? 0, 2)} mm²/h² (SNR = ${fNum(best?.snr ?? 0, 2)}×).`,
      `En el perfil 15–350 km de Matérn ν=1,5, la LML alcanza su máximo en ℓ = ${fNum(lmlWin?.length_scale_km ?? 0, 1)} km con RMSE de validación = ${fNum(lmlWin?.rmse_test ?? 0, 3)} mm/h.`,
    ],
    interpretation: `La razón señal/ruido y la penalización −∑log L_ii regulan automáticamente la suavidad espacial de μ*(s₀), entregando LOOCV RMSE = ${fNum(best?.rmse ?? 0, 3)} mm/h y NLPD = ${fNum(best?.nlpd ?? 0, 3)}.`,
  };
}

export function buildCap23Examples(
  dataset: DatasetId,
  gp: SurfaceGpResponse | null,
  protocol: "loocv" | "kfold10" | "spatial_block5" = "loocv"
): WorkedExampleSpec | null {
  const e = gp?.data?.equivalence_and_extensions;
  if (!e || !gp?.data) return null;
  const eqOk = e.equivalence.fixed_param_checks[1];
  const rows = e.cv_tournament[protocol];
  const win = [...rows].sort((a, b) => a.rmse - b.rmse)[0];
  const gpcRow = e.gpc.cv_comparison[0];
  const ppm = e.lgcp.comparison[0];
  const lgcp = e.lgcp.comparison[1];
  return {
    title: `Equivalencia exacta GP–Kriging, torneo ${protocol.toUpperCase()} y Laplace LGCP (${dataset})`,
    geometryNote: `${gp.data.summary.n_pixels.toLocaleString("es-CO")} píxeles físicos (GPR/GPC) + ${e.lgcp.n_cells} celdas regulares de 20×20 km (LGCP).`,
    steps: [
      `Identidad exacta GP (media desconocida) vs. OK Gaussiano a parámetros fijados: max|Δpred| = ${eqOk?.max_abs_diff_pred.toExponential(2) ?? "—"} mm/h (r = ${fNum(eqOk?.pearson_r ?? 1, 6)}).`,
      `Ganador del torneo unificado (11 métodos): ${win?.method ?? "—"} (RMSE = ${fNum(win?.rmse ?? 0, 3)} mm/h, NLPD = ${fNum(win?.nlpd ?? 0, 3)}).`,
      `Extensiones Laplace: GPC clasifica P_max ≥ P75 (${fNum(e.gpc.p75_threshold_mmh, 1)} mm/h) con AUC = ${fNum(gpcRow?.auc_roc ?? 0, 3)}; LGCP reduce dispersión φ̂ de ${fNum(ppm?.pearson_dispersion ?? 0, 2)} a ${fNum(lgcp?.pearson_dispersion ?? 0, 2)} y Moran residual de ${fNum(ppm?.moran_i_resid ?? 0, 3)} a ${fNum(lgcp?.moran_i_resid ?? 0, 3)}.`,
    ],
    interpretation: `Kriging y GP coinciden al épsilon numérico cuando comparten covarianza; al optimizar por LML y sumar campo latente Laplace, el marco GP unifica interpolación, clasificación extrema y procesos de Cox.`,
  };
}
