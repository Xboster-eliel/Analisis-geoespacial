import { useMemo, useState } from "react";

function evalTheo(h: number, model: string, c0: number, c1: number, a: number): number {
  if (h <= 0) return 0;
  const asafe = Math.max(a, 1e-6);
  if (model === "spherical") {
    const u = Math.min(h / asafe, 1);
    return c0 + c1 * (1.5 * u - 0.5 * u ** 3);
  }
  if (model === "exponential") {
    return c0 + c1 * (1 - Math.exp((-3 * h) / asafe));
  }
  if (model === "gaussian") {
    return c0 + c1 * (1 - Math.exp(-3 * (h / asafe) ** 2));
  }
  if (model === "cubic") {
    const u = Math.min(h / asafe, 1);
    return c0 + c1 * (7 * u ** 2 - 8.75 * u ** 3 + 3.5 * u ** 5 - 0.75 * u ** 7);
  }
  const kh = (4.74386 * h) / asafe;
  return c0 + c1 * (1 - (1 + kh) * Math.exp(-kh));
}

function solveLinear(A_in: number[][], b_in: number[]): number[] {
  const n = b_in.length;
  const A = A_in.map((r) => [...r]);
  const b = [...b_in];
  for (let i = 0; i < n; i++) {
    let piv = i;
    for (let r = i + 1; r < n; r++) {
      if (Math.abs(A[r][i]) > Math.abs(A[piv][i])) piv = r;
    }
    [A[i], A[piv]] = [A[piv], A[i]];
    [b[i], b[piv]] = [b[piv], b[i]];
    const diag = Math.abs(A[i][i]) < 1e-12 ? 1e-12 : A[i][i];
    for (let r = i + 1; r < n; r++) {
      const f = A[r][i] / diag;
      for (let c = i; c < n; c++) A[r][c] -= f * A[i][c];
      b[r] -= f * b[i];
    }
  }
  const x = Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let sum = b[i];
    for (let c = i + 1; c < n; c++) sum -= A[i][c] * x[c];
    x[i] = sum / (Math.abs(A[i][i]) < 1e-12 ? 1e-12 : A[i][i]);
  }
  return x;
}

export function Cap19DeterministicLab() {
  const [power, setPower] = useState(2.0);
  const [kNbrs, setKNbrs] = useState(4);
  const [queryX, setQueryX] = useState(50);
  const [queryY, setQueryY] = useState(50);

  const anchors = useMemo(
    () => [
      { id: "P_Chocó", x: 18, y: 42, z: 48.2 },
      { id: "P_Urabá", x: 34, y: 82, z: 36.5 },
      { id: "P_Magd", x: 64, y: 74, z: 26.8 },
      { id: "P_Andes", x: 56, y: 38, z: 16.4 },
      { id: "P_Catat", x: 82, y: 66, z: 29.1 },
    ],
    []
  );

  const calc = useMemo(() => {
    const withD = anchors
      .map((a) => ({
        ...a,
        d: Math.hypot(a.x - queryX, a.y - queryY),
      }))
      .sort((u, v) => u.d - v.d);
    const nnVal = withD[0].z;
    const active = withD.slice(0, kNbrs);
    const exactIdx = active.findIndex((a) => a.d < 1e-6);
    let normW: number[];
    if (exactIdx >= 0) {
      normW = active.map((_, i) => (i === exactIdx ? 1 : 0));
    } else {
      const rawW = active.map((a) => 1 / a.d ** power);
      const sumW = rawW.reduce((s, w) => s + w, 0);
      normW = rawW.map((w) => w / sumW);
    }
    const idwVal = active.reduce((s, a, i) => s + a.z * normW[i], 0);
    return { withD, active, normW, nnVal, idwVal };
  }, [anchors, queryX, queryY, power, kNbrs]);

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Laboratorio interactivo: Vecino más cercano vs. IDW paramétrico</h3>
        <span className="badge-pill">Estación de prueba s₀ = ({queryX}, {queryY}) km</span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.75rem" }}>
        <label className="control-field">
          <span>Potencia p: <strong>{power.toFixed(1)}</strong></span>
          <input type="range" min={0.5} max={5.0} step={0.5} value={power} onChange={(e) => setPower(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Vecinos k: <strong>{kNbrs}</strong></span>
          <input type="range" min={1} max={5} step={1} value={kNbrs} onChange={(e) => setKNbrs(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Posición X₀: <strong>{queryX} km</strong></span>
          <input type="range" min={10} max={90} step={2} value={queryX} onChange={(e) => setQueryX(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Posición Y₀: <strong>{queryY} km</strong></span>
          <input type="range" min={15} max={90} step={2} value={queryY} onChange={(e) => setQueryY(Number(e.target.value))} />
        </label>
      </div>
      <div className="two-col-grid">
        <svg viewBox="0 0 280 220" className="chart-svg" style={{ maxHeight: 220 }} role="img" aria-label="Geometría de vecindad IDW">
          <rect x={10} y={10} width={260} height={200} fill="var(--bg-subtle)" stroke="var(--border)" rx={4} />
          {calc.active.map((a, i) => (
            <line
              key={a.id}
              x1={10 + (queryX / 100) * 260}
              y1={210 - (queryY / 100) * 200}
              x2={10 + (a.x / 100) * 260}
              y2={210 - (a.y / 100) * 200}
              stroke="#0284c7"
              strokeWidth={Math.max(0.8, calc.normW[i] * 7)}
              strokeOpacity={0.65}
            />
          ))}
          {anchors.map((a) => (
            <g key={a.id}>
              <circle cx={10 + (a.x / 100) * 260} cy={210 - (a.y / 100) * 200} r={5.5} fill="#0f172a" stroke="#fff" />
              <text x={10 + (a.x / 100) * 260 + 7} y={210 - (a.y / 100) * 200 + 3} fontSize="9.5" fill="var(--ink)">
                {a.id} ({a.z})
              </text>
            </g>
          ))}
          <circle cx={10 + (queryX / 100) * 260} cy={210 - (queryY / 100) * 200} r={6} fill="#dc2626" stroke="#fff" strokeWidth={1.5} />
          <text x={10 + (queryX / 100) * 260 + 8} y={210 - (queryY / 100) * 200 - 4} fontSize="9.5" fontWeight="700" fill="#dc2626">
            s₀ ({calc.idwVal.toFixed(1)} mm/h)
          </text>
        </svg>
        <div>
          <p className="tnum" style={{ marginBlockStart: 0 }}>
            <strong>NN / Thiessen:</strong> {calc.nnVal.toFixed(2)} mm/h ({calc.withD[0].id}) ·{" "}
            <strong>IDW(p={power.toFixed(1)}, k={kNbrs}):</strong> {calc.idwVal.toFixed(2)} mm/h
          </p>
          <p style={{ fontSize: "0.86rem", color: "var(--muted)" }}>
            Al aumentar p, el peso 1/dᵖ concentra la influencia en el vecino más cercano hasta colapsar en la teselación de Voronoi–Thiessen. Con p pequeño, la superficie promedia suavemente toda la vecindad pero puede borrar picos extremos reales.
          </p>
          <table className="data-table tnum">
            <thead>
              <tr><th>Vecino</th><th>Z_i (mm/h)</th><th>Distancia d</th><th>Peso normalizado λ_i</th></tr>
            </thead>
            <tbody>
              {calc.active.map((a, i) => (
                <tr key={a.id}>
                  <td>{a.id}</td><td>{a.z.toFixed(1)}</td><td>{a.d.toFixed(1)} km</td><td>{(calc.normW[i] * 100).toFixed(1)} %</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function Cap20VariogramLab() {
  const [model, setModel] = useState("spherical");
  const [nugget, setNugget] = useState(18);
  const [psill, setPsill] = useState(95);
  const [rangeKm, setRangeKm] = useState(130);

  const hs = useMemo(() => Array.from({ length: 41 }, (_, i) => i * 6), []);
  const maxY = Math.max(nugget + psill, 40) * 1.1;

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Laboratorio paramétrico de variograma: pepita C₀, meseta C₀+C₁ y rango a</h3>
        <span className="badge-pill">Efecto pepita relativo: {((nugget / Math.max(nugget + psill, 1e-6)) * 100).toFixed(1)} %</span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.75rem" }}>
        <label className="control-field">
          <span>Modelo teórico</span>
          <select value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="spherical">Esférico</option>
            <option value="exponential">Exponencial</option>
            <option value="gaussian">Gaussiano</option>
            <option value="cubic">Cúbico</option>
            <option value="matern">Matérn (ν=1.5)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Pepita C₀: <strong>{nugget}</strong></span>
          <input type="range" min={0} max={80} step={2} value={nugget} onChange={(e) => setNugget(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Meseta parcial C₁: <strong>{psill}</strong></span>
          <input type="range" min={20} max={180} step={5} value={psill} onChange={(e) => setPsill(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Rango efectivo a: <strong>{rangeKm} km</strong></span>
          <input type="range" min={30} max={240} step={5} value={rangeKm} onChange={(e) => setRangeKm(Number(e.target.value))} />
        </label>
      </div>
      <svg viewBox="0 0 580 220" className="chart-svg" style={{ maxHeight: 225 }} role="img" aria-label="Curva paramétrica del variograma">
        <line x1={52} y1={18} x2={52} y2={184} stroke="var(--ink)" />
        <line x1={52} y1={184} x2={560} y2={184} stroke="var(--ink)" />
        <line
          x1={52}
          y1={184 - ((nugget + psill) / maxY) * 160}
          x2={560}
          y2={184 - ((nugget + psill) / maxY) * 160}
          stroke="#64748b"
          strokeDasharray="5 3"
        />
        <line
          x1={52 + (rangeKm / 240) * 508}
          y1={18}
          x2={52 + (rangeKm / 240) * 508}
          y2={184}
          stroke="#059669"
          strokeDasharray="4 3"
        />
        <polyline
          fill="none"
          stroke="#0284c7"
          strokeWidth={2.6}
          points={hs
            .map((h) => {
              const x = 52 + (h / 240) * 508;
              const val = h === 0 ? nugget : evalTheo(h, model, nugget, psill, rangeKm);
              const y = 184 - (val / maxY) * 160;
              return `${x.toFixed(1)},${y.toFixed(1)}`;
            })
            .join(" ")}
        />
        <circle cx={52} cy={184} r={3.6} fill="white" stroke="#0284c7" strokeWidth={1.6} />
        <circle cx={52} cy={184 - (nugget / maxY) * 160} r={4.5} fill="#dc2626" />
        <text x={58} y={184 - (nugget / maxY) * 160 - 6} fontSize="10" fontWeight="700" fill="#dc2626">
          C₀ = {nugget}
        </text>
        <text
          x={rangeKm >= 195 ? 52 + (rangeKm / 240) * 508 - 6 : 52 + (rangeKm / 240) * 508 + 5}
          y={32}
          textAnchor={rangeKm >= 195 ? "end" : "start"}
          fontSize="10"
          fontWeight="700"
          fill="#059669"
        >
          Rango a = {rangeKm} km
        </text>
        <text x={556} y={184 - ((nugget + psill) / maxY) * 160 - 5} textAnchor="end" fontSize="10" fill="var(--muted)">
          Meseta C₀+C₁ = {nugget + psill}
        </text>
        <text x={306} y={208} textAnchor="middle" fontSize="10.5" fontWeight="600" fill="var(--ink)">
          Distancia h (km)
        </text>
      </svg>
    </div>
  );
}

export function Cap21KrigingSystemLab() {
  const [kMode, setKMode] = useState<"sk" | "ok" | "uk">("ok");
  const [nugget, setNugget] = useState(12);
  const [rangeKm, setRangeKm] = useState(140);

  // Ejemplo sintético pedagógico de 4 nodos inspirado en los 8 pasos de 14_Kriging.html
  const solved = useMemo(() => {
    const pts = [
      { id: "s₁ (nodo A)", x: 15, y: 50, coastDist: 18, z: 42.0 },
      { id: "s₂ (nodo B)", x: 35, y: 85, coastDist: 12, z: 38.0 },
      { id: "s₃ (nodo C)", x: 75, y: 78, coastDist: 95, z: 24.0 },
      { id: "s₄ (nodo D)", x: 65, y: 35, coastDist: 155, z: 18.0 },
    ];
    const target = { x: 42, y: 60, coastDist: 52 };
    const psill = 100.0;
    const totalSill = nugget + psill;
    const n = pts.length;
    const gMat = pts.map((pi, i) =>
      pts.map((pj, j) => (i === j ? 0 : evalTheo(Math.hypot(pi.x - pj.x, pi.y - pj.y), "spherical", nugget, psill, rangeKm)))
    );
    const g0 = pts.map((p) => evalTheo(Math.hypot(p.x - target.x, p.y - target.y), "spherical", nugget, psill, rangeKm));

    if (kMode === "sk") {
      const meanZ = pts.reduce((s, p) => s + p.z, 0) / n;
      const C = pts.map((_, i) => pts.map((__, j) => (i === j ? totalSill : totalSill - gMat[i][j])));
      const c0 = g0.map((g) => totalSill - g);
      const w = solveLinear(C, c0);
      const zHat = meanZ + w.reduce((s, wi, i) => s + wi * (pts[i].z - meanZ), 0);
      const sigma2 = Math.max(0, totalSill - w.reduce((s, wi, i) => s + wi * c0[i], 0));
      return { pts, weights: w, multipliers: [meanZ], zHat, sigma2, formulaNote: `SK: μ fijo = ${meanZ.toFixed(2)}, pesos suman ${(w.reduce((a, b) => a + b, 0)).toFixed(3)}` };
    }

    if (kMode === "ok") {
      const A = Array.from({ length: n + 1 }, () => Array(n + 1).fill(0));
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) A[i][j] = gMat[i][j];
        A[i][n] = 1;
        A[n][i] = 1;
      }
      const sol = solveLinear(A, [...g0, 1]);
      const w = sol.slice(0, n);
      const mu = sol[n];
      const zHat = w.reduce((s, wi, i) => s + wi * pts[i].z, 0);
      const sigma2 = Math.max(0, w.reduce((s, wi, i) => s + wi * g0[i], 0) + mu);
      return { pts, weights: w, multipliers: [mu], zHat, sigma2, formulaNote: `OK: ∑λᵢ = ${w.reduce((a, b) => a + b, 0).toFixed(4)} = 1.0000, μ = ${mu.toFixed(3)}` };
    }

    // UK with external drift [1, coastDist_scaled]
    const F = pts.map((p) => [1, p.coastDist / 100]);
    const f0 = [1, target.coastDist / 100];
    const pF = 2;
    const A = Array.from({ length: n + pF }, () => Array(n + pF).fill(0));
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) A[i][j] = gMat[i][j];
      for (let c = 0; c < pF; c++) {
        A[i][n + c] = F[i][c];
        A[n + c][i] = F[i][c];
      }
    }
    const sol = solveLinear(A, [...g0, ...f0]);
    const w = sol.slice(0, n);
    const mus = sol.slice(n);
    const zHat = w.reduce((s, wi, i) => s + wi * pts[i].z, 0);
    const sigma2 = Math.max(0, w.reduce((s, wi, i) => s + wi * g0[i], 0) + mus[0] * f0[0] + mus[1] * f0[1]);
    return {
      pts,
      weights: w,
      multipliers: mus,
      zHat,
      sigma2,
      formulaNote: `UK (deriva costa): ∑λᵢ = ${w.reduce((a, b) => a + b, 0).toFixed(4)}, μ = [${mus.map((m) => m.toFixed(2)).join(", ")}]`,
    };
  }, [kMode, nugget, rangeKm]);

  return (
    <div className="surface-card">
      <div className="section-head">
        <h3>Solucionador paso a paso del sistema lineal de Kriging (SK vs. OK vs. UK)</h3>
        <span className="badge-pill">{solved.formulaNote}</span>
      </div>
      <div className="controls-grid" style={{ marginBlockEnd: "0.75rem" }}>
        <label className="control-field">
          <span>Tipo de Kriging</span>
          <select value={kMode} onChange={(e) => setKMode(e.target.value as "sk" | "ok" | "uk")}>
            <option value="sk">Kriging Simple (media conocida)</option>
            <option value="ok">Kriging Ordinario (∑λᵢ = 1)</option>
            <option value="uk">Kriging Universal (deriva d_costa)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Pepita C₀: <strong>{nugget}</strong></span>
          <input type="range" min={0} max={60} step={2} value={nugget} onChange={(e) => setNugget(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Rango a: <strong>{rangeKm} km</strong></span>
          <input type="range" min={40} max={240} step={10} value={rangeKm} onChange={(e) => setRangeKm(Number(e.target.value))} />
        </label>
      </div>
      <div className="two-col-grid">
        <table className="data-table tnum">
          <thead>
            <tr><th>Punto</th><th>d_costa (km)</th><th>Z_i (mm/h)</th><th>Peso λ_i asignado</th></tr>
          </thead>
          <tbody>
            {solved.pts.map((p, i) => (
              <tr key={p.id}>
                <td>{p.id}</td>
                <td>{p.coastDist}</td>
                <td>{p.z.toFixed(1)}</td>
                <td style={{ fontWeight: 700, color: solved.weights[i] < 0 ? "#dc2626" : "#0284c7" }}>
                  {solved.weights[i].toFixed(4)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="surface-card" style={{ margin: 0, background: "var(--bg-subtle)" }}>
          <p style={{ marginBlockStart: 0 }}><strong>Resultado en el nodo s₀ (d_costa = 52 km):</strong></p>
          <p className="tnum" style={{ fontSize: "1.05rem", margin: "0.35rem 0" }}>
            Predicción <strong>Ẑ(s₀) = {solved.zHat.toFixed(2)} mm/h</strong> · Varianza σ²_K = <strong>{solved.sigma2.toFixed(2)}</strong> (σ_K = ±{Math.sqrt(solved.sigma2).toFixed(2)} mm/h)
          </p>
          <p style={{ fontSize: "0.84rem", color: "var(--muted)", marginBlockEnd: 0 }}>
            Observa cómo el incremento de pepita C₀ suaviza los pesos hacia el promedio (efecto pantalla menor), mientras pesos negativos en OK/UK ocurren por efecto de apantallamiento cuando un punto está detrás de otro respecto a s₀.
          </p>
        </div>
      </div>
    </div>
  );
}
