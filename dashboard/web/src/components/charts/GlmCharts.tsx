import { useId, useState } from "react";
import type { GlmDomain, GlmMeanVarBin } from "../../types/api";
import { fmtTick, niceTicks } from "./chartAxisHelpers";

export function ObsVsPredScatterChart({
  title,
  points,
  xLabel = "Valor observado (Y)",
  yLabel = "Valor predicho (Ŷ)",
  subtitle,
}: {
  title: string;
  points: Array<[number, number]>;
  xLabel?: string;
  yLabel?: string;
  subtitle?: string;
}) {
  const titleId = useId();
  if (!points || points.length === 0) return null;

  const w = 480;
  const h = 300;
  const pad = { top: 24, right: 20, bottom: 44, left: 56 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const allVals = points.flatMap(([a, b]) => [a, b]).filter(Number.isFinite);
  const minV = allVals.length ? Math.min(...allVals) : 0;
  const maxV = allVals.length ? Math.max(...allVals) : 1;
  const span = Math.max(maxV - minV, 1e-6);
  const sx = (v: number) => pad.left + ((v - minV) / span) * pw;
  const sy = (v: number) => pad.top + ph - ((v - minV) / span) * ph;
  const ticks = niceTicks(minV, maxV, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      {subtitle ? <p className="kpi-note">{subtitle}</p> : null}
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {ticks.map((val) => (
          <g key={`ovp-${val}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(val)} y2={sy(val)} stroke="var(--border)" strokeDasharray="3 3" />
            <line x1={sx(val)} x2={sx(val)} y1={pad.top} y2={pad.top + ph} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(val)} y={h - pad.bottom + 14} textAnchor="middle" fontSize={9.5} fill="var(--muted)">
              {fmtTick(val, 1)}
            </text>
            <text x={pad.left - 8} y={sy(val) + 3} textAnchor="end" fontSize={9.5} fill="var(--muted)">
              {fmtTick(val, 1)}
            </text>
          </g>
        ))}
        <line x1={sx(minV)} y1={sy(minV)} x2={sx(maxV)} y2={sy(maxV)} stroke="#d55e00" strokeDasharray="5 4" strokeWidth={1.9} />
        {points.map(([obs, pred], idx) => (
          <circle key={idx} cx={sx(obs)} cy={sy(pred)} r={2.8} fill="#0072b2" fillOpacity={0.58} />
        ))}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          {xLabel}
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10.5} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          {yLabel}
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#0072b2", display: "inline-block" }} />
          <span>Celdas observadas (Y vs. Ŷ)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #d55e00", display: "inline-block" }} />
          <span>Ajuste perfecto (Y = Ŷ)</span>
        </span>
      </div>
    </div>
  );
}

export function GaussianDistributionChart({
  title,
  values,
  unit,
  varLabel,
}: {
  title: string;
  values: number[];
  unit: string;
  varLabel: string;
}) {
  const titleId = useId();
  if (!values || values.length < 4) return null;

  const clean = values.filter(Number.isFinite);
  const n = clean.length;
  const mean = clean.reduce((a, b) => a + b, 0) / n;
  const variance = clean.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, n - 1);
  const sd = Math.max(Math.sqrt(variance), 1e-4);

  const minV = Math.min(...clean);
  const maxV = Math.max(...clean, minV + 1e-4);
  const nBins = 16;
  const bw = (maxV - minV) / nBins;
  const bins = Array.from({ length: nBins }, (_, i) => ({
    x0: minV + i * bw,
    x1: minV + (i + 1) * bw,
    dens: 0,
  }));
  for (const v of clean) {
    const idx = Math.min(nBins - 1, Math.max(0, Math.floor((v - minV) / bw)));
    bins[idx].dens += 1 / (n * bw);
  }
  const normalPdf = (x: number) => Math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI));
  const xs = Array.from({ length: 65 }, (_, i) => minV + (i / 64) * (maxV - minV));
  const maxD = Math.max(...bins.map((b) => b.dens), ...xs.map(normalPdf), 0.05) * 1.1;

  const w = 480;
  const h = 250;
  const pad = { top: 22, right: 20, bottom: 42, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;
  const sx = (v: number) => pad.left + ((v - minV) / (maxV - minV)) * pw;
  const sy = (d: number) => pad.top + ph - (d / maxD) * ph;
  const xTicks = niceTicks(minV, maxV, 5);
  const yTicks = niceTicks(0, maxD, 5);

  const normPath = xs.map((x, i) => `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(normalPdf(x)).toFixed(1)}`).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Distribución empírica de la respuesta frente a la densidad Normal teórica N(μ = {mean.toFixed(2)}, σ = {sd.toFixed(2)}) (04_GLMPhyton).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`gdy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`gdx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv)}
          </text>
        ))}
        {bins.map((b, i) => (
          <rect
            key={i}
            x={sx(b.x0) + 1}
            y={sy(b.dens)}
            width={Math.max(2, sx(b.x1) - sx(b.x0) - 2)}
            height={Math.max(0, pad.top + ph - sy(b.dens))}
            fill="#009e73"
            fillOpacity={0.55}
            stroke="#009e73"
            strokeWidth={0.8}
          />
        ))}
        <path d={normPath} fill="none" stroke="var(--ink)" strokeWidth={2.2} />
        <line x1={sx(mean)} x2={sx(mean)} y1={pad.top} y2={pad.top + ph} stroke="#d55e00" strokeDasharray="4 3" strokeWidth={1.6} />
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {varLabel}{unit ? ` (${unit})` : ""}
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Densidad
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#009e73", opacity: 0.55, display: "inline-block" }} />
          <span>Histograma observado</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.2px solid var(--ink)", display: "inline-block" }} />
          <span>Curva Normal N(μ̂, σ̂²)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.6px dashed #d55e00", display: "inline-block" }} />
          <span>Media μ = {mean.toFixed(2)}</span>
        </span>
      </div>
    </div>
  );
}

export function ResidualDiagnosticsGrid({
  qqPoints,
  residVsCovs,
  activeCov,
  onSelectCov,
  unit = "",
}: {
  qqPoints: Array<[number, number]>;
  residVsCovs: Record<string, { label: string; points: Array<[number, number]> }>;
  activeCov: string;
  onSelectCov: (k: string) => void;
  unit?: string;
}) {
  const clipQq = useId();
  const keys = Object.keys(residVsCovs);
  const curKey = residVsCovs[activeCov] ? activeCov : keys[0];
  const activeSeries = residVsCovs[curKey];

  const renderPanel = (
    title: string,
    pts: Array<[number, number]>,
    xLab: string,
    yLab: string,
    diagLine: boolean,
    panelIdx: number
  ) => {
    const w = 450;
    const h = 265;
    const pad = { top: 24, right: 16, bottom: 42, left: 52 };
    const pw = w - pad.left - pad.right;
    const ph = h - pad.top - pad.bottom;
    const xs = pts.map((p) => p[0]);
    const ys = pts.map((p) => p[1]);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs, minX + 1e-3);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys, minY + 1e-3);
    const sx = (v: number) => pad.left + ((v - minX) / (maxX - minX || 1)) * pw;
    const sy = (v: number) => pad.top + ph - ((v - minY) / (maxY - minY || 1)) * ph;
    const xTicks = niceTicks(minX, maxX, 5);
    const yTicks = niceTicks(minY, maxY, 5);

    return (
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={title}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <defs>
          <clipPath id={`${clipQq}-${panelIdx}`}>
            <rect x={pad.left} y={pad.top} width={pw} height={ph} />
          </clipPath>
        </defs>
        <title>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`ry-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9} fill="var(--muted)">
              {fmtTick(tv, 1)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <g key={`rx-${tv}`}>
            <line x1={sx(tv)} x2={sx(tv)} y1={pad.top} y2={pad.top + ph} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9} fill="var(--muted)">
              {fmtTick(tv, 1)}
            </text>
          </g>
        ))}
        <g clipPath={`url(#${clipQq}-${panelIdx})`}>
          {diagLine ? (
            <line
              x1={sx(Math.min(minX, minY))}
              y1={sy(Math.min(minX, minY))}
              x2={sx(Math.max(maxX, maxY))}
              y2={sy(Math.max(maxX, maxY))}
              stroke="#d55e00"
              strokeDasharray="4 4"
              strokeWidth={1.7}
            />
          ) : (
            <line x1={pad.left} x2={w - pad.right} y1={sy(0)} y2={sy(0)} stroke="#d55e00" strokeDasharray="4 4" strokeWidth={1.7} />
          )}
          {pts.map(([x, y], i) => (
            <circle key={i} cx={sx(x)} cy={sy(y)} r={2.6} fill="#009e73" fillOpacity={0.62} />
          ))}
        </g>
        <text x={pad.left + pw / 2} y={16} textAnchor="middle" fontSize={11.2} fontWeight={600} fill="var(--ink)">
          {title}
        </text>
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {xLab}
        </text>
        <text x={13} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 13 ${pad.top + ph / 2})`}>
          {yLab}
        </text>
      </svg>
    );
  };

  return (
    <div className="card">
      <div className="table-header-bar">
        <div>
          <h3 style={{ margin: 0 }}>Diagnóstico de residuos: Normalidad Q–Q y dispersión frente a covariables</h3>
          <p className="kpi-note">
            La nube alrededor de 0 sin forma de abanico valida homocedasticidad; la alineación Q–Q verifica normalidad de errores.
          </p>
        </div>
        {keys.length > 0 ? (
          <label className="control-field">
            <span>Covariable en eje X</span>
            <select value={curKey} onChange={(e) => onSelectCov(e.target.value)}>
              {keys.map((k) => (
                <option key={k} value={k}>
                  {residVsCovs[k].label}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </div>
      <div className="panel-grid-2" style={{ marginTop: "0.75rem" }}>
        {renderPanel("Gráfico Q–Q de residuos estandarizados", qqPoints, "Cuantil teórico Normal(0, 1)", "Residuo estandarizado", true, 0)}
        {activeSeries
          ? renderPanel(
              `Residuos vs. ${activeSeries.label}`,
              activeSeries.points,
              activeSeries.label,
              `Residuo (Y − Ŷ)${unit ? ` (${unit})` : ""}`,
              false,
              1
            )
          : null}
      </div>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#009e73", display: "inline-block" }} />
          <span>Residuo observado por celda</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.8px dashed #d55e00", display: "inline-block" }} />
          <span>Referencia teórica (identidad Q–Q / media 0)</span>
        </span>
      </div>
    </div>
  );
}

export function LogisticSigmoidCalibrationChart({
  title,
  evalY,
  evalProb,
  threshold,
}: {
  title: string;
  evalY: number[];
  evalProb: number[];
  threshold: number;
}) {
  const titleId = useId();
  if (!evalY.length || evalY.length !== evalProb.length) return null;

  // Compute logit eta = ln(p / (1 - p)) and bin into deciles of eta
  const pairs = evalProb.map((p, i) => {
    const pc = Math.max(0.002, Math.min(0.998, p));
    return { y: evalY[i], p: pc, eta: Math.log(pc / (1 - pc)) };
  });
  pairs.sort((a, b) => a.eta - b.eta);

  const nBins = 10;
  const binSize = Math.max(1, Math.floor(pairs.length / nBins));
  const deciles = [];
  for (let b = 0; b < nBins; b++) {
    const slice = pairs.slice(b * binSize, b === nBins - 1 ? pairs.length : (b + 1) * binSize);
    if (!slice.length) continue;
    const meanEta = slice.reduce((acc, r) => acc + r.eta, 0) / slice.length;
    const obsProp = slice.reduce((acc, r) => acc + r.y, 0) / slice.length;
    deciles.push({ meanEta, obsProp, n: slice.length });
  }

  const minEta = Math.min(-4, pairs[0].eta);
  const maxEta = Math.max(4, pairs[pairs.length - 1].eta);
  const thrEta = Math.log(Math.max(0.01, Math.min(0.99, threshold)) / (1 - Math.max(0.01, Math.min(0.99, threshold))));

  const w = 480;
  const h = 260;
  const pad = { top: 22, right: 20, bottom: 42, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;
  const sx = (e: number) => pad.left + ((e - minEta) / Math.max(1e-3, maxEta - minEta)) * pw;
  const sy = (p: number) => pad.top + ph - p * ph;
  const xTicks = niceTicks(minEta, maxEta, 5);

  const sigPath = Array.from({ length: 65 }, (_, i) => {
    const e = minEta + (i / 64) * (maxEta - minEta);
    const p = 1 / (1 + Math.exp(-e));
    return `${i === 0 ? "M" : "L"}${sx(e).toFixed(1)},${sy(p).toFixed(1)}`;
  }).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Curva sigmoide ajustada P(Y = 1 | η) frente a proporciones observadas en deciles del predictor lineal η = logit(p̂) (#/11/04–11).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {[0, 0.25, 0.5, 0.75, 1].map((pv) => (
          <g key={`lsy-${pv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(pv)} y2={sy(pv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(pv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {pv.toFixed(2)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`lsx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv, 1)}
          </text>
        ))}
        <line x1={pad.left} x2={pad.left + pw} y1={sy(threshold)} y2={sy(threshold)} stroke="#d55e00" strokeDasharray="4 3" strokeWidth={1.4} />
        <line x1={sx(Math.max(minEta, Math.min(maxEta, thrEta)))} x2={sx(Math.max(minEta, Math.min(maxEta, thrEta)))} y1={pad.top} y2={pad.top + ph} stroke="#d55e00" strokeDasharray="4 3" strokeWidth={1.4} />
        <path d={sigPath} fill="none" stroke="#0072b2" strokeWidth={2.5} />
        {deciles.map((d, idx) => (
          <circle key={idx} cx={sx(d.meanEta)} cy={sy(d.obsProp)} r={4.6} fill="#009e73" stroke="#ffffff" strokeWidth={1.2}>
            <title>{`Decil ${idx + 1} (n=${d.n}): η=${d.meanEta.toFixed(2)}, P_obs=${d.obsProp.toFixed(3)}`}</title>
          </circle>
        ))}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Predictor lineal η = β₀ + ∑ β_k X_k = logit(p̂)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Probabilidad P(Y = 1)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #0072b2", display: "inline-block" }} />
          <span>Función sigmoide 1 / (1 + e⁻ⁿ)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#009e73", display: "inline-block" }} />
          <span>Proporción observada por decil</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.6px dashed #d55e00", display: "inline-block" }} />
          <span>Umbral operativo τ = {threshold.toFixed(2)}</span>
        </span>
      </div>
    </div>
  );
}

export function RocCurveChart({
  title,
  rocCurve,
  auc,
  threshold,
  youdenThreshold,
}: {
  title: string;
  rocCurve: Array<{ fpr: number; tpr: number; threshold: number }>;
  auc: number;
  threshold: number;
  youdenThreshold: number;
}) {
  const titleId = useId();
  if (!rocCurve || rocCurve.length === 0) return null;

  const w = 440;
  const h = 300;
  const pad = { top: 24, right: 20, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const sx = (v: number) => pad.left + v * pw;
  const sy = (v: number) => pad.top + ph - v * ph;

  const linePath = rocCurve
    .map((p, i) => `${i === 0 ? "M" : "L"}${sx(p.fpr).toFixed(1)},${sy(p.tpr).toFixed(1)}`)
    .join(" ");
  const areaPath = `${linePath} L${sx(1).toFixed(1)},${sy(0).toFixed(1)} L${sx(0).toFixed(1)},${sy(0).toFixed(1)} Z`;

  const nearestThr = rocCurve.reduce((best, cur) =>
    Math.abs(cur.threshold - threshold) < Math.abs(best.threshold - threshold) ? cur : best
  );
  const nearestYouden = rocCurve.reduce((best, cur) =>
    Math.abs(cur.threshold - youdenThreshold) < Math.abs(best.threshold - youdenThreshold) ? cur : best
  );

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.35rem" }}>{title}</h3>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} stroke="var(--muted)" strokeDasharray="4 4" strokeWidth={1.4} />
        <path d={areaPath} fill="#0072b2" fillOpacity={0.14} />
        <path d={linePath} fill="none" stroke="#0072b2" strokeWidth={2.5} />
        <circle cx={sx(nearestYouden.fpr)} cy={sy(nearestYouden.tpr)} r={5.5} fill="#009e73" stroke="#ffffff" strokeWidth={1.5} />
        <circle cx={sx(nearestThr.fpr)} cy={sy(nearestThr.tpr)} r={6} fill="#d55e00" stroke="#ffffff" strokeWidth={1.6} />

        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <text x={sx(v)} y={h - pad.bottom + 14} textAnchor="middle" fontSize={10} fill="var(--muted)">
              {v.toFixed(2)}
            </text>
            <text x={pad.left - 8} y={sy(v) + 3} textAnchor="end" fontSize={10} fill="var(--muted)">
              {v.toFixed(2)}
            </text>
          </g>
        ))}

        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          Tasa de falsos positivos (FPR = 1 − Especificidad)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10.5} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Tasa de verdaderos positivos (TPR / Sensibilidad)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #0072b2", display: "inline-block" }} />
          <span>Curva ROC (AUC = {auc.toFixed(3)})</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.5px dashed var(--muted)", display: "inline-block" }} />
          <span>Azar (AUC = 0,50)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#d55e00", display: "inline-block" }} />
          <span>Umbral τ = {threshold.toFixed(2)}</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#009e73", display: "inline-block" }} />
          <span>Óptimo Youden = {youdenThreshold.toFixed(2)}</span>
        </span>
      </div>
    </div>
  );
}

export function ConfusionMatrixVisual({
  tp,
  tn,
  fp,
  fn,
  threshold,
}: {
  tp: number;
  tn: number;
  fp: number;
  fn: number;
  threshold: number;
}) {
  const total = Math.max(1, tp + tn + fp + fn);
  const acc = (tp + tn) / total;
  const prec = tp + fp > 0 ? tp / (tp + fp) : 0;
  const rec = tp + fn > 0 ? tp / (tp + fn) : 0;
  const spec = tn + fp > 0 ? tn / (tn + fp) : 0;
  const f1 = prec + rec > 0 ? (2 * prec * rec) / (prec + rec) : 0;

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>
        Matriz de confusión 2×2 en vivo (umbral τ = {threshold.toFixed(2)})
      </h3>
      <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
        Filas = clase observada (0 / 1); columnas = clase predicha (0 / 1) al mover el umbral τ.
      </p>

      <div style={{ display: "grid", gridTemplateColumns: "auto 1fr 1fr", gap: "0.45rem", alignItems: "center", marginBlockEnd: "0.85rem" }}>
        <div />
        <div style={{ fontSize: "0.75rem", fontWeight: 700, textAlign: "center", color: "var(--muted)" }}>Predicho = 0</div>
        <div style={{ fontSize: "0.75rem", fontWeight: 700, textAlign: "center", color: "var(--muted)" }}>Predicho = 1</div>

        <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--muted)", paddingInlineEnd: "0.35rem" }}>Obs. = 0</div>
        <div
          style={{
            padding: "0.6rem",
            borderRadius: "var(--radius-sm)",
            background: "color-mix(in srgb, #56b4e9 18%, var(--surface))",
            border: "1px solid #56b4e9",
          }}
        >
          <div style={{ fontSize: "0.74rem", color: "var(--muted)" }}>Verdaderos Negativos (TN)</div>
          <div style={{ fontSize: "1.18rem", fontWeight: 700 }} className="tnum">
            {tn.toLocaleString("es-CO")} ({((100 * tn) / total).toFixed(1)} %)
          </div>
        </div>
        <div
          style={{
            padding: "0.6rem",
            borderRadius: "var(--radius-sm)",
            background: "color-mix(in srgb, #e69f00 18%, var(--surface))",
            border: "1px solid #e69f00",
          }}
        >
          <div style={{ fontSize: "0.74rem", color: "var(--muted)" }}>Falsos Positivos (FP · alarma)</div>
          <div style={{ fontSize: "1.18rem", fontWeight: 700 }} className="tnum">
            {fp.toLocaleString("es-CO")} ({((100 * fp) / total).toFixed(1)} %)
          </div>
        </div>

        <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--muted)", paddingInlineEnd: "0.35rem" }}>Obs. = 1</div>
        <div
          style={{
            padding: "0.6rem",
            borderRadius: "var(--radius-sm)",
            background: "color-mix(in srgb, #d55e00 18%, var(--surface))",
            border: "1px solid #d55e00",
          }}
        >
          <div style={{ fontSize: "0.74rem", color: "var(--muted)" }}>Falsos Negativos (FN · omisión)</div>
          <div style={{ fontSize: "1.18rem", fontWeight: 700 }} className="tnum">
            {fn.toLocaleString("es-CO")} ({((100 * fn) / total).toFixed(1)} %)
          </div>
        </div>
        <div
          style={{
            padding: "0.6rem",
            borderRadius: "var(--radius-sm)",
            background: "color-mix(in srgb, #009e73 18%, var(--surface))",
            border: "1px solid #009e73",
          }}
        >
          <div style={{ fontSize: "0.74rem", color: "var(--muted)" }}>Verdaderos Positivos (TP)</div>
          <div style={{ fontSize: "1.18rem", fontWeight: 700 }} className="tnum">
            {tp.toLocaleString("es-CO")} ({((100 * tp) / total).toFixed(1)} %)
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gap: "0.38rem" }}>
        {[
          { label: "Exactitud (Accuracy)", val: acc, col: "#0072b2" },
          { label: "Precisión (PPV)", val: prec, col: "#009e73" },
          { label: "Sensibilidad (Recall)", val: rec, col: "#e69f00" },
          { label: "Especificidad", val: spec, col: "#56b4e9" },
          { label: "Puntaje F1", val: f1, col: "#cc79a7" },
        ].map((m) => (
          <div key={m.label} style={{ display: "grid", gridTemplateColumns: "155px 1fr 56px", alignItems: "center", gap: "0.5rem", fontSize: "0.8rem" }}>
            <span>{m.label}</span>
            <div style={{ height: "8px", borderRadius: "999px", background: "var(--surface-alt)", overflow: "hidden", border: "1px solid var(--border)" }}>
              <div style={{ width: `${(m.val * 100).toFixed(1)}%`, height: "100%", background: m.col }} />
            </div>
            <strong className="tnum" style={{ textAlign: "end" }}>{(m.val * 100).toFixed(1)} %</strong>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ForestEffectChart({
  title,
  ratioLabel,
  items,
}: {
  title: string;
  ratioLabel: "Odds Ratio (OR)" | "Razón de Tasas (IRR)";
  items: Array<{
    label: string;
    ratio: number;
    lo: number;
    hi: number;
    pValue: number;
  }>;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const nonConst = items.filter((it) => !it.label.includes("Intercepto"));
  if (nonConst.length === 0) return null;

  const w = 540;
  const h = 50 + nonConst.length * 36;
  const pad = { top: 24, right: 44, bottom: 38, left: 210 };
  const pw = w - pad.left - pad.right;

  const logs = nonConst.flatMap((d) => [
    Math.log10(Math.max(0.05, d.lo)),
    Math.log10(Math.min(20, d.hi)),
    0,
  ]);
  const minL = Math.min(...logs, -0.4);
  const maxL = Math.max(...logs, 0.4);
  const sx = (val: number) => {
    const l = Math.log10(Math.max(0.05, Math.min(20, val)));
    return pad.left + ((l - minL) / (maxL - minL || 1)) * pw;
  };
  const logTicks = [0.05, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16].filter(
    (t) => Math.log10(t) >= minL - 0.02 && Math.log10(t) <= maxL + 0.02
  );

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Valores a la derecha de 1,00 incrementan la respuesta; a la izquierda la reducen. Barras indican IC 95 %.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", maxWidth: 640, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top - 6} width={pw} height={h - pad.top - pad.bottom + 6} fill="var(--surface-alt)" stroke="var(--border)" />
        {logTicks.map((t) => (
          <g key={t}>
            <line x1={sx(t)} x2={sx(t)} y1={pad.top - 6} y2={h - pad.bottom} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={sx(t)} y={h - 20} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
              {t}
            </text>
          </g>
        ))}
        <line x1={sx(1)} x2={sx(1)} y1={pad.top - 6} y2={h - pad.bottom} stroke="var(--ink)" strokeDasharray="4 4" strokeWidth={1.5} />
        {nonConst.map((it, idx) => {
          const y = pad.top + 14 + idx * 34;
          const sig = it.pValue < 0.05;
          const col = it.ratio >= 1 ? "#0072b2" : "#d55e00";
          return (
            <g key={it.label} onMouseEnter={() => setHoverIdx(idx)}>
              <text x={pad.left - 10} y={y + 4} textAnchor="end" fontSize={10.2} fill="var(--ink)">
                {it.label.length > 32 ? `${it.label.slice(0, 31)}…` : it.label}
              </text>
              <line x1={sx(it.lo)} x2={sx(it.hi)} y1={y} y2={y} stroke={sig ? col : "var(--muted)"} strokeWidth={2} />
              <circle cx={sx(it.ratio)} cy={y} r={5} fill={sig ? col : "var(--surface)"} stroke={col} strokeWidth={1.8} />
              <text x={Math.min(w - 6, sx(it.hi) + 6)} y={y + 3.5} fontSize={9.2} fontWeight={600} fill="var(--muted)">
                {it.ratio.toFixed(2)}
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 4} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {ratioLabel} (escala logarítmica)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#0072b2", display: "inline-block" }} />
          <span>Efecto ≥ 1 (incrementa)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#d55e00", display: "inline-block" }} />
          <span>Efecto &lt; 1 (reduce)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", border: "2px solid #0072b2", background: "var(--surface)", display: "inline-block" }} />
          <span>Hueco = no significativo (p ≥ 0,05)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.5px dashed var(--ink)", display: "inline-block" }} />
          <span>Efecto nulo = 1,00</span>
        </span>
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          {nonConst[hoverIdx].label}: razón = {nonConst[hoverIdx].ratio.toFixed(3)} (IC 95 %: [{nonConst[hoverIdx].lo.toFixed(3)}, {nonConst[hoverIdx].hi.toFixed(3)}], p = {nonConst[hoverIdx].pValue.toFixed(4)})
        </div>
      ) : null}
    </div>
  );
}

export function CvFoldBarChart({
  folds,
  meanAuc,
  stdAuc,
}: {
  folds: Array<{ fold: number; auc: number; accuracy: number; f1: number }>;
  meanAuc: number;
  stdAuc: number;
}) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (!folds || folds.length === 0) return null;

  const w = 460;
  const h = 240;
  const pad = { top: 24, right: 18, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const minY = Math.max(0.4, Math.min(...folds.map((f) => f.auc), meanAuc) - 0.08);
  const maxY = 1.0;
  const sy = (v: number) => pad.top + ph - ((v - minY) / (maxY - minY || 1)) * ph;
  const barW = pw / folds.length;
  const yTicks = niceTicks(minY, maxY, 5);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>
        Validación cruzada estratificada 5-Fold (AUC = {meanAuc.toFixed(3)} ± {stdAuc.toFixed(3)})
      </h3>
      <p className="kpi-note">
        Evalúa la estabilidad del clasificador logístico fuera de muestra en cinco particiones estratificadas.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHoverIdx(null)}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>AUC-ROC por pliegue en validación cruzada</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`cvy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {tv.toFixed(2)}
            </text>
          </g>
        ))}
        <line x1={pad.left} x2={w - pad.right} y1={sy(meanAuc)} y2={sy(meanAuc)} stroke="#d55e00" strokeDasharray="5 4" strokeWidth={1.9} />
        {folds.map((f, idx) => {
          const x = pad.left + idx * barW + barW * 0.2;
          const bw = barW * 0.6;
          const y = sy(f.auc);
          return (
            <g key={f.fold} onMouseEnter={() => setHoverIdx(idx)}>
              <rect x={x} y={y} width={bw} height={Math.max(2, pad.top + ph - y)} fill="#0072b2" fillOpacity={0.82} rx={3} />
              <text x={x + bw / 2} y={y - 5} textAnchor="middle" fontSize={10} fontWeight={600} fill="var(--ink)">
                {f.auc.toFixed(3)}
              </text>
              <text x={x + bw / 2} y={h - pad.bottom + 14} textAnchor="middle" fontSize={9.8} fill="var(--muted)">
                Pliegue {f.fold}
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 5} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Partición estratificada (base Y = {minY.toFixed(2)})
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          AUC-ROC
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", display: "inline-block" }} />
          <span>AUC por pliegue</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #d55e00", display: "inline-block" }} />
          <span>Media 5-Fold = {meanAuc.toFixed(3)}</span>
        </span>
      </div>
      {hoverIdx !== null ? (
        <div className="map-readout tnum">
          Pliegue {folds[hoverIdx].fold}: AUC = {folds[hoverIdx].auc.toFixed(3)} · Exactitud = {(folds[hoverIdx].accuracy * 100).toFixed(1)} % · F1 = {folds[hoverIdx].f1.toFixed(3)}
        </div>
      ) : null}
    </div>
  );
}

export function CountPmfComparisonChart({
  title,
  counts,
  dispersionAlpha,
  showNbCurve = false,
  domain = "point",
}: {
  title: string;
  counts: number[];
  dispersionAlpha?: number;
  showNbCurve?: boolean;
  domain?: GlmDomain;
}) {
  const titleId = useId();
  if (!counts || counts.length === 0) return null;

  const clean = counts.filter(Number.isFinite).map((c) => Math.max(0, Math.round(c)));
  const n = clean.length;
  const mu = clean.reduce((a, b) => a + b, 0) / n;
  const maxK = Math.min(12, Math.max(6, Math.round(mu * 2.4)));
  const obsProps = Array.from({ length: maxK + 1 }, (_, k) => {
    const cnt = k < maxK ? clean.filter((v) => v === k).length : clean.filter((v) => v >= maxK).length;
    return cnt / n;
  });

  // Poisson PMF & NB2 PMF
  const fact = (k: number) => {
    let f = 1;
    for (let i = 2; i <= k; i++) f *= i;
    return f;
  };
  const poisPmf = Array.from({ length: maxK + 1 }, (_, k) =>
    k < maxK ? (Math.pow(mu, k) * Math.exp(-mu)) / fact(k) : Math.max(0, 1 - Array.from({ length: maxK }, (__, j) => (Math.pow(mu, j) * Math.exp(-mu)) / fact(j)).reduce((a, b) => a + b, 0))
  );
  const alpha = Math.max(1e-3, dispersionAlpha ?? 1.0);
  const r = 1 / alpha;
  const pNb = r / (r + mu);
  const logGamma = (z: number): number => {
    let acc = 1;
    for (let i = 1; i < z; i++) acc *= i;
    return Math.log(Math.max(1e-12, acc));
  };
  const nbPmfAt = (k: number) => {
    // Stable recurrence from p(0) = (r / (r + mu))^r
    let val = Math.pow(pNb, r);
    for (let j = 0; j < k; j++) {
      val *= ((r + j) / (j + 1)) * (1 - pNb);
    }
    return Number.isFinite(val) ? val : 0;
  };
  void logGamma;
  const nbPmf = Array.from({ length: maxK + 1 }, (_, k) =>
    k < maxK ? nbPmfAt(k) : Math.max(0, 1 - Array.from({ length: maxK }, (__, j) => nbPmfAt(j)).reduce((a, b) => a + b, 0))
  );

  const w = 490;
  const h = 250;
  const pad = { top: 22, right: 20, bottom: 42, left: 52 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;
  const maxP = Math.max(...obsProps, ...poisPmf, ...(showNbCurve ? nbPmf : [0]), 0.05) * 1.12;
  const grpW = pw / (maxK + 1);
  const sx = (k: number) => pad.left + (k + 0.5) * grpW;
  const sy = (p: number) => pad.top + ph - (p / maxP) * ph;
  const yTicks = niceTicks(0, maxP, 5);

  const poisLine = poisPmf.map((p, k) => `${k === 0 ? "M" : "L"}${sx(k).toFixed(1)},${sy(p).toFixed(1)}`).join(" ");
  const nbLine = nbPmf.map((p, k) => `${k === 0 ? "M" : "L"}${sx(k).toFixed(1)},${sy(p).toFixed(1)}`).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Probabilidades empíricas por conteo k frente a la distribución teórica de Poisson (μ = {mu.toFixed(2)})
        {showNbCurve ? ` y Binomial Negativa (α = ${alpha.toFixed(2)})` : ""} (#/11/18–22).
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`pmfy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 2)}
            </text>
          </g>
        ))}
        {obsProps.map((p, k) => {
          const bw = Math.max(6, grpW * 0.65);
          return (
            <g key={k}>
              <rect x={sx(k) - bw / 2} y={sy(p)} width={bw} height={Math.max(1, pad.top + ph - sy(p))} fill="#0072b2" fillOpacity={0.52} />
              <text x={sx(k)} y={h - 22} textAnchor="middle" fontSize={9} fill="var(--ink)">
                {k === maxK ? `${k}+` : k}
              </text>
            </g>
          );
        })}
        <path d={poisLine} fill="none" stroke="#d55e00" strokeWidth={2.2} strokeDasharray="4 3" />
        {poisPmf.map((p, k) => (
          <circle key={`po-${k}`} cx={sx(k)} cy={sy(p)} r={3.2} fill="#d55e00" />
        ))}
        {showNbCurve ? (
          <>
            <path d={nbLine} fill="none" stroke="#009e73" strokeWidth={2.4} />
            {nbPmf.map((p, k) => (
              <circle key={`nb-${k}`} cx={sx(k)} cy={sy(p)} r={3.4} fill="#009e73" />
            ))}
          </>
        ) : null}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10} fill="var(--muted)">
          {domain === "areal"
            ? "Conteo de máscaras poligonales / excedencia (k)"
            : "Número de eventos por celda (k)"}
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Probabilidad P(Y = k)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 10, height: 10, background: "#0072b2", opacity: 0.52, display: "inline-block" }} />
          <span>Frecuencia empírica observada</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.2px dashed #d55e00", display: "inline-block" }} />
          <span>Poisson teórico (Var = μ)</span>
        </span>
        {showNbCurve ? (
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.4px solid #009e73", display: "inline-block" }} />
            <span>Binomial Negativa (μ + αμ²)</span>
          </span>
        ) : null}
      </div>
    </div>
  );
}

export function MeanVarianceChart({
  title,
  bins,
  showNbCurve = false,
}: {
  title: string;
  bins: GlmMeanVarBin[];
  showNbCurve?: boolean;
}) {
  const titleId = useId();
  if (!bins || bins.length === 0) return null;

  const w = 480;
  const h = 280;
  const pad = { top: 24, right: 20, bottom: 44, left: 60 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxM = Math.max(...bins.map((b) => b.mean_y), 1) * 1.05;
  const maxV = Math.max(...bins.map((b) => Math.max(b.var_y, b.nb_var, b.pois_var)), 1) * 1.05;
  const sx = (m: number) => pad.left + (m / maxM) * pw;
  const sy = (v: number) => pad.top + ph - (v / maxV) * ph;
  const xTicks = niceTicks(0, maxM, 5);
  const yTicks = niceTicks(0, maxV, 5);

  const sorted = [...bins].sort((a, b) => a.mean_y - b.mean_y);
  const nbPath = sorted
    .map((b, i) => `${i === 0 ? "M" : "L"}${sx(b.mean_y).toFixed(1)},${sy(b.nb_var).toFixed(1)}`)
    .join(" ");
  const eqEndM = Math.min(maxM, maxV);

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>{title}</h3>
      <p className="kpi-note">
        Poisson exige equidispersión (Var = μ, línea punteada). Cuando los estratos observados caen muy por encima, existe sobredispersión.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>{title}</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`mvy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`mvx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv)}
          </text>
        ))}
        <line x1={sx(0)} y1={sy(0)} x2={sx(eqEndM)} y2={sy(eqEndM)} stroke="#009e73" strokeDasharray="5 4" strokeWidth={2} />
        {showNbCurve ? <path d={nbPath} fill="none" stroke="#d55e00" strokeWidth={2.2} /> : null}
        {sorted.map((b) => (
          <circle key={b.bin} cx={sx(b.mean_y)} cy={sy(b.var_y)} r={5} fill="#0072b2" stroke="#ffffff" strokeWidth={1.3} />
        ))}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          Media del estrato espacial (μ)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10.5} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Varianza observada (Var)
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#0072b2", display: "inline-block" }} />
          <span>Varianza empírica por estrato</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #009e73", display: "inline-block" }} />
          <span>Recta Poisson (Var = μ)</span>
        </span>
        {showNbCurve ? (
          <span className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.2px solid #d55e00", display: "inline-block" }} />
            <span>Curva NB2 (Var = μ + αμ²)</span>
          </span>
        ) : null}
      </div>
    </div>
  );
}

export function LinkComparisonChart({
  curve,
  domain = "point",
}: {
  curve: Array<{
    x_km: number;
    obs_rate_1000: number;
    identity_rate_1000: number;
    log_linear_rate_1000: number;
    log_quad_rate_1000: number;
  }>;
  domain?: GlmDomain;
}) {
  const titleId = useId();
  if (!curve || curve.length === 0) return null;

  const w = 480;
  const h = 280;
  const pad = { top: 24, right: 20, bottom: 44, left: 56 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const xs = curve.map((c) => c.x_km);
  const ys = curve.flatMap((c) => [
    c.obs_rate_1000,
    c.identity_rate_1000,
    c.log_linear_rate_1000,
    c.log_quad_rate_1000,
    0,
  ]);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys) * 1.05;
  const sx = (x: number) => pad.left + ((x - minX) / (maxX - minX || 1)) * pw;
  const sy = (y: number) => pad.top + ph - ((y - minY) / (maxY - minY || 1)) * ph;
  const xTicks = niceTicks(minX, maxX, 5);
  const yTicks = niceTicks(minY, maxY, 5);

  const mkPath = (pick: (c: typeof curve[number]) => number) =>
    curve.map((c, i) => `${i === 0 ? "M" : "L"}${sx(c.x_km).toFixed(1)},${sy(pick(c)).toFixed(1)}`).join(" ");

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>
        Comparación de funciones de enlace a lo largo del gradiente Oeste–Este
      </h3>
      <p className="kpi-note">
        El enlace identidad puede caer por debajo de 0; el enlace logarítmico + términos cuadráticos sigue la campana física real.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>Perfil longitudinal de tasas por función de enlace</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`lcy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {fmtTick(tv, 1)}
            </text>
          </g>
        ))}
        {xTicks.map((tv) => (
          <text key={`lcx-${tv}`} x={sx(tv)} y={h - 22} textAnchor="middle" fontSize={9.2} fill="var(--muted)">
            {fmtTick(tv, 0)}
          </text>
        ))}
        <line x1={pad.left} x2={w - pad.right} y1={sy(0)} y2={sy(0)} stroke="var(--ink)" strokeDasharray="3 3" strokeWidth={1.1} />
        <path d={mkPath((c) => c.identity_rate_1000)} fill="none" stroke="#94a3b8" strokeDasharray="5 3" strokeWidth={2} />
        <path d={mkPath((c) => c.log_linear_rate_1000)} fill="none" stroke="#e69f00" strokeWidth={2} />
        <path d={mkPath((c) => c.log_quad_rate_1000)} fill="none" stroke="#d55e00" strokeWidth={2.5} />
        {curve.map((c) => (
          <circle key={c.x_km} cx={sx(c.x_km)} cy={sy(c.obs_rate_1000)} r={4.2} fill="#0072b2" />
        ))}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          Coordenada Este (x_km, EPSG:9377)
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10.5} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          {domain === "areal"
            ? "Tasa (máscaras / 1.000 km²)"
            : "Tasa (eventos / 1.000 km²)"}
        </text>
      </svg>
      <div className="chart-legend-row">
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 9, height: 9, borderRadius: "999px", background: "#0072b2", display: "inline-block" }} />
          <span>Tasa observada</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px dashed #94a3b8", display: "inline-block" }} />
          <span>Enlace identidad</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2px solid #e69f00", display: "inline-block" }} />
          <span>Log lineal (x, y)</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "2.5px solid #d55e00", display: "inline-block" }} />
          <span>Log cuadrático + costa</span>
        </span>
        <span className="chart-legend-item">
          <span aria-hidden="true" style={{ width: 14, height: 0, borderTop: "1.1px dashed var(--ink)", display: "inline-block" }} />
          <span>Cero físico (0)</span>
        </span>
      </div>
    </div>
  );
}

export function ZeroComparisonBarChart({
  bars,
  domain = "point",
}: {
  bars: Array<{
    k_label: string;
    obs: number;
    poisson: number;
    negbin: number;
    zip: number;
    zinb: number;
  }>;
  domain?: GlmDomain;
}) {
  const titleId = useId();
  if (!bars || bars.length === 0) return null;

  const w = 520;
  const h = 275;
  const pad = { top: 24, right: 16, bottom: 42, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxY = Math.max(...bars.flatMap((b) => [b.obs, b.poisson, b.negbin, b.zip, b.zinb]), 10) * 1.08;
  const sy = (v: number) => pad.top + ph - (v / maxY) * ph;
  const yTicks = niceTicks(0, maxY, 5);
  const grpW = pw / bars.length;
  const cols = [
    { key: "obs" as const, lbl: "Observado", col: "#1e293b" },
    { key: "poisson" as const, lbl: "Poisson", col: "#94a3b8" },
    { key: "negbin" as const, lbl: "NB", col: "#56b4e9" },
    { key: "zip" as const, lbl: "ZIP", col: "#e69f00" },
    { key: "zinb" as const, lbl: "ZINB", col: "#009e73" },
  ];

  return (
    <div className="card">
      <h3 style={{ margin: "0 0 0.25rem" }}>
        {domain === "areal"
          ? "Distribución de frecuencias observadas vs. predichas (0 a 6+ unidades de excedencia)"
          : "Distribución de frecuencias observadas vs. predichas (0 a 6+ eventos)"}
      </h3>
      <p className="kpi-note">
        Observe cómo Poisson subestima la barra k = 0 mientras ZIP y ZINB recuperan el exceso de ceros estructurales.
      </p>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", maxWidth: 740, height: "auto", display: "block", marginInline: "auto" }}
      >
        <title id={titleId}>Comparación de conteos k=0..6+ entre modelos</title>
        <rect x={pad.left} y={pad.top} width={pw} height={ph} fill="var(--surface-alt)" stroke="var(--border)" />
        {yTicks.map((tv) => (
          <g key={`zcy-${tv}`}>
            <line x1={pad.left} x2={pad.left + pw} y1={sy(tv)} y2={sy(tv)} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={pad.left - 7} y={sy(tv) + 3.5} textAnchor="end" fontSize={9.2} fill="var(--muted)">
              {Math.round(tv)}
            </text>
          </g>
        ))}
        {bars.map((b, gi) => {
          const x0 = pad.left + gi * grpW + 6;
          const bw = (grpW - 12) / cols.length;
          return (
            <g key={b.k_label}>
              {cols.map((c, ci) => {
                const v = b[c.key];
                const y = sy(v);
                return (
                  <rect
                    key={c.key}
                    x={x0 + ci * bw}
                    y={y}
                    width={Math.max(2, bw - 1.5)}
                    height={Math.max(1, pad.top + ph - y)}
                    fill={c.col}
                    fillOpacity={0.88}
                  />
                );
              })}
              <text x={x0 + (grpW - 12) / 2} y={h - pad.bottom + 14} textAnchor="middle" fontSize={10.2} fontWeight={600} fill="var(--ink)">
                {b.k_label}
              </text>
            </g>
          );
        })}
        <text x={pad.left + pw / 2} y={h - 6} textAnchor="middle" fontSize={10.5} fill="var(--muted)">
          {domain === "areal"
            ? "Excedencia discreta por celda (k)"
            : "Número de tormentas por celda (k)"}
        </text>
        <text x={14} y={pad.top + ph / 2} textAnchor="middle" fontSize={10.5} fill="var(--muted)" transform={`rotate(-90 14 ${pad.top + ph / 2})`}>
          Número de celdas
        </text>
      </svg>
      <div className="chart-legend-row">
        {cols.map((c) => (
          <span key={c.key} className="chart-legend-item">
            <span aria-hidden="true" style={{ width: 9, height: 9, background: c.col, display: "inline-block" }} />
            <span>{c.lbl}</span>
          </span>
        ))}
      </div>
    </div>
  );
}
