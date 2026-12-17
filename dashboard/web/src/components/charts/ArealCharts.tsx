import { useId, useState } from "react";
import { fmtTick, niceTicks } from "./chartAxisHelpers";

export const CHORO_COLORS = [
  "#ffffcc",
  "#a1dab4",
  "#41b6c4",
  "#2c7fb8",
  "#253494",
  "#081d58",
  "#040f33",
];

export const LISA_COLORS: Record<string, string> = {
  HH: "#d7191c",
  LL: "#2c7bb6",
  HL: "#fdae61",
  LH: "#abd9e9",
  NS: "#cbd5e1",
};

const MACRO_COLORS: Record<string, string> = {
  "Andes Occidentales": "#0072b2",
  "Andes Orientales": "#e69f00",
  "Caribe–Bajo Magdalena": "#009e73",
  "Pacífico–Chocó": "#d55e00",
  "Sector Marítimo": "#cc79a7",
};

export function ChoroplethBreaksHistogram({
  title,
  histogram,
  kdeCurve,
  rugValues,
  bins,
  gadf,
  adcm,
  unit,
  varLabel = "Variable areal",
}: {
  title: string;
  histogram: Array<{ x0: number; x1: number; count: number }>;
  kdeCurve?: Array<{ x: number; density: number }>;
  rugValues?: number[];
  bins: number[];
  gadf: number;
  adcm: number;
  unit: string;
  varLabel?: string;
}) {
  const titleId = useId();
  if (!histogram.length) return null;

  const w = 540;
  const h = 250;
  const pad = { top: 28, right: 20, bottom: 44, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minX = histogram[0].x0;
  const maxX = Math.max(histogram[histogram.length - 1].x1, minX + 1e-6);
  const maxC = Math.max(...histogram.map((b) => b.count), 1);

  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX)) * pw;
  const sy = (c: number) => pad.top + ph - (c / maxC) * ph;

  const yTicks = niceTicks(0, maxC, 5);
  const xTicks = niceTicks(minX, maxX, 5);

  const maxKde = kdeCurve && kdeCurve.length ? Math.max(...kdeCurve.map((k) => k.density), 1e-9) : 0;
  const kdePath =
    kdeCurve && kdeCurve.length && maxKde > 0
      ? kdeCurve
          .map((k, idx) => {
            const xPos = sx(Math.max(minX, Math.min(maxX, k.x)));
            const yPos = pad.top + ph - (k.density / maxKde) * (ph * 0.92);
            return `${idx === 0 ? "M" : "L"}${xPos.toFixed(1)},${yPos.toFixed(1)}`;
          })
          .join(" ")
      : "";

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Histograma de frecuencias, densidad suavizada KDE y marcas rug (#/13/04–06) · GADF = {gadf.toFixed(3)} · ADCM ={" "}
        {adcm.toFixed(1)} {unit}.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 660, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />

        {yTicks.map((tv) => (
          <g key={`yt-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}

        {xTicks.map((tv) => (
          <g key={`xt-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top + ph} y2={pad.top + ph + 4} stroke="var(--muted)" strokeWidth={1} />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv)}
            </text>
          </g>
        ))}

        {histogram.map((b, i) => {
          const x0 = sx(b.x0);
          const x1 = sx(b.x1);
          const mid = 0.5 * (b.x0 + b.x1);
          let clsIdx = bins.findIndex((br) => mid <= br);
          if (clsIdx < 0) clsIdx = Math.max(0, bins.length - 1);
          const col = CHORO_COLORS[clsIdx % CHORO_COLORS.length];
          return (
            <rect
              key={i}
              x={x0 + 1}
              y={sy(b.count)}
              width={Math.max(2, x1 - x0 - 2)}
              height={Math.max(0, pad.top + ph - sy(b.count))}
              fill={col}
              fillOpacity={0.86}
              stroke="rgba(15,23,42,0.22)"
              strokeWidth={0.6}
            />
          );
        })}

        {kdePath ? <path d={kdePath} fill="none" stroke="var(--ink)" strokeWidth={2.1} /> : null}

        {rugValues && rugValues.length > 0
          ? rugValues.map((rv, ri) => (
              <line
                key={`rug-${ri}`}
                x1={sx(Math.max(minX, Math.min(maxX, rv)))}
                x2={sx(Math.max(minX, Math.min(maxX, rv)))}
                y1={pad.top + ph - 5}
                y2={pad.top + ph}
                stroke="#0284c7"
                strokeWidth={0.9}
                strokeOpacity={0.75}
              />
            ))
          : null}

        {bins.slice(0, -1).map((brk, bi) => {
          const xb = sx(Math.max(minX, Math.min(maxX, brk)));
          return (
            <g key={`brk-${bi}`}>
              <line
                x1={xb}
                x2={xb}
                y1={pad.top}
                y2={pad.top + ph}
                stroke="#dc2626"
                strokeDasharray="4 3"
                strokeWidth={1.6}
              />
              <text x={xb} y={pad.top - 6 - (bi % 2) * 9} textAnchor="middle" fontSize={8.4} fontWeight={700} fill="#dc2626">
                {fmtTick(brk)}
              </text>
            </g>
          );
        })}

        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {varLabel} ({unit})
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Número de unidades
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 12, height: 10, background: "linear-gradient(90deg,#ffffcc,#2c7fb8,#081d58)", border: "1px solid var(--border)", display: "inline-block" }} />
          <span>Barras coloreadas por clase</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #dc2626", display: "inline-block" }} />
          <span>Cortes de clase ({bins.length} rangos)</span>
        </span>
        {kdePath ? (
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.1px solid var(--ink)", display: "inline-block" }} />
            <span>Densidad KDE</span>
          </span>
        ) : null}
        {rugValues && rugValues.length > 0 ? (
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 2, height: 10, background: "#0284c7", display: "inline-block" }} />
            <span>Marcas rug (observaciones)</span>
          </span>
        ) : null}
      </div>
    </div>
  );
}

export function AdcmClassifierBarChart({
  title,
  ranking,
  activeScheme,
  unit,
}: {
  title: string;
  ranking: Array<{ key: string; label: string; k_classes: number; adcm: number; gadf: number }>;
  activeScheme: string;
  unit: string;
}) {
  const titleId = useId();
  if (!ranking.length) return null;

  const w = 560;
  const rowH = 26;
  const pad = { top: 20, right: 86, bottom: 38, left: 195 };
  const h = pad.top + pad.bottom + ranking.length * rowH;
  const pw = w - pad.left - pad.right;
  const maxAdcm = Math.max(...ranking.map((r) => r.adcm), 1e-3) * 1.05;
  const sx = (v: number) => pad.left + (v / maxAdcm) * pw;
  const xTicks = niceTicks(0, maxAdcm, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Desviación absoluta respecto a las medianas de clase (ADCM, menor es mejor ajuste intraclase) · programa 06_Coropleta.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ranking.length * rowH} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`ax-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + ranking.length * rowH} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 20} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv)}
            </text>
          </g>
        ))}
        {ranking.map((r, i) => {
          const y = pad.top + i * rowH + 5;
          const bw = Math.max(2, sx(r.adcm) - pad.left);
          const isBest = i === 0;
          const isAct = r.key === activeScheme;
          const fill = isAct ? "#d55e00" : isBest ? "#009e73" : "#0072b2";
          return (
            <g key={r.key}>
              <text x={pad.left - 8} y={y + 12} textAnchor="end" fontSize={9.5} fontWeight={isAct || isBest ? 700 : 400} fill="var(--ink)">
                {r.label}
              </text>
              <rect x={pad.left} y={y} width={bw} height={16} rx={3} fill={fill} fillOpacity={0.86} />
              <text x={pad.left + bw + 6} y={y + 12} fontSize={9.2} fontWeight={600} fill="var(--ink)">
                {fmtTick(r.adcm)} ({(r.gadf * 100).toFixed(0)} %)
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={10} fill="var(--muted)">
          ADCM ({unit}) — menor barra indica mayor fidelidad
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#009e73", display: "inline-block" }} />
          <span>Menor ADCM (óptimo)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#d55e00", display: "inline-block" }} />
          <span>Clasificador seleccionado ({activeScheme})</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", display: "inline-block" }} />
          <span>Otros esquemas (GADF % entre paréntesis)</span>
        </span>
      </div>
    </div>
  );
}

export function WeightCardinalityChart({
  title,
  hist,
}: {
  title: string;
  hist: Array<{ k: number; count: number }>;
}) {
  const titleId = useId();
  if (!hist.length) return null;

  const w = 460;
  const h = 235;
  const pad = { top: 24, right: 16, bottom: 44, left: 50 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;
  const maxC = Math.max(...hist.map((r) => r.count), 1);
  const bw = pw / hist.length;
  const yTicks = niceTicks(0, maxC, 5);
  const sy = (c: number) => pad.top + ph - (c / maxC) * ph;

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">Distribución del grado k (número de vecinos conectados por unidad areal en W).</p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 580, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`yc-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}
        {hist.map((r, i) => {
          const bh = (r.count / maxC) * ph;
          const x = pad.left + i * bw + 2;
          const showLbl = hist.length <= 14 || i % 2 === 0;
          return (
            <g key={r.k}>
              <rect x={x} y={pad.top + ph - bh} width={Math.max(4, bw - 4)} height={bh} fill="#0072b2" fillOpacity={0.86} />
              {hist.length <= 12 ? (
                <text x={x + Math.max(4, bw - 4) / 2} y={Math.max(pad.top + 10, pad.top + ph - bh - 4)} textAnchor="middle" fontSize={8.5} fontWeight={600} fill="var(--ink)">
                  {r.count}
                </text>
              ) : null}
              {showLbl ? (
                <text x={x + Math.max(4, bw - 4) / 2} y={h - 22} textAnchor="middle" fontSize={9.5} fill="var(--ink)">
                  {r.k}
                </text>
              ) : null}
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Número de vecinos conectados (k)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Unidades areales
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", display: "inline-block" }} />
          <span>Frecuencia de unidades con grado k</span>
        </span>
      </div>
    </div>
  );
}

export function WeightMatrixHeatmap({
  title,
  subtitle,
  matrix,
  labels,
  mode = "sequential",
}: {
  title: string;
  subtitle?: string;
  matrix: number[][];
  labels: string[];
  mode?: "sequential" | "diverging" | "precision";
}) {
  const titleId = useId();
  const [hoverInfo, setHoverInfo] = useState<string>("Desplace el cursor sobre una celda (i, j) para leer su valor exacto.");
  const n = matrix.length;
  if (!n) return null;

  const cell = 11.5;
  const padL = 96;
  const padT = 56;
  const padB = 14;
  const sizeW = padL + n * cell + 16;
  const sizeH = padT + n * cell + padB;
  const flatVals = matrix.flat();
  const minVal = Math.min(...flatVals);
  const maxVal = Math.max(...flatVals);
  const maxAbs = Math.max(...flatVals.map((v) => Math.abs(v)), 1e-6);

  const colorOf = (v: number) => {
    if (Math.abs(v) < 1e-4) return "var(--surface-alt)";
    if (mode === "precision") {
      if (v > 0) return "#1e3a8a";
      return "#0284c7";
    }
    if (mode === "diverging") {
      const ratio = Math.min(1, Math.abs(v) / maxAbs);
      return v >= 0
        ? `rgba(185, 28, 28, ${(0.22 + 0.78 * ratio).toFixed(2)})`
        : `rgba(29, 78, 216, ${(0.22 + 0.78 * ratio).toFixed(2)})`;
    }
    const ratio = Math.min(1, Math.abs(v) / maxAbs);
    return `rgba(0, 114, 178, ${(0.28 + 0.72 * ratio).toFixed(2)})`;
  };

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      {subtitle ? <p className="kpi-note">{subtitle}</p> : null}
      <svg
        viewBox={`0 0 ${sizeW} ${sizeH}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverInfo("Desplace el cursor sobre una celda (i, j) para leer su valor exacto.")}
        style={{ width: "100%", maxWidth: 480, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        {labels.map((lbl, c) => (
          <text
            key={`col-${c}`}
            x={padL + c * cell + cell * 0.6}
            y={padT - 5}
            fontSize={7.2}
            fill="var(--muted)"
            textAnchor="start"
            transform={`rotate(-58 ${padL + c * cell + cell * 0.6} ${padT - 5})`}
          >
            {(lbl || "").slice(0, 12)}
          </text>
        ))}
        {matrix.map((row, r) => (
          <g key={r}>
            <text
              x={padL - 5}
              y={padT + r * cell + cell * 0.78}
              textAnchor="end"
              fontSize={7.6}
              fill="var(--muted)"
            >
              {(labels[r] || "").slice(0, 16)}
            </text>
            {row.map((val, c) => (
              <rect
                key={c}
                x={padL + c * cell}
                y={padT + r * cell}
                width={cell - 0.8}
                height={cell - 0.8}
                fill={colorOf(val)}
                stroke="rgba(15,23,42,0.08)"
                strokeWidth={0.4}
                onMouseEnter={() => setHoverInfo(`${labels[r] ?? r} × ${labels[c] ?? c} = ${val.toFixed(3)}`)}
              >
                <title>{`${labels[r] ?? r} → ${labels[c] ?? c}: ${val.toFixed(3)}`}</title>
              </rect>
            ))}
          </g>
        ))}
      </svg>

      {mode === "precision" ? (
        <div className="chart-legend-row">
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 10, height: 10, background: "#1e3a8a", display: "inline-block" }} />
            <span>Diagonal d_i (&gt; 0 · grado de vecinos)</span>
          </span>
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0284c7", display: "inline-block" }} />
            <span>Vecino directo (-1)</span>
          </span>
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 10, height: 10, background: "var(--surface-alt)", border: "1px solid var(--border)", display: "inline-block" }} />
            <span>Cero exacto (independencia condicional)</span>
          </span>
        </div>
      ) : (
        <div className="map-colorbar-panel" style={{ marginBlockStart: "0.45rem" }}>
          <div
            className="map-colorbar-bar"
            style={{
              background:
                mode === "diverging"
                  ? "linear-gradient(to right, rgba(29,78,216,0.95), var(--surface-alt), rgba(185,28,28,0.95))"
                  : "linear-gradient(to right, var(--surface-alt), rgba(0,114,178,0.98))",
            }}
          />
          <div className="map-colorbar-ticks tnum">
            <span>{mode === "diverging" ? (-maxAbs).toFixed(2) : minVal.toFixed(2)}</span>
            <span>{mode === "diverging" ? "0.00" : (0.5 * (minVal + maxVal)).toFixed(2)}</span>
            <span>{mode === "diverging" ? maxAbs.toFixed(2) : maxVal.toFixed(2)}</span>
          </div>
        </div>
      )}
      <div className="map-readout tnum">{hoverInfo}</div>
    </div>
  );
}

export function MoranPermutationChart({
  title,
  observedI,
  expectedI,
  pSim,
  hist,
}: {
  title: string;
  observedI: number;
  expectedI: number;
  pSim: number;
  hist: Array<{ x0: number; x1: number; count: number }>;
}) {
  const titleId = useId();
  if (!hist.length) return null;

  const w = 480;
  const h = 235;
  const pad = { top: 24, right: 20, bottom: 42, left: 50 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minX = Math.min(hist[0].x0, observedI - 0.05, expectedI - 0.05);
  const maxX = Math.max(hist[hist.length - 1].x1, observedI + 0.05);
  const maxC = Math.max(...hist.map((b) => b.count), 1);

  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX || 1)) * pw;
  const sy = (c: number) => pad.top + ph - (c / maxC) * ph;
  const xTicks = niceTicks(minX, maxX, 5);
  const yTicks = niceTicks(0, maxC, 5);

  const obsX = sx(observedI);
  const obsAnchor = obsX > pad.left + pw * 0.72 ? "end" : "start";
  const obsDx = obsAnchor === "end" ? -6 : 6;

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Distribución nula aleatoria (999 permutaciones) vs. I observado = {observedI.toFixed(4)} (p ={" "}
        {pSim.toFixed(4)}).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 620, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`ymp-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`xmp-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv, 2)}
          </text>
        ))}
        {hist.map((b, i) => {
          const x0 = sx(b.x0);
          const x1 = sx(b.x1);
          return (
            <rect
              key={i}
              x={x0 + 0.5}
              y={sy(b.count)}
              width={Math.max(2, x1 - x0 - 1)}
              height={Math.max(0, pad.top + ph - sy(b.count))}
              fill="#64748b"
              fillOpacity={0.72}
            />
          );
        })}
        <line x1={sx(expectedI)} x2={sx(expectedI)} y1={pad.top} y2={pad.top + ph} stroke="#0ea5e9" strokeDasharray="4 3" strokeWidth={1.8} />
        <line x1={obsX} x2={obsX} y1={pad.top} y2={pad.top + ph} stroke="#dc2626" strokeWidth={2.5} />
        <text x={obsX + obsDx} y={pad.top + 14} textAnchor={obsAnchor} fontSize={10.2} fontWeight={700} fill="#dc2626">
          I = {observedI.toFixed(3)}
        </text>
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Índice global I de Moran
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Frecuencia (permutaciones)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#64748b", opacity: 0.72, display: "inline-block" }} />
          <span>Permutaciones bajo H₀</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #0ea5e9", display: "inline-block" }} />
          <span>Esperado E[I] = {expectedI.toFixed(3)}</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #dc2626", display: "inline-block" }} />
          <span>Observado I = {observedI.toFixed(4)}</span>
        </span>
      </div>
    </div>
  );
}

export function MoranNormalBellChart({
  title,
  zSim,
  moranI,
  pSim,
}: {
  title: string;
  zSim: number;
  moranI: number;
  pSim: number;
}) {
  const titleId = useId();
  const w = 480;
  const h = 235;
  const pad = { top: 24, right: 20, bottom: 42, left: 50 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const limitZ = Math.max(4, Math.ceil(Math.abs(zSim) + 1));
  const sx = (z: number) => pad.left + ((z + limitZ) / (2 * limitZ)) * pw;
  const phi = (z: number) => Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
  const maxPhi = 0.42;
  const sy = (y: number) => pad.top + ph - (y / maxPhi) * ph;

  const curvePts = Array.from({ length: 81 }, (_, i) => {
    const z = -limitZ + (i / 80) * 2 * limitZ;
    return `${i === 0 ? "M" : "L"}${sx(z).toFixed(1)},${sy(phi(z)).toFixed(1)}`;
  }).join(" ");

  const xTicks = niceTicks(-limitZ, limitZ, 5);
  const yTicks = [0, 0.1, 0.2, 0.3, 0.4];
  const obsX = sx(Math.max(-limitZ, Math.min(limitZ, zSim)));

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Campana Normal estándar bajo H₀ (CSR): z = {zSim.toFixed(2)} (I = {moranI.toFixed(4)}, p = {pSim.toFixed(4)}) · Diapositiva #/14/21.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 620, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {/* Critical rejection bands |z| >= 1.96 */}
        <rect x={pad.left} y={pad.top} width={Math.max(0, sx(-1.96) - pad.left)} height={ph} fill="#2c7bb6" fillOpacity={0.12} />
        <rect x={sx(1.96)} y={pad.top} width={Math.max(0, pad.left + pw - sx(1.96))} height={ph} fill="#d7191c" fillOpacity={0.12} />

        {yTicks.map((tv) => (
          <g key={`ymb-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {tv.toFixed(1)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`xmb-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv, 0)}
          </text>
        ))}

        <line x1={sx(-1.96)} x2={sx(-1.96)} y1={pad.top} y2={pad.top + ph} stroke="#2c7bb6" strokeDasharray="4 3" strokeWidth={1.3} />
        <line x1={sx(1.96)} x2={sx(1.96)} y1={pad.top} y2={pad.top + ph} stroke="#d7191c" strokeDasharray="4 3" strokeWidth={1.3} />
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={pad.top + ph} stroke="var(--muted)" strokeWidth={1} />

        <path d={curvePts} fill="none" stroke="#0072b2" strokeWidth={2.3} />
        <line x1={obsX} x2={obsX} y1={pad.top} y2={pad.top + ph} stroke="#d55e00" strokeWidth={2.5} />
        <circle cx={obsX} cy={sy(phi(zSim))} r={4.5} fill="#d55e00" stroke="#ffffff" strokeWidth={1.2} />
        <text x={obsX > pad.left + pw * 0.72 ? obsX - 7 : obsX + 7} y={pad.top + 15} textAnchor={obsX > pad.left + pw * 0.72 ? "end" : "start"} fontSize={10} fontWeight={700} fill="#d55e00">
          z = {zSim.toFixed(1)}
        </text>

        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Estadístico estandarizado z de Moran
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Densidad N(0, 1)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#2c7bb6", opacity: 0.35, display: "inline-block" }} />
          <span>Disperso (z &lt; −1,96)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#d7191c", opacity: 0.35, display: "inline-block" }} />
          <span>Agrupado (z &gt; +1,96)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #d55e00", display: "inline-block" }} />
          <span>z observado = {zSim.toFixed(2)}</span>
        </span>
      </div>
    </div>
  );
}

export function MoranCorrelogramChart({
  title,
  correlogram,
}: {
  title: string;
  correlogram: Array<{
    lag_km: number;
    range_label: string;
    n_pairs: number;
    moran_i: number;
    p_val: number;
    significant: boolean;
  }>;
}) {
  const titleId = useId();
  if (!correlogram.length) return null;

  const w = 540;
  const h = 250;
  const pad = { top: 22, right: 20, bottom: 44, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const lags = correlogram.map((c) => c.lag_km);
  const minLag = Math.min(...lags);
  const maxLag = Math.max(...lags, minLag + 1);
  const minI = Math.min(-0.25, ...correlogram.map((c) => c.moran_i)) - 0.05;
  const maxI = Math.max(0.45, ...correlogram.map((c) => c.moran_i)) + 0.05;
  const sx = (lag: number) => pad.left + ((lag - minLag) / (maxLag - minLag)) * pw;
  const sy = (val: number) => pad.top + ph - ((val - minI) / (maxI - minI || 1)) * ph;
  const yTicks = niceTicks(minI, maxI, 5);

  const path = correlogram
    .map((c, i) => `${i === 0 ? "M" : "L"}${sx(c.lag_km).toFixed(1)},${sy(c.moran_i).toFixed(1)}`)
    .join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Anillos consecutivos de 50 km (#/14/22). Nodos rojos rellenos indican significancia p ≤ 0,05.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`ycr-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        <line x1={pad.left} x2={pad.left + pw} y1={sy(0)} y2={sy(0)} stroke="var(--ink)" strokeDasharray="4 4" strokeWidth={1.3} />
        <path d={path} fill="none" stroke="#0072b2" strokeWidth={2.2} />
        {correlogram.map((c) => (
          <g key={c.lag_km}>
            <circle
              cx={sx(c.lag_km)}
              cy={sy(c.moran_i)}
              r={5}
              fill={c.significant ? "#dc2626" : "var(--surface)"}
              stroke={c.significant ? "#ffffff" : "#0072b2"}
              strokeWidth={1.8}
            >
              <title>{`${c.range_label}: I = ${c.moran_i.toFixed(3)} (p = ${c.p_val.toFixed(3)})`}</title>
            </circle>
            <text x={sx(c.lag_km)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {c.lag_km}
            </text>
          </g>
        ))}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Distancia media del anillo espacial (km)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          I de Moran
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#dc2626", display: "inline-block" }} />
          <span>Significativo (p ≤ 0,05)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "var(--surface)", border: "2px solid #0072b2", display: "inline-block" }} />
          <span>No significativo</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.5px dashed var(--ink)", display: "inline-block" }} />
          <span>Referencia I = 0</span>
        </span>
      </div>
    </div>
  );
}

export function MoranScatterPlot({
  title,
  z,
  wz,
  cats = [],
  moranI,
  activeFilter,
  onToggleFilter,
  xLabel = "Valor estandarizado (z)",
  yLabel = "Rezago espacial (Wz)",
}: {
  title: string;
  z: number[];
  wz: number[];
  cats?: string[];
  moranI: number;
  activeFilter: string | null;
  onToggleFilter: (q: string | null) => void;
  xLabel?: string;
  yLabel?: string;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!z.length) return null;

  const w = 480;
  const h = 340;
  const pad = { top: 24, right: 20, bottom: 46, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const rawMax = Math.max(2.0, ...z.map(Math.abs), ...wz.map(Math.abs));
  const maxAbs = Math.min(5.0, Math.ceil(rawMax * 2) / 2);
  const sx = (v: number) => pad.left + ((Math.max(-maxAbs, Math.min(maxAbs, v)) + maxAbs) / (2 * maxAbs)) * pw;
  const sy = (v: number) => pad.top + ph - ((Math.max(-maxAbs, Math.min(maxAbs, v)) + maxAbs) / (2 * maxAbs)) * ph;
  const ticks = niceTicks(-maxAbs, maxAbs, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Pendiente = I de Moran ({moranI.toFixed(4)}). Pulse un cuadrante para filtrarlo en el análisis.
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "0.45rem" }}>
        {[
          { k: null, lbl: "Todos", col: "var(--muted)" },
          { k: "HH", lbl: "HH (Alto–Alto)", col: LISA_COLORS.HH },
          { k: "LL", lbl: "LL (Bajo–Bajo)", col: LISA_COLORS.LL },
          { k: "HL", lbl: "HL (Atípico Alto)", col: LISA_COLORS.HL },
          { k: "LH", lbl: "LH (Atípico Bajo)", col: LISA_COLORS.LH },
        ].map((q) => (
          <button
            key={q.lbl}
            type="button"
            className="btn"
            style={{
              minBlockSize: "26px",
              padding: "0.15rem 0.5rem",
              fontSize: "0.75rem",
              display: "inline-flex",
              alignItems: "center",
              gap: "0.3rem",
              background: activeFilter === q.k ? "var(--accent)" : undefined,
              color: activeFilter === q.k ? "var(--surface)" : undefined,
            }}
            onClick={() => onToggleFilter(q.k)}
          >
            {q.k ? (
              <span aria-hidden="true" style={{ width: 8, height: 8, borderRadius: "999px", background: q.col, display: "inline-block" }} />
            ) : null}
            <span>{q.lbl}</span>
          </button>
        ))}
      </div>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", maxWidth: 590, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {ticks.map((tv) => (
          <g key={`ms-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + ph} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 1)}
            </text>
            <text x={sx(tv)} y={h - 24} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 1)}
            </text>
          </g>
        ))}
        <line x1={pad.left} x2={pad.left + pw} y1={sy(0)} y2={sy(0)} stroke="var(--muted)" strokeDasharray="4 3" strokeWidth={1.2} />
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={pad.top + ph} stroke="var(--muted)" strokeDasharray="4 3" strokeWidth={1.2} />

        {/* Quadrant corner tags matching LISA_COLORS */}
        <text x={pad.left + pw - 8} y={pad.top + 16} textAnchor="end" fontSize={10.5} fontWeight={700} fill={LISA_COLORS.HH}>HH</text>
        <text x={pad.left + 8} y={pad.top + 16} textAnchor="start" fontSize={10.5} fontWeight={700} fill={LISA_COLORS.LH}>LH</text>
        <text x={pad.left + 8} y={pad.top + ph - 8} textAnchor="start" fontSize={10.5} fontWeight={700} fill={LISA_COLORS.LL}>LL</text>
        <text x={pad.left + pw - 8} y={pad.top + ph - 8} textAnchor="end" fontSize={10.5} fontWeight={700} fill={LISA_COLORS.HL}>HL</text>

        {z.map((zi, i) => {
          const wzi = wz[i] ?? 0;
          const autoQuad = zi >= 0 ? (wzi >= 0 ? "HH" : "HL") : (wzi >= 0 ? "LH" : "LL");
          const c = (cats && cats[i]) || autoQuad;
          if (activeFilter && c !== activeFilter) return null;
          return (
            <circle
              key={i}
              cx={sx(zi)}
              cy={sy(wzi)}
              r={c === "NS" ? 2.2 : 3.2}
              fill={LISA_COLORS[c] ?? "#cbd5e1"}
              fillOpacity={c === "NS" ? 0.45 : 0.88}
              onMouseEnter={() => setHoverIdx(i)}
            />
          );
        })}

        <line
          x1={sx(-maxAbs)}
          y1={sy(-maxAbs * moranI)}
          x2={sx(maxAbs)}
          y2={sy(maxAbs * moranI)}
          stroke="var(--ink)"
          strokeWidth={2}
        />
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {xLabel}
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          {yLabel}
        </text>
      </svg>
      <div className="chart-legend-row">
        {[
          { k: "HH", lbl: "HH · Núcleo cálido" },
          { k: "LL", lbl: "LL · Núcleo frío" },
          { k: "HL", lbl: "HL · Atípico alto" },
          { k: "LH", lbl: "LH · Atípico bajo" },
          { k: "NS", lbl: "NS · No significativo" },
        ].map((it) => (
          <span key={it.k} className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 8, height: 8, borderRadius: "999px", background: LISA_COLORS[it.k], display: "inline-block" }} />
            <span>{it.lbl}</span>
          </span>
        ))}
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px solid var(--ink)", display: "inline-block" }} />
          <span>Pendiente = {moranI.toFixed(4)}</span>
        </span>
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          Unidad #{hoverIdx + 1} · Categoría {(cats && cats[hoverIdx]) || ((z[hoverIdx] ?? 0) >= 0 ? ((wz[hoverIdx] ?? 0) >= 0 ? "HH" : "HL") : ((wz[hoverIdx] ?? 0) >= 0 ? "LH" : "LL"))} · z = {z[hoverIdx]?.toFixed(3)} · Wz = {wz[hoverIdx]?.toFixed(3)}
        </div>
      ) : null}
    </div>
  );
}

export function LisaDistanceSensitivityChart({
  title,
  rows,
}: {
  title: string;
  rows: Array<{ band_km: number; moran_i: number; hh_raw: number; ll_raw: number; hh_fdr: number; ll_fdr: number }>;
}) {
  const titleId = useId();
  if (!rows.length) return null;

  const w = 520;
  const h = 240;
  const pad = { top: 24, right: 54, bottom: 42, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;
  const maxCnt = Math.max(...rows.flatMap((r) => [r.hh_fdr, r.ll_fdr]), 20) * 1.12;
  const grpW = pw / rows.length;
  const syC = (c: number) => pad.top + ph - (c / maxCnt) * ph;
  const syM = (mi: number) => pad.top + ph - Math.max(0, Math.min(1, mi)) * ph;
  const yTicks = niceTicks(0, maxCnt, 5);

  const moranPath = rows
    .map((r, i) => `${i === 0 ? "M" : "L"}${(pad.left + (i + 0.5) * grpW).toFixed(1)},${syM(r.moran_i).toFixed(1)}`)
    .join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Evolución de focos LISA (HH y LL con filtro FDR) e I de Moran al ampliar la banda de distancia (07_MatrizCorrelacion).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 660, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`lds-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={syC(tv)} y2={syC(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={syC(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}
        {[0, 0.25, 0.5, 0.75, 1].map((mv) => (
          <text key={`ldm-${mv}`} x={pad.left + pw + 7} y={syM(mv) + 3.5} fontSize={9.2} fill="#0072b2">
            {mv.toFixed(2)}
          </text>
        ))}
        {rows.map((r, i) => {
          const cx = pad.left + (i + 0.5) * grpW;
          const bw = Math.min(26, grpW * 0.28);
          return (
            <g key={r.band_km}>
              <rect x={cx - bw - 2} y={syC(r.hh_fdr)} width={bw} height={Math.max(2, pad.top + ph - syC(r.hh_fdr))} fill={LISA_COLORS.HH} fillOpacity={0.82} />
              <rect x={cx + 2} y={syC(r.ll_fdr)} width={bw} height={Math.max(2, pad.top + ph - syC(r.ll_fdr))} fill={LISA_COLORS.LL} fillOpacity={0.82} />
              <text x={cx} y={h - 22} textAnchor="middle" fontSize={9.8} fontWeight={600} fill="var(--ink)">
                {r.band_km} km
              </text>
            </g>
          );
        })}
        <path d={moranPath} fill="none" stroke="#0072b2" strokeWidth={2.4} />
        {rows.map((r, i) => {
          const cx = pad.left + (i + 0.5) * grpW;
          return <circle key={`mpt-${r.band_km}`} cx={cx} cy={syM(r.moran_i)} r={4.2} fill="#0072b2" stroke="#ffffff" strokeWidth={1.3} />;
        })}
        <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Umbral de banda de distancia (km)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Celdas LISA (FDR)
        </text>
        <text x={w - 12} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="#0072b2" transform={`rotate(-90 ${w - 12} ${pad.top + ph / 2})`}>
          I de Moran
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: LISA_COLORS.HH, display: "inline-block" }} />
          <span>Celdas HH (FDR)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: LISA_COLORS.LL, display: "inline-block" }} />
          <span>Celdas LL (FDR)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.4px solid #0072b2", display: "inline-block" }} />
          <span>I de Moran global</span>
        </span>
      </div>
    </div>
  );
}

export function AnselinDecisionTreeChart({
  branch,
  lmTests,
}: {
  branch: string;
  lmTests: Array<{ key: string; label: string; stat: number; p_val: number; significant: boolean }>;
}) {
  const titleId = useId();
  const findTest = (k: string) => lmTests.find((t) => t.key === k);
  const lmLag = findTest("lm_lag");
  const lmErr = findTest("lm_error");
  const rLag = findTest("rlm_lag");
  const rErr = findTest("rlm_error");

  const nodeBox = (x: number, y: number, w: number, h: number, lbl: string, sub: string, active: boolean) => (
    <g>
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={7}
        fill={active ? "rgba(0, 114, 178, 0.14)" : "var(--surface-alt)"}
        stroke={active ? "#0072b2" : "var(--border)"}
        strokeWidth={active ? 2.2 : 1.1}
      />
      <text x={x + w / 2} y={y + 18} textAnchor="middle" fontSize={10.5} fontWeight={700} fill="var(--ink)">
        {lbl}
      </text>
      <text x={x + w / 2} y={y + 32} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
        {sub}
      </text>
    </g>
  );

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>Árbol de decisión de Multiplicadores de Lagrange (Anselin)</h3>
      <p className="kpi-note">
        Ruta diagnóstica activa resaltada en azul a partir de los residuos OLS (#/15/09–10).
      </p>
      <svg
        viewBox="0 0 680 236"
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 740, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>Árbol de decisión de Anselin (LM-Lag vs LM-Error)</title>
        <line x1={340} y1={48} x2={150} y2={84} stroke="var(--muted)" strokeWidth={1.4} />
        <line x1={340} y1={48} x2={530} y2={84} stroke="var(--muted)" strokeWidth={1.4} />
        <line x1={150} y1={126} x2={105} y2={166} stroke="var(--muted)" strokeWidth={1.4} />
        <line x1={530} y1={126} x2={575} y2={166} stroke="var(--muted)" strokeWidth={1.4} />
        <line x1={150} y1={126} x2={340} y2={166} stroke="var(--muted)" strokeWidth={1.4} />
        <line x1={530} y1={126} x2={340} y2={166} stroke="var(--muted)" strokeWidth={1.4} />

        <text x={232} y={66} fontSize={8.8} fill="var(--muted)">Si LM-Lag (p &lt; 0,05)</text>
        <text x={410} y={66} fontSize={8.8} fill="var(--muted)">Si LM-Error (p &lt; 0,05)</text>
        <text x={72} y={150} fontSize={8.5} fill="var(--muted)">Solo Lag</text>
        <text x={305} y={150} fontSize={8.5} fill="var(--muted)">Ambos p &lt; 0,05 → Robusto</text>
        <text x={552} y={150} fontSize={8.5} fill="var(--muted)">Solo Error</text>

        {nodeBox(245, 6, 190, 42, "OLS Base (Moran residuos)", "Evaluar LM-Lag y LM-Error", true)}
        {nodeBox(50, 84, 200, 42, `LM-Lag = ${lmLag ? lmLag.stat.toFixed(1) : "—"}`, `p = ${lmLag ? lmLag.p_val.toFixed(4) : "—"}`, branch === "LM_LAG" || branch === "RLM_LAG" || branch === "BOTH_RLM")}
        {nodeBox(430, 84, 200, 42, `LM-Error = ${lmErr ? lmErr.stat.toFixed(1) : "—"}`, `p = ${lmErr ? lmErr.p_val.toFixed(4) : "—"}`, branch === "LM_ERR" || branch === "RLM_ERR" || branch === "BOTH_RLM")}

        {nodeBox(15, 166, 185, 48, "Modelo SAR / SLM", "Dependencia en Wy", branch === "LM_LAG" || branch === "RLM_LAG")}
        {nodeBox(235, 166, 210, 48, "RLM-Lag / RLM-Error / SDM", `RLag=${rLag ? rLag.p_val.toFixed(3) : "—"} · RErr=${rErr ? rErr.p_val.toFixed(3) : "—"}`, branch === "BOTH_RLM" || branch === "OLS_OK")}
        {nodeBox(480, 166, 185, 48, "Modelo SEM", "Error espacial λWu", branch === "LM_ERR" || branch === "RLM_ERR")}
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 12, height: 10, border: "2px solid #0072b2", background: "rgba(0,114,178,0.14)", display: "inline-block" }} />
          <span>Ruta diagnóstica activa</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 12, height: 10, border: "1px solid var(--border)", background: "var(--surface-alt)", display: "inline-block" }} />
          <span>Rama alternativa no seleccionada</span>
        </span>
      </div>
    </div>
  );
}

export function ResidualBoxplotChart({
  title,
  subtitle,
  groups,
  compareGroups,
  compareLabels = ["OLS / IID", "BYM"],
  unit = "residuo",
}: {
  title: string;
  subtitle?: string;
  groups: Array<{ group: string; n: number; min: number; q1: number; median: number; q3: number; max: number; mean: number }>;
  compareGroups?: Array<{ group: string; n: number; min: number; q1: number; median: number; q3: number; max: number; mean: number }>;
  compareLabels?: [string, string];
  unit?: string;
}) {
  const titleId = useId();
  if (!groups.length) return null;

  const hasCmp = Boolean(compareGroups && compareGroups.length === groups.length);
  const w = 540;
  const rowH = hasCmp ? 34 : 24;
  const pad = { top: 22, right: 20, bottom: 42, left: 165 };
  const h = pad.top + pad.bottom + groups.length * rowH;
  const pw = w - pad.left - pad.right;

  const allVals = [
    ...groups.flatMap((g) => [g.min, g.max]),
    ...(compareGroups ? compareGroups.flatMap((g) => [g.min, g.max]) : []),
    0,
  ];
  const minV = Math.min(...allVals);
  const maxV = Math.max(...allVals, minV + 1e-3);
  const sx = (v: number) => pad.left + ((v - minV) / (maxV - minV)) * pw;
  const xTicks = niceTicks(minV, maxV, 5);

  const drawBox = (g: typeof groups[number], cy: number, col: string) => (
    <g>
      <line x1={sx(g.min)} x2={sx(g.max)} y1={cy} y2={cy} stroke={col} strokeWidth={1.4} />
      <line x1={sx(g.min)} x2={sx(g.min)} y1={cy - 4} y2={cy + 4} stroke={col} strokeWidth={1.4} />
      <line x1={sx(g.max)} x2={sx(g.max)} y1={cy - 4} y2={cy + 4} stroke={col} strokeWidth={1.4} />
      <rect x={sx(g.q1)} y={cy - 5.5} width={Math.max(2, sx(g.q3) - sx(g.q1))} height={11} fill={col} fillOpacity={0.28} stroke={col} strokeWidth={1.4} />
      <line x1={sx(g.median)} x2={sx(g.median)} y1={cy - 5.5} y2={cy + 5.5} stroke="var(--ink)" strokeWidth={2} />
    </g>
  );

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      {subtitle ? <p className="kpi-note">{subtitle}</p> : null}
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={groups.length * rowH} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`rb-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + groups.length * rowH} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv)}
            </text>
          </g>
        ))}
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={pad.top + groups.length * rowH} stroke="var(--ink)" strokeDasharray="4 3" strokeWidth={1.3} />
        {groups.map((g, i) => {
          const yBase = pad.top + i * rowH + rowH * 0.5;
          return (
            <g key={g.group}>
              <text x={pad.left - 8} y={yBase + 3} textAnchor="end" fontSize={9.2} fill="var(--ink)">
                {g.group} ({g.n})
              </text>
              {hasCmp && compareGroups ? (
                <>
                  {drawBox(g, yBase - 6, "#d55e00")}
                  {drawBox(compareGroups[i], yBase + 7, "#009e73")}
                </>
              ) : (
                drawBox(g, yBase, "#0072b2")
              )}
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Residuo del modelo ({unit})
        </text>
      </svg>
      <div className="chart-legend-row">
        {hasCmp ? (
          <>
            <span className="chart-legend-item">
              <span aria-hidden="true" style={{ width: 10, height: 10, background: "#d55e00", opacity: 0.55, border: "1px solid #d55e00", display: "inline-block" }} />
              <span>{compareLabels[0]}</span>
            </span>
            <span className="chart-legend-item">
              <span aria-hidden="true" style={{ width: 10, height: 10, background: "#009e73", opacity: 0.55, border: "1px solid #009e73", display: "inline-block" }} />
              <span>{compareLabels[1]}</span>
            </span>
          </>
        ) : (
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", opacity: 0.45, border: "1px solid #0072b2", display: "inline-block" }} />
            <span>Caja Q1–Q3 y bigotes Mín–Máx</span>
          </span>
        )}
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 2, height: 10, background: "var(--ink)", display: "inline-block" }} />
          <span>Mediana territorial</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.5px dashed var(--ink)", display: "inline-block" }} />
          <span>Sesgo cero (y − ŷ = 0)</span>
        </span>
      </div>
    </div>
  );
}

export function ZoneHistogramComparisonChart({
  title,
  bins,
  unit,
}: {
  title: string;
  bins: Array<{ x0: number; x1: number; coastal_density: number; andean_density: number }>;
  unit: string;
}) {
  const titleId = useId();
  if (!bins.length) return null;

  const w = 500;
  const h = 235;
  const pad = { top: 22, right: 20, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minX = bins[0].x0;
  const maxX = Math.max(bins[bins.length - 1].x1, minX + 1e-6);
  const maxD = Math.max(...bins.flatMap((b) => [b.coastal_density, b.andean_density]), 0.05) * 1.1;
  const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX)) * pw;
  const sy = (d: number) => pad.top + ph - (d / maxD) * ph;
  const xTicks = niceTicks(minX, maxX, 5);
  const yTicks = niceTicks(0, maxD, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Contraste de regímenes distributivos (Pacífico–Marítimo vs. Cordillera de los Andes, 09_SpatialRegression).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 640, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`zhy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`zhx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv)}
          </text>
        ))}
        {bins.map((b, i) => {
          const x0 = sx(b.x0);
          const x1 = sx(b.x1);
          const bw = Math.max(2, x1 - x0 - 1);
          return (
            <g key={i}>
              <rect x={x0 + 0.5} y={sy(b.coastal_density)} width={bw} height={Math.max(0, pad.top + ph - sy(b.coastal_density))} fill="#0072b2" fillOpacity={0.45} stroke="#0072b2" strokeWidth={1.2} />
              <rect x={x0 + 0.5} y={sy(b.andean_density)} width={bw} height={Math.max(0, pad.top + ph - sy(b.andean_density))} fill="none" stroke="#d55e00" strokeWidth={2.2} />
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Variable respuesta ({unit})
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Densidad empírica
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", opacity: 0.45, border: "1px solid #0072b2", display: "inline-block" }} />
          <span>Sector Marítimo + Pacífico–Chocó</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, border: "2px solid #d55e00", display: "inline-block" }} />
          <span>Andes (Occidentales + Orientales)</span>
        </span>
      </div>
    </div>
  );
}

export function SimpsonParadoxScatter({
  title,
  lines,
  samples,
  yLabel = "Respuesta areal",
}: {
  title: string;
  lines: Array<{ group: string; n: number; slope: number; intercept: number; r2: number; p_val: number; x_min: number; x_max: number }>;
  samples: Array<{ x: number; y: number; group: string }>;
  yLabel?: string;
}) {
  const titleId = useId();
  const clipGlobal = useId();
  const clipGroup = useId();
  if (!samples.length || !lines.length) return null;

  const w = 440;
  const h = 275;
  const pad = { top: 26, right: 16, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minX = Math.min(...samples.map((p) => p.x));
  const maxX = Math.max(...samples.map((p) => p.x), minX + 1);
  const ysAll = samples.map((p) => p.y);
  const minY = Math.min(...ysAll) - 0.1;
  const maxY = Math.max(...ysAll) + 0.1;

  const sx = (x: number) => pad.left + ((x - minX) / (maxX - minX)) * pw;
  const sy = (y: number) => pad.top + ph - ((y - minY) / (maxY - minY || 1)) * ph;
  const xTicks = niceTicks(minX, maxX, 5);
  const yTicks = niceTicks(minY, maxY, 5);
  const globalLine = lines.find((l) => l.group.startsWith("Global")) ?? lines[0];
  const groupLines = lines.filter((l) => !l.group.startsWith("Global"));

  const renderPanel = (panelTitle: string, showGroups: boolean, clipId: string) => (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      role="img"
      aria-label={panelTitle}
      style={{ width: "100%", height: "auto", display: "block" }}
    >
      <defs>
        <clipPath id={clipId}>
          <rect x={pad.left} y={pad.top} width={pw} height={ph} />
        </clipPath>
      </defs>
      <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
      {yTicks.map((tv) => (
        <g key={`sy-${tv}`}>
          <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
          <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9} fill="var(--muted)">
            {fmtTick(tv, 1)}
          </text>
        </g>
      ))}
      {xTicks.map((tv) => (
        <g key={`sx-${tv}`}>
          <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + ph} stroke="var(--border)" strokeDasharray="3 3" />
          <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9} fill="var(--muted)">
            {fmtTick(tv, 0)}
          </text>
        </g>
      ))}
      <text x={pad.left + pw / 2} y={16} textAnchor="middle" fontSize={10.8} fontWeight={700} fill="var(--ink)">
        {panelTitle}
      </text>
      <g clipPath={`url(#${clipId})`}>
        {samples.map((p, i) => (
          <circle
            key={i}
            cx={sx(p.x)}
            cy={sy(p.y)}
            r={2.4}
            fill={showGroups ? MACRO_COLORS[p.group] ?? "#64748b" : "#0072b2"}
            fillOpacity={0.55}
          />
        ))}
        {!showGroups ? (
          <line
            x1={sx(globalLine.x_min)}
            y1={sy(globalLine.intercept + globalLine.slope * globalLine.x_min)}
            x2={sx(globalLine.x_max)}
            y2={sy(globalLine.intercept + globalLine.slope * globalLine.x_max)}
            stroke="var(--ink)"
            strokeWidth={2.5}
            strokeDasharray="6 4"
          />
        ) : (
          groupLines.map((ln) => (
            <line
              key={ln.group}
              x1={sx(ln.x_min)}
              y1={sy(ln.intercept + ln.slope * ln.x_min)}
              x2={sx(ln.x_max)}
              y2={sy(ln.intercept + ln.slope * ln.x_max)}
              stroke={MACRO_COLORS[ln.group] ?? "#334155"}
              strokeWidth={2.3}
            />
          ))
        )}
      </g>
      <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={9.6} fill="var(--muted)">
        Distancia a la costa (km)
      </text>
      <text x={13} y={pad.top + ph / 2} textAnchor="middle" fontSize={9.6} fill="var(--muted)" transform={`rotate(-90 13 ${pad.top + ph / 2})`}>
        {yLabel}
      </text>
    </svg>
  );

  return (
    <div className="card" aria-labelledby={titleId}>
      <h3 id={titleId} style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Panel dual (#/17/01–03): tendencia global agregada (izquierda) frente a pendientes estructurales dentro de cada macrorregión (derecha).
      </p>
      <div className="panel-grid-2">
        {renderPanel(`Modelo agregado (β = ${globalLine.slope.toFixed(4)})`, false, clipGlobal)}
        {renderPanel("Desagregado por 5 macrorregiones", true, clipGroup)}
      </div>
      <div className="chart-legend-row">
        {lines.map((ln) => {
          const isGlob = ln.group.startsWith("Global");
          return (
            <span key={ln.group} className="chart-legend-item">
              <span
                aria-hidden="true"
                style={{
                  width: 14,
                  height: 0,
                  borderTop: isGlob ? "2.4px dashed var(--ink)" : `2.4px solid ${MACRO_COLORS[ln.group] ?? "#334155"}`,
                  display: "inline-block",
                }}
              />
              <span>{ln.group}: β = {ln.slope.toFixed(4)}</span>
            </span>
          );
        })}
      </div>
    </div>
  );
}

export function MultilevelArchitecturesChart({
  title,
  archDemo,
  yLabel,
}: {
  title: string;
  archDemo: {
    x_min: number;
    x_max: number;
    y_min: number;
    y_max: number;
    global_line: { x1: number; x2: number; y1: number; y2: number };
    fixed_intercept: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
    random_slope: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
    random_both: Array<{ group: string; x1: number; x2: number; y1: number; y2: number }>;
  };
  yLabel: string;
}) {
  const titleId = useId();
  const clipArch = useId();
  const w = 260;
  const h = 180;
  const pad = { top: 24, right: 12, bottom: 32, left: 40 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const sx = (x: number) => pad.left + ((x - archDemo.x_min) / Math.max(archDemo.x_max - archDemo.x_min, 1)) * pw;
  const sy = (y: number) => pad.top + ph - ((y - archDemo.y_min) / Math.max(archDemo.y_max - archDemo.y_min, 1e-4)) * ph;
  const xTicks = niceTicks(archDemo.x_min, archDemo.x_max, 3);
  const yTicks = niceTicks(archDemo.y_min, archDemo.y_max, 3);

  const panels = [
    { lbl: "1. No jerárquico (OLS global)", lines: [{ group: "Global", ...archDemo.global_line }], isGlob: true },
    { lbl: "2. Intercepto aleatorio (Efectos fijos)", lines: archDemo.fixed_intercept, isGlob: false },
    { lbl: "3. Pendiente aleatoria (Regímenes)", lines: archDemo.random_slope, isGlob: false },
    { lbl: "4. Intercepto y pendiente aleatorios", lines: archDemo.random_both, isGlob: false },
  ];

  return (
    <div className="card" aria-labelledby={titleId}>
      <h3 id={titleId} style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Las cuatro arquitecturas multinivel (#/17/08–14) ajustadas directamente sobre nuestras celdas (distancia a la costa vs. {yLabel}).
      </p>
      <div className="panel-grid-2">
        {panels.map((p, idx) => (
          <svg
            key={p.lbl}
            viewBox={`0 0 ${w} ${h}`}
            role="img"
            aria-label={p.lbl}
            style={{ width: "100%", height: "auto", display: "block" }}
          >
            <defs>
              <clipPath id={`${clipArch}-${idx}`}>
                <rect x={pad.left} y={pad.top} width={pw} height={ph} />
              </clipPath>
            </defs>
            <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
            {yTicks.map((tv) => (
              <text key={`ay-${tv}`} x={pad.left - 5} y={sy(tv) + 3} textAnchor="end" fontSize={8} fill="var(--muted)">
                {fmtTick(tv, 1)}
              </text>
            ))}
            {xTicks.map((tv) => (
              <text key={`ax-${tv}`} x={sx(tv)} y={h - 14} textAnchor="middle" fontSize={8} fill="var(--muted)">
                {fmtTick(tv, 0)}
              </text>
            ))}
            <text x={pad.left + pw / 2} y={14} textAnchor="middle" fontSize={9.2} fontWeight={700} fill="var(--ink)">
              {p.lbl}
            </text>
            <g clipPath={`url(#${clipArch}-${idx})`}>
              {p.lines.map((ln) => (
                <line
                  key={ln.group}
                  x1={sx(ln.x1)}
                  y1={sy(ln.y1)}
                  x2={sx(ln.x2)}
                  y2={sy(ln.y2)}
                  stroke={p.isGlob ? "var(--ink)" : MACRO_COLORS[ln.group] ?? "#0072b2"}
                  strokeWidth={2}
                  strokeDasharray={p.isGlob ? "5 3" : undefined}
                />
              ))}
            </g>
            <text x={pad.left + pw / 2} y={h - 3} textAnchor="middle" fontSize={8} fill="var(--muted)">
              Distancia costa (km)
            </text>
          </svg>
        ))}
      </div>
      <div className="chart-legend-row">
        {Object.entries(MACRO_COLORS).map(([m, col]) => (
          <span key={m} className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 12, height: 0, borderTop: `2.4px solid ${col}`, display: "inline-block" }} />
            <span>{m}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

export function MultilevelCaterpillarChart({
  title,
  intercepts,
  iccNull,
  iccCond,
  unit = "",
}: {
  title: string;
  intercepts: Array<{ dept_id?: string; department: string; macroregion: string; n_cells: number; random_intercept: number; se?: number }>;
  iccNull: number;
  iccCond: number;
  unit?: string;
}) {
  const titleId = useId();
  if (!intercepts.length) return null;

  const w = 540;
  const rowH = 17;
  const h = 58 + intercepts.length * rowH;
  const pad = { top: 22, right: 26, bottom: 40, left: 160 };
  const pw = w - pad.left - pad.right;
  const maxAbs = Math.max(
    ...intercepts.map((r) => Math.abs(r.random_intercept) + 1.96 * (r.se ?? 0)),
    0.2
  );
  const sx = (v: number) => pad.left + ((v + maxAbs) / (2 * maxAbs)) * pw;
  const xTicks = niceTicks(-maxAbs, maxAbs, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Efectos aleatorios departamentales û_j e intervalos de confianza 95 % · ICC nulo ={" "}
        {(iccNull * 100).toFixed(1)} % · ICC condicional = {(iccCond * 100).toFixed(1)} %.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 660, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={h - pad.top - pad.bottom} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`mc-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={h - pad.bottom} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={h - pad.bottom} stroke="var(--ink)" strokeDasharray="4 4" strokeWidth={1.3} />
        {intercepts.map((it, idx) => {
          const y = pad.top + 10 + idx * rowH;
          const xv = sx(it.random_intercept);
          const ciHalf = 1.96 * (it.se ?? 0);
          const xLo = sx(Math.max(-maxAbs, it.random_intercept - ciHalf));
          const xHi = sx(Math.min(maxAbs, it.random_intercept + ciHalf));
          const col = it.random_intercept >= 0 ? "#0072b2" : "#d55e00";
          return (
            <g key={it.department}>
              <text x={pad.left - 8} y={y + 3.5} textAnchor="end" fontSize={9.2} fill="var(--ink)">
                {it.department} ({it.n_cells})
              </text>
              <line x1={xLo} x2={xHi} y1={y} y2={y} stroke={col} strokeWidth={2} strokeOpacity={0.75} />
              <line x1={xLo} x2={xLo} y1={y - 3} y2={y + 3} stroke={col} strokeWidth={1.3} />
              <line x1={xHi} x2={xHi} y1={y - 3} y2={y + 3} stroke={col} strokeWidth={1.3} />
              <circle cx={xv} cy={y} r={3.5} fill={col} stroke="#ffffff" strokeWidth={0.9} />
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Desviación aleatoria del intercepto departamental û_j{unit ? ` (${unit})` : ""}
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#0072b2", display: "inline-block" }} />
          <span>Intercepto departamental positivo (û_j ≥ 0)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#d55e00", display: "inline-block" }} />
          <span>Intercepto departamental negativo (û_j &lt; 0)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.5px dashed var(--ink)", display: "inline-block" }} />
          <span>Media global = 0 · barras indican IC 95 %</span>
        </span>
      </div>
    </div>
  );
}

export function GwrBandwidthCurveChart({
  title,
  bwCurve,
  optBw,
}: {
  title: string;
  bwCurve: Array<{ bw: number; aicc: number; r2_adj: number }>;
  optBw: number;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!bwCurve.length) return null;

  const w = 490;
  const h = 240;
  const pad = { top: 22, right: 20, bottom: 42, left: 60 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minBw = Math.min(...bwCurve.map((b) => b.bw), optBw);
  const maxBw = Math.max(...bwCurve.map((b) => b.bw), optBw, minBw + 1);
  const aics = bwCurve.map((b) => b.aicc);
  const minA = Math.min(...aics);
  const maxA = Math.max(...aics, minA + 1);

  const sx = (bw: number) => pad.left + ((bw - minBw) / (maxBw - minBw)) * pw;
  const sy = (a: number) => pad.top + ph - ((a - minA) / (maxA - minA)) * ph;
  const xTicks = niceTicks(minBw, maxBw, 5);
  const yTicks = niceTicks(minA, maxA, 5);

  const path = bwCurve.map((b, i) => `${i === 0 ? "M" : "L"}${sx(b.bw).toFixed(1)},${sy(b.aicc).toFixed(1)}`).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">El mínimo del criterio AICc identifica el ancho de banda óptimo (k* ≈ {Math.round(optBw)} vecinos).</p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", maxWidth: 620, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`gy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 0)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`gx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {Math.round(tv)}
          </text>
        ))}
        <path d={path} fill="none" stroke="#0072b2" strokeWidth={2.3} />
        {bwCurve.map((b, idx) => (
          <circle key={b.bw} cx={sx(b.bw)} cy={sy(b.aicc)} r={4.2} fill="#0072b2" stroke="#ffffff" strokeWidth={1.1} onMouseEnter={() => setHoverIdx(idx)} />
        ))}
        <line x1={sx(optBw)} x2={sx(optBw)} y1={pad.top} y2={pad.top + ph} stroke="#dc2626" strokeDasharray="4 3" strokeWidth={1.9} />
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Ancho de banda adaptativo (k vecinos)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Criterio AICc
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.3px solid #0072b2", display: "inline-block" }} />
          <span>Curva AICc</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #dc2626", display: "inline-block" }} />
          <span>Óptimo GWR (k* = {Math.round(optBw)} vecinos)</span>
        </span>
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          k = {bwCurve[hoverIdx].bw} vecinos · AICc = {bwCurve[hoverIdx].aicc.toFixed(1)} · R² ajustado = {bwCurve[hoverIdx].r2_adj.toFixed(4)}
        </div>
      ) : null}
    </div>
  );
}

export function GwrKernelDecayChart({
  title,
  optBw,
}: {
  title: string;
  optBw: number;
}) {
  const titleId = useId();
  const w = 480;
  const h = 230;
  const pad = { top: 22, right: 20, bottom: 42, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const xs = Array.from({ length: 61 }, (_, i) => i / 50); // u = d / b from 0 to 1.2
  const sx = (u: number) => pad.left + (u / 1.2) * pw;
  const sy = (wt: number) => pad.top + ph - wt * ph;

  const bisqPath = xs
    .map((u, i) => {
      const val = u < 1 ? (1 - u * u) ** 2 : 0;
      return `${i === 0 ? "M" : "L"}${sx(u).toFixed(1)},${sy(val).toFixed(1)}`;
    })
    .join(" ");
  const gaussPath = xs
    .map((u, i) => {
      const val = Math.exp(-0.5 * u * u);
      return `${i === 0 ? "M" : "L"}${sx(u).toFixed(1)},${sy(val).toFixed(1)}`;
    })
    .join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Decaimiento de ponderación espacial w(d) según razón distancia/ancho de banda (d/b) · #/18/03 y #/18/09–10.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 620, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {[0, 0.25, 0.5, 0.75, 1].map((yv) => (
          <g key={`kdy-${yv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(yv)} y2={sy(yv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(yv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {yv.toFixed(2)}
            </text>
          </g>
        ))}
        {[0, 0.25, 0.5, 0.75, 1.0, 1.2].map((xv) => (
          <text key={`kdx-${xv}`} x={sx(xv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {xv.toFixed(2)}
          </text>
        ))}
        <line x1={sx(1.0)} x2={sx(1.0)} y1={pad.top} y2={pad.top + ph} stroke="#dc2626" strokeDasharray="4 3" strokeWidth={1.6} />
        <path d={gaussPath} fill="none" stroke="#0072b2" strokeWidth={2.2} strokeDasharray="5 3" />
        <path d={bisqPath} fill="none" stroke="#d55e00" strokeWidth={2.5} />
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Distancia normalizada al ancho de banda (d / b, con k* = {Math.round(optBw)})
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Peso geográfico w(d)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #d55e00", display: "inline-block" }} />
          <span>Bicuadrado: (1 − (d/b)²)² · cero exacto para d ≥ b</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.2px dashed #0072b2", display: "inline-block" }} />
          <span>Gaussiano: exp(−½(d/b)²)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.6px dashed #dc2626", display: "inline-block" }} />
          <span>Frontera b (d/b = 1)</span>
        </span>
      </div>
    </div>
  );
}

export function MgwrBandwidthBarChart({
  title,
  summary,
}: {
  title: string;
  summary: Array<{ key: string; label: string; bw_opt: number; scale_regime: string }>;
}) {
  const titleId = useId();
  if (!summary.length) return null;

  const w = 580;
  const h = 58 + summary.length * 34;
  const pad = { top: 20, right: 56, bottom: 42, left: 235 };
  const pw = w - pad.left - pad.right;
  const maxBw = Math.max(...summary.map((s) => s.bw_opt), 775);
  const sx = (v: number) => pad.left + (v / maxBw) * pw;
  const xTicks = niceTicks(0, maxBw, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">Escala espacial específica seleccionada por MGWR para cada predictor (#/18/08).</p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={h - pad.top - pad.bottom} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`mgx-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={h - pad.bottom} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}
        {summary.map((s, i) => {
          const y = pad.top + 8 + i * 34;
          const bw = (s.bw_opt / maxBw) * pw;
          const col = s.bw_opt < 120 ? "#d55e00" : s.bw_opt < 400 ? "#e69f00" : "#0072b2";
          return (
            <g key={s.key}>
              <text x={pad.left - 8} y={y + 13} textAnchor="end" fontSize={9.6} fill="var(--ink)">
                {s.label}
              </text>
              <rect x={pad.left} y={y + 1} width={Math.max(4, bw)} height={18} rx={3} fill={col} fillOpacity={0.86} />
              <text x={pad.left + bw + 6} y={y + 13} fontSize={9.5} fontWeight={600} fill="var(--ink)">
                {Math.round(s.bw_opt)} ({s.scale_regime.split(" ")[0]})
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Ancho de banda óptimo MGWR (máx. 775 celdas = proceso global)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#d55e00", display: "inline-block" }} />
          <span>Local (&lt; 120 celdas)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#e69f00", display: "inline-block" }} />
          <span>Regional (120–400 celdas)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", display: "inline-block" }} />
          <span>Global (&gt; 400 celdas)</span>
        </span>
      </div>
    </div>
  );
}

export function SarHierarchyDiagram({
  tournament,
  bestModel,
}: {
  tournament: Array<{ key: string; aic: number; rho: number; lambda: number }>;
  bestModel: string;
}) {
  const titleId = useId();
  const findM = (k: string) => tournament.find((r) => r.key === k);

  const box = (x: number, y: number, w: number, h: number, key: string, eq: string) => {
    const m = findM(key);
    const act = bestModel === key;
    return (
      <g key={key}>
        <rect
          x={x}
          y={y}
          width={w}
          height={h}
          rx={6}
          fill={act ? "rgba(0, 158, 115, 0.16)" : "var(--surface-alt)"}
          stroke={act ? "#009e73" : "var(--border)"}
          strokeWidth={act ? 2.3 : 1.1}
        />
        <text x={x + w / 2} y={y + 15} textAnchor="middle" fontSize={10.2} fontWeight={700} fill="var(--ink)">
          {key} {m ? `(AIC ${m.aic.toFixed(0)})` : ""}
        </text>
        <text x={x + w / 2} y={y + 28} textAnchor="middle" fontSize={8.5} fill="var(--muted)">
          {eq}
        </text>
      </g>
    );
  };

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>Jerarquía formal de la familia espacial SAR (#/20/02)</h3>
      <p className="kpi-note">
        El modelo general de Manski (GNS) anida los siete modelos restantes al imponer restricciones (θ = 0, ρ = 0 o λ = 0).
      </p>
      <svg
        viewBox="0 0 680 250"
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 740, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>Jerarquía anidada de modelos espaciales GNS a OLS</title>
        {/* GNS -> SDM, SAC, SDEM */}
        <line x1={340} y1={42} x2={120} y2={70} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={340} y1={42} x2={340} y2={70} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={340} y1={42} x2={560} y2={70} stroke="var(--muted)" strokeWidth={1.3} />
        {/* Middle -> SAR, SLX, SEM */}
        <line x1={120} y1={106} x2={120} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={120} y1={106} x2={340} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={340} y1={106} x2={120} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={340} y1={106} x2={560} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={560} y1={106} x2={340} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={560} y1={106} x2={560} y2={136} stroke="var(--muted)" strokeWidth={1.3} />
        {/* Bottom -> OLS */}
        <line x1={120} y1={172} x2={340} y2={202} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={340} y1={172} x2={340} y2={202} stroke="var(--muted)" strokeWidth={1.3} />
        <line x1={560} y1={172} x2={340} y2={202} stroke="var(--muted)" strokeWidth={1.3} />

        {box(235, 6, 210, 36, "GNS", "ρWy + Xβ + WXθ + λWu")}
        {box(35, 70, 170, 36, "SDM", "λ = 0 (ρWy + WXθ)")}
        {box(255, 70, 170, 36, "SAC", "θ = 0 (ρWy + λWu)")}
        {box(475, 70, 170, 36, "SDEM", "ρ = 0 (WXθ + λWu)")}
        {box(35, 136, 170, 36, "SAR", "θ = λ = 0 (ρWy)")}
        {box(255, 136, 170, 36, "SLX", "ρ = λ = 0 (WXθ)")}
        {box(475, 136, 170, 36, "SEM", "ρ = θ = 0 (λWu)")}
        {box(245, 202, 190, 36, "OLS", "ρ = θ = λ = 0")}
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 12, height: 10, border: "2px solid #009e73", background: "rgba(0,158,115,0.16)", display: "inline-block" }} />
          <span>Mejor AIC del torneo ({bestModel})</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 12, height: 10, border: "1px solid var(--border)", background: "var(--surface-alt)", display: "inline-block" }} />
          <span>Especificación anidada</span>
        </span>
      </div>
    </div>
  );
}

export function ResidualMoranComparisonChart({
  title,
  subtitle,
  items,
}: {
  title: string;
  subtitle?: string;
  items: Array<{ key: string; label: string; moran_i: number; p_val: number }>;
}) {
  const titleId = useId();
  if (!items.length) return null;

  const w = 540;
  const rowH = 26;
  const pad = { top: 20, right: 74, bottom: 38, left: 165 };
  const h = pad.top + pad.bottom + items.length * rowH;
  const pw = w - pad.left - pad.right;
  const minI = Math.min(0, ...items.map((r) => r.moran_i)) - 0.05;
  const maxI = Math.max(0.2, ...items.map((r) => r.moran_i)) + 0.08;
  const sx = (v: number) => pad.left + ((v - minI) / (maxI - minI)) * pw;
  const xTicks = niceTicks(minI, maxI, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      {subtitle ? <p className="kpi-note">{subtitle}</p> : null}
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 680, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={items.length * rowH} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`rm-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + items.length * rowH} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 20} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={pad.top + items.length * rowH} stroke="var(--ink)" strokeDasharray="4 3" strokeWidth={1.3} />
        {items.map((it, idx) => {
          const y = pad.top + idx * rowH + 5;
          const x0 = Math.min(sx(0), sx(it.moran_i));
          const bw = Math.max(2, Math.abs(sx(it.moran_i) - sx(0)));
          const isSig = it.p_val < 0.05 && Math.abs(it.moran_i) > 0.08;
          const col = isSig ? "#d55e00" : "#009e73";
          return (
            <g key={it.key}>
              <text x={pad.left - 8} y={y + 12} textAnchor="end" fontSize={9.4} fill="var(--ink)">
                {it.label.split("(")[0].trim()}
              </text>
              <rect x={x0} y={y} width={bw} height={16} rx={2.5} fill={col} fillOpacity={0.84} />
              <text x={Math.max(sx(0), sx(it.moran_i)) + 6} y={y + 12} fontSize={9.1} fontWeight={600} fill="var(--ink)">
                {it.moran_i.toFixed(3)} (p={it.p_val.toFixed(3)})
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Autocorrelación residual I de Moran (cercano a 0 = estructura capturada)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#d55e00", display: "inline-block" }} />
          <span>Dependencia residual significativa (p &lt; 0,05)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#009e73", display: "inline-block" }} />
          <span>Autocorrelación residual abatida / controlada</span>
        </span>
      </div>
    </div>
  );
}

export function SarImpactsGroupedChart({
  title,
  impacts,
  unit = "",
}: {
  title: string;
  impacts: Array<{ label: string; direct: number; indirect: number; total: number }>;
  unit?: string;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!impacts.length) return null;

  const w = 600;
  const h = 62 + impacts.length * 42;
  const pad = { top: 24, right: 28, bottom: 42, left: 265 };
  const pw = w - pad.left - pad.right;
  const maxAbs = Math.max(...impacts.flatMap((r) => [Math.abs(r.direct), Math.abs(r.indirect), Math.abs(r.total)]), 0.2);
  const sx = (v: number) => pad.left + ((v + maxAbs) / (2 * maxAbs)) * pw;
  const xTicks = niceTicks(-maxAbs, maxAbs, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Descomposición LeSage &amp; Pace (2009): efecto Directo local, Indirecto (desbordamiento hacia otras celdas) y Total.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", maxWidth: 740, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={h - pad.top - pad.bottom} fill="var(--surface-alt)" stroke="var(--border)" />
        {xTicks.map((tv) => (
          <g key={`si-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={h - pad.bottom} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        <line x1={sx(0)} x2={sx(0)} y1={pad.top} y2={h - pad.bottom} stroke="var(--ink)" strokeDasharray="4 4" strokeWidth={1.3} />
        {impacts.map((imp, idx) => {
          const y0 = pad.top + 8 + idx * 42;
          const shortLbl = imp.label
            .replace("media log(1 + area_tb, std)", "log(1 + area_tb) (std)")
            .replace(" (1 = mar, 0 = tierra)", " (mar vs. tierra)");
          const bars = [
            { val: imp.direct, col: "#0072b2", dy: 0 },
            { val: imp.indirect, col: "#e69f00", dy: 10 },
            { val: imp.total, col: "#009e73", dy: 20 },
          ];
          return (
            <g key={imp.label} onMouseEnter={() => setHoverIdx(idx)}>
              <text x={pad.left - 8} y={y0 + 18} textAnchor="end" fontSize={9.6} fill="var(--ink)">
                {shortLbl}
              </text>
              {bars.map((b, bi) => {
                const xStart = Math.min(sx(0), sx(b.val));
                const bw = Math.max(2, Math.abs(sx(b.val) - sx(0)));
                return <rect key={bi} x={xStart} y={y0 + b.dy} width={bw} height={7.5} fill={b.col} rx={1.5} />;
              })}
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Magnitud del impacto marginal sobre Y{unit ? ` (${unit})` : ""}
        </text>
      </svg>
      <div className="chart-legend-row">
        {[
          { lbl: "Directo (celda propia + feedback)", col: "#0072b2" },
          { lbl: "Indirecto (Spillover hacia vecinos)", col: "#e69f00" },
          { lbl: "Total (Directo + Indirecto)", col: "#009e73" },
        ].map((l) => (
          <span key={l.lbl} className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 9, height: 9, background: l.col, display: "inline-block" }} />
            <span>{l.lbl}</span>
          </span>
        ))}
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          {impacts[hoverIdx].label}: Directo = {impacts[hoverIdx].direct.toFixed(4)} · Indirecto = {impacts[hoverIdx].indirect.toFixed(4)} · Total = {impacts[hoverIdx].total.toFixed(4)}
        </div>
      ) : null}
    </div>
  );
}

export function CarVarianceDecompositionChart({
  title,
  lerouxProfile,
  lerouxLambda,
  structSharePct,
}: {
  title: string;
  lerouxProfile: Array<{ lambda: number; logll: number }>;
  lerouxLambda: number;
  structSharePct: number;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!lerouxProfile.length) return null;

  const w = 490;
  const h = 235;
  const pad = { top: 22, right: 20, bottom: 42, left: 60 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const lls = lerouxProfile.map((p) => p.logll);
  const minL = Math.min(...lls);
  const maxL = Math.max(...lls, minL + 1);
  const sx = (l: number) => pad.left + l * pw;
  const sy = (ll: number) => pad.top + ph - ((ll - minL) / (maxL - minL)) * ph;
  const yTicks = niceTicks(minL, maxL, 5);
  const xTicks = [0, 0.25, 0.5, 0.75, 1.0];

  const path = lerouxProfile.map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.lambda).toFixed(1)},${sy(p.logll).toFixed(1)}`).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Perfil Leroux (λ̂ = {lerouxLambda.toFixed(3)}) y fracción espacial estructurada BYM ={" "}
        {structSharePct.toFixed(1)} % (vs. {(100 - structSharePct).toFixed(1)} % no estructurada).
      </p>
      <div
        aria-label="Descomposición de varianza BYM"
        style={{
          display: "flex",
          height: "14px",
          borderRadius: "999px",
          overflow: "hidden",
          border: "1px solid var(--border)",
          marginBlockEnd: "0.4rem",
        }}
      >
        <div style={{ width: `${structSharePct}%`, background: "#0072b2" }} title={`Estructurada ICAR: ${structSharePct.toFixed(1)}%`} />
        <div style={{ width: `${100 - structSharePct}%`, background: "#e69f00" }} title={`No estructurada IID: ${(100 - structSharePct).toFixed(1)}%`} />
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem 1rem", fontSize: "0.75rem", marginBlockEnd: "0.55rem" }}>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", display: "inline-block" }} />
          <span>Varianza espacial estructurada u_i ({structSharePct.toFixed(1)} %)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#e69f00", display: "inline-block" }} />
          <span>Varianza aleatoria no estructurada v_i ({(100 - structSharePct).toFixed(1)} %)</span>
        </span>
      </div>

      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", maxWidth: 620, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`cvy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 0)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`cvx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {tv.toFixed(2)}
          </text>
        ))}
        <path d={path} fill="none" stroke="#009e73" strokeWidth={2.4} />
        {lerouxProfile.map((p, idx) => (
          <circle key={p.lambda} cx={sx(p.lambda)} cy={sy(p.logll)} r={4.1} fill="#009e73" stroke="#ffffff" strokeWidth={1.1} onMouseEnter={() => setHoverIdx(idx)} />
        ))}
        <line x1={sx(lerouxLambda)} x2={sx(lerouxLambda)} y1={pad.top} y2={pad.top + ph} stroke="#dc2626" strokeDasharray="4 3" strokeWidth={1.9} />
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Parámetro de mezcla espacial λ (0 = IID, 1 = ICAR puro)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Log-verosimilitud
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.4px solid #009e73", display: "inline-block" }} />
          <span>Perfil de log-verosimilitud Leroux(λ)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #dc2626", display: "inline-block" }} />
          <span>Estimado ML λ̂ = {lerouxLambda.toFixed(3)}</span>
        </span>
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          λ = {lerouxProfile[hoverIdx].lambda.toFixed(2)} · Log-verosimilitud = {lerouxProfile[hoverIdx].logll.toFixed(2)}
        </div>
      ) : null}
    </div>
  );
}
