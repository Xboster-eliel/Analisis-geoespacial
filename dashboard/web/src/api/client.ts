import type {
  ArealDependenceResponse,
  ArealExploratoryResponse,
  ArealHeterogeneityResponse,
  BasemapData,
  ClusteringResponse,
  DatasetCatalogItem,
  DatasetId,
  FirstOrderResponse,
  GlmModelsResponse,
  KdeGridData,
  MarkedResponse,
  MentorDistanceResponse,
  MentorExtentsResponse,
  MentorHdbscanResponse,
  MentorRegionalizationResponse,
  MentorVisualResponse,
  MethodTraceItem,
  OverviewResponse,
  ParametricClusteringResponse,
  ParametricFirstOrderResponse,
  ParametricMarkedTemporalResponse,
  QuadratGridResponse,
  ReferencesPayload,
  SecondOrderResponse,
  SensitivityResponse,
  SurfaceKrigingResponse,
  SurfaceGpResponse,
  TemporalResponse,
} from "../types/api";

const cache = new Map<string, Promise<unknown>>();

function fetchJson<T>(url: string): Promise<T> {
  const cached = cache.get(url);
  if (cached) {
    return cached as Promise<T>;
  }
  const promise = fetch(url)
    .then(async (res) => {
      if (!res.ok) {
        throw new Error(`Error HTTP ${res.status} al consultar ${url}`);
      }
      return (await res.json()) as T;
    })
    .catch((err) => {
      cache.delete(url);
      throw err;
    });
  cache.set(url, promise);
  return promise;
}

export const apiClient = {
  getOverview: () => fetchJson<OverviewResponse>("/api/overview"),
  getMethodology: () =>
    fetchJson<{ methods: MethodTraceItem[] }>("/api/methodology"),
  getFirstOrder: () => fetchJson<FirstOrderResponse>("/api/first-order"),
  getSecondOrder: (params: {
    pattern: string;
    fn: string;
    null_model?: string;
    edge?: string;
  }) => {
    const qs = new URLSearchParams({ pattern: params.pattern, fn: params.fn });
    if (params.null_model) qs.set("null_model", params.null_model);
    if (params.edge) qs.set("edge", params.edge);
    return fetchJson<SecondOrderResponse>(`/api/second-order?${qs.toString()}`);
  },
  getMarked: (pattern: string) =>
    fetchJson<MarkedResponse>(
      `/api/marked?pattern=${encodeURIComponent(pattern)}`
    ),
  getClustering: (pattern: string) =>
    fetchJson<ClusteringResponse>(
      `/api/clustering?pattern=${encodeURIComponent(pattern)}`
    ),
  getTemporal: () => fetchJson<TemporalResponse>("/api/temporal"),
  getSensitivity: (axis = "all") =>
    fetchJson<SensitivityResponse>(
      `/api/sensitivity?axis=${encodeURIComponent(axis)}`
    ),
  getBasemap: () => fetchJson<BasemapData>("/api/maps/basemap"),
  getKdeLayer: (layer: string) =>
    fetchJson<KdeGridData>(`/api/maps/kde/${encodeURIComponent(layer)}`),
  getQuadrats: (grid: "square_50km" | "hex_50km") =>
    fetchJson<QuadratGridResponse>(
      `/api/maps/quadrats/${encodeURIComponent(grid)}`
    ),
  getReferences: () => fetchJson<ReferencesPayload>("/api/references"),
  getMentorVisual: () => fetchJson<MentorVisualResponse>("/api/mentor/visual"),
  getMentorExtents: () =>
    fetchJson<MentorExtentsResponse>("/api/mentor/extents"),
  getMentorDistance: () =>
    fetchJson<MentorDistanceResponse>("/api/mentor/distance"),
  getMentorHdbscan: () =>
    fetchJson<MentorHdbscanResponse>("/api/mentor/hdbscan"),
  getMentorRegionalization: () =>
    fetchJson<MentorRegionalizationResponse>("/api/mentor/regionalization"),
  // Parametric endpoints (P1..P6_2)
  getParametricCatalog: () =>
    fetchJson<{ datasets: DatasetCatalogItem[] }>("/api/parametric/catalog"),
  getParametricFirstOrder: (dataset: DatasetId) =>
    fetchJson<ParametricFirstOrderResponse>(
      `/api/parametric/first-order?dataset=${encodeURIComponent(dataset)}`
    ),
  getParametricSecondOrder: (params: {
    dataset: DatasetId;
    fn: string;
    null_model?: string;
    edge?: string;
  }) => {
    const qs = new URLSearchParams({ dataset: params.dataset, fn: params.fn });
    if (params.null_model) qs.set("null_model", params.null_model);
    if (params.edge) qs.set("edge", params.edge);
    return fetchJson<SecondOrderResponse>(
      `/api/parametric/second-order?${qs.toString()}`
    );
  },
  getParametricClustering: (dataset: DatasetId) =>
    fetchJson<ParametricClusteringResponse>(
      `/api/parametric/clustering?dataset=${encodeURIComponent(dataset)}`
    ),
  getParametricMarkedTemporal: (dataset: DatasetId) =>
    fetchJson<ParametricMarkedTemporalResponse>(
      `/api/parametric/marked-temporal?dataset=${encodeURIComponent(dataset)}`
    ),
  getGlmModels: (dataset: DatasetId) =>
    fetchJson<GlmModelsResponse>(
      `/api/glm/models?dataset=${encodeURIComponent(dataset)}`
    ),
  getArealGlmModels: (dataset: DatasetId) =>
    fetchJson<GlmModelsResponse>(
      `/api/areal/glm?dataset=${encodeURIComponent(dataset)}`
    ),
  getArealExploratory: (dataset: DatasetId) =>
    fetchJson<ArealExploratoryResponse>(
      `/api/areal/exploratory?dataset=${encodeURIComponent(dataset)}`
    ),
  getArealHeterogeneity: (dataset: DatasetId) =>
    fetchJson<ArealHeterogeneityResponse>(
      `/api/areal/heterogeneity?dataset=${encodeURIComponent(dataset)}`
    ),
  getArealDependence: (dataset: DatasetId) =>
    fetchJson<ArealDependenceResponse>(
      `/api/areal/dependence?dataset=${encodeURIComponent(dataset)}`
    ),
  getSurfaceKriging: (dataset: DatasetId) =>
    fetchJson<SurfaceKrigingResponse>(
      `/api/surface/kriging?dataset=${encodeURIComponent(dataset)}`
    ),
  getSurfaceGp: (dataset: DatasetId) =>
    fetchJson<SurfaceGpResponse>(
      `/api/surface/gp?dataset=${encodeURIComponent(dataset)}`
    ),
};
