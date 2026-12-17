import type {
  GpArdFeatureItem,
  GpCalibrationBin,
  GpLmlProfilePoint,
  GpTransectData,
} from "../../types/api";

export function GpTransectPosteriorChart({
  transect,
  title,
}: {
  transect: GpTransectData;
  title: string;
}) {
  const W = 640;
  const H = 290;
  const pad = { l: 54, r: 22, t: 24, b: 48 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;

  const xs = transect.x_km;
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const xSpan = Math.max(maxX - minX, 1);

  const obsYs = transect.observed_band.map((p) => p[1]);
  const allY = [...transect.ci95_lo, ...transect.ci95_hi, ...obsYs, ...transect.samples.flat()];
  const minY = Math.min(0, ...allY);
  const maxY = Math.max(10, ...allY) * 1.06;
  const ySpan = Math.max(maxY - minY, 1);

  const sx = (x: number) => pad.l + ((x - minX) / xSpan) * plotW;
  const sy = (y: number) => pad.t + plotH - ((y - minY) / ySpan) * plotH;

  const upper = xs.map((x, i) => `${sx(x).toFixed(1)},${sy(transect.ci95_hi[i]).toFixed(1)}`);
  const lower = [...xs]
    .reverse()
    .map((x, ri) => {
      const i = xs.length - 1 - ri;
      return `${sx(x).toFixed(1)},${sy(transect.ci95_lo[i]).toFixed(1)}`;
    });
  const meanPts = xs.map((x, i) => `${sx(x).toFixed(1)},${sy(transect.mean[i]).toFixed(1)}`).join(" ");

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">
          Latitud Y ≈ {transect.y_mid_km.toFixed(0)} km · 10 realizaciones Cholesky + banda IC 95 %
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => {
          const val = minY + f * ySpan;
          const yy = sy(val);
          return (
            <g key={`tr-y-${f}`}>
              <line x1={pad.l} y1={yy} x2={W - pad.r} y2={yy} stroke="var(--border)" strokeDasharray="3 3" />
              <text x={pad.l - 6} y={yy + 3.5} textAnchor="end" fontSize="9.5" fill="var(--muted)">
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => {
          const xv = minX + f * xSpan;
          const xx = sx(xv);
          return (
            <g key={`tr-x-${f}`}>
              <line x1={xx} y1={pad.t} x2={xx} y2={pad.t + plotH} stroke="var(--border)" strokeDasharray="2 3" />
              <text x={xx} y={pad.t + plotH + 14} textAnchor="middle" fontSize="9.5" fill="var(--muted)">
                {xv.toFixed(0)}
              </text>
            </g>
          );
        })}
        <line x1={pad.l} y1={pad.t} x2={pad.l} y2={pad.t + plotH} stroke="var(--ink)" />
        <line x1={pad.l} y1={pad.t + plotH} x2={W - pad.r} y2={pad.t + plotH} stroke="var(--ink)" />

        <polygon points={[...upper, ...lower].join(" ")} fill="rgba(2, 132, 199, 0.16)" />
        {transect.samples.map((samp, sIdx) => (
          <polyline
            key={`smp-${sIdx}`}
            fill="none"
            stroke="rgba(124, 58, 237, 0.38)"
            strokeWidth={1.15}
            points={xs.map((x, i) => `${sx(x).toFixed(1)},${sy(samp[i]).toFixed(1)}`).join(" ")}
          />
        ))}
        <polyline fill="none" stroke="#0284c7" strokeWidth={2.6} points={meanPts} />
        {transect.observed_band.map(([ox, oy], idx) => (
          <circle key={`ob-${idx}`} cx={sx(ox)} cy={sy(oy)} r={2.8} fill="#0f172a" fillOpacity={0.65} />
        ))}
        <text x={pad.l + plotW / 2} y={H - 18} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Coordenada Este X (km, EPSG:9377 · Pacífico → Chocó → Andes → Magdalena)
        </text>
        <text x={14} y={pad.t + plotH / 2} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)" transform={`rotate(-90 14 ${pad.t + plotH / 2})`}>
          P_max convectivo (mm/h)
        </text>
        <text x={pad.l + plotW / 2} y={H - 4} textAnchor="middle" fontSize="9.2" fill="var(--muted)">
          Azul: media μ*(s) y banda ±1,96σ · Violeta: 10 curvas posteriores f* = μ* + L*u · Puntos: id_xmax (±22 km de la franja)
        </text>
      </svg>
    </div>
  );
}

export function GpLmlOccamProfileChart({
  profile,
  title,
}: {
  profile: GpLmlProfilePoint[];
  title: string;
}) {
  const W = 580;
  const H = 265;
  const pad = { l: 54, r: 24, t: 22, b: 48 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;

  const ells = profile.map((p) => p.length_scale_km);
  const minLog = Math.log10(Math.min(...ells, 15));
  const maxLog = Math.log10(Math.max(...ells, 350));
  const sx = (el: number) => pad.l + ((Math.log10(el) - minLog) / Math.max(maxLog - minLog, 1e-6)) * plotW;

  const norm01 = (arr: number[]) => {
    const mn = Math.min(...arr);
    const mx = Math.max(...arr);
    const sp = Math.max(mx - mn, 1e-9);
    return arr.map((v) => (v - mn) / sp);
  };
  const lmlN = norm01(profile.map((p) => p.lml));
  const trN = norm01(profile.map((p) => p.rmse_train));
  const teN = norm01(profile.map((p) => p.rmse_test));
  const sy = (v01: number) => pad.t + plotH - v01 * plotH;

  const bestLmlIdx = profile.reduce((bi, p, i, a) => (p.lml > a[bi].lml ? i : bi), 0);
  const bestTeIdx = profile.reduce((bi, p, i, a) => (p.rmse_test < a[bi].rmse_test ? i : bi), 0);

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">
          Óptimo LML: ℓ={profile[bestLmlIdx]?.length_scale_km ?? "?"} km · Mín. RMSE test: ℓ={profile[bestTeIdx]?.length_scale_km ?? "?"} km
        </span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <line key={f} x1={pad.l} y1={sy(f)} x2={W - pad.r} y2={sy(f)} stroke="var(--border)" strokeDasharray="3 3" />
        ))}
        {[20, 40, 80, 160, 320].map((el) => (
          <g key={el}>
            <line x1={sx(el)} y1={pad.t} x2={sx(el)} y2={pad.t + plotH} stroke="var(--border)" strokeDasharray="2 3" />
            <text x={sx(el)} y={pad.t + plotH + 14} textAnchor="middle" fontSize="9.5" fill="var(--muted)">
              {el} km
            </text>
          </g>
        ))}
        <line x1={pad.l} y1={pad.t} x2={pad.l} y2={pad.t + plotH} stroke="var(--ink)" />
        <line x1={pad.l} y1={pad.t + plotH} x2={W - pad.r} y2={pad.t + plotH} stroke="var(--ink)" />

        <line x1={sx(profile[bestLmlIdx].length_scale_km)} y1={pad.t} x2={sx(profile[bestLmlIdx].length_scale_km)} y2={pad.t + plotH} stroke="#059669" strokeDasharray="4 3" />
        <line x1={sx(profile[bestTeIdx].length_scale_km)} y1={pad.t} x2={sx(profile[bestTeIdx].length_scale_km)} y2={pad.t + plotH} stroke="#d97706" strokeDasharray="3 3" />

        <polyline fill="none" stroke="#059669" strokeWidth={2.4} points={profile.map((p, i) => `${sx(p.length_scale_km).toFixed(1)},${sy(lmlN[i]).toFixed(1)}`).join(" ")} />
        <polyline fill="none" stroke="#0284c7" strokeWidth={2.0} strokeDasharray="5 3" points={profile.map((p, i) => `${sx(p.length_scale_km).toFixed(1)},${sy(trN[i]).toFixed(1)}`).join(" ")} />
        <polyline fill="none" stroke="#d97706" strokeWidth={2.2} points={profile.map((p, i) => `${sx(p.length_scale_km).toFixed(1)},${sy(teN[i]).toFixed(1)}`).join(" ")} />

        <text x={pad.l + plotW / 2} y={H - 18} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Longitud de escala ℓ (km, escala logarítmica)
        </text>
        <text x={14} y={pad.t + plotH / 2} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)" transform={`rotate(-90 14 ${pad.t + plotH / 2})`}>
          Magnitud normalizada [0, 1]
        </text>
        <g transform={`translate(${pad.l}, ${H - 4})`} fontSize="9.2" fill="var(--muted)">
          <line x1={0} y1={-3} x2={14} y2={-3} stroke="#059669" strokeWidth={2.4} />
          <text x={18} y={0}>LML marginal (máx. = equilibrio Occam)</text>
          <line x1={225} y1={-3} x2={239} y2={-3} stroke="#0284c7" strokeWidth={2} strokeDasharray="4 2" />
          <text x={243} y={0}>RMSE train</text>
          <line x1={318} y1={-3} x2={332} y2={-3} stroke="#d97706" strokeWidth={2.2} />
          <text x={336} y={0}>RMSE validación 20 %</text>
        </g>
      </svg>
    </div>
  );
}

export function GpArdRelevanceChart({
  features,
  title,
}: {
  features: GpArdFeatureItem[];
  title: string;
}) {
  const W = 560;
  const H = 220;
  const pad = { l: 150, r: 90, t: 20, b: 34 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;
  const rowH = plotH / Math.max(features.length, 1);
  const maxPct = Math.max(...features.map((f) => f.share_pct), 10) * 1.1;

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>{title}</h3>
        <span className="badge-pill">Relevancia ARD inversa (1/ℓ_d): menor ℓ_d = mayor sensibilidad física</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={title}>
        {features.map((f, i) => {
          const y = pad.t + i * rowH + 6;
          const bh = Math.max(14, rowH - 12);
          const bw = (f.share_pct / maxPct) * plotW;
          return (
            <g key={f.feature}>
              <text x={pad.l - 8} y={y + bh / 2 + 3.5} textAnchor="end" fontSize="10.2" fontWeight="600" fill="var(--ink)">
                {f.feature}
              </text>
              <rect x={pad.l} y={y} width={bw} height={bh} rx={3} fill={i >= 2 ? "#059669" : "#0284c7"} />
              <text x={pad.l + bw + 6} y={y + bh / 2 + 3.5} fontSize="9.8" fontWeight="600" fill="var(--ink)">
                {f.share_pct.toFixed(1)} % (ℓ={f.length_scale_std.toFixed(2)})
              </text>
            </g>
          );
        })}
        <text x={pad.l + plotW / 2} y={H - 6} textAnchor="middle" fontSize="9.8" fill="var(--muted)">
          Peso relativo ARD en espacio estandarizado [x, y, distancia a costa, sector marítimo]
        </text>
      </svg>
    </div>
  );
}

export function GpCalibrationAndLgcpCharts({
  calBins,
  lgcpRows,
  datasetLabel,
}: {
  calBins: GpCalibrationBin[];
  lgcpRows: Array<{ model: string; pearson_dispersion: number; moran_i_resid: number; pseudo_r2: number }>;
  datasetLabel: string;
}) {
  const W = 580;
  const H = 240;
  const sx = (p: number) => 46 + p * 205;
  const sy = (p: number) => 195 - p * 165;

  const ppm = lgcpRows[0];
  const lgcp = lgcpRows[1];
  const maxDisp = Math.max(ppm?.pearson_dispersion ?? 1, lgcp?.pearson_dispersion ?? 1, 1.5);

  return (
    <div className="surface-card">
      <div className="section-head" style={{ marginBlockEnd: "0.4rem" }}>
        <h3>Calibración GPC (Bernoulli ≥ P75) y diagnóstico espacial LGCP vs. Poisson PPM ({datasetLabel})</h3>
        <span className="badge-pill">Filtros no gaussianos de Laplace (15_GP §Tabla 4)</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" role="img" aria-label={`Calibración GPC y diagnóstico LGCP ${datasetLabel}`}>
        {/* Left: GPC Reliability Diagram */}
        <line x1={46} y1={30} x2={46} y2={195} stroke="var(--ink)" />
        <line x1={46} y1={195} x2={251} y2={195} stroke="var(--ink)" />
        <line x1={sx(0)} y1={sy(0)} x2={sx(1)} y2={sy(1)} stroke="#dc2626" strokeDasharray="4 3" />
        <polyline
          fill="none"
          stroke="#0284c7"
          strokeWidth={2.3}
          points={calBins.map((b) => `${sx(b.pred_mean).toFixed(1)},${sy(b.obs_freq).toFixed(1)}`).join(" ")}
        />
        {calBins.map((b) => (
          <circle key={b.bin} cx={sx(b.pred_mean)} cy={sy(b.obs_freq)} r={3.6} fill="#0284c7" stroke="white" strokeWidth={1} />
        ))}
        <text x={148} y={214} textAnchor="middle" fontSize="9.8" fontWeight="600" fill="var(--ink)">
          Probabilidad predicha GPC P(P_max ≥ P75)
        </text>
        <text x={14} y={112} textAnchor="middle" fontSize="9.8" fontWeight="600" fill="var(--ink)" transform="rotate(-90 14 112)">
          Frecuencia observada
        </text>
        <text x={42} y={198} textAnchor="end" fontSize="8.8" fill="var(--muted)">0</text>
        <text x={42} y={35} textAnchor="end" fontSize="8.8" fill="var(--muted)">1.0</text>
        <text x={251} y={206} textAnchor="end" fontSize="8.8" fill="var(--muted)">1.0</text>

        {/* Right: Poisson PPM vs LGCP bars for dispersion & Moran */}
        <line x1={322} y1={30} x2={322} y2={195} stroke="var(--ink)" />
        <line x1={322} y1={195} x2={560} y2={195} stroke="var(--ink)" />
        {ppm && lgcp ? (
          <>
            <rect x={346} y={195 - (ppm.pearson_dispersion / maxDisp) * 145} width={34} height={(ppm.pearson_dispersion / maxDisp) * 145} fill="#94a3b8" rx={3} />
            <text x={363} y={190 - (ppm.pearson_dispersion / maxDisp) * 145} textAnchor="middle" fontSize="9" fontWeight="700" fill="var(--ink)">
              {ppm.pearson_dispersion.toFixed(2)}
            </text>
            <rect x={386} y={195 - (lgcp.pearson_dispersion / maxDisp) * 145} width={34} height={(lgcp.pearson_dispersion / maxDisp) * 145} fill="#059669" rx={3} />
            <text x={403} y={190 - (lgcp.pearson_dispersion / maxDisp) * 145} textAnchor="middle" fontSize="9" fontWeight="700" fill="#059669">
              {lgcp.pearson_dispersion.toFixed(2)}
            </text>
            <text x={383} y={210} textAnchor="middle" fontSize="9.2" fill="var(--ink)">Dispersión φ̂</text>

            <rect x={464} y={195 - Math.max(0, ppm.moran_i_resid) * 155} width={34} height={Math.max(4, Math.max(0, ppm.moran_i_resid) * 155)} fill="#94a3b8" rx={3} />
            <text x={481} y={190 - Math.max(0, ppm.moran_i_resid) * 155} textAnchor="middle" fontSize="9" fontWeight="700" fill="var(--ink)">
              {ppm.moran_i_resid.toFixed(3)}
            </text>
            <rect x={504} y={195 - Math.max(0, lgcp.moran_i_resid) * 155} width={34} height={Math.max(4, Math.max(0, lgcp.moran_i_resid) * 155)} fill="#0284c7" rx={3} />
            <text x={521} y={190 - Math.max(0, lgcp.moran_i_resid) * 155} textAnchor="middle" fontSize="9" fontWeight="700" fill="#0284c7">
              {lgcp.moran_i_resid.toFixed(3)}
            </text>
            <text x={501} y={210} textAnchor="middle" fontSize="9.2" fill="var(--ink)">Moran residual</text>
          </>
        ) : null}
        <text x={440} y={232} textAnchor="middle" fontSize="9.2" fill="var(--muted)">
          Gris: Poisson PPM sin campo latente · Color: LGCP con campo latente Z(s) (775 celdas)
        </text>
      </svg>
    </div>
  );
}
