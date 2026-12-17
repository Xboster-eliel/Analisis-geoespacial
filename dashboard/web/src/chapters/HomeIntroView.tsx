import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { CHAPTER_NAV_ITEMS, DATASET_OPTIONS, HOME_COPY } from "../content/chaptersCopy";
import { interpretCatalogRow } from "../content/tableInterpretations";
import { apiClient } from "../api/client";
import type {
  BasemapData,
  ChapterId,
  DatasetCatalogItem,
  DatasetId,
  OverviewResponse,
} from "../types/api";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { SpatialMapCanvas } from "../components/charts/SpatialMapCanvas";

interface HomeIntroViewProps {
  overview: OverviewResponse | null;
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectDataset: (dataset: DatasetId) => void;
  onSelectChapter: (chapter: ChapterId) => void;
  onOpenFigure: (figureId: string) => void;
}

export function HomeIntroView({
  overview,
  basemap,
  activeDataset,
  onSelectDataset,
  onSelectChapter,
  onOpenFigure,
}: HomeIntroViewProps) {
  const study = overview?.study;
  const chapters = CHAPTER_NAV_ITEMS.filter((c) => c.id !== "inicio");
  const [catalog, setCatalog] = useState<DatasetCatalogItem[]>([]);

  useEffect(() => {
    apiClient
      .getParametricCatalog()
      .then((res) => setCatalog(res.datasets ?? []))
      .catch(() => { });
  }, []);

  const currentOpt =
    DATASET_OPTIONS.find((d) => d.id === activeDataset) ?? DATASET_OPTIONS[0];
  const currentMeta = catalog.find((c) => c.id === activeDataset);

  const catalogCols: ColumnDef<DatasetCatalogItem>[] = [
    {
      key: "id",
      label: "Conjunto",
      isRowHeader: true,
      render: (r) => (
        <button
          type="button"
          className="btn"
          onClick={() => onSelectDataset(r.id)}
          style={{
            minBlockSize: "26px",
            padding: "0.15rem 0.5rem",
            fontSize: "0.78rem",
            background: r.id === activeDataset ? "var(--accent)" : undefined,
            color: r.id === activeDataset ? "var(--surface)" : undefined,
            borderColor: r.id === activeDataset ? "var(--accent)" : undefined,
          }}
        >
          <strong className="tnum">
            {r.id === "P6_1" ? "P6.1" : r.id === "P6_2" ? "P6.2" : r.id}
          </strong>
        </button>
      ),
    },
    {
      key: "label",
      label: "Definición",
      render: (r) => r.label,
    },
    {
      key: "n_points",
      label: "Eventos (n)",
      align: "right",
      sortValue: (r) => r.n_points,
      render: (r) => r.n_points.toLocaleString("es-CO"),
    },
    {
      key: "primary_mark",
      label: "Marca asociada",
      render: (r) => `${r.primary_mark} (${r.primary_mark_unit})`,
    },
    {
      key: "description",
      label: "Definición del patrón",
      render: (r) => r.description,
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretCatalogRow(r),
    },
  ];

  return (
    <section aria-labelledby="home-heading" className="stack">
      <div className="section-header">
        <p className="section-eyebrow">{HOME_COPY.eyebrow}</p>
        <h1 id="home-heading" className="section-title">
          {HOME_COPY.title}
        </h1>
        <p className="section-lead">{HOME_COPY.lead}</p>
      </div>

      <div className="kpi-grid">
        <KpiCard
          label="Conjunto paramétrico activo"
          value={
            currentOpt.id === "P6_1"
              ? "P6.1"
              : currentOpt.id === "P6_2"
                ? "P6.2"
                : currentOpt.id
          }
          unit={
            currentMeta
              ? `${currentMeta.n_points.toLocaleString("es-CO")} pts`
              : currentOpt.nLabel
          }
          note={currentMeta?.label ?? currentOpt.label}
        />
        <KpiCard
          label="Trayectorias únicas (2001–2020)"
          value={(study?.n_tracks ?? 11531).toLocaleString("es-CO")}
          unit="sistemas"
          note="108.484 pasos totales (P3); 1.212 sistemas longevos D >= 15 h (P6.2)."
        />
        <KpiCard
          label="Ventana formal W"
          value={(study?.window_area_km2 ?? 296021.12).toLocaleString("es-CO", {
            maximumFractionDigits: 2,
          })}
          unit="km² (EPSG:9377)"
          note="Perímetro |∂W| = 2.189,80 km; 24 polígonos departamentales/marítimos GADM 4.1."
        />
        <KpiCard
          label="Cobertura temática"
          value={String(chapters.length)}
          unit="capítulos (#/10–#/21)"
          note="Tema 1 (1.1 Patrones de puntos · 1.2 GLM) y Tema 2 (Datos Areales: Coropletas, 2.0 GLM Areales geometry, W/GISA/LISA, Regresión, Regímenes/Multinivel, GWR/MGWR, SAR y CAR)."
        />
      </div>

      <div className="panel-grid-2">
        {HOME_COPY.processVsPattern.map((item) => (
          <div key={item.title} className="card">
            <h2>{item.title}</h2>
            <p style={{ margin: 0 }}>{item.body}</p>
          </div>
        ))}
      </div>

      <div className="card">
        <h2>Síntesis de hallazgos transversales del programa</h2>
        <div className="panel-grid-2" style={{ marginBlockStart: "0.5rem" }}>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>1 · Centrografía y extensión (#/10/07–12):</strong> La nube
            convectiva exhibe asimetría entre centro medio y mediana espacial con
            eje mayor SDE orientado a ~61°–65° y traslado neto de 39,1 km entre P1
            y P2, mientras la Forma Alfa ajusta la huella real frente al Casco
            Convexo.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>2 · CSR, cuadrantes y departamentos (#/10/13–25):</strong> Las
            pruebas QStatistic rechazan la simulación nula aleatoria en todas las
            particiones (VMR &gt; 1), destacando altas densidades en departamentos
            reales (Antioquia, Córdoba, Bolívar, Chocó) reproducidas por hex-binning,
            KDE multi-h y Poisson log-lineal.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>3 · Distancia y alfabeto de Ripley (#/10/26–33):</strong> El
            diagnóstico normal de Clark–Evans (R = 0,640 en P1), el perfil ANN
            multi-orden y las funciones K, L, G y F frente a CSR sitúan los siete
            conjuntos en régimen agrupado.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>4 · DBSCAN y regionalización (#/10/34–57):</strong> La
            sensibilidad de DBSCAN en (ε, minPts) separa núcleos densos y ruido,
            mientras Ward, K-Means (gráficas duales PCA/Silhouette) y KNN(k) cuantifican el equilibrio entre similitud
            de atributos y continuidad territorial.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>5 · Tema 1.2 · Modelos GLM (#/11/00–24):</strong>{" "}
            La malla de 20 × 20 km (775 celdas en W) contrasta Regresión Lineal Gaussiana (OLS),
            Regresión Logística (Odds Ratios, ROC–AUC, CV 5-fold), Poisson con offset de área,
            Binomial Negativa para sobredispersión y Ceros Inflados (ZIP / ZINB).
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>6 · Tema 2 · Datos Areales (Máscaras geometry): Coropletas y 2.0 GLM Areales (#/12–#/13 + 2.0):</strong>{" "}
            Superposición poligonal exacta de las máscaras reales (mcs_qc.parquet) sobre 24 departamentos y 775 celdas:
            coropletas (9 esquemas mapclassify + ADCM + histograma KDE) seguidas por el bloque 2.0 de Modelos GLM Areales
            (Gaussiano OLS, Logístico Binomial, Poisson con offset log(A_i), Binomial Negativa NB2 y Ceros Inflados ZIP/ZINB sobre excedencias).
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>7 · Tema 2 · Pesos W, GISA, LISA y Heterogeneidad Espacial (#/14–#/18):</strong>{" "}
            Grafos W, I global de Moran, LISA local HH/LL con FDR, diagnósticos de Anselin sobre OLS, Paradoja de Simpson, efectos fijos, regímenes con prueba de Chow,
            modelos jerárquicos (ICC) y regresiones locales GWR/MGWR adaptativas y multiescala.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>8 · Tema 2 · Dependencia Espacial: Familias SAR y CAR (#/19–21):</strong>{" "}
            Taxonomía completa OLS → SLX → SAR → SEM → SDM → SDEM → SAC con impactos Directo/Spillover/Total,
            y modelos condicionales CAR, ICAR, Leroux y BYM con matriz de precisión dispersa Q = D − W.
          </div>
          <div className="interpretation-box" style={{ marginBlockStart: 0 }}>
            <strong>9 · Tema 3 · Superficies Continuas, Kriging y Procesos Gaussianos (#14_Kriging · #15_GP):</strong>{" "}
            Retención física A2.2 de max_pp (id_xmax), interpolación determinística (Voronoi, Delaunay, IDW),
            variografía robusta/direccional, Kriging SK/OK/UK y Procesos Gaussianos exactos (8 kernels ARD, equivalencia GP↔Kriging, GPC y LGCP).
          </div>
        </div>
      </div>

      <div className="panel-grid-asymmetric">
        <SpatialMapCanvas
          title="Dominio formal de observación W sobre base satelital (EPSG:9377, km)"
          basemap={basemap}
          onOpenStaticFigure={() => onOpenFigure("fig01_dominio_ventana_w")}
          staticFigureLabel="Ver mapa de dominio W"
        />

        <div className="card">
          <h2>Realizaciones analíticas parametrizables (P1–P6.2)</h2>
          <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
            Pulse cualquier fila para activar el conjunto correspondiente en los
            {" "}{chapters.length} capítulos del programa.
          </p>
          <DataTable
            caption="Definición de los siete conjuntos P1 a P6.2 sobre el catálogo convectivo"
            rows={catalog}
            columns={catalogCols}
          />
        </div>
      </div>

      <div className="card">
        <h2>Estructura temática completa (#/10–#/21 · Metodología · Resultados · Discusión · Conclusión)</h2>
        <p className="kpi-note" style={{ marginBlockEnd: "0.85rem" }}>
          Cada capítulo actualiza dinámicamente sus mapas, curvas y tablas según
          el conjunto activo seleccionado ({currentOpt.shortLabel}).
        </p>

        <h3 style={{ marginBlockEnd: "0.5rem" }}>Tema 1 · 1.1 Análisis de Patrones de Puntos (Cap. 1–5 · #/10)</h3>
        <div className="question-list" style={{ marginBlockEnd: "1.15rem" }}>
          {chapters
            .filter((ch) => ["cap1", "cap2", "cap3", "cap4", "cap5"].includes(ch.id))
            .map((ch) => (
              <button
                key={ch.id}
                type="button"
                className="question-card"
                onClick={() => onSelectChapter(ch.id)}
              >
                <span className="question-id">{ch.shortLabel}</span>
                <span className="question-title">{ch.fullTitle}</span>
                <p className="question-desc">{ch.mentorTopic}</p>
                <span
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.3rem",
                    marginTop: "auto",
                    fontSize: "0.8rem",
                    fontWeight: 600,
                    color: "var(--accent)",
                  }}
                >
                  <span>Abrir capítulo</span>
                  <ArrowRight size={14} aria-hidden="true" />
                </span>
              </button>
            ))}
        </div>

        <h3 style={{ marginBlockEnd: "0.5rem" }}>Tema 1 · 1.2 Modelos Lineales Generalizados · GLM (Cap. 6–10 · #/11)</h3>
        <div className="question-list" style={{ marginBlockEnd: "1.15rem" }}>
          {chapters
            .filter((ch) => ["cap6", "cap7", "cap8", "cap9", "cap10"].includes(ch.id))
            .map((ch) => (
              <button
                key={ch.id}
                type="button"
                className="question-card"
                onClick={() => onSelectChapter(ch.id)}
              >
                <span className="question-id">{ch.shortLabel}</span>
                <span className="question-title">{ch.fullTitle}</span>
                <p className="question-desc">{ch.mentorTopic}</p>
                <span
                  style={{
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.3rem",
                    marginTop: "auto",
                    fontSize: "0.8rem",
                    fontWeight: 600,
                    color: "var(--accent)",
                  }}
                >
                  <span>Abrir capítulo</span>
                  <ArrowRight size={14} aria-hidden="true" />
                </span>
              </button>
            ))}
        </div>

        {chapters.some((ch) =>
          [
            "cap11",
            "cap20_gauss",
            "cap20_logit",
            "cap20_pois",
            "cap20_nb",
            "cap20_zi",
            "cap12",
            "cap13",
            "cap14",
            "cap15",
            "cap16",
            "cap17",
            "cap18",
          ].includes(ch.id as string)
        ) ? (
          <>
            <h3 style={{ marginBlockEnd: "0.5rem" }}>Tema 2 · Datos Areales: Geovisualización (Cap. 11)</h3>
            <div className="question-list" style={{ marginBlockEnd: "1.15rem" }}>
              {chapters
                .filter((ch) => ch.id === "cap11")
                .map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    className="question-card"
                    onClick={() => onSelectChapter(ch.id)}
                  >
                    <span className="question-id">{ch.shortLabel}</span>
                    <span className="question-title">{ch.fullTitle}</span>
                    <p className="question-desc">{ch.mentorTopic}</p>
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.3rem",
                        marginTop: "auto",
                        fontSize: "0.8rem",
                        fontWeight: 600,
                        color: "var(--accent)",
                      }}
                    >
                      <span>Abrir capítulo</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </span>
                  </button>
                ))}
            </div>

            <h3 style={{ marginBlockEnd: "0.5rem" }}>Tema 2 · 2.0 Modelos GLM Areales (máscaras poligonales geometry)</h3>
            <div className="question-list" style={{ marginBlockEnd: "1.15rem" }}>
              {chapters
                .filter((ch) =>
                  ["cap20_gauss", "cap20_logit", "cap20_pois", "cap20_nb", "cap20_zi"].includes(
                    ch.id as string
                  )
                )
                .map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    className="question-card"
                    onClick={() => onSelectChapter(ch.id)}
                  >
                    <span className="question-id">{ch.shortLabel}</span>
                    <span className="question-title">{ch.fullTitle}</span>
                    <p className="question-desc">{ch.mentorTopic}</p>
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.3rem",
                        marginTop: "auto",
                        fontSize: "0.8rem",
                        fontWeight: 600,
                        color: "var(--accent)",
                      }}
                    >
                      <span>Abrir capítulo</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </span>
                  </button>
                ))}
            </div>

            <h3 style={{ marginBlockEnd: "0.5rem" }}>Tema 2 · Estructura, Heterogeneidad y Dependencia Espacial (Cap. 12–18 · #/14–#/21)</h3>
            <div className="question-list">
              {chapters
                .filter((ch) =>
                  ["cap12", "cap13", "cap14", "cap15", "cap16", "cap17", "cap18"].includes(
                    ch.id as string
                  )
                )
                .map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    className="question-card"
                    onClick={() => onSelectChapter(ch.id)}
                  >
                    <span className="question-id">{ch.shortLabel}</span>
                    <span className="question-title">{ch.fullTitle}</span>
                    <p className="question-desc">{ch.mentorTopic}</p>
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.3rem",
                        marginTop: "auto",
                        fontSize: "0.8rem",
                        fontWeight: 600,
                        color: "var(--accent)",
                      }}
                    >
                      <span>Abrir capítulo</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </span>
                  </button>
                ))}
            </div>
          </>
        ) : null}

        {chapters.some((ch) =>
          [
            "cap19_det",
            "cap20_vario",
            "cap21_kriging",
            "cap22_gp_foundations",
            "cap23_gp_kriging_ext",
          ].includes(ch.id as string)
        ) ? (
          <>
            <h3 style={{ marginBlock: "1.15rem 0.5rem" }}>
              Tema 3 · Análisis de Superficies y Geoestadística (Cap. 19–23 · #14_Kriging · #15_GP)
            </h3>
            <div className="question-list">
              {chapters
                .filter((ch) =>
                  [
                    "cap19_det",
                    "cap20_vario",
                    "cap21_kriging",
                    "cap22_gp_foundations",
                    "cap23_gp_kriging_ext",
                  ].includes(ch.id as string)
                )
                .map((ch) => (
                  <button
                    key={ch.id}
                    type="button"
                    className="question-card"
                    onClick={() => onSelectChapter(ch.id)}
                  >
                    <span className="question-id">{ch.shortLabel}</span>
                    <span className="question-title">{ch.fullTitle}</span>
                    <p className="question-desc">{ch.mentorTopic}</p>
                    <span
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: "0.3rem",
                        marginTop: "auto",
                        fontSize: "0.8rem",
                        fontWeight: 600,
                        color: "var(--accent)",
                      }}
                    >
                      <span>Abrir capítulo</span>
                      <ArrowRight size={14} aria-hidden="true" />
                    </span>
                  </button>
                ))}
            </div>
          </>
        ) : null}
      </div>
    </section>
  );
}

