import { useId, useMemo, useRef, useState } from "react";
import { scaleLinear } from "d3-scale";
import { area as d3Area, line as d3Line } from "d3-shape";
import { Download } from "lucide-react";
import type { BasemapData, RipleyDualCurve } from "../../types/api";

interface RipleyDualChartProps {
  title: string;
  curve: RipleyDualCurve | null;
  patternPoints: Array<[number, number]> | null;
  basemap: BasemapData | null;
  bboxKm?: [number, number, number, number] | null;
  datasetLabel: string;
  yLabel: string;
  xLabel?: string;
  centerByR?: boolean;
  referenceHorizontal?: number | null;
  rMaxKm?: number | null;
  decimals?: number;
  unitSuffix?: string;
  filename?: string;
}

function ringsToPath(
  rings: number[][][],
  sx: (x: number) => number,
  sy: (y: number) => number
): string {
  return rings
    .map((ring) =>
      ring
        .map(
          ([x, y], i) =>
            `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(y).toFixed(1)}`
        )
        .join(" ")
    )
    .join(" ");
}

export function RipleyDualChart({
  title,
  curve,
  patternPoints,
  basemap,
  bboxKm = null,
  datasetLabel,
  yLabel,
  xLabel = "Distancia d (km)",
  centerByR = false,
  referenceHorizontal = null,
  rMaxKm = null,
  decimals = 3,
  unitSuffix = "",
  filename = "ripley_dual.svg",
}: RipleyDualChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const leftTitleId = useId();
  const rightTitleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const leftW = 660;
  const leftH = 335;
  const margin = { top: 24, right: 20, bottom: 48, left: 66 };
  const innerW = leftW - margin.left - margin.right;
  const innerH = leftH - margin.top - margin.bottom;

  const { slicedSupport, obsVals, medVals, loVals, hiVals, simPathsData } =
    useMemo(() => {
      if (!curve || !curve.support_km.length) {
        return {
          slicedSupport: [] as number[],
          obsVals: [] as number[],
          medVals: [] as number[],
          loVals: [] as number[],
          hiVals: [] as number[],
          simPathsData: [] as number[][],
        };
      }
      const indices: number[] = [];
      for (let i = 0; i < curve.support_km.length; i++) {
        if (rMaxKm === null || curve.support_km[i] <= rMaxKm + 1e-6) {
          indices.push(i);
        }
      }
      const sup = indices.map((i) => curve.support_km[i]);
      const shift = (i: number) => (centerByR ? curve.support_km[i] : 0);
      return {
        slicedSupport: sup,
        obsVals: indices.map((i) => curve.obs[i] - shift(i)),
        medVals: indices.map((i) => curve.median[i] - shift(i)),
        loVals: indices.map((i) => curve.lo[i] - shift(i)),
        hiVals: indices.map((i) => curve.hi[i] - shift(i)),
        simPathsData: (curve.simulations ?? []).map((row) =>
          indices.map((i) => (row[i] ?? 0) - shift(i))
        ),
      };
    }, [curve, rMaxKm, centerByR]);

  const { xScale, yScale } = useMemo(() => {
    const xMin = slicedSupport.length ? Math.min(0, slicedSupport[0]) : 0;
    const xMax = slicedSupport.length
      ? slicedSupport[slicedSupport.length - 1]
      : 30;

    const yNums: number[] = [...obsVals, ...medVals, ...loVals, ...hiVals];
    if (referenceHorizontal !== null) yNums.push(referenceHorizontal);
    let yMin = yNums.length ? Math.min(...yNums) : 0;
    let yMax = yNums.length ? Math.max(...yNums) : 1;
    if (Math.abs(yMax - yMin) < 1e-9) {
      yMin -= 0.1;
      yMax += 0.1;
    }
    const pad = (yMax - yMin) * 0.06;
    return {
      xScale: scaleLinear().domain([xMin, xMax]).range([0, innerW]),
      yScale: scaleLinear()
        .domain([yMin - pad, yMax + pad])
        .nice()
        .range([innerH, 0]),
    };
  }, [slicedSupport, obsVals, medVals, loVals, hiVals, referenceHorizontal, innerW, innerH]);

  const { envAreaPath, obsPath, medPath, simPaths } = useMemo(() => {
    if (!slicedSupport.length) {
      return { envAreaPath: "", obsPath: "", medPath: "", simPaths: [] as string[] };
    }
    const ptsIdx = slicedSupport.map((_, idx) => idx);
    const makeLine = (vals: number[]) =>
      d3Line<number>()
        .x((i) => xScale(slicedSupport[i]))
        .y((i) => yScale(vals[i] ?? 0))(ptsIdx) ?? "";

    const envArea =
      d3Area<number>()
        .x((i) => xScale(slicedSupport[i]))
        .y0((i) => yScale(loVals[i] ?? 0))
        .y1((i) => yScale(hiVals[i] ?? 0))(ptsIdx) ?? "";

    return {
      envAreaPath: envArea,
      obsPath: makeLine(obsVals),
      medPath: makeLine(medVals),
      simPaths: simPathsData.map((row) => makeLine(row)),
    };
  }, [slicedSupport, obsVals, medVals, loVals, hiVals, simPathsData, xScale, yScale]);

  // Right-hand "Pattern" scatter panel geometry
  const rightW = 360;
  const rightH = 335;
  const rPad = 24;
  const scatterGeom = useMemo(() => {
    const b = basemap?.view_bounds_km ?? [4430, 1940, 5025, 2660];
    const [bxmin, bymin, bxmax, bymax] = b;
    const spanX = Math.max(bxmax - bxmin, 1);
    const spanY = Math.max(bymax - bymin, 1);
    const availW = rightW - rPad * 2;
    const availH = rightH - rPad * 2;
    const scale = Math.min(availW / spanX, availH / spanY);
    const drawW = spanX * scale;
    const drawH = spanY * scale;
    const offX = (rightW - drawW) / 2;
    const offY = (rightH - drawH) / 2;
    const sx = (x: number) => offX + (x - bxmin) * scale;
    const sy = (y: number) => offY + (bymax - y) * scale;
    const winPath = basemap?.window_w?.rings
      ? ringsToPath(basemap.window_w.rings, sx, sy)
      : "";
    const pts = (patternPoints ?? []).map(([x, y]) => ({
      cx: sx(x),
      cy: sy(y),
    }));
    const bboxRect = bboxKm
      ? {
          x: sx(bboxKm[0]),
          y: sy(bboxKm[3]),
          w: Math.max(1, sx(bboxKm[2]) - sx(bboxKm[0])),
          h: Math.max(1, sy(bboxKm[1]) - sy(bboxKm[3])),
        }
      : null;
    return { winPath, pts, bboxRect };
  }, [basemap, patternPoints, bboxKm]);

  const fmtVal = (v: number | undefined) => {
    if (typeof v !== "number" || !Number.isFinite(v)) return "—";
    if (Math.abs(v) >= 1000) {
      return v.toLocaleString("es-CO", { maximumFractionDigits: 1 });
    }
    return v.toFixed(decimals);
  };

  const handleMouseMove = (evt: React.MouseEvent<SVGRectElement>) => {
    if (!slicedSupport.length) return;
    const rect = evt.currentTarget.getBoundingClientRect();
    const relX = ((evt.clientX - rect.left) / rect.width) * innerW;
    const targetD = xScale.invert(relX);
    let best = 0;
    let bestDist = Infinity;
    for (let i = 0; i < slicedSupport.length; i++) {
      const dist = Math.abs(slicedSupport[i] - targetD);
      if (dist < bestDist) {
        bestDist = dist;
        best = i;
      }
    }
    setHoverIdx(best);
  };

  const downloadSvg = () => {
    const svg = svgRef.current;
    if (!svg) return;
    const blob = new Blob([svg.outerHTML], {
      type: "image/svg+xml;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const xTicks = xScale.ticks(6);
  const yTicks = yScale.ticks(5);
  const nSims = simPaths.length;
  const domainLabel =
    curve?.domain === "bbox" ? "Caja delimitadora (pointpats)" : "Ventana formal W";

  if (!curve || !slicedSupport.length) {
    return (
      <div className="card">
        <h3>{title}</h3>
        <p className="kpi-note">Cargando simulaciones de Ripley...</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="table-header-bar">
        <div>
          <h3 style={{ margin: 0 }}>{title}</h3>
          <p className="kpi-note" style={{ margin: "0.15rem 0 0" }}>
            Vista dual estilo mentor: función empírica con {nSims} trayectorias
            simuladas CSR ({domainLabel}) junto al patrón de dispersión evaluado
            (n = {(patternPoints?.length ?? 0).toLocaleString("es-CO")} pts).
          </p>
        </div>
        <button type="button" className="btn" onClick={downloadSvg}>
          <Download size={14} aria-hidden="true" />
          <span>Exportar SVG</span>
        </button>
      </div>

      <div className="panel-grid-dual" style={{ marginBlockStart: "0.7rem" }}>
        {/* Left panel: Ripley function with stacked black simulations + cyan median + red observed */}
        <div>
          <svg
            ref={svgRef}
            viewBox={`0 0 ${leftW} ${leftH}`}
            role="img"
            aria-labelledby={leftTitleId}
            style={{
              display: "block",
              inlineSize: "100%",
              blockSize: "auto",
              background: "var(--surface)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <title id={leftTitleId}>{title}</title>
            <g transform={`translate(${margin.left},${margin.top})`}>
              {yTicks.map((t) => (
                <g key={t} transform={`translate(0,${yScale(t)})`}>
                  <line
                    x1={0}
                    x2={innerW}
                    stroke="var(--border)"
                    strokeDasharray="2 3"
                  />
                  <text
                    x={-8}
                    dy="0.32em"
                    textAnchor="end"
                    fill="var(--muted)"
                    fontSize={10.5}
                    fontFamily="var(--font-mono)"
                  >
                    {fmtVal(t)}
                  </text>
                </g>
              ))}

              {xTicks.map((t) => (
                <g key={t} transform={`translate(${xScale(t)},${innerH})`}>
                  <line y1={0} y2={5} stroke="var(--muted)" />
                  <text
                    y={18}
                    textAnchor="middle"
                    fill="var(--muted)"
                    fontSize={10.5}
                    fontFamily="var(--font-mono)"
                  >
                    {t}
                  </text>
                </g>
              ))}

              <line
                x1={0}
                y1={innerH}
                x2={innerW}
                y2={innerH}
                stroke="var(--ink)"
                strokeWidth={1.1}
              />
              <line
                x1={0}
                y1={0}
                x2={0}
                y2={innerH}
                stroke="var(--ink)"
                strokeWidth={1.1}
              />

              {referenceHorizontal !== null ? (
                <line
                  x1={0}
                  x2={innerW}
                  y1={yScale(referenceHorizontal)}
                  y2={yScale(referenceHorizontal)}
                  stroke="var(--muted)"
                  strokeWidth={1}
                  strokeDasharray="4 4"
                />
              ) : null}

              {/* Subtle envelope backing + all M individual CSR trajectories */}
              {envAreaPath ? (
                <path d={envAreaPath} fill="var(--ink)" fillOpacity={0.05} />
              ) : null}

              {simPaths.map((d, idx) => (
                <path
                  key={idx}
                  d={d}
                  fill="none"
                  stroke="var(--ink)"
                  strokeWidth={1.15}
                  strokeOpacity={0.08}
                />
              ))}

              {/* Median CSR simulation in cyan */}
              {medPath ? (
                <path
                  d={medPath}
                  fill="none"
                  stroke="#06b6d4"
                  strokeWidth={2.3}
                />
              ) : null}

              {/* Observed curve in red */}
              {obsPath ? (
                <path
                  d={obsPath}
                  fill="none"
                  stroke="#ef4444"
                  strokeWidth={2.5}
                />
              ) : null}

              {hoverIdx !== null ? (
                <g>
                  <line
                    x1={xScale(slicedSupport[hoverIdx])}
                    x2={xScale(slicedSupport[hoverIdx])}
                    y1={0}
                    y2={innerH}
                    stroke="var(--accent)"
                    strokeDasharray="3 3"
                  />
                  <circle
                    cx={xScale(slicedSupport[hoverIdx])}
                    cy={yScale(medVals[hoverIdx] ?? 0)}
                    r={3.5}
                    fill="#06b6d4"
                    stroke="var(--surface)"
                    strokeWidth={1.2}
                  />
                  <circle
                    cx={xScale(slicedSupport[hoverIdx])}
                    cy={yScale(obsVals[hoverIdx] ?? 0)}
                    r={4}
                    fill="#ef4444"
                    stroke="var(--surface)"
                    strokeWidth={1.4}
                  />
                </g>
              ) : null}

              <rect
                x={0}
                y={0}
                width={innerW}
                height={innerH}
                fill="transparent"
                onMouseMove={handleMouseMove}
                onMouseLeave={() => setHoverIdx(null)}
              />

              <text
                x={innerW / 2}
                y={innerH + 38}
                textAnchor="middle"
                fill="var(--ink)"
                fontSize={11.5}
              >
                {xLabel}
              </text>
              <text
                transform="rotate(-90)"
                x={-innerH / 2}
                y={-50}
                textAnchor="middle"
                fill="var(--ink)"
                fontSize={11.5}
              >
                {yLabel}
              </text>
            </g>
          </svg>
        </div>

        {/* Right panel: Spatial dispersion "Pattern" matching mentor dual layout */}
        <div>
          <svg
            viewBox={`0 0 ${rightW} ${rightH}`}
            role="img"
            aria-labelledby={rightTitleId}
            style={{
              display: "block",
              inlineSize: "100%",
              blockSize: "auto",
              background: "var(--surface)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
            }}
          >
            <title id={rightTitleId}>Patrón espacial ({datasetLabel})</title>
            <text
              x={rightW / 2}
              y={17}
              textAnchor="middle"
              fontSize={12}
              fontWeight={600}
              fill="var(--ink)"
            >
              Patrón ({datasetLabel})
            </text>
            {scatterGeom.winPath ? (
              <path
                d={scatterGeom.winPath}
                fill="var(--surface-alt)"
                fillOpacity={0.45}
                stroke="var(--muted)"
                strokeWidth={1.1}
                strokeDasharray="4 3"
              />
            ) : null}
            {curve.domain === "bbox" && scatterGeom.bboxRect ? (
              <rect
                x={scatterGeom.bboxRect.x}
                y={scatterGeom.bboxRect.y}
                width={scatterGeom.bboxRect.w}
                height={scatterGeom.bboxRect.h}
                fill="none"
                stroke="#f97316"
                strokeWidth={1.2}
                strokeDasharray="5 3"
              />
            ) : null}
            {scatterGeom.pts.map((pt, i) => (
              <circle
                key={i}
                cx={pt.cx}
                cy={pt.cy}
                r={2.1}
                fill="#1f77b4"
                fillOpacity={0.68}
              />
            ))}
            <text
              x={rightW / 2}
              y={rightH - 6}
              textAnchor="middle"
              fontSize={10}
              fill="var(--muted)"
              fontFamily="var(--font-mono)"
            >
              n = {(patternPoints?.length ?? 0).toLocaleString("es-CO")} · {domainLabel}
            </text>
          </svg>
        </div>
      </div>

      <div className="map-readout tnum">
        <div className="chart-legend-row">
          <span className="chart-legend-item" style={{ color: "#ef4444", fontWeight: 600 }}>
            <i style={{ background: "#ef4444", height: 3 }} />
            <span>Observado ({datasetLabel})</span>
          </span>
          <span className="chart-legend-item" style={{ color: "#06b6d4", fontWeight: 600 }}>
            <i style={{ background: "#06b6d4", height: 2.5 }} />
            <span>Mediana CSR</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "var(--ink)", opacity: 0.35, height: 8, width: 14 }} />
            <span>Banda CSR (n = {nSims})</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "transparent", height: 0, borderTop: "1.5px dashed var(--muted)" }} />
            <span>Referencia L(d)−d = 0</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "transparent", height: 0, borderTop: "1.5px dashed var(--muted)" }} />
            <span>Ventana W (mapa)</span>
          </span>
          {curve.domain === "bbox" ? (
            <span className="chart-legend-item">
              <i style={{ background: "transparent", height: 0, borderTop: "1.5px dashed #f97316" }} />
              <span>Rectángulo envolvente (mapa)</span>
            </span>
          ) : null}
        </div>
        <div>
          {hoverIdx !== null
            ? `d = ${slicedSupport[hoverIdx].toFixed(1)} km · Obs = ${fmtVal(
                obsVals[hoverIdx]
              )}${unitSuffix} · Mediana CSR = ${fmtVal(
                medVals[hoverIdx]
              )}${unitSuffix} · Banda = [${fmtVal(loVals[hoverIdx])}, ${fmtVal(
                hiVals[hoverIdx]
              )}]`
            : "Desplace el cursor sobre la curva izquierda para leer valores exactos"}
        </div>
      </div>
    </div>
  );
}
