import { useId, useMemo, useRef, useState } from "react";
import { scaleLinear } from "d3-scale";
import { area as d3Area, line as d3Line } from "d3-shape";
import { Download } from "lucide-react";

export interface EnvelopeSeriesPoint {
  r_km: number;
  obs: number | null;
  theo: number | null;
  lo: number | null;
  hi: number | null;
}

interface EnvelopeCurveChartProps {
  title: string;
  yLabel: string;
  xLabel?: string;
  points: EnvelopeSeriesPoint[];
  centerByR?: boolean;
  referenceHorizontal?: number | null;
  unitSuffix?: string;
  decimals?: number;
  filename?: string;
}

export function EnvelopeCurveChart({
  title,
  yLabel,
  xLabel = "Distancia r (km)",
  points,
  centerByR = false,
  referenceHorizontal = null,
  unitSuffix = "",
  decimals = 2,
  filename = "curva_espacial.svg",
}: EnvelopeCurveChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  const width = 680;
  const height = 340;
  const margin = { top: 22, right: 24, bottom: 46, left: 66 };
  const innerW = width - margin.left - margin.right;
  const innerH = height - margin.top - margin.bottom;

  const transformed = useMemo(() => {
    return points
      .map((p) => {
        const shift = centerByR ? p.r_km : 0;
        return {
          r_km: p.r_km,
          obs: p.obs !== null && Number.isFinite(p.obs) ? p.obs - shift : null,
          theo:
            p.theo !== null && Number.isFinite(p.theo) ? p.theo - shift : null,
          lo: p.lo !== null && Number.isFinite(p.lo) ? p.lo - shift : null,
          hi: p.hi !== null && Number.isFinite(p.hi) ? p.hi - shift : null,
        };
      })
      .filter((p) => Number.isFinite(p.r_km));
  }, [points, centerByR]);

  const { xScale, yScale, hasEnvelope } = useMemo(() => {
    const rVals = transformed.map((p) => p.r_km);
    const xMin = rVals.length ? Math.min(...rVals) : 0;
    const xMax = rVals.length ? Math.max(...rVals) : 120;

    const yNums: number[] = [];
    let envFound = false;
    for (const p of transformed) {
      if (p.obs !== null) yNums.push(p.obs);
      if (p.theo !== null) yNums.push(p.theo);
      if (p.lo !== null && p.hi !== null) {
        yNums.push(p.lo, p.hi);
        envFound = true;
      }
    }
    if (referenceHorizontal !== null) yNums.push(referenceHorizontal);
    let yMin = yNums.length ? Math.min(...yNums) : 0;
    let yMax = yNums.length ? Math.max(...yNums) : 1;
    if (Math.abs(yMax - yMin) < 1e-9) {
      yMin -= 1;
      yMax += 1;
    }
    const pad = (yMax - yMin) * 0.08;
    return {
      xScale: scaleLinear().domain([xMin, xMax]).range([0, innerW]),
      yScale: scaleLinear()
        .domain([yMin - pad, yMax + pad])
        .nice()
        .range([innerH, 0]),
      hasEnvelope: envFound,
    };
  }, [transformed, innerW, innerH, referenceHorizontal]);

  const obsPath = useMemo(() => {
    const gen = d3Line<(typeof transformed)[number]>()
      .defined((d) => d.obs !== null)
      .x((d) => xScale(d.r_km))
      .y((d) => yScale(d.obs as number));
    return gen(transformed) ?? "";
  }, [transformed, xScale, yScale]);

  const theoPath = useMemo(() => {
    const gen = d3Line<(typeof transformed)[number]>()
      .defined((d) => d.theo !== null)
      .x((d) => xScale(d.r_km))
      .y((d) => yScale(d.theo as number));
    return gen(transformed) ?? "";
  }, [transformed, xScale, yScale]);

  const envPath = useMemo(() => {
    if (!hasEnvelope) return "";
    const gen = d3Area<(typeof transformed)[number]>()
      .defined((d) => d.lo !== null && d.hi !== null)
      .x((d) => xScale(d.r_km))
      .y0((d) => yScale(d.lo as number))
      .y1((d) => yScale(d.hi as number));
    return gen(transformed) ?? "";
  }, [transformed, xScale, yScale, hasEnvelope]);

  const fmtVal = (v: number | null) => {
    if (v === null) return "—";
    if (Math.abs(v) >= 1000) return v.toLocaleString("es-CO", { maximumFractionDigits: 1 });
    return v.toFixed(decimals);
  };

  const activePt = hoverIdx !== null ? transformed[hoverIdx] : null;

  const handleMouseMove = (evt: React.MouseEvent<SVGRectElement>) => {
    if (!transformed.length) return;
    const rect = evt.currentTarget.getBoundingClientRect();
    const relX = ((evt.clientX - rect.left) / rect.width) * innerW;
    const targetR = xScale.invert(relX);
    let best = 0;
    let bestDist = Infinity;
    for (let i = 0; i < transformed.length; i++) {
      const dist = Math.abs(transformed[i].r_km - targetR);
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

  return (
    <div className="card">
      <div className="table-header-bar">
        <h3 style={{ margin: 0 }}>{title}</h3>
        <button type="button" className="btn" onClick={downloadSvg}>
          <Download size={14} aria-hidden="true" />
          <span>Exportar SVG</span>
        </button>
      </div>

      <svg
        ref={svgRef}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby={titleId}
        style={{
          display: "block",
          inlineSize: "100%",
          blockSize: "auto",
          background: "var(--surface)",
        }}
      >
        <title id={titleId}>{title}</title>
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
                fontSize={11}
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
                fontSize={11}
                fontFamily="var(--font-mono)"
              >
                {t}
              </text>
            </g>
          ))}

          <line x1={0} y1={innerH} x2={innerW} y2={innerH} stroke="var(--muted)" />
          <line x1={0} y1={0} x2={0} y2={innerH} stroke="var(--muted)" />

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

          {hasEnvelope && envPath ? (
            <path d={envPath} fill="var(--oi-sky)" fillOpacity={0.24} />
          ) : null}

          {theoPath ? (
            <path
              d={theoPath}
              fill="none"
              stroke="var(--muted)"
              strokeWidth={1.6}
              strokeDasharray="6 4"
            />
          ) : null}

          {obsPath ? (
            <path
              d={obsPath}
              fill="none"
              stroke="var(--oi-blue)"
              strokeWidth={2.2}
            />
          ) : null}

          {activePt ? (
            <g>
              <line
                x1={xScale(activePt.r_km)}
                x2={xScale(activePt.r_km)}
                y1={0}
                y2={innerH}
                stroke="var(--accent)"
                strokeDasharray="3 3"
              />
              {activePt.obs !== null ? (
                <circle
                  cx={xScale(activePt.r_km)}
                  cy={yScale(activePt.obs)}
                  r={4}
                  fill="var(--oi-blue)"
                  stroke="var(--surface)"
                  strokeWidth={1.5}
                />
              ) : null}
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
            fontSize={12}
          >
            {xLabel}
          </text>
          <text
            transform="rotate(-90)"
            x={-innerH / 2}
            y={-50}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={12}
          >
            {yLabel}
          </text>
        </g>
      </svg>

      <div className="map-readout">
        <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap" }}>
          <span style={{ color: "var(--oi-blue)", fontWeight: 600 }}>
            — Observado
          </span>
          <span style={{ color: "var(--muted)" }}>- - Teórico nulo</span>
          {hasEnvelope ? (
            <span style={{ color: "var(--oi-blue)" }}>
              ■ Envolvente Monte Carlo CSR
            </span>
          ) : null}
        </div>
        <div className="tnum">
          {activePt
            ? `r = ${activePt.r_km.toFixed(1)} km · Obs = ${fmtVal(activePt.obs)}${unitSuffix ? ` ${unitSuffix}` : ""} · Teo = ${fmtVal(activePt.theo)}${hasEnvelope ? ` · Env = [${fmtVal(activePt.lo)}, ${fmtVal(activePt.hi)}]` : ""}`
            : "Desplace el cursor sobre la curva para leer valores exactos"}
        </div>
      </div>
    </div>
  );
}
