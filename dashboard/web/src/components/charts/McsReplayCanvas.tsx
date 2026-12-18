import { memo, useEffect, useMemo, useRef, useState } from "react";
import { interpolateTurbo } from "d3-scale-chromatic";
import { Globe, Tag } from "lucide-react";
import { resolveAssetUrl } from "../../api/client";
import type {
  BasemapData,
  ReplayStepItem,
  ReplayTrackMeta,
} from "../../types/api";

interface McsReplayCanvasProps {
  basemap: BasemapData | null;
  viewBoundsKm: [number, number, number, number];
  steps: ReplayStepItem[];
  tracks: Record<string, ReplayTrackMeta>;
  currentHourIdx: number;
  selectedTrackId: string | null;
  onSelectTrack: (trackShortId: string | null) => void;
  showSupport1: boolean;
  showSupport2: boolean;
  showSupport3: boolean;
  colorMode: "max_pp" | "phase";
  trailHours: number;
}

function phaseColor(p: number): string {
  if (p < 1 / 3) return "#06b6d4";
  if (p < 2 / 3) return "#f59e0b";
  return "#e11d48";
}

function stepColor(step: ReplayStepItem, colorMode: "max_pp" | "phase"): string {
  if (colorMode === "phase") {
    return phaseColor(step.p);
  }
  const t = Math.min(1, Math.max(0, (step.pp - 2) / 76));
  return interpolateTurbo(t);
}

function pointInRing(x: number, y: number, ring: Array<[number, number]>): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0];
    const yi = ring[i][1];
    const xj = ring[j][0];
    const yj = ring[j][1];
    const intersect =
      yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi + 1e-12) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function drawStarMarker(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  outerR: number,
  innerR: number,
  spikes: number
) {
  let rot = (Math.PI / 2) * 3;
  const step = Math.PI / spikes;
  ctx.beginPath();
  ctx.moveTo(x, y - outerR);
  for (let i = 0; i < spikes; i++) {
    ctx.lineTo(x + Math.cos(rot) * outerR, y + Math.sin(rot) * outerR);
    rot += step;
    ctx.lineTo(x + Math.cos(rot) * innerR, y + Math.sin(rot) * innerR);
    rot += step;
  }
  ctx.lineTo(x, y - outerR);
  ctx.closePath();
}

export const McsReplayCanvas = memo(function McsReplayCanvas({
  basemap,
  viewBoundsKm,
  steps,
  tracks,
  currentHourIdx,
  selectedTrackId,
  onSelectTrack,
  showSupport1,
  showSupport2,
  showSupport3,
  colorMode,
  trailHours,
}: McsReplayCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [showSatellite, setShowSatellite] = useState(true);
  const [showLabels, setShowLabels] = useState(true);

  const bounds = useMemo<[number, number, number, number]>(() => {
    const b = basemap?.view_bounds_km;
    if (b && b.length === 4) {
      return [b[0], b[1], b[2], b[3]];
    }
    return viewBoundsKm;
  }, [basemap, viewBoundsKm]);

  const [xMin, yMin, xMax, yMax] = bounds;
  const spanX = Math.max(1, xMax - xMin);
  const spanY = Math.max(1, yMax - yMin);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = typeof window !== "undefined" ? Math.min(2, window.devicePixelRatio || 1) : 1;
    const cssW = Math.max(320, canvas.clientWidth || 620);
    const cssH = Math.round((cssW * spanY) / spanX);
    if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
    }

    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, cssW, cssH);

    const toPxX = (xKm: number) => ((xKm - xMin) / spanX) * cssW;
    const toPxY = (yKm: number) => ((yMax - yKm) / spanY) * cssH;

    // 1. Capas vectoriales base (costa, departamentos y ventana W)
    if (basemap) {
      ctx.strokeStyle = showSatellite ? "rgba(226, 232, 240, 0.35)" : "rgba(100, 116, 139, 0.4)";
      ctx.lineWidth = 0.7;
      for (const line of basemap.admin1_lines ?? []) {
        if (line.length < 2) continue;
        ctx.beginPath();
        ctx.moveTo(toPxX(line[0][0]), toPxY(line[0][1]));
        for (let i = 1; i < line.length; i++) {
          ctx.lineTo(toPxX(line[i][0]), toPxY(line[i][1]));
        }
        ctx.stroke();
      }

      ctx.strokeStyle = showSatellite ? "rgba(241, 245, 249, 0.65)" : "rgba(51, 65, 85, 0.75)";
      ctx.lineWidth = 1.1;
      for (const line of basemap.coastline ?? []) {
        if (line.length < 2) continue;
        ctx.beginPath();
        ctx.moveTo(toPxX(line[0][0]), toPxY(line[0][1]));
        for (let i = 1; i < line.length; i++) {
          ctx.lineTo(toPxX(line[i][0]), toPxY(line[i][1]));
        }
        ctx.stroke();
      }

      const wRing = basemap.window_w?.rings?.[0] ?? [];
      if (wRing.length >= 2) {
        ctx.save();
        ctx.setLineDash([6, 4]);
        ctx.strokeStyle = showSatellite ? "#38bdf8" : "#0284c7";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(toPxX(wRing[0][0]), toPxY(wRing[0][1]));
        for (let i = 1; i < wRing.length; i++) {
          ctx.lineTo(toPxX(wRing[i][0]), toPxY(wRing[i][1]));
        }
        ctx.closePath();
        ctx.stroke();
        ctx.restore();
      }
    }

    // 2. Soporte II: Envolventes convexas frías (Tb <= 225 K)
    if (showSupport2) {
      for (const s of steps) {
        const isSel = selectedTrackId === s.t;
        const col = stepColor(s, colorMode);
        for (const ring of s.poly) {
          if (ring.length < 3) continue;
          ctx.beginPath();
          ctx.moveTo(toPxX(ring[0][0]), toPxY(ring[0][1]));
          for (let i = 1; i < ring.length; i++) {
            ctx.lineTo(toPxX(ring[i][0]), toPxY(ring[i][1]));
          }
          ctx.closePath();
          ctx.save();
          ctx.globalAlpha = isSel ? 0.54 : 0.36;
          ctx.fillStyle = col;
          ctx.fill();
          ctx.restore();

          ctx.strokeStyle = isSel ? "#fef08a" : col;
          ctx.lineWidth = isSel ? 2.8 : 1.7;
          ctx.stroke();
        }
      }
    }

    // 3. Soporte I: Estelas lagrangianas y centroides horarios
    if (showSupport1) {
      const minHistHour = trailHours >= 900 ? -1 : currentHourIdx - trailHours;
      for (const s of steps) {
        const isSel = selectedTrackId === s.t;
        const meta = tracks[s.t];
        if (meta && meta.pts.length >= 2) {
          const hist = meta.pts.filter(
            ([hIdx]) => hIdx <= currentHourIdx && hIdx >= minHistHour
          );
          if (hist.length >= 2) {
            ctx.beginPath();
            ctx.moveTo(toPxX(hist[0][1]), toPxY(hist[0][2]));
            for (let i = 1; i < hist.length; i++) {
              ctx.lineTo(toPxX(hist[i][1]), toPxY(hist[i][2]));
            }
            ctx.strokeStyle = isSel
              ? "#fde047"
              : showSatellite
                ? "rgba(224, 242, 254, 0.85)"
                : "rgba(15, 23, 42, 0.8)";
            ctx.lineWidth = isSel ? 2.8 : 1.7;
            ctx.stroke();
          }
        }

        const cxPx = toPxX(s.cx);
        const cyPx = toPxY(s.cy);
        ctx.beginPath();
        ctx.arc(cxPx, cyPx, isSel ? 6.2 : 4.3, 0, Math.PI * 2);
        ctx.fillStyle = isSel ? "#fde047" : "#ffffff";
        ctx.fill();
        ctx.strokeStyle = "#0f172a";
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }
    }

    // 4. Soporte III: Píxeles físicos de máxima intensidad (id_xmax)
    if (showSupport3) {
      for (const s of steps) {
        const isSel = selectedTrackId === s.t;
        for (const [xmX, xmY] of s.xm) {
          const px = toPxX(xmX);
          const py = toPxY(xmY);
          drawStarMarker(ctx, px, py, isSel ? 8.2 : 6.4, isSel ? 3.8 : 2.9, 5);
          ctx.fillStyle = "#fde047";
          ctx.fill();
          ctx.strokeStyle = "#7c2d12";
          ctx.lineWidth = 1.1;
          ctx.stroke();
        }
      }
    }

    ctx.restore();
  }, [
    basemap,
    xMin,
    yMax,
    spanX,
    spanY,
    steps,
    tracks,
    currentHourIdx,
    selectedTrackId,
    showSupport1,
    showSupport2,
    showSupport3,
    showSatellite,
    colorMode,
    trailHours,
  ]);

  const handleCanvasClick = (ev: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const dataX = xMin + ((ev.clientX - rect.left) / rect.width) * spanX;
    const dataY = yMax - ((ev.clientY - rect.top) / rect.height) * spanY;

    let bestTrack: string | null = null;
    let bestDist = 24;
    for (const s of steps) {
      const d = Math.hypot(s.cx - dataX, s.cy - dataY);
      if (d < bestDist) {
        bestDist = d;
        bestTrack = s.t;
      }
    }
    if (!bestTrack) {
      for (const s of steps) {
        if (s.poly.some((ring) => pointInRing(dataX, dataY, ring))) {
          bestTrack = s.t;
          break;
        }
      }
    }
    onSelectTrack(bestTrack);
  };

  return (
    <div className="map-card">
      <div className="map-toolbar">
        <div>
          <strong style={{ fontSize: "0.94rem" }}>
            Mapa dinámico sincronizado · Tres soportes en EPSG:9377
          </strong>
          <div className="kpi-note">
            Clic sobre cualquier escudo o centroide para inspeccionar su trayectoria completa
          </div>
        </div>
        <div className="controls-row" style={{ marginBlockEnd: 0 }}>
          <button
            type="button"
            className="btn"
            aria-pressed={showSatellite}
            onClick={() => setShowSatellite((v) => !v)}
          >
            <Globe size={14} aria-hidden="true" />
            <span>Satélite</span>
          </button>
          {showSatellite ? (
            <button
              type="button"
              className="btn"
              aria-pressed={showLabels}
              onClick={() => setShowLabels((v) => !v)}
            >
              <Tag size={14} aria-hidden="true" />
              <span>Etiquetas</span>
            </button>
          ) : null}
        </div>
      </div>

      <div
        className="map-stage"
        style={{
          aspectRatio: `${spanX} / ${spanY}`,
          background: showSatellite ? "#09111e" : "var(--surface-alt)",
        }}
      >
        {showSatellite ? (
          <img
            src={resolveAssetUrl("/api/maps/basemap-satellite.jpg")}
            alt=""
            style={{
              position: "absolute",
              inset: 0,
              inlineSize: "100%",
              blockSize: "100%",
              objectFit: "fill",
              zIndex: 1,
              pointerEvents: "none",
              userSelect: "none",
            }}
          />
        ) : null}

        <canvas
          ref={canvasRef}
          onClick={handleCanvasClick}
          style={{
            position: "absolute",
            inset: 0,
            inlineSize: "100%",
            blockSize: "100%",
            display: "block",
            zIndex: 2,
            cursor: "crosshair",
          }}
        />

        {showSatellite && showLabels ? (
          <img
            src={resolveAssetUrl("/api/maps/basemap-labels.png")}
            alt=""
            style={{
              position: "absolute",
              inset: 0,
              inlineSize: "100%",
              blockSize: "100%",
              objectFit: "fill",
              zIndex: 3,
              pointerEvents: "none",
              userSelect: "none",
              opacity: 0.55,
            }}
          />
        ) : null}
      </div>

      <div
        className="controls-row"
        style={{
          marginBlockStart: "0.65rem",
          marginBlockEnd: 0,
          justifyContent: "space-between",
          fontSize: "0.78rem",
        }}
      >
        {colorMode === "max_pp" ? (
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <span className="kpi-note">Escala max_pp (mm/h): 2</span>
            <span
              style={{
                display: "inline-block",
                inlineSize: "130px",
                blockSize: "10px",
                borderRadius: "4px",
                background:
                  "linear-gradient(90deg, #30123b 0%, #28bbec 28%, #a2fc3c 54%, #fb8022 78%, #7a0403 100%)",
              }}
            />
            <span className="kpi-note">78+ mm/h</span>
          </div>
        ) : (
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <span>
              <strong style={{ color: "#06b6d4" }}>■</strong> Inicial (0 ≤ p &lt; 1/3)
            </span>
            <span>
              <strong style={{ color: "#f59e0b" }}>■</strong> Madura (1/3 ≤ p &lt; 2/3)
            </span>
            <span>
              <strong style={{ color: "#e11d48" }}>■</strong> Final (p ≥ 2/3)
            </span>
          </div>
        )}
        <span className="kpi-note">
          ● Centroide/estela (I) · ⬢ Escudo frío CCS (II) · ★ Píxel id_xmax (III)
        </span>
      </div>
    </div>
  );
});
