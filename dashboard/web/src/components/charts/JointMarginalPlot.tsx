import { useId, useMemo } from "react";
import { scaleLinear } from "d3-scale";
import type { CentrographyRow, MarginalPatternData } from "../../types/api";

interface JointMarginalPlotProps {
  pattern: string;
  data: MarginalPatternData | null;
  centrography?: CentrographyRow | null;
}

function buildKmCurvePath(
  pointsKm: Array<[number, number]>,
  xScale: (x: number) => number,
  yScale: (y: number) => number
): string {
  if (pointsKm.length === 0) return "";
  return (
    pointsKm
      .map(
        ([xKm, yKm], idx) =>
          `${idx === 0 ? "M" : "L"}${xScale(xKm).toFixed(2)},${yScale(yKm).toFixed(2)}`
      )
      .join(" ") + " Z"
  );
}

export function JointMarginalPlot({
  pattern,
  data,
  centrography = null,
}: JointMarginalPlotProps) {
  const titleId = useId();
  const clipId = useId();
  const width = 560;
  const height = 520;
  const m = { top: 88, right: 92, bottom: 48, left: 64 };
  const plotW = width - m.left - m.right;
  const plotH = height - m.top - m.bottom;

  const { xScale, yScale, maxHx, maxHy } = useMemo(() => {
    const xEdges = data?.x_hist.edges_km ?? [4480, 4980];
    const yEdges = data?.y_hist.edges_km ?? [1990, 2610];
    const xMin = xEdges[0] ?? 4480;
    const xMax = xEdges[xEdges.length - 1] ?? 4980;
    const yMin = yEdges[0] ?? 1990;
    const yMax = yEdges[yEdges.length - 1] ?? 2610;
    const hxMax = Math.max(1, ...(data?.x_hist.counts ?? [1]));
    const hyMax = Math.max(1, ...(data?.y_hist.counts ?? [1]));
    return {
      xScale: scaleLinear().domain([xMin, xMax]).range([0, plotW]),
      yScale: scaleLinear().domain([yMin, yMax]).range([plotH, 0]),
      maxHx: hxMax,
      maxHy: hyMax,
    };
  }, [data, plotW, plotH]);

  const { rsPath, sdePath } = useMemo(() => {
    if (!centrography) return { rsPath: "", sdePath: "" };
    const cx = centrography.mean_x_km;
    const cy = centrography.mean_y_km;
    const nSteps = 72;

    const rsPts: Array<[number, number]> = [];
    if (
      typeof centrography.std_distance_km === "number" &&
      centrography.std_distance_km > 0
    ) {
      const r = centrography.std_distance_km;
      for (let i = 0; i < nSteps; i++) {
        const t = (2 * Math.PI * i) / nSteps;
        rsPts.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]);
      }
    }

    const sdePts: Array<[number, number]> = [];
    if (
      typeof centrography.sde_major_km === "number" &&
      typeof centrography.sde_minor_km === "number" &&
      centrography.sde_major_km > 0 &&
      centrography.sde_minor_km > 0
    ) {
      const a = centrography.sde_major_km;
      const b = centrography.sde_minor_km;
      const rad = ((centrography.sde_angle_deg ?? 0) * Math.PI) / 180;
      const cosR = Math.cos(rad);
      const sinR = Math.sin(rad);
      for (let i = 0; i < nSteps; i++) {
        const t = (2 * Math.PI * i) / nSteps;
        const ct = Math.cos(t);
        const st = Math.sin(t);
        sdePts.push([
          cx + a * ct * cosR - b * st * sinR,
          cy + a * ct * sinR + b * st * cosR,
        ]);
      }
    }

    return {
      rsPath: buildKmCurvePath(rsPts, xScale, yScale),
      sdePath: buildKmCurvePath(sdePts, xScale, yScale),
    };
  }, [centrography, xScale, yScale]);

  if (!data) {
    return (
      <div className="card">
        <h3>Diagrama conjunto y centrografía ({pattern})</h3>
        <p className="kpi-note">Cargando distribución marginal...</p>
      </div>
    );
  }

  const meanX = centrography?.mean_x_km ?? data.x_hist.mean_km;
  const meanY = centrography?.mean_y_km ?? data.y_hist.mean_km;
  const medianX = centrography?.median_x_km ?? null;
  const medianY = centrography?.median_y_km ?? null;

  const meanPxX = xScale(meanX);
  const meanPxY = yScale(meanY);
  const medPxX = medianX !== null ? xScale(medianX) : null;
  const medPxY = medianY !== null ? yScale(medianY) : null;

  return (
    <div className="card">
      <h3>
        Diagrama conjunto con histogramas marginales ({pattern} · n ={" "}
        {data.n_total.toLocaleString("es-CO")})
      </h3>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby={titleId}
        style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}
      >
        <title id={titleId}>
          Diagrama de dispersión, marginales y centrografía {pattern}
        </title>

        <defs>
          <clipPath id={clipId}>
            <rect x={0} y={0} width={plotW} height={plotH} />
          </clipPath>
        </defs>

        {/* Top X marginal histogram */}
        <g transform={`translate(${m.left}, 14)`}>
          {data.x_hist.counts.map((cnt, i) => {
            const x0 = xScale(data.x_hist.edges_km[i]);
            const x1 = xScale(data.x_hist.edges_km[i + 1]);
            const bh = (cnt / maxHx) * 64;
            return (
              <rect
                key={i}
                x={x0}
                y={66 - bh}
                width={Math.max(1, x1 - x0 - 0.8)}
                height={bh}
                fill="var(--oi-blue)"
                fillOpacity={0.72}
              />
            );
          })}
          <line
            x1={meanPxX}
            x2={meanPxX}
            y1={0}
            y2={66}
            stroke="#d55e00"
            strokeWidth={1.7}
            strokeDasharray="4 3"
          />
          {medPxX !== null ? (
            <line
              x1={medPxX}
              x2={medPxX}
              y1={0}
              y2={66}
              stroke="#009e73"
              strokeWidth={1.7}
              strokeDasharray="2 2"
            />
          ) : null}
          <text
            x={plotW - 2}
            y={10}
            textAnchor="end"
            fontSize={9}
            fontFamily="var(--font-mono)"
            fill="var(--muted)"
          >
            máx = {maxHx}
          </text>
        </g>

        {/* Right Y marginal histogram */}
        <g transform={`translate(${m.left + plotW + 8}, ${m.top})`}>
          {data.y_hist.counts.map((cnt, i) => {
            const y0 = yScale(data.y_hist.edges_km[i + 1]);
            const y1 = yScale(data.y_hist.edges_km[i]);
            const bw = (cnt / maxHy) * 70;
            return (
              <rect
                key={i}
                x={0}
                y={y0}
                width={bw}
                height={Math.max(1, y1 - y0 - 0.8)}
                fill="var(--oi-teal)"
                fillOpacity={0.72}
              />
            );
          })}
          <line
            x1={0}
            x2={70}
            y1={meanPxY}
            y2={meanPxY}
            stroke="#d55e00"
            strokeWidth={1.7}
            strokeDasharray="4 3"
          />
          {medPxY !== null ? (
            <line
              x1={0}
              x2={70}
              y1={medPxY}
              y2={medPxY}
              stroke="#009e73"
              strokeWidth={1.7}
              strokeDasharray="2 2"
            />
          ) : null}
          <text
            x={68}
            y={-4}
            textAnchor="end"
            fontSize={9}
            fontFamily="var(--font-mono)"
            fill="var(--muted)"
          >
            máx = {maxHy}
          </text>
        </g>

        {/* Main scatter plot + single-dataset centrography */}
        <g transform={`translate(${m.left}, ${m.top})`}>
          <rect
            x={0}
            y={0}
            width={plotW}
            height={plotH}
            fill="var(--surface-alt)"
            stroke="var(--border)"
          />
          {xScale.ticks(5).map((t) => (
            <g key={t} transform={`translate(${xScale(t)}, ${plotH})`}>
              <line
                y1={-plotH}
                y2={0}
                stroke="var(--border)"
                strokeDasharray="2 3"
              />
              <text
                y={16}
                textAnchor="middle"
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {t}
              </text>
            </g>
          ))}
          {yScale.ticks(5).map((t) => (
            <g key={t} transform={`translate(0, ${yScale(t)})`}>
              <line
                x1={0}
                x2={plotW}
                stroke="var(--border)"
                strokeDasharray="2 3"
              />
              <text
                x={-8}
                dy="0.32em"
                textAnchor="end"
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {t}
              </text>
            </g>
          ))}

          <g clipPath={`url(#${clipId})`}>
            {data.sample_points.map(([x, y], i) => (
              <circle
                key={i}
                cx={xScale(x)}
                cy={yScale(y)}
                r={1.4}
                fill="var(--oi-blue)"
                fillOpacity={0.32}
              />
            ))}

            {rsPath ? (
              <path
                d={rsPath}
                fill="none"
                stroke="#e69f00"
                strokeWidth={1.8}
                strokeDasharray="5 3"
              />
            ) : null}

            {sdePath ? (
              <path
                d={sdePath}
                fill="#0072b2"
                fillOpacity={0.07}
                stroke="#0072b2"
                strokeWidth={2.1}
              />
            ) : null}

            {medPxX !== null && medPxY !== null ? (
              <polygon
                points={`${medPxX},${medPxY - 5.5} ${medPxX + 5.5},${medPxY} ${medPxX},${medPxY + 5.5} ${medPxX - 5.5},${medPxY}`}
                fill="#009e73"
                stroke="#ffffff"
                strokeWidth={1.4}
              />
            ) : null}

            <circle
              cx={meanPxX}
              cy={meanPxY}
              r={5.2}
              fill="#d55e00"
              stroke="#ffffff"
              strokeWidth={1.5}
            />
          </g>

          <text
            x={plotW / 2}
            y={plotH + 36}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={11.5}
          >
            Coordenada Este x_km (EPSG:9377, km)
          </text>
          <text
            transform="rotate(-90)"
            x={-plotH / 2}
            y={-48}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={11.5}
          >
            Coordenada Norte y_km (km)
          </text>
        </g>
      </svg>

      <div className="chart-legend-row" style={{ marginBlockStart: "0.45rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "var(--oi-blue)", opacity: 0.72, height: 8, width: 12 }} />
          <span>Marginal Este (x_km)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "var(--oi-teal)", opacity: 0.72, height: 8, width: 12 }} />
          <span>Marginal Norte (y_km)</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#0072b2", borderRadius: 999, width: 8, height: 8 }} />
          <span>Eventos observados</span>
        </span>
        {centrography ? (
          <>
            <span className="chart-legend-item">
              <i style={{ background: "#d55e00", borderRadius: 999, width: 9, height: 9 }} />
              <span>Media ({pattern})</span>
            </span>
            <span className="chart-legend-item">
              <i style={{ background: "#009e73", transform: "rotate(45deg)", width: 8, height: 8 }} />
              <span>Mediana espacial</span>
            </span>
            <span className="chart-legend-item">
              <i style={{ background: "transparent", height: 0, borderTop: "2px dashed #e69f00" }} />
              <span>Círculo R_s</span>
            </span>
            <span className="chart-legend-item">
              <i style={{ background: "transparent", height: 0, borderTop: "2.2px solid #0072b2" }} />
              <span>Elipse SDE</span>
            </span>
          </>
        ) : null}
      </div>

      <div className="map-readout tnum">
        <span>
          Media ({pattern}): ({meanX.toFixed(1)}, {meanY.toFixed(1)}) km
          {centrography
            ? ` · Mediana: (${centrography.median_x_km.toFixed(1)}, ${centrography.median_y_km.toFixed(1)}) km · R_s = ${centrography.std_distance_km.toFixed(2)} km`
            : ` · DE_x = ${data.x_hist.std_km.toFixed(1)} km · DE_y = ${data.y_hist.std_km.toFixed(1)} km`}
          {centrography &&
          centrography.sde_major_km !== null &&
          centrography.sde_minor_km !== null
            ? ` · SDE = ${centrography.sde_major_km.toFixed(1)} × ${centrography.sde_minor_km.toFixed(1)} km (θ = ${(centrography.sde_angle_deg ?? 0).toFixed(1)}°)`
            : ""}
        </span>
      </div>
    </div>
  );
}
