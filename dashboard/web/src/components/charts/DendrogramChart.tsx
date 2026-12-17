import { useId } from "react";
import type { MentorRegionalizationResponse } from "../../types/api";

type RegPattern = MentorRegionalizationResponse["patterns"][string];

interface DendrogramChartProps {
  title: string;
  dendrogram: RegPattern["dendrogram"];
  cophenetic: RegPattern["cophenetic"];
}

export function DendrogramChart({
  title,
  dendrogram,
  cophenetic,
}: DendrogramChartProps) {
  const titleId = useId();
  const cophId = useId();

  const width = 560;
  const height = 280;
  const pad = { top: 18, right: 20, bottom: 32, left: 56 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const maxX = Math.max(
    10,
    ...dendrogram.icoord.flat(),
    dendrogram.p_leaves * 10
  );
  const maxY = Math.max(
    1,
    dendrogram.cut_height_k4 * 1.15,
    ...dendrogram.dcoord.flat()
  );

  const sx = (x: number) => pad.left + (x / maxX) * plotW;
  const sy = (y: number) => pad.top + plotH - (y / maxY) * plotH;

  const yTicks = Array.from({ length: 5 }, (_, i) => (maxY * i) / 4);
  const cutY = sy(dendrogram.cut_height_k4);

  const maxCoph = 1.0;

  return (
    <div className="panel-grid-2">
      <div className="card">
        <h3>{title}</h3>
        <p className="kpi-note" style={{ marginBlockEnd: "0.5rem" }}>
          Submuestra estratificada (n = {dendrogram.n_subsample.toLocaleString("es-CO")}; p ={" "}
          {dendrogram.p_leaves} ramas superiores). Corte a K = 4 en h ={" "}
          {dendrogram.cut_height_k4.toFixed(2)}.
        </p>
        <svg
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-labelledby={titleId}
          style={{ width: "100%", height: "auto", display: "block" }}
        >
          <title id={titleId}>{title}</title>

          {yTicks.map((yt, idx) => (
            <g key={idx}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={sy(yt)}
                y2={sy(yt)}
                stroke="var(--border)"
                strokeDasharray="3 3"
              />
              <text
                x={pad.left - 8}
                y={sy(yt) + 4}
                textAnchor="end"
                fontSize={10}
                fill="var(--muted)"
              >
                {yt.toFixed(1)}
              </text>
            </g>
          ))}

          {dendrogram.icoord.map((xs, idx) => {
            const ys = dendrogram.dcoord[idx];
            if (!xs || !ys || xs.length < 4 || ys.length < 4) return null;
            const d = `M${sx(xs[0]).toFixed(2)},${sy(ys[0]).toFixed(2)} L${sx(
              xs[1]
            ).toFixed(2)},${sy(ys[1]).toFixed(2)} L${sx(xs[2]).toFixed(
              2
            )},${sy(ys[2]).toFixed(2)} L${sx(xs[3]).toFixed(2)},${sy(
              ys[3]
            ).toFixed(2)}`;
            const belowCut = ys[1] <= dendrogram.cut_height_k4;
            return (
              <path
                key={idx}
                d={d}
                fill="none"
                stroke={belowCut ? "var(--accent)" : "var(--ink)"}
                strokeWidth={1.6}
                strokeOpacity={0.85}
              />
            );
          })}

          <line
            x1={pad.left}
            x2={width - pad.right}
            y1={cutY}
            y2={cutY}
            stroke="#d55e00"
            strokeWidth={1.6}
            strokeDasharray="6 4"
          />
          <text
            x={width - pad.right - 4}
            y={Math.max(pad.top + 12, cutY - 5)}
            textAnchor="end"
            fontSize={10.5}
            fontWeight={600}
            fill="#d55e00"
          >
            Corte K = 4 (h = {dendrogram.cut_height_k4.toFixed(1)})
          </text>

          <line
            x1={pad.left}
            x2={pad.left}
            y1={pad.top}
            y2={height - pad.bottom}
            stroke="var(--ink)"
            strokeWidth={1}
          />
          <line
            x1={pad.left}
            x2={width - pad.right}
            y1={height - pad.bottom}
            y2={height - pad.bottom}
            stroke="var(--ink)"
            strokeWidth={1}
          />
          <text
            x={pad.left + plotW / 2}
            y={height - 8}
            textAnchor="middle"
            fontSize={11}
            fill="var(--muted)"
          >
            Ramas truncadas (p = {dendrogram.p_leaves})
          </text>
          <text
            x={16}
            y={pad.top + plotH / 2}
            textAnchor="middle"
            fontSize={11}
            fill="var(--muted)"
            transform={`rotate(-90 16 ${pad.top + plotH / 2})`}
          >
            Distancia de fusión (Ward)
          </text>
        </svg>
        <div className="chart-legend-row" style={{ marginBlockStart: "0.45rem" }}>
          <span className="chart-legend-item">
            <i style={{ background: "var(--accent)", height: 3 }} />
            <span>Ramas ≤ umbral de corte (K = 4)</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "var(--ink)", height: 3 }} />
            <span>Uniones superiores (&gt; corte)</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "#d55e00", height: 0, borderTop: "2px dashed #d55e00" }} />
            <span>Corte horizontal K = 4</span>
          </span>
        </div>
      </div>

      <div className="card">
        <h3>Correlación cofenética por método de enlace</h3>
        <p className="kpi-note" style={{ marginBlockEnd: "0.5rem" }}>
          Fidelidad entre las distancias del dendrograma y la matriz multivariada
          estandarizada (valores próximos a 1 indican menor distorsión ultramétrica).
        </p>
        <svg
          viewBox={`0 0 460 ${Math.max(160, 26 + cophenetic.length * 44 + 34)}`}
          role="img"
          aria-labelledby={cophId}
          style={{ width: "100%", height: "auto", display: "block" }}
        >
          <title id={cophId}>Correlación cofenética por método de enlace</title>
          {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
            const gx = 150 + frac * 240;
            const bottomY = 26 + cophenetic.length * 44;
            return (
              <g key={frac}>
                <line
                  x1={gx}
                  x2={gx}
                  y1={20}
                  y2={bottomY}
                  stroke="var(--border)"
                  strokeDasharray="3 3"
                />
                <text
                  x={gx}
                  y={bottomY + 14}
                  textAnchor="middle"
                  fontSize={10}
                  fill="var(--muted)"
                  fontFamily="var(--font-mono)"
                >
                  {(frac * maxCoph).toFixed(2)}
                </text>
              </g>
            );
          })}
          {cophenetic.map((item, idx) => {
            const y = 26 + idx * 44;
            const barW = Math.max(2, (item.cophenetic_r / maxCoph) * 240);
            const isWard = item.method.toLowerCase().includes("ward");
            return (
              <g key={item.method}>
                <text
                  x={140}
                  y={y + 16}
                  textAnchor="end"
                  fontSize={11.5}
                  fontWeight={isWard ? 700 : 500}
                  fill="var(--ink)"
                >
                  {item.method}
                </text>
                <rect
                  x={150}
                  y={y + 2}
                  width={240}
                  height={20}
                  rx={4}
                  fill="var(--surface-alt)"
                  stroke="var(--border)"
                />
                <rect
                  x={150}
                  y={y + 2}
                  width={barW}
                  height={20}
                  rx={4}
                  fill={isWard ? "#d55e00" : "var(--accent)"}
                  fillOpacity={0.85}
                />
                <text
                  x={398}
                  y={y + 16}
                  fontSize={12}
                  fontWeight={600}
                  fill="var(--ink)"
                >
                  {item.cophenetic_r.toFixed(3)}
                </text>
              </g>
            );
          })}
          <text
            x={270}
            y={26 + cophenetic.length * 44 + 30}
            textAnchor="middle"
            fontSize={10.5}
            fill="var(--muted)"
          >
            Correlación cofenética (r)
          </text>
        </svg>
        <div className="chart-legend-row" style={{ marginBlockStart: "0.45rem" }}>
          <span className="chart-legend-item">
            <i style={{ background: "#d55e00", height: 8, width: 12 }} />
            <span>Método seleccionado (Ward)</span>
          </span>
          <span className="chart-legend-item">
            <i style={{ background: "var(--accent)", height: 8, width: 12 }} />
            <span>Otros métodos de enlace</span>
          </span>
        </div>
      </div>
    </div>
  );
}
