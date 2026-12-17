import { ArrowRight } from "lucide-react";
import { CHAPTER_NAV_ITEMS, MRDC_TABS, type ChapterCopy } from "../../content/chaptersCopy";
import type { ChapterId, MrdcSubtabId } from "../../types/api";
import { MathBlock } from "../common/MathBlock";

interface ChapterShellProps {
  copy: ChapterCopy;
  activeSubtab: MrdcSubtabId;
  onSelectSubtab: (tab: MrdcSubtabId) => void;
  onSelectChapter: (chapter: ChapterId) => void;
  resultsContent: React.ReactNode;
  resultsSummary?: React.ReactNode;
  discussionDynamic?: string[];
  conclusionDynamic?: string[];
  methodologyExtra?: React.ReactNode;
}

export function ChapterShell({
  copy,
  activeSubtab,
  onSelectSubtab,
  onSelectChapter,
  resultsContent,
  resultsSummary,
  discussionDynamic,
  conclusionDynamic,
  methodologyExtra,
}: ChapterShellProps) {
  const handleKeyDown = (e: React.KeyboardEvent, idx: number) => {
    if (e.key === "ArrowRight") {
      onSelectSubtab(MRDC_TABS[(idx + 1) % MRDC_TABS.length].id);
    } else if (e.key === "ArrowLeft") {
      onSelectSubtab(
        MRDC_TABS[(idx - 1 + MRDC_TABS.length) % MRDC_TABS.length].id
      );
    }
  };

  const currentIdx = CHAPTER_NAV_ITEMS.findIndex((c) => c.id === copy.id);
  const nextChapter =
    currentIdx >= 0 && currentIdx + 1 < CHAPTER_NAV_ITEMS.length
      ? CHAPTER_NAV_ITEMS[currentIdx + 1]
      : null;

  return (
    <section aria-labelledby={`${copy.id}-heading`}>
      <div className="section-header">
        <p className="section-eyebrow">{copy.eyebrow}</p>
        <h1 id={`${copy.id}-heading`} className="section-title">
          {copy.title}
        </h1>
        <p className="section-lead">{copy.lead}</p>
        <p className="kpi-note" style={{ marginBlockStart: "0.45rem" }}>
          Referencia de programa: {copy.mentorRef}
        </p>
      </div>

      <div
        className="tablist"
        role="tablist"
        aria-label={`Subhojas del ${copy.shortLabel}`}
      >
        {MRDC_TABS.map((tab, idx) => (
          <button
            key={tab.id}
            id={`${copy.id}-tab-${tab.id}`}
            type="button"
            role="tab"
            className="tab-btn"
            aria-selected={activeSubtab === tab.id}
            tabIndex={activeSubtab === tab.id ? 0 : -1}
            onClick={() => onSelectSubtab(tab.id)}
            onKeyDown={(e) => handleKeyDown(e, idx)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeSubtab === "metodologia" ? (
        <div
          role="tabpanel"
          aria-labelledby={`${copy.id}-tab-metodologia`}
          className="stack"
        >
          <div className="card">
            <h2>Diseño metodológico del capítulo</h2>
            {copy.methodology.intuitiveQuestion ? (
              <div className="plain-callout" style={{ marginBlockEnd: "0.75rem" }}>
                <strong>¿Qué pregunta responde?</strong>{" "}
                {copy.methodology.intuitiveQuestion}
              </div>
            ) : null}
            <p style={{ marginTop: 0 }}>
              {copy.methodology.plainExplanation ?? copy.methodology.summary}
            </p>
            {copy.methodology.stepByStep && copy.methodology.stepByStep.length > 0 ? (
              <div style={{ marginBlock: "0.85rem" }}>
                <h3>Cómo funciona paso a paso</h3>
                <ol
                  style={{
                    margin: 0,
                    paddingInlineStart: "1.25rem",
                    display: "grid",
                    gap: "0.45rem",
                  }}
                >
                  {copy.methodology.stepByStep.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </div>
            ) : null}
            <h3>Qué abarca este capítulo</h3>
            <ul
              style={{
                margin: 0,
                paddingInlineStart: "1.15rem",
                display: "grid",
                gap: "0.45rem",
              }}
            >
              {copy.methodology.bullets.map((b, i) => (
                <li key={i}>{b}</li>
              ))}
            </ul>
          </div>

          {copy.methodology.readingGuide &&
          copy.methodology.readingGuide.length > 0 ? (
            <div className="card">
              <h2>Guía rápida para interpretar los números y gráficos</h2>
              <p className="kpi-note" style={{ marginBlockEnd: "0.5rem" }}>
                Referencia directa para leer las tablas y mapas de la pestaña de
                Resultados sin necesidad de memorizar fórmulas.
              </p>
              <div className="reading-guide-grid">
                {copy.methodology.readingGuide.map((item, idx) => (
                  <div key={idx} className="reading-guide-item">
                    <span className="reading-guide-signal">{item.signal}</span>
                    <span style={{ fontSize: "0.83rem", color: "var(--ink)" }}>
                      {item.meaning}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ) : null}

          {methodologyExtra}

          <div className="panel-grid-2">
            {copy.methodology.equations.map((eq) => (
              <MathBlock
                key={eq.id}
                label={eq.label}
                latex={eq.latex}
                description={eq.description}
                plainTranslation={eq.plainTranslation}
                variables={eq.variables}
              />
            ))}
          </div>
        </div>
      ) : null}

      {activeSubtab === "resultados" ? (
        <div
          role="tabpanel"
          aria-labelledby={`${copy.id}-tab-resultados`}
          className="stack"
        >
          {resultsSummary}
          {resultsContent}
        </div>
      ) : null}

      {activeSubtab === "discusion" ? (
        <div
          role="tabpanel"
          aria-labelledby={`${copy.id}-tab-discusion`}
          className="stack"
        >
          {discussionDynamic && discussionDynamic.length > 0 ? (
            <div className="card">
              <h2>Hallazgos e interpretación cuantitativa del conjunto activo</h2>
              <div className="stack">
                {discussionDynamic.map((p, i) => (
                  <p key={i} style={{ margin: 0 }}>
                    {p}
                  </p>
                ))}
              </div>
            </div>
          ) : null}
          <div className="card">
            <h2>Discusión física y estadística</h2>
            <div className="stack">
              {copy.discussion.map((p, i) => (
                <p key={i} style={{ margin: 0 }}>
                  {p}
                </p>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {activeSubtab === "conclusion" ? (
        <div
          role="tabpanel"
          aria-labelledby={`${copy.id}-tab-conclusion`}
          className="stack"
        >
          {conclusionDynamic && conclusionDynamic.length > 0 ? (
            <div className="card">
              <h2>Conclusiones específicas del conjunto activo</h2>
              <ol
                style={{
                  margin: 0,
                  paddingInlineStart: "1.2rem",
                  display: "grid",
                  gap: "0.6rem",
                }}
              >
                {conclusionDynamic.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ol>
            </div>
          ) : null}
          <div className="card">
            <h2>Conclusiones generales del capítulo</h2>
            <ol
              style={{
                margin: 0,
                paddingInlineStart: "1.2rem",
                display: "grid",
                gap: "0.6rem",
              }}
            >
              {copy.conclusion.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ol>
          </div>

          {nextChapter ? (
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => onSelectChapter(nextChapter.id)}
              >
                <span>Continuar a {nextChapter.shortLabel}</span>
                <ArrowRight size={15} aria-hidden="true" />
              </button>
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
