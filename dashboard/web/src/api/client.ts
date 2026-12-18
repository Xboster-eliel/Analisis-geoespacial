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
  ReplayCatalogResponse,
  ReplayYearResponse,
  SecondOrderResponse,
  SensitivityResponse,
  SurfaceKrigingResponse,
  SurfaceGpResponse,
  TemporalResponse,
} from "../types/api";

export const IS_STATIC_MODE =
  import.meta.env.MODE === "pages" ||
  import.meta.env.VITE_STATIC_MODE === "true";

export function resolveAssetUrl(
  path: string,
  staticMode: boolean = IS_STATIC_MODE
): string {
  if (!staticMode) return path;
  const clean = path.replace(/^\/+/, "");
  if (clean.startsWith("api/")) {
    return `./static-api/${clean.slice(4)}`;
  }
  return `./${clean}`;
}

export function resolveApiUrl(
  apiUrl: string,
  staticMode: boolean = IS_STATIC_MODE
): string {
  if (!staticMode) return apiUrl;

  const [rawPath, rawSearch = ""] = apiUrl.split("?");
  const qs = new URLSearchParams(rawSearch);

  if (rawPath === "/api/overview") return "./static-api/overview.json";
  if (rawPath === "/api/methodology") return "./static-api/methodology.json";
  if (rawPath === "/api/first-order") return "./static-api/first-order.json";
  if (rawPath === "/api/temporal") return "./static-api/temporal.json";
  if (rawPath === "/api/sensitivity") return "./static-api/sensitivity/all.json";
  if (rawPath === "/api/maps/basemap") return "./static-api/maps/basemap.json";
  if (rawPath === "/api/references") return "./static-api/references.json";
  if (rawPath === "/api/parametric/catalog") {
    return "./static-api/parametric/catalog.json";
  }
  if (rawPath === "/api/replay/catalog") {
    return "./static-api/replay/catalog.json";
  }
  if (rawPath.startsWith("/api/replay/year/")) {
    return `./static-api/replay/year/${rawPath.slice("/api/replay/year/".length)}.json`;
  }

  if (rawPath.startsWith("/api/mentor/")) {
    return `./static-api/mentor/${rawPath.slice("/api/mentor/".length)}.json`;
  }
  if (rawPath.startsWith("/api/maps/kde/")) {
    return `./static-api/maps/kde/${rawPath.slice("/api/maps/kde/".length)}.json`;
  }
  if (rawPath.startsWith("/api/maps/quadrats/")) {
    return `./static-api/maps/quadrats/${rawPath.slice("/api/maps/quadrats/".length)}.json`;
  }

  const ds = qs.get("dataset") ?? "P1";
  const pat = qs.get("pattern") ?? "P1";
  const fn = qs.get("fn") ?? "L";

  if (rawPath === "/api/second-order") {
    return `./static-api/second-order/${encodeURIComponent(pat)}_${encodeURIComponent(fn)}.json`;
  }
  if (rawPath === "/api/marked") {
    return `./static-api/marked/${encodeURIComponent(pat)}.json`;
  }
  if (rawPath === "/api/clustering") {
    return `./static-api/clustering/${encodeURIComponent(pat)}.json`;
  }
  if (rawPath === "/api/parametric/second-order") {
    return `./static-api/parametric/second-order/${encodeURIComponent(ds)}_${encodeURIComponent(fn)}.json`;
  }
  if (
    rawPath === "/api/parametric/first-order" ||
    rawPath === "/api/parametric/clustering" ||
    rawPath === "/api/parametric/marked-temporal" ||
    rawPath === "/api/glm/models" ||
    rawPath === "/api/areal/glm" ||
    rawPath === "/api/areal/exploratory" ||
    rawPath === "/api/areal/heterogeneity" ||
    rawPath === "/api/areal/dependence" ||
    rawPath === "/api/surface/kriging" ||
    rawPath === "/api/surface/gp"
  ) {
    const sub = rawPath.slice("/api/".length);
    return `./static-api/${sub}/${encodeURIComponent(ds)}.json`;
  }

  return resolveAssetUrl(apiUrl, true);
}

const cache = new Map<string, Promise<unknown>>();

function fetchJson<T>(url: string): Promise<T> {
  const effectiveUrl = resolveApiUrl(url);
  const cached = cache.get(effectiveUrl);
  if (cached) {
    return cached as Promise<T>;
  }
  const promise = fetch(effectiveUrl)
    .then(async (res) => {
      if (!res.ok) {
        throw new Error(`Error HTTP ${res.status} al consultar ${effectiveUrl}`);
      }
      return (await res.json()) as T;
    })
    .catch((err) => {
      cache.delete(effectiveUrl);
      throw err;
    });
  cache.set(effectiveUrl, promise);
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
  getSensitivity: async (axis = "all") => {
    const res = await fetchJson<SensitivityResponse>(
      `/api/sensitivity?axis=${encodeURIComponent(axis)}`
    );
    if (IS_STATIC_MODE && axis !== "all") {
      return {
        ...res,
        axis,
        rows: res.rows.filter((r) => r.axis_name === axis),
      };
    }
    return res;
  },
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
  getReplayCatalog: () =>
    fetchJson<ReplayCatalogResponse>("/api/replay/catalog"),
  getReplayYear: (year: number) =>
    fetchJson<ReplayYearResponse>(`/api/replay/year/${encodeURIComponent(year)}`),
};
