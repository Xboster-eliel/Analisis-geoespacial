import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Flame,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import { apiClient } from "../api/client";
import type {
  BasemapData,
  ChapterId,
  ReplayCatalogResponse,
  ReplayStepItem,
  ReplayYearResponse,
} from "../types/api";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { McsReplayCanvas } from "../components/charts/McsReplayCanvas";

interface ChapterReplayMcsProps {
  basemap: BasemapData | null;
  onSelectChapter: (chapter: ChapterId) => void;
}

interface ActiveStormTableRow extends ReplayStepItem {
  phaseLabel: string;
  interpretation: string;
}

const DEFAULT_BOUNDS: [number, number, number, number] = [4430, 1940, 5025, 2660];

function formatUtcAndCot(isoUtc: string): { cot: string; utc: string } {
  if (!isoUtc) return { cot: "—", utc: "—" };
  const ms = Date.parse(isoUtc);
  if (Number.isNaN(ms)) return { cot: isoUtc, utc: isoUtc };
  const dUtc = new Date(ms);
  const dCot = new Date(ms - 5 * 3600 * 1000);
  const fmt = (d: Date) =>
    `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}-${String(
      d.getUTCDate()
    ).padStart(2, "0")} ${String(d.getUTCHours()).padStart(2, "0")}:00`;
  return { cot: `${fmt(dCot)} UTC-5`, utc: `${fmt(dUtc)} UTC` };
}

function classifyPhase(p: number): string {
  if (p < 1 / 3) return "Inicial";
  if (p < 2 / 3) return "Madura";
  return "Disipación";
}

function interpretStormRow(row: ReplayStepItem): string {
  const phase = classifyPhase(row.p);
  const intensityTier =
    row.pp >= 50
      ? "convección severa extrema (≥ 50 mm/h)"
      : row.pp >= 10
        ? "lluvia convectiva intensa (≥ 10 mm/h)"
        : "precipitación moderada o estratiforme (< 10 mm/h)";
  const edgeNote =
    row.bt === 1
      ? "En contacto con borde de W: el área observada puede estar parcialmente truncada."
      : "Escudo íntegramente contenido dentro de W.";
  return `Fase ${phase.toLowerCase()} (p = ${row.p.toFixed(2)}, paso ${row.st}/${row.dur} h) con ${intensityTier}. ${edgeNote} Desfase centroide–escudo: ${row.off.toFixed(1)} km.`;
}

export function ChapterReplayMcs({
  basemap,
  onSelectChapter,
}: ChapterReplayMcsProps) {
  const [catalog, setCatalog] = useState<ReplayCatalogResponse | null>(null);
  const [yearData, setYearData] = useState<ReplayYearResponse | null>(null);
  const [loadingYear, setLoadingYear] = useState(false);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  const [activeYear, setActiveYear] = useState<number>(2013);
  const [activeEpisodeId, setActiveEpisodeId] = useState<string>("mam_2013");
  const [windowStartIso, setWindowStartIso] = useState<string>("2013-04-17T22:00:00Z");
  const [windowSpanHours, setWindowSpanHours] = useState<number>(48);
  const [minPpFilter, setMinPpFilter] = useState<number>(0);

  const [framePos, setFramePos] = useState<number>(0);
  const [playing, setPlaying] = useState<boolean>(false);
  const [speedMult, setSpeedMult] = useState<number>(2);
  const [selectedTrackId, setSelectedTrackId] = useState<string | null>(null);

  const [showSupport1, setShowSupport1] = useState<boolean>(true);
  const [showSupport2, setShowSupport2] = useState<boolean>(true);
  const [showSupport3, setShowSupport3] = useState<boolean>(true);
  const [colorMode, setColorMode] = useState<"max_pp" | "phase">("max_pp");
  const [trailHours, setTrailHours] = useState<number>(8);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getReplayCatalog()
      .then((cat) => {
        if (cancelled) return;
        setCatalog(cat);
        const firstEp = cat.featured_episodes?.[0];
        if (firstEp) {
          setActiveEpisodeId(firstEp.id);
          setActiveYear(firstEp.year);
          setWindowStartIso(firstEp.start_utc);
          const spanH = Math.max(
            24,
            Math.round(
              (Date.parse(firstEp.end_utc) - Date.parse(firstEp.start_utc)) / 3600000
            ) + 1
          );
          setWindowSpanHours(spanH);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setLoadErr(err instanceof Error ? err.message : String(err));
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoadingYear(true);
    setLoadErr(null);
    apiClient
      .getReplayYear(activeYear)
      .then((yd) => {
        if (cancelled) return;
        setYearData(yd);
        setLoadingYear(false);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setLoadingYear(false);
          setLoadErr(err instanceof Error ? err.message : String(err));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeYear]);

  // Calcula los índices horarios de yearData dentro de la ventana temporal activa
  const windowIndices = useMemo<number[]>(() => {
    if (!yearData || yearData.hours.length === 0) return [];
    const hrs = yearData.hours;
    if (windowSpanHours >= 9000) {
      return hrs.map((_, i) => i);
    }
    const startMs = Date.parse(windowStartIso);
    let startIdx = 0;
    if (!Number.isNaN(startMs)) {
      const found = hrs.findIndex((h) => Date.parse(h) >= startMs);
      startIdx = found >= 0 ? found : 0;
    }
    const endMs = Date.parse(hrs[startIdx]) + (windowSpanHours - 1) * 3600 * 1000;
    const out: number[] = [];
    for (let i = startIdx; i < hrs.length; i++) {
      if (Date.parse(hrs[i]) <= endMs) {
        out.push(i);
      } else {
        break;
      }
    }
    return out.length > 0 ? out : [startIdx];
  }, [yearData, windowStartIso, windowSpanHours]);

  useEffect(() => {
    setFramePos((prev) =>
      windowIndices.length === 0 ? 0 : Math.min(prev, windowIndices.length - 1)
    );
  }, [windowIndices]);

  // Bucle de reproducción automática controlado por speedMult
  useEffect(() => {
    if (!playing || windowIndices.length <= 1) return;
    const intervalMs =
      speedMult === 1 ? 500 : speedMult === 2 ? 250 : speedMult === 4 ? 130 : 75;
    const timer = window.setInterval(() => {
      setFramePos((prev) => (prev + 1 >= windowIndices.length ? 0 : prev + 1));
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [playing, speedMult, windowIndices.length]);

  const currentHourIdx = windowIndices[framePos] ?? 0;
  const currentHourIso = yearData?.hours[currentHourIdx] ?? "";
  const timeClock = formatUtcAndCot(currentHourIso);

  const activeSteps = useMemo<ReplayStepItem[]>(() => {
    if (!yearData) return [];
    const raw = yearData.by_hour[currentHourIdx] ?? [];
    if (minPpFilter <= 0) return raw;
    return raw.filter((s) => s.pp >= minPpFilter);
  }, [yearData, currentHourIdx, minPpFilter]);

  // Serie temporal precomputada sobre toda la ventana para la gráfica interactiva
  const windowSeries = useMemo(() => {
    if (!yearData) return [];
    return windowIndices.map((hIdx, pos) => {
      const arr = (yearData.by_hour[hIdx] ?? []).filter((s) => s.pp >= minPpFilter);
      let peakPp = 0;
      let totalArea = 0;
      for (const item of arr) {
        if (item.pp > peakPp) peakPp = item.pp;
        totalArea += item.a;
      }
      return {
        pos,
        hIdx,
        iso: yearData.hours[hIdx],
        nSys: arr.length,
        peakPp,
        totalArea,
      };
    });
  }, [yearData, windowIndices, minPpFilter]);

  const maxWindowPeakPp = useMemo(() => {
    let best = 10;
    for (const pt of windowSeries) {
      if (pt.peakPp > best) best = pt.peakPp;
    }
    return best;
  }, [windowSeries]);

  const currentStats = useMemo(() => {
    const nSys = activeSteps.length;
    let totalArea = 0;
    let peakPp = 0;
    let sumP = 0;
    for (const s of activeSteps) {
      totalArea += s.a;
      if (s.pp > peakPp) peakPp = s.pp;
      sumP += s.p;
    }
    return {
      nSys,
      totalArea,
      peakPp,
      meanP: nSys > 0 ? sumP / nSys : 0,
    };
  }, [activeSteps]);

  const selectedStormStep = useMemo(() => {
    if (!selectedTrackId) return null;
    return activeSteps.find((s) => s.t === selectedTrackId) ?? null;
  }, [activeSteps, selectedTrackId]);

  const selectedTrackMeta =
    selectedTrackId && yearData ? yearData.tracks[selectedTrackId] ?? null : null;

  const activeTableRows = useMemo<ActiveStormTableRow[]>(
    () =>
      activeSteps.map((s) => ({
        ...s,
        phaseLabel: classifyPhase(s.p),
        interpretation: interpretStormRow(s),
      })),
    [activeSteps]
  );

  const stormCols: ColumnDef<ActiveStormTableRow>[] = useMemo(
    () => [
      {
        key: "t",
        label: "Trayectoria",
        isRowHeader: true,
        render: (r) => (
          <button
            type="button"
            className="btn"
            style={{
              padding: "0.18rem 0.5rem",
              minBlockSize: "26px",
              fontSize: "0.78rem",
              fontFamily: "var(--font-mono)",
            }}
            aria-pressed={selectedTrackId === r.t}
            onClick={() => setSelectedTrackId(selectedTrackId === r.t ? null : r.t)}
          >
            {r.t}
          </button>
        ),
      },
      {
        key: "st",
        label: "Paso / Duración",
        align: "right",
        render: (r) => <span className="tnum">{r.st} / {r.dur} h</span>,
      },
      {
        key: "p",
        label: "Fase p",
        render: (r) => (
          <span className="tnum">
            {r.phaseLabel} ({r.p.toFixed(2)})
          </span>
        ),
      },
      {
        key: "pp",
        label: "max_pp",
        unit: "mm/h",
        align: "right",
        render: (r) => <span className="tnum">{r.pp.toFixed(1)}</span>,
      },
      {
        key: "mp",
        label: "mean_pp",
        unit: "mm/h",
        align: "right",
        render: (r) => <span className="tnum">{r.mp.toFixed(2)}</span>,
      },
      {
        key: "a",
        label: "Área CCS",
        unit: "km²",
        align: "right",
        render: (r) => (
          <span className="tnum">{r.a.toLocaleString("es-CO")}</span>
        ),
      },
      {
        key: "off",
        label: "Desfase C–P",
        unit: "km",
        align: "right",
        render: (r) => <span className="tnum">{r.off.toFixed(1)}</span>,
      },
      {
        key: "interpretation",
        label: "Interpretación física",
        isInterpretation: true,
        render: (r) => r.interpretation,
      },
    ],
    [selectedTrackId]
  );

  const selectFeaturedEpisode = (epId: string) => {
    const ep = catalog?.featured_episodes.find((e) => e.id === epId);
    if (!ep) return;
    setPlaying(false);
    setActiveEpisodeId(ep.id);
    setActiveYear(ep.year);
    setWindowStartIso(ep.start_utc);
    const spanH = Math.max(
      24,
      Math.round((Date.parse(ep.end_utc) - Date.parse(ep.start_utc)) / 3600000) + 1
    );
    setWindowSpanHours(spanH);
    setFramePos(0);
    setSelectedTrackId(null);
  };

  const handleYearChange = (nextYear: number) => {
    setPlaying(false);
    setActiveEpisodeId("custom");
    setActiveYear(nextYear);
    setWindowStartIso(`${nextYear}-04-01T00:00:00Z`);
    setFramePos(0);
    setSelectedTrackId(null);
  };

  const jumpToMonth = (monthNum: number) => {
    setPlaying(false);
    setActiveEpisodeId("custom");
    const mStr = String(monthNum).padStart(2, "0");
    setWindowStartIso(`${activeYear}-${mStr}-01T00:00:00Z`);
    setFramePos(0);
  };

  const jumpToPeakHour = () => {
    if (windowSeries.length === 0) return;
    let bestPos = 0;
    let bestPp = -1;
    for (const pt of windowSeries) {
      if (pt.peakPp > bestPp) {
        bestPp = pt.peakPp;
        bestPos = pt.pos;
      }
    }
    setPlaying(false);
    setFramePos(bestPos);
  };

  const activeEpisodeObj = catalog?.featured_episodes.find(
    (e) => e.id === activeEpisodeId
  );

  // Muestra única de opciones de inicio dentro del año para navegación rápida por fecha
  const dayOptions = useMemo(() => {
    if (!yearData) return [];
    const seen = new Map<string, string>();
    for (const h of yearData.hours) {
      const dayKey = h.slice(0, 10);
      if (!seen.has(dayKey)) {
        seen.set(dayKey, h);
      }
    }
    return Array.from(seen.entries());
  }, [yearData]);

  return (
    <section aria-labelledby="replay-mcs-heading" className="stack">
      <div className="section-header">
        <p className="section-eyebrow">
          Visor 4D · Explorador Lagrangiano Completo ATRACKCS (2001–2020)
        </p>
        <h1 className="section-title" id="replay-mcs-heading">
          Evolución horaria interactiva de sistemas convectivos en tres soportes
        </h1>
        <p className="section-lead">
          Reproducción hora a hora sobre el dominio W en EPSG:9377 combinando los{" "}
          <strong>108,484 pasos horarios</strong> y{" "}
          <strong>11,531 trayectorias</strong> del catálogo real: centroides y estelas
          lagrangianas (Soporte I), envolventes convexas frías T_b ≤ 225 K (Soporte II) y
          píxeles físicos de máxima lluvia <code>id_xmax</code> (Soporte III).
        </p>
      </div>

      {loadErr ? (
        <div className="card" role="alert">
          <strong>Error al cargar el archivo horario de {activeYear}:</strong> {loadErr}
        </div>
      ) : null}

      {/* Selector de episodios curados y navegación libre 2001-2020 */}
      <div className="card stack">
        <div>
          <h2>Episodios emblemáticos en 1 clic (2001–2020)</h2>
          <p className="kpi-note">
            Selección directa de eventos reales de alto impacto o exploración libre de
            cualquier año y fecha de los 20 años del catálogo.
          </p>
        </div>

        <div className="controls-row" role="group" aria-label="Episodios curados ATRACKCS">
          {(catalog?.featured_episodes ?? []).map((ep) => (
            <button
              key={ep.id}
              type="button"
              className="btn"
              aria-pressed={activeEpisodeId === ep.id}
              onClick={() => selectFeaturedEpisode(ep.id)}
              title={ep.highlight}
            >
              <Flame size={14} aria-hidden="true" />
              <span>{ep.title}</span>
            </button>
          ))}
        </div>

        {activeEpisodeObj ? (
          <p className="kpi-note" style={{ margin: 0 }}>
            <strong>Nota del episodio:</strong> {activeEpisodeObj.highlight} (
            {activeEpisodeObj.n_tracks} trayectorias · {activeEpisodeObj.n_system_hours}{" "}
            sistema-horas · pico {activeEpisodeObj.peak_pp_mmh.toFixed(1)} mm/h).
          </p>
        ) : null}

        <div
          className="controls-row"
          style={{
            paddingBlockStart: "0.65rem",
            borderTop: "1px solid var(--border)",
            marginBlockEnd: 0,
          }}
        >
          <label className="control-field">
            <span>Año (2001–2020)</span>
            <select
              aria-label="Año del catálogo"
              value={activeYear}
              onChange={(e) => handleYearChange(Number(e.target.value))}
            >
              {(catalog?.years ?? Array.from({ length: 20 }, (_, i) => 2001 + i)).map(
                (y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                )
              )}
            </select>
          </label>

          <label className="control-field">
            <span>Ir a mes</span>
            <select
              aria-label="Ir a mes del año"
              value={windowStartIso.slice(5, 7)}
              onChange={(e) => jumpToMonth(Number(e.target.value))}
            >
              {[
                ["01", "Enero"],
                ["02", "Febrero"],
                ["03", "Marzo"],
                ["04", "Abril"],
                ["05", "Mayo"],
                ["06", "Junio"],
                ["07", "Julio"],
                ["08", "Agosto"],
                ["09", "Septiembre"],
                ["10", "Octubre"],
                ["11", "Noviembre"],
                ["12", "Diciembre"],
              ].map(([mVal, mName]) => (
                <option key={mVal} value={mVal}>
                  {mName}
                </option>
              ))}
            </select>
          </label>

          <label className="control-field">
            <span>Día de inicio ({activeYear})</span>
            <select
              aria-label="Día de inicio"
              value={windowStartIso.slice(0, 10)}
              onChange={(e) => {
                const match = dayOptions.find(([d]) => d === e.target.value);
                if (match) {
                  setPlaying(false);
                  setActiveEpisodeId("custom");
                  setWindowStartIso(match[1]);
                  setFramePos(0);
                }
              }}
            >
              {dayOptions.map(([dayStr]) => (
                <option key={dayStr} value={dayStr}>
                  {dayStr}
                </option>
              ))}
            </select>
          </label>

          <label className="control-field">
            <span>Ventana temporal</span>
            <select
              aria-label="Ventana temporal"
              value={windowSpanHours}
              onChange={(e) => {
                setPlaying(false);
                setActiveEpisodeId("custom");
                setWindowSpanHours(Number(e.target.value));
                setFramePos(0);
              }}
            >
              <option value={24}>24 horas</option>
              <option value={48}>48 horas</option>
              <option value={72}>72 horas</option>
              <option value={168}>7 días (168 h)</option>
              <option value={720}>30 días</option>
              <option value={9000}>Año completo ({activeYear})</option>
            </select>
          </label>

          <label className="control-field">
            <span>Filtro max_pp mínimo</span>
            <select
              aria-label="Filtro de precipitación máxima"
              value={minPpFilter}
              onChange={(e) => setMinPpFilter(Number(e.target.value))}
            >
              <option value={0}>Todos (≥ 0 mm/h)</option>
              <option value={10}>Intensos (≥ 10 mm/h)</option>
              <option value={25}>Muy intensos (≥ 25 mm/h)</option>
              <option value={50}>Extremos (≥ 50 mm/h)</option>
            </select>
          </label>
        </div>
      </div>

      {/* Reproductor + Panel de telemetría */}
      <div className="panel-grid-asymmetric">
        <div className="stack">
          <div className="card stack">
            <div
              className="controls-row"
              style={{ justifyContent: "space-between", marginBlockEnd: 0 }}
            >
              <div className="controls-row" style={{ marginBlockEnd: 0 }}>
                <button
                  type="button"
                  className="btn"
                  aria-pressed={playing}
                  disabled={loadingYear || windowIndices.length <= 1}
                  onClick={() => setPlaying((p) => !p)}
                >
                  {playing ? (
                    <Pause size={14} aria-hidden="true" />
                  ) : (
                    <Play size={14} aria-hidden="true" />
                  )}
                  <span>{playing ? "Pausar" : "Reproducir"}</span>
                </button>
                <button
                  type="button"
                  className="btn"
                  aria-label="Retroceder una hora"
                  disabled={windowIndices.length <= 1}
                  onClick={() => {
                    setPlaying(false);
                    setFramePos((p) => (p <= 0 ? windowIndices.length - 1 : p - 1));
                  }}
                >
                  <ChevronLeft size={14} aria-hidden="true" />
                  <span>-1 h</span>
                </button>
                <button
                  type="button"
                  className="btn"
                  aria-label="Avanzar una hora"
                  disabled={windowIndices.length <= 1}
                  onClick={() => {
                    setPlaying(false);
                    setFramePos((p) => (p + 1 >= windowIndices.length ? 0 : p + 1));
                  }}
                >
                  <span>+1 h</span>
                  <ChevronRight size={14} aria-hidden="true" />
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => {
                    setPlaying(false);
                    setFramePos(0);
                  }}
                >
                  <RotateCcw size={14} aria-hidden="true" />
                  <span>Inicio</span>
                </button>
                <button type="button" className="btn" onClick={jumpToPeakHour}>
                  <Activity size={14} aria-hidden="true" />
                  <span>Ir a pico P_max</span>
                </button>
              </div>

              <div className="controls-row" style={{ marginBlockEnd: 0 }}>
                <label className="control-field" style={{ flexDirection: "row", alignItems: "center", gap: "0.4rem" }}>
                  <span>Velocidad</span>
                  <select
                    aria-label="Velocidad de reproducción"
                    value={speedMult}
                    onChange={(e) => setSpeedMult(Number(e.target.value))}
                  >
                    <option value={1}>1×</option>
                    <option value={2}>2×</option>
                    <option value={4}>4×</option>
                    <option value={8}>8×</option>
                  </select>
                </label>
              </div>
            </div>

            <div style={{ display: "grid", gap: "0.35rem" }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "0.5rem",
                  fontSize: "0.86rem",
                }}
              >
                <strong className="tnum">
                  {loadingYear
                    ? `Cargando serie completa de ${activeYear}...`
                    : `${timeClock.cot} · (${timeClock.utc})`}
                </strong>
                <span className="kpi-note tnum">
                  Cuadro {windowIndices.length > 0 ? framePos + 1 : 0} /{" "}
                  {windowIndices.length}
                </span>
              </div>
              <input
                type="range"
                aria-label="Línea de tiempo horaria"
                min={0}
                max={Math.max(0, windowIndices.length - 1)}
                value={framePos}
                onChange={(e) => {
                  setPlaying(false);
                  setFramePos(Number(e.target.value));
                }}
                style={{ inlineSize: "100%" }}
              />
            </div>

            <div className="controls-row" style={{ marginBlockEnd: 0 }}>
              <button
                type="button"
                className="btn"
                aria-pressed={showSupport1}
                onClick={() => setShowSupport1((v) => !v)}
              >
                <span>Soporte I · Puntos y estelas</span>
              </button>
              <button
                type="button"
                className="btn"
                aria-pressed={showSupport2}
                onClick={() => setShowSupport2((v) => !v)}
              >
                <span>Soporte II · Envolventes CCS</span>
              </button>
              <button
                type="button"
                className="btn"
                aria-pressed={showSupport3}
                onClick={() => setShowSupport3((v) => !v)}
              >
                <span>Soporte III · Píxeles id_xmax</span>
              </button>
              <label className="control-field">
                <span>Color CCS</span>
                <select
                  aria-label="Esquema de color CCS"
                  value={colorMode}
                  onChange={(e) =>
                    setColorMode(e.target.value as "max_pp" | "phase")
                  }
                >
                  <option value="max_pp">Intensidad max_pp (mm/h)</option>
                  <option value="phase">Fase normalizada p ∈ [0, 1]</option>
                </select>
              </label>
              <label className="control-field">
                <span>Estela</span>
                <select
                  aria-label="Longitud de estela"
                  value={trailHours}
                  onChange={(e) => setTrailHours(Number(e.target.value))}
                >
                  <option value={4}>4 h</option>
                  <option value={8}>8 h</option>
                  <option value={24}>24 h</option>
                  <option value={999}>Completa</option>
                </select>
              </label>
            </div>
          </div>

          <McsReplayCanvas
            basemap={basemap}
            viewBoundsKm={catalog?.view_bounds_km ?? DEFAULT_BOUNDS}
            steps={activeSteps}
            tracks={yearData?.tracks ?? {}}
            currentHourIdx={currentHourIdx}
            selectedTrackId={selectedTrackId}
            onSelectTrack={setSelectedTrackId}
            showSupport1={showSupport1}
            showSupport2={showSupport2}
            showSupport3={showSupport3}
            colorMode={colorMode}
            trailHours={trailHours}
          />
        </div>

        {/* Columna derecha: KPIs vivos + Serie interactiva + Inspector */}
        <div className="stack">
          <div className="kpi-grid">
            <KpiCard
              label="Sistemas activos (hora)"
              value={String(currentStats.nSys)}
              note={`Año ${activeYear} (${yearData?.n_tracks ?? "—"} trayectorias)`}
            />
            <KpiCard
              label="Área CCS acumulada"
              value={`${(currentStats.totalArea / 1000).toFixed(1)}k`}
              unit="km²"
              note="Suma de escudos T_b ≤ 225 K activos"
            />
            <KpiCard
              label="Pico horario P_max"
              value={currentStats.peakPp.toFixed(1)}
              unit="mm/h"
              note="Máximo pixelado IMERG en la hora"
            />
            <KpiCard
              label="Fase normalizada media"
              value={currentStats.meanP.toFixed(2)}
              note={classifyPhase(currentStats.meanP)}
            />
          </div>

          <div className="card stack">
            <div>
              <h2>Serie temporal de intensidad en la ventana</h2>
              <p className="kpi-note">
                Hacé clic en cualquier punto de la curva para saltar directamente a esa
                hora.
              </p>
            </div>

            {windowSeries.length > 0 ? (
              <svg
                viewBox="0 0 420 155"
                role="img"
                aria-label="Serie horaria de precipitación máxima en la ventana seleccionada"
                style={{
                  inlineSize: "100%",
                  blockSize: "auto",
                  background: "var(--surface-alt)",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--border)",
                  cursor: "pointer",
                }}
                onClick={(ev) => {
                  const rect = ev.currentTarget.getBoundingClientRect();
                  if (rect.width <= 0) return;
                  const frac = Math.min(
                    1,
                    Math.max(0, (ev.clientX - rect.left - 24) / Math.max(1, rect.width - 36))
                  );
                  const pos = Math.round(frac * (windowSeries.length - 1));
                  setPlaying(false);
                  setFramePos(pos);
                }}
              >
                {(() => {
                  const padL = 32;
                  const padR = 12;
                  const padT = 14;
                  const padB = 22;
                  const wPlot = 420 - padL - padR;
                  const hPlot = 155 - padT - padB;
                  const nPts = Math.max(1, windowSeries.length - 1);
                  const pts = windowSeries.map((d, i) => {
                    const x = padL + (i / nPts) * wPlot;
                    const y = padT + hPlot * (1 - d.peakPp / maxWindowPeakPp);
                    return `${x.toFixed(1)},${y.toFixed(1)}`;
                  });
                  const areaPts = `${padL},${padT + hPlot} ${pts.join(" ")} ${(
                    padL + wPlot
                  ).toFixed(1)},${padT + hPlot}`;
                  const curX = padL + (framePos / nPts) * wPlot;
                  const curY =
                    padT +
                    hPlot *
                      (1 - (windowSeries[framePos]?.peakPp ?? 0) / maxWindowPeakPp);
                  return (
                    <>
                      <line
                        x1={padL}
                        y1={padT + hPlot}
                        x2={padL + wPlot}
                        y2={padT + hPlot}
                        stroke="var(--border)"
                      />
                      <text x={4} y={padT + 8} fontSize={9} fill="var(--muted)">
                        {maxWindowPeakPp.toFixed(0)}
                      </text>
                      <text x={14} y={padT + hPlot} fontSize={9} fill="var(--muted)">
                        0
                      </text>
                      <polygon points={areaPts} fill="rgba(213, 94, 0, 0.22)" />
                      <polyline
                        fill="none"
                        stroke="var(--oi-vermilion)"
                        strokeWidth={1.8}
                        points={pts.join(" ")}
                      />
                      <line
                        x1={curX}
                        y1={padT}
                        x2={curX}
                        y2={padT + hPlot}
                        stroke="var(--oi-blue)"
                        strokeWidth={1.4}
                      />
                      <circle cx={curX} cy={curY} r={4} fill="var(--oi-blue)" />
                      <text x={padL} y={150} fontSize={8.5} fill="var(--muted)">
                        Inicio ventana
                      </text>
                      <text
                        x={padL + wPlot}
                        y={150}
                        fontSize={8.5}
                        textAnchor="end"
                        fill="var(--muted)"
                      >
                        +{windowSeries.length - 1} h
                      </text>
                    </>
                  );
                })()}
              </svg>
            ) : null}
          </div>

          <div className="card stack">
            <div className="table-header-bar">
              <h2>Inspector de trayectoria seleccionada</h2>
              {selectedTrackId ? (
                <button
                  type="button"
                  className="btn"
                  style={{ minBlockSize: "26px", fontSize: "0.75rem" }}
                  onClick={() => setSelectedTrackId(null)}
                >
                  Limpiar selección
                </button>
              ) : null}
            </div>

            {selectedStormStep && selectedTrackMeta ? (
              <div style={{ display: "grid", gap: "0.4rem", fontSize: "0.86rem" }}>
                <div>
                  <strong>Track ID completo:</strong>{" "}
                  <code className="tnum">{selectedTrackMeta.id}</code>
                </div>
                <div>
                  <strong>Progreso del ciclo:</strong> paso {selectedStormStep.st} de{" "}
                  {selectedStormStep.dur} h (p = {selectedStormStep.p.toFixed(3)} ·{" "}
                  {classifyPhase(selectedStormStep.p)})
                </div>
                <div>
                  <strong>Precipitación:</strong> max_pp ={" "}
                  {selectedStormStep.pp.toFixed(2)} mm/h · mean_pp ={" "}
                  {selectedStormStep.mp.toFixed(2)} mm/h ({selectedStormStep.xm.length}{" "}
                  píxel(es) id_xmax)
                </div>
                <div>
                  <strong>Escudo CCS y soporte:</strong> área ={" "}
                  {selectedStormStep.a.toLocaleString("es-CO")} km² · desfase
                  centroide–polígono = {selectedStormStep.off.toFixed(2)} km ·{" "}
                  {selectedStormStep.bt === 1
                    ? "En contacto con borde W"
                    : "Interior completo en W"}
                </div>
              </div>
            ) : (
              <p className="kpi-note" style={{ margin: 0 }}>
                Seleccioná una envolvente o centroide en el mapa (o presioná un{" "}
                <code>Track ID</code> en la tabla inferior) para seguir su estela y
                auditar sus tres soportes geométricos en simultáneo.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Tabla de sistemas activos en el paso horario actual */}
      <div className="card">
        <div className="table-header-bar">
          <div>
            <h2>Sistemas convectivos activos en {timeClock.cot}</h2>
            <p className="kpi-note">
              Detalle cuantitativo e interpretación física por sistema presente en la
              hora seleccionada.
            </p>
          </div>
          <div className="controls-row" style={{ marginBlockEnd: 0 }}>
            <button
              type="button"
              className="btn"
              onClick={() => onSelectChapter("cap1")}
            >
              Ir a Cap. 1 · Centrografía
            </button>
            <button
              type="button"
              className="btn"
              onClick={() => onSelectChapter("cap11")}
            >
              Ir a Cap. 11 · Coropletas CCS
            </button>
          </div>
        </div>

        <DataTable
          caption={`Sistemas convectivos activos (${timeClock.cot})`}
          rows={activeTableRows}
          columns={stormCols}
        />
      </div>
    </section>
  );
}
