import { useId, useMemo } from "react";
import type { NearestNeighborRow } from "../../types/api";

interface NearestNeighborBellChartProps {
  title: string;
  row: NearestNeighborRow | null;
  edgeMode?: "donnelly" | "naive" | "mc";
}

function normalPdf(z: number): number {
  return Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
}

export function NearestNeighborBellChart({
  title,
  row,
  edgeMode = "donnelly",
}: NearestNeighborBellChartProps) {
  const titleId = useId();
  const w = 580;
  const h = 330;
  const pad = { top: 28, right: 24, bottom: 72, left: 48 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const zMin = -4.2;
  const zMax = 4.2;
  const yMax = 0.43;

  const sx = (z: number) => pad.left + ((z - zMin) / (zMax - zMin)) * pw;
  const sy = (y: number) => pad.top + ph - (y / yMax) * ph;

  const { fullCurvePath, leftTailPath, rightTailPath, midBandPath } = useMemo(() => {
    const buildPath = (a: number, b: number, fillToZero: boolean) => {
      const steps = 64;
      const pts: string[] = [];
      for (let i = 0; i <= steps; i++) {
        const z = a + ((b - a) * i) / steps;
        pts.push(`${i === 0 ? "M" : "L"}${sx(z).toFixed(2)},${sy(normalPdf(z)).toFixed(2)}`);
      }
      if (fillToZero) {
        pts.push(`L${sx(b).toFixed(2)},${sy(0).toFixed(2)}`);
        pts.push(`L${sx(a).toFixed(2)},${sy(0).toFixed(2)} Z`);
      }
      return pts.join(" ");
    };
    return {
      fullCurvePath: buildPath(zMin, zMax, false),
      leftTailPath: buildPath(zMin, -1.65, true),
      midBandPath: buildPath(-1.65, 1.65, true),
      rightTailPath: buildPath(1.65, zMax, true),
    };
  }, []);

  const useMc = Boolean(
    row && edgeMode === "mc" && typeof row.mc_mean_d1_km === "number"
  );

  const mcBins = useMemo(() => {
    if (
      !row ||
      !useMc ||
      !row.mc_d1_samples?.length ||
      typeof row.mc_mean_d1_km !== "number" ||
      typeof row.mc_sd_d1_km !== "number" ||
      row.mc_sd_d1_km <= 0
    ) {
      return [] as Array<{ x0: number; x1: number; density: number }>;
    }
    const zSamples = row.mc_d1_samples.map(
      (d) => (d - (row.mc_mean_d1_km as number)) / (row.mc_sd_d1_km as number)
    );
    const nBins = 18;
    const lo = -3.6;
    const hi = 3.6;
    const binW = (hi - lo) / nBins;
    const counts = new Array<number>(nBins).fill(0);
    for (const z of zSamples) {
      const idx = Math.floor((z - lo) / binW);
      if (idx >= 0 && idx < nBins) counts[idx] += 1;
    }
    const tot = zSamples.length;
    return counts.map((c, i) => ({
      x0: lo + i * binW,
      x1: lo + (i + 1) * binW,
      density: c / (tot * binW),
    }));
  }, [useMc, row]);

  if (!row) {
    return (
      <div className="card">
        <h3>{title}</h3>
        <p className="kpi-note">Cargando diagnóstico de vecino más cercano...</p>
      </div>
    );
  }

  const useNaive =
    edgeMode === "naive" && typeof row.clark_evans_R_naive === "number";
  const obsR = useNaive
    ? row.clark_evans_R_naive
    : useMc
      ? (row.mc_R ?? row.clark_evans_R)
      : row.clark_evans_R;
  const obsZ = useNaive
    ? (row.clark_evans_z_naive ?? row.clark_evans_z)
    : useMc
      ? (row.mc_z ?? row.clark_evans_z)
      : row.clark_evans_z;
  const expD1 = useNaive
    ? row.expected_d1_naive_km
    : useMc
      ? (row.mc_mean_d1_km ?? row.expected_d1_donnelly_km)
      : row.expected_d1_donnelly_km;
  const pVal = useNaive
    ? (row.clark_evans_p_naive ?? row.clark_evans_p)
    : useMc
      ? (row.mc_p_value ?? row.clark_evans_p)
      : row.clark_evans_p;

  const isClustered = obsZ < -1.65;
  const isDispersed = obsZ > 1.65;
  const classification = isClustered
    ? "Agrupado (Clustered)"
    : isDispersed
      ? "Disperso (Uniforme)"
      : "Aleatorio (CSR)";

  const zClamped = Math.max(zMin + 0.14, Math.min(zMax - 0.14, obsZ));
  const offScaleLeft = obsZ < zMin + 0.14;
  const offScaleRight = obsZ > zMax - 0.14;
  const zPx = sx(zClamped);
  const critLines = [-2.58, -1.96, -1.65, 1.65, 1.96, 2.58];

  return (
    <div className="card">
      <h3>{title}</h3>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}
      >
        <title id={titleId}>
          Distribución normal estandarizada de Clark–Evans (z = {obsZ.toFixed(2)})
        </title>

        {/* Left tail (Clustered), Middle (Random), Right tail (Dispersed) */}
        <path d={leftTailPath} fill="#0072b2" fillOpacity={0.28} />
        <path d={midBandPath} fill="#94a3b8" fillOpacity={0.18} />
        <path d={rightTailPath} fill="#d55e00" fillOpacity={0.25} />

        {/* Empirical Monte Carlo CSR histogram overlay when mc mode is active */}
        {mcBins.map((b, i) =>
          b.density > 0 ? (
            <rect
              key={i}
              x={sx(b.x0)}
              y={sy(Math.min(yMax, b.density))}
              width={Math.max(1, sx(b.x1) - sx(b.x0) - 1)}
              height={Math.max(0, sy(0) - sy(Math.min(yMax, b.density)))}
              fill="#06b6d4"
              fillOpacity={0.42}
              stroke="#0891b2"
              strokeWidth={0.7}
            />
          ) : null
        )}

        {/* Critical z threshold verticals */}
        {critLines.map((cz) => {
          const isMid = Math.abs(Math.abs(cz) - 1.96) < 0.01;
          return (
            <g key={cz}>
              <line
                x1={sx(cz)}
                x2={sx(cz)}
                y1={pad.top + 8}
                y2={sy(0)}
                stroke="var(--border)"
                strokeDasharray="3 3"
                strokeWidth={1.1}
              />
              <text
                x={sx(cz)}
                y={sy(0) + (isMid ? 25 : 13)}
                textAnchor="middle"
                fontSize={9}
                fontFamily="var(--font-mono)"
                fill="var(--muted)"
              >
                {cz > 0 ? `+${cz.toFixed(2)}` : cz.toFixed(2)}
              </text>
            </g>
          );
        })}

        {/* Mean zero vertical */}
        <line
          x1={sx(0)}
          x2={sx(0)}
          y1={pad.top}
          y2={sy(0)}
          stroke="var(--muted)"
          strokeWidth={1.2}
        />
        <text
          x={sx(0)}
          y={sy(0) + 14}
          textAnchor="middle"
          fontSize={9.5}
          fontWeight={700}
          fill="var(--ink)"
        >
          0 (CSR)
        </text>

        {/* Bell curve outline */}
        <path d={fullCurvePath} fill="none" stroke="var(--ink)" strokeWidth={2.2} />

        {/* Y-axis ticks & grid */}
        {[0, 0.1, 0.2, 0.3, 0.4].map((yv) => (
          <g key={yv}>
            <line
              x1={pad.left}
              x2={w - pad.right}
              y1={sy(yv)}
              y2={sy(yv)}
              stroke="var(--border)"
              strokeDasharray="3 3"
              strokeOpacity={0.7}
            />
            <text
              x={pad.left - 6}
              y={sy(yv) + 3.5}
              textAnchor="end"
              fontSize={9.5}
              fontFamily="var(--font-mono)"
              fill="var(--muted)"
            >
              {yv.toFixed(1)}
            </text>
          </g>
        ))}
        <line
          x1={pad.left}
          x2={pad.left}
          y1={pad.top}
          y2={sy(0)}
          stroke="var(--ink)"
          strokeWidth={1}
        />
        <text
          x={14}
          y={pad.top + ph / 2}
          textAnchor="middle"
          fontSize={10.5}
          fill="var(--muted)"
          transform={`rotate(-90 14 ${pad.top + ph / 2})`}
        >
          Densidad N(0,1)
        </text>

        {/* Baseline axis */}
        <line
          x1={pad.left}
          x2={w - pad.right}
          y1={sy(0)}
          y2={sy(0)}
          stroke="var(--ink)"
          strokeWidth={1.2}
        />

        {/* Observed z indicator */}
        <line
          x1={zPx}
          x2={zPx}
          y1={pad.top + 22}
          y2={sy(0)}
          stroke={isClustered ? "#0072b2" : isDispersed ? "#d55e00" : "#009e73"}
          strokeWidth={2.5}
          strokeDasharray="4 2"
        />
        <circle
          cx={zPx}
          cy={sy(0)}
          r={5.5}
          fill={isClustered ? "#0072b2" : isDispersed ? "#d55e00" : "#009e73"}
          stroke="#ffffff"
          strokeWidth={1.6}
        />
        <rect
          x={offScaleLeft ? pad.left + 2 : offScaleRight ? w - pad.right - 156 : Math.max(pad.left + 2, Math.min(w - pad.right - 156, zPx - 76))}
          y={pad.top + 2}
          width={154}
          height={22}
          rx={4}
          fill={isClustered ? "#0072b2" : isDispersed ? "#d55e00" : "#009e73"}
        />
        <text
          x={(offScaleLeft ? pad.left + 2 : offScaleRight ? w - pad.right - 156 : Math.max(pad.left + 2, Math.min(w - pad.right - 156, zPx - 76))) + 77}
          y={pad.top + 17}
          textAnchor="middle"
          fontSize={11}
          fontWeight={700}
          fill="#ffffff"
          fontFamily="var(--font-mono)"
        >
          {offScaleLeft ? `◀ z = ${obsZ.toFixed(1)}` : offScaleRight ? `z = ${obsZ.toFixed(1)} ▶` : `z = ${obsZ.toFixed(2)}`}
        </text>

        {/* Bottom Regime Labels matching #/10/27 */}
        <text
          x={sx(-2.95)}
          y={sy(0) + 42}
          textAnchor="middle"
          fontSize={11}
          fontWeight={700}
          fill="#0072b2"
        >
          Agrupado (z &lt; −1,65)
        </text>
        <text
          x={sx(0)}
          y={sy(0) + 42}
          textAnchor="middle"
          fontSize={11}
          fontWeight={600}
          fill="var(--muted)"
        >
          Aleatorio (CSR)
        </text>
        <text
          x={sx(2.95)}
          y={sy(0) + 42}
          textAnchor="middle"
          fontSize={11}
          fontWeight={700}
          fill="#d55e00"
        >
          Disperso (z &gt; +1,65)
        </text>
        <text
          x={pad.left + pw / 2}
          y={h - 6}
          textAnchor="middle"
          fontSize={10.5}
          fill="var(--muted)"
        >
          Estadístico estandarizado z (Clark–Evans)
        </text>
      </svg>

      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "var(--ink)", height: 2 }} />
          <span>Curva teórica N(0,1)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#0072b2", opacity: 0.45, height: 8, width: 12 }} />
          <span>Cola agrupada</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#d55e00", opacity: 0.45, height: 8, width: 12 }} />
          <span>Cola dispersa</span>
        </span>
        {useMc ? (
          <span className="chart-legend-item">
            <i style={{ background: "#06b6d4", opacity: 0.65, height: 8, width: 12 }} />
            <span>Simulación Monte Carlo CSR</span>
          </span>
        ) : null}
        <span className="chart-legend-item">
          <i style={{ background: "transparent", height: 0, borderTop: "1.5px dashed var(--muted)" }} />
          <span>Umbrales críticos (±1,65 · ±1,96 · ±2,58)</span>
        </span>
      </div>

      <div
        className="map-readout tnum"
        style={{ gap: "0.4rem 1rem", flexWrap: "wrap" }}
      >
        <span>
          <strong>Diagnóstico:</strong> {classification}
        </span>
        <span>
          R = {obsR.toFixed(3)} · d̄₁ obs = {row.mean_d1_km.toFixed(3)} km
          {typeof row.boot_d1_ci95_lo_km === "number" &&
          typeof row.boot_d1_ci95_hi_km === "number"
            ? ` [IC 95 %: ${row.boot_d1_ci95_lo_km.toFixed(3)}–${row.boot_d1_ci95_hi_km.toFixed(3)}]`
            : ""}{" "}
          · E[d₁] = {expD1.toFixed(3)} km
        </span>
        <span>
          z = {obsZ.toFixed(2)} · {useMc ? "p_MC" : "p"} ={" "}
          {typeof pVal === "number" && pVal < 1e-4 ? "< 0,0001" : (pVal ?? 0).toFixed(4)}
        </span>
      </div>
    </div>
  );
}
