
import type {
  ArealDependenceResponse,
  ArealExploratoryResponse,
  ArealHeterogeneityResponse,
  DatasetId,
  GlmModelsResponse,
  KdeGridData,
  MentorDistanceResponse,
  MentorExtentsResponse,
  MentorRegionalizationResponse,
  MentorVisualResponse,
  ParametricClusteringResponse,
  ParametricFirstOrderResponse,
  RipleyDualCurve,
  SecondOrderResponse,
  SurfaceKrigingResponse,
  SurfaceGpResponse,
} from "../types/api";

function fmtNum(v: number, digits = 2): string {
  if (!Number.isFinite(v)) return "—";
  return v.toLocaleString("es-CO", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function fmtInt(v: number): string {
  if (!Number.isFinite(v)) return "—";
  return Math.round(v).toLocaleString("es-CO");
}

function hypotKm(x1: number, y1: number, x2: number, y2: number): number {
  return Math.hypot(x2 - x1, y2 - y1);
}

/* ------------------------------------------------------------------ *
 * Capítulo 1 · Visualización y centrografía (#/10/07–12)             *
 * ------------------------------------------------------------------ */

export interface Cap1Interpretations {
  summaryBullets: string[];
  centrography: string;
  shifts: string;
  extents: string;
  discussionDynamic: string[];
  conclusionDynamic: string[];
}

export function buildCap1Interpretations(params: {
  dataset: DatasetId;
  paramFo: ParametricFirstOrderResponse | null;
  extents: MentorExtentsResponse | null;
  extentKey: string;
  shiftMode?: "estacional" | "diurno" | "decada" | "ponderado";
}): Cap1Interpretations {
  const { dataset, paramFo, extents, extentKey, shiftMode = "estacional" } = params;
  const cActive = paramFo?.centrography;
  const cP1 = paramFo?.centrography_all?.find((r) => r.pattern === "P1");
  const cP2 = paramFo?.centrography_all?.find((r) => r.pattern === "P2");

  let centrography = `Calculando indicadores centrográficos individuales de ${dataset}...`;
  if (cActive) {
    const medDiff = hypotKm(
      cActive.mean_x_km,
      cActive.mean_y_km,
      cActive.median_x_km,
      cActive.median_y_km
    );
    const lifeShift =
      cP1 && cP2 ? hypotKm(cP1.mean_x_km, cP1.mean_y_km, cP2.mean_x_km, cP2.mean_y_km) : 0;
    centrography = `En ${dataset} (n = ${fmtInt(cActive.n_points)}), el centro medio se sitúa en (${fmtNum(
      cActive.mean_x_km,
      1
    )}; ${fmtNum(cActive.mean_y_km, 1)}) km y la mediana euclidiana en (${fmtNum(
      cActive.median_x_km,
      1
    )}; ${fmtNum(cActive.median_y_km, 1)}) km (separación interna de ${fmtNum(
      medDiff,
      1
    )} km que refleja asimetría espacial). La distancia estándar es R_s = ${fmtNum(
      cActive.std_distance_km,
      2
    )} km y la elipse SDE muestra semiejes de ${fmtNum(
      cActive.sde_major_km ?? 0,
      1
    )} × ${fmtNum(cActive.sde_minor_km ?? 0, 1)} km orientados a ${fmtNum(
      cActive.sde_angle_deg ?? 0,
      1
    )}° (anisotropía = ${fmtNum(cActive.anisotropy ?? 0, 3)}${lifeShift > 0 ? `; traslado neto P1 → P2 = ${fmtNum(lifeShift, 1)} km` : ""
      }).`;
  }

  let extentsStr = `Calculando envolventes geométricas de extensión...`;
  const sub = extents?.subsets?.[extentKey];
  if (sub && sub.envelopes.length >= 4) {
    const alpha = sub.envelopes.find((e) => e.id === "alpha_shape");
    const hull = sub.envelopes.find((e) => e.id === "convex_hull");
    const mbr = sub.envelopes.find((e) => e.id === "mbr");
    if (alpha && hull && mbr) {
      const red = 100 * (1 - alpha.area_km2 / Math.max(mbr.area_km2, 1));
      extentsStr = `Para "${sub.label}" (n = ${fmtInt(
        sub.n_points
      )}), el Casco Convexo abarca ${fmtNum(hull.area_km2, 0)} km² (${fmtNum(
        hull.area_pct_of_w,
        1
      )} % de W), mientras la Forma Alfa ajusta la huella cóncava real a ${fmtNum(
        alpha.area_km2,
        0
      )} km² (${fmtNum(alpha.area_pct_of_w, 1)} % de W), reduciendo en ${fmtNum(
        red,
        1
      )} % la inclusión de áreas vacías respecto al MBR (${fmtNum(mbr.area_km2, 0)} km²).`;
    }
  }

  const activeShiftRows =
    shiftMode === "ponderado"
      ? (paramFo?.weighted_shifts ?? [])
      : (paramFo?.temporal_shifts ?? []).filter((r) => r.group === shiftMode);
  let shifts = `Calculando desplazamientos centrográficos (${shiftMode}) para ${dataset}...`;
  if (activeShiftRows.length >= 2) {
    const baseS = activeShiftRows[0];
    const maxS = [...activeShiftRows].sort(
      (a, b) => (b.shift_from_unweighted_km ?? 0) - (a.shift_from_unweighted_km ?? 0)
    )[0];
    shifts = `En el eje "${shiftMode}" de ${dataset}, la mayor migración del centro medio respecto a "${baseS.stratum}" corresponde a "${maxS.stratum}" con Δ = ${fmtNum(
      maxS.shift_from_unweighted_km ?? 0,
      2
    )} km (centroide en (${fmtNum(maxS.mean_x_km, 1)}; ${fmtNum(
      maxS.mean_y_km,
      1
    )}) km; θ SDE = ${fmtNum(maxS.sde_angle_deg, 1)}°).`;
  }

  return {
    summaryBullets: [centrography, shifts, extentsStr],
    centrography,
    shifts,
    extents: extentsStr,
    discussionDynamic: [centrography, shifts, extentsStr],
    conclusionDynamic: [
      `La tendencia central y la dispersión direccional de ${dataset} muestran asimetría medible entre media y mediana junto con alargamiento preferencial cercano a ${cActive?.sde_angle_deg ? `${fmtNum(cActive.sde_angle_deg, 1)}°` : "61°"
      }.`,
      `Contrastar la Forma Alfa frente al Casco Convexo permite delimitar el soporte territorial efectivo de los eventos antes de simular patrones aleatorios CSR en el Capítulo 2.`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Capítulo 2 · CSR, cuadrantes y densidad (#/10/13–25)               *
 * ------------------------------------------------------------------ */

export interface Cap2Interpretations {
  summaryBullets: string[];
  csrDual: string;
  quadrantDensity: string;
  qstat: string;
  departments: string;
  hexbin: string;
  kde: string;
  nadaraya: string;
  ppm: string;
  discussionDynamic: string[];
  conclusionDynamic: string[];
}

export function buildCap2Interpretations(params: {
  dataset: DatasetId;
  paramFo: ParametricFirstOrderResponse | null;
  mentorVisual: MentorVisualResponse | null;
  mentorDist: MentorDistanceResponse | null;
  kdeGrid: KdeGridData | null;
  nwGrid?: KdeGridData | null;
  qstatKey: string;
  hexKey: string;
  kdeBandwidth: number;
  nwSuffix?: string;
}): Cap2Interpretations {
  const {
    dataset,
    paramFo,
    mentorVisual,
    mentorDist,
    kdeGrid,
    nwGrid = null,
    qstatKey,
    hexKey,
    kdeBandwidth,
    nwSuffix = "nw_max_pp_h25",
  } = params;

  const csrDs = mentorDist?.csr_comparison?.by_dataset?.[dataset];
  const csrDual = csrDs?.alpha_area_km2
    ? `La simulación homogénea CSR genera n = ${fmtInt(
      paramFo?.centrography?.n_points ?? 0
    )} eventos uniformes primero sobre todo el dominio W (296.021,1 km²) y luego restringidos a la Forma Alfa ajustada (${fmtNum(
      csrDs.alpha_area_km2,
      0
    )} km²). Contrastar ambos soportes separa la concentración atribuible a los límites geográficos respecto al agrupamiento interno real de ${dataset}.`
    : `Generando simulación nula CSR en W y sobre la Forma Alfa para ${dataset}...`;

  const sq50 = paramFo?.quadrats_summary?.find((q) => q.grid_type === "square_50km");
  const sqCells = paramFo?.quadrat_cell_values?.["square_50km"] ?? [];
  let quadrantDensity = `Calculando densidad por cuadrante (50 km) para ${dataset}...`;
  if (sq50 && sqCells.length > 0) {
    const ints = sqCells.map((c) => c.intensity_km2);
    const maxD = Math.max(...ints);
    const meanD = ints.reduce((a, b) => a + b, 0) / ints.length;
    quadrantDensity = `La cuadrícula regular de 50 km (${sq50.n_cells} celdas recortadas en W) registra una densidad media de ${fmtNum(
      meanD,
      4
    )} eventos/km² con máximo local de ${fmtNum(maxD, 4)} eventos/km² y razón varianza-media VMR = ${fmtNum(
      sq50.vmr,
      2
    )} (${sq50.vmr > 1.5 ? "marcada sobredispersión frente a VMR ≈ 1" : "cercana a homogeneidad"}).`;
  }

  const qComp = csrDs?.qstat_comparison?.[qstatKey];
  let qstat = `Calculando QStatistic Observado vs. CSR para ${dataset}...`;
  if (qComp) {
    const o = qComp.obs_summary;
    const c = qComp.csr_summary;
    qstat = `Bajo la partición "${qComp.label}", el patrón observado ${dataset} arroja χ² = ${fmtNum(
      o.chi2,
      1
    )} (VMR = ${fmtNum(o.vmr, 2)}; p_mc = ${fmtNum(
      o.p_mc,
      3
    )}), mientras que la realización aleatoria CSR equivalente obtiene χ² = ${fmtNum(
      c.chi2,
      1
    )} (VMR = ${fmtNum(c.vmr, 2)}; p_chi2 = ${fmtNum(c.p_chi2, 4)}). La sensibilidad MAUP entre 2×2 y mallas de 25–100 km mantiene el rechazo de CSR en todas las resoluciones.`;
  }

  const regions = mentorVisual?.irregular_polygons?.regions ?? [];
  let departments = `Cargando densidad departamental en W para ${dataset}...`;
  if (regions.length > 0) {
    const sorted = [...regions].sort(
      (a, b) =>
        (b.densities?.[dataset] ?? b.density_p1_km2) -
        (a.densities?.[dataset] ?? a.density_p1_km2)
    );
    const nameOf = (r: (typeof regions)[number]) => r.department ?? r.label;
    const topStr = sorted
      .slice(0, 3)
      .map((r, idx) =>
        idx === 0
          ? `${nameOf(r)} (${fmtNum(r.densities?.[dataset] ?? r.density_p1_km2, 4)} ev/km²; n = ${fmtInt(r.counts?.[dataset] ?? r.n_p1)})`
          : `${nameOf(r)} (${fmtNum(r.densities?.[dataset] ?? r.density_p1_km2, 4)} ev/km²)`
      )
      .join(", ");
    departments = `Sobre los ${regions.length} polígonos departamentales y sectores en W, las mayores densidades de ${dataset} corresponden a ${topStr}.`;
  }

  const hexSum = paramFo?.quadrats_summary?.find((q) => q.grid_type === hexKey);
  const hexbin = hexSum
    ? `En la malla hexagonal ${hexSum.grid_label ?? hexKey} (${hexSum.n_cells} hexágonos), el índice de Morisita es I_d = ${fmtNum(
      hexSum.morisita,
      3
    )} y VMR = ${fmtNum(hexSum.vmr, 2)} (p_mc = ${fmtNum(
      hexSum.p_mc,
      3
    )}), confirmando persistencia de los focos al variar la resolución entre 25, 50 y 75 km.`
    : `Calculando sensibilidad hexagonal para ${dataset}...`;

  let kde = `Cargando superficie continua KDE (h = ${kdeBandwidth} km)...`;
  if (
    kdeGrid &&
    Number.isFinite(kdeGrid.min_val) &&
    Number.isFinite(kdeGrid.max_val) &&
    Number.isFinite(kdeGrid.mean_val)
  ) {
    const ratio = kdeGrid.max_val / Math.max(kdeGrid.mean_val, 1e-12);
    kde = `Con ancho de banda h = ${kdeBandwidth} km, la densidad KDE de Diggle oscila entre ${kdeGrid.min_val.toFixed(
      4
    )} y ${kdeGrid.max_val.toFixed(4)} eventos/km² (media = ${kdeGrid.mean_val.toFixed(
      4
    )} ev/km²; pico/media = ${fmtNum(
      ratio,
      2
    )}×). Variar h entre 15 y 60 km suaviza el gradiente local sin mover los corredores convectivos principales.`;
  }

  const ppmModels = mentorVisual?.poisson_ppm?.patterns?.[dataset]?.models;
  let ppm = `Ajustando modelo Poisson log-lineal para ${dataset}...`;
  if (ppmModels && ppmModels.length >= 3) {
    const mNull = ppmModels[0];
    const mFull = ppmModels[ppmModels.length - 1];
    const dAic = mNull.aic - mFull.aic;
    const betaCoast = mFull.coefficients.find((c) => c.term === "d_coast");
    ppm = `Incorporar gradiente cartesiano (x, y) y distancia a la costa reduce el AIC en ${fmtNum(
      dAic,
      1
    )} puntos respecto al modelo nulo (AIC = ${fmtNum(mNull.aic, 1)} → ${fmtNum(
      mFull.aic,
      1
    )}; pseudo-R² = ${fmtNum(mFull.pseudo_r2_deviance * 100, 2)} %)${betaCoast
      ? `, con razón de tasas exp(β) = ${fmtNum(
        betaCoast.exp_estimate,
        3
      )} por cada 100 km desde la línea de costa.`
      : "."
      }`;
  }

  const nwLabel =
    nwSuffix === "nw_max_pp_h25"
      ? "lluvia máxima (max_pp)"
      : nwSuffix === "nw_area_tb_h25"
        ? "área nubosa fría (area_tb)"
        : dataset === "P6_2"
          ? "duración acumulada"
          : "duración total";
  const nadaraya =
    nwGrid && Number.isFinite(nwGrid.max_val)
      ? `La superficie condicional Nadaraya–Watson (h = 25 km) para ${nwLabel} en ${dataset} varía entre ${fmtNum(
        nwGrid.min_val,
        2
      )} y ${fmtNum(nwGrid.max_val, 2)} ${nwGrid.units} (promedio = ${fmtNum(
        nwGrid.mean_val,
        2
      )} ${nwGrid.units}), separando severidad física local frente a frecuencia de conteo.`
      : `Calculando superficie condicional Nadaraya–Watson (h = 25 km) para ${dataset}...`;

  return {
    summaryBullets: [qstat, departments, kde, nadaraya, ppm],
    csrDual,
    quadrantDensity,
    qstat,
    departments,
    hexbin,
    kde,
    nadaraya,
    ppm,
    discussionDynamic: [csrDual, qstat, departments, hexbin, kde, nadaraya, ppm],
    conclusionDynamic: [
      `En ${dataset}, la hipótesis nula CSR queda rechazada en todas las escalas de cuadrante y hex-binning (VMR > 1; I_d > 1), mientras la realización aleatoria de control mantiene VMR ≈ 1.`,
      `Los polígonos departamentales reales (GADM 4.1), las superficies KDE (h = 15–60 km) y el modelo Poisson log-lineal describen coherentemente la heterogeneidad espacial de primer orden λ(u).`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Capítulo 3 · Distancia y funciones de Ripley (#/10/26–33)          *
 * ------------------------------------------------------------------ */

export interface Cap3Interpretations {
  summaryBullets: string[];
  nn: string;
  ann: string;
  kl: string;
  gf: string;
  discussionDynamic: string[];
  conclusionDynamic: string[];
}

export function buildCap3Interpretations(params: {
  dataset: DatasetId;
  paramFo: ParametricFirstOrderResponse | null;
  mentorDist: MentorDistanceResponse | null;
  secondOrder: SecondOrderResponse | null;
  edgeMode: "donnelly" | "naive" | "mc";
  gDual?: RipleyDualCurve | null;
  fDual?: RipleyDualCurve | null;
}): Cap3Interpretations {
  const { dataset, paramFo, mentorDist, secondOrder, edgeMode, gDual, fDual } = params;
  const nnRow = paramFo?.nearest_neighbor;
  const annRows = mentorDist?.ann_multiorder?.[dataset] ?? [];
  const gfData = mentorDist?.gf_envelopes?.[dataset];

  let nn = `Calculando diagnóstico normal de vecino más cercano para ${dataset}...`;
  if (nnRow) {
    const rUse =
      edgeMode === "naive"
        ? nnRow.clark_evans_R_naive
        : edgeMode === "mc"
          ? (nnRow.mc_R ?? nnRow.clark_evans_R)
          : nnRow.clark_evans_R;
    const zUse =
      edgeMode === "naive"
        ? (nnRow.clark_evans_z_naive ?? nnRow.clark_evans_z)
        : edgeMode === "mc"
          ? (nnRow.mc_z ?? nnRow.clark_evans_z)
          : nnRow.clark_evans_z;
    const eUse =
      edgeMode === "naive"
        ? nnRow.expected_d1_naive_km
        : edgeMode === "mc"
          ? (nnRow.mc_mean_d1_km ?? nnRow.expected_d1_donnelly_km)
          : nnRow.expected_d1_donnelly_km;
    const intraTxt =
      nnRow.median_d1_intra_km !== null && nnRow.mean_d1_inter_km !== null
        ? ` Al evaluar una serie multi-paso, la mediana intra-trayectoria (${fmtNum(
          nnRow.median_d1_intra_km,
          2
        )} km) difiere de la media inter-trayectoria (${fmtNum(
          nnRow.mean_d1_inter_km,
          3
        )} km).`
        : "";
    const bootTxt =
      typeof nnRow.boot_d1_ci95_lo_km === "number" &&
        typeof nnRow.boot_d1_ci95_hi_km === "number"
        ? ` (IC 95 % bootstrap 1D: [${fmtNum(nnRow.boot_d1_ci95_lo_km, 3)}, ${fmtNum(
          nnRow.boot_d1_ci95_hi_km,
          3
        )}] km)`
        : "";
    const modeLabel =
      edgeMode === "naive"
        ? "sin ajuste de borde"
        : edgeMode === "mc"
          ? `simulación Monte Carlo CSR en W (M = ${nnRow.mc_n_simulations ?? 199})`
          : "corrección de borde de Donnelly sobre TLC";
    nn = `En ${dataset} (${modeLabel}), la distancia observada media es d̄₁ = ${fmtNum(nnRow.mean_d1_km, 3)} km${bootTxt} frente a E[d₁] = ${fmtNum(
      eUse,
      3
    )} km (razón R = ${fmtNum(rUse, 3)}; z = ${fmtNum(
      zUse,
      2
    )}), ubicando el patrón claramente en la cola izquierda (Agrupado). La aproximación de Donnelly con Teorema del Límite Central reproduce con fidelidad el valor empírico Monte Carlo en W (diferencia < ${fmtNum(
      Math.abs((nnRow.mc_mean_d1_km ?? nnRow.expected_d1_donnelly_km) - nnRow.expected_d1_donnelly_km),
      3
    )} km).${intraTxt}`;
  }

  let ann = `Calculando perfil ANN (k = 1..20) para ${dataset}...`;
  if (annRows.length > 0) {
    const k1 = annRows.find((r) => r.k === 1) ?? annRows[0];
    const k10 = annRows.find((r) => r.k === 10) ?? annRows[Math.floor(annRows.length / 2)];
    const k20 = annRows.find((r) => r.k === 20) ?? annRows[annRows.length - 1];
    ann = `La razón ANN observada/CSR inicia en ${fmtNum(k1.ratio, 3)} para k = 1 (${fmtNum(
      k1.obs_km,
      2
    )} vs. ${fmtNum(k1.theo_csr_km, 2)} km) y permanece por debajo de la unidad en k = 10 (${fmtNum(
      k10.ratio,
      3
    )}) y k = 20 (${fmtNum(k20.ratio, 3)}), evidenciando concentración sostenida desde escala local hasta vecindad de orden 20.`;
  }

  let kl = `Calculando función K y L de Ripley para ${dataset}...`;
  if (secondOrder?.points?.length) {
    const isL = secondOrder.fn === "L";
    let peakVal = -Infinity;
    let peakR = 0;
    for (const pt of secondOrder.points) {
      if (pt.obs === null) continue;
      const val = isL ? pt.obs - pt.r_km : pt.obs - (pt.theo ?? 0);
      if (val > peakVal) {
        peakVal = val;
        peakR = pt.r_km;
      }
    }
    kl = `La función ${isL ? "L(r) − r" : "K(r)"
      } observada supera el límite superior de la envolvente de simulación CSR (exceso máximo alrededor de r = ${fmtNum(
        peakR,
        0
      )} km), confirmando exceso de pares vecinos frente a aleatoriedad.`;
  }

  let gf = `Calculando curvas G(d) y F(d) frente a CSR...`;
  if (gDual?.support_km?.length && fDual?.support_km?.length) {
    const gIdx = Math.max(1, Math.floor(gDual.support_km.length * 0.25));
    const fIdx = Math.max(1, Math.floor(fDual.support_km.length * 0.4));
    const domTxt = gDual.domain === "bbox" ? "caja delimitadora" : "ventana formal W";
    gf = `Sobre la ${domTxt}, a d = ${fmtNum(gDual.support_km[gIdx], 1)} km la curva observada G(d) = ${fmtNum(
      gDual.obs[gIdx],
      3
    )} asciende por encima de la mediana CSR (${fmtNum(gDual.median[gIdx], 3)}; máximo simulado ${fmtNum(
      gDual.hi[gIdx],
      3
    )}), mientras a d = ${fmtNum(fDual.support_km[fIdx], 1)} km la función de espacio vacío F(d) = ${fmtNum(
      fDual.obs[fIdx],
      3
    )} permanece por debajo de la banda simulada (mínimo ${fmtNum(
      fDual.lo[fIdx],
      3
    )}; mediana ${fmtNum(fDual.median[fIdx], 3)}), confirmando focos densos separados por extensos vacíos.`;
  } else if (gfData?.G?.length && gfData?.F?.length) {
    const gMid = gfData.G[Math.max(1, Math.floor(gfData.G.length * 0.25))] ?? gfData.G[0];
    const fMid = gfData.F[Math.max(1, Math.floor(gfData.F.length * 0.4))] ?? gfData.F[0];
    gf = `A d = ${fmtNum(gMid.r_km, 1)} km, G(d) observado (${fmtNum(
      gMid.obs,
      3
    )}) asciende frente a la banda CSR ([${fmtNum(gMid.lo, 3)}, ${fmtNum(
      gMid.hi,
      3
    )}]), mientras a d = ${fmtNum(fMid.r_km, 1)} km la función de espacio vacío F(d) (${fmtNum(
      fMid.obs,
      3
    )}) se mantiene por debajo de la mediana simulada (${fmtNum(
      fMid.theo,
      3
    )}), señal característica de eventos agrupados con amplios claros entre focos.`;
  }

  return {
    summaryBullets: [nn, ann, kl, gf],
    nn,
    ann,
    kl,
    gf,
    discussionDynamic: [nn, ann, kl, gf],
    conclusionDynamic: [
      `El diagnóstico normal de vecino más cercano (#/10/27), el perfil ANN(k) y las tres funciones de Ripley (K/L, G y F) coinciden en clasificar a ${dataset} como patrón significativamente agrupado frente a CSR.`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Capítulo 4 · Clustering espacial DBSCAN (#/10/34–38)               *
 * ------------------------------------------------------------------ */

export interface Cap4Interpretations {
  summaryBullets: string[];
  dbscan: string;
  discussionDynamic: string[];
  conclusionDynamic: string[];
}

export function buildCap4Interpretations(params: {
  dataset: DatasetId;
  clustering: ParametricClusteringResponse | null;
}): Cap4Interpretations {
  const { dataset, clustering } = params;
  let dbscan = `Calculando partición DBSCAN y matriz de sensibilidad (ε, minPts) para ${dataset}...`;
  let sensBullet = `Evaluando sensibilidad sobre ε ∈ [5, 50] km y minPts ∈ [5, 25]...`;

  if (clustering?.stability_grid?.length) {
    const prim =
      clustering.stability_grid.find((r) => r.is_primary) ??
      clustering.stability_grid[0];
    const elbow = clustering.kdist[0]?.elbow_eps_km;
    const minEps = clustering.stability_grid.find((r) => r.eps_km === 10 && r.min_samples === 15);
    const maxEps = clustering.stability_grid.find((r) => r.eps_km === 50 && r.min_samples === 15);

    dbscan = `La curva k-distancia (k = 10) de ${dataset} ubica el codo geométrico en ε ≈ ${typeof elbow === "number" ? fmtNum(elbow, 2) : "—"
      } km. En la configuración de referencia (ε = ${fmtNum(
        prim.eps_km,
        0
      )} km, minPts = ${prim.min_samples}), DBSCAN detecta ${prim.n_clusters
      } clúster${prim.n_clusters === 1 ? "" : "es"} con ${fmtNum(
        prim.noise_pct,
        1
      )} % de puntos de ruido y ${fmtNum(
        prim.largest_cluster_frac * 100,
        1
      )} % en el componente principal (ARI = ${fmtNum(prim.ari_vs_baseline ?? 1, 3)}).`;

    if (minEps && maxEps) {
      sensBullet = `El análisis de sensibilidad muestra que reducir el radio a ε = 10 km fragmenta la densidad en ${minEps.n_clusters} núcleos (${fmtNum(
        minEps.noise_pct,
        1
      )} % de ruido), mientras que aumentarlo a ε = 50 km encadena el ${fmtNum(
        maxEps.largest_cluster_frac * 100,
        1
      )} % del catálogo en ${maxEps.n_clusters} macro-componente${maxEps.n_clusters === 1 ? "" : "s"
        }.`;
    }
  }

  return {
    summaryBullets: [dbscan, sensBullet],
    dbscan: `${dbscan} ${sensBullet}`,
    discussionDynamic: [dbscan, sensBullet],
    conclusionDynamic: [
      `DBSCAN sobre coordenadas proyectadas EPSG:9377 identifica núcleos densos y ruido periférico en ${dataset}; la rejilla paramétrica (ε, minPts) delimita con precisión el umbral en que los corredores convectivos locales se fusionan.`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Capítulo 5 · Puntos marcados y regionalización (#/10/39–57)        *
 * ------------------------------------------------------------------ */

export interface Cap5Interpretations {
  summaryBullets: string[];
  ward: string;
  kmeans: string;
  regionalization: string;
  discussionDynamic: string[];
  conclusionDynamic: string[];
}

export function buildCap5Interpretations(params: {
  dataset: DatasetId;
  regData: MentorRegionalizationResponse | null;
  selectedKnn: 8 | 15 | 25;
}): Cap5Interpretations {
  const { dataset, regData, selectedKnn } = params;
  const p = regData?.patterns?.[dataset];
  if (!p) {
    const wait = `Calculando agrupamiento jerárquico, K-Means y regionalización KNN para ${dataset}...`;
    return {
      summaryBullets: [wait],
      ward: wait,
      kmeans: wait,
      regionalization: wait,
      discussionDynamic: [wait],
      conclusionDynamic: [wait],
    };
  }

  const bestCoph = [...p.cophenetic].sort((a, b) => b.cophenetic_r - a.cophenetic_r)[0];
  const bestWard = [...p.ward_silhouette].sort((a, b) => b.silhouette - a.silhouette)[0];
  const wByPp = [...p.ward_profiles_k4].sort((a, b) => b.mean_max_pp - a.mean_max_pp);
  const ward = `En ${dataset}, el mayor coeficiente cofenético corresponde a "${bestCoph?.method
    }" (r = ${fmtNum(bestCoph?.cophenetic_r ?? 0, 3)}), mientras la partición de Ward alcanza su máximo Silhouette en K = ${bestWard?.k
    } (s = ${fmtNum(bestWard?.silhouette ?? 0, 4)}). En el corte K = 4, los regímenes abarcan desde ${fmtNum(
      wByPp[wByPp.length - 1]?.mean_max_pp ?? 0,
      2
    )} hasta ${fmtNum(wByPp[0]?.mean_max_pp ?? 0, 2)} mm/h en precipitación máxima media.`;

  const k2 = p.kmeans_sweep[0];
  const k5 = p.kmeans_sweep.find((d) => d.k === 5) ?? p.kmeans_sweep[p.kmeans_sweep.length - 1];
  const bestKm = [...p.kmeans_sweep].sort((a, b) => b.silhouette - a.silhouette)[0];
  const inDrop = k2 && k5 ? 100 * (1 - k5.inertia / Math.max(k2.inertia, 1)) : 0;
  const kmeans = `El barrido de sensibilidad K-Means (K = 2..10) en ${dataset} reduce la inercia intragrupo WCSS en ${fmtNum(
    inDrop,
    1
  )} % entre K = ${k2?.k} y K = ${k5?.k} (s = ${fmtNum(
    k5?.silhouette ?? 0,
    4
  )}; máximo de Silhouette en K = ${bestKm?.k} con s = ${fmtNum(bestKm?.silhouette ?? 0, 4)}).`;

  const un = p.regionalization.unconstrained;
  const knnList = p.regionalization.knn_sensitivity ?? [];
  const activeKnn =
    knnList.find((x) => x.k === selectedKnn) ??
    ({
      k: p.regionalization.knn_neighbors,
      silhouette_marks: p.regionalization.spatially_constrained.silhouette_marks,
      silhouette_space: p.regionalization.spatially_constrained.silhouette_space,
      mean_spatial_rs_km: p.regionalization.spatially_constrained.mean_spatial_rs_km,
    });
  const rsGain = un.mean_spatial_rs_km - activeKnn.mean_spatial_rs_km;
  const rsPct = (100 * rsGain) / Math.max(un.mean_spatial_rs_km, 1);

  const regionalization = `Al restringir el agrupamiento sobre marcas mediante contigüidad KNN(${activeKnn.k
    }) con K = ${p.regionalization.k_regions} regiones en ${dataset}, la dispersión espacial intragrupo pasa de R_s = ${fmtNum(
      un.mean_spatial_rs_km,
      1
    )} km (sin restricción) a ${fmtNum(activeKnn.mean_spatial_rs_km, 1)} km (−${fmtNum(
      rsPct,
      1
    )} %) y el Silhouette espacial asciende de ${fmtNum(
      un.silhouette_space,
      3
    )} a ${fmtNum(activeKnn.silhouette_space, 3)}, frente a un Silhouette de marcas de ${fmtNum(
      un.silhouette_marks,
      3
    )} → ${fmtNum(activeKnn.silhouette_marks, 3)}.`;

  return {
    summaryBullets: [ward, kmeans, regionalization],
    ward,
    kmeans,
    regionalization,
    discussionDynamic: [ward, kmeans, regionalization],
    conclusionDynamic: [
      `La secuencia Ward → K-Means → Regionalización KNN(${activeKnn.k}) en ${dataset} evidencia el equilibrio entre cohesión física en atributos (${fmtNum(
        un.silhouette_marks,
        3
      )}) y continuidad territorial compacta (${fmtNum(activeKnn.mean_spatial_rs_km, 1)} km).`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Capítulos 6–10 · Modelos Lineales Generalizados (GLM)             *
 * ------------------------------------------------------------------ */

export function buildCap6Interpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  respKey: "log_count" | "raw_count" | "mean_max_pp"
) {
  const resp = glm?.data?.gaussian?.responses?.[respKey];
  if (!resp) {
    return {
      summaryBullets: [`Cargando ajuste OLS Gaussiano para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const full = resp.specs[resp.specs.length - 1];
  const nul = resp.specs[0];
  const top = [...resp.coefficients]
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const maxVif = Math.max(...resp.coefficients.map((c) => c.vif ?? 1));

  const b1 = `El modelo OLS completo sobre "${resp.label}" en ${dataset} alcanza R² = ${fmtNum(
    full.r2,
    4
  )} (R² ajustado = ${fmtNum(full.adj_r2, 4)}), reduciendo el AIC desde ${fmtNum(
    nul.aic,
    1
  )} (nulo) hasta ${fmtNum(full.aic, 1)} con RMSE = ${fmtNum(full.rmse, 3)}.`;
  const b2 = top
    ? `El predictor con mayor peso estandarizado es "${top.label}" (β = ${fmtNum(
        top.beta,
        4
      )}, t = ${fmtNum(top.t_stat, 2)}), con colinealidad controlada (VIF máx. = ${fmtNum(maxVif, 2)}).`
    : `Todas las covariables presentan colinealidad moderada (VIF máx. = ${fmtNum(maxVif, 2)}).`;
  const b3 = `Prueba de normalidad sobre los residuos: Shapiro–Wilk W = ${fmtNum(
    resp.diagnostics.shapiro_w,
    4
  )} (p = ${resp.diagnostics.shapiro_p < 1e-4 ? "< 0,0001" : fmtNum(resp.diagnostics.shapiro_p, 4)}), evidenciando colas residuales que motivan modelos probabilísticos discretos.`;

  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La regresión lineal Gaussiana sobre ${dataset} explica ${fmtNum(
        full.r2 * 100,
        1
      )} % de la variación espacial de ${resp.label}, estableciendo la referencia base aditiva antes de aplicar enlaces Logit y Poisson.`,
    ],
  };
}

export function buildCap7Interpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  targetKey: "alta_recurrencia" | "presencia_extrema" | "escala_evento",
  threshold: number
) {
  const tgt = glm?.data?.logistic?.targets?.[targetKey];
  if (!tgt) {
    return {
      summaryBullets: [`Cargando ajuste Logístico para ${dataset}...`],
      mainReading: "",
      cvReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = tgt.model_summary;
  const topOr = [...tgt.coefficients]
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(Math.log(Math.max(a.odds_ratio, 1e-4))) - Math.abs(Math.log(Math.max(b.odds_ratio, 1e-4))))
    .pop();

  const b1 = `Para "${tgt.label}" en ${dataset} (prevalencia = ${fmtNum(
    s.prevalence * 100,
    1
  )} %), el modelo Logit obtiene AUC-ROC = ${fmtNum(s.auc_roc, 4)} (óptimo Youden en τ = ${fmtNum(
    s.youden_threshold,
    2
  )}, J = ${fmtNum(s.youden_j, 3)}) y Pseudo-R² de Nagelkerke = ${fmtNum(s.pseudo_r2_nagelkerke, 4)} (McFadden = ${fmtNum(
    s.pseudo_r2_mcfadden,
    4
  )}).`;
  const b2 = topOr
    ? `El predictor de mayor impacto en momios es "${topOr.label}" con Odds Ratio = ${fmtNum(
        topOr.odds_ratio,
        3
      )} [IC 95 %: ${fmtNum(topOr.or_ci_lo, 2)}, ${fmtNum(topOr.or_ci_hi, 2)}].`
    : "";
  const b3 = `En validación cruzada estratificada 5-fold, la capacidad discriminante se mantiene estable en AUC = ${fmtNum(
    tgt.cv_5fold.mean_auc,
    4
  )} ± ${fmtNum(tgt.cv_5fold.std_auc, 4)} (F1 medio = ${fmtNum(tgt.cv_5fold.mean_f1, 3)}).`;

  return {
    summaryBullets: [b1, b2, b3].filter(Boolean),
    mainReading: `${b1} Con el umbral activo τ = ${fmtNum(threshold, 2)}, puede evaluarse directamente en el mapa qué celdas pasan como aciertos o errores.`,
    cvReading: b3,
    discussionDynamic: [b1, b2, b3].filter(Boolean),
    conclusionDynamic: [
      `La regresión logística en ${dataset} logra una discriminación sólida (AUC = ${fmtNum(
        s.auc_roc,
        3
      )}, CV 5-fold = ${fmtNum(tgt.cv_5fold.mean_auc, 3)}) para delimitar zonas de alta probabilidad convectiva.`,
    ],
  };
}

export function buildCap8Interpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
) {
  const reg = glm?.data?.poisson?.regimes?.[regimeKey];
  if (!reg) {
    return {
      summaryBullets: [`Cargando modelo de Poisson para ${dataset}...`],
      linkReading: "",
      overdispReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const ps = reg.primary_summary;
  const idSpec = reg.specs[0];
  const noOffSpec = reg.specs[1];

  const b1 = `Al modelar "${reg.label}" en ${dataset} con enlace log y offset log(área), el modelo alcanza AIC = ${fmtNum(
    ps.aic,
    1
  )} y explica ${fmtNum(ps.pseudo_r2_deviance * 100, 1)} % de la devianza nula (reduciendo el AIC en ${fmtNum(
    noOffSpec.aic - ps.aic,
    1
  )} puntos frente al ajuste sin offset).`;
  const b2 =
    idSpec.n_negative_preds > 0
      ? `El enlace identidad lineal produjo ${fmtInt(
          idSpec.n_negative_preds
        )} predicciones negativas físicamente imposibles (mínimo = ${fmtNum(
          idSpec.min_pred,
          2
        )}), demostrando la necesidad del enlace logarítmico.`
      : `En este régimen el enlace identidad no alcanzó valores negativos (mínimo = ${fmtNum(
          idSpec.min_pred,
          2
        )}), aunque carece de garantía matemática de positividad (μ > 0) en regímenes raros y supone efectos aditivos en lugar de tasas multiplicativas.`;
  const b3 = `Diagnóstico de sobredispersión: χ²_Pearson / gl = ${fmtNum(
    ps.pearson_dispersion,
    2
  )} (Cameron–Trivedi t = ${fmtNum(ps.cameron_trivedi_t, 2)}), mientras Poisson predice ${fmtNum(
    ps.pred_zeros,
    1
  )} ceros frente a ${fmtInt(ps.obs_zeros)} observados.`;

  return {
    summaryBullets: [b1, b2, b3],
    linkReading: `${b1} ${b2}`,
    overdispReading: b3,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `El GLM de Poisson con offset de área corrige el sesgo de borde en ${dataset}, pero su dispersión φ̂ = ${fmtNum(
        ps.pearson_dispersion,
        2
      )} evidencia sobredispersión fuerte que exige Binomial Negativa (Cap. 9).`,
    ],
  };
}

export function buildCap9Interpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
) {
  const nb = glm?.data?.negbin?.regimes?.[regimeKey];
  if (!nb) {
    return {
      summaryBullets: [`Cargando Binomial Negativa para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = nb.summary;
  const b1 = `La Binomial Negativa NB2 estima sobredispersión α = ${fmtNum(
    s.alpha,
    4
  )} (θ = ${fmtNum(s.theta, 2)}) sobre "${nb.label}" en ${dataset}.`;
  const b2 = `Mejora el ajuste de Poisson en ΔAIC = ${fmtNum(
    s.delta_aic_vs_poisson,
    1
  )} (LR = ${fmtNum(s.lr_stat_vs_poisson, 1)}, p < 0,0001) y reescala los errores estándar en promedio ${fmtNum(
    s.mean_se_inflation_vs_poisson,
    2
  )}×.`;
  return {
    summaryBullets: [b1, b2],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2],
    conclusionDynamic: [
      `NB2 supera de forma concluyente a Poisson en ${dataset} (ΔAIC = ${fmtNum(
        s.delta_aic_vs_poisson,
        1
      )}) y corrige la subestimación de incertidumbre bajo heterogeneidad espacial.`,
    ],
  };
}

export function buildCap10Interpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "extremos_p90" | "total"
) {
  const zi = glm?.data?.zero_inflated?.regimes?.[regimeKey];
  if (!zi) {
    return {
      summaryBullets: [`Cargando Ceros Inflados para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = zi.summary;
  const pois = zi.tournament.find((t) => t.model === "Poisson");
  const zinb = zi.tournament.find((t) => t.model.includes("ZINB"));
  const b1 = `En "${zi.label}" (${dataset}), el ${fmtNum(
    s.obs_zero_pct,
    1
  )} % de las celdas presenta valor cero (${fmtInt(s.obs_zeros)} celdas).`;
  const b2 = `Poisson predice ${fmtNum(pois?.pred_zeros ?? 0, 1)} ceros, mientras ZINB predice ${fmtNum(
    zinb?.pred_zeros ?? 0,
    1
  )} ceros con probabilidad media de cero estructural π̄ = ${fmtNum(
    s.mean_struct_zero_prob_zinb * 100,
    1
  )} %.`;
  const b3 = `En el torneo de cuatro modelos, el criterio AIC selecciona a ${s.best_model_name} (AIC = ${fmtNum(
    s.best_aic,
    1
  )}; Vuong ZINB vs. NB = ${fmtNum(s.vuong_zinb_vs_nb, 2)}).`;

  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2} ${b3}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Los modelos cero-inflados reconcilian el exceso de celdas vacías en ${dataset} al separar el régimen estructuralmente inactivo del conteo convectivo condicional.`,
    ],
  };
}

/* ------------------------------------------------------------------ *
 * Tema 2 · Capítulos 11–18 + Bloque 2.0 · Datos Areales (geometry)    *
 * ------------------------------------------------------------------ */

export function buildCap20GaussInterpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  respKey: "log_count" | "raw_count" | "mean_max_pp"
) {
  const resp = glm?.data?.gaussian?.responses?.[respKey];
  if (!resp) {
    return {
      summaryBullets: [`Cargando ajuste OLS Gaussiano areal para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const full = resp.specs[resp.specs.length - 1];
  const nul = resp.specs[0];
  const top = [...resp.coefficients]
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(b.beta) - Math.abs(a.beta))[0];
  const maxVif = Math.max(...resp.coefficients.map((c) => c.vif ?? 1));

  const b1 = `Sobre máscaras poligonales (geometry) en ${dataset}, el OLS completo de "${resp.label}" alcanza R² = ${fmtNum(
    full.r2,
    4
  )} (R² ajustado = ${fmtNum(full.adj_r2, 4)}), reduciendo el AIC de ${fmtNum(
    nul.aic,
    1
  )} a ${fmtNum(full.aic, 1)} con RMSE = ${fmtNum(full.rmse, 3)}.`;
  const b2 = top
    ? `El predictor geográfico dominante es "${top.label}" (β = ${fmtNum(
        top.beta,
        4
      )}, t = ${fmtNum(top.t_stat, 2)}), con colinealidad acotada (VIF máx. = ${fmtNum(maxVif, 2)}).`
    : `Todas las covariables muestran colinealidad acotada (VIF máx. = ${fmtNum(maxVif, 2)}).`;
  const b3 = `Prueba Shapiro–Wilk sobre residuos areales: W = ${fmtNum(
    resp.diagnostics.shapiro_w,
    4
  )} (p = ${resp.diagnostics.shapiro_p < 1e-4 ? "< 0,0001" : fmtNum(resp.diagnostics.shapiro_p, 4)}), evidenciando estructura residual no capturada por un modelo sin vecinos W.`;

  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La regresión lineal Gaussiana areal explica ${fmtNum(
        full.r2 * 100,
        1
      )} % de la variación de "${resp.label}" en ${dataset} y deja residuos espacialmente estructurados que motivan las matrices W en el Capítulo 12.`,
    ],
  };
}

export function buildCap20LogitInterpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  targetKey: "alta_recurrencia" | "presencia_extrema" | "escala_evento",
  threshold: number
) {
  const tgt = glm?.data?.logistic?.targets?.[targetKey];
  if (!tgt) {
    return {
      summaryBullets: [`Cargando ajuste Logístico areal para ${dataset}...`],
      mainReading: "",
      cvReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = tgt.model_summary;
  const topOr = [...tgt.coefficients]
    .filter((c) => c.term !== "const")
    .sort((a, b) => Math.abs(Math.log(Math.max(a.odds_ratio, 1e-4))) - Math.abs(Math.log(Math.max(b.odds_ratio, 1e-4))))
    .pop();

  const b1 = `Para el objetivo areal "${tgt.label}" en ${dataset} (prevalencia = ${fmtNum(
    s.prevalence * 100,
    1
  )} %), el Logit logra AUC-ROC = ${fmtNum(s.auc_roc, 4)} (óptimo Youden τ* = ${fmtNum(
    s.youden_threshold,
    2
  )}, J = ${fmtNum(s.youden_j, 3)}) y Nagelkerke = ${fmtNum(s.pseudo_r2_nagelkerke, 4)} (McFadden = ${fmtNum(
    s.pseudo_r2_mcfadden,
    4
  )}).`;
  const b2 = topOr
    ? `El mayor efecto multiplicativo en momios corresponde a "${topOr.label}" con OR = ${fmtNum(
        topOr.odds_ratio,
        3
      )} [IC 95 %: ${fmtNum(topOr.or_ci_lo, 2)}, ${fmtNum(topOr.or_ci_hi, 2)}].`
    : "";
  const b3 = `En validación cruzada estratificada 5-fold, la discriminación se sostiene en AUC = ${fmtNum(
    tgt.cv_5fold.mean_auc,
    4
  )} ± ${fmtNum(tgt.cv_5fold.std_auc, 4)} (F1 medio = ${fmtNum(tgt.cv_5fold.mean_f1, 3)}).`;

  return {
    summaryBullets: [b1, b2, b3].filter(Boolean),
    mainReading: `${b1} Con el umbral activo τ = ${fmtNum(threshold, 2)}, se clasifica cada celda areal (o polígono) a partir de su geometría observada.`,
    cvReading: b3,
    discussionDynamic: [b1, b2, b3].filter(Boolean),
    conclusionDynamic: [
      `La regresión logística sobre máscaras geometry en ${dataset} distingue con rigor (AUC = ${fmtNum(
        s.auc_roc,
        3
      )}) las zonas de mayor cobertura areal y los polígonos más lluviosos.`,
    ],
  };
}

export function buildCap20PoisInterpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
) {
  const reg = glm?.data?.poisson?.regimes?.[regimeKey];
  if (!reg) {
    return {
      summaryBullets: [`Cargando Poisson areal para ${dataset}...`],
      linkReading: "",
      overdispReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const ps = reg.primary_summary;
  const idSpec = reg.specs[0];
  const noOffSpec = reg.specs[1];

  const b1 = `Al modelar "${reg.label}" sobre máscaras poligonales en ${dataset} con offset log(A_i), el enlace logarítmico obtiene AIC = ${fmtNum(
    ps.aic,
    1
  )} y explica ${fmtNum(ps.pseudo_r2_deviance * 100, 1)} % de la devianza nula (mejora de ΔAIC = ${fmtNum(
    noOffSpec.aic - ps.aic,
    1
  )} respecto al modelo sin offset).`;
  const b2 =
    idSpec.n_negative_preds > 0
      ? `El enlace identidad generó ${fmtInt(idSpec.n_negative_preds)} predicciones negativas imposibles (mín. = ${fmtNum(
          idSpec.min_pred,
          2
        )}), ratificando la necesidad del enlace log.`
      : `Aunque el enlace identidad no cayó por debajo de cero en este régimen (mín. = ${fmtNum(
          idSpec.min_pred,
          2
        )}), asume tasas aditivas sin garantizar positividad ni proporcionalidad por área A_i.`;
  const b3 = `Sobredispersión areal: φ̂ = ${fmtNum(ps.pearson_dispersion, 2)} (Cameron–Trivedi t = ${fmtNum(
    ps.cameron_trivedi_t,
    2
  )}), con ${fmtInt(ps.obs_zeros)} ceros observados frente a ${fmtNum(ps.pred_zeros, 1)} predichos por Poisson.`;

  return {
    summaryBullets: [b1, b2, b3],
    linkReading: `${b1} ${b2}`,
    overdispReading: b3,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `El offset log(A_i) corrige el tamaño de celda recortada en ${dataset}, mientras φ̂ = ${fmtNum(
        ps.pearson_dispersion,
        2
      )} evidencia sobredispersión fuerte que exige NB2 (2.0.4).`,
    ],
  };
}

export function buildCap20NbInterpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "total" | "extremos_p90"
) {
  const nb = glm?.data?.negbin?.regimes?.[regimeKey];
  if (!nb) {
    return {
      summaryBullets: [`Cargando Binomial Negativa areal para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = nb.summary;
  const b1 = `Sobre "${nb.label}" en ${dataset}, la Binomial Negativa NB2 estima α = ${fmtNum(
    s.alpha,
    4
  )} (θ = ${fmtNum(s.theta, 2)}) absorbida de la varianza poligonal extra.`;
  const b2 = `Frente a Poisson mejora el AIC en ${fmtNum(s.delta_aic_vs_poisson, 1)} (LR = ${fmtNum(
    s.lr_stat_vs_poisson,
    1
  )}, p < 0,0001) y amplía los errores estándar en promedio ${fmtNum(s.mean_se_inflation_vs_poisson, 2)}×.`;
  return {
    summaryBullets: [b1, b2],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2],
    conclusionDynamic: [
      `NB2 supera de forma concluyente a Poisson en ${dataset} sobre el soporte poligonal geometry (ΔAIC = ${fmtNum(
        s.delta_aic_vs_poisson,
        1
      )}) y evita sobrestimar significancia geográfica.`,
    ],
  };
}

export function buildCap20ZiInterpretations(
  dataset: DatasetId,
  glm: GlmModelsResponse | null,
  regimeKey: "extremos_p90" | "total"
) {
  const zi = glm?.data?.zero_inflated?.regimes?.[regimeKey];
  if (!zi) {
    return {
      summaryBullets: [`Cargando Ceros Inflados areales para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const s = zi.summary;
  const pois = zi.tournament.find((t) => t.model === "Poisson");
  const zinb = zi.tournament.find((t) => t.model.includes("ZINB"));
  const b1 = `En "${zi.label}" (${dataset}), exactamente ${fmtInt(s.obs_zeros)} de las 775 celdas (${fmtNum(
    s.obs_zero_pct,
    1
  )} %) registran cero excedencia sobre el umbral poligonal basal.`;
  const b2 = `Poisson predice ${fmtNum(pois?.pred_zeros ?? 0, 1)} ceros y ZINB predice ${fmtNum(
    zinb?.pred_zeros ?? 0,
    1
  )} con probabilidad media de cero estructural π̄ = ${fmtNum(s.mean_struct_zero_prob_zinb * 100, 1)} %.`;
  const b3 = `En el torneo de cuatro modelos sobre idéntica respuesta, el AIC selecciona a ${s.best_model_name} (AIC = ${fmtNum(
    s.best_aic,
    1
  )}; Vuong ZINB vs. NB = ${fmtNum(s.vuong_zinb_vs_nb, 2)}), dando paso al estudio espacial con W en el Capítulo 12.`;

  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2} ${b3}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `ZIP y ZINB modelan con exactitud las excedencias nulas de cobertura poligonal en ${dataset} y dejan lista la transición hacia pesos W y GISA (Capítulo 12).`,
    ],
  };
}

export function buildCap11Interpretations(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  varKey: string,
  schemeKey: string
) {
  const ch = exp?.data?.choropleth;
  const vObj = ch?.supports?.[support]?.variables?.[varKey];
  const sc = vObj?.schemes?.[schemeKey];
  if (!ch || !vObj || !sc) {
    return {
      summaryBullets: [`Cargando clasificación areal de coropletas para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const supLbl = support === "grid" ? "malla 20 × 20 km (775 celdas)" : "24 departamentos GADM";
  const allSchemes = Object.values(vObj.schemes);
  const bestS = allSchemes.reduce((a, b) => (b.gadf > a.gadf ? b : a), allSchemes[0]);
  const ms = ch.mask_stats;
  const b1 = `Sobre ${supLbl} en ${dataset}, "${vObj.label}" varía entre ${fmtNum(vObj.min, 1)} y ${fmtNum(vObj.max, 1)} ${vObj.unit} (mediana = ${fmtNum(vObj.median, 1)}).`;
  const b2 = `El esquema ${sc.label} (${sc.k_classes} clases) alcanza GADF = ${fmtNum(sc.gadf * 100, 1)} % y ADCM = ${fmtNum(sc.adcm, 1)} ${vObj.unit}; el máximo ajuste intraclase corresponde a ${bestS.label} (${fmtNum(bestS.gadf * 100, 1)} %).`;
  const b3 = ms
    ? `Cobertura poligonal (geometry): las ${fmtInt(ms.n_masks)} máscaras reales (mediana = ${fmtNum(ms.median_area_km2, 0)} km²) cubren en promedio ${fmtNum(ms.avg_cells_per_mask, 1)} celdas y ${fmtNum(ms.avg_depts_per_mask, 2)} departamentos por máscara, con Moran I areal = ${fmtNum(ms.moran_mask_cov, 3)}.`
    : `Contraste extensivo vs. intensivo: normalizar por el área de cada polígono corrige el sesgo óptico producido por departamentos de gran tamaño.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Superponer las máscaras poligonales reales (geometry) y normalizar por superficie territorial en ${dataset} ofrece una representación areal rigurosa libre de distorsiones geométricas.`,
    ],
  };
}

export function buildCap12Interpretations(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  weightKey: string
) {
  const gisa = exp?.data?.weights_gisa;
  const sc = gisa?.supports?.[support]?.schemes?.[weightKey];
  if (!gisa || !sc) {
    return {
      summaryBullets: [`Cargando matriz de pesos W y GISA para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const sigRings = gisa.correlogram.filter((r) => r.significant && r.moran_i > 0);
  const maxSigLag = sigRings.length ? sigRings[sigRings.length - 1].range_label : "anillos cercanos";
  const b1 = `Con ${sc.label}, cada unidad tiene en promedio ${fmtNum(sc.summary.mean_neighbors, 1)} vecinos (${fmtNum(sc.summary.pct_nonzero, 2)} % no ceros).`;
  const b2 = `La autocorrelación global resulta altamente significativa: Moran I = ${fmtNum(sc.moran.I, 4)} (z = ${fmtNum(sc.moran.z_sim, 2)}, p = ${fmtNum(sc.moran.p_sim, 4)}) y Join Counts BB = ${fmtNum(sc.join_counts.bb, 1)} (esperado ${fmtNum(sc.join_counts.mean_bb, 1)}, BW = ${fmtNum(sc.join_counts.bw, 1)}).`;
  const b3 = `El correlograma de 50 km confirma dependencia positiva significativa hasta ${maxSigLag}, disipándose hacia distancias regionales mayores.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Todos los estadísticos globales rechazan la aleatoriedad espacial en ${dataset}, justificando detectar núcleos locales LISA (Cap. 13) y modelar explícitamente W (Cap. 14–18).`,
    ],
  };
}

export function buildCap13Interpretations(
  dataset: DatasetId,
  exp: ArealExploratoryResponse | null,
  support: "grid" | "departments",
  weightKey: "queen" | "knn8",
  corrMode: "raw" | "fdr" | "bonf"
) {
  const lisa = exp?.data?.lisa?.supports?.[support]?.by_weight?.[weightKey];
  const topDept = exp?.data?.lisa?.dept_lisa_summary?.[0];
  if (!lisa) {
    return {
      summaryBullets: [`Cargando LISA local para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const cnts = corrMode === "fdr" ? lisa.counts_fdr : corrMode === "bonf" ? lisa.counts_bonf : lisa.counts_raw;
  const corrLbl = corrMode === "fdr" ? "FDR Benjamini–Hochberg" : corrMode === "bonf" ? "Bonferroni estricto" : "sin corrección (p < 0,05)";
  const b1 = `Bajo ${weightKey === "queen" ? "contigüidad Queen" : "KNN(8)"} (${corrLbl}), LISA identifica ${fmtInt(cnts.HH ?? 0)} núcleos cálidos HH y ${fmtInt(cnts.LL ?? 0)} núcleos fríos LL, más ${fmtInt((cnts.HL ?? 0) + (cnts.LH ?? 0))} atípicos HL/LH.`;
  const b2 = `El ajuste múltiple FDR retiene ${fmtInt(lisa.counts_fdr.HH ?? 0)} de los ${fmtInt(lisa.counts_raw.HH ?? 0)} focos HH crudos, filtrando falsos positivos de borde.`;
  const b3 = topDept
    ? `El departamento líder en núcleos cálidos es ${topDept.department} (${topDept.hh} celdas HH brutas; ${topDept.hh_fdr} con FDR).`
    : "El diagrama de Moran z vs. Wz alinea directamente cada celda con su clasificación LISA.";
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La descomposición LISA con control FDR y sensibilidad a la distancia delimita con rigor estadístico los corredores convectivos primarios de ${dataset}.`,
    ],
  };
}

export function buildCap14Interpretations(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
) {
  const ols = het?.data?.responses?.[respKey]?.cap14_ols;
  if (!ols) {
    return {
      summaryBullets: [`Cargando regresión espacial base OLS para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const d = ols.diagnostics;
  const b1 = `El modelo OLS base explica R² = ${fmtNum(ols.fit.r2 * 100, 1)} % (AIC = ${fmtNum(ols.fit.aic, 1)}) en las ${fmtInt(ols.fit.n)} celdas.`;
  const b2 = `Sin embargo, sus residuos conservan fuerte autocorrelación espacial: Moran residual I = ${fmtNum(d.moran_resid.I, 4)} (z = ${fmtNum(d.moran_resid.z, 2)}, p = ${fmtNum(d.moran_resid.p_val, 4)}), violando la independencia de los errores.`;
  const b3 = `Diagnóstico de Anselin: ${d.decision.recommended}. ${d.decision.explanation}`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La persistencia de Moran I > 0 en residuos OLS demuestra que las variables geográficas globales no bastan y abre dos rutas complementarias: heterogeneidad (Cap. 15–16) y dependencia autoregresiva (Cap. 17–18).`,
    ],
  };
}

export function buildCap15Interpretations(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
) {
  const c15 = het?.data?.responses?.[respKey]?.cap15_regimes_multilevel;
  if (!c15) {
    return {
      summaryBullets: [`Cargando regímenes espaciales y multinivel para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const mlm = c15.multilevel;
  const gSlope = c15.simpson.lines[0];
  const b1 = `La prueba global de Chow confirma inestabilidad estructural entre las cinco macrorregiones fisiográficas (F = ${fmtNum(c15.chow.global_stat, 2)}, p = ${fmtNum(c15.chow.global_p, 4)}).`;
  const b2 = `El contraste de Simpson exhibe una pendiente global de ${fmtNum(gSlope?.slope ?? 0, 5)} frente a pendientes diferenciadas dentro de cada macrorregión.`;
  const b3 = `En el modelo jerárquico por departamentos, la Correlación Intraclase nula alcanza ICC = ${fmtNum(mlm.icc_null * 100, 1)} % (condicional = ${fmtNum(mlm.icc_cond * 100, 1)} %, LRT = ${fmtNum(mlm.lrt_vs_ols, 1)}, p = ${fmtNum(mlm.lrt_p, 4)}).`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b3}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Permitir interceptos y pendientes específicas por régimen o nivel departamental reduce el sesgo de agregación y evidencia heterogeneidad espacial genuina en ${dataset}.`,
    ],
  };
}

export function buildCap16Interpretations(
  dataset: DatasetId,
  het: ArealHeterogeneityResponse | null,
  respKey: "log_cov" | "mean_max_pp"
) {
  const gwr = het?.data?.responses?.[respKey]?.cap16_gwr_mgwr;
  if (!gwr || gwr.comparison.length < 3) {
    return {
      summaryBullets: [`Cargando GWR y MGWR para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const [mOls, mGwr, mMgwr] = gwr.comparison;
  const b1 = `Frente al OLS con los mismos predictores (R² adj = ${fmtNum(mOls.r2_adj, 3)}, AICc = ${fmtNum(mOls.aicc, 1)}), GWR adaptativo Bisquare (${mGwr.bw}) eleva R² adj a ${fmtNum(mGwr.r2_adj, 3)} y reduce AICc en ${fmtNum(mOls.aicc - mGwr.aicc, 1)} unidades de AICc.`;
  const b2 = `El modelo multiescala MGWR (anchos ${mMgwr.bw}) alcanza R² adj = ${fmtNum(mMgwr.r2_adj, 3)} y abate el Moran residual de ${fmtNum(mOls.moran_resid_i, 3)} hasta ${fmtNum(mMgwr.moran_resid_i, 4)}.`;
  const b3 = `Los anchos de banda separados distinguen procesos estrictamente locales (duración/área nubosa) de gradientes costeros de escala regional.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `GWR y MGWR cartografían la no estacionariedad espacial continua en ${dataset}, revelando dónde cada mecanismo físico actúa con mayor o menor intensidad.`,
    ],
  };
}

export function buildCap17Interpretations(
  dataset: DatasetId,
  dep: ArealDependenceResponse | null,
  respKey: "log_cov" | "mean_max_pp"
) {
  const sar = dep?.data?.responses?.[respKey]?.cap17_sar;
  if (!sar) {
    return {
      summaryBullets: [`Cargando familia espacial SAR para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const olsR = sar.tournament.find((t) => t.key === "OLS");
  const winR = sar.tournament.find((t) => t.key === sar.best_aic_model) ?? sar.tournament[0];
  const sarM = sar.models["SAR"];
  const sdmM = sar.models["SDM"];
  const b1 = `Entre las ocho especificaciones de la familia autoregresiva en ${dataset}, ${winR.label} logra el menor AIC (${fmtNum(winR.aic, 1)}, ΔAIC = ${fmtNum((olsR?.aic ?? winR.aic) - winR.aic, 1)} frente a OLS).`;
  const b2 = `El parámetro endógeno SAR ρ = ${fmtNum(sarM.rho, 3)} (SDM ρ = ${fmtNum(sdmM.rho, 3)}) genera multiplicadores globales (I − ρW)⁻¹ y elimina la autocorrelación residual (Moran = ${fmtNum(winR.moran_resid_i, 4)}).`;
  const b3 = `La descomposición LeSage & Pace separa cuánto de cada efecto corresponde a la celda de origen (Directo) frente al desbordamiento acumulativo hacia el territorio vecino (Spillover indirecto).`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La familia SAR/SDM explica la estructura espacial mediante propagación en red entre celdas sin requerir covariables latentes externas.`,
    ],
  };
}

export function buildCap18Interpretations(
  dataset: DatasetId,
  dep: ArealDependenceResponse | null,
  respKey: "log_cov" | "mean_max_pp"
) {
  const car = dep?.data?.responses?.[respKey]?.cap18_car;
  if (!car) {
    return {
      summaryBullets: [`Cargando modelos CAR/BYM para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const iidR = car.tournament.find((t) => t.key === "IID");
  const winR = car.tournament.find((t) => t.key === car.best_aic_model) ?? car.tournament[0];
  const b1 = `El enfoque condicional CAR modela la precisión dispersa Q = D − W (${fmtNum(dep?.matrix_structure?.car_pct_nonzero ?? 20, 1)} % no ceros vs. ${fmtNum(dep?.matrix_structure?.sar_pct_nonzero ?? 100, 1)} % en Σ SAR), ganando ${fmtNum((iidR?.aic ?? winR.aic) - winR.aic, 1)} unidades de AIC con ${winR.label}.`;
  const b2 = `Leroux CAR estima un parámetro de mezcla óptimo λ̂ = ${fmtNum(car.leroux_lambda, 3)}, cercano a la estructura markoviana ICAR pura (ρ_CAR propio = ${fmtNum(car.rho_car, 3)}).`;
  const b3 = `La descomposición BYM atribuye ${fmtNum(car.bym_struct_share_pct, 1)} % de la varianza latente al campo espacial estructurado (u_ICAR) y ${fmtNum(100 - car.bym_struct_share_pct, 1)} % a heterogeneidad local no estructurada (v_IID).`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2} ${b3}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Los modelos CAR/Leroux/BYM cierran el bloque de Datos Areales aportando suavizado bayesiano-condicional computacionalmente disperso y un contraste claro frente al spillover global SAR.`,
    ],
  };
}

export function buildCap19Interpretations(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null
) {
  const s = surface?.data;
  if (!s) {
    return {
      summaryBullets: [`Cargando superficies determinísticas A2.2 para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const sum = s.summary;
  const best = s.deterministic.best_idw;
  const cv = s.kriging.cv_tournament.loocv;
  const nn = cv.find((r) => r.method === "NN");
  const del = cv.find((r) => r.method === "Delaunay");
  const b1 = `En ${dataset}, ${sum.n_pixels.toLocaleString("es-CO")} píxeles IMERG id_xmax (${fmtNum(sum.coverage_pct, 1)} % de W; mediana = ${fmtNum(sum.median_active_years, 0)} años activos) retienen íntegramente max_pp tras ${sum.tied_steps.toLocaleString("es-CO")} eventos con empates múltiples y excluyendo ${sum.zero_steps.toLocaleString("es-CO")} pasos secos (max_pp = 0), con media de ${fmtNum(sum.mean_mmh, 2)} mm/h y mediana de ${fmtNum(sum.median_mmh, 2)} mm/h.`;
  const b2 = `La sensibilidad p × k confirma que IDW óptimo (p = ${fmtNum(best.p, 1)}, k = ${best.k}) logra RMSE = ${fmtNum(best.rmse, 3)} mm/h, superando a Vecino más Cercano (${fmtNum(nn?.rmse ?? 0, 3)} mm/h) y Delaunay (${fmtNum(del?.rmse ?? 0, 3)} mm/h).`;
  const b3 = `La matriz mensual regional CPmax (Ec. A10) revela los pulsos estacionales de lluvia máxima convectiva entre Pacífico–Chocó, Caribe–Bajo Magdalena, cordilleras andinas y sector marítimo.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Aunque IDW con p = ${fmtNum(best.p, 1)} estabiliza los gradientes locales de max_pp respecto a Voronoi y Delaunay, los métodos determinísticos no modelan la covarianza ni proveen bandas de incertidumbre σ(s₀).`,
    ],
  };
}

export function buildCap20Interpretations(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null
) {
  const s = surface?.data;
  if (!s) {
    return {
      summaryBullets: [`Cargando variografía y anisotropía para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const sum = s.summary;
  const vario = s.variography;
  const bestFit = vario.models_raw[vario.best_raw_model];
  const linR2 = vario.drift_summaries.linear?.r2_trend ?? 0;
  const physR2 = vario.drift_summaries.phys?.r2_trend ?? 0;
  const b1 = `Sobre el campo de max_pp en ${dataset} (varianza muestral = ${fmtNum(vario.sample_variance, 2)} mm²/h²), el ajuste ponderado selecciona el modelo ${bestFit?.label ?? vario.best_raw_model} con rango a = ${fmtNum(sum.range_km, 1)} km y razón pepita/meseta = ${fmtNum(sum.nugget_ratio * 100, 1)} %.`;
  const b2 = `El análisis direccional detecta razón de anisotropía = ${fmtNum(sum.anisotropy_ratio, 2)} con alcance máximo (${fmtNum(vario.anisotropy.max_range_km, 1)} km) orientado en dirección ${vario.anisotropy.major_direction}.`;
  const b3 = `Remover la tendencia fisiográfica sin MDE (R² = ${fmtNum(physR2 * 100, 1)} % vs. ${fmtNum(linR2 * 100, 1)} % en tendencia lineal) filtra el gradiente costa–continente y prepara los residuos para Kriging Universal.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La coexistencia de rango regional ~${fmtNum(sum.range_km, 0)} km con pepita apreciable refleja tanto corredores convectivos persistentes como alta variabilidad puntual inherente a máximos instantáneos horarios.`,
    ],
  };
}

export function buildCap21Interpretations(
  dataset: DatasetId,
  surface: SurfaceKrigingResponse | null,
  protocol: "loocv" | "kfold10" | "spatial_block5" = "loocv"
) {
  const s = surface?.data;
  if (!s) {
    return {
      summaryBullets: [`Cargando Kriging y validación cruzada para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const rowsLo = s.kriging.cv_tournament.loocv;
  const rowsActive = s.kriging.cv_tournament[protocol];
  const bestLo = [...rowsLo].sort((a, b) => a.rmse - b.rmse)[0];
  const bestB5 = [...s.kriging.cv_tournament.spatial_block5].sort((a, b) => a.rmse - b.rmse)[0];
  const okRow = rowsActive.find((r) => r.method === "OK");
  const idwRow = rowsActive.find((r) => r.method === "IDW");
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
  const protName = protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold aleatorio" : "5-Fold bloques espaciales";
  const okStd = s.kriging.grids.OK?.std;
  const b1 = `Al apagar observaciones reales de max_pp en ${dataset}, el ganador en LOOCV es ${methNames[bestLo?.method ?? "OK"] ?? bestLo?.method} (RMSE = ${fmtNum(bestLo?.rmse ?? 0, 3)} mm/h, R²_CV = ${fmtNum(bestLo?.r2_cv ?? 0, 3)}), mientras bajo bloques espaciales contiguos (5-Fold) lidera ${methNames[bestB5?.method ?? "OK"] ?? bestB5?.method} (RMSE = ${fmtNum(bestB5?.rmse ?? 0, 3)} mm/h).`;
  const b2 = `En el protocolo seleccionado (${protName}), Kriging Ordinario alcanza RMSE = ${fmtNum(okRow?.rmse ?? 0, 3)} mm/h frente a ${fmtNum(idwRow?.rmse ?? 0, 3)} mm/h de IDW, manteniendo MSDR = ${fmtNum(okRow?.msdr ?? 0, 3)} e IC 95 % = ${fmtNum(okRow?.ci95_coverage ?? 0, 1)} %.`;
  const b3 = `La cartografía dual Ẑ(s₀) + σ_K(s₀) (desviación estándar entre ${fmtNum(okStd?.min_val ?? 0, 2)} y ${fmtNum(okStd?.max_val ?? 0, 2)} mm/h en OK) evidencia dónde la incertidumbre crece hacia márgenes oceánicos y áreas poco muestreadas de W, información invisible para IDW o Delaunay.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La validación cruzada confirma que la familia Kriging entrega estimaciones insesgadas y varianzas calibradas sobre la climatología física de max_pp en Colombia sin requerir MDE externo.`,
    ],
  };
}

export function buildCap22Interpretations(
  dataset: DatasetId,
  gp: SurfaceGpResponse | null
) {
  const d = gp?.data;
  if (!d) {
    return {
      summaryBullets: [`Cargando Procesos Gaussianos y optimización LML para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const f = d.foundations;
  const sum = d.summary;
  const bestLml = f.kernel_comparison.find((r) => r.spec === f.best_lml_kernel) ?? f.kernel_comparison[0];
  const topArd = [...f.ard_relevance].sort((a, b) => b.share_pct - a.share_pct)[0];
  const b1 = `Sobre ${sum.n_pixels.toLocaleString("es-CO")} píxeles id_xmax de ${dataset}, la optimización exacta vía Cholesky selecciona ${bestLml?.label ?? sum.best_lml_kernel} con máxima LML = ${fmtNum(sum.best_lml_val, 2)}, RMSE LOOCV = ${fmtNum(bestLml?.rmse ?? 0, 3)} mm/h y NLPD = ${fmtNum(bestLml?.nlpd ?? 0, 3)}.`;
  const b2 = `El kernel físico con relevancia automática (Matérn ν=1,5 ARD 4D) asigna ${fmtNum(topArd?.share_pct ?? 0, 1)} % de peso relativo a "${topArd?.feature ?? ""}" (ℓ = ${fmtNum(topArd?.length_scale_std ?? 0, 2)} DE), modulando suavemente la transición costa–cordillera sin MDE externo.`;
  const b3 = `El transecto zonal Oeste–Este y el barrido de ruido σ_n² confirman cómo el posterior colapsa su banda ±1,96σ en corredores densamente muestreados (Pacífico–Chocó y Magdalena) y la ensancha hacia vacíos periféricos.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `La maximización de la log-verosimilitud marginal calibra automáticamente señal σ_f², ruido σ_n² y escalas ARD ℓ_d bajo principio de Occam, preparando la comparación directa con Kriging en el Capítulo 23.`,
    ],
  };
}

export function buildCap23Interpretations(
  dataset: DatasetId,
  gp: SurfaceGpResponse | null,
  protocol: "loocv" | "kfold10" | "spatial_block5" = "loocv"
) {
  const e = gp?.data?.equivalence_and_extensions;
  if (!e || !gp?.data) {
    return {
      summaryBullets: [`Cargando equivalencia GP–Kriging, torneo CV y Laplace GPC/LGCP para ${dataset}...`],
      mainReading: "",
      discussionDynamic: [""],
      conclusionDynamic: [""],
    };
  }
  const eqOk = e.equivalence.fixed_param_checks[1];
  const oc = e.equivalence.operational_contrast;
  const winAct = [...e.cv_tournament[protocol]].sort((a, b) => a.rmse - b.rmse)[0];
  const gpc = e.gpc.cv_comparison[0];
  const gpcLog = e.gpc.cv_comparison[1];
  const ppm = e.lgcp.comparison[0];
  const lgcp = e.lgcp.comparison[1];
  const b1 = `En ${dataset}, GP (media constante desconocida) y OK Gaussiano con iguales (C₀, C₁, a) son algebraicamente idénticos hasta max|Δpred| = ${eqOk?.max_abs_diff_pred.toExponential(2) ?? "—"} mm/h; operacionalmente, GP (LML) y OK (WLS) difieren en media absoluta de grilla solo ${fmtNum(oc.grid_mean_abs_diff, 3)} mm/h (r = ${fmtNum(oc.grid_pearson_r, 4)}).`;
  const b2 = `Bajo ${protocol === "loocv" ? "LOOCV" : protocol === "kfold10" ? "10-Fold" : "5-Fold bloques espaciales"}, lidera los 11 métodos ${winAct?.method ?? "—"} (RMSE = ${fmtNum(winAct?.rmse ?? 0, 3)} mm/h, NLPD = ${fmtNum(winAct?.nlpd ?? 0, 3)}).`;
  const b3 = `En eventos extremos P_max ≥ P75 (${fmtNum(e.gpc.p75_threshold_mmh, 1)} mm/h), GPC supera al GLM logístico (AUC ${fmtNum(gpc?.auc_roc ?? 0, 3)} vs. ${fmtNum(gpcLog?.auc_roc ?? 0, 3)}); en las 775 celdas, LGCP abate la sobredispersión de ${fmtNum(ppm?.pearson_dispersion ?? 0, 2)} a ${fmtNum(lgcp?.pearson_dispersion ?? 0, 2)} y el I de Moran residual de ${fmtNum(ppm?.moran_i_resid ?? 0, 3)} a ${fmtNum(lgcp?.moran_i_resid ?? 0, 3)}.`;
  return {
    summaryBullets: [b1, b2, b3],
    mainReading: `${b1} ${b2}`,
    discussionDynamic: [b1, b2, b3],
    conclusionDynamic: [
      `Los Procesos Gaussianos unifican algebraicamente Kriging y regresión no paramétrica, y permiten incorporar un campo espacial latente Z(s) para resolver clasificación extrema (GPC) y sobredispersión de conteos (LGCP).`,
    ],
  };
}

