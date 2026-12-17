import { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import { CHAPTERS_COPY } from "../content/chaptersCopy";
import { buildCap5Interpretations } from "../content/interpretations";
import {
  interpretClusterProfileRow,
  interpretCopheneticRow,
  interpretKnnSensRow,
  interpretRegionProfileRow,
} from "../content/tableInterpretations";
import { TOPIC_FORMULAS } from "../content/topicFormulas";
import { buildCap5Examples } from "../content/workedExamples";
import type {
  BasemapData,
  ChapterId,
  DatasetId,
  MentorRegionalizationResponse,
  MrdcSubtabId,
} from "../types/api";
import { ChapterShell } from "../components/layout/ChapterShell";
import { KpiCard } from "../components/common/KpiCard";
import { DataTable, type ColumnDef } from "../components/common/DataTable";
import { MathBlock } from "../components/common/MathBlock";
import { SpatialMapCanvas } from "../components/charts/SpatialMapCanvas";
import { DendrogramChart } from "../components/charts/DendrogramChart";
import { ElbowSilhouetteChart } from "../components/charts/ElbowSilhouetteChart";
import {
  KMeansElbowPcaDualChart,
  KMeansSilhouettePcaDualChart,
} from "../components/charts/KMeansDualCharts";
import { Cap5RegionalizationLab } from "../components/methodology/MethodologyLabs";

interface Chapter5MarkedTemporalProps {
  basemap: BasemapData | null;
  activeDataset: DatasetId;
  onSelectChapter: (chapter: ChapterId) => void;
}

type CopheneticRow = { method: string; cophenetic_r: number };
type WardProfileRow =
  MentorRegionalizationResponse["patterns"][string]["ward_profiles_k4"][number];

interface KnnSensRow {
  regime: string;
  silhouette_marks: number;
  silhouette_space: number;
  mean_spatial_rs_km: number;
}

type RegProfileRow =
  MentorRegionalizationResponse["patterns"][string]["regionalization"]["unconstrained"]["profiles"][number] & {
    regime: string;
  };

export function Chapter5MarkedTemporal({
  basemap,
  activeDataset,
  onSelectChapter,
}: Chapter5MarkedTemporalProps) {
  const [subtab, setSubtab] = useState<MrdcSubtabId>("resultados");
  const [selectedKnn, setSelectedKnn] = useState<8 | 15 | 25>(15);
  const [data, setData] = useState<MentorRegionalizationResponse | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .getMentorRegionalization()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => { });
    return () => {
      active = false;
    };
  }, []);

  const patData = data?.patterns?.[activeDataset] ?? null;

  const wardPts = useMemo(
    () =>
      patData?.points.map((row) => ({ x: row[0], y: row[1], cluster: row[2] })) ??
      null,
    [patData]
  );
  const kmPts = useMemo(
    () =>
      patData?.points.map((row) => ({ x: row[0], y: row[1], cluster: row[3] })) ??
      null,
    [patData]
  );
  const regNspPts = useMemo(
    () =>
      patData?.points.map((row) => ({ x: row[0], y: row[1], cluster: row[4] })) ??
      null,
    [patData]
  );
  const regSpPts = useMemo(
    () =>
      patData?.points.map((row) => {
        const colIdx =
          selectedKnn === 8 && row.length >= 7
            ? 6
            : selectedKnn === 25 && row.length >= 8
              ? 7
              : 5;
        return { x: row[0], y: row[1], cluster: row[colIdx] };
      }) ?? null,
    [patData, selectedKnn]
  );

  const knnSensRows: KnnSensRow[] = useMemo(() => {
    if (!patData?.regionalization) return [];
    const r = patData.regionalization;
    const rows: KnnSensRow[] = [
      {
        regime: "Ward libre (sin restricción espacial)",
        silhouette_marks: r.unconstrained.silhouette_marks,
        silhouette_space: r.unconstrained.silhouette_space,
        mean_spatial_rs_km: r.unconstrained.mean_spatial_rs_km,
      },
    ];
    for (const s of r.knn_sensitivity ?? []) {
      rows.push({
        regime: `Ward con restricción espacial KNN(${s.k})`,
        silhouette_marks: s.silhouette_marks,
        silhouette_space: s.silhouette_space,
        mean_spatial_rs_km: s.mean_spatial_rs_km,
      });
    }
    return rows;
  }, [patData]);

  const combinedRegRows: RegProfileRow[] = useMemo(() => {
    if (!patData) return [];
    const nsp = patData.regionalization.unconstrained.profiles.map((p) => ({
      ...p,
      regime: "Ward sin restricción",
    }));
    const sp = patData.regionalization.spatially_constrained.profiles.map(
      (p) => ({
        ...p,
        regime: `Ward + KNN(${patData.regionalization.knn_neighbors})`,
      })
    );
    return [...nsp, ...sp];
  }, [patData]);

  const reg = patData?.regionalization;
  const activeKnnMeta =
    reg?.knn_sensitivity?.find((x) => x.k === selectedKnn) ??
    reg?.spatially_constrained ??
    null;

  const cophCols = useMemo<ColumnDef<CopheneticRow>[]>(() => {
    const rows = patData?.cophenetic ?? [];
    const maxR =
      rows.length > 0 ? Math.max(...rows.map((x) => x.cophenetic_r)) : 0;
    return [
      {
        key: "method",
        label: "Método de enlace",
        isRowHeader: true,
        render: (r) => <strong>{r.method}</strong>,
      },
      {
        key: "cophenetic_r",
        label: "Correlación cofenética (r)",
        align: "right",
        sortValue: (r) => r.cophenetic_r,
        render: (r) => r.cophenetic_r.toFixed(4),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretCopheneticRow(r, maxR),
      },
    ];
  }, [patData]);

  const buildProfileCols = (
    allRows: WardProfileRow[],
    kind: "grupo" | "región"
  ): ColumnDef<WardProfileRow>[] => [
    {
      key: "cluster_id",
      label: "Grupo",
      isRowHeader: true,
      render: (r) => <strong className="tnum">G{r.cluster_id}</strong>,
    },
    {
      key: "n_points",
      label: "n",
      align: "right",
      sortValue: (r) => r.n_points,
      render: (r) => r.n_points.toLocaleString("es-CO"),
    },
    {
      key: "centroid",
      label: "Centro medio (km)",
      align: "right",
      render: (r) => `(${r.mean_x_km.toFixed(1)}, ${r.mean_y_km.toFixed(1)})`,
    },
    {
      key: "mean_max_pp",
      label: "max_pp medio (mm/h)",
      align: "right",
      sortValue: (r) => r.mean_max_pp,
      render: (r) => r.mean_max_pp.toFixed(2),
    },
    {
      key: "median_area_tb",
      label: "Mediana area_tb (km²)",
      align: "right",
      sortValue: (r) => r.median_area_tb,
      render: (r) =>
        r.median_area_tb.toLocaleString("es-CO", { maximumFractionDigits: 0 }),
    },
    {
      key: "mean_duration_h",
      label: "Duración media (h)",
      align: "right",
      sortValue: (r) => r.mean_duration_h,
      render: (r) => r.mean_duration_h.toFixed(2),
    },
    {
      key: "interpretacion",
      label: "Interpretación detallada",
      isInterpretation: true,
      render: (r) => interpretClusterProfileRow(r, allRows, kind),
    },
  ];

  const wardProfileCols = useMemo(
    () => buildProfileCols(patData?.ward_profiles_k4 ?? [], "grupo"),
    [patData]
  );

  const kmeansProfileCols = useMemo(
    () => buildProfileCols(patData?.kmeans_profiles_k5 ?? [], "grupo"),
    [patData]
  );

  const knnSensCols = useMemo<ColumnDef<KnnSensRow>[]>(() => {
    const base = knnSensRows[0];
    return [
      {
        key: "regime",
        label: "Esquema / vecindad",
        isRowHeader: true,
        render: (r) => <strong>{r.regime}</strong>,
      },
      {
        key: "silhouette_marks",
        label: "Silhouette marcas",
        align: "right",
        render: (r) => r.silhouette_marks.toFixed(4),
      },
      {
        key: "silhouette_space",
        label: "Silhouette espacial",
        align: "right",
        render: (r) => r.silhouette_space.toFixed(4),
      },
      {
        key: "mean_spatial_rs_km",
        label: "R_s medio intrarregión (km)",
        align: "right",
        render: (r) => r.mean_spatial_rs_km.toFixed(1),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => (base ? interpretKnnSensRow(r, base) : "—"),
      },
    ];
  }, [knnSensRows]);

  const regCols = useMemo<ColumnDef<RegProfileRow>[]>(() => {
    const n = combinedRegRows.length || 1;
    const meanRs =
      combinedRegRows.reduce((s, r) => s + r.spatial_rs_km, 0) / n;
    const meanPp =
      combinedRegRows.reduce((s, r) => s + r.mean_max_pp, 0) / n;
    return [
      {
        key: "regime",
        label: "Esquema",
        isRowHeader: true,
        render: (r) => r.regime,
      },
      {
        key: "cluster_id",
        label: "Región",
        render: (r) => <strong className="tnum">R{r.cluster_id}</strong>,
      },
      {
        key: "n_points",
        label: "n",
        align: "right",
        sortValue: (r) => r.n_points,
        render: (r) => r.n_points.toLocaleString("es-CO"),
      },
      {
        key: "spatial_rs_km",
        label: "R_s intragrupo (km)",
        align: "right",
        sortValue: (r) => r.spatial_rs_km,
        render: (r) => r.spatial_rs_km.toFixed(1),
      },
      {
        key: "mean_max_pp",
        label: "max_pp medio (mm/h)",
        align: "right",
        sortValue: (r) => r.mean_max_pp,
        render: (r) => r.mean_max_pp.toFixed(2),
      },
      {
        key: "median_area_tb",
        label: "Mediana area_tb (km²)",
        align: "right",
        sortValue: (r) => r.median_area_tb,
        render: (r) =>
          r.median_area_tb.toLocaleString("es-CO", {
            maximumFractionDigits: 0,
          }),
      },
      {
        key: "interpretacion",
        label: "Interpretación detallada",
        isInterpretation: true,
        render: (r) => interpretRegionProfileRow(r, meanRs, meanPp),
      },
    ];
  }, [combinedRegRows]);

  const interp = useMemo(
    () =>
      buildCap5Interpretations({
        dataset: activeDataset,
        regData: data,
        selectedKnn,
      }),
    [activeDataset, data, selectedKnn]
  );

  const examples = useMemo(
    () =>
      buildCap5Examples({
        dataset: activeDataset,
        regData: data,
        selectedKnn,
      }),
    [activeDataset, data, selectedKnn]
  );

  const resultsSummary = (
    <div className="card">
      <h2>Síntesis de clustering de puntos marcados y regionalización ({activeDataset})</h2>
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
      {patData ? (
        <div className="card">
          <h2>
            Clustering jerárquico de Ward y evaluación cofenética (K = 4 · {activeDataset})
          </h2>
          <p className="kpi-note" style={{ marginBlockEnd: "0.75rem" }}>
            Vector estandarizado Z combinando coordenadas (x_km, y_km) y
            atributos físicos (max_pp, mean_pp, area_tb, duración y fracción intensa).
          </p>

          <DendrogramChart
            title={`Dendrograma truncado de Ward (${activeDataset})`}
            dendrogram={patData.dendrogram}
            cophenetic={patData.cophenetic}
          />

          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <ElbowSilhouetteChart
              title={`Sensibilidad Silhouette de Ward K = 2..8 (${activeDataset})`}
              sweep={patData.ward_silhouette}
              selectedK={4}
            />
            <SpatialMapCanvas
              title={`Mapa de los K = 4 grupos jerárquicos de Ward (${activeDataset})`}
              basemap={basemap}
              clusterPoints={wardPts}
              clusterPrefix="G"
            />
          </div>

          <div className="panel-grid-2" style={{ marginBlockStart: "1rem" }}>
            <DataTable
              caption={`Sensibilidad de método de enlace por correlación cofenética (${activeDataset})`}
              rows={patData.cophenetic}
              columns={cophCols}
            />
            <DataTable
              caption={`Perfiles centroidales Ward K = 4 (${activeDataset})`}
              rows={patData.ward_profiles_k4}
              columns={wardProfileCols}
            />
          </div>

          <div style={{ marginBlockStart: "0.85rem" }}>
            <MathBlock
              {...TOPIC_FORMULAS.cap5_ward}
              workedExample={examples.ward}
              compact
            />
          </div>
          <div className="interpretation-box">
            <strong>Lectura jerárquica (Ward · {activeDataset}):</strong>{" "}
            {interp.ward}
          </div>
        </div>
      ) : null}

      {patData ? (
        <div className="card">
          <h2>
            Partición K-Means: método del codo y Silhouette (K = 2..10 · {activeDataset})
          </h2>
          <div className="panel-grid-2" style={{ marginBlockStart: "0.75rem" }}>
            <ElbowSilhouetteChart
              title={`Curva de codo (inercia WCSS) y Silhouette K-Means (${activeDataset})`}
              sweep={patData.kmeans_sweep}
              selectedK={5}
            />
            <SpatialMapCanvas
              title={`Partición K-Means K = 5 (${activeDataset})`}
              basemap={basemap}
              clusterPoints={kmPts}
              clusterPrefix="G"
            />
          </div>
          <KMeansElbowPcaDualChart
            dataset={activeDataset}
            explainedVar={patData.pca_explained_variance}
            distortionCurve={patData.kmeans_distortion_curve}
            pcaPoints={patData.kmeans_pca_points}
            pcaByK={patData.kmeans_pca_by_k}
          />
          <KMeansSilhouettePcaDualChart
            dataset={activeDataset}
            explainedVar={patData.pca_explained_variance}
            pcaPoints={patData.kmeans_pca_points}
            pcaByK={patData.kmeans_pca_by_k}
          />
          <div style={{ marginBlockStart: "1rem" }}>
            <DataTable
              caption={`Perfiles centroidales K-Means K = 5 (${activeDataset})`}
              rows={patData.kmeans_profiles_k5}
              columns={kmeansProfileCols}
            />
          </div>
          <div style={{ marginBlockStart: "0.85rem" }}>
            <MathBlock
              {...TOPIC_FORMULAS.cap5_kmeans}
              workedExample={examples.kmeans}
              compact
            />
          </div>
          <div className="interpretation-box">
            <strong>Lectura K-Means ({activeDataset}):</strong>{" "}
            {interp.kmeans}
          </div>
        </div>
      ) : null}

      {reg ? (
        <div className="card">
          <div className="table-header-bar">
            <div>
              <h2>
                Regionalización con restricción espacial (KNN) · K ={" "}
                {reg.k_regions} ({activeDataset})
              </h2>
              <p className="kpi-note">
                Contraste entre agrupamiento sobre marcas sin restricción espacial
                y regionalización contigua sujeta a matriz de vecindad KNN(k).
              </p>
            </div>
            <label className="control-field">
              <span>Sensibilidad vecindad KNN(k)</span>
              <select
                value={selectedKnn}
                onChange={(e) =>
                  setSelectedKnn(Number(e.target.value) as 8 | 15 | 25)
                }
              >
                <option value={8}>KNN(k = 8 vecinos)</option>
                <option value={15}>KNN(k = 15 vecinos · base)</option>
                <option value={25}>KNN(k = 25 vecinos)</option>
              </select>
            </label>
          </div>

          <div className="kpi-grid" style={{ marginBlockStart: "0.75rem" }}>
            <KpiCard
              label="Sin restricción · Silhouette atributos"
              value={reg.unconstrained.silhouette_marks.toFixed(4)}
              unit="índice"
              note={`Dispersión intragrupo R_s = ${reg.unconstrained.mean_spatial_rs_km.toFixed(1)} km`}
            />
            <KpiCard
              label={`Con KNN(${selectedKnn}) · Silhouette atributos`}
              value={(activeKnnMeta?.silhouette_marks ?? 0).toFixed(4)}
              unit="índice"
              note={`Dispersión intragrupo R_s = ${(activeKnnMeta?.mean_spatial_rs_km ?? 0).toFixed(1)} km`}
            />
            <KpiCard
              label="Sin restricción · Silhouette espacial"
              value={reg.unconstrained.silhouette_space.toFixed(4)}
              unit="índice"
              note="Separación geográfica sin vecindad."
            />
            <KpiCard
              label={`Con KNN(${selectedKnn}) · Silhouette espacial`}
              value={(activeKnnMeta?.silhouette_space ?? 0).toFixed(4)}
              unit="índice"
              note="Compacidad espacial impuesta por KNN."
            />
          </div>

          <div className="panel-grid-2">
            <SpatialMapCanvas
              title={`Agrupamiento libre sobre marcas (K = ${reg.k_regions} · ${activeDataset})`}
              basemap={basemap}
              clusterPoints={regNspPts}
              clusterPrefix="R"
            />
            <SpatialMapCanvas
              title={`Regionalización con restricción KNN(${selectedKnn}) (K = ${reg.k_regions} · ${activeDataset})`}
              basemap={basemap}
              clusterPoints={regSpPts}
              clusterPrefix="R"
            />
          </div>

          <div style={{ marginBlockStart: "1rem" }}>
            <DataTable
              caption={`Sensibilidad a k vecinos en KNN (${activeDataset})`}
              rows={knnSensRows}
              columns={knnSensCols}
            />
          </div>

          <div style={{ marginBlockStart: "1rem" }}>
            <DataTable
              caption={`Comparación detallada de regiones (K = ${reg.k_regions} · ${activeDataset})`}
              rows={combinedRegRows}
              columns={regCols}
            />
          </div>
          <div style={{ marginBlockStart: "0.85rem" }}>
            <MathBlock
              {...TOPIC_FORMULAS.cap5_regionalization}
              workedExample={examples.regionalization}
              compact
            />
          </div>
          <div className="interpretation-box">
            <strong>Compromiso espacial frente a atributos:</strong>{" "}
            {interp.regionalization}
          </div>
        </div>
      ) : null}
    </div>
  );

  return (
    <ChapterShell
      copy={CHAPTERS_COPY.cap5}
      activeSubtab={subtab}
      onSelectSubtab={setSubtab}
      onSelectChapter={onSelectChapter}
      methodologyExtra={<Cap5RegionalizationLab />}
      resultsSummary={resultsSummary}
      resultsContent={resultsContent}
      discussionDynamic={interp.discussionDynamic}
      conclusionDynamic={interp.conclusionDynamic}
    />
  );
}

