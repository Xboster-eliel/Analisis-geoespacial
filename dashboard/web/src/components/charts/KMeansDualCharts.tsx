import { useId, useState } from "react";

import { niceTicks, fmtTick } from "./chartAxisHelpers";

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

type PcaByKEntry = {
  k: number;
  mean_silhouette: number;
  distortion: number;
  inertia: number;
  centroids_pca: Array<{
    cluster_id: number;
    pc1: number;
    pc2: number;
    n_points: number;
    mean_sil: number;
    neg_frac: number;
  }>;
  silhouette_profiles: Array<{
    cluster_id: number;
    n_points: number;
    mean_sil: number;
    values: number[];
  }>;
};

interface DualChartsProps {
  dataset: string;
  explainedVar?: [number, number];
  distortionCurve?: Array<{ k: number; distortion: number; inertia: number }>;
  pcaPoints?: number[][];
  pcaByK?: Record<string, PcaByKEntry>;
}

function PcaScatterPanel({
  title,
  k,
  pcaPoints,
  centroids,
  explainedVar,
  numberedBadges = false,
}: {
  title: string;
  k: number;
  pcaPoints: number[][];
  centroids: PcaByKEntry["centroids_pca"];
  explainedVar: [number, number];
  numberedBadges?: boolean;
}) {
  const titleId = useId();
  const w = 480;
  const h = 300;
  const pad = { top: 28, right: 18, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const colIdx = k === 3 ? 2 : k === 4 ? 3 : k === 6 ? 5 : 4;
  const xs = pcaPoints.map((p) => p[0]);
  const ys = pcaPoints.map((p) => p[1]);
  const minX = Math.min(...xs, -3) - 0.3;
  const maxX = Math.max(...xs, 3) + 0.3;
  const minY = Math.min(...ys, -2.5) - 0.3;
  const maxY = Math.max(...ys, 2.5) + 0.3;
  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX || 1)) * pw;
  const sy = (v: number) => pad.top + ph - ((v - minY) / (maxY - minY || 1)) * ph;

  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      role="img"
      aria-labelledby={titleId}
      style={{ width: "100%", height: "auto", display: "block" }}
    >
      <title id={titleId}>{title}</title>
      <rect
        x={pad.left}
        y={pad.top}
        width={pw}
        height={ph}
        fill="var(--surface-alt)"
        stroke="var(--border)"
      />
      {niceTicks(minY, maxY, 5).map((ty) => (
        <g key={`y-${ty}`}>
          <line
            x1={pad.left}
            x2={w - pad.right}
            y1={sy(ty)}
            y2={sy(ty)}
            stroke="var(--border)"
            strokeDasharray="3 3"
          />
          <text
            x={pad.left - 6}
            y={sy(ty) + 3.5}
            textAnchor="end"
            fontSize={9.5}
            fontFamily="var(--font-mono)"
            fill="var(--muted)"
          >
            {fmtTick(ty)}
          </text>
        </g>
      ))}
      {niceTicks(minX, maxX, 5).map((tx) => (
        <g key={`x-${tx}`}>
          <line
            x1={sx(tx)}
            x2={sx(tx)}
            y1={pad.top}
            y2={h - pad.bottom}
            stroke="var(--border)"
            strokeDasharray="3 3"
          />
          <text
            x={sx(tx)}
            y={h - pad.bottom + 14}
            textAnchor="middle"
            fontSize={9.5}
            fontFamily="var(--font-mono)"
            fill="var(--muted)"
          >
            {fmtTick(tx)}
          </text>
        </g>
      ))}
      <text
        x={pad.left + pw / 2}
        y={18}
        textAnchor="middle"
        fontSize={12}
        fontWeight={600}
        fill="var(--ink)"
      >
        {title}
      </text>

      {pcaPoints.map((pt, i) => {
        const cid = Math.max(0, Math.round(pt[colIdx] ?? 0));
        return (
          <circle
            key={i}
            cx={sx(pt[0])}
            cy={sy(pt[1])}
            r={2.5}
            fill={CLUSTER_COLORS[cid % CLUSTER_COLORS.length]}
            fillOpacity={0.68}
          />
        );
      })}

      {centroids.map((c) => {
        const cx = sx(c.pc1);
        const cy = sy(c.pc2);
        return numberedBadges ? (
          <g key={c.cluster_id}>
            <circle
              cx={cx}
              cy={cy}
              r={10}
              fill="#ffffff"
              stroke="#0f172a"
              strokeWidth={1.6}
            />
            <text
              x={cx}
              y={cy + 3.5}
              textAnchor="middle"
              fontSize={10}
              fontWeight={700}
              fill="#0f172a"
            >
              {c.cluster_id}
            </text>
          </g>
        ) : (
          <g key={c.cluster_id}>
            <circle
              cx={cx}
              cy={cy}
              r={6}
              fill="#0f172a"
              stroke="#ffffff"
              strokeWidth={1.8}
            />
          </g>
        );
      })}

      <text
        x={pad.left + pw / 2}
        y={h - 8}
        textAnchor="middle"
        fontSize={10.5}
        fill="var(--muted)"
      >
        Componente Principal 1 ({(explainedVar[0] * 100).toFixed(1)} % var.)
      </text>
      <text
        x={14}
        y={pad.top + ph / 2}
        textAnchor="middle"
        fontSize={10.5}
        fill="var(--muted)"
        transform={`rotate(-90 14 ${pad.top + ph / 2})`}
      >
        Componente Principal 2 ({(explainedVar[1] * 100).toFixed(1)} % var.)
      </text>
    </svg>
  );
}

export function KMeansElbowPcaDualChart({
  dataset,
  explainedVar = [0.35, 0.2],
  distortionCurve,
  pcaPoints,
  pcaByK,
}: DualChartsProps) {
  const [selectedK, setSelectedK] = useState<3 | 4 | 5 | 6>(5);
  const titleId = useId();
  if (!distortionCurve || !pcaPoints || !pcaByK) return null;

  const entry = pcaByK[String(selectedK)] ?? pcaByK["5"];
  if (!entry) return null;

  const w = 460;
  const h = 300;
  const pad = { top: 28, right: 20, bottom: 42, left: 56 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const ds = distortionCurve.map((r) => r.distortion);
  const minD = Math.min(...ds) * 0.94;
  const maxD = Math.max(...ds) * 1.04;
  const sx = (k: number) => pad.left + ((k - 1) / 8) * pw;
  const sy = (d: number) =>
    pad.top + ph - ((d - minD) / (maxD - minD || 1)) * ph;

  const polyPath = distortionCurve
    .map((r, i) => `${i === 0 ? "M" : "L"}${sx(r.k).toFixed(1)},${sy(r.distortion).toFixed(1)}`)
    .join(" ");

  return (
    <div className="card" style={{ marginBlockStart: "1rem" }}>
      <div className="table-header-bar">
        <div>
          <h3 style={{ margin: 0 }}>
            Gráfica dual 1 · Codo por Distorsión y Plano PCA K-Means ({dataset})
          </h3>
          <p className="kpi-note">
            Distancia euclidiana media al centroide en 7 atributos estandarizados (K = 1..9) frente a su proyección en el plano PCA.
          </p>
        </div>
        <label className="control-field">
          <span>Partición mostrada (K)</span>
          <select
            value={selectedK}
            onChange={(e) => setSelectedK(Number(e.target.value) as 3 | 4 | 5 | 6)}
          >
            <option value={3}>K = 3</option>
            <option value={4}>K = 4</option>
            <option value={5}>K = 5 (base)</option>
            <option value={6}>K = 6</option>
          </select>
        </label>
      </div>

      <div className="panel-grid-2" style={{ marginTop: "0.75rem" }}>
        <svg
          viewBox={`0 0 ${w} ${h}`}
          role="img"
          aria-labelledby={titleId}
          style={{ width: "100%", height: "auto", display: "block" }}
        >
          <title id={titleId}>Método del codo por distorsión (K = 1..9)</title>
          {[0, 0.25, 0.5, 0.75, 1].map((f) => {
            const val = minD + f * (maxD - minD);
            const y = sy(val);
            return (
              <g key={f}>
                <line
                  x1={pad.left}
                  x2={w - pad.right}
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
                  {val.toFixed(2)}
                </text>
              </g>
            );
          })}
          <line
            x1={sx(selectedK)}
            x2={sx(selectedK)}
            y1={pad.top}
            y2={h - pad.bottom}
            stroke="#d55e00"
            strokeDasharray="5 4"
            strokeWidth={1.6}
          />
          <path d={polyPath} fill="none" stroke="#009e73" strokeWidth={2.3} />
          {distortionCurve.map((r) => {
            const x = sx(r.k);
            const y = sy(r.distortion);
            const isSel = r.k === selectedK;
            return (
              <g key={r.k}>
                <path
                  d={`M${x - 4},${y - 4} L${x + 4},${y + 4} M${x - 4},${y + 4} L${x + 4},${y - 4}`}
                  stroke={isSel ? "#d55e00" : "#009e73"}
                  strokeWidth={isSel ? 2.4 : 1.7}
                />
                <text
                  x={x}
                  y={h - pad.bottom + 14}
                  textAnchor="middle"
                  fontSize={10}
                  fontWeight={isSel ? 700 : 400}
                  fill={isSel ? "#d55e00" : "var(--muted)"}
                >
                  {r.k}
                </text>
              </g>
            );
          })}
          <text
            x={pad.left + pw / 2}
            y={18}
            textAnchor="middle"
            fontSize={12}
            fontWeight={600}
            fill="var(--ink)"
          >
            Método del codo · Distorsión media (K = 1..9)
          </text>
          <text
            x={pad.left + pw / 2}
            y={h - 6}
            textAnchor="middle"
            fontSize={10.5}
            fill="var(--muted)"
          >
            Número de clústeres K
          </text>
          <text
            x={14}
            y={pad.top + ph / 2}
            textAnchor="middle"
            fontSize={10.5}
            fill="#009e73"
            transform={`rotate(-90 14 ${pad.top + ph / 2})`}
          >
            Distorsión media (u. std)
          </text>
        </svg>

        <PcaScatterPanel
          title={`Proyección K-Means en plano PCA (K = ${selectedK})`}
          k={selectedK}
          pcaPoints={pcaPoints}
          centroids={entry.centroids_pca}
          explainedVar={explainedVar}
        />
      </div>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.55rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "#009e73", height: 2.5 }} />
          <span>Distorsión media (WCSS / n)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "transparent", height: 0, borderTop: "2px dashed #d55e00" }} />
          <span>K seleccionado (K = {selectedK})</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#0f172a", borderRadius: 999, width: 8, height: 8 }} />
          <span>Centroide PCA</span>
        </span>
        {Array.from({ length: selectedK }, (_, cid) => (
          <span key={cid} className="chart-legend-item">
            <i style={{ background: CLUSTER_COLORS[cid % CLUSTER_COLORS.length], borderRadius: 999, width: 8, height: 8 }} />
            <span>Clúster {cid}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

export function KMeansSilhouettePcaDualChart({
  dataset,
  explainedVar = [0.35, 0.2],
  pcaPoints,
  pcaByK,
}: DualChartsProps) {
  const [topK, setTopK] = useState<3 | 4 | 5 | 6>(4);
  const [bottomK, setBottomK] = useState<3 | 4 | 5 | 6>(5);
  if (!pcaPoints || !pcaByK) return null;

  const renderRow = (k: number) => {
    const entry = pcaByK[String(k)];
    if (!entry) return null;

    const w = 460;
    const h = 290;
    const pad = { top: 28, right: 16, bottom: 40, left: 48 };
    const pw = w - pad.left - pad.right;
    const ph = h - pad.top - pad.bottom;

    const minS = -0.2;
    const maxS = 0.85;
    const sx = (s: number) =>
      pad.left + ((Math.max(minS, Math.min(maxS, s)) - minS) / (maxS - minS)) * pw;

    const gapPx = 8;
    const totalSamples = entry.silhouette_profiles.reduce(
      (acc, p) => acc + p.values.length,
      0
    );
    const usableH = Math.max(40, ph - gapPx * Math.max(0, k - 1));
    let curY = pad.top;

    return (
      <div
        key={`row-${k}`}
        className="panel-grid-2"
        style={{ marginTop: "0.75rem", alignItems: "center" }}
      >
        <svg
          viewBox={`0 0 ${w} ${h}`}
          role="img"
          aria-label={`Perfiles de Silhouette K = ${k} (${dataset})`}
          style={{ width: "100%", height: "auto", display: "block" }}
        >
          <rect
            x={pad.left}
            y={pad.top}
            width={pw}
            height={ph}
            fill="var(--surface-alt)"
            stroke="var(--border)"
          />
          {[-0.2, 0.0, 0.2, 0.4, 0.6, 0.8].map((tick) => {
            const tx = sx(tick);
            return (
              <g key={tick}>
                <line
                  x1={tx}
                  x2={tx}
                  y1={pad.top}
                  y2={h - pad.bottom}
                  stroke={tick === 0 ? "var(--ink)" : "var(--border)"}
                  strokeWidth={tick === 0 ? 1 : 0.7}
                  strokeDasharray={tick === 0 ? undefined : "2 3"}
                />
                <text
                  x={tx}
                  y={h - pad.bottom + 14}
                  textAnchor="middle"
                  fontSize={9.5}
                  fill="var(--muted)"
                >
                  {tick.toFixed(1)}
                </text>
              </g>
            );
          })}

          {entry.silhouette_profiles.map((prof) => {
            const bandH =
              totalSamples > 0
                ? (prof.values.length / totalSamples) * usableH
                : usableH / k;
            const yTop = curY;
            curY += bandH + gapPx;

            const x0 = sx(0);
            const pts: string[] = [`M${x0.toFixed(1)},${yTop.toFixed(1)}`];
            prof.values.forEach((v, idx) => {
              const py =
                yTop +
                (prof.values.length > 1
                  ? (idx / (prof.values.length - 1)) * bandH
                  : bandH / 2);
              pts.push(`L${sx(v).toFixed(1)},${py.toFixed(1)}`);
            });
            pts.push(`L${x0.toFixed(1)},${(yTop + bandH).toFixed(1)} Z`);

            const col = CLUSTER_COLORS[prof.cluster_id % CLUSTER_COLORS.length];
            return (
              <g key={prof.cluster_id}>
                <path d={pts.join(" ")} fill={col} fillOpacity={0.82} />
                <text
                  x={pad.left - 8}
                  y={yTop + bandH / 2 + 4}
                  textAnchor="end"
                  fontSize={10}
                  fontWeight={600}
                  fill="var(--ink)"
                >
                  {prof.cluster_id}
                </text>
              </g>
            );
          })}

          <line
            x1={sx(entry.mean_silhouette)}
            x2={sx(entry.mean_silhouette)}
            y1={pad.top}
            y2={h - pad.bottom}
            stroke="#dc2626"
            strokeDasharray="5 3"
            strokeWidth={1.8}
          />
          <text
            x={pad.left + pw / 2}
            y={18}
            textAnchor="middle"
            fontSize={12}
            fontWeight={600}
            fill="var(--ink)"
          >
            Perfil Silhouette «cuchillo» (K = {k} · s̄ ={" "}
            {entry.mean_silhouette.toFixed(3)})
          </text>
          <text
            x={pad.left + pw / 2}
            y={h - 6}
            textAnchor="middle"
            fontSize={10.5}
            fill="var(--muted)"
          >
            Coeficiente Silhouette s(i)
          </text>
          <text
            x={14}
            y={pad.top + ph / 2}
            textAnchor="middle"
            fontSize={10.5}
            fill="var(--muted)"
            transform={`rotate(-90 14 ${pad.top + ph / 2})`}
          >
            Clúster
          </text>
        </svg>

        <PcaScatterPanel
          title={`${k} Clústeres en plano PCA (centroides numerados)`}
          k={k}
          pcaPoints={pcaPoints}
          centroids={entry.centroids_pca}
          explainedVar={explainedVar}
          numberedBadges
        />
      </div>
    );
  };

  return (
    <div className="card" style={{ marginBlockStart: "1rem" }}>
      <div className="table-header-bar">
        <div>
          <h3 style={{ margin: 0 }}>
            Gráfica dual 2 · Perfiles Silhouette «cuchillo» y Centroides PCA ({dataset})
          </h3>
          <p className="kpi-note">
            Ancho y altura de cada «cuchillo» muestran el tamaño del clúster y la cohesión interna s(i) frente al promedio global (línea roja punteada).
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.65rem" }}>
          <label className="control-field">
            <span>Fila superior (K)</span>
            <select
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value) as 3 | 4 | 5 | 6)}
            >
              <option value={3}>K = 3</option>
              <option value={4}>K = 4</option>
              <option value={5}>K = 5</option>
              <option value={6}>K = 6</option>
            </select>
          </label>
          <label className="control-field">
            <span>Fila inferior (K)</span>
            <select
              value={bottomK}
              onChange={(e) => setBottomK(Number(e.target.value) as 3 | 4 | 5 | 6)}
            >
              <option value={3}>K = 3</option>
              <option value={4}>K = 4</option>
              <option value={5}>K = 5</option>
              <option value={6}>K = 6</option>
            </select>
          </label>
        </div>
      </div>

      {renderRow(topK)}
      {renderRow(bottomK)}
      <div className="chart-legend-row" style={{ marginBlockStart: "0.55rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "transparent", height: 0, borderTop: "2px dashed #dc2626" }} />
          <span>Promedio global s̄</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#ffffff", border: "1.5px solid #0f172a", borderRadius: 999, width: 9, height: 9 }} />
          <span>Centroides numerados (0..K−1)</span>
        </span>
        {Array.from({ length: Math.max(topK, bottomK) }, (_, cid) => (
          <span key={cid} className="chart-legend-item">
            <i style={{ background: CLUSTER_COLORS[cid % CLUSTER_COLORS.length], width: 10, height: 8 }} />
            <span>Clúster {cid}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
