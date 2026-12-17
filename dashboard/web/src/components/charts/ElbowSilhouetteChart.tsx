import { useId } from "react";

interface SweepPoint {
  k: number;
  inertia?: number;
  silhouette: number;
}

interface ElbowSilhouetteChartProps {
  title: string;
  sweep: SweepPoint[];
  selectedK?: number;
}

export function ElbowSilhouetteChart({
  title,
  sweep,
  selectedK,
}: ElbowSilhouetteChartProps) {
  const titleId = useId();
  const width = 540;
  const height = 270;
  const pad = { top: 24, right: 56, bottom: 38, left: 62 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  if (!sweep || sweep.length === 0) {
    return null;
  }

  const hasInertia = sweep.some(
    (d) => typeof d.inertia === "number" && Number.isFinite(d.inertia)
  );
  const ks = sweep.map((d) => d.k);
  const kMin = Math.min(...ks);
  const kMax = Math.max(...ks);
  const sx = (k: number) =>
    pad.left + ((k - kMin) / Math.max(1, kMax - kMin)) * plotW;

  const silMin = Math.min(0, ...sweep.map((d) => d.silhouette));
  const silMax = Math.max(0.5, ...sweep.map((d) => d.silhouette * 1.1));
  const sySil = (s: number) =>
    pad.top + plotH - ((s - silMin) / Math.max(0.05, silMax - silMin)) * plotH;

  const inertias = sweep.map((d) => d.inertia ?? 0);
  const inMin = 0;
  const inMax = Math.max(1, ...inertias) * 1.08;
  const syIn = (val: number) =>
    pad.top + plotH - ((val - inMin) / Math.max(1, inMax - inMin)) * plotH;

  const silPath = sweep
    .map(
      (d, idx) =>
        `${idx === 0 ? "M" : "L"}${sx(d.k).toFixed(2)},${sySil(
          d.silhouette
        ).toFixed(2)}`
    )
    .join(" ");

  const inPath = hasInertia
    ? sweep
        .map(
          (d, idx) =>
            `${idx === 0 ? "M" : "L"}${sx(d.k).toFixed(2)},${syIn(
              d.inertia ?? 0
            ).toFixed(2)}`
        )
        .join(" ")
    : "";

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

        {[0, 0.25, 0.5, 0.75, 1].map((frac, idx) => {
          const val = silMin + frac * (silMax - silMin);
          const y = sySil(val);
          return (
            <g key={idx}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={y}
                y2={y}
                stroke="var(--border)"
                strokeDasharray="3 3"
              />
              <text
                x={hasInertia ? width - pad.right + 8 : pad.left - 8}
                y={y + 4}
                textAnchor={hasInertia ? "start" : "end"}
                fontSize={10}
                fill="#0072b2"
              >
                {val.toFixed(2)}
              </text>
            </g>
          );
        })}

        {hasInertia
          ? [0, 0.5, 1].map((frac, idx) => {
              const v = inMin + frac * (inMax - inMin);
              const y = syIn(v);
              return (
                <text
                  key={idx}
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize={10}
                  fill="#d55e00"
                >
                  {v >= 1000 ? `${(v / 1000).toFixed(1)}k` : v.toFixed(0)}
                </text>
              );
            })
          : null}

        {typeof selectedK === "number" ? (
          <line
            x1={sx(selectedK)}
            x2={sx(selectedK)}
            y1={pad.top}
            y2={height - pad.bottom}
            stroke="#009e73"
            strokeWidth={1.6}
            strokeDasharray="5 4"
          />
        ) : null}

        {hasInertia ? (
          <path
            d={inPath}
            fill="none"
            stroke="#d55e00"
            strokeWidth={2.2}
          />
        ) : null}

        <path
          d={silPath}
          fill="none"
          stroke="#0072b2"
          strokeWidth={2.2}
        />

        {sweep.map((d) => (
          <g key={d.k}>
            {hasInertia ? (
              <circle
                cx={sx(d.k)}
                cy={syIn(d.inertia ?? 0)}
                r={3.5}
                fill="#d55e00"
              />
            ) : null}
            <circle
              cx={sx(d.k)}
              cy={sySil(d.silhouette)}
              r={d.k === selectedK ? 5 : 3.5}
              fill={d.k === selectedK ? "#009e73" : "#0072b2"}
              stroke="#ffffff"
              strokeWidth={1}
            />
            <text
              x={sx(d.k)}
              y={height - pad.bottom + 14}
              textAnchor="middle"
              fontSize={10.5}
              fontWeight={d.k === selectedK ? 700 : 400}
              fill="var(--ink)"
            >
              {d.k}
            </text>
          </g>
        ))}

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
          y={height - 6}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
        >
          Número de grupos (K)
        </text>
        <text
          x={14}
          y={pad.top + plotH / 2}
          textAnchor="middle"
          fontSize={10.5}
          fill={hasInertia ? "#d55e00" : "#0072b2"}
          transform={`rotate(-90 14 ${pad.top + plotH / 2})`}
        >
          {hasInertia ? "Inercia intragrupo (WCSS)" : "Coeficiente Silhouette"}
        </text>
        {hasInertia ? (
          <text
            x={width - 12}
            y={pad.top + plotH / 2}
            textAnchor="middle"
            fontSize={10.5}
            fill="#0072b2"
            transform={`rotate(-90 ${width - 12} ${pad.top + plotH / 2})`}
          >
            Silhouette
          </text>
        ) : null}
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.45rem" }}>
        {hasInertia ? (
          <span className="chart-legend-item">
            <i style={{ background: "#d55e00", height: 3 }} />
            <span>Inercia intragrupo (WCSS)</span>
          </span>
        ) : null}
        <span className="chart-legend-item">
          <i style={{ background: "#0072b2", height: 3 }} />
          <span>Coeficiente Silhouette medio</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#009e73", height: 0, borderTop: "2px dashed #009e73" }} />
          <span>K seleccionado / óptimo</span>
        </span>
      </div>
    </div>
  );
}

interface AnnOrderPoint {
  k: number;
  obs_km: number;
  theo_csr_km: number;
  ratio: number;
}

interface AnnMultiOrderChartProps {
  title: string;
  rows: AnnOrderPoint[];
  patternLabel: string;
}

export function AnnMultiOrderChart({
  title,
  rows,
  patternLabel,
}: AnnMultiOrderChartProps) {
  const titleId = useId();
  const width = 540;
  const height = 270;
  const pad = { top: 24, right: 24, bottom: 38, left: 60 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  if (!rows || rows.length === 0) return null;

  const maxK = Math.max(...rows.map((r) => r.k));
  const minK = Math.min(...rows.map((r) => r.k));
  const maxD = Math.max(
    1,
    ...rows.flatMap((r) => [r.obs_km, r.theo_csr_km])
  ) * 1.08;

  const sx = (k: number) =>
    pad.left + ((k - minK) / Math.max(1, maxK - minK)) * plotW;
  const sy = (d: number) => pad.top + plotH - (d / maxD) * plotH;

  const obsPath = rows
    .map((r, i) => `${i === 0 ? "M" : "L"}${sx(r.k).toFixed(2)},${sy(r.obs_km).toFixed(2)}`)
    .join(" ");
  const theoPath = rows
    .map(
      (r, i) =>
        `${i === 0 ? "M" : "L"}${sx(r.k).toFixed(2)},${sy(r.theo_csr_km).toFixed(2)}`
    )
    .join(" ");

  return (
    <div className="card">
      <h3>{title}</h3>
      <p className="kpi-note" style={{ marginBlockEnd: "0.4rem" }}>
        Patrón {patternLabel}: distancia media al k-ésimo vecino observada frente al
        modelo teórico CSR en el dominio W.
      </p>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>

        {[0, 0.25, 0.5, 0.75, 1].map((frac, idx) => {
          const val = frac * maxD;
          const y = sy(val);
          return (
            <g key={idx}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={y}
                y2={y}
                stroke="var(--border)"
                strokeDasharray="3 3"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize={10}
                fill="var(--muted)"
              >
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}

        <path
          d={theoPath}
          fill="none"
          stroke="var(--muted)"
          strokeWidth={2}
          strokeDasharray="6 4"
        />
        <path d={obsPath} fill="none" stroke="#0072b2" strokeWidth={2.4} />

        {rows
          .filter((r) => r.k === 1 || r.k % 2 === 0)
          .map((r) => (
            <g key={r.k}>
              <circle cx={sx(r.k)} cy={sy(r.obs_km)} r={3.2} fill="#0072b2" />
              <text
                x={sx(r.k)}
                y={height - pad.bottom + 14}
                textAnchor="middle"
                fontSize={10}
                fill="var(--ink)"
              >
                {r.k}
              </text>
            </g>
          ))}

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
          y={height - 6}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
        >
          Orden del vecino k (1 a {maxK})
        </text>
        <text
          x={16}
          y={pad.top + plotH / 2}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
          transform={`rotate(-90 16 ${pad.top + plotH / 2})`}
        >
          Distancia media ANN (km)
        </text>

        <g transform={`translate(${pad.left + 12}, ${pad.top + 8})`}>
          <rect
            x={-6}
            y={-4}
            width={254}
            height={20}
            rx={4}
            fill="var(--surface)"
            fillOpacity={0.92}
            stroke="var(--border)"
          />
          <line x1={0} x2={18} y1={5} y2={5} stroke="#0072b2" strokeWidth={2.4} />
          <text x={24} y={9} fontSize={10.5} fill="var(--ink)">
            Observada (km)
          </text>
          <line
            x1={120}
            x2={138}
            y1={5}
            y2={5}
            stroke="var(--muted)"
            strokeWidth={2}
            strokeDasharray="6 4"
          />
          <text x={144} y={9} fontSize={10.5} fill="var(--muted)">
            Teórica CSR (km)
          </text>
        </g>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.45rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "#0072b2", height: 2.5 }} />
          <span>Distancia ANN observada (km)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "transparent", height: 0, borderTop: "2px dashed var(--muted)" }} />
          <span>Referencia teórica CSR (km)</span>
        </span>
      </div>
    </div>
  );
}
