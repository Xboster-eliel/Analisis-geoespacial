import { useMemo, useState } from "react";
import type { GlmDomain } from "../../types/api";

function fact(k: number): number {
  let r = 1;
  for (let i = 2; i <= k; i++) r *= i;
  return r;
}

function logGammaInt(z: number): number {
  let acc = 0;
  for (let i = 1; i < Math.round(z); i++) acc += Math.log(i);
  return acc;
}

/* ============================================================================
 * CAP 6 · Simulador Normal + Recta Lineal OLS y Residuos
 * ========================================================================== */
export function Cap6GaussianLab({ domain = "point" }: { domain?: GlmDomain }) {
  const [slope, setSlope] = useState(0.75);
  const [noise, setNoise] = useState(0.55);

  const pts = useMemo(() => {
    const rawX = [-2.2, -1.7, -1.2, -0.7, -0.2, 0.3, 0.8, 1.3, 1.8, 2.3];
    const eps = [0.6, -0.8, 0.4, 0.9, -0.5, -0.7, 0.8, -0.3, 0.5, -0.9];
    return rawX.map((x, i) => {
      const yHat = 2.5 + slope * x;
      const yObs = yHat + eps[i] * noise;
      return { x, yObs, yHat, resid: yObs - yHat };
    });
  }, [slope, noise]);

  const rss = pts.reduce((s, p) => s + p.resid ** 2, 0);
  const syy = pts.reduce((s, p) => s + (p.yObs - 2.5) ** 2, 0);
  const r2 = Math.max(0, Math.min(1, 1 - rss / Math.max(syy, 1e-6)));

  const sx = (x: number) => 40 + ((x + 2.6) / 5.2) * 260;
  const sy = (y: number) => 195 - (y / 5.5) * 165;

  return (
    <div className="lab-card">
      <h3>
        {domain === "areal"
          ? "Simulador interactivo 2.0.1 · Recta OLS areal, residuos verticales y campana Normal"
          : "Simulador interactivo 6 · Recta OLS, residuos verticales y campana Normal"}
      </h3>
      <p className="kpi-note">
        Ajuste la pendiente real β₁ y el ruido σ para ver cómo cambian los residuos verticales (líneas naranjas) y el R².
      </p>
      <div className="lab-controls">
        <label className="control-field">
          <span>Pendiente β₁: {slope.toFixed(2)}</span>
          <input type="range" min={-0.8} max={1.1} step={0.05} value={slope} onChange={(e) => setSlope(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Dispersión del error σ: {noise.toFixed(2)}</span>
          <input type="range" min={0.1} max={1.4} step={0.05} value={noise} onChange={(e) => setNoise(Number(e.target.value))} />
        </label>
        <span className="badge-pill">R² = {r2.toFixed(3)} · Suma residuos² = {rss.toFixed(2)}</span>
      </div>
      <div className="lab-stage">
        <div>
          <svg viewBox="0 0 340 220" style={{ width: "100%", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
            {[0, 1, 2, 3, 4, 5].map((yv) => (
              <g key={yv}>
                <line x1={38} x2={308} y1={sy(yv)} y2={sy(yv)} stroke="var(--border)" strokeDasharray="3 3" />
                <text x={33} y={sy(yv) + 3.5} textAnchor="end" fontSize={9} fontFamily="var(--font-mono)" fill="var(--muted)">{yv}</text>
              </g>
            ))}
            {[-2, -1, 0, 1, 2].map((xv) => (
              <text key={xv} x={sx(xv)} y={199} textAnchor="middle" fontSize={9} fontFamily="var(--font-mono)" fill="var(--muted)">{xv}</text>
            ))}
            <line x1={38} x2={38} y1={18} y2={190} stroke="var(--ink)" strokeWidth={1} />
            <line x1={38} x2={308} y1={190} y2={190} stroke="var(--ink)" strokeWidth={1} />
            <line x1={sx(-2.5)} y1={sy(2.5 + slope * -2.5)} x2={sx(2.5)} y2={sy(2.5 + slope * 2.5)} stroke="#0072b2" strokeWidth={2.4} />
            {pts.map((p, idx) => (
              <g key={idx}>
                <line x1={sx(p.x)} y1={sy(p.yObs)} x2={sx(p.x)} y2={sy(p.yHat)} stroke="#d55e00" strokeWidth={1.6} strokeDasharray="3 2" />
                <circle cx={sx(p.x)} cy={sy(p.yObs)} r={4.2} fill="var(--ink)" stroke="var(--surface)" strokeWidth={1} />
              </g>
            ))}
            <text x={12} y={104} textAnchor="middle" fontSize={9.5} fill="var(--muted)" transform="rotate(-90 12 104)">Respuesta Y</text>
            <text x={173} y={213} textAnchor="middle" fontSize={10} fill="var(--muted)">Predictor X (estandarizado)</text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2.5 }} /><span>Recta OLS μ = β₀ + β₁X</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "1.8px dashed #d55e00" }} /><span>Residuos eᵢ = yᵢ − ŷᵢ</span></span>
          </div>
        </div>
        <div className="plain-callout" style={{ margin: 0 }}>
          <strong>Lectura intuitiva:</strong> En regresión lineal Gaussiana (OLS), el enlace es la identidad: cada unidad que sube X suma directamente β₁ a Y, suponiendo que los errores verticales son simétricos alrededor de la recta.
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * CAP 7 · Simulador Logit, Sigmoide (μ, s) y Conversor Probabilidad ↔ Odds
 * ========================================================================== */
export function Cap7LogisticLab({ domain = "point" }: { domain?: GlmDomain }) {
  const [mu, setMu] = useState(0);
  const [scale, setScale] = useState(1.0);
  const [xProbe, setXProbe] = useState(1.2);

  const eta = (xProbe - mu) / scale;
  const prob = 1 / (1 + Math.exp(-eta));
  const odds = Math.exp(eta);

  const sx = (x: number) => 42 + ((x + 6) / 12) * 260;
  const sy = (p: number) => 190 - p * 155;

  const curvePath = Array.from({ length: 61 }, (_, i) => {
    const x = -6 + i * 0.2;
    const p = 1 / (1 + Math.exp(-(x - mu) / scale));
    return `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${sy(p).toFixed(1)}`;
  }).join(" ");

  return (
    <div className="lab-card">
      <h3>
        {domain === "areal"
          ? "Simulador interactivo 2.0.2 · Curva sigmoide areal, Odds y función Logit"
          : "Simulador interactivo 7 · Curva sigmoide, Odds y función Logit"}
      </h3>
      <p className="kpi-note">
        Mueva el umbral de inflexión μ, la escala s y el predictor x para ver cómo el Logit convierte cualquier valor real en probabilidad entre 0 y 1.
      </p>
      <div className="lab-controls">
        <label className="control-field">
          <span>Desplazamiento μ: {mu.toFixed(1)}</span>
          <input type="range" min={-3} max={3} step={0.2} value={mu} onChange={(e) => setMu(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Escala s (pendiente): {scale.toFixed(1)}</span>
          <input type="range" min={0.4} max={2.5} step={0.1} value={scale} onChange={(e) => setScale(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Evaluar en x = {xProbe.toFixed(1)}</span>
          <input type="range" min={-5} max={5} step={0.2} value={xProbe} onChange={(e) => setXProbe(Number(e.target.value))} />
        </label>
      </div>
      <div className="lab-stage">
        <div>
          <svg viewBox="0 0 340 225" style={{ width: "100%", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
            {[0, 0.5, 1].map((pv) => (
              <line key={pv} x1={42} x2={302} y1={sy(pv)} y2={sy(pv)} stroke="var(--border)" strokeDasharray="3 3" />
            ))}
            {[-4, -2, 0, 2, 4].map((xv) => (
              <text key={xv} x={sx(xv)} y={201} textAnchor="middle" fontSize={9} fontFamily="var(--font-mono)" fill="var(--muted)">{xv}</text>
            ))}
            <line x1={42} x2={42} y1={28} y2={190} stroke="var(--ink)" strokeWidth={1} />
            <line x1={42} x2={302} y1={190} y2={190} stroke="var(--ink)" strokeWidth={1} />
            <line x1={sx(mu)} x2={sx(mu)} y1={35} y2={190} stroke="#009e73" strokeDasharray="3 3" />
            <path d={curvePath} fill="none" stroke="#0072b2" strokeWidth={2.5} />
            <circle cx={sx(xProbe)} cy={sy(prob)} r={5.5} fill="#d55e00" stroke="#ffffff" strokeWidth={1.5} />
            <text x={36} y={sy(1) + 4} textAnchor="end" fontSize={9.5} fill="var(--muted)">1.0</text>
            <text x={36} y={sy(0.5) + 4} textAnchor="end" fontSize={9.5} fill="var(--muted)">0.5</text>
            <text x={36} y={sy(0) + 4} textAnchor="end" fontSize={9.5} fill="var(--muted)">0.0</text>
            <text x={14} y={110} textAnchor="middle" fontSize={9.5} fill="var(--muted)" transform="rotate(-90 14 110)">Probabilidad p</text>
            <text x={172} y={216} textAnchor="middle" fontSize={10} fill="var(--muted)">Predictor lineal x</text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2.5 }} /><span>Sigmoide logística</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "1.8px dashed #009e73" }} /><span>Inflexión x = μ (p = 0,5)</span></span>
            <span className="chart-legend-item"><i style={{ background: "#d55e00", borderRadius: 999, width: 8, height: 8 }} /><span>{domain === "areal" ? "Valor evaluado x" : "Punto evaluado x"}</span></span>
          </div>
        </div>
        <div className="stack" style={{ gap: "0.5rem" }}>
          <div className="plain-callout" style={{ margin: 0 }}>
            <strong>Conversión en vivo para x = {xProbe.toFixed(1)}:</strong><br />
            • Predictor lineal (log-odds): <strong>η = {eta.toFixed(2)}</strong><br />
            • Razón de momios (Odds): <strong>e^η = {odds.toFixed(2)}</strong> a 1<br />
            • Probabilidad predicha: <strong>p = {(prob * 100).toFixed(1)} %</strong>
          </div>
          <p className="kpi-note" style={{ margin: 0 }}>
            Cuando s es pequeña (curva empinada), un pequeño cambio en x dispara rápidamente la probabilidad desde cerca de 0 hasta cerca de 1.
          </p>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * CAP 8 · Simulador Poisson (PMF λ y Enlace Identidad vs. Logarítmico)
 * ========================================================================== */
export function Cap8PoissonLab({ domain = "point" }: { domain?: GlmDomain }) {
  const [lambda, setLambda] = useState(4.0);
  const [beta1, setBeta1] = useState(0.55);

  const ks = Array.from({ length: 15 }, (_, k) => k);
  const pmfs = ks.map((k) => (Math.pow(lambda, k) * Math.exp(-lambda)) / fact(k));
  const maxP = Math.max(...pmfs, 0.2);

  // Compare identity link (-0.8 + beta1*x) vs log link exp(0.1 + 0.5*beta1*x)
  const xs = [-2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2];
  const sx = (x: number) => 38 + ((x + 2.2) / 4.4) * 260;
  const syLine = (v: number) => 185 - ((v + 1.5) / 11.5) * 145;

  const idPath = xs.map((x, i) => `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${syLine(1.0 + beta1 * 2.5 * x).toFixed(1)}`).join(" ");
  const logPath = xs.map((x, i) => `${i === 0 ? "M" : "L"}${sx(x).toFixed(1)},${syLine(Math.exp(0.4 + beta1 * x)).toFixed(1)}`).join(" ");

  return (
    <div className="lab-card">
      <h3>
        {domain === "areal"
          ? "Simulador interactivo 2.0.3 · Distribución de Poisson areal y función de enlace log"
          : "Simulador interactivo 8 · Distribución de Poisson y función de enlace log"}
      </h3>
      <p className="kpi-note">
        Ajuste la tasa esperada λ para observar los conteos probables, y compare por qué el enlace logarítmico evita tasas negativas absurdas.
      </p>
      <div className="lab-controls">
        <label className="control-field">
          <span>Tasa esperada λ: {lambda.toFixed(1)} {domain === "areal" ? "máscaras" : "eventos"}</span>
          <input type="range" min={0.5} max={10} step={0.5} value={lambda} onChange={(e) => setLambda(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Efecto del predictor β₁: {beta1.toFixed(2)}</span>
          <input type="range" min={0.1} max={1.0} step={0.05} value={beta1} onChange={(e) => setBeta1(Number(e.target.value))} />
        </label>
        <span className="badge-pill">En Poisson: Media = {lambda.toFixed(1)} · Varianza teórica = {lambda.toFixed(1)} · P(Y=0) = {(Math.exp(-lambda) * 100).toFixed(1)} %</span>
      </div>
      <div className="lab-stage">
        <div>
          <svg viewBox="0 0 340 220" style={{ width: "100%", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
            {[0, 0.5, 1].map((f) => (
              <g key={f}>
                <line x1={34} x2={322} y1={180 - f * 145} y2={180 - f * 145} stroke="var(--border)" strokeDasharray="3 3" />
                <text x={30} y={183 - f * 145} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">
                  {(f * maxP).toFixed(2)}
                </text>
              </g>
            ))}
            <line x1={34} x2={322} y1={180} y2={180} stroke="var(--ink)" strokeWidth={1} />
            {ks.map((k, i) => {
              const bx = 36 + i * 19;
              const bh = (pmfs[i] / maxP) * 145;
              return (
                <g key={k}>
                  <rect x={bx} y={180 - bh} width={14} height={bh} fill="#0072b2" fillOpacity={0.85} rx={2} />
                  <text x={bx + 7} y={194} textAnchor="middle" fontSize={9} fill="var(--muted)">{k}</text>
                </g>
              );
            })}
            <text x={176} y={18} textAnchor="middle" fontSize={11} fontWeight={600} fill="var(--ink)">PMF de Poisson (λ = {lambda.toFixed(1)})</text>
            <text x={176} y={210} textAnchor="middle" fontSize={9.5} fill="var(--muted)">Conteo entero k</text>
          </svg>
        </div>

        <div>
          <svg viewBox="0 0 340 220" style={{ width: "100%", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
            {[0, 3, 6, 9].map((v) => (
              <g key={v}>
                <line x1={38} x2={298} y1={syLine(v)} y2={syLine(v)} stroke="var(--border)" strokeDasharray="3 3" />
                <text x={33} y={syLine(v) + 3.5} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">{v}</text>
              </g>
            ))}
            <line x1={38} x2={298} y1={syLine(0)} y2={syLine(0)} stroke="var(--ink)" strokeDasharray="3 3" strokeWidth={1.1} />
            <path d={idPath} fill="none" stroke="var(--muted)" strokeDasharray="5 3" strokeWidth={2} />
            <path d={logPath} fill="none" stroke="#d55e00" strokeWidth={2.4} />
            <text x={170} y={18} textAnchor="middle" fontSize={11} fontWeight={600} fill="var(--ink)">Identidad vs. Enlace Log</text>
            <text x={170} y={208} textAnchor="middle" fontSize={9.5} fill="var(--muted)">El enlace logarítmico siempre garantiza μ = exp(η) &gt; 0</text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 8, width: 12 }} /><span>PMF Poisson</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "2px dashed var(--muted)" }} /><span>Enlace identidad (puede ser &lt; 0)</span></span>
            <span className="chart-legend-item"><i style={{ background: "#d55e00", height: 2.5 }} /><span>Enlace log exp(η) &gt; 0</span></span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ============================================================================
 * CAP 9 · Simulador Binomial Negativa (Sobredispersión vs. Poisson)
 * ========================================================================== */
export function Cap9NegBinLab({ domain = "point" }: { domain?: GlmDomain }) {
  const [rVal, setRVal] = useState(3);
  const [pVal, setPVal] = useState(0.45);

  const mu = (rVal * (1 - pVal)) / pVal;
  const varNb = mu + (mu * mu) / rVal;

  const ks = Array.from({ length: 18 }, (_, k) => k);
  const nbPmfs = ks.map((k) => {
    const logBinom = logGammaInt(k + rVal) - logGammaInt(k + 1) - logGammaInt(rVal);
    return Math.exp(logBinom + rVal * Math.log(pVal) + k * Math.log(1 - pVal));
  });
  const poisPmfs = ks.map((k) => Math.exp(-mu + k * Math.log(Math.max(mu, 1e-6)) - logGammaInt(k + 1)));
  const maxP = Math.max(...nbPmfs, ...poisPmfs, 0.15);

  return (
    <div className="lab-card">
      <h3>
        {domain === "areal"
          ? "Simulador interactivo 2.0.4 · Binomial Negativa areal (r, p) y sobredispersión frente a Poisson"
          : "Simulador interactivo 9 · Binomial Negativa (r, p) y sobredispersión frente a Poisson"}
      </h3>
      <p className="kpi-note">
        Compare las barras de Binomial Negativa con la curva punteada de Poisson que tiene exactamente la misma media μ = {mu.toFixed(2)}.
      </p>
      <div className="lab-controls">
        <label className="control-field">
          <span>Parámetro de forma r (θ): {rVal}</span>
          <input type="range" min={1} max={10} step={1} value={rVal} onChange={(e) => setRVal(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Probabilidad de éxito p: {pVal.toFixed(2)}</span>
          <input type="range" min={0.2} max={0.8} step={0.05} value={pVal} onChange={(e) => setPVal(Number(e.target.value))} />
        </label>
        <span className="badge-pill">Media = {mu.toFixed(2)} · Var(Poisson) = {mu.toFixed(2)} · Var(NB) = {varNb.toFixed(2)}</span>
      </div>
      <svg viewBox="0 0 540 225" style={{ width: "100%", maxInlineSize: "640px", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line x1={40} x2={514} y1={180 - f * 148} y2={180 - f * 148} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={35} y={183 - f * 148} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">
              {(f * maxP).toFixed(2)}
            </text>
          </g>
        ))}
        <line x1={40} x2={514} y1={180} y2={180} stroke="var(--ink)" strokeWidth={1} />
        {ks.map((k, i) => {
          const bx = 42 + i * 26;
          const bh = (nbPmfs[i] / maxP) * 148;
          return (
            <g key={k}>
              <rect x={bx} y={180 - bh} width={18} height={bh} fill="#0072b2" fillOpacity={0.78} rx={2} />
              <text x={bx + 9} y={195} textAnchor="middle" fontSize={9.5} fill="var(--muted)">{k}</text>
            </g>
          );
        })}
        <path
          d={ks.map((_k, i) => `${i === 0 ? "M" : "L"}${42 + i * 26 + 9},${180 - (poisPmfs[i] / maxP) * 148}`).join(" ")}
          fill="none"
          stroke="#d55e00"
          strokeWidth={2.4}
          strokeDasharray="4 3"
        />
        <text x={270} y={18} textAnchor="middle" fontSize={11} fontWeight={600} fill="var(--ink)">
          Comparación de dispersión con igual media μ = {mu.toFixed(2)}
        </text>
        <text x={270} y={213} textAnchor="middle" fontSize={9.5} fill="var(--muted)">Conteo k</text>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 8, width: 12 }} /><span>Binomial Negativa (colas anchas)</span></span>
        <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "2.2px dashed #d55e00" }} /><span>Poisson de igual media</span></span>
      </div>
    </div>
  );
}

/* ============================================================================
 * CAP 10 · Simulador Ceros Inflados (Ceros estructurales π vs. aleatorios)
 * ========================================================================== */
export function Cap10ZeroInflatedLab({ domain = "point" }: { domain?: GlmDomain }) {
  const [piStruct, setPiStruct] = useState(0.35);
  const [muCount, setMuCount] = useState(1.6);

  const pCountZero = Math.exp(-muCount);
  const pRandomZero = (1 - piStruct) * pCountZero;
  const pTotalZero = piStruct + pRandomZero;

  const ks = [0, 1, 2, 3, 4, 5, 6];
  const poisOnly = ks.map((k) => (Math.pow(muCount * (1 - piStruct), k) * Math.exp(-muCount * (1 - piStruct))) / fact(k));
  const zipAll = ks.map((k) =>
    k === 0 ? pTotalZero : (1 - piStruct) * ((Math.pow(muCount, k) * Math.exp(-muCount)) / fact(k))
  );
  const maxP = Math.max(...zipAll, ...poisOnly, 0.35);

  return (
    <div className="lab-card">
      <h3>
        {domain === "areal"
          ? "Simulador interactivo 2.0.5 · Mezcla areal de ceros estructurales (π) y conteo aleatorio (μ)"
          : "Simulador interactivo 10 · Mezcla de ceros estructurales (π) y conteo aleatorio (μ)"}
      </h3>
      <p className="kpi-note">
        Observe cómo se compone la barra del cero en dos partes: una proporción π que «siempre es cero» más los ceros aleatorios del proceso de conteo.
      </p>
      <div className="lab-controls">
        <label className="control-field">
          <span>Probabilidad de cero estructural π: {(piStruct * 100).toFixed(0)} %</span>
          <input type="range" min={0} max={0.75} step={0.05} value={piStruct} onChange={(e) => setPiStruct(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Media condicional de conteo μ: {muCount.toFixed(1)}</span>
          <input type="range" min={0.4} max={4.5} step={0.2} value={muCount} onChange={(e) => setMuCount(Number(e.target.value))} />
        </label>
        <span className="badge-pill">
          Ceros totales P(Y=0) = {(pTotalZero * 100).toFixed(1)} % ({(piStruct * 100).toFixed(0)} % estructurales + {(pRandomZero * 100).toFixed(1)} % aleatorios)
        </span>
      </div>
      <svg viewBox="0 0 540 225" style={{ width: "100%", maxInlineSize: "640px", height: "auto", background: "var(--surface-alt)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line x1={48} x2={514} y1={180 - f * 145} y2={180 - f * 145} stroke="var(--border)" strokeDasharray="3 3" />
            <text x={42} y={183 - f * 145} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">
              {(f * maxP).toFixed(2)}
            </text>
          </g>
        ))}
        <line x1={48} x2={514} y1={180} y2={180} stroke="var(--ink)" strokeWidth={1} />
        {ks.map((k, i) => {
          const bx = 56 + i * 66;
          if (k === 0) {
            const hStruct = (piStruct / maxP) * 145;
            const hRand = (pRandomZero / maxP) * 145;
            return (
              <g key={k}>
                <rect x={bx} y={180 - hRand} width={34} height={hRand} fill="#56b4e9" />
                <rect x={bx} y={180 - hRand - hStruct} width={34} height={hStruct} fill="#d55e00" />
                <text x={bx + 17} y={196} textAnchor="middle" fontSize={10} fontWeight={700} fill="var(--ink)">0</text>
              </g>
            );
          }
          const bh = (zipAll[i] / maxP) * 145;
          return (
            <g key={k}>
              <rect x={bx} y={180 - bh} width={34} height={bh} fill="#009e73" />
              <text x={bx + 17} y={196} textAnchor="middle" fontSize={10} fill="var(--muted)">{k}</text>
            </g>
          );
        })}
        <text x={270} y={18} textAnchor="middle" fontSize={11} fontWeight={600} fill="var(--ink)">
          Descomposición de la masa en k = 0 frente a conteos positivos
        </text>
        <text x={270} y={214} textAnchor="middle" fontSize={9.5} fill="var(--muted)">Conteo k</text>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item"><i style={{ background: "#d55e00", height: 8, width: 12 }} /><span>Ceros estructurales (π)</span></span>
        <span className="chart-legend-item"><i style={{ background: "#56b4e9", height: 8, width: 12 }} /><span>Ceros aleatorios (proceso conteo)</span></span>
        <span className="chart-legend-item"><i style={{ background: "#009e73", height: 8, width: 12 }} /><span>Conteos positivos (k ≥ 1)</span></span>
      </div>
    </div>
  );
}
