import { useEffect, useRef } from "react";
import { Download, X } from "lucide-react";
import type { FigureMetaItem } from "../../types/api";
import { resolveAssetUrl } from "../../api/client";

interface FigureDialogProps {
  figure: FigureMetaItem | null;
  onClose: () => void;
}

export function FigureDialog({ figure, onClose }: FigureDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (figure) {
      if (!dlg.open) dlg.showModal();
    } else if (dlg.open) {
      dlg.close();
    }
  }, [figure]);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    let pressedOutside = false;
    const isOutside = (e: PointerEvent) => {
      const r = dlg.getBoundingClientRect();
      return (
        e.clientX < r.left ||
        e.clientX > r.right ||
        e.clientY < r.top ||
        e.clientY > r.bottom
      );
    };
    const onDown = (e: PointerEvent) => {
      pressedOutside = isOutside(e);
    };
    const onUp = (e: PointerEvent) => {
      if (pressedOutside && isOutside(e)) {
        dlg.close();
      }
      pressedOutside = false;
    };
    dlg.addEventListener("pointerdown", onDown);
    dlg.addEventListener("pointerup", onUp);
    return () => {
      dlg.removeEventListener("pointerdown", onDown);
      dlg.removeEventListener("pointerup", onUp);
    };
  }, []);

  const fileName = figure
    ? figure.png_path.split("/").pop() ?? `${figure.figure_id}.png`
    : "";
  const svgName = figure
    ? figure.svg_path.split("/").pop() ?? `${figure.figure_id}.svg`
    : "";
  const pdfName = figure
    ? figure.pdf_path.split("/").pop() ?? `${figure.figure_id}.pdf`
    : "";

  return (
    <dialog
      ref={dialogRef}
      className="sci-dialog"
      aria-labelledby="figure-dialog-title"
      onClose={onClose}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      {figure ? (
        <div className="dialog-inner">
          <div className="dialog-head">
            <h1 id="figure-dialog-title" className="dialog-title">
              {figure.title_es}
            </h1>
            <button
              type="button"
              className="btn"
              onClick={() => dialogRef.current?.close()}
              aria-label="Cerrar visor de figura"
            >
              <X size={15} aria-hidden="true" />
              <span>Cerrar</span>
            </button>
          </div>
          <div className="dialog-body">
            <figure style={{ margin: 0 }}>
              <img
                src={resolveAssetUrl(`/figures/${fileName}`)}
                alt={figure.title_es}
                style={{
                  display: "block",
                  inlineSize: "100%",
                  blockSize: "auto",
                  borderRadius: "4px",
                  border: "1px solid var(--border)",
                }}
              />
              <figcaption
                className="kpi-note"
                style={{ marginBlockStart: "0.65rem" }}
              >
                Sistema de referencia: {figure.crs} · Unidades: {figure.units} ·
                Resolución: {figure.dpi} ppp
              </figcaption>
            </figure>
            <div
              className="controls-row"
              style={{ marginBlockStart: "0.85rem", marginBlockEnd: 0 }}
            >
              <a
                className="btn"
                href={resolveAssetUrl(`/figures/${svgName}`)}
                download={svgName}
              >
                <Download size={14} aria-hidden="true" />
                <span>SVG vectorial</span>
              </a>
              <a
                className="btn"
                href={resolveAssetUrl(`/figures/${pdfName}`)}
                download={pdfName}
              >
                <Download size={14} aria-hidden="true" />
                <span>PDF</span>
              </a>
              <a
                className="btn"
                href={resolveAssetUrl(`/figures/${fileName}`)}
                download={fileName}
              >
                <Download size={14} aria-hidden="true" />
                <span>PNG (300 ppp)</span>
              </a>
            </div>
          </div>
        </div>
      ) : null}
    </dialog>
  );
}
