import { useEffect, useState } from "react";
import { apiClient } from "./api/client";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  FigureMetaItem,
  OverviewResponse,
  ReferencesPayload,
} from "./types/api";
import { TopNav, type ThemePreference } from "./components/layout/TopNav";
import { ReferencesDialog } from "./components/common/ReferencesDialog";
import { FigureDialog } from "./components/common/FigureDialog";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { HomeIntroView } from "./chapters/HomeIntroView";
import { ChapterReplayMcs } from "./chapters/ChapterReplayMcs";
import { Chapter1FirstOrder } from "./chapters/Chapter1FirstOrder";
import { Chapter2DistanceCsr } from "./chapters/Chapter2DistanceCsr";
import { Chapter3DensityClustering } from "./chapters/Chapter3DensityClustering";
import { Chapter4MarkedRegionalization } from "./chapters/Chapter4MarkedRegionalization";
import { Chapter5MarkedTemporal } from "./chapters/Chapter5MarkedTemporal";
import { Chapter6GaussianGlm } from "./chapters/Chapter6GaussianGlm";
import { Chapter7LogisticGlm } from "./chapters/Chapter7LogisticGlm";
import { Chapter8PoissonGlm } from "./chapters/Chapter8PoissonGlm";
import { Chapter9NegBinGlm } from "./chapters/Chapter9NegBinGlm";
import { Chapter10ZeroInflatedGlm } from "./chapters/Chapter10ZeroInflatedGlm";
import { Chapter11ArealChoropleth } from "./chapters/Chapter11ArealChoropleth";
import { Chapter12ArealWeightsGisa } from "./chapters/Chapter12ArealWeightsGisa";
import { Chapter13ArealLisa } from "./chapters/Chapter13ArealLisa";
import { Chapter14SpatialRegressionBase } from "./chapters/Chapter14SpatialRegressionBase";
import { Chapter15SpatialRegimesMultilevel } from "./chapters/Chapter15SpatialRegimesMultilevel";
import { Chapter16GwrMgwr } from "./chapters/Chapter16GwrMgwr";
import { Chapter17SarModels } from "./chapters/Chapter17SarModels";
import { Chapter18CarModels } from "./chapters/Chapter18CarModels";
import { Chapter19SurfaceDeterministic } from "./chapters/Chapter19SurfaceDeterministic";
import { Chapter20Variography } from "./chapters/Chapter20Variography";
import { Chapter21KrigingValidation } from "./chapters/Chapter21KrigingValidation";
import { Chapter22GpFoundations } from "./chapters/Chapter22GpFoundations";
import { Chapter23GpKrigingExtensions } from "./chapters/Chapter23GpKrigingExtensions";

const VALID_CHAPTERS: ChapterId[] = [
  "inicio",
  "replay_mcs",
  "cap1",
  "cap2",
  "cap3",
  "cap4",
  "cap5",
  "cap6",
  "cap7",
  "cap8",
  "cap9",
  "cap10",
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
  "cap19_det",
  "cap20_vario",
  "cap21_kriging",
  "cap22_gp_foundations",
  "cap23_gp_kriging_ext",
];

const VALID_DATASETS: DatasetId[] = [
  "P1",
  "P2",
  "P3",
  "P4",
  "P5",
  "P6_1",
  "P6_2",
];

function readInitialParam<T extends string>(
  key: string,
  allowed: T[],
  fallback: T
): T {
  if (typeof window === "undefined") return fallback;
  const val = new URLSearchParams(window.location.search).get(key);
  return val && allowed.includes(val as T) ? (val as T) : fallback;
}

export function App() {
  const [activeChapter, setActiveChapter] = useState<ChapterId>(() =>
    readInitialParam("cap", VALID_CHAPTERS, "inicio")
  );
  const [activeDataset, setActiveDataset] = useState<DatasetId>(() =>
    readInitialParam("ds", VALID_DATASETS, "P1")
  );
  const [theme, setTheme] = useState<ThemePreference>("system");

  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [basemap, setBasemap] = useState<BasemapData | null>(null);
  const [refsPayload, setRefsPayload] = useState<ReferencesPayload | null>(
    null
  );
  const [error, setError] = useState<string | null>(null);

  const [refsOpen, setRefsOpen] = useState(false);
  const [activeFigure, setActiveFigure] = useState<FigureMetaItem | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "system") {
      root.removeAttribute("data-theme");
    } else {
      root.setAttribute("data-theme", theme);
    }
  }, [theme]);

  useEffect(() => {
    Promise.all([
      apiClient.getOverview(),
      apiClient.getBasemap(),
      apiClient.getReferences(),
    ])
      .then(([ov, bm, refs]) => {
        setOverview(ov);
        setBasemap(bm);
        setRefsPayload(refs);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Error cargando datos");
      });
  }, []);

  const cycleTheme = () => {
    setTheme((prev) =>
      prev === "system" ? "light" : prev === "light" ? "dark" : "system"
    );
  };

  const selectChapter = (chapter: ChapterId) => {
    setActiveChapter(chapter);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const openFigure = (figureId: string) => {
    const found =
      refsPayload?.figures.figures.find((f) => f.figure_id === figureId) ??
      null;
    setActiveFigure(found);
  };

  return (
    <>
      <a className="skip-link" href="#main-content">
        Saltar al contenido principal
      </a>

      <TopNav
        activeChapter={activeChapter}
        onSelectChapter={selectChapter}
        activeDataset={activeDataset}
        onSelectDataset={setActiveDataset}
        onOpenReferences={() => setRefsOpen(true)}
        theme={theme}
        onCycleTheme={cycleTheme}
      />

      <main id="main-content" className="main-shell" tabIndex={-1}>
        {error ? (
          <div className="card" role="alert">
            <strong>Error de conexión con el servidor científico:</strong> {error}
          </div>
        ) : null}

        <ErrorBoundary resetKey={`${activeChapter}:${activeDataset}`}>
          {activeChapter === "inicio" ? (
            <HomeIntroView
              overview={overview}
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectDataset={setActiveDataset}
              onSelectChapter={selectChapter}
              onOpenFigure={openFigure}
            />
          ) : null}

          {activeChapter === "replay_mcs" ? (
            <ChapterReplayMcs
              basemap={basemap}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap1" ? (
            <Chapter1FirstOrder
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              onOpenFigure={openFigure}
            />
          ) : null}

          {activeChapter === "cap2" ? (
            <Chapter2DistanceCsr
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap3" ? (
            <Chapter3DensityClustering
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap4" ? (
            <Chapter4MarkedRegionalization
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap5" ? (
            <Chapter5MarkedTemporal
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap6" ? (
            <Chapter6GaussianGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap7" ? (
            <Chapter7LogisticGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap8" ? (
            <Chapter8PoissonGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap9" ? (
            <Chapter9NegBinGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap10" ? (
            <Chapter10ZeroInflatedGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap11" ? (
            <Chapter11ArealChoropleth
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap20_gauss" ? (
            <Chapter6GaussianGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              domain="areal"
            />
          ) : null}

          {activeChapter === "cap20_logit" ? (
            <Chapter7LogisticGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              domain="areal"
            />
          ) : null}

          {activeChapter === "cap20_pois" ? (
            <Chapter8PoissonGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              domain="areal"
            />
          ) : null}

          {activeChapter === "cap20_nb" ? (
            <Chapter9NegBinGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              domain="areal"
            />
          ) : null}

          {activeChapter === "cap20_zi" ? (
            <Chapter10ZeroInflatedGlm
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
              domain="areal"
            />
          ) : null}

          {activeChapter === "cap12" ? (
            <Chapter12ArealWeightsGisa
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap13" ? (
            <Chapter13ArealLisa
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap14" ? (
            <Chapter14SpatialRegressionBase
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap15" ? (
            <Chapter15SpatialRegimesMultilevel
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap16" ? (
            <Chapter16GwrMgwr
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap17" ? (
            <Chapter17SarModels
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap18" ? (
            <Chapter18CarModels
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap19_det" ? (
            <Chapter19SurfaceDeterministic
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap20_vario" ? (
            <Chapter20Variography
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap21_kriging" ? (
            <Chapter21KrigingValidation
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap22_gp_foundations" ? (
            <Chapter22GpFoundations
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}

          {activeChapter === "cap23_gp_kriging_ext" ? (
            <Chapter23GpKrigingExtensions
              basemap={basemap}
              activeDataset={activeDataset}
              onSelectChapter={selectChapter}
            />
          ) : null}
        </ErrorBoundary>
      </main>

      <footer className="site-footer">
        <span>
          Análisis Geoespacial (Parte 1) · Sistemas Convectivos de Mesoescala
          ATRACKCS (2001–2020)
        </span>
        <span className="tnum">EPSG:9377 · |W| = 296.021,12 km²</span>
      </footer>

      <ReferencesDialog
        open={refsOpen}
        references={refsPayload?.bibliography.references ?? []}
        initialFilterKey={null}
        onClose={() => setRefsOpen(false)}
      />

      <FigureDialog
        figure={activeFigure}
        onClose={() => setActiveFigure(null)}
      />
    </>
  );
}

export default App;
