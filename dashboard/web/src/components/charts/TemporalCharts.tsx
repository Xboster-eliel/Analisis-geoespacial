import { useId, useMemo, useState } from "react";
import { scaleBand, scaleLinear } from "d3-scale";
import { area as d3Area, line as d3Line } from "d3-shape";
import type {
  SensitivityRow,
  StratifiedSpatialRow,
  StratifiedTemporalRow,
} from "../../types/api";

export function DiurnalCycleChart({ rows }: { rows: StratifiedTemporalRow[] }) {
  const titleId = useId();
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const diurnal = useMemo(
    () => rows.filter((r) => r.stratum_type === "diurnal_hourly"),
    [rows]
  );

  const w = 640;
  const h = 280;
  const m = { top: 18, right: 20, bottom: 42, left: 66 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;

  const xScale = useMemo(
    () =>
      scaleLinear()
        .domain([0, Math.max(23, diurnal.length - 1)])
        .range([0, iw]),
    [diurnal.length, iw]
  );

  const yScale = useMemo(() => {
    const vals = diurnal.map((d) => d.p1_rate_per_km2_per_h * 1e6);
    const maxV = vals.length ? Math.max(...vals) : 1.5;
    return scaleLinear()
      .domain([0, maxV * 1.12])
      .nice()
      .range([ih, 0]);
  }, [diurnal, ih]);

  const linePath = useMemo(() => {
    const gen = d3Line<StratifiedTemporalRow>()
      .x((_, i) => xScale(i))
      .y((d) => yScale(d.p1_rate_per_km2_per_h * 1e6));
    return gen(diurnal) ?? "";
  }, [diurnal, xScale, yScale]);

  const areaPath = useMemo(() => {
    const gen = d3Area<StratifiedTemporalRow>()
      .x((_, i) => xScale(i))
      .y0(ih)
      .y1((d) => yScale(d.p1_rate_per_km2_per_h * 1e6));
    return gen(diurnal) ?? "";
  }, [diurnal, xScale, yScale, ih]);

  const active = hoverIdx !== null ? diurnal[hoverIdx] : null;

  return (
    <div className="card">
      <h3>Ciclo diurno de iniciación normalizado (UTC-5, hora legal)</h3>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}
      >
        <title id={titleId}>Ciclo diurno de iniciación convectiva</title>
        <g transform={`translate(${m.left},${m.top})`}>
          {yScale.ticks(5).map((t) => (
            <g key={t} transform={`translate(0,${yScale(t)})`}>
              <line x1={0} x2={iw} stroke="var(--border)" strokeDasharray="2 3" />
              <text
                x={-8}
                dy="0.32em"
                textAnchor="end"
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {t.toFixed(2)}
              </text>
            </g>
          ))}
          {[0, 3, 6, 9, 12, 15, 18, 21, 23].map((hr) => (
            <g key={hr} transform={`translate(${xScale(hr)},${ih})`}>
              <line y1={0} y2={5} stroke="var(--muted)" />
              <text
                y={18}
                textAnchor="middle"
                fill="var(--muted)"
                fontSize={10.5}
                fontFamily="var(--font-mono)"
              >
                {String(hr).padStart(2, "0")}h
              </text>
            </g>
          ))}
          <line x1={0} y1={ih} x2={iw} y2={ih} stroke="var(--muted)" />
          <line x1={0} y1={0} x2={0} y2={ih} stroke="var(--muted)" />
          <path d={areaPath} fill="var(--oi-sky)" fillOpacity={0.22} />
          <path d={linePath} fill="none" stroke="var(--oi-blue)" strokeWidth={2.2} />
          {diurnal.map((d, i) => (
            <circle
              key={d.stratum_label}
              cx={xScale(i)}
              cy={yScale(d.p1_rate_per_km2_per_h * 1e6)}
              r={hoverIdx === i ? 5 : 2.8}
              fill={i === 16 ? "var(--oi-vermilion)" : "var(--oi-blue)"}
              onMouseEnter={() => setHoverIdx(i)}
            />
          ))}
          <text x={iw / 2} y={ih + 36} textAnchor="middle" fill="var(--ink)" fontSize={11.5}>
            Hora local colombiana (UTC-5)
          </text>
          <text
            transform="rotate(-90)"
            x={-ih / 2}
            y={-50}
            textAnchor="middle"
            fill="var(--ink)"
            fontSize={11.5}
          >
            Tasa (10⁻⁶ sist./(km²·h))
          </text>
        </g>
      </svg>
      <div className="map-readout tnum">
        {active
          ? `${active.stratum_label}: ${(active.p1_rate_per_km2_per_h * 1e6).toFixed(3)} × 10⁻⁶ sist./(km²·h) · n = ${active.n_systems_p1} · max_pp media = ${active.p1_mean_max_pp.toFixed(2)} mm/h`
          : "Máximo vespertino en 16_HL (1,406 × 10⁻⁶) y mínimo en 10_HL (0,080 × 10⁻⁶)."}
      </div>
    </div>
  );
}

export function SeasonalAnnualCharts({
  temporal,
  spatial,
}: {
  temporal: StratifiedTemporalRow[];
  spatial: StratifiedSpatialRow[];
}) {
  const seasonId = useId();
  const spatialId = useId();

  const seasonal = useMemo(
    () => temporal.filter((r) => r.stratum_type === "seasonal"),
    [temporal]
  );
  const annual = useMemo(
    () => temporal.filter((r) => r.stratum_type === "annual"),
    [temporal]
  );

  const w = 520;
  const h = 250;
  const m = { top: 18, right: 16, bottom: 38, left: 62 };
  const iw = w - m.left - m.right;
  const ih = h - m.top - m.bottom;

  const xSeason = scaleBand()
    .domain(seasonal.map((s) => s.stratum_label))
    .range([0, iw])
    .padding(0.32);
  const ySeason = scaleLinear().domain([0, 6]).range([ih, 0]);

  const xAnnual = scaleBand()
    .domain(annual.map((a) => a.stratum_label))
    .range([0, iw])
    .padding(0.22);
  const yAnnual = scaleLinear().domain([0, 6]).range([ih, 0]);

  const secSpatial = spatial.filter((s) => s.stratum_id !== "full_W");

  return (
    <div className="panel-grid-2">
      <div className="card">
        <h3>Régimen estacional y tasa de precipitación máxima</h3>
        <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-labelledby={seasonId} style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}>
          <title id={seasonId}>Estacionalidad DEF, MAM, JJA, SON</title>
          <g transform={`translate(${m.left},${m.top})`}>
            {[0, 2, 4, 6].map((t) => (
              <g key={t} transform={`translate(0,${ySeason(t)})`}>
                <line x1={0} x2={iw} stroke="var(--border)" strokeDasharray="2 3" />
                <text x={-8} dy="0.32em" textAnchor="end" fill="var(--muted)" fontSize={10.5} fontFamily="var(--font-mono)">
                  {t.toFixed(1)}
                </text>
              </g>
            ))}
            {seasonal.map((s) => {
              const bx = xSeason(s.stratum_label) ?? 0;
              const val = s.p1_rate_per_km2_per_h * 1e7;
              return (
                <g key={s.stratum_label}>
                  <rect
                    x={bx}
                    y={ySeason(val)}
                    width={xSeason.bandwidth()}
                    height={ih - ySeason(val)}
                    rx={3}
                    fill="var(--oi-blue)"
                  />
                  <text x={bx + xSeason.bandwidth() / 2} y={ySeason(val) - 5} textAnchor="middle" fill="var(--ink)" fontSize={10} fontFamily="var(--font-mono)">
                    {val.toFixed(2)} ({s.p1_mean_max_pp.toFixed(1)} mm/h)
                  </text>
                  <text x={bx + xSeason.bandwidth() / 2} y={ih + 18} textAnchor="middle" fill="var(--ink)" fontSize={11} fontWeight={600}>
                    {s.stratum_label}
                  </text>
                </g>
              );
            })}
            <text transform="rotate(-90)" x={-ih / 2} y={-46} textAnchor="middle" fill="var(--ink)" fontSize={11}>
              Tasa (10⁻⁷ sist./(km²·h))
            </text>
          </g>
        </svg>
        <p className="kpi-note">
          Máxima ocurrencia en SON (5,19 × 10⁻⁷) y MAM (4,97 × 10⁻⁷); mayor intensidad media de lluvia en DEF (15,40 mm/h).
        </p>
      </div>

      <div className="card">
        <h3>Serie anual 2001–2020 y sectores espaciales</h3>
        <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-labelledby={spatialId} style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}>
          <title id={spatialId}>Tasa anual normalizada 2001–2020</title>
          <g transform={`translate(${m.left},${m.top})`}>
            {[0, 2, 4, 6].map((t) => (
              <g key={t} transform={`translate(0,${yAnnual(t)})`}>
                <line x1={0} x2={iw} stroke="var(--border)" strokeDasharray="2 3" />
                <text x={-8} dy="0.32em" textAnchor="end" fill="var(--muted)" fontSize={10.5} fontFamily="var(--font-mono)">
                  {t.toFixed(1)}
                </text>
              </g>
            ))}
            {annual.map((a, idx) => {
              const bx = xAnnual(a.stratum_label) ?? 0;
              const val = a.p1_rate_per_km2_per_h * 1e7;
              return (
                <g key={a.stratum_label}>
                  <rect
                    x={bx}
                    y={yAnnual(val)}
                    width={xAnnual.bandwidth()}
                    height={ih - yAnnual(val)}
                    rx={2}
                    fill={a.stratum_label === "2010" ? "var(--oi-vermilion)" : "var(--oi-teal)"}
                  />
                  {idx % 3 === 0 ? (
                    <text x={bx + xAnnual.bandwidth() / 2} y={ih + 17} textAnchor="middle" fill="var(--muted)" fontSize={9.5} fontFamily="var(--font-mono)">
                      {a.stratum_label}
                    </text>
                  ) : null}
                </g>
              );
            })}
            <text transform="rotate(-90)" x={-ih / 2} y={-46} textAnchor="middle" fill="var(--ink)" fontSize={11}>
              Tasa (10⁻⁷ sist./(km²·h))
            </text>
          </g>
        </svg>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem", marginBlockStart: "0.4rem" }}>
          {secSpatial.map((sp) => (
            <span key={sp.stratum_id} className="badge-pill tnum">
              {sp.stratum_id}: {sp.p1_intensity_km2.toFixed(4)} /km² · {sp.mean_max_pp.toFixed(1)} mm/h
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

export function SensitivityBars({ rows }: { rows: SensitivityRow[] }) {
  const titleId = useId();
  const nonBase = rows.filter((r) => r.stability !== "baseline").slice(0, 18);
  const w = 680;
  const rowH = 22;
  const h = Math.max(160, nonBase.length * rowH + 54);
  const m = { top: 20, right: 32, bottom: 32, left: 220 };
  const iw = w - m.left - m.right;

  const clamped = nonBase.map((r) => ({
    ...r,
    pctClamped: Math.max(-100, Math.min(280, r.delta_pct)),
  }));
  const xScale = scaleLinear().domain([-100, 280]).range([0, iw]);

  return (
    <div className="card">
      <h3>Desviación porcentual respecto a la línea base por variante</h3>
      <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-labelledby={titleId} style={{ display: "block", inlineSize: "100%", blockSize: "auto" }}>
        <title id={titleId}>Sensibilidad relativa frente a la línea base</title>
        <g transform={`translate(${m.left},${m.top})`}>
          <line x1={xScale(0)} x2={xScale(0)} y1={0} y2={nonBase.length * rowH} stroke="var(--ink)" strokeWidth={1.2} />
          {clamped.map((r, i) => {
            const x0 = Math.min(xScale(0), xScale(r.pctClamped));
            const bw = Math.max(2, Math.abs(xScale(r.pctClamped) - xScale(0)));
            return (
              <g key={`${r.axis_name}-${r.variant_id}-${i}`} transform={`translate(0,${i * rowH})`}>
                <text x={-8} y={14} textAnchor="end" fill="var(--ink)" fontSize={10.5} fontFamily="var(--font-mono)">
                  {r.variant_id}
                </text>
                <rect
                  x={x0}
                  y={4}
                  width={bw}
                  height={13}
                  rx={2}
                  fill={r.stability === "estable" ? "var(--oi-teal)" : "var(--oi-vermilion)"}
                />
                <text x={x0 + bw + 6} y={14} fill="var(--muted)" fontSize={10} fontFamily="var(--font-mono)">
                  {r.delta_pct >= 0 ? "+" : ""}{r.delta_pct.toFixed(1)}% ({r.stability})
                </text>
              </g>
            );
          })}
          {[-100, 0, 100, 200].map((tick) => (
            <text
              key={tick}
              x={xScale(tick)}
              y={nonBase.length * rowH + 18}
              textAnchor="middle"
              fill="var(--muted)"
              fontSize={10}
              fontFamily="var(--font-mono)"
            >
              {tick}%
            </text>
          ))}
        </g>
      </svg>
    </div>
  );
}
