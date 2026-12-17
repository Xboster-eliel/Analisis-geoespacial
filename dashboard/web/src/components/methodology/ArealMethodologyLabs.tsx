import { useMemo, useState } from "react";

/* ------------------------------------------------------------------ *
 * Cap. 11 · Clasificación de Coropletas (#/13)                        *
 * ------------------------------------------------------------------ */
const SAMPLE_12 = [4, 6, 8, 10, 12, 14, 18, 22, 28, 45, 76, 120];
const LAB_PALETTE = ["#ffffcc", "#a1dab4", "#41b6c4", "#225ea8"];

export function Cap11ChoroplethLab() {
  const [scheme, setScheme] = useState<"equal" | "quantiles" | "jenks" | "headtail">("jenks");

  const { breaks, classes, gadf } = useMemo(() => {
    const vals = SAMPLE_12;
    let brk: number[];
    if (scheme === "equal") {
      brk = [33, 62, 91, 120];
    } else if (scheme === "quantiles") {
      brk = [9, 16, 36.5, 120];
    } else if (scheme === "headtail") {
      brk = [29.4, 67.3, 98.0, 120];
    } else {
      brk = [15, 30, 60, 120];
    }
    const cls = vals.map((v) => {
      const idx = brk.findIndex((b) => v <= b);
      return idx < 0 ? 3 : idx;
    });
    const globMed = 16;
    const totDev = vals.reduce((a, v) => a + Math.abs(v - globMed), 0);
    let inDev = 0;
    for (let c = 0; c < 4; c++) {
      const sub = vals.filter((_, i) => cls[i] === c);
      if (!sub.length) continue;
      const med = sub[Math.floor(sub.length / 2)];
      inDev += sub.reduce((a, v) => a + Math.abs(v - med), 0);
    }
    const g = 1 - inDev / (totDev || 1);
    return { breaks: brk, classes: cls, gadf: g };
  }, [scheme]);

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 11 · Cómo cambian las regiones al elegir los intervalos de clase
      </h4>
      <p className="kpi-note" style={{ marginBlockEnd: "0.6rem" }}>
        Cambie el algoritmo de clasificación sobre 12 celdas con distribución asimétrica (muchos ceros/bajos y un extremo = 120) y observe cómo varía el GADF (ajuste intraclase).
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", marginBlockEnd: "0.7rem" }}>
        {[
          { k: "equal" as const, lbl: "Intervalos iguales" },
          { k: "quantiles" as const, lbl: "Cuantiles (3 por clase)" },
          { k: "jenks" as const, lbl: "Fisher–Jenks óptimo" },
          { k: "headtail" as const, lbl: "Head–Tail Breaks" },
        ].map((op) => (
          <button
            key={op.k}
            type="button"
            className="btn"
            style={{
              minBlockSize: "28px",
              fontSize: "0.78rem",
              background: scheme === op.k ? "var(--accent)" : undefined,
              color: scheme === op.k ? "var(--surface)" : undefined,
            }}
            onClick={() => setScheme(op.k)}
          >
            {op.lbl}
          </button>
        ))}
      </div>
      <div className="panel-grid-2" style={{ alignItems: "center" }}>
        <div>
          <svg viewBox="0 0 375 162" style={{ width: "100%", maxWidth: 430, height: "auto" }}>
            {[0, 60, 120].map((yv) => {
              const py = 122 - (yv / 120) * 105;
              return (
                <g key={yv}>
                  <line x1={32} x2={362} y1={py} y2={py} stroke="var(--border)" strokeDasharray="3 3" />
                  <text x={28} y={py + 3.5} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">{yv}</text>
                </g>
              );
            })}
            <line x1={32} x2={362} y1={122} y2={122} stroke="var(--ink)" strokeWidth={1} />
            {SAMPLE_12.map((v, i) => {
              const x = 38 + i * 27;
              const h = (v / 120) * 105;
              return (
                <g key={i}>
                  <rect
                    x={x}
                    y={122 - h}
                    width={21}
                    height={h}
                    fill={LAB_PALETTE[classes[i]]}
                    stroke="#334155"
                    strokeWidth={0.8}
                  />
                  <text x={x + 10.5} y={136} textAnchor="middle" fontSize={8.5} fill="var(--muted)">
                    {v}
                  </text>
                </g>
              );
            })}
            <text x={198} y={154} textAnchor="middle" fontSize={9.5} fill="var(--muted)">
              Valores ordenados de 12 unidades areales
            </text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem" }}>
            {LAB_PALETTE.map((col, idx) => (
              <span key={idx} className="chart-legend-item">
                <i style={{ background: col, border: "1px solid #334155", width: 10, height: 10 }} />
                <span>Clase {idx + 1}</span>
              </span>
            ))}
          </div>
        </div>
        <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
          <strong>Lectura en vivo:</strong>
          <ul className="plain-list" style={{ marginBlockStart: "0.35rem" }}>
            <li>
              <strong>Cortes superiores:</strong> {breaks.map((b) => b.toFixed(1)).join(" | ")}
            </li>
            <li>
              <strong>GADF (ajuste dentro de cada color):</strong>{" "}
              <span className="tnum">{(gadf * 100).toFixed(1)} %</span>
            </li>
            <li>
              {scheme === "equal"
                ? "Intervalos iguales deja la mayoría de celdas claras juntas en la primera clase y vacía las clases altas."
                : scheme === "quantiles"
                  ? "Cuantiles fuerza igual número de celdas por color, pero puede juntar valores muy distintos en el rango alto."
                  : scheme === "headtail"
                    ? "Head–Tail Breaks parte repetidamente por la media aritmética para aislar la cola larga extrema sin saturar los valores bajos."
                    : "Fisher–Jenks minimiza la dispersión dentro de cada grupo manteniendo homogéneas las regiones."}
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 12 · Matriz W (Rook vs. Queen) e I de Moran en grilla 3×3      *
 * ------------------------------------------------------------------ */
const BASE_GRID_9 = [9, 8, 4, 8, 7, 3, 2, 2, 1];

export function Cap12WeightsMoranLab() {
  const [rule, setRule] = useState<"rook" | "queen">("queen");
  const [centerVal, setCenterVal] = useState(7);

  const vals = useMemo(() => {
    const arr = [...BASE_GRID_9];
    arr[4] = centerVal;
    return arr;
  }, [centerVal]);

  const { wyCenter, moranI, nbrIndices } = useMemo(() => {
    const n = 9;
    const isNbr = (i: number, j: number) => {
      if (i === j) return false;
      const r1 = Math.floor(i / 3), c1 = i % 3;
      const r2 = Math.floor(j / 3), c2 = j % 3;
      const dr = Math.abs(r1 - r2), dc = Math.abs(c1 - c2);
      return rule === "rook" ? dr + dc === 1 : dr <= 1 && dc <= 1;
    };
    const meanY = vals.reduce((a, b) => a + b, 0) / n;
    const z = vals.map((v) => v - meanY);
    const denom = z.reduce((a, v) => a + v * v, 0) || 1;
    let num = 0;
    let S0 = 0;
    const nbr4: number[] = [];
    for (let i = 0; i < n; i++) {
      const nbrs = [];
      for (let j = 0; j < n; j++) if (isNbr(i, j)) nbrs.push(j);
      if (i === 4) nbr4.push(...nbrs);
      const w = 1 / (nbrs.length || 1);
      for (const j of nbrs) {
        S0 += w;
        num += w * z[i] * z[j];
      }
    }
    const wy4 = nbr4.reduce((a, j) => a + vals[j], 0) / (nbr4.length || 1);
    return {
      wyCenter: wy4,
      moranI: (n / S0) * (num / denom),
      nbrIndices: nbr4,
    };
  }, [rule, vals]);

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 12 · Contigüidad Rook vs. Queen, rezago espacial Wy e I de Moran
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.6rem" }}>
        <div className="control-field">
          <span>Regla de vecindad W</span>
          <div style={{ display: "flex", gap: "0.4rem" }}>
            <button type="button" className="btn" style={{ minBlockSize: "28px", background: rule === "rook" ? "var(--accent)" : undefined, color: rule === "rook" ? "var(--surface)" : undefined }} onClick={() => setRule("rook")}>
              Rook (4 vecinos)
            </button>
            <button type="button" className="btn" style={{ minBlockSize: "28px", background: rule === "queen" ? "var(--accent)" : undefined, color: rule === "queen" ? "var(--surface)" : undefined }} onClick={() => setRule("queen")}>
              Queen (8 vecinos)
            </button>
          </div>
        </div>
        <label className="control-field">
          <span>Valor de la celda central y₅: {centerVal}</span>
          <input type="range" min={1} max={12} step={1} value={centerVal} onChange={(e) => setCenterVal(Number(e.target.value))} />
        </label>
      </div>
      <div className="panel-grid-2" style={{ alignItems: "center" }}>
        <div>
          <svg viewBox="0 0 210 175" style={{ width: "100%", maxWidth: 250, height: "auto", marginInline: "auto", display: "block" }}>
            {vals.map((v, idx) => {
              const r = Math.floor(idx / 3), c = idx % 3;
              const x = 32 + c * 48, y = 14 + r * 48;
              const isC = idx === 4;
              const isN = nbrIndices.includes(idx);
              return (
                <g key={idx}>
                  <rect
                    x={x}
                    y={y}
                    width={44}
                    height={44}
                    rx={4}
                    fill={isC ? "#0072b2" : isN ? "rgba(56, 189, 248, 0.28)" : "var(--surface-alt)"}
                    stroke={isC ? "var(--ink)" : isN ? "#0284c7" : "var(--border)"}
                    strokeWidth={isC || isN ? 2 : 1}
                  />
                  <text x={x + 22} y={y + 26} textAnchor="middle" fontSize={13} fontWeight={700} fill={isC ? "#ffffff" : "var(--ink)"}>
                    {v}
                  </text>
                </g>
              );
            })}
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem", justifyContent: "center" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", width: 10, height: 10 }} /><span>Celda focal y₅</span></span>
            <span className="chart-legend-item"><i style={{ background: "rgba(56, 189, 248, 0.28)", border: "1px solid #0284c7", width: 10, height: 10 }} /><span>Vecinas activas W₅ⱼ</span></span>
            <span className="chart-legend-item"><i style={{ background: "var(--surface-alt)", border: "1px solid var(--border)", width: 10, height: 10 }} /><span>No vecinas</span></span>
          </div>
        </div>
        <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
          <strong>Cálculo directo con W estandarizada por filas:</strong>
          <ul className="plain-list" style={{ marginBlockStart: "0.35rem" }}>
            <li><strong>Peso por vecino en la celda central:</strong> w₅ⱼ = 1/{nbrIndices.length} = {(1 / nbrIndices.length).toFixed(3)}</li>
            <li><strong>Rezago espacial de vecinos (Wy)₅:</strong> <span className="tnum">{wyCenter.toFixed(2)}</span></li>
            <li><strong>I global de Moran resultante:</strong> <span className="tnum">{moranI.toFixed(3)}</span></li>
          </ul>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 13 · Cuadrantes LISA (HH, LL, HL, LH)                         *
 * ------------------------------------------------------------------ */
export function Cap13LisaLab() {
  const [zCenter, setZCenter] = useState(1.4);
  const [wzNbr, setWzNbr] = useState(1.1);

  const quad =
    zCenter >= 0 && wzNbr >= 0
      ? { code: "HH", col: "#d7191c", desc: "Núcleo cálido (Hotspot HH): celda alta rodeada de celdas vecinas altas." }
      : zCenter < 0 && wzNbr < 0
        ? { code: "LL", col: "#2c7bb6", desc: "Núcleo frío (Coldspot LL): celda baja rodeada de vecindario bajo." }
        : zCenter >= 0 && wzNbr < 0
          ? { code: "HL", col: "#fdae61", desc: "Atípico espacial Alto–Bajo: foco aislado rodeado de calma." }
          : { code: "LH", col: "#38bdf8", desc: "Atípico espacial Bajo–Alto: hueco tranquilo dentro de una zona muy activa." };

  const localI = zCenter * wzNbr;

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 13 · Clasificación local LISA (HH, LL, HL y LH)
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.6rem" }}>
        <label className="control-field">
          <span>Celda central estandarizada zᵢ: {zCenter.toFixed(1)}</span>
          <input type="range" min={-2} max={2} step={0.2} value={zCenter} onChange={(e) => setZCenter(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Promedio estandarizado de vecinos Wzᵢ: {wzNbr.toFixed(1)}</span>
          <input type="range" min={-2} max={2} step={0.2} value={wzNbr} onChange={(e) => setWzNbr(Number(e.target.value))} />
        </label>
      </div>
      <div className="interpretation-box" style={{ borderInlineStart: `4px solid ${quad.col}` }}>
        <strong>Cuadrante activo: {quad.code} · Iᵢ = zᵢ·Wzᵢ = {localI.toFixed(2)}</strong>
        <p style={{ margin: "0.3rem 0 0" }}>{quad.desc}</p>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 14 · Diagnósticos LM de Anselin en simulador                  *
 * ------------------------------------------------------------------ */
export function Cap14AnselinLmLab() {
  const [lmLagSig, setLmLagSig] = useState(true);
  const [lmErrSig, setLmErrSig] = useState(true);
  const [domina, setDomina] = useState<"lag" | "err">("lag");

  let result = "OLS clásico es suficiente (residuos sin autocorrelación espacial).";
  if (lmLagSig && !lmErrSig) result = "Elegir SAR (modelo de rezago espacial ρ·Wy).";
  else if (!lmLagSig && lmErrSig) result = "Elegir SEM (modelo de error espacial λ·Wu).";
  else if (lmLagSig && lmErrSig) {
    result =
      domina === "lag"
        ? "Ambos LM clásicos rechazan H₀ y RLM-Lag domina → avanzar a SAR / SDM."
        : "Ambos LM clásicos rechazan H₀ y RLM-Error domina → avanzar a SEM / SDEM.";
  }

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 14 · Navegador del árbol de decisión LM de Anselin
      </h4>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem", marginBlockEnd: "0.5rem" }}>
        <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem", fontSize: "0.84rem" }}>
          <input type="checkbox" checked={lmLagSig} onChange={(e) => setLmLagSig(e.target.checked)} />
          <span>LM-Lag significativo (p &lt; 0,05)</span>
        </label>
        <label style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem", fontSize: "0.84rem" }}>
          <input type="checkbox" checked={lmErrSig} onChange={(e) => setLmErrSig(e.target.checked)} />
          <span>LM-Error significativo (p &lt; 0,05)</span>
        </label>
        {lmLagSig && lmErrSig ? (
          <select value={domina} onChange={(e) => setDomina(e.target.value as "lag" | "err")} style={{ fontSize: "0.82rem" }}>
            <option value="lag">RLM-Lag más significativo</option>
            <option value="err">RLM-Error más significativo</option>
          </select>
        ) : null}
      </div>
      <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
        <strong>Decisión del árbol econométrico:</strong> {result}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 15 · Paradoja de Simpson e ICC Multinivel                     *
 * ------------------------------------------------------------------ */
export function Cap15SimpsonMultilevelLab() {
  const [tau0, setTau0] = useState(0.45);
  const [sigma2, setSigma2] = useState(0.55);
  const icc = tau0 / (tau0 + sigma2 || 1);

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 15 · Correlación Intraclase (ICC) y varianza entre regiones
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.55rem" }}>
        <label className="control-field">
          <span>Varianza ENTRE departamentos σ₀²: {tau0.toFixed(2)}</span>
          <input type="range" min={0.05} max={1.5} step={0.05} value={tau0} onChange={(e) => setTau0(Number(e.target.value))} />
        </label>
        <label className="control-field">
          <span>Varianza DENTRO de cada departamento σ²: {sigma2.toFixed(2)}</span>
          <input type="range" min={0.05} max={1.5} step={0.05} value={sigma2} onChange={(e) => setSigma2(Number(e.target.value))} />
        </label>
      </div>
      <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
        <strong>ICC = σ₀² / (σ₀² + σ²) = {(icc * 100).toFixed(1)} %</strong>:{" "}
        {icc < 0.05
          ? "ICC casi nulo; las diferencias entre departamentos son mínimas y un modelo no jerárquico basta."
          : icc < 0.25
            ? "Agrupamiento moderado; el modelo multinivel corrige los errores estándar por dependencia intradepartamental."
            : "Fuerte estructura jerárquica territorial; ignorar el nivel departamental subestimaría severamente la incertidumbre."}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 16 · Kernels GWR Bisquare vs Gaussiano y Ancho de Banda       *
 * ------------------------------------------------------------------ */
export function Cap16GwrKernelLab() {
  const [kernel, setKernel] = useState<"bisquare" | "gaussian">("bisquare");
  const [bwKm, setBwKm] = useState(120);

  const pts = useMemo(() => {
    const arr = [];
    for (let d = 0; d <= 240; d += 8) {
      const r = d / bwKm;
      const w =
        kernel === "bisquare"
          ? d < bwKm
            ? (1 - r * r) ** 2
            : 0
          : Math.exp(-0.5 * r * r);
      arr.push({ d, w });
    }
    return arr;
  }, [kernel, bwKm]);

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 16 · Ponderación espacial con la distancia en GWR
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.55rem" }}>
        <div className="control-field">
          <span>Función kernel</span>
          <div style={{ display: "flex", gap: "0.4rem" }}>
            <button type="button" className="btn" style={{ minBlockSize: "28px", background: kernel === "bisquare" ? "var(--accent)" : undefined, color: kernel === "bisquare" ? "var(--surface)" : undefined }} onClick={() => setKernel("bisquare")}>
              Bisquare (corte exacto)
            </button>
            <button type="button" className="btn" style={{ minBlockSize: "28px", background: kernel === "gaussian" ? "var(--accent)" : undefined, color: kernel === "gaussian" ? "var(--surface)" : undefined }} onClick={() => setKernel("gaussian")}>
              Gaussiano (cola suave)
            </button>
          </div>
        </div>
        <label className="control-field">
          <span>Ancho de banda b: {bwKm} km</span>
          <input type="range" min={40} max={220} step={10} value={bwKm} onChange={(e) => setBwKm(Number(e.target.value))} />
        </label>
      </div>
      <svg viewBox="0 0 390 155" style={{ width: "100%", maxWidth: 460, height: "auto", display: "block", marginInline: "auto" }}>
        <rect x={42} y={16} width={320} height={100} fill="var(--surface-alt)" stroke="var(--border)" />
        {[0, 0.5, 1].map((wTick) => {
          const y = 116 - wTick * 96;
          return (
            <g key={wTick}>
              <line x1={42} x2={362} y1={y} y2={y} stroke="var(--border)" strokeDasharray="3 3" />
              <text x={36} y={y + 3.5} textAnchor="end" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">{wTick.toFixed(1)}</text>
            </g>
          );
        })}
        {[0, 60, 120, 180, 240].map((dTick) => (
          <text key={dTick} x={42 + (dTick / 240) * 320} y={130} textAnchor="middle" fontSize={8.5} fontFamily="var(--font-mono)" fill="var(--muted)">
            {dTick}
          </text>
        ))}
        <path
          d={pts.map((p, i) => `${i === 0 ? "M" : "L"}${(42 + (p.d / 240) * 320).toFixed(1)},${(116 - p.w * 96).toFixed(1)}`).join(" ")}
          fill="none"
          stroke="#0072b2"
          strokeWidth={2.5}
        />
        <line x1={42 + (bwKm / 240) * 320} x2={42 + (bwKm / 240) * 320} y1={16} y2={116} stroke="#dc2626" strokeDasharray="4 3" strokeWidth={1.6} />
        <text x={14} y={66} textAnchor="middle" fontSize={9} fill="var(--muted)" transform="rotate(-90 14 66)">Peso wᵢⱼ</text>
        <text x={202} y={147} textAnchor="middle" fontSize={10} fill="var(--muted)">
          Distancia desde la ubicación focal hasta vecina j (km)
        </text>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem", justifyContent: "center" }}>
        <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2.5 }} /><span>Peso kernel w({kernel})</span></span>
        <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "1.8px dashed #dc2626" }} /><span>Ancho de banda b = {bwKm} km</span></span>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 17 · Multiplicador global SAR (I - ρW)^-1                     *
 * ------------------------------------------------------------------ */
export function Cap17SarSpilloverLab() {
  const [rho, setRho] = useState(0.55);
  const rings = [0, 1, 2, 3, 4].map((ord) => ({ ord, weight: Math.pow(Math.abs(rho), ord) }));
  const totalMult = 1 / Math.max(0.05, 1 - rho);

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 17 · Cascada geométrica de Spillover Global SAR: I + ρW + ρ²W² + ···
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.5rem" }}>
        <label className="control-field">
          <span>Parámetro autoregresivo ρ: {rho.toFixed(2)}</span>
          <input type="range" min={-0.6} max={0.85} step={0.05} value={rho} onChange={(e) => setRho(Number(e.target.value))} />
        </label>
        <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
          <strong>Multiplicador espacial total 1 / (1 − ρ) = {totalMult.toFixed(2)}×</strong>
          <div style={{ fontSize: "0.82rem" }}>
            Orden 0 (directo): 1,00 · Orden 1 (vecinos): {rings[1].weight.toFixed(2)} · Orden 2: {rings[2].weight.toFixed(2)} · Orden 3: {rings[3].weight.toFixed(2)}
          </div>
        </div>
      </div>
      <svg viewBox="0 0 420 112" role="img" aria-label="Cascada de órdenes espaciales SAR" style={{ width: "100%", maxWidth: 460, height: "auto", display: "block" }}>
        {rings.map((r, i) => {
          const x = 18 + i * 78;
          const bh = Math.max(4, r.weight * 66);
          const signCol = rho < 0 && i % 2 === 1 ? "#d55e00" : "#0072b2";
          return (
            <g key={r.ord}>
              <rect x={x} y={80 - bh} width={44} height={bh} rx={3} fill={signCol} fillOpacity={0.85} />
              <text x={x + 22} y={76 - bh} textAnchor="middle" fontSize={9.5} fontWeight={600} fill="var(--ink)">
                {(rho < 0 && i % 2 === 1 ? -r.weight : r.weight).toFixed(2)}
              </text>
              <text x={x + 22} y={96} textAnchor="middle" fontSize={9.5} fill="var(--muted)">
                {i === 0 ? "I (ord 0)" : i === 1 ? "ρW (ord 1)" : `ρ^${i}W^${i}`}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.35rem" }}>
        <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 8, width: 12 }} /><span>Spillover positivo</span></span>
        <span className="chart-legend-item"><i style={{ background: "#d55e00", height: 8, width: 12 }} /><span>Alternancia de signo (ρ &lt; 0)</span></span>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ *
 * Cap. 18 · Mezcla Leroux CAR Q(λ) = λ(D-W) + (1-λ)I                 *
 * ------------------------------------------------------------------ */
export function Cap18CarPrecisionLab() {
  const [lam, setLam] = useState(0.75);
  const nbrAvg = 4.2;
  const selfRaw = 1.0;
  const smoothed = lam * nbrAvg + (1 - lam) * selfRaw;

  return (
    <div className="lab-card" style={{ marginBlockStart: "0.9rem" }}>
      <h4 style={{ margin: "0 0 0.25rem" }}>
        Simulador interactivo 18 · Interpolación Leroux CAR entre independencia (λ=0) e ICAR (λ=1)
      </h4>
      <div className="controls-grid" style={{ marginBlockEnd: "0.5rem" }}>
        <label className="control-field">
          <span>Mezcla espacial λ: {lam.toFixed(2)}</span>
          <input type="range" min={0} max={1} step={0.05} value={lam} onChange={(e) => setLam(Number(e.target.value))} />
        </label>
      <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
          <strong>Contribución relativa:</strong>{" "}
          {(lam * 100).toFixed(0)} % vecindario markoviano (D − W) + {((1 - lam) * 100).toFixed(0)} % efecto propio no estructurado (I) → efecto suavizado = {smoothed.toFixed(2)}.
        </div>
      </div>
      <svg viewBox="0 0 540 130" role="img" aria-label="Relación Bayesiana entre distribución condicional, matriz de precisión Q y covarianza marginal" style={{ width: "100%", maxWidth: 640, height: "auto", display: "block", marginInline: "auto" }}>
        <rect x={12} y={16} width={156} height={82} rx={6} fill="var(--surface-alt)" stroke="#0072b2" strokeWidth={1.6} />
        <text x={90} y={36} textAnchor="middle" fontSize={10.5} fontWeight={700} fill="#0072b2">1. Condicional local</text>
        <text x={90} y={55} textAnchor="middle" fontSize={10} fontFamily="var(--font-mono)" fill="var(--ink)">p(uᵢ | u₋ᵢ)</text>
        <text x={90} y={74} textAnchor="middle" fontSize={9} fill="var(--muted)">Propiedad de Markov espacial</text>
        <text x={90} y={88} textAnchor="middle" fontSize={9} fill="var(--muted)">λ = {lam.toFixed(2)} (peso vecinos)</text>

        <line x1={170} x2={192} y1={57} y2={57} stroke="var(--ink)" strokeWidth={1.6} />
        <polygon points="190,53 198,57 190,61" fill="var(--ink)" />

        <rect x={200} y={16} width={156} height={82} rx={6} fill="var(--surface-alt)" stroke="#009e73" strokeWidth={1.6} />
        <text x={278} y={36} textAnchor="middle" fontSize={10.5} fontWeight={700} fill="#009e73">2. Precisión dispersa Q</text>
        <text x={278} y={55} textAnchor="middle" fontSize={10} fontFamily="var(--font-mono)" fill="var(--ink)">Q(λ) = λ(D−W)+(1−λ)I</text>
        <text x={278} y={74} textAnchor="middle" fontSize={9} fill="var(--muted)">Ceros exactos si Wᵢⱼ = 0</text>
        <text x={278} y={88} textAnchor="middle" fontSize={9} fill="var(--muted)">Teorema de Brook</text>

        <line x1={358} x2={380} y1={57} y2={57} stroke="var(--ink)" strokeWidth={1.6} />
        <polygon points="378,53 386,57 378,61" fill="var(--ink)" />

        <rect x={388} y={16} width={140} height={82} rx={6} fill="var(--surface-alt)" stroke="#d55e00" strokeWidth={1.6} />
        <text x={458} y={36} textAnchor="middle" fontSize={10.5} fontWeight={700} fill="#d55e00">3. Marginal Σ = Q⁻¹</text>
        <text x={458} y={55} textAnchor="middle" fontSize={10} fontFamily="var(--font-mono)" fill="var(--ink)">u ~ N(0, τ²Q⁻¹)</text>
        <text x={458} y={74} textAnchor="middle" fontSize={9} fill="var(--muted)">Covarianza global densa</text>
        <text x={458} y={88} textAnchor="middle" fontSize={9} fill="var(--muted)">Suavizado = {smoothed.toFixed(2)}</text>

        <text x={270} y={118} textAnchor="middle" fontSize={9.5} fill="var(--muted)">
          Arquitectura Bayesiana jerárquica (#/21): especificación condicional local → matriz de precisión → campo marginal
        </text>
      </svg>
    </div>
  );
}
