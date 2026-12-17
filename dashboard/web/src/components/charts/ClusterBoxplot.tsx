import { useId } from "react";
import type { FiveNumStats } from "../../types/api";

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

interface ClusterBoxplotItem {
  cluster_id: number;
  n_points: number;
  stats: FiveNumStats;
}

interface ClusterBoxplotProps {
  title: string;
  variableLabel: string;
  unit: string;
  clusters: ClusterBoxplotItem[];
  decimals?: number;
}

export function ClusterBoxplot({
  title,
  variableLabel,
  unit,
  clusters,
  decimals = 1,
}: ClusterBoxplotProps) {
  const titleId = useId();
  if (!clusters || clusters.length === 0) return null;

  const rowH = 34;
  const pad = { top: 20, right: 24, bottom: 38, left: 108 };
  const width = 540;
  const plotW = width - pad.left - pad.right;
  const plotH = clusters.length * rowH;
  const height = pad.top + plotH + pad.bottom;

  const minVal = Math.min(...clusters.map((c) => c.stats.min));
  const maxVal = Math.max(...clusters.map((c) => c.stats.max), minVal + 1);
  const sx = (v: number) =>
    pad.left + ((v - minVal) / Math.max(1e-6, maxVal - minVal)) * plotW;

  const ticks = Array.from(
    { length: 5 },
    (_, i) => minVal + (i * (maxVal - minVal)) / 4
  );

  return (
    <div className="card">
      <h3>{title}</h3>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>

        {ticks.map((tk, idx) => (
          <g key={idx}>
            <line
              x1={sx(tk)}
              x2={sx(tk)}
              y1={pad.top}
              y2={pad.top + plotH}
              stroke="var(--border)"
              strokeDasharray="3 3"
            />
            <text
              x={sx(tk)}
              y={pad.top + plotH + 14}
              textAnchor="middle"
              fontSize={10}
              fill="var(--muted)"
            >
              {tk.toFixed(decimals)}
            </text>
          </g>
        ))}

        {clusters.map((c, idx) => {
          const cy = pad.top + idx * rowH + rowH / 2;
          const col =
            CLUSTER_COLORS[Math.abs(c.cluster_id) % CLUSTER_COLORS.length];
          const xMin = sx(c.stats.min);
          const xQ25 = sx(c.stats.q25);
          const xMed = sx(c.stats.median);
          const xQ75 = sx(c.stats.q75);
          const xMax = sx(c.stats.max);
          const xMean = sx(c.stats.mean);
          return (
            <g key={c.cluster_id}>
              <text
                x={pad.left - 8}
                y={cy + 4}
                textAnchor="end"
                fontSize={11}
                fill="var(--ink)"
              >
                C{c.cluster_id} (n={c.n_points})
              </text>
              <line
                x1={xMin}
                x2={xMax}
                y1={cy}
                y2={cy}
                stroke={col}
                strokeWidth={1.6}
              />
              <line
                x1={xMin}
                x2={xMin}
                y1={cy - 5}
                y2={cy + 5}
                stroke={col}
                strokeWidth={1.6}
              />
              <line
                x1={xMax}
                x2={xMax}
                y1={cy - 5}
                y2={cy + 5}
                stroke={col}
                strokeWidth={1.6}
              />
              <rect
                x={xQ25}
                y={cy - 8}
                width={Math.max(2, xQ75 - xQ25)}
                height={16}
                rx={2}
                fill={col}
                fillOpacity={0.28}
                stroke={col}
                strokeWidth={1.6}
              />
              <line
                x1={xMed}
                x2={xMed}
                y1={cy - 8}
                y2={cy + 8}
                stroke="var(--ink)"
                strokeWidth={2}
              />
              <polygon
                points={`${xMean},${cy - 5} ${xMean + 4.5},${cy} ${xMean},${
                  cy + 5
                } ${xMean - 4.5},${cy}`}
                fill="#d55e00"
                stroke="#ffffff"
                strokeWidth={0.8}
              />
            </g>
          );
        })}

        <line
          x1={pad.left}
          x2={width - pad.right}
          y1={pad.top + plotH}
          y2={pad.top + plotH}
          stroke="var(--ink)"
          strokeWidth={1}
        />

        <text
          x={pad.left + plotW / 2}
          y={height - 6}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
        >
          {variableLabel} ({unit})
        </text>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "var(--surface-alt)", border: "1.5px solid var(--oi-blue)", width: 14, height: 9 }} />
          <span>Caja Q₂₅–Q₇₅ (RIC)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "var(--ink)", height: 2.5 }} />
          <span>Mediana (Q₅₀)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#d55e00", transform: "rotate(45deg)", width: 8, height: 8 }} />
          <span>Media aritmética</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "var(--oi-blue)", height: 1.5 }} />
          <span>Bigotes mín.–máx.</span>
        </span>
      </div>
    </div>
  );
}
