import katex from "katex";

export interface WorkedExampleSpec {
  title: string;
  geometryNote?: string;
  steps: string[];
  interpretation: string;
}

interface MathBlockProps {
  label: string;
  latex: string;
  description?: string;
  plainTranslation?: string;
  variables?: Array<{ symbol: string; meaning: string }>;
  workedExample?: WorkedExampleSpec | null;
  compact?: boolean;
}

export function MathBlock({
  label,
  latex,
  description,
  plainTranslation,
  variables,
  workedExample,
  compact = false,
}: MathBlockProps) {
  const html = katex.renderToString(latex, {
    displayMode: true,
    throwOnError: false,
    strict: "ignore",
  });

  return (
    <div className={compact ? "math-card math-card--inline" : "math-card"}>
      {compact ? (
        <div className="math-inline-head">
          <span className="badge-pill">Fórmula y cálculo</span>
          <h4>{label}</h4>
        </div>
      ) : (
        <h3>{label}</h3>
      )}
      {description ? <p className="kpi-note">{description}</p> : null}
      <div
        className="math-display"
        aria-label={label}
        dangerouslySetInnerHTML={{ __html: html }}
      />
      {plainTranslation ? (
        <div className="plain-callout">
          <strong>En palabras sencillas:</strong> {plainTranslation}
        </div>
      ) : null}
      {variables && variables.length > 0 ? (
        <dl className="var-legend">
          {variables.map((v) => {
            const symHtml = katex.renderToString(v.symbol, {
              displayMode: false,
              throwOnError: false,
              strict: "ignore",
            });
            return (
              <div key={v.symbol} style={{ display: "contents" }}>
                <dt dangerouslySetInnerHTML={{ __html: symHtml }} />
                <dd>{v.meaning}</dd>
              </div>
            );
          })}
        </dl>
      ) : null}

      {workedExample ? (
        <div className="worked-example-box">
          <div className="worked-example-head">
            <span className="badge-pill">Ejemplo numérico paso a paso</span>
            <strong>{workedExample.title}</strong>
          </div>
          {workedExample.geometryNote ? (
            <p className="kpi-note" style={{ marginBlockStart: "0.2rem" }}>
              {workedExample.geometryNote}
            </p>
          ) : null}
          <ol className="worked-steps tnum">
            {workedExample.steps.map((st, idx) => (
              <li key={idx}>{st}</li>
            ))}
          </ol>
          <p className="worked-reading">
            <strong>Lectura práctica:</strong> {workedExample.interpretation}
          </p>
        </div>
      ) : null}
    </div>
  );
}
