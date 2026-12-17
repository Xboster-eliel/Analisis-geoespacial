import { useEffect, useId, useMemo, useState } from "react";
import { Pause, Play, RotateCcw, SkipForward, Zap } from "lucide-react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap4Interpretations } from "../content/interpretations";
import { interpretDbscanStabilityRow } from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap4Examples } from "../content/workedExamples";
import {
  deterministicSamplePoints,
  runDbscanWithTrace,
} from "../utils/dbscanEngine";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  DbscanKdistRow,
  DbscanStabilityRow,
  MrdcSubtabId,
  ParametricClusteringResponse,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import { SpatialMapCanvas } from "../components/charts/SpatialMapCanvas";
import { DbscanStabilityHeatmap } from "../components/charts/MatrixHeatmap";
import { Cap4DbscanTheoryLab } from "../components/methodology/MethodologyLabs";

interface Chapter4MarkedRegionalizationProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

function buildStabilityColumns(
  onApplyParams: (epsKm: number, minPts: number) => void
): ColumnDef<DbscanStabilityRow>[] {
  return [
    {
      key: "eps_km",
      label: "ε (km)",
      isRowHeader: true,
      sortValue: (r) => r.eps_km,
      render: (r) => (
        <button
          type="button"
          className="btn"
          style={{ padding: "0.18rem 0.48rem", fontSize: "0.78rem" }}
          title={`Cargar ε = ${r.eps_km} km, minPts = ${r.min_samples} en el mapa animado`}
          onClick={() => onApplyParams(r.eps_km, r.min_samples)}
        >
          <strong className="tnum">{r.eps_km.toFixed(0)} km</strong>
        </button>
      ),
    },
    {
      key: "min_samples",
      label: "minPts",
      align: "right",
      sortValue: (r) => r.min_samples,
      render: (r) => r.min_samples,
    },
    {
      key: "n_clusters",
      label: "Clústeres",
      align: "right",
      sortValue: (r) => r.n_clusters,
      render: (r) => r.n_clusters,
    },
    {
      key: "noise_pct",
      label: "Ruido (%)",
      align: "right",
      sortValue: (r) => r.noise_pct,
      render: (r) => `${r.noise_pct.toFixed(1)} %`,
    },
    {
      key: "largest_cluster_frac",
      label: "Mayor componente",
      align: "right",
      sortValue: (r) => r.largest_cluster_frac,
      render: (r) => `${(r.largest_cluster_frac * 100).toFixed(1)} %`,
    },
    {
      key: "silhouette",
      label: "Silhouette",
      align: "right",
      sortValue: (r) => r.silhouette ?? -1,
      render: (r) => (r.silhouette !== null ? r.silhouette.toFixed(3) : "—"),
    },
    {
      key: "ari_vs_baseline",
      label: "ARI vs. base",
      align: "right",
      sortValue: (r) => r.ari_vs_baseline ?? 0,
      render: (r) =>
        r.ari_vs_baseline !== null ? r.ari_vs_baseline.toFixed(3) : "—",
    },
    {
      key: "regime_warning",
      label: "Régimen",
      render: (r) => <span className="badge-pill">{r.regime_warning}</span>,
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretDbscanStabilityRow(r),
    },
  ];
}

function KdistElbowChart({
  rows,
  pattern,
}: {
  rows: DbscanKdistRow[];
  pattern: string;
}) {
  const titleId = useId();
  if (!rows || rows.length === 0) return null;

  const w = 540;
  const h = 250;
  const pad = { top: 20, right: 20, bottom: 38, left: 54 };
  const pw = w - pad.left - pad.right;
  const ph = h - pad.top - pad.bottom;

  const maxRank = Math.max(
    ...rows.map((r, i) => (Number.isFinite(r.rank) ? r.rank : i + 1)),
    1
  );
  const maxD =
    Math.max(
      ...rows.map((r) => (Number.isFinite(r.distance_km) ? r.distance_km : 0)),
      1
    ) * 1.05;
  const sx = (rank: number) => pad.left + ((Number.isFinite(rank) ? rank : 0) / maxRank) * pw;
  const sy = (d: number) => pad.top + ph - ((Number.isFinite(d) ? d : 0) / maxD) * ph;

  const pathD = rows
    .map(
      (r, idx) =>
        `${idx === 0 ? "M" : "L"}${sx(r.rank).toFixed(2)},${sy(
          r.distance_km
        ).toFixed(2)}`
    )
    .join(" ");

  const elbow = rows.find((r) => r.is_elbow);
  const elbowEps = rows[0]?.elbow_eps_km;

  return (
    <div className="card">
      <h3>Curva k-dist (k = {rows[0]?.k ?? 10}) y selección de ε ({pattern})</h3>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-labelledby={titleId}
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        <title id={titleId}>Curva k-dist para DBSCAN ({pattern})</title>
        {[0, 0.25, 0.5, 0.75, 1].map((frac, idx) => {
          const val = frac * maxD;
          const y = sy(val);
          return (
            <g key={idx}>
              <line
                x1={pad.left}
                x2={w - pad.right}
                y1={y}
                y2={y}
                stroke="var(--border)"
                strokeDasharray="3 3"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize={10}
                fill="var(--muted)"
              >
                {val.toFixed(0)}
              </text>
            </g>
          );
        })}

        <path d={pathD} fill="none" stroke="#0072b2" strokeWidth={2.2} />

        {typeof elbowEps === "number" ? (
          <line
            x1={pad.left}
            x2={w - pad.right}
            y1={sy(elbowEps)}
            y2={sy(elbowEps)}
            stroke="#d55e00"
            strokeWidth={1.6}
            strokeDasharray="5 4"
          />
        ) : null}

        {elbow ? (
          <circle
            cx={sx(elbow.rank)}
            cy={sy(elbow.distance_km)}
            r={5}
            fill="#d55e00"
            stroke="#ffffff"
            strokeWidth={1.4}
          />
        ) : null}

        <line
          x1={pad.left}
          x2={pad.left}
          y1={pad.top}
          y2={h - pad.bottom}
          stroke="var(--ink)"
          strokeWidth={1}
        />
        <line
          x1={pad.left}
          x2={w - pad.right}
          y1={h - pad.bottom}
          y2={h - pad.bottom}
          stroke="var(--ink)"
          strokeWidth={1}
        />
        <text
          x={pad.left + pw / 2}
          y={h - 6}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
        >
          Rango ordenado de eventos
        </text>
        <text
          x={14}
          y={pad.top + ph / 2}
          textAnchor="middle"
          fontSize={11}
          fill="var(--muted)"
          transform={`rotate(-90 14 ${pad.top + ph / 2})`}
        >
          Distancia k-vecino (km)
        </text>
      </svg>
      <div className="chart-legend-row" style={{ marginBlockStart: "0.4rem" }}>
        <span className="chart-legend-item">
          <i style={{ background: "#0072b2", height: 2.5 }} />
          <span>Distancia k-vecino ordenada</span>
        </span>
        <span className="chart-legend-item">
          <i style={{ background: "#d55e00", borderRadius: 999, width: 8, height: 8 }} />
          <span>Codo sugerido (ε = {typeof elbowEps === "number" ? elbowEps.toFixed(2) : "—"} km)</span>
        </span>
      </div>
      <p className="kpi-note">
        Codo estimado en ε ={" "}
        {typeof elbowEps === "number" ? elbowEps.toFixed(2) : "—"} km;
        sensibilidad evaluada en ε ∈ [5, 50] km × minPts ∈ [5, 25].
      </p>
    </div>
  );
}

export function Chapter4MarkedRegionalization({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter4MarkedRegionalizationProps) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [clustering, setClustering] =
    useState<ParametricClusteringResponse | null>(null);
  const [mapEpsKm, setMapEpsKm] = useState<number>(12);
  const [mapMinPts, setMapMinPts] = useState<number>(15);
  const [animSpeed, setAnimSpeed] = useState<number>(1);
  const [showEpsCircles, setShowEpsCircles] = useState<boolean>(true);
  const [showHulls, setShowHulls] = useState<boolean>(false);
  const [useSubsample, setUseSubsample] = useState<boolean>(false);
  const [playing, setPlaying] = useState<boolean>(false);
  const [stepIdx, setStepIdx] = useState<number>(0);

  useEffect(() => {
    let active = true;
    setClustering(null);
    apiClient
      .getParametricClustering(activeDataset)
      .then((res) => {
        if (active) setClustering(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [activeDataset]);

  const rawMapPoints = useMemo(() => {
    const pts = (clustering?.points ?? []).map(([x, y, , maxPp]) => ({
      x,
      y,
      mark: maxPp,
    }));
    return useSubsample ? deterministicSamplePoints(pts, 2500) : pts;
  }, [clustering, useSubsample]);

  const dbTrace = useMemo(() => {
    if (rawMapPoints.length === 0) return null;
    return runDbscanWithTrace(rawMapPoints, mapEpsKm, mapMinPts, 75);
  }, [rawMapPoints, mapEpsKm, mapMinPts]);

  useEffect(() => {
    setPlaying(false);
    setStepIdx(dbTrace ? dbTrace.frames.length : 0);
  }, [dbTrace]);

  useEffect(() => {
    if (!playing || !dbTrace) return;
    const total = dbTrace.frames.length;
    if (stepIdx >= total) {
      setPlaying(false);
      return;
    }
    const delayMs = Math.max(45, Math.round(180 / animSpeed));
    const timer = window.setTimeout(() => {
      setStepIdx((prev) => {
        const next = prev + 1;
        if (next >= total) {
          setPlaying(false);
        }
        return next;
      });
    }, delayMs);
    return () => window.clearTimeout(timer);
  }, [playing, stepIdx, animSpeed, dbTrace]);

  const dbscanAnimState = useMemo(() => {
    if (!dbTrace || rawMapPoints.length === 0) return null;
    const totalFrames = dbTrace.frames.length;
    const clampedStep = Math.max(0, Math.min(stepIdx, totalFrames));
    const states: Array<"unvisited" | "noise" | "core" | "border"> =
      new Array(rawMapPoints.length).fill("unvisited");
    const clusters = new Int32Array(rawMapPoints.length).fill(-1);
    let activeFrameNote = "Todos los puntos sin visitar.";
    let frontierCores: Array<{ x: number; y: number; cluster: number }> = [];

    if (clampedStep >= totalFrames) {
      for (let i = 0; i < rawMapPoints.length; i++) {
        states[i] = dbTrace.roles[i];
        clusters[i] = dbTrace.labels[i];
      }
      activeFrameNote = `Resultado completo: ${dbTrace.nClusters} clústeres, ${dbTrace.nCore.toLocaleString("es-CO")} núcleos, ${dbTrace.nNoise.toLocaleString("es-CO")} ruido (${dbTrace.noisePct.toFixed(1)} %).`;
    } else if (clampedStep > 0) {
      for (let f = 0; f < clampedStep; f++) {
        const frame = dbTrace.frames[f];
        for (const item of frame.newlyAssigned) {
          states[item.idx] = item.role;
          clusters[item.idx] = item.cluster;
        }
        if (f === clampedStep - 1) {
          activeFrameNote = frame.phaseNote;
          frontierCores = frame.frontierCores;
        }
      }
    }

    let nCore = 0;
    let nBorder = 0;
    let nNoise = 0;
    const activeClusters = new Set<number>();
    const overlayPoints = rawMapPoints.map((pt, i) => {
      const st = states[i];
      const cl = clusters[i];
      if (st === "core") nCore++;
      else if (st === "border") nBorder++;
      else if (st === "noise") nNoise++;
      if (cl >= 0) activeClusters.add(cl);
      return {
        x: pt.x,
        y: pt.y,
        state: st,
        cluster: cl,
      };
    });

    return {
      clampedStep,
      totalFrames,
      activeFrameNote,
      nClustersActive: activeClusters.size,
      nCore,
      nBorder,
      nNoise,
      overlay: {
        epsKm: mapEpsKm,
        showCircles: showEpsCircles && clampedStep > 0 && clampedStep < totalFrames,
        frontierCores,
        points: overlayPoints,
      },
    };
  }, [dbTrace, rawMapPoints, stepIdx, mapEpsKm, showEpsCircles]);

  const stabilityCols = useMemo(
    () =>
      buildStabilityColumns((eps, mpts) => {
        setMapEpsKm(eps);
        setMapMinPts(mpts);
      }),
    []
  );

  const prim =
    clustering?.stability_grid?.find((r) => r.is_primary) ??
    clustering?.stability_grid?.[0] ??
    null;

  const interp = useMemo(
    () =>
      buildCap4Interpretations({
        dataset: activeDataset,
        clustering,
      }),
    [activeDataset, clustering]
  );

  const dbscanExample = useMemo(
    () => buildCap4Examples({ dataset: activeDataset, clustering }),
    [activeDataset, clustering]
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de agrupamiento por densidad DBSCAN ({activeDataset})</h2>
      <ul
        style={{
          margin: 0,
          paddingInlineStart: "1.2rem",
          display: "grid",
          gap: "0.45rem",
        }}
      >
        {interp.summaryBullets.map((b, i) => (
          <li key={i}>{b}</li>
        ))}
      </ul>
    </div>
  );

  const resultsContent = (
    <div className="stack">
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>
              Agrupamiento por densidad DBSCAN sobre coordenadas ({activeDataset})
            </h2>
            <p className="kpi-note">
              Identificación de conglomerados espaciales en kilómetros proyectados
              (EPSG:9377) discriminando clústeres de puntos de ruido (−1).
            </p>
          </div>
        </div>

        <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
          <KpiCard
            label="Configuración base (ε = 20 km, minPts = 15)"
            value={prim ? String(prim.n_clusters) : "—"}
            unit="clústeres"
            note={
              prim
                ? `Mayor componente: ${(prim.largest_cluster_frac * 100).toFixed(1)} % · Ruido: ${prim.noise_pct.toFixed(1)} %`
                : undefined
            }
          />
          <KpiCard
            label="Codo k-dist (k = 10)"
            value={
              clustering?.kdist?.[0]?.elbow_eps_km !== undefined
                ? clustering.kdist[0].elbow_eps_km.toFixed(2)
                : "—"
            }
            unit="km"
            note="Umbral geométrico de transición entre focos y dispersión."
          />
          <KpiCard
            label="Puntos evaluados"
            value={
              clustering ? clustering.n_evaluated.toLocaleString("es-CO") : "—"
            }
            unit={`de ${clustering ? clustering.n_total.toLocaleString("es-CO") : "—"}`}
            note={`Conjunto activo ${activeDataset} en EPSG:9377.`}
          />
        </div>

        <div className="dbscan-anim-bar" aria-label="Controles de animación DBSCAN">
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                if (!dbscanAnimState) return;
                if (dbscanAnimState.clampedStep >= dbscanAnimState.totalFrames) {
                  setStepIdx(0);
                  setPlaying(true);
                } else {
                  setPlaying((p) => !p);
                }
              }}
            >
              {playing ? (
                <Pause size={14} aria-hidden="true" />
              ) : (
                <Play size={14} aria-hidden="true" />
              )}
              <span>
                {playing
                  ? "Pausar"
                  : dbscanAnimState &&
                      dbscanAnimState.clampedStep >= dbscanAnimState.totalFrames
                    ? "Animar expansión"
                    : "Reproducir"}
              </span>
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => {
                setPlaying(false);
                setStepIdx((s) =>
                  Math.min(dbscanAnimState?.totalFrames ?? 0, s + 1)
                );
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
                setStepIdx(dbscanAnimState?.totalFrames ?? 0);
              }}
            >
              <Zap size={14} aria-hidden="true" />
              <span>Resultado final</span>
            </button>
          </div>

          <div className="controls-row" style={{ marginBlockEnd: 0 }}>
            <label className="control-field">
              <span>Radio ε: {mapEpsKm} km</span>
              <input
                type="range"
                min={5}
                max={50}
                step={1}
                value={mapEpsKm}
                onChange={(e) => setMapEpsKm(Number(e.target.value))}
              />
            </label>
            <label className="control-field">
              <span>Mínimo minPts: {mapMinPts}</span>
              <input
                type="range"
                min={5}
                max={25}
                step={1}
                value={mapMinPts}
                onChange={(e) => setMapMinPts(Number(e.target.value))}
              />
            </label>
            <label className="control-field">
              <span>Velocidad</span>
              <select
                value={animSpeed}
                onChange={(e) => setAnimSpeed(Number(e.target.value))}
              >
                <option value={0.5}>0.5×</option>
                <option value={1}>1×</option>
                <option value={2}>2×</option>
                <option value={4}>4×</option>
              </select>
            </label>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", alignItems: "center" }}>
            <button
              type="button"
              className={`btn ${mapEpsKm === 12 && mapMinPts === 15 ? "btn-primary" : ""}`}
              onClick={() => {
                setMapEpsKm(12);
                setMapMinPts(15);
              }}
            >
              Codo k-dist (12 km · 15)
            </button>
            <button
              type="button"
              className={`btn ${mapEpsKm === 8 && mapMinPts === 12 ? "btn-primary" : ""}`}
              onClick={() => {
                setMapEpsKm(8);
                setMapMinPts(12);
              }}
            >
              Núcleos densos (8 km · 12)
            </button>
            <button
              type="button"
              className={`btn ${mapEpsKm === 20 && mapMinPts === 15 ? "btn-primary" : ""}`}
              onClick={() => {
                setMapEpsKm(20);
                setMapMinPts(15);
              }}
            >
              Base capítulo (20 km · 15)
            </button>
            <label style={{ fontSize: "0.78rem", display: "flex", alignItems: "center", gap: "0.3rem", marginInlineStart: "0.35rem" }}>
              <input
                type="checkbox"
                checked={showEpsCircles}
                onChange={(e) => setShowEpsCircles(e.target.checked)}
              />
              <span>Radio ε en expansión</span>
            </label>
            <label style={{ fontSize: "0.78rem", display: "flex", alignItems: "center", gap: "0.3rem" }}>
              <input
                type="checkbox"
                checked={showHulls}
                onChange={(e) => setShowHulls(e.target.checked)}
              />
              <span>Envolventes de clúster</span>
            </label>
            <label style={{ fontSize: "0.78rem", display: "flex", alignItems: "center", gap: "0.3rem" }}>
              <input
                type="checkbox"
                checked={useSubsample}
                onChange={(e) => setUseSubsample(e.target.checked)}
              />
              <span>Muestra rápida (2.500 pts)</span>
            </label>
          </div>
        </div>

        {dbscanAnimState ? (
          <div className="dbscan-stat-pills" style={{ marginBlockEnd: "0.75rem" }}>
            <span className="badge-pill">
              Paso {dbscanAnimState.clampedStep} / {dbscanAnimState.totalFrames}
            </span>
            <span className="badge-pill">
              Clústeres activos: {dbscanAnimState.nClustersActive}
            </span>
            <span className="badge-pill">
              Núcleos: {dbscanAnimState.nCore.toLocaleString("es-CO")}
            </span>
            <span className="badge-pill">
              Borde: {dbscanAnimState.nBorder.toLocaleString("es-CO")}
            </span>
            <span className="badge-pill">
              Ruido (−1): {dbscanAnimState.nNoise.toLocaleString("es-CO")}
            </span>
            <span className="kpi-note" style={{ margin: 0, alignSelf: "center" }}>
              {dbscanAnimState.activeFrameNote}
            </span>
          </div>
        ) : null}

        <div className="panel-grid-asymmetric">
          <SpatialMapCanvas
            title={`Clústeres y ruido DBSCAN (${activeDataset} · ε = ${mapEpsKm} km, minPts = ${mapMinPts})`}
            basemap={basemap}
            dbscanAnimOverlay={dbscanAnimState?.overlay ?? null}
            clusterHulls={showHulls && dbTrace ? dbTrace.hulls : null}
            clusterPrefix="Clúster"
          />
          <KdistElbowChart
            rows={clustering?.kdist ?? []}
            pattern={activeDataset}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DbscanStabilityHeatmap
            grid={clustering?.stability_grid ?? []}
            pattern={activeDataset}
          />
        </div>

        <div style={{ marginBlockStart: "1rem" }}>
          <DataTable
            caption={`Análisis de sensibilidad paramétrica DBSCAN (ε × minPts · ${activeDataset})`}
            rows={clustering?.stability_grid ?? []}
            columns={stabilityCols}
            exportTable="dbscan_stability_grid"
            exportLabel="Descargar CSV"
          />
        </div>

        <div style={{ marginBlockStart: "0.85rem" }}>
          <MathBlock
            {...TOPIC_FORMULAS.cap4_dbscan}
            workedExample={dbscanExample}
            compact
          />
        </div>

        <div className="interpretation-box">
          <strong>Lectura DBSCAN y sensibilidad ({activeDataset}):</strong>{" "}
          {interp.dbscan}
        </div>
      </div>
    </div>
  );

  return (
    <ChapterShell
      copy={CHAPTERS_COPY.cap4}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap4DbscanTheoryLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}

