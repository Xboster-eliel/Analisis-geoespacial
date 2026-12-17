import { useMemo, useState } from "react";

type LabKernelId =
  | "identity"
  | "rbf"
  | "matern05"
  | "matern15"
  | "matern25"
  | "linear"
  | "periodic";

function evalLabKernel(
  x1: number,
  x2: number,
  kind: LabKernelId,
  ell: number,
  sf2: number,
  period = 2.0
): number {
  const d = Math.abs(x1 - x2);
  if (kind === "identity") return d < 1e-12 ? sf2 : 0.0;
  if (kind === "rbf") return sf2 * Math.exp(-0.5 * (d / ell) ** 2);
  if (kind === "matern05") return sf2 * Math.exp(-d / ell);
  if (kind === "matern15") {
    const u = Math.sqrt(3.0) * (d / ell);
    return sf2 * (1 + u) * Math.exp(-u);
  }
  if (kind === "matern25") {
    const u = Math.sqrt(5.0) * (d / ell);
    return sf2 * (1 + u + (u * u) / 3.0) * Math.exp(-u);
  }
  if (kind === "linear") return sf2 * (0.25 + (x1 * x2) / 16.0);
  // periodic
  const s = Math.sin((Math.PI * d) / period);
  return sf2 * Math.exp((-2.0 * s * s) / (ell * ell));
}

function choleskyDecomp(A: number[][]): number[][] {
  const n = A.length;
  const L = Array.from({ length: n }, () => Array(n).fill(0));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let sum = 0;
      for (let k = 0; k < j; k++) sum += L[i][k] * L[j][k];
      if (i === j) {
        L[i][j] = Math.sqrt(Math.max(A[i][i] - sum, 1e-9));
      } else {
        L[i][j] = (A[i][j] - sum) / Math.max(L[j][j], 1e-9);
      }
    }
  }
  return L;
}

function forwardSub(L: number[][], b: number[]): number[] {
  const n = b.length;
  const y = Array(n).fill(0);
  for (let i = 0; i < n; i++) {
    let s = b[i];
    for (let j = 0; j < i; j++) s -= L[i][j] * y[j];
    y[i] = s / L[i][i];
  }
  return y;
}

function backwardSub(L: number[][], y: number[]): number[] {
  const n = y.length;
  const x = Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let s = y[i];
    for (let j = i + 1; j < n; j++) s -= L[j][i] * x[j];
    x[i] = s / L[i][i];
  }
  return x;
}

function solveLinearSys(A: number[][], b: number[]): number[] {
  const n = b.length;
  const M = A.map((r, i) => [...r, b[i]]);
  for (let col = 0; col < n; col++) {
    let piv = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(M[r][col]) > Math.abs(M[piv][col])) piv = r;
    }
    [M[col], M[piv]] = [M[piv], M[col]];
    const d = Math.abs(M[col][col]) < 1e-10 ? 1e-10 : M[col][col];
    for (let j = col; j <= n; j++) M[col][j] /= d;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const f = M[r][col];
      for (let j = col; j <= n; j++) M[r][j] -= f * M[col][j];
    }
  }
  return M.map((r) => r[n]);
}

function lcgNoise(seed: number, count: number): number[] {
  let s = (seed * 1664525 + 1013904223) >>> 0;
  const nextU = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return (s + 0.5) / 4294967296;
  };
  const out: number[] = [];
  for (let i = 0; i < count; i += 2) {
    const u1 = Math.max(1e-9, nextU());
    const u2 = nextU();
    const r = Math.sqrt(-2.0 * Math.log(u1));
    out.push(r * Math.cos(2 * Math.PI * u2));
    if (i + 1 < count) out.push(r * Math.sin(2 * Math.PI * u2));
  }
  return out;
}

export function Cap22DimensionCholeskyLab() {
  const [dim, setDim] = useState<number>(20);
  const [kernel, setKernel] = useState<LabKernelId>("rbf");
  const [ell, setEll] = useState<number>(1.2);
  const [sf2, setSf2] = useState<number>(1.0);
  const [sn2, setSn2] = useState<number>(0.02);
  const [seed, setSeed] = useState<number>(1);

  const sim = useMemo(() => {
    const xs = Array.from({ length: dim }, (_, i) => -4 + (i / Math.max(dim - 1, 1)) * 8);
    const K = xs.map((xi, i) =>
      xs.map((xj, j) => evalLabKernel(xi, xj, kernel, ell, sf2) + (i === j ? sn2 + 1e-5 : 0))
    );
    const L = choleskyDecomp(K);
    const nCurves = 6;
    const uFlat = lcgNoise(seed * 97 + dim * 13, dim * nCurves);
    const curves = Array.from({ length: nCurves }, (_, c) => {
      const u = uFlat.slice(c * dim, (c + 1) * dim);
      return L.map((row) => row.reduce((acc, lij, j) => acc + lij * u[j], 0));
    });
    const maxK = Math.max(...K.flat(), 1e-3);
    const maxL = Math.max(...L.flat(), 1e-3);
    return { xs, K, L, curves, maxK, maxL };
  }, [dim, kernel, ell, sf2, sn2, seed]);

  const colors = ["#0284c7", "#059669", "#d97706", "#7c3aed", "#dc2626", "#0f766e"];
  const yLim = Math.max(2.8, Math.sqrt(sf2 + sn2) * 2.7);

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Laboratorio 22A · De 2D a ∞-D: Kernel K, factor Cholesky L y muestreo f = L u</h3>
        <span className="badge-pill">Replicando #/24/05–18 · {dim} dimensiones evaluadas</span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.75rem" }}>
        <label className="control-field">
          <span>Dimensión espacial (nodos d)</span>
          <select value={dim} onChange={(e) => setDim(Number(e.target.value))}>
            <option value={2}>d = 2 (Gaussiana bivariada #/24/08)</option>
            <option value={5}>d = 5 nodos (#/24/11)</option>
            <option value={10}>d = 10 nodos</option>
            <option value={20}>d = 20 nodos (#/24/13)</option>
            <option value={40}>d = 40 nodos (aprox. continua)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Función de covarianza (Kernel)</span>
          <select value={kernel} onChange={(e) => setKernel(e.target.value as LabKernelId)}>
            <option value="identity">Identidad (sin correlación espacial)</option>
            <option value="rbf">RBF / Gaussiano (C∞ muy suave)</option>
            <option value="matern05">Matérn ν = 0.5 / Exponencial (rugoso)</option>
            <option value="matern15">Matérn ν = 1.5 (1× diferenciable)</option>
            <option value="matern25">Matérn ν = 2.5 (2× diferenciable)</option>
            <option value="linear">Lineal (producto punto no estacionario)</option>
            <option value="periodic">Periódico (ciclos repetitivos)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Length-scale ℓ: <strong>{ell.toFixed(2)}</strong></span>
          <input type="range" min={0.2} max={3.5} step={0.1} value={ell} onChange={(e) => setEll(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Varianza señal σ_f²: <strong>{sf2.toFixed(2)}</strong></span>
          <input type="range" min={0.2} max={3.0} step={0.2} value={sf2} onChange={(e) => setSf2(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Jitter / ruido σ_n²: <strong>{sn2.toFixed(2)}</strong></span>
          <input type="range" min={0.0} max={0.5} step={0.02} value={sn2} onChange={(e) => setSn2(Number(e.target.value))} />
        </label>
        <label className="control-field" style={{ justifyContent: "flex-end" }}>
          <span>Ruido blanco u ~ N(0, I)</span>
          <button type="button" className="btn btn-active" onClick={() => setSeed((s) => s + 1)}>
            Remuestrear f = L u (#{seed})
          </button>
        </label>
      </div>

      <div className="panel-grid-2">
        <svg viewBox="0 0 380 210" className="chart-svg" role="img" aria-label="Matrices K y L de Cholesky">
          <text x={88} y={16} textAnchor="middle" fontSize="10.5" fontWeight="700" fill="var(--ink)">
            Matriz Kernel K (n×n)
          </text>
          <text x={282} y={16} textAnchor="middle" fontSize="10.5" fontWeight="700" fill="var(--ink)">
            Cholesky L (L Lᵀ = K)
          </text>
          {sim.K.map((row, i) =>
            row.map((val, j) => {
              const cell = 148 / dim;
              const fracK = Math.max(0, Math.min(1, val / sim.maxK));
              const valL = sim.L[i][j];
              const fracL = i >= j ? Math.max(0, Math.min(1, Math.abs(valL) / sim.maxL)) : 0;
              return (
                <g key={`${i}-${j}`}>
                  <rect
                    x={14 + j * cell}
                    y={24 + i * cell}
                    width={cell + 0.4}
                    height={cell + 0.4}
                    fill={`rgba(2, 132, 199, ${0.06 + 0.9 * fracK})`}
                  />
                  <rect
                    x={208 + j * cell}
                    y={24 + i * cell}
                    width={cell + 0.4}
                    height={cell + 0.4}
                    fill={i < j ? "rgba(148,163,184,0.08)" : `rgba(5, 150, 105, ${0.08 + 0.9 * fracL})`}
                  />
                </g>
              );
            })
          )}
          <text x={88} y={192} textAnchor="middle" fontSize="9.5" fill="var(--muted)">
            Covarianza entre observaciones K(xᵢ, xⱼ)
          </text>
          <text x={282} y={192} textAnchor="middle" fontSize="9.5" fill="var(--muted)">
            Triangular inferior L (0 arriba de diag.)
          </text>
        </svg>

        <svg viewBox="0 0 420 210" className="chart-svg" role="img" aria-label="Realizaciones a priori GP">
          <line x1={42} y1={18} x2={42} y2={176} stroke="var(--ink)" />
          <line x1={42} y1={97} x2={402} y2={97} stroke="var(--border-strong)" strokeDasharray="4 3" />
          <line x1={42} y1={176} x2={402} y2={176} stroke="var(--ink)" />
          {sim.curves.map((ys, cIdx) => {
            const pts = sim.xs
              .map((xv, i) => {
                const px = 42 + ((xv + 4) / 8) * 360;
                const py = 97 - Math.max(-1, Math.min(1, ys[i] / yLim)) * 75;
                return `${px.toFixed(1)},${py.toFixed(1)}`;
              })
              .join(" ");
            return (
              <g key={cIdx}>
                <polyline fill="none" stroke={colors[cIdx]} strokeWidth={1.75} points={pts} />
                {dim <= 10
                  ? sim.xs.map((xv, i) => (
                      <circle
                        key={`${cIdx}-${i}`}
                        cx={42 + ((xv + 4) / 8) * 360}
                        cy={97 - Math.max(-1, Math.min(1, ys[i] / yLim)) * 75}
                        r={2.8}
                        fill={colors[cIdx]}
                      />
                    ))
                  : null}
              </g>
            );
          })}
          <text x={222} y={196} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
            Coordenada x ∈ [−4, +4] · Muestras a priori GP(0, K)
          </text>
          <text x={36} y={24} textAnchor="end" fontSize="9.2" fill="var(--muted)">+{yLim.toFixed(1)}</text>
          <text x={36} y={100} textAnchor="end" fontSize="9.2" fill="var(--muted)">0</text>
          <text x={36} y={175} textAnchor="end" fontSize="9.2" fill="var(--muted)">−{yLim.toFixed(1)}</text>
        </svg>
      </div>
    </div>
  );
}

export function Cap22PriorPosteriorNoiseLab() {
  const [kernel, setKernel] = useState<"rbf" | "matern15" | "matern05">("matern15");
  const [ell, setEll] = useState<number>(1.3);
  const [sn2, setSn2] = useState<number>(0.12);
  const [activeMask, setActiveMask] = useState<boolean[]>([true, true, false, true, true, false, true]);

  const obsAll = useMemo(
    () => [
      { id: "x₁", x: -3.6, y: 0.45 },
      { id: "x₂", x: -2.1, y: 1.55 },
      { id: "x₃", x: -0.9, y: -0.35 },
      { id: "x₄", x: 0.4, y: -1.15 },
      { id: "x₅", x: 1.7, y: 0.65 },
      { id: "x₆", x: 2.8, y: 1.35 },
      { id: "x₇", x: 3.9, y: 0.10 },
    ],
    []
  );

  const calc = useMemo(() => {
    const train = obsAll.filter((_, i) => activeMask[i]);
    const xsPred = Array.from({ length: 85 }, (_, i) => -5 + (i / 84) * 10);
    const sf2 = 1.25;
    if (!train.length) {
      return {
        train,
        xsPred,
        mean: xsPred.map(() => 0),
        std: xsPred.map(() => Math.sqrt(sf2 + sn2)),
        lml: 0,
        dataFit: 0,
        compPen: 0,
        constTerm: 0,
      };
    }
    const n = train.length;
    const K = train.map((a, i) =>
      train.map((b, j) => evalLabKernel(a.x, b.x, kernel, ell, sf2) + (i === j ? Math.max(sn2, 1e-6) : 0))
    );
    const L = choleskyDecomp(K);
    const yVec = train.map((t) => t.y);
    const zTmp = forwardSub(L, yVec);
    const alpha = backwardSub(L, zTmp);

    const dataFit = -0.5 * yVec.reduce((s, yi, i) => s + yi * alpha[i], 0);
    const compPen = -L.reduce((s, row, i) => s + Math.log(Math.max(row[i], 1e-12)), 0);
    const constTerm = -0.5 * n * Math.log(2 * Math.PI);
    const lml = dataFit + compPen + constTerm;

    const mean: number[] = [];
    const std: number[] = [];
    for (const xp of xsPred) {
      const kStar = train.map((t) => evalLabKernel(t.x, xp, kernel, ell, sf2));
      const mu = kStar.reduce((s, ks, i) => s + ks * alpha[i], 0);
      const v = forwardSub(L, kStar);
      const varF = Math.max(0, sf2 - v.reduce((s, vi) => s + vi * vi, 0));
      mean.push(mu);
      std.push(Math.sqrt(varF + sn2));
    }
    return { train, xsPred, mean, std, lml, dataFit, compPen, constTerm };
  }, [obsAll, activeMask, kernel, ell, sn2]);

  const W = 580;
  const H = 225;
  const pad = { l: 46, r: 18, t: 18, b: 36 };
  const plotW = W - pad.l - pad.r;
  const plotH = H - pad.t - pad.b;
  const sx = (x: number) => pad.l + ((x + 5) / 10) * plotW;
  const sy = (y: number) => pad.t + plotH / 2 - Math.max(-1, Math.min(1, y / 3.4)) * (plotH / 2);

  const upperPts = calc.xsPred.map((x, i) => `${sx(x).toFixed(1)},${sy(calc.mean[i] + 1.96 * calc.std[i]).toFixed(1)}`);
  const lowerPts = [...calc.xsPred]
    .reverse()
    .map((x, ri) => {
      const i = calc.xsPred.length - 1 - ri;
      return `${sx(x).toFixed(1)},${sy(calc.mean[i] - 1.96 * calc.std[i]).toFixed(1)}`;
    });
  const meanPts = calc.xsPred.map((x, i) => `${sx(x).toFixed(1)},${sy(calc.mean[i]).toFixed(1)}`).join(" ");

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Laboratorio 22B · Condicionamiento Prior → Posterior, efecto del ruido σ_n² y Navaja de Occam (LML)</h3>
        <span className="badge-pill">
          LML = {calc.lml.toFixed(2)} (Ajuste {calc.dataFit.toFixed(2)} | Complej. {calc.compPen.toFixed(2)})
        </span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.65rem" }}>
        <label className="control-field">
          <span>Kernel del GP</span>
          <select value={kernel} onChange={(e) => setKernel(e.target.value as "rbf" | "matern15" | "matern05")}>
            <option value="matern15">Matérn ν = 1.5</option>
            <option value="rbf">RBF (Gaussiano)</option>
            <option value="matern05">Matérn ν = 0.5 (Exponencial)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Length-scale ℓ: <strong>{ell.toFixed(2)}</strong></span>
          <input type="range" min={0.3} max={3.5} step={0.1} value={ell} onChange={(e) => setEll(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Varianza ruido σ_n²: <strong>{sn2.toFixed(3)}</strong></span>
          <input type="range" min={0.001} max={1.2} step={0.02} value={sn2} onChange={(e) => setSn2(Number(e.target.value))} />
        </label>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", marginBlockEnd: "0.6rem" }}>
        <span className="badge-pill">Activar/apagar observaciones:</span>
        {obsAll.map((pt, idx) => (
          <button
            key={pt.id}
            type="button"
            className={`btn ${activeMask[idx] ? "btn-active" : ""}`}
            onClick={() =>
              setActiveMask((prev) => prev.map((v, j) => (j === idx ? !v : v)))
            }
          >
            {pt.id} ({pt.x.toFixed(1)}, {pt.y.toFixed(2)})
          </button>
        ))}
      </div>

      <svg viewBox={`0 0 ${W} ${H}`} className="chart-svg" style={{ maxHeight: 235 }} role="img" aria-label="Prior a Posterior GP interactivo">
        <line x1={pad.l} y1={pad.t} x2={pad.l} y2={pad.t + plotH} stroke="var(--ink)" />
        <line x1={pad.l} y1={sy(0)} x2={W - pad.r} y2={sy(0)} stroke="#94a3b8" strokeDasharray="5 3" />
        <line x1={pad.l} y1={pad.t + plotH} x2={W - pad.r} y2={pad.t + plotH} stroke="var(--ink)" />
        <polygon points={[...upperPts, ...lowerPts].join(" ")} fill="rgba(2, 132, 199, 0.22)" />
        <polyline fill="none" stroke="#0284c7" strokeWidth={2.4} points={meanPts} />
        {calc.train.map((pt) => (
          <circle key={pt.id} cx={sx(pt.x)} cy={sy(pt.y)} r={4.8} fill="#dc2626" stroke="white" strokeWidth={1.2} />
        ))}
        <text x={pad.l + plotW / 2} y={H - 6} textAnchor="middle" fontSize="10" fontWeight="600" fill="var(--ink)">
          Espacio 1D x ∈ [−5, +5] · Regresión a media a priori m = 0 al extrapolar lejos de datos
        </text>
        <text x={pad.l - 6} y={sy(2.5)} textAnchor="end" fontSize="9.2" fill="var(--muted)">+2.5</text>
        <text x={pad.l - 6} y={sy(0) + 3} textAnchor="end" fontSize="9.2" fill="var(--muted)">0</text>
        <text x={pad.l - 6} y={sy(-2.5)} textAnchor="end" fontSize="9.2" fill="var(--muted)">−2.5</text>
      </svg>
    </div>
  );
}

export function Cap23EquivalenceLab() {
  const [pair, setPair] = useState<"ok_rbf" | "sk_rbf" | "ok_matern05">("ok_rbf");
  const [rangeKm, setRangeKm] = useState<number>(120);
  const [c0, setC0] = useState<number>(4.0);
  const [c1, setC1] = useState<number>(20.0);

  const comp = useMemo(() => {
    const pts = [
      { id: "s₁", x: 18, y: 40, z: 38.2 },
      { id: "s₂", x: 42, y: 80, z: 31.4 },
      { id: "s₃", x: 75, y: 55, z: 22.8 },
      { id: "s₄", x: 90, y: 20, z: 19.6 },
    ];
    const target = { x: 52, y: 52 };
    const n = pts.length;
    const isExp = pair === "ok_matern05";
    const ell = isExp ? rangeKm / 3.0 : rangeKm / Math.SQRT2;
    const covFn = (d: number) =>
      c1 * (isExp ? Math.exp(-d / ell) : Math.exp(-0.5 * (d / ell) ** 2));
    const gammaFn = (i: number, j: number, d: number) => (i === j ? 0 : c0 + c1 - covFn(d));

    const K_y = pts.map((a, i) =>
      pts.map((b, j) => covFn(Math.hypot(a.x - b.x, a.y - b.y)) + (i === j ? c0 : 0))
    );
    const k0 = pts.map((a) => covFn(Math.hypot(a.x - target.x, a.y - target.y)));
    const zs = pts.map((p) => p.z);

    let muGp = 0;
    let stdGp = 0;
    let zKrig = 0;
    let stdKrig = 0;

    if (pair === "sk_rbf") {
      const m = zs.reduce((a, b) => a + b, 0) / n;
      const wGp = solveLinearSys(K_y, k0);
      muGp = m + wGp.reduce((s, wi, i) => s + wi * (zs[i] - m), 0);
      stdGp = Math.sqrt(Math.max(0, c0 + c1 - wGp.reduce((s, wi, i) => s + wi * k0[i], 0)));

      // SK using exact C_y(0)=c0+c1
      const zHat = m + wGp.reduce((s, wi, i) => s + wi * (zs[i] - m), 0);
      zKrig = zHat;
      stdKrig = stdGp;
    } else {
      // Unknown constant mean: GP augmented [K_y, 1; 1^T, 0] vs OK [Gamma, 1; 1^T, 0]
      const A_gp = Array.from({ length: n + 1 }, () => Array(n + 1).fill(0));
      const A_ok = Array.from({ length: n + 1 }, () => Array(n + 1).fill(0));
      const g0 = k0.map((kv) => c0 + c1 - kv);
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) {
          const d = Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y);
          A_gp[i][j] = K_y[i][j];
          A_ok[i][j] = gammaFn(i, j, d);
        }
        A_gp[i][n] = 1;
        A_gp[n][i] = 1;
        A_ok[i][n] = 1;
        A_ok[n][i] = 1;
      }
      const solGp = solveLinearSys(A_gp, [...k0, 1]);
      const solOk = solveLinearSys(A_ok, [...g0, 1]);
      const wGp = solGp.slice(0, n);
      const nuGp = solGp[n];
      const wOk = solOk.slice(0, n);
      const muLag = solOk[n];
      muGp = wGp.reduce((s, wi, i) => s + wi * zs[i], 0);
      stdGp = Math.sqrt(Math.max(0, c0 + c1 - wGp.reduce((s, wi, i) => s + wi * k0[i], 0) - nuGp));
      zKrig = wOk.reduce((s, wi, i) => s + wi * zs[i], 0);
      stdKrig = Math.sqrt(Math.max(0, wOk.reduce((s, wi, i) => s + wi * g0[i], 0) + muLag));
    }
    return {
      ell,
      muGp,
      stdGp,
      zKrig,
      stdKrig,
      diffPred: Math.abs(muGp - zKrig),
      diffStd: Math.abs(stdGp - stdKrig),
    };
  }, [pair, rangeKm, c0, c1]);

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Laboratorio 23 · Demostrador algebraico de equivalencia GP ↔ Kriging en tiempo real</h3>
        <span className="badge-pill">|μ_GP − Ẑ_Krig| = {comp.diffPred.toExponential(2)} mm/h</span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.75rem" }}>
        <label className="control-field">
          <span>Par equivalente (Tabla 2–3 de 15_GP)</span>
          <select value={pair} onChange={(e) => setPair(e.target.value as "ok_rbf" | "sk_rbf" | "ok_matern05")}>
            <option value="ok_rbf">GP RBF (media desc.) ↔ Kriging Ordinario Gaussiano</option>
            <option value="sk_rbf">GP RBF (media fija) ↔ Kriging Simple Gaussiano</option>
            <option value="ok_matern05">GP Matérn ν=0.5 ↔ Kriging Ordinario Exponencial</option>
          </select>
        </label>
        <label className="control-field">
          <span>Rango a: <strong>{rangeKm} km</strong> (ℓ = {comp.ell.toFixed(1)} km)</span>
          <input type="range" min={30} max={240} step={10} value={rangeKm} onChange={(e) => setRangeKm(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Pepita C₀ = σ_n²: <strong>{c0.toFixed(1)}</strong></span>
          <input type="range" min={0} max={20} step={1} value={c0} onChange={(e) => setC0(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Meseta parcial C₁ = σ_f²: <strong>{c1.toFixed(1)}</strong></span>
          <input type="range" min={5} max={50} step={1} value={c1} onChange={(e) => setC1(Number(e.target.value))} />
        </label>
      </div>
      <div className="two-col-grid">
        <div className="surface-card" style={{ margin: 0, background: "var(--bg-subtle)" }}>
          <strong>Proceso Gaussiano (Kernel + covarianza)</strong>
          <p className="tnum" style={{ margin: "0.35rem 0 0" }}>
            μ*(s₀) = <strong>{comp.muGp.toFixed(6)}</strong> mm/h · σ*(s₀) = <strong>{comp.stdGp.toFixed(6)}</strong> mm/h
          </p>
        </div>
        <div className="surface-card" style={{ margin: 0, background: "var(--bg-subtle)" }}>
          <strong>Kriging Geoestadístico (Variograma + Lagrange)</strong>
          <p className="tnum" style={{ margin: "0.35rem 0 0" }}>
            Ẑ(s₀) = <strong>{comp.zKrig.toFixed(6)}</strong> mm/h · σ_K(s₀) = <strong>{comp.stdKrig.toFixed(6)}</strong> mm/h
          </p>
        </div>
      </div>
    </div>
  );
}
