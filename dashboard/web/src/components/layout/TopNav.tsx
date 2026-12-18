import { useEffect, useState } from "react";
import {
  BookMarked,
  BookOpen,
  FileDown,
  FileText,
  Menu,
  Monitor,
  Moon,
  Sun,
  X,
} from "lucide-react";
import { IS_STATIC_MODE, resolveAssetUrl } from "../../api/client";
import { CHAPTER_NAV_ITEMS, DATASET_OPTIONS } from "../../content/chaptersCopy";
import type { ChapterId, DatasetId } from "../../types/api";

export type ThemePreference = "system" | "light" | "dark";

interface TopNavProps {
  activeChapter: ChapterId;
  onSelectChapter: (chapter: ChapterId) => void;
  activeDataset: DatasetId;
  onSelectDataset: (dataset: DatasetId) => void;
  onOpenReferences: () => void;
  theme: ThemePreference;
  onCycleTheme: () => void;
}

export function TopNav({
  activeChapter,
  onSelectChapter,
  activeDataset,
  onSelectDataset,
  onOpenReferences,
  theme,
  onCycleTheme,
}: TopNavProps) {
  const [isOpen, setIsOpen] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return new URLSearchParams(window.location.search).get("nav") === "open";
  });

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setIsOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen]);

  const themeLabel =
    theme === "system" ? "Sistema" : theme === "light" ? "Claro" : "Oscuro";
  const currentChap =
    CHAPTER_NAV_ITEMS.find((c) => c.id === activeChapter) ??
    CHAPTER_NAV_ITEMS[0];
  const currentDs =
    DATASET_OPTIONS.find((d) => d.id === activeDataset) ?? DATASET_OPTIONS[0];

  return (
    <>
      <button
        type="button"
        className="sidebar-launcher"
        aria-expanded={isOpen}
        aria-controls="app-sidebar-drawer"
        aria-label="Abrir panel de navegación"
        onClick={() => setIsOpen(true)}
      >
        <Menu size={16} aria-hidden="true" />
        <span>Menú</span>
        <span className="sidebar-launcher-sep" aria-hidden="true">
          |
        </span>
        <span>{currentChap.shortLabel}</span>
        <span className="sidebar-launcher-sep" aria-hidden="true">
          ·
        </span>
        <span className="sidebar-launcher-ds">
          {currentDs.shortLabel} ({currentDs.nLabel})
        </span>
      </button>

      {isOpen ? (
        <div
          className="sidebar-backdrop"
          aria-hidden="true"
          onClick={() => setIsOpen(false)}
        />
      ) : null}

      <aside
        id="app-sidebar-drawer"
        className="app-sidebar"
        data-open={isOpen ? "true" : "false"}
        aria-label="Panel lateral de navegación y parametrización"
      >
        <div className="sidebar-top">
          <div className="brand-block">
            <span className="brand-title">
              Sistemas Convectivos · Puntos Marcados
            </span>
            <span className="brand-sub">
              Colombia (2001–2020) · EPSG:9377 · MRDC
            </span>
          </div>
          <button
            type="button"
            className="btn"
            aria-label="Contraer panel de navegación"
            onClick={() => setIsOpen(false)}
            style={{ minBlockSize: "30px", padding: "0.2rem 0.45rem" }}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <nav aria-label="Capítulos de análisis espacial: Tema 1, Tema 2 y Tema 3">
          <p className="sidebar-section-label">Tema 1 · 1.1 Patrones de Puntos (Cap. 1–5)</p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) =>
              ["inicio", "replay_mcs", "cap1", "cap2", "cap3", "cap4", "cap5"].includes(item.id)
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>

          <p className="sidebar-section-label" style={{ marginBlockStart: "0.75rem" }}>
            Tema 1 · 1.2 Modelos GLM (Cap. 6–10)
          </p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) =>
              ["cap6", "cap7", "cap8", "cap9", "cap10"].includes(item.id)
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>

          <p className="sidebar-section-label" style={{ marginBlockStart: "0.75rem" }}>
            Tema 2 · Datos Areales · Geovisualización (Cap. 11)
          </p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) => item.id === "cap11").map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>

          <p className="sidebar-section-label" style={{ marginBlockStart: "0.75rem" }}>
            Tema 2 · 2.0 Modelos GLM Areales (geometry)
          </p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) =>
              ["cap20_gauss", "cap20_logit", "cap20_pois", "cap20_nb", "cap20_zi"].includes(
                item.id as string
              )
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>

          <p className="sidebar-section-label" style={{ marginBlockStart: "0.75rem" }}>
            Tema 2 · Estructura y Modelos Espaciales (Cap. 12–18)
          </p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) =>
              ["cap12", "cap13", "cap14", "cap15", "cap16", "cap17", "cap18"].includes(
                item.id as string
              )
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>

          <p className="sidebar-section-label" style={{ marginBlockStart: "0.75rem" }}>
            Tema 3 · Superficies, Kriging y GP (Cap. 19–23)
          </p>
          <div className="sidebar-nav-list">
            {CHAPTER_NAV_ITEMS.filter((item) =>
              [
                "cap19_det",
                "cap20_vario",
                "cap21_kriging",
                "cap22_gp_foundations",
                "cap23_gp_kriging_ext",
              ].includes(item.id as string)
            ).map((item) => (
              <button
                key={item.id}
                type="button"
                className="sidebar-nav-btn"
                aria-current={activeChapter === item.id ? "page" : undefined}
                onClick={() => {
                  onSelectChapter(item.id);
                  setIsOpen(false);
                }}
                title={item.mentorTopic}
              >
                <span>{item.shortLabel}</span>
              </button>
            ))}
          </div>
        </nav>

        <div role="group" aria-label="Selector paramétrico de conjunto de datos">
          <p className="sidebar-section-label">
            Conjunto paramétrico activo
          </p>
          <div className="sidebar-ds-list">
            {DATASET_OPTIONS.map((ds) => {
              const selected = activeDataset === ds.id;
              return (
                <button
                  key={ds.id}
                  type="button"
                  className="sidebar-ds-btn"
                  aria-pressed={selected}
                  onClick={() => onSelectDataset(ds.id)}
                  title={`${ds.label} (${ds.nLabel} · ${ds.kind})`}
                >
                  <span>{ds.shortLabel}</span>
                  <span className="sidebar-ds-meta">{ds.nLabel}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="sidebar-footer">
          <button
            type="button"
            className="btn"
            onClick={() => {
              setIsOpen(false);
              onOpenReferences();
            }}
            aria-label="Abrir referencias bibliográficas APA 7"
          >
            <BookOpen size={15} aria-hidden="true" />
            <span>Referencias</span>
          </button>

          <a
            className="btn"
            href={IS_STATIC_MODE ? "../" : "https://xboster-eliel.github.io/Analisis-geoespacial/"}
            target={IS_STATIC_MODE ? "_self" : "_blank"}
            rel={IS_STATIC_MODE ? undefined : "noopener noreferrer"}
            title="Ir al Libro interpretativo en Jupyter Book"
          >
            <BookMarked size={15} aria-hidden="true" />
            <span>Libro</span>
          </a>

          <a
            className="btn"
            href={
              IS_STATIC_MODE
                ? "../articulo/"
                : "https://xboster-eliel.github.io/Analisis-geoespacial/articulo/"
            }
            target={IS_STATIC_MODE ? "_self" : "_blank"}
            rel={IS_STATIC_MODE ? undefined : "noopener noreferrer"}
            title="Leer el artículo científico Q1 en inglés (Atmospheric Research)"
          >
            <FileText size={15} aria-hidden="true" />
            <span>Artículo</span>
          </a>

          <a
            className="btn"
            href={resolveAssetUrl("/reports/libro_patrones_puntos_mcs_parte_01.pdf")}
            target="_blank"
            rel="noopener noreferrer"
          >
            <FileDown size={15} aria-hidden="true" />
            <span>PDF</span>
          </a>

          <button
            type="button"
            className="btn"
            onClick={onCycleTheme}
            aria-label={`Cambiar tema de color (actual: ${themeLabel})`}
            title={`Tema: ${themeLabel}`}
          >
            {theme === "light" ? (
              <Sun size={15} aria-hidden="true" />
            ) : theme === "dark" ? (
              <Moon size={15} aria-hidden="true" />
            ) : (
              <Monitor size={15} aria-hidden="true" />
            )}
            <span>{themeLabel}</span>
          </button>
        </div>
      </aside>
    </>
  );
}
