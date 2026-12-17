import { interpolateRdBu, interpolateViridis } from "d3-scale-chromatic";
import type { SurfaceCvMetricRow, VariogramExperimentalData, VariogramModelFit } from "../../types/api";

const MODEL_COLORS: Record<string, string> = {
  spherical: "#0284c7",
  exponential: "#d97706",
  gaussian: "#7c3aed",
  cubic: "#059669",
  matern: "#dc2626",
};

const DIR_COLORS: Record<string, string> = {
  "0": "#0284c7",
  "45": "#059669",
  "90": "#d97706",
  "135": "#dc2626",
};

export function MonthlyRegionalHeatmap({
  rows,
  title,
}: {
  rows: Array<{
    macroregion: string;
    months: string[];
    medians_mmh: Array<number | null>;
    counts: number[];
  }>;
  title: string;
}) {
  const allVals = rows.flatMap((r) => r.medians_mmh).filter((v): v is number => v !== null && Number.isFinite(v));
  const minV = allVals.length ? Math.min(...allVals) : 0;
  const maxV = allVals.length ? Math.max(...allVals) : 30;
  const spanV = maxV > minV ? maxV - minV : 1;

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.45rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">Ec. (A10) · Mediana mensual (mm/h)</span>
      </div>
      <div style={{ overflowX: "auto" }}>
        <table className="data-table tnum" style={{ minWidth: "680px" }}>
          <thead>
            <tr>
              <th>Macrorregión</th>
              {(rows[0]?.months ?? []).map((m) => (
                <th key={m} style={{ textAlign: "center" }}>{m}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.macroregion}>
                <td style={{ fontWeight: 600, whiteSpace: "nowrap" }}>{r.macroregion}</td>
                {r.medians_mmh.map((v, idx) => {
                  const t = v !== null ? Math.max(0, Math.min(1, (v - minV) / spanV)) : 0;
                  const bg = v !== null ? interpolateViridis(t) : "var(--bg-subtle)";
                  const fg = v !== null && t > 0.56 ? "#0f172a" : v !== null ? "#f8fafc" : "var(--muted)";
                  return (
                    <td
                      key={idx}
                      style={{
                        background: bg,
                        color: fg,
                        textAlign: "center",
                        fontWeight: 600,
                        fontSize: "0.78rem",
                      }}
                      title={`${r.macroregion} · ${r.months[idx]}: ${v !== null ? v.toFixed(2) : "—"} mm/h (n=${r.counts[idx]})`}
                    >
                      {v !== null ? v.toFixed(1) : "—"}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="map-colorbar-panel" style={{ marginBlockStart: "0.55rem" }}>
        <div
          className="map-colorbar-bar"
          style={{
            background: `linear-gradient(to right, ${Array.from({ length: 12 }, (_, i) => interpolateViridis(i / 11)).join(", ")})`,
          }}
        />
        <div className="map-colorbar-ticks tnum">
          <span>{minV.toFixed(1)} mm/h</span>
          <span>{((minV + maxV) / 2).toFixed(1)} mm/h</span>
          <span>{maxV.toFixed(1)} mm/h</span>
        </div>
      </div>
    </div>
  );
}

export function VariogramPlotWithHistogram({
  experimental,
  models,
  sampleVariance,
  selectedModels,
  title,
  cloudPoints,
  showCloud = false,
}: {
  experimental: VariogramExperimentalData;
  models: Record<string, VariogramModelFit>;
  sampleVariance: number;
  selectedModels: string[];
  title: string;
  cloudPoints?: Array<[number, number, number]>;
  showCloud?: boolean;
}) {
  const W = 680;
  const H = 365;
  const pad = { l: 58, r: 22, t: 24, b: 44 };
  const histH = 68;
  const gap = 18;
  const histY0 = pad.t;
  const mainY0 = pad.t + histH + gap;
  const mainH = H - mainY0 - pad.b;
  const plotW = W - pad.l - pad.r;

  const lags = experimental.lag_centers_km;
  const gam = experimental.semivariance;
  const cnt = experimental.pair_counts;
  const maxX = Math.max(experimental.maxlag_km, ...(lags.length ? lags : [200]), 50);
  const modelMaxY = selectedModels.flatMap((m) => models[m]?.curve_semivariance ?? []);
  const rawMaxY = Math.max(sampleVariance * 1.15, ...gam, ...modelMaxY, 1);
  const maxY = showCloud && cloudPoints?.length
    ? Math.max(rawMaxY, Math.min(rawMaxY * 2.4, Math.max(...cloudPoints.map((c) => c[1]))))
    : rawMaxY;
  const maxCnt = Math.max(...cnt, 1);

  const sx = (x: number) => pad.l + (x / maxX) * plotW;
  const syMain = (y: number) => mainY0 + mainH - Math.min(1.05, Math.max(0, y / maxY)) * mainH;
  const bw = lags.length > 1 ? Math.max(6, (plotW / lags.length) * 0.72) : 14;

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">
          Estimador: {experimental.estimator} · Lags: {experimental.n_lags} · Var. muestral: {sampleVariance.toFixed(2)}
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {/* Top histogram of pair counts N(h) */}
        <line x1={pad.l} y1={histY0 + histH} x2={W - pad.r} y2={histY0 + histH} stroke="var(--border-strong)" />
        {lags.map((lv, i) => {
          const bh = (cnt[i] / maxCnt) * (histH - 8);
          return (
            <rect
              key={`h-${i}`}
              x={sx(lv) - bw / 2}
              y={histY0 + histH - bh}
              width={bw}
              height={bh}
              fill="rgba(2, 132, 199, 0.28)"
              stroke="#0284c7"
              strokeWidth={0.8}
            >
              <title>{`Lag ${lv.toFixed(1)} km: N(h) = ${cnt[i].toLocaleString("es-CO")} pares`}</title>
            </rect>
          );
        })}
        <text x={pad.l - 6} y={histY0 + 12} textAnchor="end" fontSize="10" fill="var(--muted)">
          {maxCnt.toLocaleString("es-CO")}
        </text>
        <text x={pad.l - 6} y={histY0 + histH} textAnchor="end" fontSize="10" fill="var(--muted)">
          0 pares
        </text>

        {/* Main variogram axes & grid */}
        {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
          const val = maxY * frac;
          const yy = syMain(val);
          return (
            <g key={`yg-${frac}`}>
              <line x1={pad.l} y1={yy} x2={W - pad.r} y2={yy} stroke="var(--border)" strokeDasharray="3 3" />
              <text x={pad.l - 7} y={yy + 3.5} textAnchor="end" fontSize="10" fill="var(--muted)">
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}
        {[0, 0.25, 0.5, 0.75, 1].map((frac) => {
          const xv = maxX * frac;
          const xx = sx(xv);
          return (
            <g key={`xg-${frac}`}>
              <line x1={xx} y1={mainY0} x2={xx} y2={mainY0 + mainH} stroke="var(--border)" strokeDasharray="2 3" />
              <text x={xx} y={H - 18} textAnchor="middle" fontSize="10" fill="var(--muted)">
                {xv.toFixed(0)}
              </text>
            </g>
          );
        })}
        <line x1={pad.l} y1={mainY0} x2={pad.l} y2={mainY0 + mainH} stroke="var(--ink)" strokeWidth={1.1} />
        <line x1={pad.l} y1={mainY0 + mainH} x2={W - pad.r} y2={mainY0 + mainH} stroke="var(--ink)" strokeWidth={1.1} />

        {/* Sample variance dashed reference line */}
        {sampleVariance <= maxY ? (
          <>
            <line
              x1={pad.l}
              y1={syMain(sampleVariance)}
              x2={W - pad.r}
              y2={syMain(sampleVariance)}
              stroke="#64748b"
              strokeWidth={1.4}
              strokeDasharray="6 4"
            />
            <text x={W - pad.r - 4} y={syMain(sampleVariance) - 4} textAnchor="end" fontSize="9.5" fill="#475569">
              Varianza muestral σ² = {sampleVariance.toFixed(2)}
            </text>
          </>
        ) : null}

        {/* Optional cloud points */}
        {showCloud && cloudPoints
          ? cloudPoints.map(([hKm, gVal], idx) => (
            <circle
              key={`cl-${idx}`}
              cx={sx(Math.min(hKm, maxX))}
              cy={syMain(Math.min(gVal, maxY))}
              r={1.7}
              fill="rgba(100, 116, 139, 0.35)"
            />
          ))
          : null}

        {/* Theoretical curves */}
        {selectedModels.map((mkey) => {
          const fit = models[mkey];
          if (!fit || !fit.curve_semivariance.length) return null;
          const pts = lags.map((lv, i) => `${sx(lv).toFixed(1)},${syMain(fit.curve_semivariance[i] ?? 0).toFixed(1)}`).join(" ");
          return (
            <polyline
              key={mkey}
              fill="none"
              stroke={MODEL_COLORS[mkey] ?? "#0284c7"}
              strokeWidth={2.2}
              points={pts}
            />
          );
        })}

        {/* Experimental binned points */}
        {lags.map((lv, i) => (
          <circle
            key={`ep-${i}`}
            cx={sx(lv)}
            cy={syMain(gam[i])}
            r={3.8}
            fill="#0f172a"
            stroke="#ffffff"
            strokeWidth={1.1}
          >
            <title>{`h = ${lv.toFixed(1)} km | γ(h) = ${gam[i].toFixed(3)} (mm/h)² | pares = ${cnt[i]}`}</title>
          </circle>
        ))}

        <text x={W / 2} y={H - 3} textAnchor="middle" fontSize="11" fontWeight="600" fill="var(--ink)">
          Distancia de separación h (km, EPSG:9377)
        </text>
        <text
          x={14}
          y={mainY0 + mainH / 2}
          textAnchor="middle"
          fontSize="11"
          fontWeight="600"
          fill="var(--ink)"
          transform={`rotate(-90 14 ${mainY0 + mainH / 2})`}
        >
          Semivarianza γ(h) [(mm/h)²]
        </text>
      </svg>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem 1rem", fontSize: "0.78rem", color: "var(--muted)", marginBlockStart: "0.35rem" }}>
        <span>● Semivarianza experimental</span>
        {selectedModels.map((m) => (
          <span key={m} style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: 14, height: 0, borderTop: `2.5px solid ${MODEL_COLORS[m] ?? "#0284c7"}`, display: "inline-block" }} />
            <span>
              {models[m]?.label ?? m} (a={models[m]?.range_km ?? "?"} km, R²={models[m]?.r2_vario ?? "?"})
            </span>
          </span>
        ))}
      </div>
    </div>
  );
}

export function AnisotropyDirectionalChart({
  directions,
  anisotropyRatio,
  majorDirection,
  title,
}: {
  directions: Array<{
    angle_key: string;
    label: string;
    lag_centers_km: number[];
    semivariance: number[];
    range_km: number;
    sill: number;
  }>;
  anisotropyRatio: number;
  majorDirection: string;
  title: string;
}) {
  const W = 560;
  const H = 300;
  const pad = { l: 54, r: 20, t: 22, b: 42 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;
  const allX = directions.flatMap((d) => d.lag_centers_km);
  const allY = directions.flatMap((d) => d.semivariance);
  const maxX = Math.max(...allX, 200);
  const maxY = Math.max(...allY, 1) * 1.1;

  const sx = (x: number) => pad.l + (x / maxX) * plotW;
  const sy = (y: number) => pad.t + plotH - (y / maxY) * plotH;

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">
          Razón anisotropía = {anisotropyRatio.toFixed(2)} · Eje mayor: {majorDirection}
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => {
          const yy = sy(maxY * f);
          return (
            <g key={f}>
              <line x1={pad.l} y1={yy} x2={W - pad.r} y2={yy} stroke="var(--border)" strokeDasharray="3 3" />
              <text x={pad.l - 6} y={yy + 3.5} textAnchor="end" fontSize="10" fill="var(--muted)">
                {(maxY * f).toFixed(1)}
              </text>
            </g>
          );
        })}
        {[0, 50, 100, 150, 200].map((xv) => (
          <text key={xv} x={sx(xv)} y={H - 18} textAnchor="middle" fontSize="10" fill="var(--muted)">
            {xv}
          </text>
        ))}
        <line x1={pad.l} y1={pad.t} x2={pad.l} y2={pad.t + plotH} stroke="var(--ink)" />
        <line x1={pad.l} y1={pad.t + plotH} x2={W - pad.r} y2={pad.t + plotH} stroke="var(--ink)" />
        {directions.map((d) => {
          const col = DIR_COLORS[d.angle_key] ?? "#0284c7";
          const pts = d.lag_centers_km.map((x, i) => `${sx(x).toFixed(1)},${sy(d.semivariance[i] ?? 0).toFixed(1)}`).join(" ");
          return (
            <g key={d.angle_key}>
              <polyline fill="none" stroke={col} strokeWidth={2} points={pts} />
              {d.lag_centers_km.map((x, i) => (
                <circle key={i} cx={sx(x)} cy={sy(d.semivariance[i] ?? 0)} r={2.8} fill={col} />
              ))}
            </g>
          );
        })}
        <text x={W / 2} y={H - 3} textAnchor="middle" fontSize="10.5" fontWeight="600" fill="var(--ink)">
          Distancia h (km, tolerancia angular ±22.5°)
        </text>
        <text x={14} y={pad.t + plotH / 2} textAnchor="middle" fontSize="10.5" fontWeight="600" fill="var(--ink)" transform={`rotate(-90 14 ${pad.t + plotH / 2})`}>
          Semivarianza γ(h) [(mm/h)²]
        </text>
      </svg>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem 0.9rem", fontSize: "0.78rem", color: "var(--muted)", marginBlockStart: "0.35rem" }}>
        {directions.map((d) => (
          <span key={d.angle_key} style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}>
            <span style={{ width: 12, height: 0, borderTop: `2.5px solid ${DIR_COLORS[d.angle_key] ?? "#0284c7"}`, display: "inline-block" }} />
            <span>{d.label}: rango = {d.range_km.toFixed(1)} km</span>
          </span>
        ))}
      </div>
    </div>
  );
}

export function CvTournamentChart({
  rows,
  protocolLabel,
}: {
  rows: SurfaceCvMetricRow[];
  protocolLabel: string;
}) {
  const maxRmse = Math.max(...rows.map((r) => r.rmse), 1) * 1.12;
  const W = 640;
  const H = 285;
  const pad = { l: 118, r: 162, t: 18, b: 48 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;
  const rowH = plotH / Math.max(rows.length, 1);

  const methodLabels: Record<string, string> = {
    NN: "Vecino cerc. (NN)",
    Delaunay: "Delaunay lineal",
    IDW: "IDW óptimo",
    SK: "Kriging Simple",
    OK: "Kriging Ordinario",
    UK_linear: "UK Lineal",
    UK_quad: "UK Cuadrático",
    UK_phys: "UK Fisiográfico",
  };
  const minRmse = Math.min(...rows.map((r) => r.rmse));

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>Comparativa RMSE de validación cruzada ({protocolLabel})</h3>
        <span className="badge-pill">Menor RMSE = mayor precisión espacial</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={`Torneo CV ${protocolLabel}`}>
        {rows.map((r, i) => {
          const y = pad.t + i * rowH + 4;
          const bh = Math.max(12, rowH - 8);
          const bw = (r.rmse / maxRmse) * plotW;
          const isBest = Math.abs(r.rmse - minRmse) < 1e-6;
          return (
            <g key={r.method}>
              <text x={pad.l - 8} y={y + bh / 2 + 3.5} textAnchor="end" fontSize="10.5" fontWeight={isBest ? "700" : "500"} fill="var(--ink)">
                {methodLabels[r.method] ?? r.method}
              </text>
              <rect
                x={pad.l}
                y={y}
                width={bw}
                height={bh}
                rx={3}
                fill={isBest ? "#059669" : r.method.includes("K") || r.method === "OK" || r.method === "SK" ? "#0284c7" : "#94a3b8"}
              />
              <text x={pad.l + bw + 6} y={y + bh / 2 + 3.5} fontSize="10" fontWeight="600" fill="var(--ink)">
                {r.rmse.toFixed(3)} mm/h (R²={r.r2_cv.toFixed(3)})
              </text>
            </g>
          );
        })}
        <text x={pad.l + plotW / 2} y={H - 22} textAnchor="middle" fontSize="10.5" fontWeight="600" fill="var(--muted)">
          RMSE en validación cruzada (mm/h)
        </text>
        <g transform={`translate(${pad.l}, ${H - 8})`} fontSize="9.5" fill="var(--muted)">
          <rect x={0} y={-8} width={10} height={8} rx={2} fill="#059669" />
          <text x={14} y={0}>Ganador (mín. RMSE)</text>
          <rect x={135} y={-8} width={10} height={8} rx={2} fill="#0284c7" />
          <text x={149} y={0}>Familia Kriging (BLUE)</text>
          <rect x={280} y={-8} width={10} height={8} rx={2} fill="#94a3b8" />
          <text x={294} y={0}>Determinísticos (NN / Delaunay / IDW)</text>
        </g>
      </svg>
    </div>
  );
}

export function ObservedVsPredictedAndZScoreChart({
  obs,
  pred,
  zScores,
  methodLabel,
}: {
  obs: number[];
  pred: number[];
  zScores: number[];
  methodLabel: string;
}) {
  const W = 580;
  const H = 280;
  const pMin = Math.min(...obs, ...pred, 0);
  const pMax = Math.max(...obs, ...pred, 1) * 1.04;
  const pMid = 0.5 * (pMin + pMax);
  const span = pMax > pMin ? pMax - pMin : 1;

  // Subsample evenly up to 450 points for snappy SVG scatter
  const step = Math.max(1, Math.floor(obs.length / 450));
  const scPts = obs
    .map((o, i) => [o, pred[i], zScores[i] ?? 0] as const)
    .filter((_, i) => i % step === 0);

  // Left box [48..266], Right z-hist [328..560]
  const sx = (v: number) => 48 + ((v - pMin) / span) * 218;
  const sy = (v: number) => 222 - ((v - pMin) / span) * 195;

  // Bin z-scores in [-4, 4] across 16 bins (bin width dz = 0.5)
  const zBins = Array(16).fill(0);
  for (const z of zScores) {
    const idx = Math.min(15, Math.max(0, Math.floor(((z + 4) / 8) * 16)));
    zBins[idx] += 1;
  }
  const maxBin = Math.max(...zBins, 1);
  const dz = 0.5;
  const nTotal = Math.max(zScores.length, 1);
  // Theoretical N(0,1) curve scaled to bin count heights
  const normalPts = Array.from({ length: 65 }, (_, k) => {
    const z = -4 + (k / 64) * 8;
    const pdf = Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
    const expectedCount = pdf * dz * nTotal;
    const x = 328 + ((z + 4) / 8) * 232;
    const y = 222 - Math.min(1.05, expectedCount / maxBin) * 184;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>Dispersión Observado vs. Predicho y calibración de z-scores ({methodLabel})</h3>
        <span className="badge-pill">Recta 1:1 y distribución normal teórica N(0, 1)</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={`Diagnóstico CV ${methodLabel}`}>
        {/* Left: Observed vs Predicted */}
        <line x1={48} y1={27} x2={48} y2={222} stroke="var(--ink)" />
        <line x1={48} y1={222} x2={266} y2={222} stroke="var(--ink)" />
        <line x1={sx(pMin)} y1={sy(pMin)} x2={sx(pMax)} y2={sy(pMax)} stroke="#dc2626" strokeWidth={1.6} strokeDasharray="5 3" />
        {scPts.map(([o, p, z], idx) => (
          <circle
            key={idx}
            cx={sx(o)}
            cy={sy(p)}
            r={2.1}
            fill={interpolateRdBu(1 - Math.max(0, Math.min(1, (z + 3) / 6)))}
            fillOpacity={0.78}
          />
        ))}
        <text x={157} y={251} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Observado max_pp (mm/h)
        </text>
        <text x={14} y={125} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)" transform="rotate(-90 14 125)">
          Predicho CV (mm/h)
        </text>
        <text x={48} y={236} fontSize="9.2" fill="var(--muted)">{pMin.toFixed(0)}</text>
        <text x={157} y={236} textAnchor="middle" fontSize="9.2" fill="var(--muted)">{pMid.toFixed(0)}</text>
        <text x={266} y={236} textAnchor="end" fontSize="9.2" fill="var(--muted)">{pMax.toFixed(0)}</text>
        <text x={43} y={224} textAnchor="end" fontSize="9.2" fill="var(--muted)">{pMin.toFixed(0)}</text>
        <text x={43} y={126} textAnchor="end" fontSize="9.2" fill="var(--muted)">{pMid.toFixed(0)}</text>
        <text x={43} y={32} textAnchor="end" fontSize="9.2" fill="var(--muted)">{pMax.toFixed(0)}</text>

        {/* Right: z-score histogram + N(0,1) curve */}
        <line x1={328} y1={27} x2={328} y2={222} stroke="var(--ink)" />
        <line x1={328} y1={222} x2={560} y2={222} stroke="var(--ink)" />
        {zBins.map((cnt, b) => {
          const x = 328 + (b / 16) * 232;
          const bw = 232 / 16 - 1.5;
          const bh = (cnt / maxBin) * 184;
          return (
            <rect key={b} x={x} y={222 - bh} width={bw} height={bh} fill="rgba(2, 132, 199, 0.55)" stroke="#0284c7" strokeWidth={0.7} />
          );
        })}
        <polyline fill="none" stroke="#0f172a" strokeWidth={1.9} points={normalPts} />
        <line x1={328 + 0.5 * 232} y1={27} x2={328 + 0.5 * 232} y2={222} stroke="#475569" strokeDasharray="4 3" />
        <line x1={328 + ((1.96 + 4) / 8) * 232} y1={27} x2={328 + ((1.96 + 4) / 8) * 232} y2={222} stroke="#dc2626" strokeDasharray="3 3" />
        <line x1={328 + ((-1.96 + 4) / 8) * 232} y1={27} x2={328 + ((-1.96 + 4) / 8) * 232} y2={222} stroke="#dc2626" strokeDasharray="3 3" />
        {[
          { z: -4, lbl: "−4" },
          { z: -1.96, lbl: "−1.96" },
          { z: 0, lbl: "0" },
          { z: 1.96, lbl: "+1.96" },
          { z: 4, lbl: "+4" },
        ].map((tk) => (
          <text
            key={tk.lbl}
            x={328 + ((tk.z + 4) / 8) * 232}
            y={236}
            textAnchor="middle"
            fontSize="8.8"
            fill={Math.abs(tk.z) === 1.96 ? "#dc2626" : "var(--muted)"}
          >
            {tk.lbl}
          </text>
        ))}
        <text x={324} y={222} textAnchor="end" fontSize="9" fill="var(--muted)">0</text>
        <text x={324} y={40} textAnchor="end" fontSize="9" fill="var(--muted)">{maxBin}</text>
        <text x={444} y={251} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Error estandarizado z = (Z − Ẑ) / σ_K (±1,96 en rojo)
        </text>
        <text x={290} y={272} textAnchor="middle" fontSize="9.2" fill="var(--muted)">
          Color RdBu en dispersión: z ∈ [−3, +3] · Línea negra discontinua curva: densidad teórica N(0, 1)
        </text>
      </svg>
    </div>
  );
}

export function DistanceDifferenceChart({
  cloudPoints,
  title,
}: {
  cloudPoints: Array<[number, number, number]>;
  title: string;
}) {
  const W = 580;
  const H = 250;
  const pad = { l: 54, r: 22, t: 22, b: 42 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;

  const maxH = Math.max(...cloudPoints.map((c) => c[0]), 200);
  const absVals = cloudPoints.map((c) => c[2]).sort((a, b) => a - b);
  const p98 = absVals.length ? absVals[Math.floor(absVals.length * 0.98)] : 25;
  const maxD = Math.max(p98 * 1.15, 5);

  const nBins = 10;
  const binRows = Array.from({ length: nBins }, (_, b) => {
    const lo = (b / nBins) * maxH;
    const hi = ((b + 1) / nBins) * maxH;
    const valsIn = cloudPoints
      .filter((c) => c[0] >= lo && (b === nBins - 1 ? c[0] <= hi : c[0] < hi))
      .map((c) => c[2])
      .sort((a, bVal) => a - bVal);
    if (!valsIn.length) return { mid: 0.5 * (lo + hi), med: null as number | null, p90: null as number | null };
    return {
      mid: 0.5 * (lo + hi),
      med: valsIn[Math.floor(valsIn.length * 0.5)],
      p90: valsIn[Math.floor(valsIn.length * 0.9)],
    };
  });

  const sx = (h: number) => pad.l + (h / maxH) * plotW;
  const sy = (d: number) => pad.t + plotH - Math.min(1, Math.max(0, d / maxD)) * plotH;

  const medPts = binRows.filter((b) => b.med !== null).map((b) => `${sx(b.mid).toFixed(1)},${sy(b.med!).toFixed(1)}`).join(" ");
  const p90Pts = binRows.filter((b) => b.p90 !== null).map((b) => `${sx(b.mid).toFixed(1)},${sy(b.p90!).toFixed(1)}`).join(" ");

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">Dispersión de parejas |Z(sᵢ) − Z(sⱼ)| vs. distancia h</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => {
          const val = f * maxD;
          const yy = sy(val);
          return (
            <g key={`dd-y-${f}`}>
              <line x1={pad.l} y1={yy} x2={W - pad.r} y2={yy} stroke="var(--border)" strokeDasharray="3 3" />
              <text x={pad.l - 6} y={yy + 3.5} textAnchor="end" fontSize="9.5" fill="var(--muted)">
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => {
          const hv = f * maxH;
          const xx = sx(hv);
          return (
            <g key={`dd-x-${f}`}>
              <line x1={xx} y1={pad.t} x2={xx} y2={pad.t + plotH} stroke="var(--border)" strokeDasharray="2 3" />
              <text x={xx} y={pad.t + plotH + 14} textAnchor="middle" fontSize="9.5" fill="var(--muted)">
                {hv.toFixed(0)}
              </text>
            </g>
          );
        })}
        <line x1={pad.l} y1={pad.t} x2={pad.l} y2={pad.t + plotH} stroke="var(--ink)" />
        <line x1={pad.l} y1={pad.t + plotH} x2={W - pad.r} y2={pad.t + plotH} stroke="var(--ink)" />
        {cloudPoints.map(([hKm, , absDiff], i) => (
          <circle
            key={i}
            cx={sx(Math.min(hKm, maxH))}
            cy={sy(absDiff)}
            r={1.7}
            fill="rgba(2, 132, 199, 0.28)"
          />
        ))}
        {medPts ? <polyline fill="none" stroke="#0f172a" strokeWidth={2.2} points={medPts} /> : null}
        {p90Pts ? <polyline fill="none" stroke="#d97706" strokeWidth={2.0} strokeDasharray="5 3" points={p90Pts} /> : null}
        <text x={pad.l + plotW / 2} y={H - 5} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Distancia de separación h (km)
        </text>
        <text x={14} y={pad.t + plotH / 2} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)" transform={`rotate(-90 14 ${pad.t + plotH / 2})`}>
          Diferencia absoluta |ΔZ| (mm/h)
        </text>
      </svg>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.8rem", fontSize: "0.78rem", color: "var(--muted)", marginBlockStart: "0.25rem" }}>
        <span>● Parejas muestreadas (n={cloudPoints.length})</span>
        <span style={{ color: "#0f172a" }}>— Mediana por intervalo</span>
        <span style={{ color: "#d97706" }}>-- Percentil 90 por intervalo</span>
      </div>
    </div>
  );
}
