import { useEffect, useId, useMemo, useRef, useState } from "react";
import {
  interpolateInferno,
  interpolateOrRd,
  interpolateRdBu,
  interpolateViridis,
} from "d3-scale-chromatic";
import { Globe, Layers, Maximize2, Tag } from "lucide-react";
import { resolveAssetUrl } from "../../api/client";
import type {
  ArealSampleMask,
  BasemapData,
  CentrographyRow,
  ExtentEnvelopeItem,
  IrregularPolygonRegion,
  KdeGridData,
  QuadratGridCell,
} from "../../types/api";

export type DensityScaleMode = "relative" | "per1000" | "raw";

export interface GlmMapCellItem {
  cell_id: string;
  rings: number[][][];
  value: number;
  label: string;
  extra?: string;
}

export interface GlmMapOverlay {
  cells: GlmMapCellItem[];
  palette: "viridis" | "orrd" | "diverging" | "classification";
  valueLabel: string;
  unit?: string;
  minVal?: number;
  maxVal?: number;
}

export interface ArealMapPolygonItem {
  id: string;
  label: string;
  rings: number[][][];
  value: number;
  category?: string;
  color?: string;
  extraText?: string;
}

export interface ArealMapOverlay {
  mode:
    | "choropleth_discrete"
    | "continuous_viridis"
    | "continuous_diverging"
    | "lisa"
    | "shock"
    | "categorical"
    | "focal_neighbors";
  polygons: ArealMapPolygonItem[];
  valueLabel: string;
  unit?: string;
  minVal?: number;
  maxVal?: number;
  legendItems?: Array<{ label: string; color: string }>;
  edges?: Array<[number, number, number, number]>;
  anchorCell?: { x_km: number; y_km: number; label: string; rings?: number[][][] };
  sampleMasks?: ArealSampleMask[];
}

export interface ColoredPointItem {
  x: number;
  y: number;
  value: number;
  highlight?: boolean;
  label?: string;
}

export interface ColoredPointsOverlay {
  points: ColoredPointItem[];
  palette: "viridis" | "diverging";
  valueLabel: string;
  unit?: string;
  minVal?: number;
  maxVal?: number;
  radius?: number;
  highlightLabel?: string;
}

export interface ShiftMapItem {
  id: string;
  label: string;
  mean_x_km: number;
  mean_y_km: number;
  sde_major_km?: number | null;
  sde_minor_km?: number | null;
  sde_angle_deg?: number | null;
  color: string;
  dashed?: boolean;
}

interface SpatialMapCanvasProps {
  title: string;
  basemap: BasemapData | null;
  kdeGrid?: KdeGridData | null;
  palette?: "viridis" | "inferno";
  quadrats?: QuadratGridCell[] | null;
  irregularPolygons?: IrregularPolygonRegion[] | null;
  polygonDensityDataset?: string;
  polygonDensityKey?: "density_p1_km2" | "density_p2_km2" | "density_p3_km2";
  polygonDisplayMode?: "choropleth" | "boundaries";
  showQuadratCounts?: boolean;
  quadratMetric?: "intensity" | "count";
  densityScaleMode?: DensityScaleMode;
  baselineLambdaKm2?: number;
  fixedColorMax?: number | null;
  extentEnvelopes?: ExtentEnvelopeItem[] | null;
  centrography?: CentrographyRow[] | null;
  showPropagationVector?: boolean;
  propagationEndpoints?: { p1: CentrographyRow; p2: CentrographyRow } | null;
  shiftSeries?: ShiftMapItem[] | null;
  shiftArrowMode?: "none" | "sequential" | "from_first";
  dbscanPoints?: Array<[number, number, number, number]> | null;
  dbscanAnimOverlay?: {
    epsKm: number;
    showCircles: boolean;
    frontierCores: Array<{ x: number; y: number; cluster: number }>;
    points: Array<{
      x: number;
      y: number;
      state: "unvisited" | "noise" | "core" | "border";
      cluster: number;
    }>;
  } | null;
  genericPoints?: Array<[number, number]> | null;
  genericPointColor?: string;
  genericPointLabel?: string;
  secondaryPoints?: Array<[number, number]> | null;
  secondaryPointColor?: string;
  secondaryPointLabel?: string;
  clusterPoints?: Array<{ x: number; y: number; cluster: number }> | null;
  clusterHulls?: Array<{ cluster_id: number; rings: number[][][] }> | null;
  clusterPrefix?: string;
  glmCells?: GlmMapOverlay | null;
  arealOverlay?: ArealMapOverlay | null;
  coloredPoints?: ColoredPointsOverlay | null;
  edgesLegendLabel?: string;
  onOpenStaticFigure?: () => void;
  staticFigureLabel?: string;
}

const CLUSTER_COLORS = [
  "#0072b2",
  "#d55e00",
  "#009e73",
  "#e69f00",
  "#cc79a7",
  "#56b4e9",
  "#332288",
  "#882255",
];

const ENVELOPE_STYLE: Record<string, { color: string; dash?: string }> = {
  alpha_shape: { color: "#d55e00" },
  convex_hull: { color: "#0072b2" },
  mrr: { color: "#009e73", dash: "6 3" },
  mbr: { color: "#64748b", dash: "6 4" },
  mbc: { color: "#cc79a7", dash: "2 3" },
};

const PATTERN_COLORS: Record<string, string> = {
  P1: "#0072b2",
  P2: "#d55e00",
  P3: "#009e73",
  P4: "#e69f00",
  P5: "#cc79a7",
  P6_1: "#56b4e9",
  P6_2: "#f0e442",
};

function ringsToSvgPath(rings: number[][][], xmin: number, ymax: number): string {
  return rings
    .map((ring) =>
      ring
        .map(
          ([x, y], i) =>
            `${i === 0 ? "M" : "L"}${(x - xmin).toFixed(2)},${(ymax - y).toFixed(2)}`
        )
        .join(" ")
    )
    .join(" ");
}

function linesToSvgPath(lines: number[][][], xmin: number, ymax: number): string {
  return lines
    .map((line) =>
      line
        .map(
          ([x, y], i) =>
            `${i === 0 ? "M" : "L"}${(x - xmin).toFixed(2)},${(ymax - y).toFixed(2)}`
        )
        .join(" ")
    )
    .join(" ");
}

function ringCentroidKm(rings: number[][][]): [number, number] | null {
  const ring = rings?.[0];
  if (!ring || ring.length === 0) return null;
  let sx = 0;
  let sy = 0;
  let n = 0;
  for (const [x, y] of ring) {
    sx += x;
    sy += y;
    n += 1;
  }
  return n > 0 ? [sx / n, sy / n] : null;
}

export function SpatialMapCanvas({
  title,
  basemap,
  kdeGrid = null,
  palette = "viridis",
  quadrats = null,
  irregularPolygons = null,
  polygonDensityDataset,
  polygonDensityKey = "density_p1_km2",
  polygonDisplayMode = "choropleth",
  showQuadratCounts = false,
  quadratMetric = "intensity",
  densityScaleMode = "raw",
  baselineLambdaKm2 = 0,
  fixedColorMax = null,
  extentEnvelopes = null,
  centrography = null,
  showPropagationVector = false,
  propagationEndpoints = null,
  shiftSeries = null,
  shiftArrowMode = "sequential",
  dbscanPoints = null,
  dbscanAnimOverlay = null,
  genericPoints = null,
  genericPointColor = "#0072b2",
  genericPointLabel = "Eventos muestreados",
  secondaryPoints = null,
  secondaryPointColor = "#d55e00",
  secondaryPointLabel = "Patrón simulado CSR",
  clusterPoints = null,
  clusterHulls = null,
  clusterPrefix = "C",
  glmCells = null,
  arealOverlay = null,
  coloredPoints = null,
  edgesLegendLabel,
  onOpenStaticFigure,
  staticFigureLabel = "Ver figura estática",
}: SpatialMapCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const titleId = useId();
  const arrowId = useId();
  const [basemapStyle, setBasemapStyle] = useState<"satellite" | "vector">(
    "satellite"
  );
  const isSat = basemapStyle === "satellite";
  const [showLabels, setShowLabels] = useState(true);
  const [cursorInfo, setCursorInfo] = useState<string>(
    "Desplace el cursor sobre el dominio W (EPSG:9377, km)"
  );
  const [hoveredCell, setHoveredCell] = useState<QuadratGridCell | null>(null);
  const [hoveredPoly, setHoveredPoly] =
    useState<IrregularPolygonRegion | null>(null);
  const [hoveredGlmCell, setHoveredGlmCell] = useState<GlmMapCellItem | null>(
    null
  );
  const [hoveredAreal, setHoveredAreal] = useState<{
    id: string;
    label: string;
    value: number;
    category?: string;
    extraText?: string;
  } | null>(null);

  const bounds = basemap?.view_bounds_km ?? [4430, 1940, 5025, 2660];
  const [xmin, , xmax, ymax] = bounds;
  const spanX = xmax - xmin;
  const spanY = ymax - bounds[1];

  const colorInterpolator =
    palette === "inferno" ? interpolateInferno : interpolateViridis;
  const cmapName = palette === "inferno" ? "Inferno" : "Viridis";

  const transformDensity = (rawKm2: number): number => {
    if (densityScaleMode === "relative" && baselineLambdaKm2 > 0) {
      return rawKm2 / baselineLambdaKm2;
    }
    if (densityScaleMode === "per1000") {
      return rawKm2 * 1000.0;
    }
    return rawKm2;
  };

  const densityUnitLabel =
    densityScaleMode === "relative" && baselineLambdaKm2 > 0
      ? "× CSR"
      : densityScaleMode === "per1000"
        ? "ev / 1.000 km²"
        : "eventos/km²";

  const fmtScaledDensity = (val: number): string => {
    if (densityScaleMode === "relative" && baselineLambdaKm2 > 0) {
      return `${val.toFixed(2)}×`;
    }
    if (densityScaleMode === "per1000") {
      return val.toFixed(1);
    }
    return val.toFixed(4);
  };

  const getPolyVal = (reg: IrregularPolygonRegion) => {
    if (polygonDensityDataset && reg.densities?.[polygonDensityDataset] !== undefined) {
      return reg.densities[polygonDensityDataset];
    }
    return reg[polygonDensityKey] ?? 0;
  };

  const getPolyCount = (reg: IrregularPolygonRegion) => {
    if (polygonDensityDataset && reg.counts?.[polygonDensityDataset] !== undefined) {
      return reg.counts[polygonDensityDataset];
    }
    if (polygonDensityKey === "density_p2_km2") return reg.n_p2;
    if (polygonDensityKey === "density_p3_km2") return reg.n_p3;
    return reg.n_p1;
  };

  const quadratRange = useMemo(() => {
    if (!quadrats || quadrats.length === 0) return [0, 1] as const;
    if (quadratMetric === "count") {
      const vals = quadrats.map((c) => c.o_k).filter((v) => Number.isFinite(v));
      const maxV = vals.length ? Math.max(...vals) : 1;
      return [0, maxV > 0 ? maxV : 1] as const;
    }
    if (fixedColorMax !== null && fixedColorMax > 0) {
      return [0, fixedColorMax] as const;
    }
    const vals = quadrats
      .map((c) => transformDensity(c.intensity_km2 ?? 0))
      .filter((v) => Number.isFinite(v));
    const maxV = vals.length ? Math.max(...vals) : 1;
    return [0, maxV > 0 ? maxV : 1] as const;
  }, [quadrats, quadratMetric, densityScaleMode, baselineLambdaKm2, fixedColorMax]);

  const polyRange = useMemo(() => {
    if (!irregularPolygons || irregularPolygons.length === 0)
      return [0, 1] as const;
    if (fixedColorMax !== null && fixedColorMax > 0) {
      return [0, fixedColorMax] as const;
    }
    const vals = irregularPolygons
      .map((r) => transformDensity(getPolyVal(r)))
      .filter((v) => Number.isFinite(v));
    const maxV = vals.length ? Math.max(...vals) : 1;
    return [0, maxV > 0 ? maxV : 1] as const;
  }, [irregularPolygons, polygonDensityDataset, polygonDensityKey, densityScaleMode, baselineLambdaKm2, fixedColorMax]);

  const hasValidKde = Boolean(
    kdeGrid &&
    Array.isArray(kdeGrid.values) &&
    Array.isArray(kdeGrid.bounds_km) &&
    Number.isFinite(kdeGrid.min_val) &&
    Number.isFinite(kdeGrid.max_val)
  );

  const kdeTransformable = Boolean(
    hasValidKde && kdeGrid && kdeGrid.units === "eventos/km²"
  );

  const kdeDisplayRange = useMemo(() => {
    if (!hasValidKde || !kdeGrid) return [0, 1] as const;
    if (!kdeTransformable) return [kdeGrid.min_val, kdeGrid.max_val] as const;
    const tMin = fixedColorMax !== null && fixedColorMax > 0 ? 0 : transformDensity(kdeGrid.min_val);
    const tMax =
      fixedColorMax !== null && fixedColorMax > 0
        ? fixedColorMax
        : transformDensity(kdeGrid.max_val);
    return [tMin, tMax > tMin ? tMax : tMin + 1e-9] as const;
  }, [hasValidKde, kdeGrid, kdeTransformable, fixedColorMax, densityScaleMode, baselineLambdaKm2]);

  const coloredRange = useMemo(() => {
    if (!coloredPoints || coloredPoints.points.length === 0) return null;
    const vals = coloredPoints.points
      .map((p) => p.value)
      .filter((v) => Number.isFinite(v));
    if (vals.length === 0) return null;
    if (coloredPoints.palette === "diverging") {
      const absMax =
        coloredPoints.maxVal !== undefined
          ? Math.abs(coloredPoints.maxVal)
          : Math.max(1e-6, ...vals.map((v) => Math.abs(v)));
      return { minV: -absMax, midV: 0, maxV: absMax };
    }
    const minV = coloredPoints.minVal ?? Math.min(...vals);
    const rawMax = coloredPoints.maxVal ?? Math.max(...vals);
    const maxV = rawMax > minV ? rawMax : minV + 1e-6;
    return { minV, midV: 0.5 * (minV + maxV), maxV };
  }, [coloredPoints]);

  // Active cluster IDs present in points/hulls for accurate legend badges
  const clusterLegendItems = useMemo(() => {
    const ids = new Set<number>();
    let hasNoise = false;
    if (dbscanPoints) {
      for (const [, , cid] of dbscanPoints) {
        if (cid < 0) hasNoise = true;
        else ids.add(Math.round(cid));
      }
    }
    if (dbscanAnimOverlay) {
      for (const pt of dbscanAnimOverlay.points) {
        if (pt.state === "noise" || pt.cluster === -1) hasNoise = true;
        else if (pt.cluster >= 0) ids.add(Math.round(pt.cluster));
      }
    }
    if (clusterPoints) {
      for (const p of clusterPoints) {
        if (p.cluster < 0) hasNoise = true;
        else ids.add(Math.round(p.cluster));
      }
    }
    if (clusterHulls) {
      for (const h of clusterHulls) {
        if (h.cluster_id >= 0) ids.add(Math.round(h.cluster_id));
      }
    }
    const sorted = Array.from(ids).sort((a, b) => a - b);
    return { sorted, hasNoise };
  }, [dbscanPoints, dbscanAnimOverlay, clusterPoints, clusterHulls]);

  // Draw KDE raster and/or point clouds onto crisp 2x canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const scale = 2;
    const w = Math.round(spanX * scale);
    const h = Math.round(spanY * scale);
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);

    if (hasValidKde && kdeGrid) {
      const [rx0, ry0, rx1, ry1] = kdeGrid.bounds_km;
      const cellW = (rx1 - rx0) / kdeGrid.nx;
      const cellH = (ry1 - ry0) / kdeGrid.ny;
      const dMin = kdeDisplayRange[0];
      const denom =
        kdeDisplayRange[1] > dMin ? kdeDisplayRange[1] - dMin : 1;

      for (let r = 0; r < kdeGrid.ny; r++) {
        for (let c = 0; c < kdeGrid.nx; c++) {
          const rawVal = kdeGrid.values[r * kdeGrid.nx + c];
          if (rawVal === null || !Number.isFinite(rawVal)) continue;
          const dispVal = kdeTransformable ? transformDensity(rawVal) : rawVal;
          const t = Math.max(0, Math.min(1, (dispVal - dMin) / denom));
          ctx.fillStyle = colorInterpolator(t);
          const xPx = (rx0 + c * cellW - xmin) * scale;
          const yPx = (ymax - (ry1 - r * cellH)) * scale;
          ctx.fillRect(xPx, yPx, cellW * scale + 0.7, cellH * scale + 0.7);
        }
      }
    }

    if (genericPoints && genericPoints.length > 0) {
      ctx.fillStyle = genericPointColor;
      ctx.globalAlpha = 0.78;
      for (const [xKm, yKm] of genericPoints) {
        const px = (xKm - xmin) * scale;
        const py = (ymax - yKm) * scale;
        ctx.beginPath();
        ctx.arc(px, py, 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    if (secondaryPoints && secondaryPoints.length > 0) {
      ctx.fillStyle = secondaryPointColor;
      ctx.globalAlpha = 0.78;
      for (const [xKm, yKm] of secondaryPoints) {
        const px = (xKm - xmin) * scale;
        const py = (ymax - yKm) * scale;
        ctx.beginPath();
        ctx.arc(px, py, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }

    if (coloredPoints && coloredPoints.points.length > 0 && coloredRange) {
      const rad = coloredPoints.radius ?? 2.8;
      const denom = Math.max(coloredRange.maxV - coloredRange.minV, 1e-9);
      for (const pt of coloredPoints.points) {
        const px = (pt.x - xmin) * scale;
        const py = (ymax - pt.y) * scale;
        const t = Math.max(0, Math.min(1, (pt.value - coloredRange.minV) / denom));
        const col =
          coloredPoints.palette === "diverging"
            ? interpolateRdBu(1 - t)
            : interpolateViridis(t);
        ctx.beginPath();
        ctx.fillStyle = col;
        ctx.globalAlpha = pt.highlight === false ? 0.45 : 0.92;
        ctx.arc(px, py, pt.highlight ? rad + 1.0 : rad, 0, Math.PI * 2);
        ctx.fill();
        if (pt.highlight) {
          ctx.globalAlpha = 0.98;
          ctx.strokeStyle = isSat ? "#facc15" : "#0f172a";
          ctx.lineWidth = 1.4;
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    }

    if (dbscanPoints && dbscanPoints.length > 0) {
      for (const [xKm, yKm, cid] of dbscanPoints) {
        const px = (xKm - xmin) * scale;
        const py = (ymax - yKm) * scale;
        ctx.beginPath();
        if (cid < 0) {
          ctx.fillStyle = "rgba(148, 163, 184, 0.75)";
          ctx.arc(px, py, 2.2, 0, Math.PI * 2);
        } else {
          ctx.fillStyle =
            CLUSTER_COLORS[Math.abs(Math.round(cid)) % CLUSTER_COLORS.length];
          ctx.globalAlpha = 0.8;
          ctx.arc(px, py, 2.3, 0, Math.PI * 2);
        }
        ctx.fill();
        ctx.globalAlpha = 1;
      }
    }

    if (dbscanAnimOverlay && dbscanAnimOverlay.points.length > 0) {
      for (const pt of dbscanAnimOverlay.points) {
        const px = (pt.x - xmin) * scale;
        const py = (ymax - pt.y) * scale;
        ctx.beginPath();
        if (pt.state === "unvisited") {
          ctx.strokeStyle = isSat
            ? "rgba(226, 232, 240, 0.42)"
            : "rgba(100, 116, 139, 0.42)";
          ctx.lineWidth = 1.0;
          ctx.arc(px, py, 2.0, 0, Math.PI * 2);
          ctx.stroke();
        } else if (pt.state === "noise" || pt.cluster < 0) {
          ctx.fillStyle = "rgba(148, 163, 184, 0.8)";
          ctx.arc(px, py, 2.0, 0, Math.PI * 2);
          ctx.fill();
        } else {
          const col =
            CLUSTER_COLORS[Math.abs(Math.round(pt.cluster)) % CLUSTER_COLORS.length];
          ctx.fillStyle = col;
          ctx.globalAlpha = pt.state === "core" ? 0.92 : 0.7;
          ctx.arc(px, py, pt.state === "core" ? 2.7 : 2.1, 0, Math.PI * 2);
          ctx.fill();
          if (pt.state === "core" && isSat) {
            ctx.globalAlpha = 0.65;
            ctx.strokeStyle = "#ffffff";
            ctx.lineWidth = 0.7;
            ctx.stroke();
          }
          ctx.globalAlpha = 1;
        }
      }
    }

    if (clusterPoints && clusterPoints.length > 0) {
      for (const pt of clusterPoints) {
        const px = (pt.x - xmin) * scale;
        const py = (ymax - pt.y) * scale;
        ctx.beginPath();
        if (pt.cluster < 0) {
          ctx.fillStyle = "rgba(148, 163, 184, 0.65)";
          ctx.arc(px, py, 2.0, 0, Math.PI * 2);
        } else {
          ctx.fillStyle =
            CLUSTER_COLORS[Math.abs(Math.round(pt.cluster)) % CLUSTER_COLORS.length];
          ctx.globalAlpha = 0.84;
          ctx.arc(px, py, 2.6, 0, Math.PI * 2);
        }
        ctx.fill();
        ctx.globalAlpha = 1;
      }
    }
  }, [
    hasValidKde,
    kdeGrid,
    kdeTransformable,
    kdeDisplayRange,
    densityScaleMode,
    baselineLambdaKm2,
    fixedColorMax,
    dbscanPoints,
    dbscanAnimOverlay,
    genericPoints,
    genericPointColor,
    secondaryPoints,
    secondaryPointColor,
    coloredPoints,
    coloredRange,
    clusterPoints,
    spanX,
    spanY,
    xmin,
    ymax,
    colorInterpolator,
    isSat,
  ]);

  const fmtVal = (v: number | null | undefined) => {
    if (typeof v !== "number" || !Number.isFinite(v)) return "—";
    if (Math.abs(v) > 0 && Math.abs(v) < 1e-3) return v.toExponential(2);
    if (Math.abs(v) >= 1000)
      return v.toLocaleString("es-CO", { maximumFractionDigits: 1 });
    return v.toFixed(4);
  };

  const handleSvgMouseMove = (evt: React.MouseEvent<SVGSVGElement>) => {
    const rect = evt.currentTarget.getBoundingClientRect();
    const xKm = xmin + ((evt.clientX - rect.left) / rect.width) * spanX;
    const yKm = ymax - ((evt.clientY - rect.top) / rect.height) * spanY;

    let extra = "";
    if (hasValidKde && kdeGrid) {
      const [rx0, ry0, rx1, ry1] = kdeGrid.bounds_km;
      if (xKm >= rx0 && xKm <= rx1 && yKm >= ry0 && yKm <= ry1) {
        const c = Math.min(
          kdeGrid.nx - 1,
          Math.max(0, Math.floor(((xKm - rx0) / (rx1 - rx0)) * kdeGrid.nx))
        );
        const r = Math.min(
          kdeGrid.ny - 1,
          Math.max(0, Math.floor(((ry1 - yKm) / (ry1 - ry0)) * kdeGrid.ny))
        );
        const v = kdeGrid.values[r * kdeGrid.nx + c];
        if (v !== null && Number.isFinite(v)) {
          if (kdeTransformable) {
            const disp = transformDensity(v);
            const relSuffix =
              densityScaleMode !== "relative" && baselineLambdaKm2 > 0
                ? ` (${(v / baselineLambdaKm2).toFixed(2)}× CSR)`
                : ` (${fmtVal(v)} ev/km²)`;
            extra = ` · Intensidad = ${fmtScaledDensity(disp)} ${densityUnitLabel}${relSuffix}`;
          } else {
            extra = ` · Valor = ${fmtVal(v)} ${kdeGrid.units}`;
          }
        }
      }
    } else if (hoveredPoly) {
      const dens = getPolyVal(hoveredPoly);
      const disp = transformDensity(dens);
      const cnt = getPolyCount(hoveredPoly);
      const relTxt =
        baselineLambdaKm2 > 0 && densityScaleMode !== "relative"
          ? ` (${(dens / baselineLambdaKm2).toFixed(2)}× CSR)`
          : "";
      const cntTxt = Number.isFinite(cnt) ? cnt.toLocaleString("es-CO") : "—";
      const areaTxt = Number.isFinite(hoveredPoly.area_km2)
        ? hoveredPoly.area_km2.toLocaleString("es-CO", { maximumFractionDigits: 1 })
        : "—";
      extra = ` · ${hoveredPoly.department ?? hoveredPoly.label} (${
        hoveredPoly.country ?? hoveredPoly.zone
      }): n = ${cntTxt}, A = ${areaTxt} km², densidad = ${fmtScaledDensity(disp)} ${densityUnitLabel}${relTxt}`;
    } else if (hoveredCell) {
      const rawI = hoveredCell.intensity_km2 ?? 0;
      const dispI = transformDensity(rawI);
      const relTxt =
        baselineLambdaKm2 > 0 && densityScaleMode !== "relative"
          ? ` (${(rawI / baselineLambdaKm2).toFixed(2)}× CSR)`
          : "";
      const cArea = Number.isFinite(hoveredCell.area_km2)
        ? hoveredCell.area_km2.toFixed(1)
        : "—";
      const cOk = Number.isFinite(hoveredCell.o_k)
        ? hoveredCell.o_k.toLocaleString("es-CO")
        : "—";
      const cEk = Number.isFinite(hoveredCell.e_k)
        ? hoveredCell.e_k.toFixed(1)
        : "—";
      extra = ` · Celda ${hoveredCell.cell_id} (A = ${cArea} km²): O_k = ${cOk}, E_k = ${cEk}, Densidad = ${fmtScaledDensity(dispI)} ${densityUnitLabel}${relTxt}`;
    } else if (hoveredAreal && arealOverlay) {
      const unitStr = arealOverlay.unit ? ` ${arealOverlay.unit}` : "";
      const valTxt = Number.isFinite(hoveredAreal.value)
        ? hoveredAreal.value.toFixed(3)
        : "—";
      extra = ` · ${hoveredAreal.label}: ${
        hoveredAreal.category ? `${hoveredAreal.category} · ` : ""
      }${arealOverlay.valueLabel} = ${valTxt}${unitStr}${
        hoveredAreal.extraText ? ` · ${hoveredAreal.extraText}` : ""
      }`;
    } else if (hoveredGlmCell && glmCells) {
      const unitStr = glmCells.unit ? ` ${glmCells.unit}` : "";
      extra = ` · Celda ${hoveredGlmCell.cell_id}: ${hoveredGlmCell.label} (${glmCells.valueLabel} = ${
        glmCells.palette === "classification"
          ? hoveredGlmCell.label
          : hoveredGlmCell.value.toFixed(3) + unitStr
      })${hoveredGlmCell.extra ? ` · ${hoveredGlmCell.extra}` : ""}`;
    }
    setCursorInfo(
      `x = ${xKm.toFixed(1)} km · y = ${yKm.toFixed(1)} km${extra}`
    );
  };

  const windowPath = useMemo(() => {
    if (!basemap) return "";
    return ringsToSvgPath(basemap.window_w.rings, xmin, ymax);
  }, [basemap, xmin, ymax]);

  const countriesPath = useMemo(() => {
    if (!basemap) return "";
    return basemap.countries
      .map((c) => ringsToSvgPath(c.rings, xmin, ymax))
      .join(" ");
  }, [basemap, xmin, ymax]);

  const coastPath = useMemo(() => {
    if (!basemap) return "";
    return linesToSvgPath(basemap.coastline, xmin, ymax);
  }, [basemap, xmin, ymax]);

  const adminPath = useMemo(() => {
    if (!basemap) return "";
    return linesToSvgPath(basemap.admin1_lines, xmin, ymax);
  }, [basemap, xmin, ymax]);

  const p1Cent =
    propagationEndpoints?.p1 ?? centrography?.find((c) => c.pattern === "P1");
  const p2Cent =
    propagationEndpoints?.p2 ?? centrography?.find((c) => c.pattern === "P2");
  const isSingleCentro = Boolean(centrography && centrography.length === 1);

  const legendStops = useMemo(() => {
    return Array.from({ length: 12 }, (_, i) =>
      colorInterpolator(i / 11)
    ).join(", ");
  }, [colorInterpolator]);

  const boundaryStroke = isSat ? "#ffffff" : "var(--ink)";

  const propagationSummary = useMemo(() => {
    if (!showPropagationVector || !p1Cent || !p2Cent) return null;
    const dx = p2Cent.mean_x_km - p1Cent.mean_x_km;
    const dy = p2Cent.mean_y_km - p1Cent.mean_y_km;
    const distKm = Math.hypot(dx, dy);
    const deg = (Math.atan2(dx, dy) * 180 + 360) % 360;
    const dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO"];
    const dir = dirs[Math.round(deg / 22.5) % 16];
    return `${p1Cent.pattern} → ${p2Cent.pattern} (${distKm.toFixed(1)} km ${dir})`;
  }, [showPropagationVector, p1Cent, p2Cent]);

  const glmRange = useMemo(() => {
    if (!glmCells || glmCells.cells.length === 0) return null;
    const vals = glmCells.cells.map((c) => c.value).filter(Number.isFinite);
    const minRaw = typeof glmCells.minVal === "number" ? glmCells.minVal : vals.length ? Math.min(...vals) : 0;
    const maxRaw = typeof glmCells.maxVal === "number" ? glmCells.maxVal : vals.length ? Math.max(...vals) : 1;
    const maxAbs = Math.max(Math.abs(minRaw), Math.abs(maxRaw), 1e-6);
    if (glmCells.palette === "diverging") {
      return { minV: -maxAbs, midV: 0, maxV: maxAbs, maxAbs, span: 2 * maxAbs };
    }
    return {
      minV: minRaw,
      midV: 0.5 * (minRaw + maxRaw),
      maxV: maxRaw,
      maxAbs,
      span: Math.max(maxRaw - minRaw, 1e-6),
    };
  }, [glmCells]);

  const arealRange = useMemo(() => {
    if (!arealOverlay || arealOverlay.polygons.length === 0) return null;
    const vals = arealOverlay.polygons.map((p) => p.value).filter(Number.isFinite);
    const minRaw = typeof arealOverlay.minVal === "number" ? arealOverlay.minVal : vals.length ? Math.min(...vals) : 0;
    const maxRaw = typeof arealOverlay.maxVal === "number" ? arealOverlay.maxVal : vals.length ? Math.max(...vals) : 1;
    const maxAbs = Math.max(Math.abs(minRaw), Math.abs(maxRaw), 1e-6);
    if (arealOverlay.mode === "continuous_diverging") {
      return { minV: -maxAbs, midV: 0, maxV: maxAbs, maxAbs, span: 2 * maxAbs };
    }
    return {
      minV: minRaw,
      midV: 0.5 * (minRaw + maxRaw),
      maxV: maxRaw,
      maxAbs,
      span: Math.max(maxRaw - minRaw, 1e-9),
    };
  }, [arealOverlay]);

  return (
    <div className="card">
      <div className="table-header-bar">
        <h3 style={{ margin: 0 }}>{title}</h3>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
          <button
            type="button"
            className={`btn ${isSat ? "btn-primary" : ""}`}
            onClick={() => setBasemapStyle(isSat ? "vector" : "satellite")}
            title="Alternar mapa base entre satélite Esri y límites vectoriales"
          >
            {isSat ? <Globe size={14} aria-hidden="true" /> : <Layers size={14} aria-hidden="true" />}
            <span>{isSat ? "Satélite" : "Vectorial"}</span>
          </button>

          {isSat ? (
            <button
              type="button"
              className={`btn ${showLabels ? "btn-primary" : ""}`}
              onClick={() => setShowLabels((v) => !v)}
              title="Mostrar u ocultar etiquetas toponímicas"
            >
              <Tag size={14} aria-hidden="true" />
              <span>Etiquetas</span>
            </button>
          ) : null}

          {onOpenStaticFigure ? (
            <button type="button" className="btn" onClick={onOpenStaticFigure}>
              <Maximize2 size={14} aria-hidden="true" />
              <span>{staticFigureLabel}</span>
            </button>
          ) : null}
        </div>
      </div>

      <div className="map-stage" style={{ aspectRatio: `${spanX} / ${spanY}` }}>

        {isSat ? (
          <img
            src={resolveAssetUrl("/api/maps/basemap-satellite.jpg")}
            alt=""
            style={{
              position: "absolute",
              inset: 0,
              inlineSize: "100%",
              blockSize: "100%",
              objectFit: "fill",
              zIndex: 1,
              pointerEvents: "none",
              userSelect: "none",
            }}
          />
        ) : null}

        <canvas
          ref={canvasRef}
          style={{
            position: "absolute",
            inset: 0,
            inlineSize: "100%",
            blockSize: "100%",
            display: "block",
            zIndex: 2,
            opacity: isSat && hasValidKde ? 0.78 : 1,
          }}
        />

        {isSat && showLabels ? (
          <img
            src={resolveAssetUrl("/api/maps/basemap-labels.png")}
            alt=""
            style={{
              position: "absolute",
              inset: 0,
              inlineSize: "100%",
              blockSize: "100%",
              objectFit: "fill",
              zIndex: 3,
              pointerEvents: "none",
              userSelect: "none",
              opacity: 0.92,
            }}
          />
        ) : null}

        <svg
          viewBox={`0 0 ${spanX} ${spanY}`}
          role="img"
          aria-labelledby={titleId}
          onMouseMove={handleSvgMouseMove}
          onMouseLeave={() => {
            setHoveredCell(null);
            setHoveredPoly(null);
            setHoveredGlmCell(null);
            setHoveredAreal(null);
            setCursorInfo("Desplace el cursor sobre el dominio W (EPSG:9377, km)");
          }}
          style={{
            position: "absolute",
            inset: 0,
            zIndex: 4,
            display: "block",
            inlineSize: "100%",
            blockSize: "100%",
          }}
        >
          <defs>
            <marker
              id={arrowId}
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill={isSat ? "#fde047" : "var(--ink)"} />
            </marker>
          </defs>

          <title id={titleId}>{title}</title>

          {countriesPath ? (
            <path
              d={countriesPath}
              fill="none"
              stroke={isSat ? "rgba(255,255,255,0.45)" : "var(--muted)"}
              strokeOpacity={isSat ? 0.65 : 0.45}
              strokeWidth={1.1}
            />
          ) : null}

          {adminPath ? (
            <path
              d={adminPath}
              fill="none"
              stroke={isSat ? "rgba(255,255,255,0.3)" : "var(--muted)"}
              strokeOpacity={0.35}
              strokeWidth={0.7}
            />
          ) : null}

          {coastPath ? (
            <path
              d={coastPath}
              fill="none"
              stroke={isSat ? "rgba(255,255,255,0.65)" : "var(--ink)"}
              strokeOpacity={0.55}
              strokeWidth={1.2}
            />
          ) : null}

          {quadrats
            ? quadrats.map((cell) => {
              const safeOk = Number.isFinite(cell.o_k) ? cell.o_k : 0;
              const val =
                quadratMetric === "count"
                  ? safeOk
                  : transformDensity(cell.intensity_km2 ?? 0);
              const t = Math.max(
                0,
                Math.min(1, val / (quadratRange[1] || 1))
              );
              const cent = showQuadratCounts ? ringCentroidKm(cell.rings) : null;
              return (
                <g key={cell.cell_id}>
                  <path
                    d={ringsToSvgPath(cell.rings, xmin, ymax)}
                    fill={colorInterpolator(t)}
                    fillOpacity={isSat ? 0.7 : 0.84}
                    stroke={isSat ? "rgba(255,255,255,0.65)" : "var(--surface)"}
                    strokeWidth={hoveredCell?.cell_id === cell.cell_id ? 2.2 : 0.9}
                    onMouseEnter={() => setHoveredCell(cell)}
                  />
                  {showQuadratCounts && cent ? (
                    <text
                      x={cent[0] - xmin}
                      y={ymax - cent[1] + 5}
                      textAnchor="middle"
                      fontSize={quadrats.length <= 16 ? 18 : quadrats.length <= 40 ? 13 : 10}
                      fontWeight={700}
                      fontFamily="var(--font-mono)"
                      fill={t > 0.55 ? "#0f172a" : "#ffffff"}
                      stroke={t > 0.55 ? "rgba(255,255,255,0.8)" : "rgba(15,23,42,0.85)"}
                      strokeWidth={3}
                      paintOrder="stroke"
                      pointerEvents="none"
                    >
                      {Number.isFinite(cell.o_k)
                        ? cell.o_k.toLocaleString("es-CO")
                        : "—"}
                    </text>
                  ) : null}
                </g>
              );
            })
            : null}

          {irregularPolygons
            ? irregularPolygons.map((reg) => {
              const val = transformDensity(getPolyVal(reg));
              const t = Math.max(0, Math.min(1, val / (polyRange[1] || 1)));
              const isBoundOnly = polygonDisplayMode === "boundaries";
              return (
                <path
                  key={reg.region_id}
                  d={ringsToSvgPath(reg.rings, xmin, ymax)}
                  fill={isBoundOnly ? "transparent" : colorInterpolator(t)}
                  fillOpacity={isBoundOnly ? 0 : isSat ? 0.68 : 0.8}
                  stroke={isSat ? "rgba(255,255,255,0.82)" : "var(--ink)"}
                  strokeWidth={hoveredPoly?.region_id === reg.region_id ? 2.6 : 1.05}
                  onMouseEnter={() => setHoveredPoly(reg)}
                />
              );
            })
            : null}

          {glmCells && glmCells.cells.length > 0 && glmRange
            ? (() => {
                const { minV, maxAbs, span } = glmRange;
                const clsColors = ["#009e73", "#56b4e9", "#e69f00", "#d55e00"];
                return glmCells.cells.map((cell) => {
                  let fill = "#0072b2";
                  if (glmCells.palette === "classification") {
                    fill = clsColors[Math.abs(Math.round(cell.value)) % 4];
                  } else if (glmCells.palette === "diverging") {
                    const t = Math.max(
                      0,
                      Math.min(1, 0.5 - 0.5 * (cell.value / maxAbs))
                    );
                    fill = interpolateRdBu(t);
                  } else if (glmCells.palette === "orrd") {
                    const t = Math.max(
                      0,
                      Math.min(1, (cell.value - minV) / span)
                    );
                    fill = interpolateOrRd(t);
                  } else {
                    const t = Math.max(
                      0,
                      Math.min(1, (cell.value - minV) / span)
                    );
                    fill = interpolateViridis(t);
                  }
                  return (
                    <path
                      key={cell.cell_id}
                      d={ringsToSvgPath(cell.rings, xmin, ymax)}
                      fill={fill}
                      fillOpacity={isSat ? 0.72 : 0.85}
                      stroke={
                        hoveredGlmCell?.cell_id === cell.cell_id
                          ? "#ffffff"
                          : isSat
                            ? "rgba(255,255,255,0.42)"
                            : "var(--surface)"
                      }
                      strokeWidth={
                        hoveredGlmCell?.cell_id === cell.cell_id ? 2.1 : 0.55
                      }
                      onMouseEnter={() => setHoveredGlmCell(cell)}
                    />
                  );
                });
              })()
            : null}

          {arealOverlay && arealRange
            ? (() => {
                const polys = arealOverlay.polygons;
                const { minV, span, maxAbs } = arealRange;
                return (
                  <g>
                    {polys.map((poly) => {
                      let fill = poly.color ?? "#3b82f6";
                      if (!poly.color) {
                        if (arealOverlay.mode === "continuous_diverging") {
                          const t = Math.max(
                            0,
                            Math.min(1, 0.5 - 0.5 * (poly.value / maxAbs))
                          );
                          fill = interpolateRdBu(t);
                        } else if (arealOverlay.mode === "shock") {
                          const tRaw = Math.max(0, Math.min(1, (poly.value - minV) / span));
                          const t = Math.pow(tRaw, 0.30);
                          fill = interpolateOrRd(t);
                        } else {
                          const t = Math.max(0, Math.min(1, (poly.value - minV) / span));
                          fill = interpolateViridis(t);
                        }
                      }
                      const isMuted = poly.category === "NS";
                      const shockAlpha =
                        arealOverlay.mode === "shock"
                          ? Math.min(0.88, 0.08 + 0.8 * Math.pow(Math.max(0, Math.min(1, (poly.value - minV) / span)), 0.35))
                          : null;
                      return (
                        <path
                          key={poly.id}
                          d={ringsToSvgPath(poly.rings, xmin, ymax)}
                          fill={fill}
                          fillOpacity={
                            shockAlpha !== null
                              ? shockAlpha
                              : isMuted
                                ? isSat
                                  ? 0.22
                                  : 0.35
                                : isSat
                                  ? 0.74
                                  : 0.86
                          }
                          stroke={
                            hoveredAreal?.id === poly.id
                              ? "#ffffff"
                              : isSat
                                ? "rgba(255,255,255,0.45)"
                                : "var(--surface)"
                          }
                          strokeWidth={hoveredAreal?.id === poly.id ? 2.2 : polys.length <= 30 ? 1.4 : 0.55}
                          onMouseEnter={() =>
                            setHoveredAreal({
                              id: poly.id,
                              label: poly.label,
                              value: poly.value,
                              category: poly.category,
                              extraText: poly.extraText,
                            })
                          }
                        />
                      );
                    })}

                    {arealOverlay.edges && arealOverlay.edges.length > 0
                      ? arealOverlay.edges.map((e, i) => (
                          <line
                            key={`we-${i}`}
                            x1={e[0] - xmin}
                            y1={ymax - e[1]}
                            x2={e[2] - xmin}
                            y2={ymax - e[3]}
                            stroke={isSat ? "#38bdf8" : "#0284c7"}
                            strokeOpacity={arealOverlay.edges!.length > 500 ? 0.55 : 0.85}
                            strokeWidth={arealOverlay.edges!.length > 500 ? 0.8 : 1.7}
                            pointerEvents="none"
                          />
                        ))
                      : null}

                    {arealOverlay.sampleMasks && arealOverlay.sampleMasks.length > 0
                      ? arealOverlay.sampleMasks.map((m) => {
                          const tierCol =
                            m.tier === "large"
                              ? "#f43f5e"
                              : m.tier === "median"
                                ? "#f59e0b"
                                : "#38bdf8";
                          return (
                            <path
                              key={m.id}
                              d={ringsToSvgPath(m.rings, xmin, ymax)}
                              fill={tierCol}
                              fillOpacity={0.09}
                              stroke={tierCol}
                              strokeWidth={m.tier === "large" ? 2.1 : 1.7}
                              strokeDasharray={m.tier === "compact" ? "4 2" : undefined}
                              onMouseEnter={() =>
                                setHoveredAreal({
                                  id: m.id,
                                  label: `Máscara ${m.track_id} (${m.tier})`,
                                  value: m.area_km2,
                                  extraText: `Área = ${m.area_km2.toFixed(0)} km² · max_pp = ${m.max_pp.toFixed(1)} mm/h`,
                                })
                              }
                            />
                          );
                        })
                      : null}

                    {arealOverlay.anchorCell ? (
                      <g pointerEvents="none">
                        {arealOverlay.anchorCell.rings ? (
                          <path
                            d={ringsToSvgPath(arealOverlay.anchorCell.rings, xmin, ymax)}
                            fill="none"
                            stroke="#facc15"
                            strokeWidth={2.8}
                          />
                        ) : (
                          <rect
                            x={arealOverlay.anchorCell.x_km - xmin - 10}
                            y={ymax - arealOverlay.anchorCell.y_km - 10}
                            width={20}
                            height={20}
                            fill="none"
                            stroke="#facc15"
                            strokeWidth={2.6}
                            strokeDasharray="4 2"
                          />
                        )}
                      </g>
                    ) : null}
                  </g>
                );
              })()
            : null}

          {windowPath ? (
            <path
              d={windowPath}
              fill="none"
              stroke={isSat ? "#facc15" : "var(--ink)"}
              strokeWidth={2.2}
              strokeDasharray="7 4"
            />
          ) : null}

          {clusterHulls
            ? clusterHulls.map((hull) => {
              const col =
                CLUSTER_COLORS[
                Math.abs(hull.cluster_id) % CLUSTER_COLORS.length
                ];
              return (
                <path
                  key={hull.cluster_id}
                  d={ringsToSvgPath(hull.rings, xmin, ymax)}
                  fill={col}
                  fillOpacity={0.18}
                  stroke={col}
                  strokeWidth={2.4}
                />
              );
            })
            : null}

          {dbscanAnimOverlay &&
          dbscanAnimOverlay.showCircles &&
          dbscanAnimOverlay.frontierCores.length > 0
            ? dbscanAnimOverlay.frontierCores.map((fc, idx) => {
                const col =
                  CLUSTER_COLORS[
                    Math.abs(Math.round(fc.cluster)) % CLUSTER_COLORS.length
                  ];
                return (
                  <circle
                    key={`db-fc-${idx}`}
                    cx={fc.x - xmin}
                    cy={ymax - fc.y}
                    r={dbscanAnimOverlay.epsKm}
                    fill={col}
                    fillOpacity={0.22}
                    stroke={col}
                    strokeWidth={1.6}
                    strokeOpacity={0.9}
                    pointerEvents="none"
                  />
                );
              })
            : null}

          {extentEnvelopes
            ? extentEnvelopes.map((env) => {
              const st = ENVELOPE_STYLE[env.id] ?? { color: "#0072b2" };
              return (
                <path
                  key={env.id}
                  d={ringsToSvgPath(env.rings, xmin, ymax)}
                  fill="none"
                  stroke={st.color}
                  strokeWidth={2.5}
                  strokeDasharray={st.dash}
                />
              );
            })
            : null}

          {centrography
            ? centrography
              .filter(
                (c) =>
                  c.sde_major_km !== null &&
                  c.sde_minor_km !== null
              )
              .map((c, idx) => {
                const cx = c.mean_x_km - xmin;
                const cy = ymax - c.mean_y_km;
                const mx = c.median_x_km - xmin;
                const my = ymax - c.median_y_km;
                const col = isSingleCentro
                  ? "#0072b2"
                  : PATTERN_COLORS[c.pattern] ??
                  CLUSTER_COLORS[idx % CLUSTER_COLORS.length];
                const meanCol = isSingleCentro ? "#d55e00" : col;
                const angle = -(c.sde_angle_deg ?? 0);
                return (
                  <g key={c.pattern}>
                    {isSingleCentro && c.std_distance_km > 0 ? (
                      <circle
                        cx={cx}
                        cy={cy}
                        r={c.std_distance_km}
                        fill="none"
                        stroke="#e69f00"
                        strokeWidth={2.2}
                        strokeDasharray="6 4"
                      />
                    ) : null}
                    <ellipse
                      cx={cx}
                      cy={cy}
                      rx={c.sde_major_km ?? 0}
                      ry={c.sde_minor_km ?? 0}
                      transform={`rotate(${angle} ${cx} ${cy})`}
                      fill={isSingleCentro ? col : "none"}
                      fillOpacity={isSingleCentro ? 0.08 : 0}
                      stroke={col}
                      strokeWidth={isSingleCentro ? 2.6 : 2.4}
                      strokeDasharray={!isSingleCentro && idx % 2 === 1 ? "6 3" : undefined}
                    />
                    {isSingleCentro ? (
                      <g>
                        <polygon
                          points={`${mx},${my - 6.5} ${mx + 6.5},${my} ${mx},${my + 6.5} ${mx - 6.5},${my}`}
                          fill="#009e73"
                          stroke="#ffffff"
                          strokeWidth={1.6}
                        />
                        <text
                          x={mx <= cx ? mx - 10 : mx + 10}
                          y={my + 4}
                          textAnchor={mx <= cx ? "end" : "start"}
                          fill="#009e73"
                          stroke={isSat ? "rgba(15,23,42,0.88)" : "var(--surface)"}
                          strokeWidth={3.2}
                          paintOrder="stroke"
                          fontSize={13.5}
                          fontWeight={700}
                        >
                          Mediana
                        </text>
                      </g>
                    ) : null}
                    <circle
                      cx={cx}
                      cy={cy}
                      r={6}
                      fill={meanCol}
                      stroke="#ffffff"
                      strokeWidth={1.6}
                    />
                    <text
                      x={mx <= cx ? cx + 10 : cx - 10}
                      y={cy - 8}
                      textAnchor={mx <= cx ? "start" : "end"}
                      fill={meanCol}
                      stroke={isSat ? "rgba(15,23,42,0.88)" : "var(--surface)"}
                      strokeWidth={3.2}
                      paintOrder="stroke"
                      fontSize={15}
                      fontWeight={700}
                    >
                      {isSingleCentro ? `Media (${c.pattern})` : c.pattern}
                    </text>
                  </g>
                );
              })
            : null}

          {showPropagationVector && p1Cent && p2Cent ? (
            <g>
              <line
                x1={p1Cent.mean_x_km - xmin}
                y1={ymax - p1Cent.mean_y_km}
                x2={p2Cent.mean_x_km - xmin}
                y2={ymax - p2Cent.mean_y_km}
                stroke={isSat ? "#fde047" : "var(--ink)"}
                strokeWidth={2.8}
                markerEnd={`url(#${arrowId})`}
              />
            </g>
          ) : null}

          {shiftSeries && shiftSeries.length > 0 ? (
            <g>
              {shiftArrowMode !== "none" &&
                shiftSeries.map((item, idx) => {
                  if (idx === 0) return null;
                  const prev =
                    shiftArrowMode === "from_first"
                      ? shiftSeries[0]
                      : shiftSeries[idx - 1];
                  return (
                    <line
                      key={`arr-${item.id}`}
                      x1={prev.mean_x_km - xmin}
                      y1={ymax - prev.mean_y_km}
                      x2={item.mean_x_km - xmin}
                      y2={ymax - item.mean_y_km}
                      stroke={isSat ? "#fde047" : "var(--ink)"}
                      strokeWidth={2.2}
                      strokeDasharray={shiftArrowMode === "from_first" ? "4 3" : undefined}
                      markerEnd={`url(#${arrowId})`}
                    />
                  );
                })}
              {shiftSeries.map((s) => {
                const cx = s.mean_x_km - xmin;
                const cy = ymax - s.mean_y_km;
                const angle = -(s.sde_angle_deg ?? 0);
                return (
                  <g key={s.id}>
                    {s.sde_major_km && s.sde_minor_km ? (
                      <ellipse
                        cx={cx}
                        cy={cy}
                        rx={s.sde_major_km}
                        ry={s.sde_minor_km}
                        transform={`rotate(${angle} ${cx} ${cy})`}
                        fill="none"
                        stroke={s.color}
                        strokeWidth={2.1}
                        strokeDasharray={s.dashed ? "5 3" : undefined}
                      />
                    ) : null}
                    <circle
                      cx={cx}
                      cy={cy}
                      r={6}
                      fill={s.color}
                      stroke="#ffffff"
                      strokeWidth={1.6}
                    />
                    <text
                      x={cx + 9}
                      y={cy - 6}
                      fill={s.color}
                      stroke={isSat ? "rgba(15,23,42,0.88)" : "var(--surface)"}
                      strokeWidth={3.2}
                      paintOrder="stroke"
                      fontSize={14}
                      fontWeight={700}
                    >
                      {s.label}
                    </text>
                  </g>
                );
              })}
            </g>
          ) : null}

          {/* Cartographic North Arrow (Top-Right) */}
          <g transform={`translate(${spanX - 42}, 38)`}>
            <circle
              cx={0}
              cy={0}
              r={22}
              fill={isSat ? "rgba(15, 23, 42, 0.72)" : "var(--surface)"}
              fillOpacity={0.88}
              stroke={boundaryStroke}
              strokeOpacity={0.35}
              strokeWidth={1}
            />
            <polygon
              points="0,-16 6,2 0,-2 -6,2"
              fill={isSat ? "#facc15" : "var(--accent)"}
            />
            <text
              x={0}
              y={15}
              textAnchor="middle"
              fontSize={12}
              fontWeight={700}
              fill={isSat ? "#ffffff" : "var(--ink)"}
            >
              N
            </text>
          </g>

          {/* Calibrated Metric Scale Bar (100 km exact, Bottom-Left) */}
          <g transform={`translate(22, ${spanY - 48})`}>
            <rect
              x={-10}
              y={-18}
              width={136}
              height={42}
              rx={5}
              fill={isSat ? "rgba(15, 23, 42, 0.72)" : "var(--surface)"}
              fillOpacity={0.88}
              stroke={boundaryStroke}
              strokeOpacity={0.3}
              strokeWidth={1}
            />
            <rect
              x={0}
              y={0}
              width={50}
              height={6}
              fill={isSat ? "#ffffff" : "var(--ink)"}
            />
            <rect
              x={50}
              y={0}
              width={50}
              height={6}
              fill="none"
              stroke={isSat ? "#ffffff" : "var(--ink)"}
              strokeWidth={1.2}
            />
            <text
              x={0}
              y={-4}
              fontSize={10.5}
              fontWeight={600}
              fill={isSat ? "#ffffff" : "var(--ink)"}
            >
              0
            </text>
            <text
              x={50}
              y={-4}
              textAnchor="middle"
              fontSize={10.5}
              fontWeight={600}
              fill={isSat ? "#ffffff" : "var(--ink)"}
            >
              50
            </text>
            <text
              x={100}
              y={-4}
              textAnchor="middle"
              fontSize={10.5}
              fontWeight={600}
              fill={isSat ? "#ffffff" : "var(--ink)"}
            >
              100 km
            </text>
            <text
              x={0}
              y={18}
              fontSize={9.5}
              fill={isSat ? "rgba(255,255,255,0.85)" : "var(--muted)"}
            >
              EPSG:9377
            </text>
          </g>
        </svg>
      </div>

      {/* Colorbar / Cmap Strips */}
      {hasValidKde && kdeGrid ? (
        <div className="map-colorbar-panel">
          <div className="map-colorbar-head">
            <strong>{kdeTransformable ? "Intensidad espacial" : `${kdeGrid.label ?? "Superficie continua"} (${kdeGrid.units})`}</strong>
            <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
              <span className="badge-pill">{cmapName}</span>
              {kdeTransformable && fixedColorMax !== null && fixedColorMax > 0 ? (
                <span className="badge-pill">Escala unificada</span>
              ) : null}
            </div>
          </div>
          <div
            className="map-colorbar-bar"
            style={{ background: `linear-gradient(to right, ${legendStops})` }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>
              {kdeTransformable
                ? fmtScaledDensity(kdeDisplayRange[0])
                : fmtVal(kdeGrid.min_val)}
            </span>
            <span>
              {kdeTransformable
                ? fmtScaledDensity((kdeDisplayRange[0] + kdeDisplayRange[1]) / 2)
                : fmtVal((kdeGrid.min_val + kdeGrid.max_val) / 2)}
            </span>
            <span>
              {kdeTransformable
                ? `${
                    fixedColorMax !== null &&
                    transformDensity(kdeGrid.max_val) > fixedColorMax
                      ? `≥ ${fmtScaledDensity(kdeDisplayRange[1])}`
                      : fmtScaledDensity(kdeDisplayRange[1])
                  } ${densityUnitLabel}`
                : `${fmtVal(kdeGrid.max_val)} ${kdeGrid.units}`}
            </span>
          </div>
        </div>
      ) : null}

      {quadrats && quadrats.length > 0 ? (
        <div className="map-colorbar-panel">
          <div className="map-colorbar-head">
            <strong>{quadratMetric === "count" ? "Conteo observado por cuadrante (O_k)" : "Densidad / intensidad por cuadrante"}</strong>
            <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
              <span className="badge-pill">{cmapName}</span>
              {quadratMetric !== "count" && fixedColorMax !== null && fixedColorMax > 0 ? (
                <span className="badge-pill">Escala unificada</span>
              ) : null}
            </div>
          </div>
          <div
            className="map-colorbar-bar"
            style={{ background: `linear-gradient(to right, ${legendStops})` }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>0</span>
            <span>
              {quadratMetric === "count"
                ? Math.round(quadratRange[1] / 2).toLocaleString("es-CO")
                : fmtScaledDensity(quadratRange[1] / 2)}
            </span>
            <span>
              {quadratMetric === "count"
                ? `${Math.round(quadratRange[1]).toLocaleString("es-CO")} eventos`
                : `${fixedColorMax !== null && fixedColorMax > 0 ? "≤ " : ""}${fmtScaledDensity(quadratRange[1])} ${densityUnitLabel}`}
            </span>
          </div>
        </div>
      ) : null}

      {irregularPolygons && irregularPolygons.length > 0 && polygonDisplayMode === "choropleth" ? (
        <div className="map-colorbar-panel">
          <div className="map-colorbar-head">
            <strong>Densidad departamental en W</strong>
            <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
              <span className="badge-pill">{cmapName}</span>
              {fixedColorMax !== null && fixedColorMax > 0 ? (
                <span className="badge-pill">Escala unificada</span>
              ) : null}
            </div>
          </div>
          <div
            className="map-colorbar-bar"
            style={{ background: `linear-gradient(to right, ${legendStops})` }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>{fmtScaledDensity(0)}</span>
            <span>{fmtScaledDensity(polyRange[1] / 2)}</span>
            <span>
              {fmtScaledDensity(polyRange[1])} {densityUnitLabel}
            </span>
          </div>
        </div>
      ) : null}

      {glmCells && glmCells.cells.length > 0 && glmRange && glmCells.palette !== "classification" ? (
        <div className="map-colorbar-panel">
          <div className="map-colorbar-head">
            <strong>{glmCells.valueLabel}</strong>
            <span className="badge-pill">
              {glmCells.palette === "diverging" ? "RdBu divergente (centrada en 0)" : glmCells.palette === "orrd" ? "OrRd secuencial" : "Viridis"}
            </span>
          </div>
          <div
            className="map-colorbar-bar"
            style={{
              background:
                glmCells.palette === "diverging"
                  ? "linear-gradient(to right, #053061, #92c5de, #f7f7f7, #f4a582, #67001f)"
                  : glmCells.palette === "orrd"
                    ? "linear-gradient(to right, #fff7ec, #fdd49e, #fc8d59, #d7301f, #7f0000)"
                    : `linear-gradient(to right, ${Array.from({ length: 12 }, (_, i) => interpolateViridis(i / 11)).join(", ")})`,
            }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>{glmRange.minV.toFixed(2)}</span>
            <span>{glmCells.palette === "diverging" ? "0.00" : glmRange.midV.toFixed(2)}</span>
            <span>
              {glmRange.maxV.toFixed(2)}
              {glmCells.unit ? ` ${glmCells.unit}` : ""}
            </span>
          </div>
        </div>
      ) : null}

      {arealOverlay && arealRange ? (
        arealOverlay.legendItems && arealOverlay.legendItems.length > 0 ? (
          <div className="map-colorbar-panel">
            <div className="map-colorbar-head">
              <strong>{arealOverlay.valueLabel}</strong>
              {arealOverlay.unit ? <span className="badge-pill">{arealOverlay.unit}</span> : null}
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem 0.85rem" }}>
              {arealOverlay.legendItems.map((it) => (
                <span key={it.label} className="chart-legend-item">
                  <span
                    aria-hidden="true"
                    style={{
                      width: "11px",
                      height: "11px",
                      borderRadius: "2px",
                      background: it.color,
                      border: "1px solid rgba(15,23,42,0.3)",
                      display: "inline-block",
                    }}
                  />
                  <span>{it.label}</span>
                </span>
              ))}
            </div>
          </div>
        ) : (
          <div className="map-colorbar-panel">
            <div className="map-colorbar-head">
              <strong>{arealOverlay.valueLabel}</strong>
              <span className="badge-pill">
                {arealOverlay.mode === "continuous_diverging"
                  ? "RdBu divergente (centrada en 0)"
                  : arealOverlay.mode === "shock"
                    ? "OrRd propagación (escala t^0.30)"
                    : "Viridis continua"}
              </span>
            </div>
            <div
              className="map-colorbar-bar"
              style={{
                background:
                  arealOverlay.mode === "continuous_diverging"
                    ? "linear-gradient(to right, #053061, #92c5de, #f7f7f7, #f4a582, #67001f)"
                    : arealOverlay.mode === "shock"
                      ? "linear-gradient(to right, #fff7ec, #fdd49e, #fc8d59, #d7301f, #7f0000)"
                      : `linear-gradient(to right, ${Array.from({ length: 12 }, (_, i) => interpolateViridis(i / 11)).join(", ")})`,
              }}
            />
            <div className="map-colorbar-ticks tnum">
              <span>{arealRange.minV.toFixed(2)}</span>
              <span>
                {arealOverlay.mode === "continuous_diverging"
                  ? "0.00"
                  : arealRange.midV.toFixed(2)}
              </span>
              <span>
                {arealRange.maxV.toFixed(2)}
                {arealOverlay.unit ? ` ${arealOverlay.unit}` : ""}
              </span>
            </div>
          </div>
        )
      ) : null}

      {coloredPoints && coloredPoints.points.length > 0 && coloredRange ? (
        <div className="map-colorbar-panel">
          <div className="map-colorbar-head">
            <strong>{coloredPoints.valueLabel}</strong>
            <span className="badge-pill">
              {coloredPoints.palette === "diverging"
                ? "RdBu divergente (centrada en 0)"
                : "Viridis continua"}
            </span>
          </div>
          <div
            className="map-colorbar-bar"
            style={{
              background:
                coloredPoints.palette === "diverging"
                  ? "linear-gradient(to right, #053061, #92c5de, #f7f7f7, #f4a582, #67001f)"
                  : `linear-gradient(to right, ${Array.from({ length: 12 }, (_, i) => interpolateViridis(i / 11)).join(", ")})`,
            }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>{coloredRange.minV.toFixed(2)}</span>
            <span>
              {coloredPoints.palette === "diverging"
                ? "0.00"
                : coloredRange.midV.toFixed(2)}
            </span>
            <span>
              {coloredRange.maxV.toFixed(2)}
              {coloredPoints.unit ? ` ${coloredPoints.unit}` : ""}
            </span>
          </div>
        </div>
      ) : null}

      {/* Categorical Vector & Layer Legend */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "0.55rem 1rem",
          marginBlockStart: "0.55rem",
          fontSize: "0.76rem",
          color: "var(--muted)",
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
          <span
            aria-hidden="true"
            style={{
              width: "16px",
              height: 0,
              borderTop: `2.2px dashed ${isSat ? "#eab308" : "var(--ink)"}`,
              display: "inline-block",
            }}
          />
          <span>Ventana formal W</span>
        </span>

        {irregularPolygons && irregularPolygons.length > 0 && polygonDisplayMode === "boundaries" ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "14px",
                height: "10px",
                border: `1.4px solid ${isSat ? "rgba(255,255,255,0.8)" : "var(--ink)"}`,
                display: "inline-block",
              }}
            />
            <span>Límites departamentales ({irregularPolygons.length})</span>
          </span>
        ) : null}

        {arealOverlay?.edges && arealOverlay.edges.length > 0 ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "16px",
                height: 0,
                borderTop: `2px solid ${isSat ? "#38bdf8" : "#0284c7"}`,
                display: "inline-block",
              }}
            />
            <span>
              {edgesLegendLabel ?? "Aristas de vecindad W"} ({arealOverlay.edges.length})
            </span>
          </span>
        ) : null}

        {coloredPoints?.highlightLabel ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "10px",
                height: "10px",
                borderRadius: "999px",
                background: "#facc15",
                border: "1.5px solid #0f172a",
                display: "inline-block",
              }}
            />
            <span>{coloredPoints.highlightLabel}</span>
          </span>
        ) : null}

        {arealOverlay?.sampleMasks && arealOverlay.sampleMasks.length > 0 ? (
          <>
            {[
              { lbl: "Máscara compacta", col: "#38bdf8", dash: "dashed" },
              { lbl: "Máscara mediana", col: "#f59e0b", dash: "solid" },
              { lbl: "Máscara extensa", col: "#f43f5e", dash: "solid" },
            ].map((mt) => (
              <span key={mt.lbl} style={{ display: "inline-flex", alignItems: "center", gap: "0.32rem" }}>
                <span
                  aria-hidden="true"
                  style={{
                    width: "12px",
                    height: "8px",
                    border: `1.8px ${mt.dash} ${mt.col}`,
                    display: "inline-block",
                  }}
                />
                <span>{mt.lbl}</span>
              </span>
            ))}
          </>
        ) : null}

        {arealOverlay?.anchorCell ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.32rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "10px",
                height: "10px",
                border: "2.2px solid #facc15",
                background: "rgba(250, 204, 21, 0.2)",
                display: "inline-block",
              }}
            />
            <span>Celda origen de choque: {arealOverlay.anchorCell.label}</span>
          </span>
        ) : null}

        {centrography && centrography.length > 0 ? (
          isSingleCentro ? (
            <>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <span
                  aria-hidden="true"
                  style={{
                    width: "10px",
                    height: "10px",
                    borderRadius: "999px",
                    background: "#d55e00",
                    display: "inline-block",
                  }}
                />
                <span>Media ({centrography[0].pattern})</span>
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <span
                  aria-hidden="true"
                  style={{
                    width: "8px",
                    height: "8px",
                    background: "#009e73",
                    transform: "rotate(45deg)",
                    display: "inline-block",
                  }}
                />
                <span>Mediana espacial</span>
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <span
                  aria-hidden="true"
                  style={{
                    width: "15px",
                    height: 0,
                    borderTop: "2.2px dashed #e69f00",
                    display: "inline-block",
                  }}
                />
                <span>
                  Círculo R_s ({centrography[0].std_distance_km.toFixed(1)} km)
                </span>
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <span
                  aria-hidden="true"
                  style={{
                    width: "15px",
                    height: 0,
                    borderTop: "2.4px solid #0072b2",
                    display: "inline-block",
                  }}
                />
                <span>Elipse SDE</span>
              </span>
            </>
          ) : (
            centrography.map((c, idx) => (
              <span
                key={c.pattern}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: "10px",
                    height: "10px",
                    borderRadius: "999px",
                    background:
                      PATTERN_COLORS[c.pattern] ??
                      CLUSTER_COLORS[idx % CLUSTER_COLORS.length],
                    display: "inline-block",
                  }}
                />
                <span>{c.pattern} (SDE)</span>
              </span>
            ))
          )
        ) : null}

        {propagationSummary ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "14px",
                height: 0,
                borderTop: `2.5px solid ${isSat ? "#eab308" : "var(--ink)"}`,
                display: "inline-block",
              }}
            />
            <span>Vector {propagationSummary}</span>
          </span>
        ) : null}

        {shiftSeries && shiftSeries.length > 0 ? (
          <>
            {shiftSeries.map((s) => (
              <span
                key={s.id}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: "10px",
                    height: "10px",
                    borderRadius: "999px",
                    background: s.color,
                    border: s.dashed ? "1.5px dashed var(--ink)" : undefined,
                    display: "inline-block",
                  }}
                />
                <span>{s.label}</span>
              </span>
            ))}
            {shiftArrowMode !== "none" ? (
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
                <span>→ Trayectoria ({shiftArrowMode === "from_first" ? "desde inicio" : "secuencial"})</span>
              </span>
            ) : null}
          </>
        ) : null}

        {extentEnvelopes
          ? extentEnvelopes.map((env) => {
            const st = ENVELOPE_STYLE[env.id] ?? { color: "#0072b2" };
            return (
              <span
                key={env.id}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: "16px",
                    height: 0,
                    borderTop: `2.5px ${st.dash ? "dashed" : "solid"} ${st.color}`,
                    display: "inline-block",
                  }}
                />
                <span>{env.label}</span>
              </span>
            );
          })
          : null}

        {genericPoints && genericPoints.length > 0 ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "9px",
                height: "9px",
                borderRadius: "999px",
                background: genericPointColor,
                display: "inline-block",
              }}
            />
            <span>{genericPointLabel}</span>
          </span>
        ) : null}

        {secondaryPoints && secondaryPoints.length > 0 ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "9px",
                height: "9px",
                borderRadius: "999px",
                background: secondaryPointColor,
                display: "inline-block",
              }}
            />
            <span>{secondaryPointLabel}</span>
          </span>
        ) : null}

        {clusterLegendItems.sorted.slice(0, 8).map((cid) => (
          <span
            key={cid}
            style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}
          >
            <span
              aria-hidden="true"
              style={{
                width: "9px",
                height: "9px",
                borderRadius: "999px",
                background:
                  CLUSTER_COLORS[Math.abs(cid) % CLUSTER_COLORS.length],
                display: "inline-block",
              }}
            />
            <span>
              {clusterPrefix.trim()} {cid}
            </span>
          </span>
        ))}
        {clusterLegendItems.sorted.length > 8 ? (
          <span className="badge-pill">
            +{clusterLegendItems.sorted.length - 8} clústeres más
          </span>
        ) : null}
        {clusterLegendItems.hasNoise ? (
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span
              aria-hidden="true"
              style={{
                width: "9px",
                height: "9px",
                borderRadius: "999px",
                background: "#94a3b8",
                display: "inline-block",
              }}
            />
            <span>Ruido / fondo</span>
          </span>
        ) : null}

        {dbscanAnimOverlay ? (
          <>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
              <span aria-hidden="true" style={{ width: "9px", height: "9px", borderRadius: "999px", border: "1.4px solid var(--muted)", display: "inline-block" }} />
              <span>Sin visitar</span>
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
              <span aria-hidden="true" style={{ width: "9px", height: "9px", borderRadius: "999px", background: "#0072b2", border: "1.5px solid #ffffff", boxShadow: "0 0 0 1px #0072b2", display: "inline-block" }} />
              <span>Núcleo (core)</span>
            </span>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
              <span aria-hidden="true" style={{ width: "8px", height: "8px", borderRadius: "999px", background: "#e69f00", opacity: 0.75, display: "inline-block" }} />
              <span>Borde</span>
            </span>
            {dbscanAnimOverlay.showCircles ? (
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
                <span aria-hidden="true" style={{ width: "11px", height: "11px", borderRadius: "999px", border: "1.5px solid #0072b2", background: "rgba(0,114,178,0.18)", display: "inline-block" }} />
                <span>Vecindad ε ({dbscanAnimOverlay.epsKm} km)</span>
              </span>
            ) : null}
          </>
        ) : null}

        {glmCells && glmCells.cells.length > 0 && glmCells.palette === "classification" ? (
          <>
            {[
              { lbl: "TP · Acierto positivo", col: "#009e73" },
              { lbl: "TN · Acierto negativo", col: "#56b4e9" },
              { lbl: "FP · Falsa alarma", col: "#e69f00" },
              { lbl: "FN · Omisión", col: "#d55e00" },
            ].map((it) => (
              <span
                key={it.lbl}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}
              >
                <span
                  aria-hidden="true"
                  style={{
                    width: "10px",
                    height: "10px",
                    borderRadius: "2px",
                    background: it.col,
                    display: "inline-block",
                  }}
                />
                <span>{it.lbl}</span>
              </span>
            ))}
          </>
        ) : null}

        {isSat ? (
          <span style={{ marginInlineStart: "auto" }}>
            Base: Esri World Imagery &amp; Reference (EPSG:9377)
          </span>
        ) : null}
      </div>

      <div className="map-readout tnum">{cursorInfo}</div>
    </div>
  );
}
