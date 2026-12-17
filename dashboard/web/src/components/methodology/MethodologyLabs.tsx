import { useEffect, useMemo, useState } from "react";
import { Pause, Play, RotateCcw, SkipForward, Zap } from "lucide-react";
import {
  runDbscanWithTrace,
  type DbscanInputPoint,
} from "../../utils/dbscanEngine";

const LAB_COLORS = [
  "#0072b2",
  "#d55e00",
  "#009e73",
  "#e69f00",
  "#cc79a7",
  "#56b4e9",
  "#332288",
  "#882255",
];

function seededRng(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

function convexHullSimple(pts: Array<[number, number]>): Array<[number, number]> {
  if (pts.length < 3) return pts;
  const sorted = [...pts].sort((a, b) =>
    a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]
  );
  const cross = (o: [number, number], a: [number, number], b: [number, number]) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo: Array<[number, number]> = [];
  for (const p of sorted) {
    while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0)
      lo.pop();
    lo.push(p);
  }
  const hi: Array<[number, number]> = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (hi.length >= 2 && cross(hi[hi.length - 2], hi[hi.length - 1], p) <= 0)
      hi.pop();
    hi.push(p);
  }
  lo.pop();
  hi.pop();
  return lo.concat(hi);
}

function polyArea(pts: Array<[number, number]>): number {
  if (pts.length < 3) return 0;
  let sum = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    sum += x1 * y2 - x2 * y1;
  }
  return Math.abs(sum) * 0.5;
}

/* ========================================================================== *
 * CAPÍTULO 1 · Simulador interactivo de centrografía, asimetría y Forma Alfa *
 * ========================================================================== */
export function Cap1CentrographyLab() {
  const [outlierPull, setOutlierPull] = useState(40);
  const [angleDeg, setAngleDeg] = useState(55);
  const [elongation, setElongation] = useState(0.55);
  const [northWeight, setNorthWeight] = useState(2.2);
  const [alphaTightness, setAlphaTightness] = useState(0.65);

  const sim = useMemo(() => {
    const rng = seededRng(101);
    const theta = (angleDeg * Math.PI) / 180;
    const cosT = Math.cos(theta);
    const sinT = Math.sin(theta);
    const majorScale = 48;
    const minorScale = majorScale * (1 - elongation);
    const pts: Array<{ x: number; y: number; w: number; outlier: boolean }> = [];

    for (let i = 0; i < 48; i++) {
      const u1 = (rng() + rng() + rng()) / 3 - 0.5;
      const u2 = (rng() + rng() + rng()) / 3 - 0.5;
      const dx = u1 * majorScale * 2.1;
      const dy = u2 * minorScale * 2.1;
      const x = 150 + dx * cosT - dy * sinT;
      const y = 115 + dx * sinT + dy * cosT;
      const w = y < 95 ? northWeight : 1;
      pts.push({ x, y, w, outlier: false });
    }
    // 6 southern/western peripheral outliers controlled by outlierPull
    for (let j = 0; j < 6; j++) {
      const x = 155 + (j - 2.5) * 14 + outlierPull * 0.7;
      const y = 115 + 25 + outlierPull * 0.65 + (rng() - 0.5) * 12;
      pts.push({ x, y, w: 1, outlier: true });
    }

    const n = pts.length;
    const meanX = pts.reduce((a, p) => a + p.x, 0) / n;
    const meanY = pts.reduce((a, p) => a + p.y, 0) / n;
    const xs = [...pts.map((p) => p.x)].sort((a, b) => a - b);
    const ys = [...pts.map((p) => p.y)].sort((a, b) => a - b);
    const medX = xs[Math.floor(n / 2)];
    const medY = ys[Math.floor(n / 2)];
    const sumW = pts.reduce((a, p) => a + p.w, 0);
    const wMeanX = pts.reduce((a, p) => a + p.x * p.w, 0) / sumW;
    const wMeanY = pts.reduce((a, p) => a + p.y * p.w, 0) / sumW;

    const sxx = pts.reduce((a, p) => a + (p.x - meanX) ** 2, 0) / n;
    const syy = pts.reduce((a, p) => a + (p.y - meanY) ** 2, 0) / n;
    const sxy =
      pts.reduce((a, p) => a + (p.x - meanX) * (p.y - meanY), 0) / n;
    const tr = sxx + syy;
    const det = Math.sqrt(Math.max(0, (sxx - syy) ** 2 + 4 * sxy * sxy));
    const l1 = Math.max(10, 0.5 * (tr + det));
    const l2 = Math.max(6, 0.5 * (tr - det));
    const sdeA = Math.sqrt(2 * l1);
    const sdeB = Math.sqrt(2 * l2);
    const rs = Math.sqrt(tr);
    const sdeRotDeg =
      (Math.atan2(2 * sxy, sxx - syy) * 0.5 * 180) / Math.PI;

    // Right panel: Crescent points comparing MBR, Convex Hull, and Alpha concavity
    const crescent: Array<[number, number]> = [];
    for (let k = 0; k < 22; k++) {
      const a = -1.15 + (2.3 * k) / 21;
      crescent.push([125 + Math.cos(a) * 68, 110 + Math.sin(a) * 68]);
    }
    const innerArc: Array<[number, number]> = [];
    for (let k = 21; k >= 0; k--) {
      const a = -1.05 + (2.1 * k) / 21;
      const rIn = 34 + alphaTightness * 20;
      const shiftX = alphaTightness * 14;
      innerArc.push([125 - shiftX + Math.cos(a) * rIn, 110 + Math.sin(a) * rIn]);
    }
    const alphaPoly = crescent.concat(innerArc);
    const hullPoly = convexHullSimple(alphaPoly);
    const minX = Math.min(...alphaPoly.map((p) => p[0]));
    const maxX = Math.max(...alphaPoly.map((p) => p[0]));
    const minY = Math.min(...alphaPoly.map((p) => p[1]));
    const maxY = Math.max(...alphaPoly.map((p) => p[1]));
    const areaMbr = (maxX - minX) * (maxY - minY);
    const areaHull = polyArea(hullPoly);
    const areaAlpha = polyArea(alphaPoly);
    const savedPct = 100 * (1 - areaAlpha / Math.max(areaMbr, 1));

    return {
      pts,
      meanX,
      meanY,
      medX,
      medY,
      wMeanX,
      wMeanY,
      rs,
      sdeA,
      sdeB,
      sdeRotDeg,
      asym: Math.hypot(meanX - medX, meanY - medY),
      shiftW: Math.hypot(wMeanX - meanX, wMeanY - meanY),
      alphaPoly,
      hullPoly,
      mbr: { x: minX, y: minY, w: maxX - minX, h: maxY - minY },
      savedPct,
      areaHull,
      areaAlpha,
    };
  }, [outlierPull, angleDeg, elongation, northWeight, alphaTightness]);

  const toPath = (poly: Array<[number, number]>) =>
    poly
      .map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`)
      .join(" ") + " Z";

  return (
    <div className="lab-card">
      <h3>Simulador interactivo 1 · Cómo responden media, mediana, elipse SDE y Forma Alfa</h3>
      <p className="kpi-note">
        Mueva los controles para comprobar intuitivamente qué mide cada indicador antes
        de revisar los datos reales del capítulo.
      </p>

      <div className="lab-controls">
        <label className="control-field">
          <span>Asimetría periférica ({outlierPull} %)</span>
          <input
            type="range"
            min={0}
            max={95}
            value={outlierPull}
            onChange={(e) => setOutlierPull(Number(e.target.value))}
          />
        </label>
        <label className="control-field">
          <span>Orientación θ ({angleDeg}°)</span>
          <input
            type="range"
            min={0}
            max={175}
            value={angleDeg}
            onChange={(e) => setAngleDeg(Number(e.target.value))}
          />
        </label>
        <label className="control-field">
          <span>Alargamiento ({elongation.toFixed(2)})</span>
          <input
            type="range"
            min={0.05}
            max={0.78}
            step={0.05}
            value={elongation}
            onChange={(e) => setElongation(Number(e.target.value))}
          />
        </label>
        <label className="control-field">
          <span>Peso físico norte ({northWeight.toFixed(1)}×)</span>
          <input
            type="range"
            min={1}
            max={6}
            step={0.3}
            value={northWeight}
            onChange={(e) => setNorthWeight(Number(e.target.value))}
          />
        </label>
        <label className="control-field">
          <span>Ajuste cóncavo Forma Alfa</span>
          <input
            type="range"
            min={0.1}
            max={1}
            step={0.05}
            value={alphaTightness}
            onChange={(e) => setAlphaTightness(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="lab-stage">
        <div>
          <svg
            viewBox="0 0 320 235"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            <circle
              cx={sim.meanX}
              cy={sim.meanY}
              r={sim.rs}
              fill="none"
              stroke="#e69f00"
              strokeWidth={1.6}
              strokeDasharray="5 3"
            />
            <ellipse
              cx={sim.meanX}
              cy={sim.meanY}
              rx={sim.sdeA}
              ry={sim.sdeB}
              transform={`rotate(${sim.sdeRotDeg} ${sim.meanX} ${sim.meanY})`}
              fill="#0072b2"
              fillOpacity={0.09}
              stroke="#0072b2"
              strokeWidth={2}
            />
            {sim.pts.map((p, i) => (
              <circle
                key={i}
                cx={p.x}
                cy={p.y}
                r={p.outlier ? 3.5 : p.w > 1.2 ? 3.6 : 2.5}
                fill={p.outlier ? "#ef4444" : "#334155"}
                fillOpacity={0.72}
              />
            ))}
            <line
              x1={sim.meanX}
              y1={sim.meanY}
              x2={sim.wMeanX}
              y2={sim.wMeanY}
              stroke="#7c3aed"
              strokeWidth={2}
              strokeDasharray="3 2"
            />
            <polygon
              points={`${sim.medX},${sim.medY - 5.5} ${sim.medX + 5.5},${sim.medY} ${sim.medX},${sim.medY + 5.5} ${sim.medX - 5.5},${sim.medY}`}
              fill="#009e73"
              stroke="#fff"
              strokeWidth={1.2}
            />
            <circle cx={sim.meanX} cy={sim.meanY} r={5} fill="#d55e00" stroke="#fff" strokeWidth={1.3} />
            <circle cx={sim.wMeanX} cy={sim.wMeanY} r={4.5} fill="#7c3aed" stroke="#fff" strokeWidth={1.3} />
            <text x={10} y={16} fontSize={10} fill="var(--ink)" fontWeight={600}>
              Centro medio (naranja) vs. Mediana (rombo verde) vs. Ponderado (morado)
            </text>
          </svg>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            Brecha media–mediana = {sim.asym.toFixed(1)} u · R_s = {sim.rs.toFixed(1)} u ·
            Desplazamiento ponderado Δ = {sim.shiftW.toFixed(1)} u.
          </p>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.25rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#d55e00", borderRadius: 999, width: 8, height: 8 }} /><span>Centro medio</span></span>
            <span className="chart-legend-item"><i style={{ background: "#009e73", transform: "rotate(45deg)", width: 8, height: 8 }} /><span>Mediana espacial</span></span>
            <span className="chart-legend-item"><i style={{ background: "#7c3aed", borderRadius: 999, width: 8, height: 8 }} /><span>Centro ponderado</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "2px dashed #e69f00" }} /><span>R_s</span></span>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2 }} /><span>Elipse SDE</span></span>
          </div>
        </div>

        <div>
          <svg
            viewBox="0 0 280 235"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            <rect
              x={sim.mbr.x}
              y={sim.mbr.y}
              width={sim.mbr.w}
              height={sim.mbr.h}
              fill="none"
              stroke="#64748b"
              strokeWidth={1.5}
              strokeDasharray="5 3"
            />
            <path
              d={toPath(sim.hullPoly)}
              fill="#0072b2"
              fillOpacity={0.12}
              stroke="#0072b2"
              strokeWidth={1.8}
            />
            <path
              d={toPath(sim.alphaPoly)}
              fill="#d55e00"
              fillOpacity={0.28}
              stroke="#d55e00"
              strokeWidth={2.2}
            />
            {sim.alphaPoly.map(([x, y], idx) => (
              <circle key={idx} cx={x} cy={y} r={2.4} fill="#0f172a" />
            ))}
            <text x={10} y={16} fontSize={10} fill="var(--ink)" fontWeight={600}>
              Rectángulo MBR (gris) · Casco Convexo (azul) · Forma Alfa (naranja)
            </text>
          </svg>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            La Forma Alfa recorta un {sim.savedPct.toFixed(1)} % de espacio vacío incluido
            dentro del rectángulo MBR (y {(100 * (1 - sim.areaAlpha / Math.max(sim.areaHull, 1))).toFixed(1)} % respecto al Casco Convexo).
          </p>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.25rem" }}>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "1.8px dashed #64748b" }} /><span>MBR</span></span>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2 }} /><span>Casco Convexo</span></span>
            <span className="chart-legend-item"><i style={{ background: "#d55e00", height: 2.5 }} /><span>Forma Alfa</span></span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================== *
 * CAPÍTULO 2 · Simulador CSR, Cuadrantes (MAUP) y KDE vs. Nadaraya–Watson    *
 * ========================================================================== */
export function Cap2DensityCsrLab() {
  const [pattern, setPattern] = useState<"csr" | "clustered" | "regular">(
    "clustered"
  );
  const [gridN, setGridN] = useState<2 | 4 | 6>(4);
  const [seedOffset, setSeedOffset] = useState(1);
  const [bandwidth, setBandwidth] = useState(25);

  const { pts, counts, vmr, chi2, maxRel } = useMemo(() => {
    const rng = seededRng(200 + seedOffset * 17);
    const total = 64;
    const out: Array<[number, number]> = [];
    if (pattern === "csr") {
      for (let i = 0; i < total; i++) out.push([rng() * 240, rng() * 180]);
    } else if (pattern === "clustered") {
      const centers: Array<[number, number]> = [
        [62, 55],
        [170, 125],
      ];
      for (let i = 0; i < total; i++) {
        const c = centers[i % 2];
        out.push([
          Math.max(6, Math.min(234, c[0] + (rng() - 0.5) * 46)),
          Math.max(6, Math.min(174, c[1] + (rng() - 0.5) * 44)),
        ]);
      }
    } else {
      const cw = 240 / 8;
      const ch = 180 / 8;
      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          out.push([(c + 0.5) * cw + (rng() - 0.5) * 4, (r + 0.5) * ch + (rng() - 0.5) * 4]);
        }
      }
    }

    const kCells = gridN * gridN;
    const cnt = new Array<number>(kCells).fill(0);
    const cw = 240 / gridN;
    const ch = 180 / gridN;
    for (const [x, y] of out) {
      const cc = Math.min(gridN - 1, Math.max(0, Math.floor(x / cw)));
      const rr = Math.min(gridN - 1, Math.max(0, Math.floor(y / ch)));
      cnt[rr * gridN + cc] += 1;
    }
    const meanC = total / kCells;
    const varC =
      cnt.reduce((acc, v) => acc + (v - meanC) ** 2, 0) /
      Math.max(1, kCells - 1);
    const vmrVal = varC / Math.max(meanC, 1e-6);
    const chiVal = cnt.reduce(
      (acc, v) => acc + (v - meanC) ** 2 / Math.max(meanC, 1e-6),
      0
    );
    const maxR = Math.max(...cnt.map((v) => v / Math.max(meanC, 1e-6)), 1);
    return { pts: out, counts: cnt, vmr: vmrVal, chi2: chiVal, maxRel: maxR };
  }, [pattern, gridN, seedOffset]);

  // 1D slice comparing KDE frequency vs Nadaraya-Watson conditional severity
  const kernelSlice = useMemo(() => {
    // Two tight mild events around x=70 (mark=10), three sparse severe events around x=200 (mark=35)
    const sample = [
      { x: 52, m: 10 },
      { x: 60, m: 12 },
      { x: 68, m: 11 },
      { x: 76, m: 9 },
      { x: 84, m: 12 },
      { x: 195, m: 38 },
      { x: 215, m: 36 },
    ];
    const xs: number[] = [];
    const kdeVals: number[] = [];
    const nwVals: number[] = [];
    const sig = bandwidth;
    for (let x = 10; x <= 270; x += 5) {
      xs.push(x);
      let wSum = 0;
      let wmSum = 0;
      for (const s of sample) {
        const k = Math.exp(-0.5 * ((x - s.x) / sig) ** 2);
        wSum += k;
        wmSum += k * s.m;
      }
      kdeVals.push(wSum);
      nwVals.push(wSum > 1e-4 ? wmSum / wSum : 0);
    }
    const maxKde = Math.max(...kdeVals, 0.01);
    const toPath = (vals: number[], yMax: number) =>
      vals
        .map(
          (v, idx) =>
            `${idx === 0 ? "M" : "L"}${(15 + (xs[idx] / 280) * 255).toFixed(1)},${(
              155 -
              (v / yMax) * 115
            ).toFixed(1)}`
        )
        .join(" ");
    return {
      sample,
      kdePath: toPath(kdeVals, maxKde * 1.1),
      nwPath: toPath(nwVals, 44),
    };
  }, [bandwidth]);

  return (
    <div className="lab-card">
      <h3>Simulador interactivo 2 · Cuadrantes (MAUP), escala × CSR y KDE vs. Nadaraya–Watson</h3>
      <p className="kpi-note">
        Observe cómo cambia χ² cuando cambia la cuadrícula (efecto MAUP) y por qué
        KDE alcanza su máximo donde hay muchos puntos aunque sean leves, mientras
        Nadaraya–Watson sube donde las tormentas son más intensas.
      </p>

      <div className="lab-controls">
        <label className="control-field">
          <span>Patrón espacial</span>
          <select
            value={pattern}
            onChange={(e) =>
              setPattern(e.target.value as "csr" | "clustered" | "regular")
            }
          >
            <option value="clustered">Agrupado en 2 núcleos</option>
            <option value="csr">Aleatorio uniforme (CSR)</option>
            <option value="regular">Regular espaciado</option>
          </select>
        </label>
        <label className="control-field">
          <span>Partición MAUP</span>
          <select
            value={gridN}
            onChange={(e) => setGridN(Number(e.target.value) as 2 | 4 | 6)}
          >
            <option value={2}>2 × 2 (4 celdas)</option>
            <option value={4}>4 × 4 (16 celdas)</option>
            <option value={6}>6 × 6 (36 celdas)</option>
          </select>
        </label>
        <button
          type="button"
          className="btn"
          onClick={() => setSeedOffset((s) => s + 1)}
        >
          Nuevo sorteo
        </button>
        <label className="control-field">
          <span>Suavizado h ({bandwidth} km)</span>
          <input
            type="range"
            min={10}
            max={60}
            step={5}
            value={bandwidth}
            onChange={(e) => setBandwidth(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="lab-stage">
        <div>
          <svg
            viewBox="0 0 260 205"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            {counts.map((c, idx) => {
              const r = Math.floor(idx / gridN);
              const col = idx % gridN;
              const cw = 240 / gridN;
              const ch = 180 / gridN;
              const expected = 64 / (gridN * gridN);
              const rel = c / Math.max(expected, 1e-6);
              const t = Math.min(1, rel / Math.max(maxRel, 2));
              return (
                <g key={idx} transform={`translate(${10 + col * cw}, ${16 + r * ch})`}>
                  <rect
                    width={cw}
                    height={ch}
                    fill={`rgba(0, 114, 178, ${(0.08 + t * 0.58).toFixed(2)})`}
                    stroke="var(--border)"
                  />
                  <text
                    x={cw / 2}
                    y={ch / 2 + 4}
                    textAnchor="middle"
                    fontSize={gridN === 6 ? 9 : 11}
                    fontWeight={700}
                    fill="var(--ink)"
                  >
                    {c}
                  </text>
                </g>
              );
            })}
            {pts.map(([x, y], i) => (
              <circle key={i} cx={10 + x} cy={16 + y} r={2} fill="#0f172a" fillOpacity={0.55} />
            ))}
            <text x={10} y={11} fontSize={10} fontWeight={600} fill="var(--ink)">
              Conteo O_k (n = 64 · esperado E_k = {(64 / (gridN * gridN)).toFixed(1)}/celda)
            </text>
          </svg>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            VMR = {vmr.toFixed(2)} ({vmr > 1.3 ? "sobredispersión agrupada" : vmr < 0.7 ? "regular" : "cercano a azar 1,0"}) · χ² = {chi2.toFixed(1)}.
          </p>
        </div>

        <div>
          <svg
            viewBox="0 0 280 205"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            <line x1={15} x2={270} y1={155} y2={155} stroke="var(--muted)" />
            <path d={kernelSlice.kdePath} fill="none" stroke="#0072b2" strokeWidth={2.4} />
            <path d={kernelSlice.nwPath} fill="none" stroke="#d55e00" strokeWidth={2.4} strokeDasharray="5 3" />
            {kernelSlice.sample.map((s, idx) => (
              <circle
                key={idx}
                cx={15 + (s.x / 280) * 255}
                cy={155}
                r={s.m > 20 ? 4.5 : 3.2}
                fill={s.m > 20 ? "#d55e00" : "#0072b2"}
              />
            ))}
            <text x={12} y={16} fontSize={10} fontWeight={600} fill="#0072b2">
              — KDE (pico a la izq.: 5 eventos leves)
            </text>
            <text x={12} y={30} fontSize={10} fontWeight={600} fill="#d55e00">
              - - Nadaraya–Watson (pico a la der.: 2 eventos de 37 mm/h)
            </text>
            <text x={140} y={182} textAnchor="middle" fontSize={10} fill="var(--muted)">
              Posición espacial x (h = {bandwidth} km)
            </text>
          </svg>
          <p className="kpi-note" style={{ marginBlockStart: "0.35rem" }}>
            Aumentar h une focos vecinos en una curva suave; reducir h aísla picos locales.
          </p>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.25rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", height: 2.5 }} /><span>KDE espacial λ(s)</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "2.2px dashed #d55e00" }} /><span>Nadaraya–Watson M̂(s)</span></span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================== *
 * CAPÍTULO 3 · Simulador animado de distancia d, G(d), F(d) y razón R (NN)    *
 * ========================================================================== */
export function Cap3DistanceRipleyLab() {
  const [preset, setPreset] = useState<"clustered" | "csr" | "regular">(
    "clustered"
  );
  const [radiusD, setRadiusD] = useState(14);
  const [playing, setPlaying] = useState(false);

  const data = useMemo(() => {
    const rng = seededRng(303);
    const pts: Array<[number, number]> = [];
    if (preset === "clustered") {
      const hubs: Array<[number, number]> = [
        [68, 70],
        [185, 130],
        [110, 145],
      ];
      for (let i = 0; i < 24; i++) {
        const h = hubs[i % hubs.length];
        pts.push([h[0] + (rng() - 0.5) * 32, h[1] + (rng() - 0.5) * 30]);
      }
    } else if (preset === "csr") {
      for (let i = 0; i < 24; i++) {
        pts.push([20 + rng() * 220, 20 + rng() * 155]);
      }
    } else {
      for (let r = 0; r < 4; r++) {
        for (let c = 0; c < 6; c++) {
          pts.push([30 + c * 38 + (rng() - 0.5) * 5, 30 + r * 42 + (rng() - 0.5) * 5]);
        }
      }
    }
    const probes: Array<[number, number]> = [];
    for (let i = 0; i < 24; i++) {
      probes.push([20 + rng() * 220, 20 + rng() * 155]);
    }
    const nnDists = pts.map((p, idx) => {
      let best = Infinity;
      for (let j = 0; j < pts.length; j++) {
        if (idx === j) continue;
        const d = Math.hypot(p[0] - pts[j][0], p[1] - pts[j][1]);
        if (d < best) best = d;
      }
      return best;
    });
    const fDists = probes.map((pr) => {
      let best = Infinity;
      for (const p of pts) {
        const d = Math.hypot(pr[0] - p[0], pr[1] - p[1]);
        if (d < best) best = d;
      }
      return best;
    });
    const meanD1 = nnDists.reduce((a, b) => a + b, 0) / pts.length;
    const area = 220 * 155;
    const lam = pts.length / area;
    const expD1 = 0.5 / Math.sqrt(lam);
    const se = 0.26136 / Math.sqrt(pts.length * lam);
    const rRatio = meanD1 / expD1;
    const zScore = (meanD1 - expD1) / se;

    const support = Array.from({ length: 45 }, (_, i) => i * 1.2);
    const gCurve = support.map(
      (d) => nnDists.filter((x) => x <= d).length / nnDists.length
    );
    const fCurve = support.map(
      (d) => fDists.filter((x) => x <= d).length / fDists.length
    );
    const theoCurve = support.map((d) => 1 - Math.exp(-lam * Math.PI * d * d));

    return {
      pts,
      probes,
      nnDists,
      fDists,
      rRatio,
      zScore,
      support,
      gCurve,
      fCurve,
      theoCurve,
    };
  }, [preset]);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setRadiusD((prev) => (prev >= 50 ? 2 : prev + 1.5));
    }, 120);
    return () => window.clearInterval(timer);
  }, [playing]);

  const gNow = data.nnDists.filter((x) => x <= radiusD).length / data.nnDists.length;
  const fNow = data.fDists.filter((x) => x <= radiusD).length / data.fDists.length;

  const toLine = (vals: number[]) =>
    vals
      .map(
        (v, i) =>
          `${i === 0 ? "M" : "L"}${(35 + (data.support[i] / 52.8) * 230).toFixed(1)},${(
            165 -
            v * 135
          ).toFixed(1)}`
      )
      .join(" ");

  return (
    <div className="lab-card">
      <h3>Simulador interactivo 3 · Por qué G(d) sube rápido y F(d) se rezaga cuando hay agrupamiento</h3>
      <p className="kpi-note">
        Anime el radio d para ver crecer simultáneamente los discos alrededor de los
        eventos (G) y alrededor de puntos al azar del fondo vacío (F).
      </p>

      <div className="lab-controls">
        <label className="control-field">
          <span>Tipo de patrón</span>
          <select
            value={preset}
            onChange={(e) =>
              setPreset(e.target.value as "clustered" | "csr" | "regular")
            }
          >
            <option value="clustered">Agrupado (como las tormentas)</option>
            <option value="csr">Aleatorio uniforme (CSR)</option>
            <option value="regular">Disperso / regular</option>
          </select>
        </label>
        <label className="control-field">
          <span>Radio d = {radiusD.toFixed(1)} u</span>
          <input
            type="range"
            min={2}
            max={50}
            step={1}
            value={radiusD}
            onChange={(e) => {
              setPlaying(false);
              setRadiusD(Number(e.target.value));
            }}
          />
        </label>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => setPlaying((p) => !p)}
        >
          {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
          <span>{playing ? "Pausar" : "Animar radio d"}</span>
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            setPlaying(false);
            setRadiusD(8);
          }}
        >
          <RotateCcw size={14} aria-hidden="true" />
          <span>Reiniciar</span>
        </button>
      </div>

      <div className="lab-stage">
        <div>
          <svg
            viewBox="0 0 260 195"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            {data.pts.map(([x, y], i) => {
              const hit = data.nnDists[i] <= radiusD;
              return (
                <g key={`p-${i}`}>
                  <circle
                    cx={x}
                    cy={y}
                    r={radiusD}
                    fill={hit ? "#0072b2" : "transparent"}
                    fillOpacity={0.07}
                    stroke="#0072b2"
                    strokeOpacity={hit ? 0.55 : 0.16}
                    strokeWidth={0.9}
                  />
                  <circle cx={x} cy={y} r={3.2} fill={hit ? "#ef4444" : "#1f77b4"} />
                </g>
              );
            })}
            {data.probes.slice(0, 12).map(([x, y], i) => {
              const hit = data.fDists[i] <= radiusD;
              return (
                <g key={`q-${i}`}>
                  <circle
                    cx={x}
                    cy={y}
                    r={radiusD}
                    fill="none"
                    stroke="#f97316"
                    strokeDasharray="3 2"
                    strokeOpacity={hit ? 0.65 : 0.2}
                    strokeWidth={0.9}
                  />
                  <text
                    x={x}
                    y={y + 3.5}
                    textAnchor="middle"
                    fontSize={11}
                    fontWeight={700}
                    fill="#f97316"
                  >
                    +
                  </text>
                </g>
              );
            })}
            <text x={8} y={13} fontSize={9.5} fontWeight={600} fill="var(--ink)">
              Puntos (azul/rojo = G) y cruces al azar (+ naranja = F)
            </text>
          </svg>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            Clark–Evans R = {data.rRatio.toFixed(3)} · z = {data.zScore.toFixed(2)} (
            {data.zScore < -1.65
              ? "Agrupado"
              : data.zScore > 1.65
                ? "Disperso"
                : "Aleatorio CSR"}
            ).
          </p>
        </div>

        <div>
          <svg
            viewBox="0 0 280 195"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            <line x1={35} x2={265} y1={165} y2={165} stroke="var(--muted)" />
            <line x1={35} x2={35} y1={25} y2={165} stroke="var(--muted)" />
            <path d={toLine(data.theoCurve)} fill="none" stroke="#06b6d4" strokeWidth={2} strokeDasharray="5 3" />
            <path d={toLine(data.gCurve)} fill="none" stroke="#ef4444" strokeWidth={2.3} />
            <path d={toLine(data.fCurve)} fill="none" stroke="#f97316" strokeWidth={2.3} />
            <line
              x1={35 + (radiusD / 52.8) * 230}
              x2={35 + (radiusD / 52.8) * 230}
              y1={25}
              y2={165}
              stroke="var(--accent)"
              strokeDasharray="3 3"
            />
            <text x={42} y={20} fontSize={9.5} fontWeight={700} fill="#ef4444">
              — G(d) = {(gNow * 100).toFixed(0)} %
            </text>
            <text x={120} y={20} fontSize={9.5} fontWeight={700} fill="#f97316">
              — F(d) = {(fNow * 100).toFixed(0)} %
            </text>
            <text x={198} y={20} fontSize={9.5} fontWeight={700} fill="#06b6d4">
              - - CSR
            </text>
            <text x={150} y={185} textAnchor="middle" fontSize={10} fill="var(--muted)">
              Distancia d (actual: {radiusD.toFixed(1)} u)
            </text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.3rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#ef4444", height: 2.5 }} /><span>G(d) vecino más cercano</span></span>
            <span className="chart-legend-item"><i style={{ background: "#f97316", height: 2.5 }} /><span>F(d) espacio vacío</span></span>
            <span className="chart-legend-item"><i style={{ background: "transparent", height: 0, borderTop: "2px dashed #06b6d4" }} /><span>Teórica CSR</span></span>
          </div>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            A d = {radiusD.toFixed(0)} u: {(gNow * 100).toFixed(0)} % de eventos ya tocó un
            vecino (G), mientras {(fNow * 100).toFixed(0)} % de sitios al azar encontró evento (F).
          </p>
        </div>
      </div>
    </div>
  );
}

/* ========================================================================== *
 * CAPÍTULO 4 · Laboratorio paso a paso estilo #/10/37 (núcleo, borde, ruido) *
 * ========================================================================== */
export function Cap4DbscanTheoryLab() {
  const [preset, setPreset] = useState<"arcs" | "rings" | "blobs">("arcs");
  const [eps, setEps] = useState(20);
  const [minPts, setMinPts] = useState(4);
  const [playing, setPlaying] = useState(false);
  const [stepIdx, setStepIdx] = useState<number>(9999);

  const points: DbscanInputPoint[] = useMemo(() => {
    const rng = seededRng(404);
    const pts: DbscanInputPoint[] = [];
    if (preset === "arcs") {
      // Classic top crescent + bottom crescent + isolated noise
      for (let i = 0; i < 42; i++) {
        const a = Math.PI * (0.08 + (0.84 * i) / 41);
        pts.push({
          x: 150 + Math.cos(a) * 85 + (rng() - 0.5) * 12,
          y: 125 - Math.sin(a) * 75 + (rng() - 0.5) * 12,
        });
      }
      for (let i = 0; i < 42; i++) {
        const a = Math.PI * (0.08 + (0.84 * i) / 41);
        pts.push({
          x: 205 + Math.cos(a) * 75 + (rng() - 0.5) * 12,
          y: 115 + Math.sin(a) * 70 + (rng() - 0.5) * 12,
        });
      }
      for (let k = 0; k < 14; k++) {
        pts.push({ x: 25 + rng() * 270, y: 20 + rng() * 195 });
      }
    } else if (preset === "rings") {
      for (let i = 0; i < 60; i++) {
        const a = (2 * Math.PI * i) / 60;
        pts.push({
          x: 160 + Math.cos(a) * 86 + (rng() - 0.5) * 9,
          y: 115 + Math.sin(a) * 76 + (rng() - 0.5) * 9,
        });
      }
      for (let i = 0; i < 32; i++) {
        const a = (2 * Math.PI * i) / 32;
        pts.push({
          x: 160 + Math.cos(a) * 34 + (rng() - 0.5) * 8,
          y: 115 + Math.sin(a) * 30 + (rng() - 0.5) * 8,
        });
      }
      for (let k = 0; k < 10; k++) {
        pts.push({ x: 30 + rng() * 260, y: 20 + rng() * 190 });
      }
    } else {
      const hubs: Array<[number, number, number]> = [
        [85, 70, 32],
        [225, 80, 28],
        [155, 165, 24],
      ];
      for (const [cx, cy, cnt] of hubs) {
        for (let i = 0; i < cnt; i++) {
          pts.push({
            x: cx + (rng() - 0.5) * 44,
            y: cy + (rng() - 0.5) * 40,
          });
        }
      }
      for (let k = 0; k < 16; k++) {
        pts.push({ x: 25 + rng() * 270, y: 20 + rng() * 195 });
      }
    }
    return pts;
  }, [preset]);

  const trace = useMemo(
    () => runDbscanWithTrace(points, eps, minPts, 60),
    [points, eps, minPts]
  );

  const totalFrames = trace.frames.length;
  const clampedStep = Math.min(stepIdx, totalFrames);

  useEffect(() => {
    setStepIdx(totalFrames);
    setPlaying(false);
  }, [totalFrames]);

  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setStepIdx((prev) => {
        if (prev >= totalFrames) {
          setPlaying(false);
          return totalFrames;
        }
        return prev + 1;
      });
    }, 180);
    return () => window.clearInterval(id);
  }, [playing, totalFrames]);

  const snapshot = useMemo(() => {
    const states = new Array<"unvisited" | "noise" | "core" | "border">(
      points.length
    ).fill("unvisited");
    const clusters = new Int32Array(points.length).fill(-2);
    for (let f = 0; f < clampedStep; f++) {
      const fr = trace.frames[f];
      if (!fr) break;
      for (const item of fr.newlyAssigned) {
        states[item.idx] = item.role;
        clusters[item.idx] = item.cluster;
      }
    }
    const activeFrame =
      clampedStep > 0 && clampedStep <= totalFrames
        ? trace.frames[clampedStep - 1]
        : null;
    return { states, clusters, activeFrame };
  }, [points.length, trace.frames, clampedStep, totalFrames]);

  return (
    <div className="lab-card">
      <h3>Simulador interactivo 4 · Mecánica paso a paso de DBSCAN (estilo diapositiva #/10/37)</h3>
      <p className="kpi-note">
        Pulse Reproducir para ver cómo cada punto núcleo abre su círculo de radio ε y
        propaga la agrupación en cadena sin suponer círculos ni formas rígidas.
      </p>

      <div className="lab-controls">
        <label className="control-field">
          <span>Escenario geométrico</span>
          <select
            value={preset}
            onChange={(e) =>
              setPreset(e.target.value as "arcs" | "rings" | "blobs")
            }
          >
            <option value="arcs">Dos arcos entrelazados + ruido</option>
            <option value="rings">Anillos concéntricos + ruido</option>
            <option value="blobs">Tres núcleos + fondo disperso</option>
          </select>
        </label>
        <label className="control-field">
          <span>Radio ε ({eps} u)</span>
          <input
            type="range"
            min={10}
            max={40}
            value={eps}
            onChange={(e) => setEps(Number(e.target.value))}
          />
        </label>
        <label className="control-field">
          <span>Mínimo vecinos minPts ({minPts})</span>
          <input
            type="range"
            min={3}
            max={8}
            value={minPts}
            onChange={(e) => setMinPts(Number(e.target.value))}
          />
        </label>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => {
            if (clampedStep >= totalFrames) {
              setStepIdx(0);
              setPlaying(true);
            } else {
              setPlaying((p) => !p);
            }
          }}
        >
          {playing ? <Pause size={14} aria-hidden="true" /> : <Play size={14} aria-hidden="true" />}
          <span>{playing ? "Pausar" : "Reproducir"}</span>
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            setPlaying(false);
            setStepIdx((s) => Math.min(totalFrames, s + 1));
          }}
        >
          <SkipForward size={14} aria-hidden="true" />
          <span>Paso</span>
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            setPlaying(false);
            setStepIdx(0);
          }}
        >
          <RotateCcw size={14} aria-hidden="true" />
          <span>Reiniciar</span>
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            setPlaying(false);
            setStepIdx(totalFrames);
          }}
        >
          <Zap size={14} aria-hidden="true" />
          <span>Resultado final</span>
        </button>
      </div>

      <svg
        viewBox="0 0 320 230"
        style={{
          width: "100%",
          maxInlineSize: "680px",
          height: "auto",
          display: "block",
          background: "var(--surface-alt)",
          borderRadius: "var(--radius-sm)",
          border: "1px solid var(--border)",
        }}
      >
        {(snapshot.activeFrame?.frontierCores ?? []).map((fc, i) => {
          const col = LAB_COLORS[Math.abs(fc.cluster) % LAB_COLORS.length];
          return (
            <circle
              key={`fc-${i}`}
              cx={fc.x}
              cy={fc.y}
              r={eps}
              fill={col}
              fillOpacity={0.18}
              stroke={col}
              strokeWidth={1.4}
            />
          );
        })}
        {points.map((pt, idx) => {
          const st = snapshot.states[idx];
          const cid = snapshot.clusters[idx];
          if (st === "unvisited") {
            return (
              <circle
                key={idx}
                cx={pt.x}
                cy={pt.y}
                r={3}
                fill="none"
                stroke="#94a3b8"
                strokeWidth={1.2}
              />
            );
          }
          if (st === "noise" || cid < 0) {
            return (
              <circle
                key={idx}
                cx={pt.x}
                cy={pt.y}
                r={2.8}
                fill="#94a3b8"
                fillOpacity={0.75}
              />
            );
          }
          const col = LAB_COLORS[Math.abs(cid) % LAB_COLORS.length];
          return (
            <circle
              key={idx}
              cx={pt.x}
              cy={pt.y}
              r={st === "core" ? 3.8 : 3.1}
              fill={st === "core" ? col : "#ffffff"}
              stroke={col}
              strokeWidth={st === "core" ? 1 : 2}
            />
          );
        })}
      </svg>

      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item"><i style={{ background: "#0072b2", borderRadius: 999, width: 8, height: 8 }} /><span>Núcleo (relleno)</span></span>
        <span className="chart-legend-item"><i style={{ background: "#ffffff", border: "2px solid #0072b2", borderRadius: 999, width: 8, height: 8 }} /><span>Borde (aro)</span></span>
        <span className="chart-legend-item"><i style={{ background: "#94a3b8", borderRadius: 999, width: 8, height: 8 }} /><span>Ruido (−1)</span></span>
        <span className="chart-legend-item"><i style={{ background: "transparent", border: "1.5px solid #94a3b8", borderRadius: 999, width: 8, height: 8 }} /><span>Sin visitar</span></span>
      </div>

      <div className="dbscan-stat-pills tnum">
        <span className="badge-pill">
          Paso {clampedStep} / {totalFrames}
        </span>
        <span className="badge-pill">Clústeres totales: {trace.nClusters}</span>
        <span className="badge-pill">Núcleos (relleno): {trace.nCore}</span>
        <span className="badge-pill">Borde (aro): {trace.nBorder}</span>
        <span className="badge-pill">Ruido (−1, gris): {trace.nNoise}</span>
      </div>
      <p className="kpi-note" style={{ marginBlockStart: "0.4rem" }}>
        {snapshot.activeFrame?.phaseNote ??
          "Listo para animar: pulse Reproducir o Paso para seguir cada expansión ε."}
      </p>
    </div>
  );
}

/* ========================================================================== *
 * CAPÍTULO 5 · Simulador de K-Means y compromiso Atributos vs. Espacio KNN   *
 * ========================================================================== */
export function Cap5RegionalizationLab() {
  const [nGroups, setNGroups] = useState<2 | 3>(3);
  const [mode, setMode] = useState<"free" | "knn">("knn");
  const [knnK, setKnnK] = useState(4);
  const [iterStep, setIterStep] = useState(4);

  const sim = useMemo(() => {
    const rng = seededRng(505);
    // 30 synthetic storm points across West, Center, East with distinct rain attributes
    const pts: Array<{ x: number; y: number; rain: number; area: number }> = [];
    for (let i = 0; i < 30; i++) {
      const zone = i % 3;
      const x = zone === 0 ? 55 + rng() * 55 : zone === 1 ? 125 + rng() * 50 : 195 + rng() * 55;
      const y = 35 + rng() * 140;
      // Intentionally give similar extreme rain both in West and East so unconstrained groups split spatially
      const rain = zone === 1 ? 10 + rng() * 8 : i % 2 === 0 ? 32 + rng() * 10 : 14 + rng() * 8;
      const area = zone === 1 ? 4 + rng() * 4 : i % 2 === 0 ? 11 + rng() * 5 : 5 + rng() * 4;
      pts.push({ x, y, rain, area });
    }

    // Run simple K-Means iterations on attributes only (when mode==="free") or blended/spatial-KNN when mode==="knn"
    let centroids = Array.from({ length: nGroups }, (_, k) => {
      const p = pts[(k * 9) % pts.length];
      return { x: p.x, y: p.y, rain: p.rain, area: p.area };
    });
    const labels = new Array<number>(pts.length).fill(0);

    for (let it = 0; it <= iterStep; it++) {
      for (let i = 0; i < pts.length; i++) {
        let bestK = 0;
        let bestD = Infinity;
        for (let k = 0; k < nGroups; k++) {
          const dAttr =
            ((pts[i].rain - centroids[k].rain) / 12) ** 2 +
            ((pts[i].area - centroids[k].area) / 4) ** 2;
          const dSpace =
            ((pts[i].x - centroids[k].x) / 60) ** 2 +
            ((pts[i].y - centroids[k].y) / 60) ** 2;
          const score = mode === "free" ? dAttr : 0.25 * dAttr + 1.8 * dSpace;
          if (score < bestD) {
            bestD = score;
            bestK = k;
          }
        }
        labels[i] = bestK;
      }
      centroids = centroids.map((old, k) => {
        const mem = pts.filter((_, i) => labels[i] === k);
        if (!mem.length) return old;
        return {
          x: mem.reduce((a, p) => a + p.x, 0) / mem.length,
          y: mem.reduce((a, p) => a + p.y, 0) / mem.length,
          rain: mem.reduce((a, p) => a + p.rain, 0) / mem.length,
          area: mem.reduce((a, p) => a + p.area, 0) / mem.length,
        };
      });
    }

    // Spatial KNN edges for visual intuition
    const edges: Array<[number, number]> = [];
    if (mode === "knn") {
      for (let i = 0; i < pts.length; i++) {
        const dists = pts
          .map((q, j) => ({
            j,
            d: i === j ? Infinity : Math.hypot(pts[i].x - q.x, pts[i].y - q.y),
          }))
          .sort((a, b) => a.d - b.d)
          .slice(0, knnK);
        for (const nb of dists) edges.push([i, nb.j]);
      }
    }

    // Compute mean spatial dispersion Rs and attribute WCSS
    let rsSum = 0;
    let validG = 0;
    let wcssAttr = 0;
    for (let k = 0; k < nGroups; k++) {
      const mem = pts.filter((_, i) => labels[i] === k);
      if (!mem.length) continue;
      validG += 1;
      const cx = mem.reduce((a, p) => a + p.x, 0) / mem.length;
      const cy = mem.reduce((a, p) => a + p.y, 0) / mem.length;
      const mr = mem.reduce((a, p) => a + p.rain, 0) / mem.length;
      const rs = Math.sqrt(
        mem.reduce((a, p) => a + (p.x - cx) ** 2 + (p.y - cy) ** 2, 0) /
          mem.length
      );
      rsSum += rs;
      wcssAttr += mem.reduce((a, p) => a + (p.rain - mr) ** 2, 0);
    }

    return {
      pts,
      labels,
      centroids,
      edges,
      meanRs: rsSum / Math.max(1, validG),
      wcssAttr,
    };
  }, [nGroups, mode, knnK, iterStep]);

  return (
    <div className="lab-card">
      <h3>Simulador interactivo 5 · Por qué la regionalización KNN compacta el mapa</h3>
      <p className="kpi-note">
        Compare agrupar solo por atributos físicos frente a restringir las uniones a
        los vecinos más próximos en el espacio.
      </p>

      <div className="lab-controls">
        <label className="control-field">
          <span>Enfoque de agrupamiento</span>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value as "free" | "knn")}
          >
            <option value="knn">Con vecindad espacial KNN</option>
            <option value="free">Solo marcas (sin mapa)</option>
          </select>
        </label>
        <label className="control-field">
          <span>Grupos K ({nGroups})</span>
          <select
            value={nGroups}
            onChange={(e) => setNGroups(Number(e.target.value) as 2 | 3)}
          >
            <option value={2}>K = 2</option>
            <option value={3}>K = 3</option>
          </select>
        </label>
        {mode === "knn" ? (
          <label className="control-field">
            <span>Vecinos KNN (k = {knnK})</span>
            <input
              type="range"
              min={2}
              max={8}
              value={knnK}
              onChange={(e) => setKnnK(Number(e.target.value))}
            />
          </label>
        ) : null}
        <label className="control-field">
          <span>Iteración centroides ({iterStep})</span>
          <input
            type="range"
            min={0}
            max={6}
            value={iterStep}
            onChange={(e) => setIterStep(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="lab-stage">
        <div>
          <svg
            viewBox="0 0 280 195"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            {sim.edges.map(([i, j], idx) => (
              <line
                key={idx}
                x1={sim.pts[i].x}
                y1={sim.pts[i].y}
                x2={sim.pts[j].x}
                y2={sim.pts[j].y}
                stroke="var(--muted)"
                strokeOpacity={0.25}
              />
            ))}
            {sim.pts.map((p, i) => (
              <circle
                key={i}
                cx={p.x}
                cy={p.y}
                r={4.2}
                fill={LAB_COLORS[sim.labels[i] % LAB_COLORS.length]}
                stroke="#fff"
                strokeWidth={1}
              />
            ))}
            {sim.centroids.map((c, k) => (
              <polygon
                key={k}
                points={`${c.x},${c.y - 6} ${c.x + 6},${c.y} ${c.x},${c.y + 6} ${c.x - 6},${c.y}`}
                fill={LAB_COLORS[k % LAB_COLORS.length]}
                stroke="#0f172a"
                strokeWidth={1.6}
              />
            ))}
            <text x={10} y={16} fontSize={10} fontWeight={600} fill="var(--ink)">
              Mapa geográfico ({mode === "knn" ? `con red KNN(${knnK})` : "sin vecindad"})
            </text>
          </svg>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            Dispersión espacial intrarregión R̄_s = {sim.meanRs.toFixed(1)} u (menor = regiones más compactas).
          </p>
        </div>

        <div>
          <svg
            viewBox="0 0 280 195"
            style={{
              width: "100%",
              height: "auto",
              background: "var(--surface-alt)",
              borderRadius: "var(--radius-sm)",
              border: "1px solid var(--border)",
            }}
          >
            <line x1={32} x2={265} y1={165} y2={165} stroke="var(--muted)" />
            <line x1={32} x2={32} y1={22} y2={165} stroke="var(--muted)" />
            {sim.pts.map((p, i) => (
              <circle
                key={i}
                cx={36 + ((p.rain - 8) / 38) * 220}
                cy={160 - ((p.area - 3) / 15) * 130}
                r={4.2}
                fill={LAB_COLORS[sim.labels[i] % LAB_COLORS.length]}
                stroke="#fff"
                strokeWidth={1}
              />
            ))}
            <text x={12} y={15} fontSize={10} fontWeight={600} fill="var(--ink)">
              Espacio de atributos físicos (lluvia vs. área nubosa)
            </text>
            <text x={148} y={185} textAnchor="middle" fontSize={10} fill="var(--muted)">
              Lluvia máxima (mm/h)
            </text>
          </svg>
          <div className="chart-legend-row" style={{ marginBlockStart: "0.3rem" }}>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", borderRadius: 999, width: 8, height: 8 }} /><span>Eventos agrupados por región</span></span>
            <span className="chart-legend-item"><i style={{ background: "var(--muted)", height: 1.5 }} /><span>Enlaces vecindad KNN</span></span>
            <span className="chart-legend-item"><i style={{ background: "#0072b2", border: "1.5px solid #0f172a", transform: "rotate(45deg)", width: 8, height: 8 }} /><span>Centroide</span></span>
          </div>
          <p className="kpi-note tnum" style={{ marginBlockStart: "0.35rem" }}>
            Inercia en atributos (WCSS lluvia) = {sim.wcssAttr.toFixed(0)} (menor = mayor pureza física).
          </p>
        </div>
      </div>
    </div>
  );
}
