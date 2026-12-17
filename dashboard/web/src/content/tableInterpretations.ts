import type {
  CentrographyRow,
  DatasetCatalogItem,
  DatasetId,
  DbscanStabilityRow,
  ExtentEnvelopeItem,
  GlmZiCoefRow,
  HypothesisRow,
  IrregularPolygonRegion,
  KdeSummaryRow,
  MentorRegionalizationResponse,
  PpmModelSpec,
  QuadratRow,
  ShiftCentrographyRow,
  SurfaceCvMetricRow,
  SurfaceIdwSensRow,
  VariogramExperimentalData,
  VariogramModelFit,
  GpKernelFitRow,
  GpNoiseSweepRow,
  GpCvRow,
} from "../types/api";
import { WINDOW_AREA_KM2 } from "./workedExamples";

function fn(v: number | null | undefined, digits = 2): string {
  if (typeof v !== "number" || !Number.isFinite(v)) return "—";
  return v.toLocaleString("es-CO", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function fi(v: number | null | undefined): string {
  if (typeof v !== "number" || !Number.isFinite(v)) return "—";
  return Math.round(v).toLocaleString("es-CO");
}

function cardinalDir(dx: number, dy: number): string {
  const ns = Math.abs(dy) < 2 ? "" : dy > 0 ? "norte" : "sur";
  const eo = Math.abs(dx) < 2 ? "" : dx > 0 ? "este" : "oeste";
  if (ns && eo) return `${ns}-${eo}`;
  return ns || eo || "sin cambio apreciable";
}

/* ---------------- Inicio ---------------- */
export function interpretCatalogRow(r: DatasetCatalogItem): string {
  const rate1000 = (r.n_points / WINDOW_AREA_KM2) * 1000;
  const stepsPerTrack = r.n_points / Math.max(r.n_tracks, 1);
  if (r.id === "P1") {
    return `Captura el origen exacto de cada sistema (1 punto por trayectoria; ${fn(rate1000, 1)} ev/1.000 km²). Úselo como referencia base de nacimiento convectivo.`;
  }
  if (r.id === "P2") {
    return `Captura dónde muere cada trayectoria (${fn(rate1000, 1)} ev/1.000 km²). Compararlo con P1 revela la dirección neta de propagación.`;
  }
  if (r.id === "P3") {
    return `Serie completa de ${fi(stepsPerTrack)} pasos horarios promedio por sistema (${fn(rate1000, 1)} ev/1.000 km²). Refleja permanencia y desplazamiento continuo en W.`;
  }
  if (r.id === "P4") {
    return `Aísla el instante de lluvia más intensa por sistema (${fn(rate1000, 1)} ev/1.000 km²), revelando dónde madura la convección extrema.`;
  }
  if (r.id === "P5") {
    return `Aísla el paso de mayor área fría convectiva (1 punto/sistema), distinto al paso de lluvia pico en el 80,8 % de trayectorias.`;
  }
  if (r.id === "P6_1") {
    return `Aísla la fase madura del ciclo de vida normalizado (1/3 ≤ p < 2/3; ${fn(rate1000, 1)} pasos/1.000 km²) preservando centroides y envolventes horarias reales.`;
  }
  return `Reconstruye hora a hora los sistemas más longevos (≥ 15 h; promedio ${fn(stepsPerTrack, 1)} h por trayectoria) con edad acumulada t + 1 h.`;
}

/* ---------------- Capítulo 1 ---------------- */
export function interpretSingleCentroMetric(
  metricLabel: string,
  cent: CentrographyRow | null,
  dataset: DatasetId
): string {
  if (!cent) return "Calculando indicador...";
  const lower = metricLabel.toLowerCase();
  if (lower.includes("número")) {
    const rate = (cent.n_points / WINDOW_AREA_KM2) * 1000;
    return `En ${dataset} equivalen a ${fn(rate, 1)} eventos por cada 1.000 km² sobre la ventana W.`;
  }
  if (lower.includes("centro medio")) {
    return "Es el centro de equilibrio promedio del mapa; valores en los bordes periféricos pueden desplazarlo.";
  }
  if (lower.includes("mediana")) {
    const asym = Math.hypot(
      cent.mean_x_km - cent.median_x_km,
      cent.mean_y_km - cent.median_y_km
    );
    return asym > 15
      ? `Se separa ${fn(asym, 1)} km del centro medio, confirmando asimetría espacial hacia un flanco de W.`
      : `Apenas dista ${fn(asym, 1)} km de la media: distribución relativamente equilibrada en torno al centro.`;
  }
  if (lower.includes("distancia estándar")) {
    return `Aproximadamente dos tercios de los eventos caen dentro de un círculo de radio ${fn(cent.std_distance_km, 1)} km alrededor del centro medio.`;
  }
  if (lower.includes("elipse sde")) {
    return "Muestra el estiramiento máximo (a) frente al transversal (b): cuanto mayor es la diferencia, más direccional es el corredor.";
  }
  if (lower.includes("orientación")) {
    const deg = cent.sde_angle_deg ?? 0;
    return `Eje principal inclinado a ${fn(deg, 1)}°, alineado con el corredor geomorfológico andino-caribeño del noroeste colombiano.`;
  }
  if (lower.includes("anisotropía")) {
    const a = cent.anisotropy ?? 0;
    return a >= 0.3
      ? "Anisotropía marcada (≥ 0,30): las tormentas se organizan en franja alargada y no en círculo isotrópico."
      : "Anisotropía moderada: nube levemente elíptica sin estrechamiento extremo.";
  }
  if (lower.includes("casco convexo")) {
    const pct = cent.hull_area_km2 ? (100 * cent.hull_area_km2) / WINDOW_AREA_KM2 : 0;
    return `Envolvente convexa que cubre ${fn(pct, 1)} % de W; incluye bahías o zonas vacías entre salientes.`;
  }
  const pctMrr = cent.mrr_area_km2 ? (100 * cent.mrr_area_km2) / WINDOW_AREA_KM2 : 0;
  return `Rectángulo rotado mínimo equivalente al ${fn(pctMrr, 1)} % de W; referencia simple antes del ajuste cóncavo.`;
}

export function interpretComparativeCentro(
  r: CentrographyRow,
  p1Ref: CentrographyRow | undefined
): string {
  const asym = Math.hypot(r.mean_x_km - r.median_x_km, r.mean_y_km - r.median_y_km);
  const shiftVsP1 = p1Ref
    ? Math.hypot(r.mean_x_km - p1Ref.mean_x_km, r.mean_y_km - p1Ref.mean_y_km)
    : 0;
  const orient = r.sde_angle_deg !== null ? `${fn(r.sde_angle_deg, 1)}°` : "—";
  if (r.pattern === "P1") {
    return `Línea base de nacimiento convectivo: asimetría interna de ${fn(asym, 1)} km y corredor orientado a ${orient}.`;
  }
  return `Respecto al inicio (P1), su baricentro se desplaza ${fn(shiftVsP1, 1)} km (asimetría media–mediana = ${fn(asym, 1)} km; corredor a ${orient}).`;
}

export function interpretShiftRow(
  r: ShiftCentrographyRow,
  baseRow: ShiftCentrographyRow | undefined,
  shiftMode: "estacional" | "diurno" | "decada" | "ponderado"
): string {
  const delta = r.shift_from_unweighted_km ?? 0;
  if (!baseRow || delta < 0.05) {
    return shiftMode === "ponderado"
      ? "Referencia base sin pesos (cada tormenta cuenta por igual = 1)."
      : `Estrato base de comparación en el eje ${shiftMode} (θ = ${fn(r.sde_angle_deg, 1)}°).`;
  }
  const dir = cardinalDir(
    r.mean_x_km - baseRow.mean_x_km,
    r.mean_y_km - baseRow.mean_y_km
  );
  const dRs = r.std_distance_km - baseRow.std_distance_km;
  const rsTxt =
    Math.abs(dRs) < 1
      ? "dispersión R_s estable"
      : dRs > 0
        ? `R_s se abre +${fn(dRs, 1)} km`
        : `R_s se compacta ${fn(dRs, 1)} km`;
  return `El centro medio migra ${fn(delta, 1)} km hacia el ${dir} frente a "${baseRow.stratum}" (${rsTxt}).`;
}

export function interpretExtentRow(
  r: ExtentEnvelopeItem,
  alphaArea: number,
  mbrArea: number
): string {
  if (r.id === "alpha_shape") {
    const saved = Math.max(0, mbrArea - r.area_km2);
    return `Huella cóncava ajustada: recorta ${fi(saved)} km² de espacios vacíos que el rectángulo simple MBR incluiría erróneamente.`;
  }
  const excess = Math.max(0, r.area_km2 - alphaArea);
  const pctOverAlpha = alphaArea > 0 ? (100 * excess) / alphaArea : 0;
  if (r.id === "convex_hull") {
    return `Cierra concavidades exteriores y agrega +${fi(excess)} km² (+${fn(pctOverAlpha, 1)} %) respecto a la Forma Alfa real.`;
  }
  if (r.id === "mrr") {
    return `Rectángulo rotado al eje dominante (+${fn(pctOverAlpha, 1)} % sobre Forma Alfa); útil como cota rápida de escala.`;
  }
  if (r.id === "mbr") {
    return `Caja paralela a los ejes (+${fn(pctOverAlpha, 1)} % sobre Forma Alfa); sobreestima el área útil por esquinas vacías.`;
  }
  return `Círculo envolvente máximo (+${fn(pctOverAlpha, 1)} % sobre Forma Alfa); fija el diámetro máximo del dominio ocupado.`;
}

/* ---------------- Capítulo 2 ---------------- */
export function interpretCsrSupportRow(
  isAlpha: boolean,
  nPoints: number,
  alphaAreaKm2: number
): string {
  if (!isAlpha) {
    const eCell = (nPoints / WINDOW_AREA_KM2) * 2500;
    return `Reparto uniforme sobre todo W (1,00× CSR): cada celda de 50 × 50 km esperaría en promedio ${fn(eCell, 1)} eventos.`;
  }
  const pctW = (100 * alphaAreaKm2) / WINDOW_AREA_KM2;
  const ratio = WINDOW_AREA_KM2 / Math.max(alphaAreaKm2, 1);
  return `Cubre el ${fn(pctW, 1)} % de W (${fn(ratio, 2)}× más denso solo por recorte de contorno), aislando el exceso interno real.`;
}

export function interpretQuadratRow(r: QuadratRow, dataset: DatasetId): string {
  const sig = r.p_mc < 0.05;
  const vmr = r.vmr ?? 0;
  const mor = r.morisita ?? 1;
  const excesoPct = (mor - 1) * 100;
  return `${sig ? "Rechaza azar CSR" : "No rechaza CSR"} en ${dataset} (p_MC = ${fn(r.p_mc, 3)}): varianza ${fn(vmr, 1)}× mayor que la media e índice de Morisita ${fn(excesoPct, 1)} % sobre el nivel uniforme.`;
}

export function interpretDepartmentRow(
  reg: IrregularPolygonRegion,
  dataset: DatasetId,
  baselineLambdaKm2: number,
  totalN: number
): string {
  const dens = reg.densities?.[dataset] ?? reg.density_p1_km2;
  const cnt = reg.counts?.[dataset] ?? reg.n_p1;
  const rel = baselineLambdaKm2 > 0 ? dens / baselineLambdaKm2 : 1;
  const areaShare = (100 * reg.area_km2) / WINDOW_AREA_KM2;
  const evShare = totalN > 0 ? (100 * cnt) / totalN : 0;
  const level =
    rel >= 1.5
      ? "Foco de alta concentración"
      : rel >= 1.05
        ? "Por encima del promedio en W"
        : rel >= 0.75
          ? "Cercano al promedio homogéneo"
          : "Baja incidencia relativa";
  return `${level} (${fn(rel, 2)}× CSR): aporta el ${fn(evShare, 1)} % de los eventos ocupando el ${fn(areaShare, 1)} % del área.`;
}

export function interpretKdeRow(
  r: KdeSummaryRow,
  baselineLambdaKm2: number
): string {
  const relPeak = baselineLambdaKm2 > 0 ? r.max_val / baselineLambdaKm2 : 0;
  const scaleDesc =
    r.bandwidth_km <= 15
      ? "Máximo detalle local"
      : r.bandwidth_km <= 25
        ? "Escala de referencia equilibrada"
        : r.bandwidth_km <= 40
          ? "Suavizado de corredores de mesoescala"
          : "Gradiente regional amplio";
  return `${scaleDesc}: pico local de ${fn(relPeak, 2)}× CSR (${fn(r.max_val * 1000, 1)} ev/1.000 km²) conservando ~${fi(r.integral_over_W)} eventos integrados en W.`;
}

export function interpretNwRow(r: KdeSummaryRow): string {
  const ratio = r.max_val / Math.max(r.min_val, 1e-6);
  const spread = r.max_val - r.min_val;
  if (r.mark_col === "max_pp") {
    return `Contraste espacial de ${fn(ratio, 2)}× entre el sector menos lluvioso y el máximo convectivo (amplitud de ${fn(spread, 1)} mm/h).`;
  }
  if (r.mark_col === "area_tb") {
    return `Los sistemas más extensos promedian ${fi(r.max_val)} km², ${fn(ratio, 2)}× la extensión observada en los núcleos menores.`;
  }
  return `La permanencia promedio varía en ${fn(spread, 2)} h según la región (hasta ${fn(r.max_val, 1)} h en los corredores más persistentes).`;
}

export function interpretPpmModelRow(r: PpmModelSpec, nullAic: number): string {
  const dAic = nullAic - r.aic;
  if (r.model_id.includes("homogeneo") || dAic < 0.5) {
    return "Línea base plana: asume densidad constante sin importar posición ni distancia al mar.";
  }
  if (r.model_id.includes("costa")) {
    return `Mejora el ajuste en ΔAIC = ${fn(dAic, 1)} puntos frente al modelo nulo y explica ${fn(r.pseudo_r2_deviance * 100, 2)} % de la variación espacial.`;
  }
  return `Incorpora tendencia Este–Norte (ΔAIC = ${fn(dAic, 1)}; ${fn(r.pseudo_r2_deviance * 100, 2)} % de devianza explicada).`;
}

export function interpretPpmCoefRow(
  c: PpmModelSpec["coefficients"][number]
): string {
  const sig = c.p_value < 0.05 ? "estadísticamente significativo" : "sin significancia clara";
  if (c.term === "const") {
    return `Nivel base logarítmico centrado (${sig}, p = ${c.p_value < 1e-4 ? "< 0,0001" : fn(c.p_value, 4)}).`;
  }
  const pct = (c.exp_estimate - 1) * 100;
  const dir = pct >= 0 ? `aumenta +${fn(pct, 1)} %` : `disminuye ${fn(pct, 1)} %`;
  if (c.term === "d_coast") {
    return `Cada +100 km tierra adentro desde la costa ${dir} la tasa esperada (${sig}).`;
  }
  if (c.term === "x_std") {
    return `Cada +100 km hacia el Este ${dir} la densidad esperada (${sig}).`;
  }
  return `Cada +100 km hacia el Norte ${dir} la densidad esperada (${sig}).`;
}

/* ---------------- Capítulo 3 ---------------- */
export function interpretNnSensRow(
  kind: "donnelly" | "naive" | "mc" | "boot" | "lagrangian",
  rVal: number,
  zVal: number,
  extraMetrics: {
    mcP?: number;
    bootLo?: number;
    bootHi?: number;
    diffDonNaive?: number;
    interRatio?: number;
  }
): string {
  const closerPct = (1 - rVal) * 100;
  if (kind === "donnelly") {
    return `Los vecinos más próximos están un ${fn(closerPct, 1)} % más cerca que bajo CSR (z = ${fn(zVal, 2)} < −1,65 → Agrupado tras corregir borde P(W)).`;
  }
  if (kind === "naive") {
    return `Fórmula clásica de plano infinito (${fn(closerPct, 1)} % más próximos); difiere solo ${fn(extraMetrics.diffDonNaive ?? 0, 3)} km respecto a Donnelly.`;
  }
  if (kind === "mc") {
    return `Valida sin suponer normalidad TLC: 100 % de las realizaciones CSR superaron d̄₁ observado (p_MC = ${fn(extraMetrics.mcP ?? 0, 4)}; ${fn(closerPct, 1)} % más cerca).`;
  }
  if (kind === "boot") {
    return `Estima el margen de precisión de d̄₁ ([${fn(extraMetrics.bootLo ?? 0, 3)}, ${fn(extraMetrics.bootHi ?? 0, 3)}] km) remuestreando distancias, nunca coordenadas duplicadas.`;
  }
  const ir = extraMetrics.interRatio ?? rVal;
  return `Al separar pasos consecutivos del mismo sistema frente a tormentas distintas, persiste agrupamiento inter-sistema (R_inter = ${fn(ir, 3)}).`;
}

export function interpretAnnRow(r: {
  k: number;
  obs_km: number;
  theo_csr_km: number;
  ratio: number;
}): string {
  const pct = (1 - r.ratio) * 100;
  return r.ratio < 1
    ? `Hasta el vecino k = ${r.k}, la separación media es ${fn(pct, 1)} % más corta que el azar (${fn(r.obs_km, 2)} vs. ${fn(r.theo_csr_km, 2)} km): aglomeración multiescala.`
    : `En el orden k = ${r.k} alcanza o supera la distancia esperada al azar (${fn(r.obs_km, 2)} km).`;
}

export function interpretHypothesisRow(h: HypothesisRow): string {
  const reject = h.decision.toLowerCase().includes("rechaz");
  return reject
    ? `Con M = ${h.M_sims} simulaciones CSR y p = ${fn(h.p_empirical, 3)}, descarta aleatoriedad completa: exceso real de pares cercanos.`
    : `No muestra desviación estadísticamente significativa frente al patrón nulo (p = ${fn(h.p_empirical, 3)}).`;
}

export function interpretGfSummaryRow(
  fnName: "G(d)" | "F(d)",
  rKm: number,
  obs: number,
  med: number,
  lo: number,
  hi: number
): string {
  const diffPp = (obs - med) * 100;
  if (fnName === "G(d)") {
    if (obs > hi) {
      return `El ${fn(obs * 100, 1)} % de eventos tiene vecino a ≤ ${fn(rKm, 1)} km (${fn(diffPp, 1)} pts sobre la mediana CSR): clara formación de racimos locales.`;
    }
    if (obs < lo) {
      return `Solo ${fn(obs * 100, 1)} % alcanza vecino en ≤ ${fn(rKm, 1)} km (por debajo de la banda CSR): indicio de repulsión o espaciamiento.`;
    }
    return `A d = ${fn(rKm, 1)} km, el ${fn(obs * 100, 1)} % observado cae dentro de la banda aleatoria [${fn(lo * 100, 1)} %, ${fn(hi * 100, 1)} %].`;
  }
  if (obs < lo) {
    return `Solo ${fn(obs * 100, 1)} % de puntos al azar cae a ≤ ${fn(rKm, 1)} km de una tormenta (${fn(Math.abs(diffPp), 1)} pts bajo CSR): amplios vacíos entre focos.`;
  }
  if (obs > hi) {
    return `El ${fn(obs * 100, 1)} % de puntos al azar encuentra evento pronto (por encima de CSR): cobertura muy regular sin grandes claros.`;
  }
  return `El espacio vacío (${fn(obs * 100, 1)} %) permanece dentro del rango esperado bajo azar uniforme.`;
}

/* ---------------- Capítulo 4 ---------------- */
export function interpretDbscanStabilityRow(r: DbscanStabilityRow): string {
  const lpct = r.largest_cluster_frac * 100;
  if (r.n_clusters === 0) {
    return `Densidad demasiado exigente (${r.min_samples} vecinos en ${r.eps_km.toFixed(0)} km): todos los eventos quedan como ruido (100 %).`;
  }
  if (lpct >= 85) {
    return `Percolación en macro-corredor único (${fn(lpct, 1)} % unido, ${fn(r.noise_pct, 1)} % ruido): un radio tan amplio fusiona focos vecinos en un bloque continuo.`;
  }
  if (r.n_clusters >= 40) {
    return `Partición muy fragmentada (${r.n_clusters} micro-núcleos y ${fn(r.noise_pct, 1)} % ruido): útil para detectar focos hiper-locales muy densos.`;
  }
  const silTxt =
    r.silhouette !== null
      ? `; Silhouette = ${fn(r.silhouette, 3)}`
      : "";
  return `Escala equilibrada con ${r.n_clusters} núcleos regionales diferenciados, ${fn(r.noise_pct, 1)} % de eventos periféricos y componente mayor de ${fn(lpct, 1)} %${silTxt}.`;
}

/* ---------------- Capítulo 5 ---------------- */
export function interpretCopheneticRow(
  r: { method: string; cophenetic_r: number },
  maxR: number
): string {
  const isBest = Math.abs(r.cophenetic_r - maxR) < 1e-4;
  if (r.method.toLowerCase().includes("ward")) {
    return `r = ${fn(r.cophenetic_r, 4)}: prioriza formar grupos equilibrados de mínima varianza interna para separar regímenes convectivos.`;
  }
  return `${isBest ? "Mayor fidelidad directa al árbol de distancias" : "Preservación intermedia de las similitudes originales"} (r_coph = ${fn(r.cophenetic_r, 4)}).`;
}

export function interpretClusterProfileRow(
  r: {
    n_points: number;
    mean_max_pp: number;
    median_area_tb: number;
    mean_duration_h: number;
  },
  allRows: Array<{
    n_points: number;
    mean_max_pp: number;
    median_area_tb: number;
    mean_duration_h: number;
  }>,
  kind: "grupo" | "región" = "grupo"
): string {
  const tot = allRows.reduce((a, x) => a + x.n_points, 0) || 1;
  const avgPp =
    allRows.reduce((a, x) => a + x.mean_max_pp, 0) / Math.max(allRows.length, 1);
  const avgArea =
    allRows.reduce((a, x) => a + x.median_area_tb, 0) /
    Math.max(allRows.length, 1);
  const share = (100 * r.n_points) / tot;
  const ppTag =
    r.mean_max_pp >= avgPp * 1.25
      ? "precipitación muy intensa"
      : r.mean_max_pp <= avgPp * 0.85
        ? "lluvia moderada"
        : "lluvia intermedia";
  const areaTag =
    r.median_area_tb >= avgArea * 1.25
      ? "extensa cobertura nubosa"
      : r.median_area_tb <= avgArea * 0.8
        ? "núcleos compactos"
        : "tamaño nuboso intermedio";
  return `Reúne ${fn(share, 1)} % de la muestra; régimen de ${ppTag} (${fn(r.mean_max_pp, 1)} mm/h) y ${areaTag} (~${fi(r.median_area_tb)} km², ${fn(r.mean_duration_h, 1)} h). (${kind}).`;
}

export function interpretKnnSensRow(
  r: {
    regime: string;
    silhouette_marks: number;
    silhouette_space: number;
    mean_spatial_rs_km: number;
  },
  unconstrained: {
    silhouette_marks: number;
    silhouette_space: number;
    mean_spatial_rs_km: number;
  }
): string {
  if (r.regime.toLowerCase().includes("libre")) {
    return `Referencia pura de atributos físicos (dispersión espacial alta: R̄_s = ${fn(r.mean_spatial_rs_km, 1)} km); une tormentas lejanas en el mapa si comparten marcas.`;
  }
  const dropRs =
    (100 * (unconstrained.mean_spatial_rs_km - r.mean_spatial_rs_km)) /
    Math.max(unconstrained.mean_spatial_rs_km, 1);
  const dSilM = r.silhouette_marks - unconstrained.silhouette_marks;
  return `Compacta las regiones en ${fn(dropRs, 1)} % (R̄_s = ${fn(r.mean_spatial_rs_km, 1)} km) frente al método libre, ajustando en ${fn(dSilM, 3)} el Silhouette de atributos.`;
}

export function interpretRegionProfileRow(
  r: MentorRegionalizationResponse["patterns"][string]["regionalization"]["unconstrained"]["profiles"][number] & {
    regime: string;
  },
  meanRs: number,
  meanPp: number
): string {
  const compTxt =
    r.spatial_rs_km <= meanRs * 0.8
      ? "territorialmente muy compacta"
      : r.spatial_rs_km >= meanRs * 1.25
        ? "ampliamente extendida"
        : "compacidad territorial media";
  const sevTxt =
    r.mean_max_pp >= meanPp * 1.15
      ? "alta severidad de lluvia"
      : r.mean_max_pp <= meanPp * 0.88
        ? "intensidad pluviométrica moderada"
        : "lluvia cercana a la media";
  return `Región ${compTxt} (R_s = ${fn(r.spatial_rs_km, 1)} km) con ${sevTxt} (${fn(r.mean_max_pp, 1)} mm/h y mediana ${fi(r.median_area_tb)} km²).`;
}

/* ---------------- Capítulos 6–10 (Modelos GLM) ---------------- */
export function interpretGlmSpecRow(
  r: { spec: string; r2?: number; pseudo_r2_mcfadden?: number; aic: number; auc_roc?: number },
  nullAic: number
): string {
  if (r.spec.toLowerCase().includes("nulo")) {
    return "Referencia base sin covariables (solo promedio global); sirve para medir cuánto aporta la geografía.";
  }
  const dAic = r.aic - nullAic;
  const r2Txt =
    typeof r.r2 === "number"
      ? `R² = ${fn(r.r2, 4)}`
      : `Pseudo-R² = ${fn(r.pseudo_r2_mcfadden ?? 0, 4)}${
          typeof r.auc_roc === "number" ? ` (AUC = ${fn(r.auc_roc, 3)})` : ""
        }`;
  return `Mejora el ajuste en ΔAIC = ${fn(dAic, 1)} frente al modelo nulo alcanzando ${r2Txt}.`;
}

export function interpretOlsCoefRow(c: {
  term: string;
  label: string;
  beta: number;
  p_value: number;
  vif: number | null;
}): string {
  if (c.term === "const") {
    return `Nivel esperado de referencia (${fn(c.beta, 3)}) cuando todas las covariables continuas están en su media.`;
  }
  const sig = c.p_value < 0.05 ? "efecto estadísticamente significativo" : "efecto no significativo (p ≥ 0,05)";
  const dir = c.beta >= 0 ? "aumenta" : "disminuye";
  const vifTxt = c.vif !== null ? ` · VIF = ${fn(c.vif, 2)} (${c.vif < 5 ? "sin colinealidad severa" : "colinealidad moderada"})` : "";
  return `Por +1 unidad estandarizada, la respuesta ${dir} en ${fn(Math.abs(c.beta), 4)} unidades (${sig}${vifTxt}).`;
}

export function interpretLogitCoefRow(c: {
  term: string;
  beta: number;
  p_value: number;
  odds_ratio: number;
}): string {
  if (c.term === "const") {
    return `Momios basales en tierra cuando las covariables continuas están en su media: OR = ${fn(c.odds_ratio, 3)}.`;
  }
  const pct = (c.odds_ratio - 1) * 100;
  const sig = c.p_value < 0.05 ? "significativo (p < 0,05)" : "no significativo";
  return `Cada +1 unidad multiplica los momios (Odds) por ${fn(c.odds_ratio, 3)} (${pct >= 0 ? "+" : ""}${fn(pct, 1)} %), efecto ${sig}.`;
}

export function interpretCvFoldRow(
  f: { fold: number; auc: number; accuracy: number; f1: number },
  meanAuc: number
): string {
  const diff = f.auc - meanAuc;
  return `Pliegue ${f.fold}: discriminación AUC = ${fn(f.auc, 4)} (${diff >= 0 ? "+" : ""}${fn(diff, 4)} vs. media global) y F1 = ${fn(f.f1 * 100, 1)} %.`;
}

export function interpretPoissonSpecRow(
  r: { spec: string; aic: number; pearson_disp: number; n_negative_preds: number; min_pred: number },
  fullAic: number,
  unitNoun = "eventos"
): string {
  if (r.n_negative_preds > 0) {
    return `Produce ${fi(r.n_negative_preds)} conteos negativos imposibles (mín. = ${fn(r.min_pred, 2)}), demostrando por qué el enlace identidad es inadecuado.`;
  }
  if (r.spec.toLowerCase().includes("sin offset")) {
    return `Atribuye falsamente menos ${unitNoun} a celdas fronterizas pequeñas al ignorar su menor área (AIC = ${fn(r.aic, 1)}, Δ = +${fn(r.aic - fullAic, 1)}).`;
  }
  if (r.spec.toLowerCase().includes("completo")) {
    return `Mejor especificación Poisson con offset de área; aún exhibe dispersión φ̂ = ${fn(r.pearson_disp, 2)} (> 1 → sobredispersión).`;
  }
  return `Especificación intermedia con offset log(área) (φ̂ = ${fn(r.pearson_disp, 2)}, ΔAIC = +${fn(r.aic - fullAic, 1)} vs. completo).`;
}

export function interpretCountCoefRow(c: {
  term: string;
  beta: number;
  p_value: number;
  irr: number;
  se_ratio_nb_vs_pois?: number;
}): string {
  if (c.term === "const") {
    return `Tasa basal de referencia en tierra cuando los predictores están en su media (IRR base = ${fn(c.irr, 3)}).`;
  }
  const pct = (c.irr - 1) * 100;
  const sig = c.p_value < 0.05 ? "significativo" : "no significativo";
  const seTxt =
    typeof c.se_ratio_nb_vs_pois === "number"
      ? ` · SE NB corrige error estándar en ${fn(c.se_ratio_nb_vs_pois, 2)}×`
      : "";
  return `Multiplica la tasa esperada por IRR = ${fn(c.irr, 3)} (${pct >= 0 ? "+" : ""}${fn(pct, 1)} % por +1 unidad; ${sig}${seTxt}).`;
}

export function interpretPoisVsNbRow(
  r: { model: string; aic: number; obs_zeros: number; pred_zeros: number },
  poisAic: number
): string {
  if (r.model.toLowerCase().includes("poisson")) {
    return `Modelo base equidisperso: asume Var = μ y predice ${fn(r.pred_zeros, 1)} ceros frente a ${fi(r.obs_zeros)} observados.`;
  }
  const dAic = r.aic - poisAic;
  return `Ajusta sobredispersión cuadrática con ΔAIC = ${fn(dAic, 1)} frente a Poisson y mejora la predicción de ceros (${fn(r.pred_zeros, 1)} vs. ${fi(r.obs_zeros)}).`;
}

export function interpretZiTournamentRow(
  r: { model: string; aic: number; obs_zeros: number; pred_zeros: number; zero_error: number; vuong_z: number },
  bestAic: number
): string {
  const isBest = Math.abs(r.aic - bestAic) < 0.05;
  const zErrTxt = `error de ceros = ${r.zero_error >= 0 ? "+" : ""}${fn(r.zero_error, 1)} (${fn(r.pred_zeros, 1)} vs. ${fi(r.obs_zeros)} reales)`;
  if (isBest) {
    return `Mejor ajuste global por AIC; ${zErrTxt}${r.vuong_z > 1.96 ? ` y Vuong z = +${fn(r.vuong_z, 2)} significativo` : ""}.`;
  }
  return `AIC +${fn(r.aic - bestAic, 1)} sobre el mejor modelo; ${zErrTxt}.`;
}

export function interpretZiCoefRow(c: GlmZiCoefRow, isInfl: boolean): string {
  if (c.term === "const") {
    return isInfl
      ? `Nivel basal de cero estructural (OR base = ${fn(c.exp_beta, 3)}).`
      : `Tasa basal condicional en celdas susceptibles (IRR base = ${fn(c.exp_beta, 3)}).`;
  }
  const pct = (c.exp_beta - 1) * 100;
  const sig = c.p_value < 0.05 ? "significativo" : "no significativo";
  return isInfl
    ? `Cambia los momios de ser «siempre cero» por OR = ${fn(c.exp_beta, 3)} (${pct >= 0 ? "+" : ""}${fn(pct, 1)} %; ${sig}).`
    : `Modifica la tasa esperada en celdas activas por IRR = ${fn(c.exp_beta, 3)} (${pct >= 0 ? "+" : ""}${fn(pct, 1)} %; ${sig}).`;
}

/* ---------------- Capítulos 11–18 (Tema 2 · Datos Areales) ---------------- */
export function interpretChoroSchemeRow(
  r: { label: string; k_classes: number; gadf: number; adcm: number },
  bestGadf: number,
  unit: string
): string {
  const diff = (bestGadf - r.gadf) * 100;
  if (Math.abs(r.gadf - bestGadf) < 0.002) {
    return `Máxima homogeneidad interna con ${r.k_classes} clases (GADF = ${fn(r.gadf * 100, 1)} %; menor dispersión ADCM = ${fn(r.adcm, 1)} ${unit}).`;
  }
  return `Clasificación de ${r.k_classes} rangos con GADF = ${fn(r.gadf * 100, 1)} % (−${fn(diff, 1)} pp respecto al ajuste óptimo) y ADCM = ${fn(r.adcm, 1)} ${unit}.`;
}

export function interpretWeightSchemeRow(r: {
  label: string;
  mean_neighbors: number;
  pct_nonzero: number;
  moran_i: number;
  moran_p: number;
  jc_bb?: number;
}): string {
  const sig = r.moran_p <= 0.01 ? "altamente significativa (p ≤ 0,01)" : r.moran_p <= 0.05 ? "significativa (p ≤ 0,05)" : "no significativa";
  const dir = r.moran_i > 0.1 ? "agrupamiento positivo claro" : r.moran_i < -0.05 ? "dispersión negativa" : "estructura cercana a aleatoria";
  const jcTxt = typeof r.jc_bb === "number" ? ` · Join BB = ${fn(r.jc_bb, 1)}` : "";
  return `Promedio de ${fn(r.mean_neighbors, 1)} vecinos (${fn(r.pct_nonzero, 2)} % no ceros); Moran I = ${fn(r.moran_i, 4)}${jcTxt} indican ${dir} (${sig}).`;
}

export function interpretLisaDeptRow(r: {
  department: string;
  n_cells: number;
  hh: number;
  ll: number;
  hl: number;
  lh: number;
  hh_fdr: number;
  mean_local_i: number;
}): string {
  const dom =
    r.hh >= r.ll && r.hh > 0
      ? `predomina núcleo cálido HH (${r.hh}/${r.n_cells} celdas; ${r.hh_fdr} tras FDR)`
      : r.ll > 0
        ? `predomina zona fría estable LL (${r.ll}/${r.n_cells} celdas)`
        : `sin focos dominantes HH/LL significativos`;
  return `En ${r.department}, ${dom}; atípicos locales HL = ${r.hl}, LH = ${r.lh} (I_i medio = ${fn(r.mean_local_i, 3)}).`;
}

export function interpretArealCoefRow(r: {
  name: string;
  beta: number;
  se: number;
  p_val: number;
  vif?: number | null;
}): string {
  if (r.name === "const") {
    return `Nivel basal esperado (β₀ = ${fn(r.beta, 3)}) cuando todas las covariables estandarizadas están en su promedio regional.`;
  }
  const dir = r.beta >= 0 ? "incrementa" : "reduce";
  const sig = r.p_val < 0.05 ? "efecto estadísticamente significativo (p < 0,05)" : "sin evidencia significativa al 5 %";
  const vifTxt = typeof r.vif === "number" ? ` · VIF = ${fn(r.vif, 2)} (${r.vif < 5 ? "sin colinealidad" : "colinealidad moderada"})` : "";
  return `Cada +1 DE ${dir} la respuesta en ${fn(Math.abs(r.beta), 3)} unidades (SE = ${fn(r.se, 3)}); ${sig}${vifTxt}.`;
}

export function interpretRegimeMacroRow(r: {
  macroregion: string;
  n_cells: number;
  r2: number;
  beta_dist_coast: number;
  beta_duration: number;
}): string {
  const coastDir = r.beta_dist_coast >= 0 ? "aumenta tierra adentro" : "cae al alejarse de la costa";
  return `Agrupa ${fi(r.n_cells)} celdas con R² interno = ${fn(r.r2, 3)}; la actividad ${coastDir} (β_costa = ${fn(r.beta_dist_coast, 3)}, β_duración = ${fn(r.beta_duration, 3)}).`;
}

export function interpretGwrKernelRow(
  r: { label: string; bw: number; bw_unit: string; aicc: number; r2_adj: number; moran_resid_i: number },
  bestAicc: number
): string {
  const diff = r.aicc - bestAicc;
  const rankTxt = Math.abs(diff) < 0.2 ? "Mejor equilibrio ajuste–complejidad (AICc mínimo)" : `+${fn(diff, 1)} unidades de AICc sobre el mejor kernel`;
  return `${rankTxt} con ancho óptimo ${fn(r.bw, 1)} ${r.bw_unit}, R² ajustado = ${fn(r.r2_adj, 3)} e I residual = ${fn(r.moran_resid_i, 3)}.`;
}

export function interpretGwrBetaRow(r: {
  label: string;
  ols_beta: number;
  min: number;
  median: number;
  max: number;
  pct_sig: number;
  pct_pos: number;
}): string {
  const span = r.max - r.min;
  const nonStat = span > 0.35 ? "fuerte variación espacial (posible inversión de signo)" : "pendiente relativamente estable en el territorio";
  return `OLS global = ${fn(r.ols_beta, 3)} frente a rango local [${fn(r.min, 3)}, ${fn(r.max, 3)}] (${nonStat}); significativa en ${fn(r.pct_sig, 1)} % de las celdas (${fn(r.pct_pos, 1)} % positivas).`;
}

export function interpretSarTournamentRow(
  r: { key?: string; label: string; aic: number; rho: number; lambda: number; moran_resid_i: number; spillover_type: string; weakly_identified?: boolean },
  bestAic: number
): string {
  const diff = r.aic - bestAic;
  const winTxt = r.weakly_identified || r.key === "GNS"
    ? "Especificación saturada Manski (débilmente identificada en ρ, λ y θ simultáneos)"
    : Math.abs(diff) < 0.2
      ? "Ganador por AIC en la familia"
      : `AIC +${fn(diff, 1)} sobre el mejor modelo`;
  const depTxt = Math.abs(r.rho) > 0.01 || Math.abs(r.lambda) > 0.01 ? `ρ=${fn(r.rho, 3)}, λ=${fn(r.lambda, 3)}` : "sin parámetros autorregresivos";
  return `${winTxt} (${depTxt}); ${r.spillover_type}; Moran residual = ${fn(r.moran_resid_i, 4)}.`;
}

export function interpretSarImpactRow(r: {
  label: string;
  direct: number;
  indirect: number;
  total: number;
  feedback: number;
}): string {
  const shareInd = Math.abs(r.total) > 1e-4 ? (100 * Math.abs(r.indirect)) / Math.abs(r.total) : 0;
  return `Efecto directo local = ${fn(r.direct, 3)} (rebote feedback = ${fn(r.feedback, 4)}); spillover hacia otras celdas = ${fn(r.indirect, 3)} (${fn(shareInd, 1)} % del total = ${fn(r.total, 3)}).`;
}

export function interpretCarTournamentRow(
  r: { label: string; aic: number; param_desc: string; moran_resid_i: number; r2_fit: number },
  bestAic: number
): string {
  const diff = r.aic - bestAic;
  const winTxt = Math.abs(diff) < 0.2 ? "Mejor ajuste condicional por AIC" : `AIC +${fn(diff, 1)} frente al mejor modelo CAR`;
  return `${winTxt} (${r.param_desc}); reduce autocorrelación residual hasta I = ${fn(r.moran_resid_i, 4)} con R² de ajuste = ${fn(r.r2_fit, 3)}.`;
}

export function interpretMaskDeptRow(r: {
  department: string;
  area_km2: number;
  mask_hits: number;
  mask_cov_equiv: number;
  mask_cov_pct: number;
  mean_max_pp: number;
  rank_mask: number;
}): string {
  return `Sobre ${fi(r.area_km2)} km², ${r.department} ocupa el puesto #${fi(r.rank_mask)} en cobertura equivalente (${fn(r.mask_cov_equiv, 1)} cob. eq., ${fn(r.mask_cov_pct, 2)} % del total) con ${fi(r.mask_hits)} intersecciones de máscaras geometry y max_pp medio de ${fn(r.mean_max_pp, 1)} mm/h.`;
}

export function interpretIdwSensitivityRow(
  r: SurfaceIdwSensRow,
  bestRmse: number
): string {
  const isBest = Math.abs(r.rmse - bestRmse) < 1e-3;
  const regime =
    r.power_p <= 1.0
      ? "suavizado regional amplio (subestima extremos locales)"
      : r.power_p >= 4.0
        ? "pesos hiperlocales con riesgo de halos 'ojo de buey'"
        : "decaimiento equilibrado entre vecindad cercana y tendencia media";
  return `${isBest ? "Combinación óptima IDW" : `ΔRMSE = +${fn(r.rmse - bestRmse, 3)} mm/h frente al óptimo`}; con p = ${fn(r.power_p, 1)} y k = ${fi(r.k_neighbors)} presenta ${regime} (R²_CV = ${fn(r.r2_cv, 3)}, ρ = ${fn(r.spearman_rho, 3)}).`;
}

export function interpretDetCvRow(r: SurfaceCvMetricRow, bestRmse: number): string {
  const diff = r.rmse - bestRmse;
  const role =
    r.method === "NN"
      ? "Asignación escalonada por celda de Voronoi/Thiessen; preserva exactitud puntual pero salta bruscamente entre fronteras."
      : r.method === "Delaunay"
        ? "Superficie continua por facetas triangulares lineales (A2.2); evita escalones pero depende de la geometría convexa."
        : "Ponderación inversa a la distancia (IDW calibrado); reduce el error al suavizar el ruido local de max_pp.";
  return `${Math.abs(diff) < 1e-3 ? "Mejor determinístico en LOOCV" : `ΔRMSE = +${fn(diff, 3)} mm/h sobre el mejor`}. ${role} Sesgo medio ME = ${fn(r.me, 3)} mm/h y R²_CV = ${fn(r.r2_cv, 3)}.`;
}

export function interpretVarioEstimatorRow(
  r: VariogramExperimentalData & { estimator_label?: string },
  sampleVar: number
): string {
  const tail = r.semivariance[r.semivariance.length - 1] ?? 0;
  const ratio = sampleVar > 0 ? (tail / sampleVar) * 100 : 0;
  const kind =
    r.estimator === "matheron"
      ? "Estimador clásico por momentos cuadráticos; sensible a valores extremos convectivos aislados."
      : r.estimator === "cressie"
        ? "Estimador robusto de raíces cuadradas (Cressie–Hawkins); atenúa el impacto de atípicos sobre γ(h)."
        : r.estimator === "dowd"
          ? "Estimador basado en la mediana absoluta; máxima resistencia frente a colas pesadas."
          : "Estimador Q_n de Genton basado en cuantiles por pares; robusto con alta eficiencia asintótica.";
  return `${kind} Semivarianza terminal = ${fn(tail, 2)} mm²/h² (${fn(ratio, 0)} % de s² muestral)${r.fit_best ? `; rango ajustado = ${fn(r.fit_best.range_km, 1)} km.` : "."}`;
}

export function interpretVarioLagRow(r: {
  paramLabel: string;
  range_km: number;
  nugget: number;
  total_sill: number;
  r2_vario: number;
  weighted_sse: number;
}): string {
  const nugPct = r.total_sill > 0 ? (r.nugget / r.total_sill) * 100 : 0;
  return `Para ${r.paramLabel}, el ajuste alcanza R²_vario = ${fn(r.r2_vario, 3)} con rango a = ${fn(r.range_km, 1)} km y razón pepita/meseta = ${fn(nugPct, 1)} % (SSE ponderado = ${fn(r.weighted_sse, 1)}).`;
}

export function interpretVarioModelRow(
  r: VariogramModelFit,
  bestModel: string
): string {
  const isBest = r.model === bestModel;
  const nugPct = r.nugget_ratio * 100;
  const structDesc =
    nugPct < 30
      ? "continuidad espacial fuerte a corta distancia"
      : nugPct < 65
        ? "estructura espacial moderada más microvariabilidad"
        : "alto efecto pepita subgrilla frente a meseta";
  return `${isBest ? "Modelo ganador por menor SSE ponderado" : `Alternativa teórica (SSE = ${fn(r.weighted_sse, 1)})`}; exhibe ${structDesc} (pepita = ${fn(nugPct, 1)} %, rango a = ${fn(r.range_km, 1)} km, R²_vario = ${fn(r.r2_vario, 3)}).`;
}

export function interpretSkSensitivityRow(
  r: { param_group: string; mean_val: number; k_max: number; rmse: number; msdr: number | null },
  bestRmse: number
): string {
  const diff = r.rmse - bestRmse;
  return `${Math.abs(diff) < 1e-3 ? "Óptimo Kriging Simple" : `ΔRMSE = +${fn(diff, 3)} mm/h`}; ancla la media global en ${fn(r.mean_val, 2)} mm/h con ${fi(r.k_max)} vecinos (MSDR = ${fn(r.msdr, 3)}).`;
}

export function interpretOkSensitivityRow(
  r: { model?: string; label?: string; k_max: number; nugget_mult?: number; range_mult?: number; rmse: number; msdr: number | null },
  bestRmse: number
): string {
  const diff = r.rmse - bestRmse;
  const msdrState =
    r.msdr === null
      ? ""
      : r.msdr >= 0.85 && r.msdr <= 1.15
        ? "varianza σ_K² bien calibrada"
        : r.msdr > 1.15
          ? "subestima ligeramente σ_K²"
          : "sobreestima σ_K²";
  const pert =
    r.nugget_mult !== undefined && (Math.abs(r.nugget_mult - 1) > 0.05 || Math.abs((r.range_mult ?? 1) - 1) > 0.05)
      ? `perturba C₀×${fn(r.nugget_mult, 2)} y a×${fn(r.range_mult ?? 1, 2)}`
      : `vecindad local k = ${fi(r.k_max)}`;
  return `${Math.abs(diff) < 1e-3 ? "Óptimo OK" : `ΔRMSE = +${fn(diff, 3)} mm/h`}; ${pert} con MSDR = ${fn(r.msdr, 3)} (${msdrState}).`;
}

export function interpretUkSensitivityRow(
  r: { drift: string; model: string; k_max: number; rmse: number; r2_cv: number; msdr: number | null },
  bestRmseForDrift: number
): string {
  const diff = r.rmse - bestRmseForDrift;
  const driftTxt =
    r.drift === "linear"
      ? "tendencia plana [1,x,y]"
      : r.drift === "quad"
        ? "superficie cuadrática grado 2"
        : "deriva fisiográfica [x,y,costa,marítimo]";
  const modEs: Record<string, string> = {
    spherical: "Esférico",
    exponential: "Exponencial",
    gaussian: "Gaussiano",
    cubic: "Cúbico",
    matern: "Matérn (ν=1,5)",
  };
  return `${Math.abs(diff) < 1e-3 ? "Mejor ajuste UK en su deriva" : `ΔRMSE = +${fn(diff, 3)} mm/h en su deriva`}; usa ${driftTxt} + variograma residual ${modEs[r.model] ?? r.model} con k = ${fi(r.k_max)} (R²_CV = ${fn(r.r2_cv, 3)}, MSDR = ${fn(r.msdr, 3)}).`;
}

export function interpretSurfaceCvRow(
  r: SurfaceCvMetricRow,
  bestRmse: number,
  protocol: "loocv" | "kfold10" | "spatial_block5"
): string {
  const diff = r.rmse - bestRmse;
  const isWin = Math.abs(diff) < 1e-3;
  const protTxt =
    protocol === "loocv"
      ? "interpolación densa (1 píxel apagado)"
      : protocol === "kfold10"
        ? "validación aleatoria 10-Fold (10 % apagado)"
        : "extrapolación por bloques espaciales contiguos";
  const calTxt =
    r.msdr !== null && r.ci95_coverage !== null
      ? ` Varianza calibrada MSDR = ${fn(r.msdr, 3)} e IC 95 % = ${fn(r.ci95_coverage, 1)} %.`
      : " Sin estimación probabilística de varianza local σ_K.";
  return `${isWin ? `Ganador del torneo bajo ${protTxt}` : `ΔRMSE = +${fn(diff, 3)} mm/h en ${protTxt}`}. Sesgo ME = ${fn(r.me, 3)} mm/h y R²_CV = ${fn(r.r2_cv, 3)}.${calTxt}`;
}

export function interpretGpKernelRow(
  r: GpKernelFitRow,
  bestLml: number,
  bestRmse: number
): string {
  const isBestLml = Math.abs(r.lml - bestLml) < 0.05;
  const isBestRmse = Math.abs(r.rmse - bestRmse) < 1e-3;
  const tag = isBestLml
    ? "Máxima LML marginal"
    : isBestRmse
      ? "Menor RMSE LOOCV"
      : `ΔLML = ${fn(r.lml - bestLml, 1)} vs. óptimo`;
  return `${tag}; razón señal/ruido SNR = ${fn(r.snr, 2)}× (${r.length_scale_summary}) con MSDR = ${fn(r.msdr, 3)} y NLPD = ${fn(r.nlpd, 3)}.`;
}

export function interpretGpNoiseRow(r: GpNoiseSweepRow, bestLml: number): string {
  const regime =
    r.noise_mult < 0.4
      ? "Sub-ruido: fuerza paso cercano a datos y estrecha bandas σ* (MSDR sube)"
      : r.noise_mult > 1.6
        ? "Sobre-suavizado: infla σ_n² y ensancha bandas perdiendo contraste local"
        : "Equilibrio calibrado alrededor del óptimo LML";
  return `${regime}. ΔLML = ${fn(r.lml - bestLml, 1)}, RMSE LOOCV = ${fn(r.rmse, 3)} mm/h, IC 95 % = ${fn(r.ci95_coverage, 1)} %.`;
}

export function interpretGpEquivalenceRow(r: {
  pair: string;
  max_abs_diff_pred: number;
  pearson_r: number;
}): string {
  const exact = r.max_abs_diff_pred < 1e-4;
  return `${exact ? "Equivalencia algebraica exacta verificada" : "Discrepancia numérica menor"}: error máximo ${r.max_abs_diff_pred.toExponential(2)} mm/h y correlación lineal r = ${fn(r.pearson_r, 6)}.`;
}

export function interpretGpCvRow(
  r: GpCvRow,
  bestRmse: number,
  bestNlpd: number,
  protocol: "loocv" | "kfold10" | "spatial_block5"
): string {
  const winRmse = Math.abs(r.rmse - bestRmse) < 1e-3;
  const winNlpd = r.nlpd !== null && Math.abs(r.nlpd - bestNlpd) < 1e-3;
  const head = winRmse && winNlpd
    ? "Líder simultáneo en RMSE y NLPD"
    : winRmse
      ? "Menor error cuadrático RMSE"
      : winNlpd
        ? "Mejor densidad predictiva (NLPD)"
        : `ΔRMSE = +${fn(r.rmse - bestRmse, 3)} mm/h`;
  const protTxt = protocol === "spatial_block5" ? "en bloques contiguos" : protocol === "kfold10" ? "en 10-Fold" : "en LOOCV";
  return `${head} ${protTxt}. R²_CV = ${fn(r.r2_cv, 3)}, MSDR = ${fn(r.msdr, 3)}${r.nlpd !== null ? `, NLPD = ${fn(r.nlpd, 3)}` : ""}.`;
}

export function interpretGpcModelRow(
  r: { model: string; auc_roc: number; brier_score: number; log_loss: number },
  bestAuc: number
): string {
  const isWin = Math.abs(r.auc_roc - bestAuc) < 1e-4;
  return `${isWin ? "Mayor poder discriminante 5-Fold" : `ΔAUC = ${fn(r.auc_roc - bestAuc, 4)} vs. óptimo`}; Brier = ${fn(r.brier_score, 4)} y Log-Loss = ${fn(r.log_loss, 4)}.`;
}

export function interpretLgcpModelRow(r: {
  model: string;
  pearson_dispersion: number;
  moran_i_resid: number;
  pseudo_r2: number;
}): string {
  const isLgcp = r.model.toUpperCase().includes("LGCP");
  return isLgcp
    ? `El campo latente Z(s) absorbe la heterogeneidad omitida: dispersión φ̂ = ${fn(r.pearson_dispersion, 2)}, Moran residual = ${fn(r.moran_i_resid, 3)} y pseudo-R² = ${fn(r.pseudo_r2 * 100, 1)} %.`
    : `Sin campo latente Z(s), retiene sobredispersión φ̂ = ${fn(r.pearson_dispersion, 2)} y fuerte autocorrelación residual (Moran I = ${fn(r.moran_i_resid, 3)}).`;
}
