import { useId, useMemo, useState } from "react";
import { interpolatePuOr, interpolateViridis } from "d3-scale-chromatic";
import type { DbscanStabilityRow, MarkCorrelationRow } from "../../types/api";

interface CorrelationHeatmapProps {
  correlations: MarkCorrelationRow[];
  pattern: string;
}

const MARK_LABELS: Record<string, string> = {
  area_tb: "area_tb (km²)",
  max_pp: "max_pp (mm/h)",
  mean_pp: "mean_pp (mm/h)",
  volumen_mean_pp: "vol_mean (m³/h)",
  hvy_prec_frac: "hvy_frac",
  total_duration: "duración (h)",
  total_distance: "distancia (km)",
  mean_velocity: "vel (km/h)",
};

export function CorrelationHeatmap({
  correlations,
  pattern,
}: CorrelationHeatmapProps) {
  const titleId = useId();
  const [hovered, setHovered] = useState<string>(
    "Pase el cursor sobre una celda para consultar rho de Spearman, r de Pearson y n."
  );

  const vars = useMemo(() => {
    const order = [
      "area_tb",
      "max_pp",
      "mean_pp",
      "volumen_mean_pp",
      "hvy_prec_frac",
      "total_duration",
      "total_distance",
      "mean_velocity",
    ];
    const present = new Set<string>();
    correlations.forEach((c) => {
      present.add(c.mark_x);
      present.add(c.mark_y);
    });
    return order.filter((v) => present.has(v));
  }, [correlations]);

  const lookup = useMemo(() => {
    const map = new Map<string, MarkCorrelationRow>();
    correlations.forEach((c) => {
      map.set(`${c.mark_x}|${c.mark_y}`, c);
      map.set(`${c.mark_y}|${c.mark_x}`, c);
    });
    return map;
  }, [correlations]);

  const cellSize = 52;
  const labelMargin = 112;
  const size = labelMargin + vars.length * cellSize + 12;

  return (
    <div className="card">
      <h3>Matriz de correlación de marcas ({pattern})</h3>
      <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
        Coeficiente de rango de Spearman ρ (paleta divergente PuOr para daltonismo).
      </p>

      <svg
        viewBox={`0 0 ${size} ${size}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setHovered("Pase el cursor por una celda para leer Spearman ρ y Pearson r.")}
        style={{
          display: "block",
          inlineSize: "100%",
          maxInlineSize: "520px",
          blockSize: "auto",
          marginInline: "auto",
        }}
      >
        <title id={titleId}>Matriz de correlación de marcas {pattern}</title>
        {vars.map((rowVar, r) => (
          <g key={rowVar}>
            <text
              x={labelMargin - 8}
              y={labelMargin + r * cellSize + cellSize / 2 + 4}
              textAnchor="end"
              fill="var(--ink)"
              fontSize={10.5}
              fontFamily="var(--font-mono)"
            >
              {rowVar}
            </text>
            <text
              transform={`translate(${labelMargin + r * cellSize + cellSize / 2 + 3},${labelMargin - 8}) rotate(-40)`}
              textAnchor="start"
              fill="var(--ink)"
              fontSize={10.5}
              fontFamily="var(--font-mono)"
            >
              {rowVar}
            </text>
            {vars.map((colVar, c) => {
              const pair = lookup.get(`${rowVar}|${colVar}`);
              const rho = r === c ? 1.0 : (pair?.spearman_rho ?? 0);
              const t = (Math.max(-1, Math.min(1, rho)) + 1) / 2;
              const bg = interpolatePuOr(t);
              const txtColor = Math.abs(rho) > 0.52 ? "#ffffff" : "#152232";
              return (
                <g
                  key={colVar}
                  onMouseEnter={() => {
                    if (r === c) {
                      setHovered(`${rowVar}: identidad (ρ = 1,000)`);
                    } else if (pair) {
                      setHovered(
                        `${MARK_LABELS[rowVar] ?? rowVar} vs. ${MARK_LABELS[colVar] ?? colVar}: Spearman ρ = ${pair.spearman_rho.toFixed(3)} · Pearson r = ${pair.pearson_r.toFixed(3)} · n = ${pair.n_pairs.toLocaleString("es-CO")}`
                      );
                    }
                  }}
                >
                  <rect
                    x={labelMargin + c * cellSize}
                    y={labelMargin + r * cellSize}
                    width={cellSize - 2}
                    height={cellSize - 2}
                    rx={3}
                    fill={bg}
                    stroke="var(--border)"
                  />
                  <text
                    x={labelMargin + c * cellSize + (cellSize - 2) / 2}
                    y={labelMargin + r * cellSize + (cellSize - 2) / 2 + 4}
                    textAnchor="middle"
                    fill={txtColor}
                    fontSize={10.5}
                    fontFamily="var(--font-mono)"
                  >
                    {rho.toFixed(2)}
                  </text>
                </g>
              );
            })}
          </g>
        ))}
      </svg>

      <div className="map-colorbar-panel" style={{ maxInlineSize: "520px", marginInline: "auto" }}>
        <div className="map-colorbar-head">
          <span>Correlación de rango Spearman (ρ)</span>
          <span>−1,00 a +1,00</span>
        </div>
        <div
          className="map-colorbar-bar"
          style={{
            background: "linear-gradient(90deg, #b35806 0%, #f1a340 25%, #f7f7f7 50%, #998ec3 75%, #542788 100%)",
          }}
        />
        <div className="map-colorbar-ticks tnum">
          <span>−1,00 (inversa)</span>
          <span>0,00 (nula)</span>
          <span>+1,00 (directa)</span>
        </div>
      </div>

      <div className="map-readout tnum">{hovered}</div>
    </div>
  );
}

interface DbscanStabilityHeatmapProps {
  grid: DbscanStabilityRow[];
  pattern: string;
}

export function DbscanStabilityHeatmap({
  grid,
  pattern,
}: DbscanStabilityHeatmapProps) {
  const titleId = useId();
  const [metric, setMetric] = useState<"n_clusters" | "noise_pct" | "ari">(
    "n_clusters"
  );
  const [info, setInfo] = useState(
    "Seleccione una métrica o desplace el cursor sobre la rejilla eps × min_samples."
  );

  const epsList = useMemo(
    () => Array.from(new Set(grid.map((r) => r.eps_km))).sort((a, b) => a - b),
    [grid]
  );
  const msList = useMemo(
    () =>
      Array.from(new Set(grid.map((r) => r.min_samples))).sort((a, b) => a - b),
    [grid]
  );

  const lookup = useMemo(() => {
    const m = new Map<string, DbscanStabilityRow>();
    grid.forEach((r) => m.set(`${r.eps_km}|${r.min_samples}`, r));
    return m;
  }, [grid]);

  const maxVal = useMemo(() => {
    if (metric === "ari") return 1;
    if (metric === "noise_pct") return 100;
    const vals = grid.map((r) => r.n_clusters);
    return vals.length ? Math.max(...vals, 1) : 1;
  }, [grid, metric]);

  const cellW = 76;
  const cellH = 38;
  const ml = 88;
  const mt = 36;
  const width = ml + msList.length * cellW + 14;
  const height = mt + epsList.length * cellH + 14;

  return (
    <div className="card">
      <div className="table-header-bar">
        <h3 style={{ margin: 0 }}>Estabilidad DBSCAN ({pattern})</h3>
        <label className="control-field">
          <span className="kpi-note">Métrica</span>
          <select
            value={metric}
            onChange={(e) =>
              setMetric(e.target.value as "n_clusters" | "noise_pct" | "ari")
            }
          >
            <option value="n_clusters">N.º conglomerados</option>
            <option value="noise_pct">Ruido (%)</option>
            <option value="ari">ARI vs. referencia</option>
          </select>
        </label>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-labelledby={titleId}
        onMouseLeave={() => setInfo("Pase el cursor sobre una celda para comparar configuraciones (ε, min_samples).")}
        style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}
      >
        <title id={titleId}>Rejilla de estabilidad DBSCAN {pattern}</title>
        {msList.map((ms, c) => (
          <text
            key={ms}
            x={ml + c * cellW + cellW / 2}
            y={22}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={11}
            fontFamily="var(--font-mono)"
          >
            ms={ms}
          </text>
        ))}

        {epsList.map((eps, r) => (
          <g key={eps}>
            <text
              x={ml - 8}
              y={mt + r * cellH + cellH / 2 + 4}
              textAnchor="end"
              fill="var(--ink)"
              fontSize={11}
              fontFamily="var(--font-mono)"
            >
              {eps.toFixed(0)} km
            </text>
            {msList.map((ms, c) => {
              const row = lookup.get(`${eps}|${ms}`);
              if (!row) return null;
              const raw =
                metric === "n_clusters"
                  ? row.n_clusters
                  : metric === "noise_pct"
                    ? row.noise_pct
                    : (row.ari_vs_baseline ?? 0);
              const t =
                metric === "n_clusters"
                  ? Math.log1p(raw) / Math.log1p(maxVal)
                  : Math.max(0, Math.min(1, raw / maxVal));
              const bg = interpolateViridis(t);
              const txtColor = t > 0.56 ? "#152232" : "#ffffff";
              const label =
                metric === "n_clusters"
                  ? String(row.n_clusters)
                  : metric === "noise_pct"
                    ? `${row.noise_pct.toFixed(1)}%`
                    : (row.ari_vs_baseline ?? 0).toFixed(2);
              return (
                <g
                  key={ms}
                  onMouseEnter={() =>
                    setInfo(
                      `eps = ${row.eps_km.toFixed(1)} km · min_samples = ${row.min_samples} · clústeres = ${row.n_clusters} · ruido = ${row.noise_pct.toFixed(2)} % · mayor comp. = ${(row.largest_cluster_frac * 100).toFixed(1)} % · ARI = ${(row.ari_vs_baseline ?? 0).toFixed(3)}`
                    )
                  }
                >
                  <rect
                    x={ml + c * cellW}
                    y={mt + r * cellH}
                    width={cellW - 3}
                    height={cellH - 3}
                    rx={4}
                    fill={bg}
                    stroke={row.is_primary ? "var(--oi-amber)" : "var(--border)"}
                    strokeWidth={row.is_primary ? 2.4 : 1}
                  />
                  <text
                    x={ml + c * cellW + (cellW - 3) / 2}
                    y={mt + r * cellH + (cellH - 3) / 2 + 4}
                    textAnchor="middle"
                    fill={txtColor}
                    fontSize={11}
                    fontFamily="var(--font-mono)"
                    fontWeight={row.is_primary ? 700 : 500}
                  >
                    {label}
                  </text>
                </g>
              );
            })}
          </g>
        ))}
      </svg>
      <div className="map-colorbar-panel">
        <div className="map-colorbar-head">
          <span>
            {metric === "n_clusters"
              ? "N.º conglomerados (escala log(1+k))"
              : metric === "noise_pct"
                ? "Porcentaje de ruido (%)"
                : "Índice Adjusted Rand (ARI vs. base)"}
          </span>
          <span>ejes: filas ε (km) · columnas min_samples</span>
        </div>
        <div
          className="map-colorbar-bar"
          style={{
            background: "linear-gradient(90deg, #440154 0%, #3b528b 25%, #21918c 50%, #5ec962 75%, #fde725 100%)",
          }}
        />
        <div className="map-colorbar-ticks tnum">
          <span>0</span>
          <span>{(maxVal * 0.5).toFixed(metric === "n_clusters" ? 0 : 2)}</span>
          <span>{maxVal.toFixed(metric === "n_clusters" ? 0 : 2)}</span>
        </div>
      </div>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "transparent", border: "2px solid var(--oi-amber)", width: 12, height: 10 }} />
          <span>Configuración base de referencia</span>
        </span>
      </div>
      <div className="map-readout tnum">{info}</div>
    </div>
  );
}
