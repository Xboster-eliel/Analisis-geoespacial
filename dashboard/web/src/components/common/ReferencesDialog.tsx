import { useEffect, useMemo, useRef, useState } from "react";
import { ExternalLink, X } from "lucide-react";
import type { ReferenceItem } from "../../types/api";

interface ReferencesDialogProps {
  open: boolean;
  references: ReferenceItem[];
  initialFilterKey?: string | null;
  onClose: () => void;
}

export function ReferencesDialog({
  open,
  references,
  initialFilterKey,
  onClose,
}: ReferencesDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");

  useEffect(() => {
    if (open && initialFilterKey) {
      setQuery(initialFilterKey);
      setCategory("all");
    } else if (open && !initialFilterKey) {
      setQuery("");
    }
  }, [open, initialFilterKey]);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (open) {
      if (!dlg.open) dlg.showModal();
    } else if (dlg.open) {
      dlg.close();
    }
  }, [open]);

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

  const categories = useMemo(
    () => Array.from(new Set(references.map((r) => r.category))),
    [references]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return references.filter((r) => {
      if (category !== "all" && r.category !== category) return false;
      if (!q) return true;
      return (
        r.key.toLowerCase().includes(q) ||
        r.apa_citation.toLowerCase().includes(q) ||
        r.category.toLowerCase().includes(q)
      );
    });
  }, [references, query, category]);

  return (
    <dialog
      ref={dialogRef}
      className="sci-dialog"
      aria-labelledby="ref-dialog-title"
      onClose={onClose}
      {...({ closedby: "any" } as Record<string, string>)}
    >
      <div className="dialog-inner">
        <div className="dialog-head">
          <h1 id="ref-dialog-title" className="dialog-title">
            Referencias bibliográficas (APA 7 · {references.length} fuentes)
          </h1>
          <button
            type="button"
            className="btn"
            onClick={() => dialogRef.current?.close()}
            aria-label="Cerrar referencias bibliográficas"
          >
            <X size={15} aria-hidden="true" />
            <span>Cerrar</span>
          </button>
        </div>

        <div className="dialog-body">
          <div className="controls-row">
            <label className="control-field" style={{ flex: "1 1 220px" }}>
              <span>Buscar por autor, clave o palabra</span>
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ej. Baddeley, Robledo, Aristizábal, GET..."
              />
            </label>

            <label className="control-field" style={{ minInlineSize: "210px" }}>
              <span>Categoría temática</span>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option value="all">Todas ({references.length})</option>
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <ul
            style={{
              listStyle: "none",
              padding: 0,
              margin: 0,
              display: "grid",
              gap: "0.75rem",
            }}
          >
            {filtered.map((ref) => (
              <li
                key={ref.key}
                style={{
                  padding: "0.75rem 0.9rem",
                  border: "1px solid var(--border)",
                  borderRadius: "var(--radius-sm)",
                  background: "var(--surface-alt)",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: "0.5rem",
                    flexWrap: "wrap",
                    marginBlockEnd: "0.25rem",
                  }}
                >
                  <span className="tnum" style={{ fontSize: "0.75rem", color: "var(--accent)" }}>
                    [{ref.key}]
                  </span>
                  <span className="kpi-note">{ref.category}</span>
                </div>
                <p style={{ margin: "0 0 0.35rem", fontSize: "0.86rem" }}>
                  {ref.apa_citation}
                </p>
                {ref.url ? (
                  <a
                    href={ref.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      gap: "0.25rem",
                      fontSize: "0.78rem",
                      color: "var(--accent)",
                    }}
                  >
                    <span>Fuente verificada</span>
                    <ExternalLink size={12} aria-hidden="true" />
                  </a>
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </dialog>
  );
}
