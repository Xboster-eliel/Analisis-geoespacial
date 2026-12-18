import type { ChapterId, DatasetId, MrdcSubtabId } from "../types/api";
import { TOPIC_FORMULAS } from "./topicFormulas";

export interface EquationSpec {
  id: string;
  label: string;
  latex: string;
  description?: string;
  plainTranslation?: string;
  variables: Array<{ symbol: string; meaning: string }>;
}

export interface ChapterCopy {
  id: Exclude<ChapterId, "inicio" | "replay_mcs">;
  shortLabel: string;
  eyebrow: string;
  title: string;
  lead: string;
  mentorRef: string;
  methodology: {
    summary: string;
    intuitiveQuestion?: string;
    plainExplanation?: string;
    stepByStep?: string[];
    readingGuide?: Array<{ signal: string; meaning: string }>;
    bullets: string[];
    equations: EquationSpec[];
  };
  discussion: string[];
  conclusion: string[];
}

export const DATASET_OPTIONS: Array<{
  id: DatasetId;
  shortLabel: string;
  label: string;
  nLabel: string;
  kind: string;
}> = [
  {
    id: "P1",
    shortLabel: "P1 · Iniciación",
    label: "P1 · Iniciación convectiva",
    nLabel: "n = 11.531",
    kind: "1 punto/trayectoria",
  },
  {
    id: "P2",
    shortLabel: "P2 · Disipación",
    label: "P2 · Disipación convectiva",
    nLabel: "n = 11.531",
    kind: "1 punto/trayectoria",
  },
  {
    id: "P3",
    shortLabel: "P3 · Ocupación (trayectoria)",
    label: "P3 · Ocupación horaria completa",
    nLabel: "N = 108.484",
    kind: "serie lagrangiana",
  },
  {
    id: "P4",
    shortLabel: "P4 · Máx. max_pp",
    label: "P4 · Paso de max_pp máximo",
    nLabel: "n = 11.531",
    kind: "1 punto/trayectoria",
  },
  {
    id: "P5",
    shortLabel: "P5 · Máx. area_tb",
    label: "P5 · Paso de area_tb máximo",
    nLabel: "n = 11.531",
    kind: "1 punto/trayectoria",
  },
  {
    id: "P6_1",
    shortLabel: "P6.1 · Fase madura norm.",
    label: "P6.1 · Fase madura normalizada (1/3 ≤ p < 2/3)",
    nLabel: "n = 32.720 (11.531 sist.)",
    kind: "pasos 1/3 ≤ p < 2/3",
  },
  {
    id: "P6_2",
    shortLabel: "P6.2 · Duración acum.",
    label: "P6.2 · Larga duración reconstruida (t + 1 h)",
    nLabel: "n = 21.561 (1.212 sist.)",
    kind: "serie D ≥ 15 h",
  },
];

export const MRDC_TABS: Array<{ id: MrdcSubtabId; label: string }> = [
  { id: "metodologia", label: "Metodología" },
  { id: "resultados", label: "Resultados" },
  { id: "discusion", label: "Discusión" },
  { id: "conclusion", label: "Conclusión" },
];

export const CHAPTER_NAV_ITEMS: Array<{
  id: ChapterId;
  shortLabel: string;
  fullTitle: string;
  mentorTopic: string;
}> = [
  {
    id: "inicio",
    shortLabel: "Inicio",
    fullTitle: "Marco general: proceso, patrón y catálogo convectivo",
    mentorTopic: "Fundamentos, proceso vs. patrón y datos (#/10/00–06)",
  },
  {
    id: "replay_mcs",
    shortLabel: "Visor 4D · Evolución Horaria (2001–2020)",
    fullTitle:
      "Reproductor horario interactivo de episodios convectivos (2001–2020) en tres soportes",
    mentorTopic:
      "Evolución lagrangiana horaria de envolventes CCS, centroides y píxeles id_xmax (108,484 pasos)",
  },
  {
    id: "cap1",
    shortLabel: "Cap. 1 · Visualización y centrografía",
    fullTitle:
      "Diagrama conjunto, tendencia central, desplazamientos centrográficos y extensión geométrica",
    mentorTopic:
      "Visualización, centro medio/mediano, desplazamientos, R_s, SDE, Casco Convexo y Forma Alfa (#/10/07–12)",
  },
  {
    id: "cap2",
    shortLabel: "Cap. 2 · CSR, cuadrantes y densidad",
    fullTitle:
      "Simulación CSR, cuadrantes, departamentos, hex-binning, KDE, Nadaraya–Watson y Poisson",
    mentorTopic:
      "Primer orden, CSR, QStatistic, GADM 4.1, estandarización × CSR, KDE, Nadaraya–Watson y Poisson (#/10/13–25)",
  },
  {
    id: "cap3",
    shortLabel: "Cap. 3 · Distancia y Ripley",
    fullTitle:
      "Vecino más cercano (NN), distribución normal z, ANN multi-orden y funciones K, L, G y F",
    mentorTopic:
      "Segundo orden basado en distancia, diagnóstico z (#/10/27) y alfabeto de Ripley (#/10/26–33)",
  },
  {
    id: "cap4",
    shortLabel: "Cap. 4 · Densidad DBSCAN",
    fullTitle:
      "Agrupamiento espacial no marcado mediante DBSCAN y sensibilidad de parámetros",
    mentorTopic:
      "DBSCAN métrico en EPSG:9377, curva k-dist y matriz (ε, minPts) (#/10/34–38)",
  },
  {
    id: "cap5",
    shortLabel: "Cap. 5 · Marcados y regionalización",
    fullTitle:
      "Clustering jerárquico (Ward), K-Means y regionalización con restricción espacial KNN",
    mentorTopic:
      "Ward, correlación cofenética, codo/Silhouette K-Means, PCA y vecindad KNN (#/10/39–57)",
  },
  {
    id: "cap6",
    shortLabel: "Cap. 6 · Regresión Lineal Gaussiana",
    fullTitle:
      "Regresión lineal Gaussiana (OLS): tendencia espacial continua y diagnóstico de residuos",
    mentorTopic:
      "GLM identidad con familia Normal, log(Y+1), VIF, Q–Q y residuos vs. covariables (#/11/00–02)",
  },
  {
    id: "cap7",
    shortLabel: "Cap. 7 · Regresión Logística",
    fullTitle:
      "Regresión logística binomial: Logit, Odds Ratios, ROC–AUC, matriz de confusión y validación cruzada",
    mentorTopic:
      "Familia Binomial, enlace Logit, Odds Ratios, Pseudo-R², umbral τ y 5-fold CV (#/11/03–16)",
  },
  {
    id: "cap8",
    shortLabel: "Cap. 8 · Regresión de Poisson",
    fullTitle:
      "Regresión de Poisson: tasas de conteo con offset de área, función de enlace y sobredispersión",
    mentorTopic:
      "Familia Poisson, enlace log vs. identidad, offset log(área), IRR y media–varianza (#/11/17–21)",
  },
  {
    id: "cap9",
    shortLabel: "Cap. 9 · Binomial Negativa",
    fullTitle:
      "Regresión Binomial Negativa (NB2): modelado de sobredispersión y corrección de errores estándar",
    mentorTopic:
      "Parámetros α y θ, Var = μ + μ²/θ, contraste AIC/LR y ajuste frente a Poisson (#/11/22)",
  },
  {
    id: "cap10",
    shortLabel: "Cap. 10 · Ceros Inflados (ZIP / ZINB)",
    fullTitle:
      "Modelos de ceros inflados (ZIP y ZINB): ceros estructurales frente a ceros aleatorios",
    mentorTopic:
      "Tipos de ceros, componente binomial + conteo, prueba de Vuong y torneo de cuatro modelos (#/11/23–24)",
  },
  {
    id: "cap11",
    shortLabel: "Cap. 11 · Coropletas y geovisualización",
    fullTitle:
      "Geovisualización de datos areales: variables extensivas vs. intensivas y clasificación de cortes",
    mentorTopic:
      "Nueve esquemas mapclassify (Fisher–Jenks, Cuantiles, Head–Tail), ADCM/GADF, histograma KDE e intersección de máscaras (#/12–#/13)",
  },
  {
    id: "cap20_gauss",
    shortLabel: "2.0.1 · Lineal Gaussiano (Areal)",
    fullTitle:
      "2.0.1 · Regresión lineal Gaussiana areal (OLS · geometry): cobertura de máscaras y diagnóstico de residuos",
    mentorTopic:
      "Familia Normal con enlace identidad sobre cobertura areal equivalente C_i, ln(C_i + 1) e intensidad media poligonal (#/11/00–02 · geometry)",
  },
  {
    id: "cap20_logit",
    shortLabel: "2.0.2 · Logística (Areal)",
    fullTitle:
      "2.0.2 · Regresión logística binomial areal (geometry): probabilidad, Odds Ratios, ROC–AUC y validación cruzada",
    mentorTopic:
      "Familia Binomial Logit sobre alta cobertura (≥ mediana), exposición extrema P90 (Q75) y escala de máscara poligonal (#/11/03–16 · geometry)",
  },
  {
    id: "cap20_pois",
    shortLabel: "2.0.3 · Poisson (Areal)",
    fullTitle:
      "2.0.3 · Regresión de Poisson areal (geometry): intersecciones mask_hits, offset log(A_i) y sobredispersión",
    mentorTopic:
      "Familia Poisson sobre conteo entero de máscaras poligonales y excedencia P90 con enlace identidad vs. log y diagnóstico φ̂ (#/11/17–21 · geometry)",
  },
  {
    id: "cap20_nb",
    shortLabel: "2.0.4 · Binomial Negativa (Areal)",
    fullTitle:
      "2.0.4 · Regresión Binomial Negativa areal (NB2 · geometry): parámetros α, θ y corrección de errores estándar",
    mentorTopic:
      "Modelo NB2 con Var = μ + αμ² frente a Poisson sobre intersecciones y excedencias de máscaras poligonales (#/11/22 · geometry)",
  },
  {
    id: "cap20_zi",
    shortLabel: "2.0.5 · Ceros Inflados (Areal)",
    fullTitle:
      "2.0.5 · Ceros Inflados areales ZIP y ZINB (geometry): mezcla binomial-conteo sobre excedencias discretas",
    mentorTopic:
      "Torneo de cuatro modelos (Poisson, NB2, ZIP, ZINB) y prueba de Vuong sobre excedencia P90 (~50 % ceros) y cobertura Q25 (~25 % ceros) (#/11/23–24 · geometry)",
  },
  {
    id: "cap12",
    shortLabel: "Cap. 12 · Pesos W y GISA",
    fullTitle:
      "Matriz de pesos espaciales W, rezago espacial Wy y autocorrelación global (GISA)",
    mentorTopic:
      "Queen, Rook, KNN, distancia, grafo vecinal focal, Join Counts, I de Moran (permutación + normal) y correlograma 50 km (#/14/00–25)",
  },
  {
    id: "cap13",
    shortLabel: "Cap. 13 · LISA y clústeres locales",
    fullTitle:
      "Autocorrelación espacial local (LISA), diagrama de dispersión de Moran y sensibilidad a la distancia",
    mentorTopic:
      "Panel LISA 2×2 (I_i, cuadrantes HH/LL/HL/LH, significancia), FDR Benjamini–Hochberg, Bonferroni y bandas 25–150 km (#/14/26–33)",
  },
  {
    id: "cap14",
    shortLabel: "Cap. 14 · Regresión espacial y LM",
    fullTitle:
      "Regresión espacial base (OLS), supuestos clásicos y diagnóstico de Multiplicadores de Lagrange (Anselin)",
    mentorTopic:
      "Jarque–Bera, Breusch–Pagan, Koenker, Moran en residuos, LM-Lag/LM-Error y árbol de Anselin (#/15/00–10)",
  },
  {
    id: "cap15",
    shortLabel: "Cap. 15 · Regímenes y multinivel",
    fullTitle:
      "Heterogeneidad espacial I: paradoja de Simpson, efectos fijos, regímenes (Chow) y modelos multinivel (ICC)",
    mentorTopic:
      "Paradoja de Simpson, OLS_Regimes con Chow, MixedLM y Correlación Intraclase ICC (#/16–#/17)",
  },
  {
    id: "cap16",
    shortLabel: "Cap. 16 · GWR y MGWR",
    fullTitle:
      "Heterogeneidad espacial II: Regresión Geográficamente Ponderada (GWR) y Multiescala (MGWR)",
    mentorTopic:
      "Kernels adaptativos/fijos Bisquare/Gaussiano, AICc, β_k(u,v), t local, colinealidad local y MGWR (#/18/00–11)",
  },
  {
    id: "cap17",
    shortLabel: "Cap. 17 · Familia SAR y spillover",
    fullTitle:
      "Dependencia espacial I: familia autoregresiva SAR e impactos Directo, Indirecto y Total",
    mentorTopic:
      "OLS, SLX, SAR, SEM, SDM, SDEM, SAC y GNS (Manski); descomposición LeSage & Pace y propagación de choques (#/19–#/20)",
  },
  {
    id: "cap18",
    shortLabel: "Cap. 18 · Modelos CAR y BYM",
    fullTitle:
      "Dependencia espacial II: modelos autoregresivos condicionales CAR, ICAR, Leroux y BYM",
    mentorTopic:
      "Matriz de precisión dispersa Q = D − W, mezcla Leroux λ, BYM estructurado/IID y SAR vs. CAR (#/21/00–17)",
  },
  {
    id: "cap19_det",
    shortLabel: "Cap. 19 · Superficies determinísticas",
    fullTitle:
      "Superficies continuas y datos físicos de P_max (A2.2): Voronoi, Delaunay e IDW",
    mentorTopic:
      "Retención física en id_xmax (Ec. A7–A10), polígonos de Thiessen, triangulación lineal y sensibilidad IDW (p × k) (#14_Kriging)",
  },
  {
    id: "cap20_vario",
    shortLabel: "Cap. 20 · Variografía y anisotropía",
    fullTitle:
      "Estructura de dependencia espacial continua: variografía experimental, anisotropía y modelos teóricos",
    mentorTopic:
      "Matheron vs. Cressie/Dowd/Genton, sensibilidad a lags y cutoff, anisotropía direccional y ajuste en campo bruto/residual (#14_Kriging)",
  },
  {
    id: "cap21_kriging",
    shortLabel: "Cap. 21 · Kriging (SK/OK/UK) y CV",
    fullTitle:
      "Kriging Simple, Ordinario y Universal con análisis de sensibilidad y validación cruzada",
    mentorTopic:
      "Predicción y varianza σ_K, sensibilidad SK/OK/UK con derivas sin MDE y torneo CV apagando píxeles de max_pp (#14_Kriging)",
  },
  {
    id: "cap22_gp_foundations",
    shortLabel: "Cap. 22 · Procesos Gaussianos I",
    fullTitle:
      "Procesos Gaussianos (GP): distribuciones sobre funciones, Cholesky, 8 kernels y optimización LML",
    mentorTopic:
      "Salto 2D→∞-D, matriz K = L Lᵀ, Prior→Posterior con ruido, 8 kernels (RBF, Matérn, RQ, ARD), transecto Cholesky y perfil LML vs. RMSE (#15_GP · #/24)",
  },
  {
    id: "cap23_gp_kriging_ext",
    shortLabel: "Cap. 23 · GP vs. Kriging, GPC y LGCP",
    fullTitle:
      "Equivalencia GP ↔ Kriging, torneo unificado con NLPD y extensiones GPC / LGCP",
    mentorTopic:
      "Identidad exacta GP–Kriging a parámetros fijados, LML vs. WLS, torneo CV unificado con NLPD, clasificación GPC (≥P75) y LGCP Laplace sobre 775 celdas (#15_GP · #/24)",
  },
];

export const CHAPTERS_COPY: Record<
  Exclude<ChapterId, "inicio" | "replay_mcs">,
  ChapterCopy
> = {
  cap1: {
    id: "cap1",
    shortLabel: "Cap. 1 · Visualización y centrografía",
    eyebrow: "Capítulo 1 · Visualización del patrón y centrografía (#/10/07–12)",
    title:
      "Diagrama conjunto, tendencia central, desplazamientos y extensión geométrica",
    lead: "Exploración descriptiva del conjunto espacial activo en EPSG:9377: diagrama conjunto con histogramas marginales, tendencia central (media y mediana espacial), desplazamientos centrográficos (estacionales, día/noche, década y ponderados por marcas), dispersión direccional (R_s y elipse SDE) y geometrías de extensión (Casco Convexo y Forma Alfa).",
    mentorRef:
      "03_PointPattern (§Visualización y Centrografía) · Diapositivas #/10/07–12",
    methodology: {
      summary:
        "En un patrón de puntos proyectado en kilómetros (EPSG:9377), este capítulo resume dónde se ubica el centro geográfico de las tormentas, qué tan dispersas o alargadas están y cuál es el contorno real del territorio que ocupan.",
      intuitiveQuestion:
        "¿Dónde se concentran en promedio los sistemas convectivos, en qué dirección se alargan y cuánto territorio real ocupan sin contar zonas vacías?",
      plainExplanation:
        "Antes de aplicar pruebas estadísticas complejas, conviene describir el mapa como se resume una nube de puntos en geometría básica: ubicando su centro de equilibrio (centro medio), un centro que no se deja arrastrar por tormentas muy alejadas (mediana espacial), qué tanto se estira la nube hacia una dirección preferida (elipse de dispersión) y qué forma dibuja su frontera exterior (desde un rectángulo simple hasta la Forma Alfa cóncava que respeta bahías y huecos sin tormentas).",
      stepByStep: [
        "Visualizar la nube espacial junto con dos histogramas en los bordes (diagrama conjunto) para detectar de un vistazo hacia qué longitudes y latitudes se acumulan más sistemas.",
        "Calcular el centro medio (promedio aritmético) y compararlo con la mediana espacial: si ambos puntos quedan separados varios kilómetros, el patrón es asimétrico y está inclinado hacia un borde.",
        "Medir la dispersión radial (R_s) y la elipse direccional (SDE): si un eje es mucho mayor que el otro, la convección se organiza en un corredor orientado según un ángulo θ.",
        "Seguir cómo migra ese centroide por estaciones (DEF–SON), de día frente a noche, entre décadas y al dar más peso a eventos con mayor lluvia o duración (desplazamientos centrográficos), para finalmente delimitar la extensión real con la Forma Alfa.",
      ],
      readingGuide: [
        {
          signal: "Media vs. Mediana (distancia > 15 km)",
          meaning:
            "Indica asimetría espacial: hay eventos extremos hacia un costado (por ejemplo el Pacífico o la periferia) que halan el promedio.",
        },
        {
          signal: "Anisotropía A_SDE cercana a 0 vs. > 0,3",
          meaning:
            "Cerca de 0 la nube es casi circular en todas direcciones; por encima de 0,30 describe un corredor alargado claro.",
        },
        {
          signal: "Forma Alfa vs. MBR / Casco Convexo",
          meaning:
            "La Forma Alfa siempre abarca igual o menos área porque recorta mar abierto o cordilleras vacías que un rectángulo (MBR) incluiría por error.",
        },
      ],
      bullets: [
        "Diagrama de dispersión conjunto con histogramas marginales de 40 intervalos para las coordenadas Este (x) y Norte (y) del conjunto activo.",
        "Tendencia central e isotropía: centro medio aritmético, mediana espacial robusta, radio estándar R_s y elipse desviacional estándar (semiejes mayor a, menor b y orientación θ).",
        "Desplazamientos centrográficos dinámicos: migración del baricentro según estación climática (DEF → MAM → JJA → SON), hora local (día vs. noche), década y ponderación por max_pp, area_tb o duración.",
        "Envolventes de extensión espacial sobre W: contraste entre Forma Alfa cóncava, Casco Convexo, Rectángulo Mínimo Rotado (MRR), Caja Delimitadora (MBR) y Círculo Mínimo (MBC).",
      ],
      equations: [
        {
          id: "cap1_cent_eq",
          label: "Centro medio, radio de dispersión R_s y alargamiento de la elipse SDE",
          latex: String.raw`\bar{\mathbf{s}} = \frac{1}{n}\sum_{i=1}^{n}\mathbf{s}_i, \qquad R_s = \sqrt{\frac{1}{n}\sum_{i=1}^{n}\|\mathbf{s}_i - \bar{\mathbf{s}}\|_2^2}, \qquad A_{\mathrm{SDE}} = 1 - \frac{b}{a}`,
          description:
            "Resume en dónde se ubica el centro geométrico de los puntos, cuál es su radio típico alrededor del centro y si la nube tiene forma circular o alargada.",
          plainTranslation:
            "El centro medio s̄ es el punto de equilibrio promedio; R_s es la distancia típica desde ese centro hasta cualquier tormenta; y A_SDE compara el ancho b contra el largo a de la elipse (0 = círculo perfecto; más cercano a 1 = corredor estirado).",
          variables: [
            { symbol: "n", meaning: "Cantidad total de eventos analizados." },
            { symbol: "\\mathbf{s}_i", meaning: "Posición (x_i, y_i) en kilómetros del evento i." },
            { symbol: "\\bar{\\mathbf{s}}", meaning: "Centro medio aritmético de todas las ubicaciones (km)." },
            { symbol: "R_s", meaning: "Radio de dispersión estándar respecto al centro medio (km)." },
            { symbol: "a", meaning: "Semieje mayor de la elipse SDE (dirección principal, km)." },
            { symbol: "b", meaning: "Semieje menor de la elipse SDE (eje transversal, km)." },
            { symbol: "A_{\\mathrm{SDE}}", meaning: "Índice de alargamiento direccional entre 0 y 1." },
          ],
        },
        {
          id: "cap1_shifts_eq",
          label: "Centro medio ponderado por marcas y vector de desplazamiento Δ",
          latex: String.raw`\bar{\mathbf{s}}_w = \frac{\sum_{i=1}^{n}w_i\mathbf{s}_i}{\sum_{i=1}^{n}w_i}, \qquad \Delta = \|\bar{\mathbf{s}}_B - \bar{\mathbf{s}}_A\|_2`,
          description:
            "Permite preguntar si las tormentas más lluviosas, extensas o duraderas ocurren en el mismo sitio promedio que el total general.",
          plainTranslation:
            "En vez de contar cada evento por igual, se le da mayor peso w_i al evento con más lluvia o duración; luego Δ mide cuántos kilómetros en línea recta se corrió el centro al cambiar de estación o aplicar ese peso.",
          variables: [
            { symbol: "w_i", meaning: "Peso físico del evento i (lluvia max_pp, área nubosa o duración)." },
            { symbol: "\\bar{\\mathbf{s}}_w", meaning: "Centro de gravedad desplazado hacia los eventos con mayor peso (km)." },
            { symbol: "\\bar{\\mathbf{s}}_A, \\bar{\\mathbf{s}}_B", meaning: "Centros medios de los dos momentos o estratos comparados (km)." },
            { symbol: "\\Delta", meaning: "Distancia en línea recta entre ambos centros medios (km)." },
          ],
        },
        {
          id: "cap1_extents_eq",
          label: "Cobertura porcentual sobre la ventana formal W (%W)",
          latex: String.raw`\%W = 100 \cdot \frac{A_{\mathrm{env}}}{|W|}, \qquad A_{\mathrm{MBR}} \ge A_{\mathrm{MRR}} \ge A_{\mathrm{convexo}} \ge A_{\alpha}`,
          description:
            "Compara qué proporción del área formal de estudio está cubierta por cada geometría envolvente.",
          plainTranslation:
            "Divide el área de cada figura envolvente entre el área total de estudio |W| (296.021 km²); la Forma Alfa cóncava ajusta mejor el contorno real y evita contar espacio vacío dentro de rectángulos amplios.",
          variables: [
            { symbol: "A_{\\mathrm{env}}", meaning: "Área interior de la envolvente evaluada (km²)." },
            { symbol: "|W|", meaning: "Área fija de la ventana formal de estudio (296.021,12 km²)." },
            { symbol: "\\%W", meaning: "Porcentaje del territorio formal cubierto por esa geometría." },
            { symbol: "A_{\\alpha}, A_{\\mathrm{convexo}}", meaning: "Áreas de la Forma Alfa cóncava y del Casco Convexo (km²)." },
          ],
        },
      ],
    },
    discussion: [
      "La elipse SDE orientada entre ~60° y 66° (anisotropía ≈ 0,21–0,25) refleja la alineación del sistema andino-caribeño sobre W, mientras la brecha entre centro medio y mediana cuantifica asimetría hacia el Pacífico chocoano.",
      "Los desplazamientos centrográficos muestran una migración meridional estacional (DEF–MAM–JJA–SON) y un sesgo geográfico sistemático al ponderar por lluvia máxima (max_pp) o duración.",
      "Mientras la MBR y el Casco Convexo engloban vastos sectores oceánicos vacíos, la Forma Alfa recorta la envolvente cóncava efectiva y evita inflar el área ocupada.",
    ],
    conclusion: [
      "Los descriptores centrográficos individuales y sus desplazamientos sintetizan la asimetría, orientación y ciclo de vida (P1 → P2 ≈ 39,1 km) de la convección organizada.",
      "La Forma Alfa proporciona la referencia geométrica realista del soporte espacial ocupado antes de simular procesos nulos CSR.",
    ],
  },
  cap2: {
    id: "cap2",
    shortLabel: "Cap. 2 · CSR, cuadrantes y densidad",
    eyebrow:
      "Capítulo 2 · Efectos de primer orden, simulación CSR y densidad (#/10/13–25)",
    title:
      "Simulación CSR, densidad y estadística de cuadrantes, departamentos, hex-binning, KDE, Nadaraya–Watson y Poisson",
    lead: "Contraste de primer orden siguiendo la secuencia completa del currículo: simulación CSR sobre W y Forma Alfa, densidad de cuadrantes (50 × 50 km), prueba χ² QStatistic (Observado vs. CSR) con sensibilidad MAUP, departamentos reales GADM 4.1, hex-binning multi-escala, KDE con ancho de banda variable, regresión espacial Nadaraya–Watson y modelo paramétrico Poisson log-lineal, todo estandarizable en múltiplos relativos × CSR.",
    mentorRef:
      "03_PointPattern (§Aleatoriedad, Cuadrantes, KDE y Poisson) · Diapositivas #/10/13–25",
    methodology: {
      summary:
        "Para probar si la frecuencia de eventos cambia de un territorio a otro (efecto de primer orden) o si podría explicarse por puro azar uniforme (CSR), se comparan cuadrículas de distintos tamaños, departamentos reales, superficies suaves KDE, promedios locales de marcas Nadaraya–Watson y un modelo predictivo de Poisson.",
      intuitiveQuestion:
        "¿Los sistemas convectivos caen repartidos al azar como gotas uniformes sobre el mapa, o prefieren ciertas regiones y qué variables explican esa variación?",
      plainExplanation:
        "Imagine lanzar exactamente el mismo número de puntos al azar sobre el mapa (eso es CSR, aleatoriedad espacial completa) y luego dividir el territorio en celdas o departamentos para contar cuántos cayeron en cada uno. Como las celdas de los bordes y los departamentos tienen áreas distintas, nunca basta con mirar el conteo bruto: dividimos entre el área efectiva y entre la densidad promedio global para expresar todo en múltiplos '× CSR' (donde 1,0× significa densidad exactamente promedio y 2,5× significa dos veces y media lo esperado por azar).",
      stepByStep: [
        "Construir una simulación de referencia al azar uniforme (CSR) tanto en toda la ventana W como dentro de la Forma Alfa para distinguir concentración real frente a forma geográfica.",
        "Contar eventos en cuadrantes cuadrados (50 × 50 km), mallas hexagonales y 24 departamentos reales GADM 4.1, dividiendo cada conteo entre su área efectiva y comparando la varianza observada contra el promedio (VMR y χ²).",
        "Cambiar deliberadamente el tamaño de la cuadrícula (2×2, 4×4, 6×6, 25–100 km) para verificar si las conclusiones resisten el efecto de escala (MAUP).",
        "Trazar superficies continuas KDE (cuántos eventos ocurren por km² según ancho de banda h), contrastarlas con Nadaraya–Watson (qué tan severos son max_pp, area_tb o duración en cada zona) y ajustar una regresión espacial de Poisson según posición (x, y) y distancia a la costa.",
      ],
      readingGuide: [
        {
          signal: "1,0× CSR vs. > 2,0× CSR",
          meaning:
            "1,0× equivale al promedio homogéneo del mapa; valores ≥ 2,0× señalan focos convectivos que duplican la densidad esperada al azar.",
        },
        {
          signal: "VMR ≈ 1 vs. VMR >> 1 (y I_d > 1)",
          meaning:
            "Bajo puro azar, la varianza entre celdas iguala al promedio (VMR ≈ 1). Valores altos y p_MC < 0,05 confirman sobredispersión agrupada.",
        },
        {
          signal: "KDE vs. Nadaraya–Watson",
          meaning:
            "KDE mide frecuencia (¿cuántas tormentas hay?); Nadaraya–Watson mide severidad esperada dado que ocurre una (¿qué tan fuerte llueve allí?).",
        },
        {
          signal: "exp(β) en Poisson",
          meaning:
            "Factor multiplicativo: exp(β) = 0,75 por cada 100 km desde la costa significa que la tasa baja un 25 % al alejarse 100 km.",
        },
      ],
      bullets: [
        "Simulación de un patrón aleatorio completo (CSR) sobre toda la ventana W y restringida a la Forma Alfa.",
        "Densidad normalizada por área en cuadrantes de 50 × 50 km, prueba χ² QStatistic (Observado vs. CSR) y barrido de sensibilidad multiescala MAUP.",
        "Densidad justa sobre 24 polígonos departamentales reales GADM 4.1 recortados en W y teselaciones hexagonales de 25, 50 y 75 km.",
        "Mapas continuos KDE con corrección de borde de Diggle (h = 15, 25, 40 y 60 km), promedios locales de marcas Nadaraya–Watson (h = 25 km) y regresión log-lineal de Poisson.",
      ],
      equations: [
        {
          id: "cap2_quad_eq",
          label: "Densidad normalizada por área, múltiplo × CSR y prueba QStatistic",
          latex: String.raw`\hat{\lambda}_k = \frac{O_k}{|A_k \cap W|}, \qquad \rho_k = \frac{\hat{\lambda}_k}{\bar{\lambda}} = \frac{O_k}{E_k}, \qquad \chi^2 = \sum_{k=1}^{K}\frac{(O_k - E_k)^2}{E_k}`,
          description:
            "Convierte los conteos brutos por celda o departamento en densidades comparables por kilómetro cuadrado y en múltiplos relativos al azar.",
          plainTranslation:
            "Primero se divide el conteo O_k entre el área real de la celda (por si quedó recortada en el borde) y luego se compara contra el promedio general λ̄: ρ_k dice directamente cuántas veces supera (o queda por debajo) del azar uniforme, y χ² acumula esas discrepancias.",
          variables: [
            { symbol: "O_k", meaning: "Número observado de eventos dentro de la celda o departamento k." },
            { symbol: "|A_k \\cap W|", meaning: "Área efectiva de la celda k dentro de la ventana W (km²)." },
            { symbol: "E_k", meaning: "Conteo que tendría esa misma celda si los puntos cayeran al azar (λ̄ · |A_k ∩ W|)." },
            { symbol: "\\hat{\\lambda}_k", meaning: "Densidad local observada en la celda k (eventos/km²)." },
            { symbol: "\\bar{\\lambda}", meaning: "Densidad media global de toda la ventana (n / |W|)." },
            { symbol: "\\rho_k", meaning: "Intensidad relativa en múltiplos × CSR (1,0× = azar uniforme)." },
            { symbol: "\\chi^2, K", meaning: "Estadístico ji-cuadrado total sumado sobre las K celdas." },
          ],
        },
        {
          id: "cap2_vmr_hex_eq",
          label: "Sobredispersión (VMR), Morisita (I_d) y área hexagonal",
          latex: String.raw`\mathrm{VMR} = \frac{s_O^2}{\bar{O}}, \qquad I_d = K\frac{\sum_{k=1}^K O_k(O_k - 1)}{n(n - 1)}, \qquad A_{\mathrm{hex}} = \frac{\sqrt{3}}{2}\,d^2`,
          description:
            "Miden si las celdas presentan conteos parejos o contrastes extremos, y definen el área geométrica de los hexágonos regulares.",
          plainTranslation:
            "Si todas las celdas tuvieran conteos parecidos al azar, VMR e I_d rondarían 1,0. Cuando pocas celdas acumulan cientos de eventos y otras quedan casi vacías, la varianza s_O² dispara VMR e I_d muy por encima de 1.",
          variables: [
            { symbol: "\\bar{O}", meaning: "Promedio de eventos por celda entre las K celdas válidas." },
            { symbol: "s_O^2", meaning: "Varianza muestral de los conteos entre celdas." },
            { symbol: "\\mathrm{VMR}", meaning: "Razón varianza-media (≈ 1 bajo CSR; >> 1 en patrones agrupados)." },
            { symbol: "I_d", meaning: "Índice de dispersión de Morisita (> 1 indica concentración)." },
            { symbol: "d, A_{\\mathrm{hex}}", meaning: "Ancho entre caras del hexágono (km) y área interior completa (km²)." },
          ],
        },
        {
          id: "cap2_kde_nw_eq",
          label: "Superficie continua KDE de Diggle y promedio local Nadaraya–Watson",
          latex: String.raw`\hat{\lambda}_D(u) = \sum_{i=1}^{n}\frac{K_h(u - \mathbf{s}_i)}{e_h(\mathbf{s}_i)}, \qquad \hat{m}(u) = \frac{\sum_{i=1}^{n} m_i K_h(u - \mathbf{s}_i)}{\sum_{i=1}^{n} K_h(u - \mathbf{s}_i)}`,
          description:
            "Distingue la densidad continua de ocurrencia (KDE) frente al promedio espacial esperado de una variable física (Nadaraya–Watson).",
          plainTranslation:
            "KDE coloca una pequeña campana de radio h sobre cada punto y suma cuántas campanas se apilan (frecuencia/km², corregida en bordes por e_h). Nadaraya–Watson hace un promedio ponderado con esas mismas campanas para estimar cuánta lluvia o duración esperar si ocurre un evento en u.",
          variables: [
            { symbol: "u, h", meaning: "Punto del mapa (píxel 5 × 5 km) y radio de suavizado gaussiano h (km)." },
            { symbol: "K_h", meaning: "Peso decreciente con la distancia desde cada evento observado s_i." },
            { symbol: "e_h(\\mathbf{s}_i)", meaning: "Factor de corrección de borde de Diggle para no perder densidad junto a ∂W." },
            { symbol: "m_i", meaning: "Atributo físico del evento i (max_pp en mm/h, area_tb en km² o duración en h)." },
            { symbol: "\\hat{m}(u)", meaning: "Valor esperado condicional suavizado de esa marca física en u." },
          ],
        },
        {
          id: "cap2_ppm_eq",
          label: "Modelo paramétrico de Poisson log-lineal",
          latex: String.raw`\log\lambda(u) = \alpha + \sum_{p=1}^{P}\beta_p Z_p(u) \iff \lambda(u) = e^{\alpha}\prod_{p=1}^{P} e^{\beta_p Z_p(u)}`,
          description:
            "Modela la densidad esperada en celdas de 10 × 10 km como función matemática explícita de la ubicación y la distancia al mar.",
          plainTranslation:
            "A diferencia del mapa KDE (puramente descriptivo), el modelo Poisson cuantifica con un número exp(β_p) en qué porcentaje aumenta o disminuye la densidad esperada cuando nos desplazamos 100 km hacia el este, el norte o tierra adentro.",
          variables: [
            { symbol: "\\lambda(u)", meaning: "Densidad esperada predicha por el modelo en u (eventos/km²)." },
            { symbol: "\\alpha", meaning: "Nivel basal logarítmico en el centro de referencia del mapa." },
            { symbol: "Z_p(u)", meaning: "Covariable geográfica p en u (Este, Norte o distancia a la costa en bloques de 100 km)." },
            { symbol: "\\beta_p, e^{\\beta_p}", meaning: "Pendiente logarítmica y factor multiplicativo sobre la densidad." },
          ],
        },
      ],
    },
    discussion: [
      "Estandarizar las densidades mediante ρ = λ̂ / λ̄ (múltiplos × CSR) y habilitar una barra de color común (0×–3,5× CSR) permite comparar directamente Cuadrantes, Departamentos, Hex-binning, KDE y Poisson sin que los cambios de área o de tamaño muestral n distorsionen la lectura.",
      "Mientras KDE mide frecuencia espacial de sistemas (ev/km² o × CSR), Nadaraya–Watson revela qué zonas producen los eventos más lluviosos (max_pp), extensos (area_tb) o duraderos dado un evento.",
      "Tanto QStatistic Observado vs. CSR como el modelo Poisson log-lineal rechazan la hipótesis homogénea en todas las escalas MAUP.",
    ],
    conclusion: [
      "La intensidad convectiva sobre el noroeste colombiano exhibe un núcleo sólido (> 2×–3× CSR) sobre Chocó–Pacífico y el corredor Córdoba–Bolívar–Bajo Cauca.",
      "La combinación de métricas normalizadas (× CSR y ev/1.000 km²) más superficies condicionales Nadaraya–Watson distingue claramente las zonas de alta recurrencia respecto a las zonas de máxima severidad física.",
    ],
  },
  cap3: {
    id: "cap3",
    shortLabel: "Cap. 3 · Distancia y Ripley",
    eyebrow: "Capítulo 3 · Métodos basados en distancia y funciones de Ripley (#/10/26–33)",
    title:
      "Vecino más cercano (NN), distribución normal z, ANN multi-orden y funciones K, L, G y F",
    lead: "Evaluación de interacciones de segundo orden basada en distancias entre eventos: distancia al primer vecino más cercano con diagnóstico gráfico sobre la campana normal z (#/10/27), sensibilidad frente a corrección de borde (Donnelly vs. sin corrección), perfil multi-orden ANN(k = 1..20) y funciones K(r), L(r), G(r) y F(r) con envolventes Monte Carlo CSR.",
    mentorRef: "03_PointPattern (§Distance Methods & Ripley) · Diapositivas #/10/26–33",
    methodology: {
      summary:
        "Para estudiar cómo se organizan las distancias entre eventos sin depender de celdas ni departamentos artificiales, se mide qué tan cerca está cada tormenta de sus vecinas (1.º vecino NN y órdenes k = 1..20) y se trazan las cuatro funciones de Ripley (K, L, G y F) frente a 99 simulaciones aleatorias CSR.",
      intuitiveQuestion:
        "Sin trazar cuadrículas en el mapa, ¿las distancias reales entre tormentas son más cortas (agrupadas) o más largas (espaciadas) que si cayeran al azar?",
      plainExplanation:
        "Si dividimos el mapa en celdas, el resultado puede cambiar según dónde caigan las rayas. Los métodos de distancia evitan por completo las celdas: miden directamente kilómetros entre un punto y su vecino más próximo. La prueba de Clark–Evans usa el Teorema del Límite Central (una curva normal estándar) ajustada por Donnelly para no equivocarse junto al borde del mapa, y se valida también con simulación Monte Carlo directa y bootstrap 1D sobre las distancias observadas. Luego, las funciones G, F, K y L revisan esa relación a todas las distancias desde 0 km hasta la escala regional.",
      stepByStep: [
        "Calcular la distancia al vecino más cercano d̄₁ y dividirla entre lo esperado al azar (razón R): R < 1 muestra vecinos más apretados que el azar; el puntaje z ubica el patrón sobre la campana normal (Agrupado si z < −1,65).",
        "Extender el cálculo a los 20 vecinos más próximos (ANN para k = 1..20) para saber si el agrupamiento ocurre solo en parejas cercanas o en enjambres amplios de decenas de tormentas.",
        "Medir K(d) y L(d) − d contando cuántos pares de tormentas caben dentro de discos de radio creciente d, comparando la curva roja observada contra la mediana cyan y la nube negra de 99 mapas aleatorios.",
        "Contrastar la vista dual de G(d) (distancia desde un evento a su vecino más cercano) y F(d) (distancia desde sitios aleatorios de prueba hasta el evento más cercano) sobre el soporte adaptativo desde d = 0 km.",
      ],
      readingGuide: [
        {
          signal: "R < 1 y z < −1,65",
          meaning:
            "Agrupado estadísticamente significativo: si R = 0,64, las tormentas están un 36 % más cerca entre sí que bajo puro azar.",
        },
        {
          signal: "Curva roja G(d) encima de mediana cyan",
          meaning:
            "Alta proporción de puntos con vecinos muy cercanos a corta distancia: señal directa de agrupamiento local.",
        },
        {
          signal: "Curva roja F(d) debajo de mediana cyan",
          meaning:
            "Desde puntos al azar cuesta más trabajo encontrar una tormenta cercana porque hay amplios espacios vacíos entre núcleos.",
        },
        {
          signal: "L(d) − d > 0 sobre la banda negra",
          meaning:
            "Exceso acumulado de pares dentro del radio d respecto a la aleatoriedad completa CSR.",
        },
      ],
      bullets: [
        "Vecino más cercano (NN): razón R = d̄₁ / E[d₁] y campana normal z comparando Teorema del Límite Central con ajuste de borde de Donnelly, cálculo ingenuo, simulación Monte Carlo CSR en W e intervalo bootstrap 1D sobre {d_{i,(1)}}.",
        "Vecino más cercano multi-orden ANN(k = 1..20) para diagnosticar persistencia del agrupamiento desde la vecindad inmediata hasta grupos amplios.",
        "Funciones acumuladas K(d) y L(d) − d de Ripley con corrección de borde y sensibilidad radial hasta 60, 90 y 120 km.",
        "Alfabeto dual de G(d) y F(d) estilo mentor (izquierda: 99 trayectorias CSR + mediana cyan + observada roja; derecha: dispersión del patrón) con selector entre ventana W y caja delimitadora.",
      ],
      equations: [
        {
          id: "cap3_nn_eq",
          label: "Vecino más cercano: razón de Clark–Evans y ajuste de borde de Donnelly (TLC)",
          latex: String.raw`E[d_1]_{\mathrm{Don}} = \frac{1}{2\sqrt{\lambda}} + \left(0{,}0514 + \frac{0{,}041}{\sqrt{n}}\right)\frac{P(W)}{n}, \qquad R = \frac{\bar{d}_1}{E[d_1]_{\mathrm{Don}}}, \qquad z = \frac{\bar{d}_1 - E[d_1]_{\mathrm{Don}}}{\mathrm{SE}}`,
          description:
            "Explica por qué se utiliza la fórmula de Donnelly sobre la distribución normal del Teorema del Límite Central y se contrasta con Monte Carlo.",
          plainTranslation:
            "El Teorema del Límite Central garantiza que el promedio de distancias aleatorias sigue una campana normal; Donnelly solo agrega el término del perímetro P(W) porque los puntos cerca de la frontera tienen menos vecinos afuera. No se hace bootstrap remuestreando coordenadas con reemplazo porque repetir un punto generaría distancias de 0,0 km.",
          variables: [
            { symbol: "\\bar{d}_1", meaning: "Distancia media observada entre cada evento y su vecino más próximo (km)." },
            { symbol: "E[d_1]_{\\mathrm{Don}}", meaning: "Distancia esperada bajo puro azar dentro de la ventana W con corrección perimetral (km)." },
            { symbol: "\\lambda, n", meaning: "Densidad global (n / |W|) y número total de eventos." },
            { symbol: "P(W)", meaning: "Perímetro total del límite de estudio W (2.189,80 km)." },
            { symbol: "\\mathrm{SE}, z", meaning: "Error estándar teórico del promedio y puntaje normal sobre N(0, 1)." },
            { symbol: "R", meaning: "Razón de proximidad (R < 1 agrupado; R ≈ 1 aleatorio; R > 1 espaciado)." },
          ],
        },
        {
          id: "cap3_ann_eq",
          label: "Vecino más cercano multi-orden ANN(k = 1..20)",
          latex: String.raw`\bar{d}_k = \frac{1}{n}\sum_{i=1}^{n} d_{i,(k)}, \qquad E[d_k]_{\mathrm{CSR}} = \frac{\Gamma(k + 1/2)}{(k-1)!\sqrt{\pi\,\lambda}}`,
          description:
            "Mide la distancia promedio hacia el segundo, quinto, décimo o vigésimo vecino más próximo.",
          plainTranslation:
            "Repite la idea del primer vecino para k = 1, 2, …, 20 vecinos: si la razón observada/CSR sigue por debajo de 1,0 hasta k = 20, el agrupamiento abarca enjambres completos y no solo pares aislados.",
          variables: [
            { symbol: "k", meaning: "Orden del vecino evaluado (del 1.º al 20.º más cercano)." },
            { symbol: "\\bar{d}_k", meaning: "Distancia media observada hasta el k-ésimo vecino (km)." },
            { symbol: "E[d_k]_{\\mathrm{CSR}}", meaning: "Distancia esperada hasta el k-ésimo vecino bajo azar uniforme (km)." },
          ],
        },
        {
          id: "cap3_kl_eq",
          label: "Funciones acumuladas K(d) y L(d) − d de Ripley",
          latex: String.raw`\hat{K}(d) = \frac{|W|}{n(n-1)}\sum_{i=1}^{n}\sum_{j\ne i} w_{ij}\,\mathbf{1}\{\|\mathbf{s}_i-\mathbf{s}_j\|_2 \le d\}, \qquad L(d) - d = \sqrt{\frac{\hat{K}(d)}{\pi}} - d`,
          description:
            "Cuenta cuántos pares vecinos aparecen a una distancia menor o igual a d tras corregir efectos de borde.",
          plainTranslation:
            "Dibuja un círculo de radio d alrededor de cada evento y cuenta cuántos vecinos quedan adentro. La transformación L(d) − d nivela la referencia del azar puro en 0 km para leer directamente si hay exceso positivo (> 0) o déficit (< 0).",
          variables: [
            { symbol: "d", meaning: "Radio de vecindad evaluado en kilómetros." },
            { symbol: "w_{ij}", meaning: "Peso de corrección geométrica cerca de los bordes de W." },
            { symbol: "\\hat{K}(d)", meaning: "Conteo acumulado normalizado de pares dentro de la distancia d (km²)." },
            { symbol: "L(d) - d", meaning: "Versión centrada en cero (valores > 0 indican agrupamiento a escala d)." },
          ],
        },
        {
          id: "cap3_gf_eq",
          label: "Funciones G(d) (evento a vecino) y F(d) (espacio vacío)",
          latex: String.raw`\hat{G}(d) = \frac{1}{n}\sum_{i=1}^{n}\mathbf{1}\{d_{i,(1)} \le d\}, \qquad F_{\mathrm{CSR}}(d) = 1 - \exp\!\left(-\lambda \pi d^2\right)`,
          description:
            "Miden respectivamente qué porcentaje de tormentas tienen su vecino a menos de d km y cuán grandes son los huecos vacíos entre núcleos.",
          plainTranslation:
            "G(d) responde '¿qué fracción de eventos ya encontró vecino dentro de d km?' (sube rápido si hay grumos). F(d) responde '¿qué fracción de puntos al azar del mapa cae a ≤ d km de algún evento?' (sube lento si el patrón deja claros vacíos).",
          variables: [
            { symbol: "d_{i,(1)}", meaning: "Distancia desde el evento i hasta su vecino más cercano (km)." },
            { symbol: "\\hat{G}(d)", meaning: "Proporción acumulada (0 a 1) de eventos con primer vecino dentro de d km." },
            { symbol: "F_{\\mathrm{CSR}}(d)", meaning: "Proporción esperada desde puntos aleatorios de control hacia el evento más próximo." },
          ],
        },
      ],
    },
    discussion: [
      "En todos los conjuntos (P1–P6.2), z cae profundamente en la cola izquierda de agrupamiento extremo (z < −1,65), manteniéndose la razón ANN < 1 hasta k = 20 vecinos.",
      "El ascenso rápido de G(r) sobre la banda CSR junto con el rezago de F(r) por debajo de la banda confirman núcleos convectivos densos separados por amplios espacios con baja ocupación.",
    ],
    conclusion: [
      "El agrupamiento espacial de los sistemas convectivos es robusto desde escalas de kilómetros (< 10 km) hasta decenas de kilómetros (> 60 km) independientemente de la corrección de borde.",
    ],
  },
  cap4: {
    id: "cap4",
    shortLabel: "Cap. 4 · Densidad DBSCAN",
    eyebrow: "Capítulo 4 · Identificación de agrupamientos por densidad (#/10/34–38)",
    title: "Agrupamiento espacial no marcado mediante DBSCAN y sensibilidad de parámetros",
    lead: "Detección de conglomerados exclusivamente sobre coordenadas espaciales proyectadas (x_km, y_km) mediante DBSCAN (ε, minPts), calibración geométrica mediante curva k-distancia y análisis de sensibilidad completo sobre la rejilla paramétrica.",
    mentorRef: "03_PointPattern (§Clustering DBSCAN) · Diapositivas #/10/34–38",
    methodology: {
      summary:
        "DBSCAN descubre agrupaciones geográficas de forma automática buscando zonas donde los puntos están suficientemente apretados dentro de un radio ε, sin exigir que los núcleos sean circulares y aislando los eventos sueltos como ruido.",
      intuitiveQuestion:
        "¿Cómo separar regiones densas de tormentas de forma libre (sin imponer círculos ni saber cuántos grupos existen) y descartar eventos aislados?",
      plainExplanation:
        "Imagine ir caminando punto por punto con un compás abierto al radio ε (en kilómetros reales). Si dentro de ese círculo caen al menos minPts eventos, el punto es un 'punto núcleo' y funda o continúa una agrupación conectando en cadena a sus vecinos densos. Los puntos que apenas alcanzan el borde de un núcleo quedan en el 'borde' del grupo, y los puntos solitarios que no reúnen suficientes vecinos quedan etiquetados como ruido (−1).",
      stepByStep: [
        "Fijar dos reglas sencillas: el radio de búsqueda ε en kilómetros y el mínimo de vecinos minPts dentro de ese disco.",
        "Clasificar cada punto del mapa: Núcleo (≥ minPts vecinos dentro de ε), Borde (menos de minPts vecinos, pero dentro del radio ε de algún núcleo) o Ruido (−1, aislado).",
        "Expandir en cadena cada agrupación desde un punto núcleo hacia todos los núcleos vecinos que se toquen por discos de radio ε (animación espacial paso a paso).",
        "Apoyarse en la curva k-dist (codo geométrico) y en la matriz de sensibilidad ε × minPts para evitar tanto el exceso de fragmentos diminutos (ε muy pequeño) como el encadenamiento de casi todo el país en un solo bloque (ε ≥ 20 km).",
      ],
      readingGuide: [
        {
          signal: "Punto núcleo vs. Borde vs. Ruido (−1)",
          meaning:
            "Los núcleos forman el esqueleto denso de la agrupación; el borde acompaña la frontera y el ruido (−1) queda sin grupo por baja densidad local.",
        },
        {
          signal: "Codo k-dist (~11,4–12,4 km)",
          meaning:
            "Marca el radio ε justo donde los eventos dejan de estar pegados en focos densos y saltan a distancias de fondo disperso.",
        },
        {
          signal: "Silhouette (0 a 1) y ARI (0 a 1)",
          meaning:
            "Silhouette alto indica núcleos bien separados; ARI cercano a 1 muestra que dos configuraciones producen casi la misma partición.",
        },
      ],
      bullets: [
        "Clasificación geométrica exacta sobre coordenadas planas EPSG:9377 distinguiendo puntos núcleo, puntos borde y ruido (−1).",
        "Animación interactiva de la expansión por densidad paso a paso sobre nuestro mapa satelital de Colombia con círculos de radio físico ε.",
        "Curva k-distancia ordenada (k = 10) para localizar el codo natural de escala espacial.",
        "Matriz paramétrica completa de 24 combinaciones (ε ∈ {5, 10, 15, 20, 30, 50} km × minPts ∈ {5, 10, 15, 25}).",
      ],
      equations: [
        {
          id: "cap4_dbscan_eq",
          label: "Vecindad métrica de radio ε y condición de punto núcleo en DBSCAN",
          latex: String.raw`N_{\varepsilon}(p) = \{q \in \mathcal{P} : \|p - q\|_2 \le \varepsilon\}, \qquad |N_{\varepsilon}(p)| \ge \mathrm{minPts}`,
          description:
            "Define exactamente qué puntos entran dentro del círculo de búsqueda alrededor de p y cuándo p tiene suficiente densidad local para expandir un clúster.",
          plainTranslation:
            "Tome cada punto p y trace un círculo de radio ε km a su alrededor; si dentro del círculo hay al menos minPts eventos, p es un punto núcleo capaz de unir vecinos cercanos en una misma agrupación continua.",
          variables: [
            { symbol: "p, q", meaning: "Evento central evaluado p y evento vecino candidato q en el mapa." },
            { symbol: "\\mathcal{P}", meaning: "Conjunto total de coordenadas de eventos en EPSG:9377 (km)." },
            { symbol: "N_{\\varepsilon}(p)", meaning: "Lista de puntos que caen a ≤ ε kilómetros de distancia respecto a p." },
            { symbol: "\\varepsilon", meaning: "Radio de vecindad en kilómetros reales sobre el terreno." },
            { symbol: "\\mathrm{minPts}", meaning: "Cantidad mínima de vecinos exigida dentro del disco para ser núcleo." },
          ],
        },
        {
          id: "cap4_kdist_eq",
          label: "Densidad umbral equivalente del disco métrico",
          latex: String.raw`\rho_{\min} = \frac{\mathrm{minPts}}{\pi\,\varepsilon^2}, \qquad s(i) = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}}`,
          description:
            "Traduce cualquier pareja (ε, minPts) en densidad mínima por km² y mide mediante Silhouette qué tan nítida queda la separación entre grupos.",
          plainTranslation:
            "Exigir minPts dentro de un círculo de área π·ε² equivale a fijar una densidad mínima convectiva ρ_min. Silhouette s(i) positivo indica que los clústeres obtenidos son más compactos por dentro que la distancia al clúster vecino.",
          variables: [
            { symbol: "\\rho_{\\min}", meaning: "Densidad local mínima exigida para iniciar un núcleo (eventos/km²)." },
            { symbol: "a(i), b(i)", meaning: "Distancia media de un evento agrupado a su propio clúster y al más cercano." },
            { symbol: "s(i)", meaning: "Coeficiente Silhouette entre −1 y +1 (valores positivos indican buena separación)." },
          ],
        },
      ],
    },
    discussion: [
      "La rejilla paramétrica evidencia el umbral crítico entre ε = 10 km (donde los focos locales permanecen separados) y ε ≥ 30–50 km (donde coalescen en un corredor continuo).",
    ],
    conclusion: [
      "DBSCAN traduce la densidad espacial en agrupamientos geométricos libres de supuestos de esfericidad.",
    ],
  },
  cap5: {
    id: "cap5",
    shortLabel: "Cap. 5 · Marcados y regionalización",
    eyebrow: "Capítulo 5 · Clustering de puntos marcados y regionalización (#/10/39–57)",
    title:
      "Clustering jerárquico (Ward), K-Means y regionalización con restricción espacial KNN",
    lead: "Agrupamiento multivariado combinando posición (x_km, y_km) y atributos físicos convectivos: evaluación de métodos de enlace mediante correlación cofenética, dendrograma de Ward, partición K-Means (codo y Silhouette) y regionalización contigua restringida por vecinos más cercanos KNN con análisis de sensibilidad.",
    mentorRef:
      "03_PointPattern (§Hierarchical, K-Means & Regionalization) · Diapositivas #/10/39–57",
    methodology: {
      summary:
        "Cuando no solo importa dónde caen las tormentas sino también cuán intensas, extensas o duraderas son, se estandarizan ubicación y atributos físicos para clasificar regímenes convectivos (Ward y K-Means) y regionalizar zonas geográficamente contiguas mediante vecindad espacial KNN(k).",
      intuitiveQuestion:
        "¿Cómo definir familias o regiones de tormentas que compartan lluvia, tamaño y duración similares sin mezclar regiones geográficamente desconectadas?",
      plainExplanation:
        "Como el área nubosa mide miles de km² y la lluvia mide decenas de mm/h, primero estandarizamos todas las variables a una misma escala (puntajes z). Luego comparamos dos enfoques: agrupar libremente en el espacio de atributos (donde una tormenta del Chocó y otra de Santander pueden quedar en el mismo grupo si tienen lluvia parecida) frente a regionalizar obligando a que solo se fusionen eventos geográficamente vecinos en un grafo KNN(k). Así medimos con exactitud cuánto se gana en compacidad geográfica frente a la similitud física.",
      stepByStep: [
        "Estandarizar cada variable (coordenadas, lluvia máxima, lluvia media, área nubosa, duración y fracción intensa) restando su media y dividiendo entre su desviación estándar para evitar sesgos de unidad.",
        "Probar métodos jerárquicos aglomerativos (Simple, Completo, Promedio UPGMA y Ward) y medir mediante correlación cofenética qué árbol respeta mejor las distancias originales antes de cortar en K = 4 grupos.",
        "Barrer particiones K-Means desde K = 2 hasta K = 10 buscando el 'codo' donde la reducción de inercia WCSS se frena y el índice Silhouette alcanza un buen equilibrio.",
        "Aplicar regionalización restringida por grafo espacial KNN(k) para k = 8, 15 y 25 vecinos, contrastando el radio geográfico intrarregión R_s frente al agrupamiento libre sin vecinos.",
      ],
      readingGuide: [
        {
          signal: "Correlación cofenética r (0 a 1)",
          meaning:
            "Mide fidelidad del dendrograma: valores cercanos a 0,70–0,85 indican que las ramas del árbol reflejan fielmente las similitudes reales.",
        },
        {
          signal: "Curva WCSS (codo) y Silhouette",
          meaning:
            "El codo en WCSS señala desde qué K deja de justificarse agregar más grupos; mayor Silhouette indica grupos más separados entre sí.",
        },
        {
          signal: "R_s medio espacial vs. Silhouette de marcas",
          meaning:
            "Al activar KNN(k), el radio territorial R_s cae drásticamente (regiones compactas sobre el mapa) a costa de un leve ajuste en el Silhouette físico.",
        },
      ],
      bullets: [
        "Estandarización multivariada z sobre posición espacial y marcas físicas (max_pp, mean_pp, area_tb, duración y fracción convectiva intensa).",
        "Comparación cofenética de cuatro reglas de enlace jerárquico, dendrograma truncado y perfiles de Ward (K = 4).",
        "Sensibilidad K-Means (K = 2..10) con curva combinada de inercia WCSS y Silhouette para K = 5 perfiles.",
        "Regionalización espacial restringida por grafo KNN(k ∈ {8, 15, 25}) comparada cara a cara frente al agrupamiento libre sobre atributos.",
      ],
      equations: [
        {
          id: "cap5_z_wcss_eq",
          label: "Estandarización de variables (z) e inercia intragrupo K-Means (WCSS)",
          latex: String.raw`z_{ij} = \frac{x_{ij} - \bar{x}_j}{s_j}, \qquad \mathrm{WCSS}(K) = \sum_{k=1}^{K}\sum_{i \in C_k}\|\mathbf{z}_i - \boldsymbol{\mu}_k\|_2^2`,
          description:
            "Iguala las escalas de variables medidas en mm/h, km² y horas antes de medir qué tan homogéneos son los centroides K-Means.",
          plainTranslation:
            "Restar el promedio y dividir por la desviación estándar convierte lluvia, área y duración en puntajes comparables sin unidades; luego WCSS suma las diferencias dentro de cada grupo para ver cuándo añadir otro centroide ya aporta poco.",
          variables: [
            { symbol: "x_{ij}, \\bar{x}_j, s_j", meaning: "Valor original, promedio y desviación estándar de la variable j." },
            { symbol: "z_{ij}", meaning: "Valor estandarizado sin unidades del evento i en la variable j." },
            { symbol: "K, C_k", meaning: "Número de grupos y conjunto de eventos asignados al grupo k." },
            { symbol: "\\boldsymbol{\\mu}_k", meaning: "Centroide promedio multivariado del grupo k." },
            { symbol: "\\mathrm{WCSS}(K)", meaning: "Varianza total residual dentro de los K grupos (menor = grupos más apretados)." },
          ],
        },
        {
          id: "cap5_reg_eq",
          label: "Criterio de Ward restringido al grafo de vecindad espacial KNN(k)",
          latex: String.raw`\min_{(A, B) \in E_{\mathrm{KNN}(k)}} \frac{|A|\,|B|}{|A| + |B|}\|\bar{\mathbf{z}}_A - \bar{\mathbf{z}}_B\|_2^2, \qquad \bar{R}_s = \frac{1}{K}\sum_{c=1}^{K} R_s(C_c)`,
          description:
            "Fusiona únicamente parejas de grupos físicamente adyacentes que minimizan la pérdida de homogeneidad en sus marcas físicas.",
          plainTranslation:
            "Solo deja unir dos zonas A y B si están conectadas entre los k vecinos más cercanos del mapa, escogiendo la unión con atributos más parecidos; después R̄_s mide en kilómetros qué tan compactas quedaron esas regiones.",
          variables: [
            { symbol: "E_{\\mathrm{KNN}(k)}", meaning: "Conexiones espaciales permitidas entre los k vecinos más próximos." },
            { symbol: "\\bar{\\mathbf{z}}_A, \\bar{\\mathbf{z}}_B", meaning: "Promedios físicos estandarizados de las zonas candidatas A y B." },
            { symbol: "|A|, |B|", meaning: "Cantidad de eventos en cada zona antes de fusionarse." },
            { symbol: "\\bar{R}_s", meaning: "Radio de dispersión territorial promedio de las K regiones (km)." },
          ],
        },
      ],
    },
    discussion: [
      "Imponer conectividad espacial KNN compacta drásticamente el radio de dispersión geográfica intrarregión R_s frente al agrupamiento libre de marcas, a cambio de un ajuste moderado en la homogeneidad estadística pura.",
    ],
    conclusion: [
      "La secuencia Ward → K-Means → KNN(k) permite construir regiones territorialmente coherentes y diferenciadas por severidad física.",
    ],
  },
  cap6: {
    id: "cap6",
    shortLabel: "Cap. 6 · Regresión Lineal Gaussiana",
    eyebrow: "Capítulo 6 · Tema 1.2 · GLM Familia Normal (#/11/00–02)",
    title:
      "Regresión lineal Gaussiana (OLS): tendencia espacial continua y diagnóstico de residuos",
    lead: "Modelado de la intensidad transformada log(Y + 1), conteo directo y severidad pluviométrica media sobre la malla de 20 × 20 km (775 celdas válidas en W) mediante Mínimos Cuadrados Ordinarios (enlace identidad).",
    mentorRef:
      "04_GLMPhyton (§Distribución Normal y OLS) · Diapositivas #/11/00–02",
    methodology: {
      summary:
        "La regresión Gaussiana asume una distribución Normal alrededor de la media esperada con enlace identidad: cada cambio unitario en un predictor suma o resta directamente una cantidad fija β en la respuesta.",
      intuitiveQuestion:
        "¿Cuánto varía la intensidad convectiva esperada de cada celda al cambiar su ubicación, área, curvatura geográfica o cercanía al mar mediante una relación lineal aditiva?",
      plainExplanation:
        "Imagine trazar un plano inclinado y suavemente curvado sobre el mapa de Colombia para explicar qué tanto llueve o cuántos eventos ocurren por celda. Como los conteos brutos tienen una cola muy larga a la derecha, primero aplicamos log(Y + 1) para volver más simétrica la campana de errores; sin embargo, si la variable original es un conteo discreto con muchos valores pequeños, este primer paso nos prepara para comparar por qué luego necesitaremos enlaces logarítmicos (Logística, Poisson y Binomial Negativa).",
      stepByStep: [
        "Agregar los eventos del catálogo activo (P1–P6.2) sobre la grilla regular de 20 × 20 km recortada a W (n = 775 celdas ≥ 10 km²) y calcular su área real, coordenadas estandarizadas, distancia a la costa y sector marítimo/continental.",
        "Transformar el conteo con log(Y + 1) para estabilizar la varianza y ajustar cuatro especificaciones crecientes desde el modelo nulo hasta el cuadrático completo.",
        "Verificar los supuestos clásicos de OLS sobre los residuos (normalidad Q–Q, Shapiro–Wilk, ausencia de patrón frente a covariables y factor de inflación de varianza VIF).",
      ],
      readingGuide: [
        {
          signal: "R² y R² ajustado",
          meaning:
            "Fracción de la variabilidad territorial explicada por los predictores (más cercano a 1 implica mejor ajuste lineal).",
        },
        {
          signal: "VIF < 5",
          meaning:
            "Confirma que los predictores geográficos no sufren multicolinealidad severa que distorsione los signos de β.",
        },
        {
          signal: "Residuos alrededor de 0",
          meaning:
            "Pares rojo/azul equilibrados en el mapa y puntos pegados a la diagonal Q–Q indican supuestos gaussianos razonables.",
        },
      ],
      bullets: [
        "Evaluación comparativa sobre tres respuestas: log(Y + 1) (principal), conteo directo Y y lluvia máxima media condicional.",
        "Diagnóstico de colinealidad VIF en todas las covariables geográficas reales de W.",
        "Gráficos de Observado vs. Predicho, Q–Q normal y residuos frente a área, distancia a costa y coordenadas.",
      ],
      equations: [
        {
          id: "cap6_ols_eq",
          label: "Modelo lineal Gaussiano (enlace identidad) sobre log(Y + 1)",
          latex: String.raw`\mathbb{E}[\log(Y_i + 1)] = \mu_i = \beta_0 + \sum_{j=1}^{p}\beta_j Z_{ij}, \qquad \varepsilon_i \sim \mathcal{N}(0, \sigma^2)`,
          description:
            "Relaciona linealmente la esperanza de la respuesta transformada con las covariables geográficas estandarizadas.",
          plainTranslation:
            "La intensidad esperada en la celda i se obtiene sumando el valor base β₀ más el aporte lineal de área, coordenadas, curvatura geográfica, costa y sector marítimo.",
          variables: [
            { symbol: "Y_i", meaning: "Conteo de eventos convectivos observado en la celda i (20 × 20 km)." },
            { symbol: "Z_{ij}", meaning: "Covariable geográfica j estandarizada (media 0, desviación 1) o indicador marítimo." },
            { symbol: "\\beta_0, \\beta_j", meaning: "Intercepto y pendiente aditiva estimada por mínimos cuadrados." },
            { symbol: "\\varepsilon_i, \\sigma^2", meaning: "Residuo aleatorio centrado en cero con varianza constante." },
          ],
        },
      ],
    },
    discussion: [
      "Aunque OLS sobre log(Y + 1) captura la tendencia macro-espacial con R² elevado, los diagnósticos de residuos evidencian por qué transformar un conteo no reemplaza un modelo probabilístico discreto.",
    ],
    conclusion: [
      "La regresión Gaussiana constituye la línea base lineal aditiva y justifica el salto a modelos Logístico y de Poisson para eventos binarios y conteos espaciales.",
    ],
  },
  cap7: {
    id: "cap7",
    shortLabel: "Cap. 7 · Regresión Logística",
    eyebrow: "Capítulo 7 · Tema 1.2 · GLM Binomial · Logística (#/11/03–16)",
    title:
      "Regresión logística binomial: Logit, Odds Ratios, ROC–AUC, matriz de confusión y validación cruzada",
    lead: "Modelado probabilístico de ocurrencia binaria en celdas (alta recurrencia convectiva y presencia de tormentas extremas P90) y sensibilidad a escala de evento individual mediante enlace Logit, Odds Ratios con IC 95 %, curva ROC interactiva, matriz de confusión 2×2 y validación cruzada 5-fold.",
    mentorRef:
      "04_GLMPhyton (§Distribución Binomial y Logística + Actividades 2 y 4) · Diapositivas #/11/03–16",
    methodology: {
      summary:
        "Cuando la respuesta solo admite dos estados (0 = ausencia / baja actividad, 1 = presencia / alta actividad), una recta lineal podría predecir probabilidades menores que 0 o mayores que 1. El enlace Logit transforma la probabilidad en log-odds ilimitados y garantiza predicciones válidas en [0, 1].",
      intuitiveQuestion:
        "¿Qué probabilidad tiene una celda del noroeste de Colombia de presentar alta actividad convectiva o tormentas extremas P90, y cómo cambian sus momios (Odds) al acercarse al mar o cambiar de latitud?",
      plainExplanation:
        "Piense en una apuesta climática: si la probabilidad de superar el umbral es p = 0,75, los momios (Odds) son 0,75 / 0,25 = 3 a 1 a favor. Tomar el logaritmo natural de esos Odds los convierte en una escala continua de menos infinito a más infinito donde sí funciona una combinación lineal de covariables. Luego, aplicando la curva en forma de «S» (función sigmoide), recuperamos una probabilidad entre 0 % y 100 % y elegimos un umbral de corte τ para clasificar cada celda en positivo o negativo.",
      stepByStep: [
        "Definir el evento binario Y ∈ {0, 1}: alta recurrencia (conteo ≥ mediana), presencia de al menos un sistema extremo P90 o lluvia intensa a escala de evento individual (max_pp ≥ 10 mm/h).",
        "Estimar los coeficientes β por Máxima Verosimilitud (MLE) y exponenciarlos como Odds Ratios (OR = exp(β)) con su intervalo de confianza al 95 %.",
        "Evaluar la bondad global con LLR, AIC, BIC y los tres Pseudo-R² (McFadden, Cox–Snell y Nagelkerke), medir discriminación mediante la curva ROC–AUC y explorar en vivo la matriz de confusión 2×2 según el umbral τ.",
        "Validar estabilidad fuera de muestra mediante validación cruzada estratificada k-fold (k = 5).",
      ],
      readingGuide: [
        {
          signal: "OR = exp(β) > 1 (o < 1)",
          meaning:
            "OR = 1,80 multiplica por 1,80 los momios (+80 %) por cada incremento unitario del predictor; OR = 0,55 los reduce en 45 %.",
        },
        {
          signal: "AUC-ROC (0,5 a 1,0)",
          meaning:
            "Probabilidad de asignar mayor puntaje a una celda positiva que a una negativa; > 0,80 indica muy buena discriminación.",
        },
        {
          signal: "Pseudo-R² (McFadden / Nagelkerke)",
          meaning:
            "No equivale al R² lineal; en McFadden valores entre 0,20 y 0,40 suelen reflejar excelente poder explicativo logístico.",
        },
        {
          signal: "Umbral τ y Youden J",
          meaning:
            "Subir τ reduce falsas alarmas (FP) pero aumenta omisiones (FN); el punto de Youden maximiza Sensibilidad + Especificidad − 1.",
        },
      ],
      bullets: [
        "Tres objetivos binarios conmutables: dos en malla espacial de 20 × 20 km y uno en escala de evento individual.",
        "Tabla resumen estilo MLE completo (Log-Likelihood, LL-Null, LLR p-value, McFadden, Cox–Snell y Nagelkerke).",
        "Deslizador interactivo de umbral τ conectado simultáneamente con la Curva ROC, Matriz de Confusión 2×2 y mapa satelital de aciertos/errores (TP, TN, FP, FN).",
        "Validación cruzada estratificada 5-fold (AUC, Exactitud y F1 por pliegue).",
      ],
      equations: [
        {
          id: "cap7_logit_eq",
          label: "Enlace Logit, probabilidad sigmoide y Odds Ratio",
          latex: String.raw`\ln\left(\frac{p_i}{1 - p_i}\right) = \eta_i = \beta_0 + \sum_{j=1}^{p}\beta_j Z_{ij}, \qquad p_i = \frac{1}{1 + e^{-\eta_i}}, \qquad \mathrm{OR}_j = e^{\beta_j}`,
          description:
            "Convierte el predictor lineal η_i en probabilidad acotada entre 0 y 1 y expresa los efectos multiplicativos sobre los momios.",
          plainTranslation:
            "La ecuación Logit suma los factores geográficos para calcular el puntaje η_i y lo pasa por la curva sigmoide para devolver una probabilidad exacta entre 0 % y 100 %.",
          variables: [
            { symbol: "p_i = P(Y_i=1\\mid\\mathbf{Z}_i)", meaning: "Probabilidad esperada de ocurrencia del evento binario en la unidad i." },
            { symbol: "p_i / (1 - p_i)", meaning: "Odds o razón entre probabilidad de ocurrencia y no ocurrencia." },
            { symbol: "\\eta_i", meaning: "Predictor lineal (log-odds) antes de aplicar la función sigmoide." },
            { symbol: "\\mathrm{OR}_j = e^{\\beta_j}", meaning: "Factor multiplicativo sobre los Odds ante +1 unidad en Z_j." },
          ],
        },
        {
          id: "cap7_pseudor2_eq",
          label: "Índices Pseudo-R² (McFadden, Cox–Snell y Nagelkerke)",
          latex: String.raw`R^2_{\mathrm{McF}} = 1 - \frac{\ell}{\ell_0}, \qquad R^2_{\mathrm{CS}} = 1 - e^{\frac{2(\ell_0 - \ell)}{n}}, \qquad R^2_{\mathrm{Nag}} = \frac{R^2_{\mathrm{CS}}}{1 - e^{2\ell_0/n}}`,
          description:
            "Cuantifican cuánto mejora la log-verosimilitud del modelo ajustado respecto al modelo nulo sin covariables.",
          plainTranslation:
            "Comparan el ajuste del modelo con predictores frente a predecir únicamente la proporción promedio global, normalizado entre 0 y 1 en la versión de Nagelkerke.",
          variables: [
            { symbol: "\\ell, \\ell_0", meaning: "Log-verosimilitud del modelo completo y del modelo nulo (solo intercepto)." },
            { symbol: "n", meaning: "Número total de celdas o eventos evaluados." },
            { symbol: "R^2_{\\mathrm{McF}}, R^2_{\\mathrm{Nag}}", meaning: "Versiones estándar y reescalada al máximo teórico 1." },
          ],
        },
      ],
    },
    discussion: [
      "La regresión logística traduce los gradientes geográficos en mapas calibrados de probabilidad espacial, permitiendo ajustar el compromiso operativo entre omisiones y falsas alarmas mediante el umbral τ.",
    ],
    conclusion: [
      "El modelo Logit ofrece alta capacidad discriminante validada en 5 pliegues estratificados y cuantifica con rigor el efecto de costa, sector marítimo y curvatura territorial mediante Odds Ratios.",
    ],
  },
  cap8: {
    id: "cap8",
    shortLabel: "Cap. 8 · Regresión de Poisson",
    eyebrow: "Capítulo 8 · Tema 1.2 · GLM Poisson · Conteos y Tasas (#/11/17–21)",
    title:
      "Regresión de Poisson: tasas de conteo con offset de área, función de enlace y sobredispersión",
    lead: "Modelado riguroso de conteos enteros no negativos por celda (total de eventos y tormentas extremas P90): comparación directa entre enlace identidad vs. enlace logarítmico, efecto corrector del offset log(área) en el borde de W, Razones de Tasas de Incidencia (IRR), mapas de predicción/diferencia y diagnóstico formal de sobredispersión.",
    mentorRef:
      "04_GLMPhyton (§Distribución de Poisson, enlaces, offset y Actividad 1) · Diapositivas #/11/17–21",
    methodology: {
      summary:
        "Para contar cuántas tormentas ocurren en cada celda, la distribución de Poisson exige enteros ≥ 0. El enlace logarítmico asegura predicciones siempre positivas y el término offset log(A_i) convierte el conteo bruto en una tasa comparable por kilómetro cuadrado aunque las celdas de borde tengan menor área.",
      intuitiveQuestion:
        "¿Cuántos sistemas convectivos se esperan por kilómetro cuadrado en cada celda según su geografía, por qué falla un enlace lineal identidad y cómo detectar si los datos tienen más dispersión de la que permite Poisson?",
      plainExplanation:
        "Si una celda completa mide 400 km² y una celda recortada en la frontera mide apenas 80 km², esperaríamos menos tormentas en la celda pequeña simplemente porque tiene menos área, no porque sea menos tormentosa. Sumar log(área) como offset fija su coeficiente en 1 para modelar automáticamente la densidad por km². Además, si Poisson asume que la varianza es igual a la media pero en nuestros datos reales la varianza resulta varias veces mayor (sobredispersión), sabremos con evidencia matemática exacta cuándo debemos pasar a Binomial Negativa.",
      stepByStep: [
        "Comparar cinco especificaciones didácticas: enlace identidad (revelando predicciones negativas imposibles), enlace log sin offset (sesgado por el área de borde), nulo con offset, lineal con offset y modelo cuadrático completo con offset.",
        "Interpretar cada coeficiente mediante su Razón de Tasas de Incidencia IRR = exp(β) (factor multiplicativo sobre la tasa esperada λ_i / A_i).",
        "Inspeccionar el mapa de frecuencia predicha ajustada por área y el mapa divergente de diferencias (Observado − Predicho) para localizar focos subestimados o sobreestimados.",
        "Ejecutar los diagnósticos de sobredispersión (dispersión de Pearson χ²_P/gl, gráfica Media vs. Varianza por deciles espaciales, prueba de Cameron–Trivedi y conteo de ceros observados vs. esperados).",
      ],
      readingGuide: [
        {
          signal: "IRR = exp(β)",
          meaning:
            "En escala multiplicativa, IRR = 1,35 significa +35 % en la tasa esperada por unidad adicional del predictor.",
        },
        {
          signal: "Offset log(A_i)",
          meaning:
            "Normaliza la exposición geométrica para que celdas costeras o fronterizas recortadas no sesguen las tasas estimadas.",
        },
        {
          signal: "Dispersión Pearson φ̂ > 1,5",
          meaning:
            "Señal inequívoca de sobredispersión: los errores estándar de Poisson son artificialmente optimistas y conviene usar Binomial Negativa (Cap. 9).",
        },
        {
          signal: "Ceros obs. > Ceros Poisson",
          meaning:
            "Cuando la suma de exp(−μ̂_i) queda por debajo de los ceros observados, hay exceso de ceros que motiva el Cap. 10 (ZIP/ZINB).",
        },
      ],
      bullets: [
        "Contraste experimental enlace identidad vs. enlace logarítmico + términos cuadráticos a lo largo del gradiente Oeste–Este.",
        "Mapas duales satelitales: frecuencia predicha ajustada por área e imagen divergente (Real − Predicho).",
        "Diagnóstico cuantitativo de equidispersión (Var = μ) frente a varianza observada en 10 estratos espaciales y prueba de Cameron–Trivedi.",
      ],
      equations: [
        {
          id: "cap8_poisson_eq",
          label: "Modelo GLM de Poisson con función de enlace log y offset de área",
          latex: String.raw`P(Y_i = y_i) = \frac{\mu_i^{y_i} e^{-\mu_i}}{y_i!}, \qquad \ln(\mu_i) = \ln(A_i) + \beta_0 + \sum_{j=1}^{p}\beta_j Z_{ij}, \qquad \mathrm{IRR}_j = e^{\beta_j}`,
          description:
            "Garantiza esperanzas estrictamente positivas proporcionales al área expuesta A_i de cada celda.",
          plainTranslation:
            "El modelo multiplica el área de la celda A_i por la tasa geográfica exp(η_i), de modo que ninguna predicción puede ser negativa y cada coeficiente actúa como multiplicador IRR.",
          variables: [
            { symbol: "Y_i \\in \\{0, 1, 2, \\dots\\}", meaning: "Número entero de eventos observados en la celda i." },
            { symbol: "A_i = |C_i \\cap W|", meaning: "Área efectiva de exposición en km² (término offset sin parámetro estimado)." },
            { symbol: "\\mu_i = \\mathbb{E}[Y_i]", meaning: "Conteo medio esperado bajo la geografía y el área de la celda." },
            { symbol: "\\mathrm{IRR}_j = e^{\\beta_j}", meaning: "Razón de Tasas de Incidencia ante un incremento unitario en Z_j." },
          ],
        },
        {
          id: "cap8_overdisp_eq",
          label: "Supuesto de equidispersión y estadístico de dispersión de Pearson",
          latex: String.raw`\mathbb{E}[Y_i] = \mathrm{Var}(Y_i) = \mu_i, \qquad \hat{\phi} = \frac{1}{n - p}\sum_{i=1}^{n}\frac{(y_i - \hat{\mu}_i)^2}{\hat{\mu}_i}`,
          description:
            "Evalúa si la variabilidad empírica respeta la igualdad media–varianza de Poisson o si exige un parámetro extra de dispersión.",
          plainTranslation:
            "En un mundo Poisson ideal, φ̂ ronda 1,0; si φ̂ supera claramente 1, las tormentas se agrupan o varían mucho más de lo esperado y Poisson subestima la incertidumbre.",
          variables: [
            { symbol: "\\hat{\\phi}", meaning: "Parámetro empírico de dispersión (Pearson χ² dividido entre grados de libertad)." },
            { symbol: "y_i, \\hat{\\mu}_i", meaning: "Conteo observado y conteo predicho por Poisson en la celda i." },
          ],
        },
      ],
    },
    discussion: [
      "El enlace logarítmico con offset corrige tanto las predicciones negativas como el efecto del borde de W, pero los estratos empíricos confirman que la varianza crece cuadráticamente por encima de la media.",
    ],
    conclusion: [
      "Poisson es indispensable como punto de partida para tasas espaciales y prueba diagnóstica; ante φ̂ > 1 severo, la inferencia rigurosa exige avanzar hacia Binomial Negativa (Cap. 9).",
    ],
  },
  cap9: {
    id: "cap9",
    shortLabel: "Cap. 9 · Binomial Negativa",
    eyebrow: "Capítulo 9 · Tema 1.2 · GLM Binomial Negativa (#/11/22)",
    title:
      "Regresión Binomial Negativa (NB2): modelado de sobredispersión y corrección de errores estándar",
    lead: "Extensión del modelo de conteo mediante familia Binomial Negativa NB2 con offset log(área), estimación por Máxima Verosimilitud de α (θ = 1/α), contraste AIC/LR frente a Poisson y ajuste cuadrático de la varianza.",
    mentorRef:
      "04_GLMPhyton (§Distribución Binomial Negativa y Actividad 3) · Diapositiva #/11/22",
    methodology: {
      summary:
        "La Binomial Negativa introduce un parámetro de heterogeneidad latente (α = 1/θ) que permite que la varianza crezca más rápido que la media, capturando la variabilidad extra entre celdas convectivas.",
      intuitiveQuestion:
        "¿Cuánto mejora el ajuste probabilístico y cuánto crecen los errores estándar reales cuando relajamos el supuesto rígido Var(Y) = μ de Poisson?",
      plainExplanation:
        "Mientras Poisson obliga a que la dispersión sea exactamente igual al promedio, la Binomial Negativa añade una «holgura» cuadrática α·μ² que refleja la heterogeneidad no observada entre regiones. Así mantiene prácticamente el mismo significado multiplicativo IRR en los coeficientes, pero corrige el exceso de confianza de Poisson en los valores p y mejora drásticamente el AIC.",
      stepByStep: [
        "Ajustar el modelo Binomial Negativo NB2 con exactamente los mismos predictores y offset log(área) del Cap. 8.",
        "Estimar el parámetro de sobredispersión α (y θ = 1/α) y contrastar H₀: α = 0 mediante prueba de razón de verosimilitudes (LR test) y reducción ΔAIC.",
        "Comparar columna a columna las razones de error estándar SE_NB / SE_Poisson y superponer la parábola teórica μ + αμ² sobre los estratos empíricos.",
      ],
      readingGuide: [
        {
          signal: "α > 0 (y θ = 1/α finito)",
          meaning:
            "A mayor α (menor θ), mayor sobredispersión; cuando α → 0 se recupera el caso límite de Poisson.",
        },
        {
          signal: "ΔAIC < −10 vs. Poisson",
          meaning:
            "Evidencia contundente a favor de la Binomial Negativa frente al modelo Poisson.",
        },
        {
          signal: "SE_NB / SE_Poisson > 1",
          meaning:
            "Muestra cuánto estaba subestimando Poisson la incertidumbre real de cada pendiente β.",
        },
      ],
      bullets: [
        "Comparación directa en tabla única: Poisson vs. Binomial Negativa NB2 (AIC, BIC, log-verosimilitud, ceros esperados).",
        "Diagnóstico gráfico de varianza lineal (Poisson) vs. varianza cuadrática (NB2) sobre datos reales.",
        "Mapas satelitales de frecuencia predicha NB2 y residuos de diferencia sobre Colombia.",
      ],
      equations: [
        {
          id: "cap9_nb_eq",
          label: "Función de varianza Binomial Negativa NB2 y enlace log",
          latex: String.raw`\ln(\mu_i) = \ln(A_i) + \beta_0 + \sum_{j=1}^{p}\beta_j Z_{ij}, \qquad \mathrm{Var}(Y_i) = \mu_i + \alpha\,\mu_i^2 = \mu_i + \frac{\mu_i^2}{\theta}`,
          description:
            "Mantiene la interpretación exponencial IRR mientras modela explícitamente la sobredispersión mediante α = 1/θ.",
          plainTranslation:
            "Si α = 0, la varianza iguala a la media (Poisson); cuando α > 0, el término cuadrático α·μ² absorbe la variabilidad extra de las zonas altamente convectivas.",
          variables: [
            { symbol: "\\mu_i", meaning: "Conteo esperado ajustado por el offset de área A_i." },
            { symbol: "\\alpha", meaning: "Parámetro de sobredispersión estimado por máxima verosimilitud." },
            { symbol: "\\theta = 1/\\alpha", meaning: "Parámetro de forma clásico (menor θ indica colas más pesadas)." },
          ],
        },
      ],
    },
    discussion: [
      "La caída masiva de AIC y el ensanchamiento realista de los errores estándar confirman que ignorar la sobredispersión en datos convectivos induce inferencias excesivamente optimistas.",
    ],
    conclusion: [
      "La Binomial Negativa resuelve la sobredispersión en conteos generales, dejando abierta únicamente la presencia de exceso de ceros estructurales en fenómenos raros (Cap. 10).",
    ],
  },
  cap10: {
    id: "cap10",
    shortLabel: "Cap. 10 · Ceros Inflados (ZIP / ZINB)",
    eyebrow: "Capítulo 10 · Tema 1.2 · Mezcla en Dos Partes (#/11/23–24)",
    title:
      "Modelos de ceros inflados (ZIP y ZINB): ceros estructurales frente a ceros aleatorios",
    lead: "Modelado en dos componentes (Logit estructural + conteo condicional con offset de área) para regímenes con alta proporción de celdas sin eventos (tormentas extremas P90 y conteo total), comparando cara a cara Poisson, Binomial Negativa, ZIP y ZINB.",
    mentorRef:
      "04_GLMPhyton (§Modelos de Ceros Inflados ZIP / ZINB) · Diapositivas #/11/23–24",
    methodology: {
      summary:
        "Cuando existen zonas casi siempre inactivas (por ejemplo sectores marítimos o bordes estables sin tormentas extremas P90), aparecen muchos más ceros de los que un solo proceso Poisson o NB predice. Los modelos Zero-Inflated separan la mezcla en dos reglas simultáneas.",
      intuitiveQuestion:
        "¿Qué celdas tienen cero eventos porque pertenecen a un régimen estructuralmente estéril («siempre cero») y cuáles simplemente no registraron eventos por azar durante el catálogo?",
      plainExplanation:
        "El curso distingue tres orígenes de ceros: (1) ceros estructurales (lugares físicamente desfavorables donde casi nunca ocurre el fenómeno), (2) ceros aleatorios (zonas propensas donde por azar no ocurrió en la ventana observada) y (3) ceros por omisión o subregistro. Un modelo ZIP o ZINB combina una moneda logística (probabilidad π de ser «siempre cero») con una regla de conteo Poisson o Binomial Negativa para las celdas activas.",
      stepByStep: [
        "Cuantificar cuántos ceros reales hay en el régimen activo (especialmente en tormentas extremas P90, donde superan el 40 % de W) y compararlos contra los ceros esperados por Poisson.",
        "Ajustar los modelos en dos partes ZIP (Logit + Poisson) y ZINB (Logit + Binomial Negativa) incorporando gradiente espacial, costa y condición marítima en la inflación de ceros.",
        "Realizar el torneo de cuatro modelos (Poisson, Binomial Negativa, ZIP y ZINB) evaluando AIC, BIC, error absoluto en ceros predichos y prueba estadística de Vuong.",
        "Cartografiar la probabilidad de cero estructural π̂_i junto con la predicción esperada ZINB y los residuos espaciales.",
      ],
      readingGuide: [
        {
          signal: "π̂_i (Cero estructural)",
          meaning:
            "Probabilidad logística de pertenecer al grupo siempre-inactivo; un Odds Ratio > 1 en este submodelo aumenta la chance de cero estructural.",
        },
        {
          signal: "P(Y=0) total vs. observado",
          meaning:
            "Un modelo bien calibrado iguala la suma de probabilidades P(Y_i=0) con el número real de celdas vacías en W.",
        },
        {
          signal: "Vuong z > +1,96",
          meaning:
            "Indica preferencia estadística significativa del modelo cero-inflado sobre su contraparte sin inflación.",
        },
      ],
      bullets: [
        "Distinción conceptual de los tres tipos de ceros (estructurales, aleatorios y por omisión/borde).",
        "Torneo completo de 4 modelos con barras comparativas de frecuencia (0, 1, 2, 3, 4, 5, 6+).",
        "Dos tablas interpretativas independientes: Submodelo de inflación Logit (OR) y Submodelo de conteo condicional (IRR).",
      ],
      equations: [
        {
          id: "cap10_zi_eq",
          label: "Mezcla Zero-Inflated (ZIP / ZINB) de dos procesos acoplados",
          latex: String.raw`P(Y_i = 0) = \pi_i + (1 - \pi_i)P_{\mathrm{conteo}}(0 \mid \mu_i), \qquad \mathbb{E}[Y_i] = (1 - \pi_i)\mu_i`,
          description:
            "Combina un proceso binario logit para ceros estructurales (π_i) con una ley de conteo condicional para las celdas susceptibles.",
          plainTranslation:
            "Un cero observado puede venir del grupo siempre-cero (peso π_i) o del grupo susceptible que por azar sacó 0 (peso 1 − π_i); el promedio total esperado encoge μ_i multiplicándolo por la fracción susceptible (1 − π_i).",
          variables: [
            { symbol: "\\pi_i = \\mathrm{logit}^{-1}(\\gamma_0 + \\mathbf{W}_i\\boldsymbol{\\gamma})", meaning: "Probabilidad logística de pertenecer al régimen siempre cero." },
            { symbol: "P_{\\mathrm{conteo}}(0 \\mid \\mu_i)", meaning: "Probabilidad de cero aleatorio (e^{-\\mu_i} en ZIP o (1+\\alpha\\mu_i)^{-1/\\alpha} en ZINB)." },
            { symbol: "\\mu_i", meaning: "Media del proceso de conteo condicional con offset de área." },
          ],
        },
      ],
    },
    discussion: [
      "Separar los ceros estructurales mediante π̂_i permite reproducir con precisión la columna k = 0 sin distorsionar las tasas esperadas en los corredores convectivos más intensos.",
    ],
    conclusion: [
      "El modelo ZINB integra en una sola formulación los hallazgos de todo el bloque GLM: enlace no negativo, exposición por área, sobredispersión espacial y exceso de ceros estructurales.",
    ],
  },
  cap11: {
    id: "cap11",
    shortLabel: "Cap. 11 · Coropletas y geovisualización",
    eyebrow: "Capítulo 11 · Tema 2 · Datos Areales · Geovisualización (#/12–#/13)",
    title:
      "Geovisualización de datos areales sobre máscaras poligonales (geometry): cortes y comparación de esquemas",
    lead: "Superposición poligonal exacta de las máscaras reales (columna geometry de mcs_qc.parquet) sobre 24 departamentos GADM y malla 20 × 20 km (n = 775): comparación lado a lado de nueve algoritmos mapclassify, GADF/ADCM, contraste extensivo vs. intensivo e histograma continuo con densidad KDE y rug plot.",
    mentorRef: "06_Coropleta (§Visualización de datos discretos) · Diapositivas #/12–#/13",
    methodology: {
      summary:
        "En Tema 2 trabajamos exclusivamente con unidades areales disjuntas (24 departamentos y 775 celdas de 20 × 20 km) cuantificadas mediante intersección exacta con las máscaras poligonales reales (columna geometry, mediana ≈ 4.234–32.511 km²). Además, el método matemático que divide la paleta cambia radicalmente la historia que cuenta el mapa.",
      intuitiveQuestion:
        "¿Por qué debemos superponer el área real de las máscaras poligonales y normalizar por superficie territorial (variable intensiva vs. extensiva), y qué esquema de cortes representa con mayor fidelidad la distribución real?",
      plainExplanation:
        "Un sistema convectivo puede cubrir decenas de celdas y varios departamentos a la vez. Al calcular la intersección real Área(G_m ∩ U_i) / Área(U_i) obtenemos una variable intensiva comparable entre polígonos grandes (como Antioquia) y pequeños (como Quindío o Zulia). Luego comparamos nueve clasificadores (GADF y ADCM) y su histograma continuo KDE + marcas rug para elegir intervalos homogéneos sin distorsionar colas asimétricas.",
      stepByStep: [
        "Superponer todas las máscaras poligonales reales (geometry) sobre 24 departamentos GADM y 775 celdas equiareales de 20 × 20 km (incluyendo la fase madura normalizada 1/3 ≤ p < 2/3 en P6.1).",
        "Comparar lado a lado variable intensiva (cobertura areal equivalente) frente a variable extensiva (área acumulada cubierta en km²) o contrastar dos clasificadores distintos sobre el mismo soporte.",
        "Evaluar los nueve esquemas de cortes (Intervalos iguales, Cuantiles, Media–DE, Natural Breaks, Fisher–Jenks, Jenks–Caspall, Box-Plot, Head–Tail y Máximas rupturas) mediante su histograma KDE + rug plot y ranking ADCM/GADF.",
        "Inspeccionar el resumen departamental de cobertura poligonal y activar, como capa opcional, 12 contornos poligonales reales (geometry) sobre el mapa satelital.",
      ],
      readingGuide: [
        { signal: "GADF cercano a 1,0 (100 %) / menor ADCM", meaning: "Máxima homogeneidad interna: las celdas u unidades de un mismo color comparten valores muy cercanos a la mediana de su clase." },
        { signal: "Cobertura equiv. C_i vs. Área acum.", meaning: "C_i es intensiva (divide por el área del polígono U_i), evitando el sesgo óptico de unidades extensas." },
        { signal: "Histograma con KDE y marcas rug", meaning: "Muestra dónde caen los cortes discretos sobre la densidad continua observada en el dominio." },
      ],
      bullets: [
        "Superposición poligonal exacta (geometry) sobre soporte departamental (n = 24) y reticular (n = 775) + capa opcional de 12 máscaras reales.",
        "Nueve clasificadores mapclassify con histograma KDE + rug plot y ranking ADCM/GADF.",
        "Comparación visual dual entre variable intensiva/extensiva o entre dos clasificadores en mapa sincronizado EPSG:9377.",
      ],
      equations: [{ id: "cap11_gadf", ...TOPIC_FORMULAS.cap11_gadf }],
    },
    discussion: [
      "La intersección poligonal (geometry) normalizada por superficie revela el continuo espacial real sobre el corredor Chocó–Pacífico–Caribe sin sesgos de tamaño departamental (Moran I > 0,93).",
    ],
    conclusion: [
      "Normalizar por el área de las unidades territoriales y seleccionar un clasificador de bajo ADCM fijan la base rigurosa para todo Tema 2.",
    ],
  },
  cap20_gauss: {
    id: "cap20_gauss",
    shortLabel: "2.0.1 · Lineal Gaussiano (Areal)",
    eyebrow: "Bloque 2.0.1 · Tema 2 · GLM Lineal Gaussiano sobre Máscaras Poligonales (geometry)",
    title:
      "Regresión lineal Gaussiana areal (OLS · geometry): cobertura de máscaras y residuos",
    lead: "Aplicación inicial del modelo lineal Gaussiano (enlace identidad) sobre la superposición areal de máscaras poligonales (geometry) en 775 celdas de 20 × 20 km dentro de W: contraste entre cobertura equivalente bruta C_i, escala logarítmica ln(C_i + 1) e intensidad media ponderada por área.",
    mentorRef: "04_GLMPhyton (Gaussiano OLS) adaptado al soporte areal geometry de Tema 2",
    methodology: {
      summary:
        "Tras geovisualizar los mapas coropléticos de cobertura en el Capítulo 11, el bloque 2.0 evalúa qué parte de esa variación territorial explican modelos lineales generalizados clásicos antes de incorporar la matriz de vecindad W (Capítulo 12). En 2.0.1 probamos la regresión lineal Gaussiana (OLS) sobre respuestas continuas derivadas exclusivamente de las máscaras poligonales.",
      intuitiveQuestion:
        "¿Hasta dónde alcanza una recta lineal aditiva para explicar cuánta cobertura poligonal convectiva acumula cada celda del territorio?",
      plainExplanation:
        "En OLS suponemos que la cobertura areal equivalente C_i (o su logaritmo ln(C_i + 1)) responde como suma directa del tamaño efectivo de celda, las coordenadas geográficas (x, y) con curvatura cuadrática, la distancia a la costa y el dominio marítimo. Al transformar con ln(C_i + 1) suavizamos las colas asimétricas, pero los residuos mapeados suelen conservar franjas regionales continuas que anuncian dependencia espacial vecinal.",
      stepByStep: [
        "Agregar las intersecciones reales de máscaras poligonales (geometry) sobre las 775 celdas equiareales en EPSG:9377 para obtener C_i, ln(C_i + 1) e intensidad media max_pp ponderada por área.",
        "Ajustar cuatro especificaciones anidadas OLS desde el modelo nulo hasta el modelo geográfico cuadrático completo con covariables estandarizadas.",
        "Verificar colinealidad mediante VIF, normalidad residual (Shapiro–Wilk y diagrama Q–Q) y homocedasticidad frente a cada predictor.",
        "Cartografiar las predicciones y los residuos (Observado − Predicho) para detectar subestimaciones regionales persistentes antes de construir pesos W.",
      ],
      readingGuide: [
        { signal: "VIF < 5", meaning: "Baja colinealidad entre predictores geográficos tras centrar y escalar las variables." },
        { signal: "Q–Q con colas desviadas o p_Shapiro < 0,05", meaning: "Los errores no son estrictamente normales y motivan enlaces no lineales (Logit y modelos de conteo)." },
        { signal: "Residuos positivos agrupados en el mapa", meaning: "El modelo no espacial subestima corredores convectivos vecinos, anticipando la prueba I de Moran (Cap. 12)." },
      ],
      bullets: [
        "Soporte areal 100 % poligonal sobre 775 celdas recortadas a W (EPSG:9377).",
        "Comparación progresiva de R², R² ajustado, AIC, RMSE y VIF por especificación.",
        "Mapas sincronizados de cobertura predicha y residuos espaciales OLS.",
      ],
      equations: [{ id: "cap20_ols_eq", ...TOPIC_FORMULAS.cap20_ols }],
    },
    discussion: [
      "La transformación ln(C_i + 1) estabiliza la varianza de la cobertura poligonal equivalente frente a C_i en escala bruta, aunque mantiene estructura territorial en los residuos.",
    ],
    conclusion: [
      "OLS areal establece la línea base aditiva sobre máscaras geometry y prepara el contraste frente a modelos binarios, de conteo y espaciales con pesos W.",
    ],
  },
  cap20_logit: {
    id: "cap20_logit",
    shortLabel: "2.0.2 · Logística (Areal)",
    eyebrow: "Bloque 2.0.2 · Tema 2 · GLM Logístico Binomial sobre Máscaras Poligonales (geometry)",
    title:
      "Regresión logística binomial areal (geometry): probabilidad, Odds Ratios y ROC–AUC",
    lead: "Modelado binario mediante enlace Logit sobre el soporte areal de máscaras poligonales (geometry): alta cobertura areal (C_i ≥ mediana), alta exposición extrema P90 en el cuartil superior (Q75) y clasificación individual de 4.000 máscaras poligonales reales (max_pp ≥ 10 mm/h) con área del polígono y distancia poligonal a la costa.",
    mentorRef: "04_GLMPhyton (Regresión Logística Binomial) adaptado al soporte poligonal geometry de Tema 2",
    methodology: {
      summary:
        "Dado que la superposición de máscaras poligonales cubre las 775 celdas sin dejar celdas vacías absolutas, las clasificaciones binarias relevantes en datos areales comparan celdas por encima de umbrales operacionales (mediana de cobertura C_i y cuartil superior Q75 de cobertura extrema P90), además de evaluar cada polígono convectivo individualmente.",
      intuitiveQuestion:
        "¿Cómo traducimos los predictores geográficos y geométricos de las máscaras poligonales en una probabilidad bien calibrada entre 0 % y 100 %?",
      plainExplanation:
        "La función Logit proyecta cualquier combinación lineal η en la razón logarítmica de probabilidades ln(p / (1 − p)). Al invertirla mediante la curva sigmoide obtenemos probabilidades acotadas entre 0 y 1, y al exponenciar cada coeficiente β obtenemos el Odds Ratio (OR): cuánto se multiplican los momios por cada desviación estándar adicional de la covariable. Luego evaluamos calibración, sensibilidad/especificidad (índice J de Youden) y validación cruzada estratificada 5-fold.",
      stepByStep: [
        "Definir los dos objetivos binarios de celda sobre cobertura poligonal (C_i ≥ mediana y C_i^(P90) ≥ Q75) y el objetivo por máscara poligonal individual (max_pp ≥ 10 mm/h).",
        "Estimar modelos Logit anidados por máxima verosimilitud (MLE) y reportar Pseudo-R² de McFadden, Cox–Snell y Nagelkerke.",
        "Explorar de forma interactiva el umbral de clasificación τ en la curva ROC, matriz de confusión y mapa de aciertos/omisiones (TP/TN/FP/FN).",
        "Validar la generalización fuera de muestra mediante validación cruzada estratificada 5-fold y calibración por deciles de η.",
      ],
      readingGuide: [
        { signal: "OR > 1 (IC 95 % sobre 1)", meaning: "El predictor incrementa las probabilidades relativas de alta cobertura o severidad poligonal." },
        { signal: "AUC-ROC cercano a 1,0 y CV estable", meaning: "Fuerte separación discriminante que se conserva en los cinco pliegues." },
        { signal: "Óptimo de Youden τ*", meaning: "Umbral que maximiza simultáneamente sensibilidad y especificidad (TPR − FPR)." },
      ],
      bullets: [
        "Tres objetivos binarios 100 % basados en máscaras geometry (mediana areal, cuartil Q75 P90 y escala poligonal).",
        "Sensibilidad interactiva al umbral τ sobre mapa, curva ROC y matriz de confusión.",
        "Validación cruzada estratificada 5-fold, calibración por deciles y bosque de Odds Ratios.",
      ],
      equations: [
        { id: "cap20_logit_eq", ...TOPIC_FORMULAS.cap20_logit_odds },
        { id: "cap20_pseudor2_eq", ...TOPIC_FORMULAS.cap20_roc_pseudor2 },
      ],
    },
    discussion: [
      "La definición por umbrales areales (mediana de cobertura y cuartil superior Q75 extremo) evita prevalencias triviales del 100 % provocadas por el gran tamaño de los polígonos convectivos y entrega probabilidades estables en los siete conjuntos P1–P6.2.",
    ],
    conclusion: [
      "La regresión logística areal delimita con alta discriminación (AUC consistente) qué celdas y morfologías poligonales concentran las coberturas y lluvias más severas.",
    ],
  },
  cap20_pois: {
    id: "cap20_pois",
    shortLabel: "2.0.3 · Poisson (Areal)",
    eyebrow: "Bloque 2.0.3 · Tema 2 · GLM de Poisson Areal sobre Máscaras Poligonales (geometry)",
    title:
      "Regresión de Poisson areal (geometry): tasas ajustadas por área y sobredispersión",
    lead: "Modelado de conteos areales derivados de máscaras poligonales (intersecciones enteras mask_hits y excedencia discreta extrema P90 sobre mediana) mediante enlace logarítmico con término offset ln(A_i), contraste explícito frente al enlace identidad, Razones de Tasas de Incidencia (IRR) y pruebas de sobredispersión.",
    mentorRef: "04_GLMPhyton (Regresión de Poisson) adaptado al soporte poligonal geometry de Tema 2",
    methodology: {
      summary:
        "Para contar cuántas máscaras poligonales intersectan cada celda (mask_hits) o cuántas unidades de excedencia extrema P90 acumula sobre el nivel mediano, necesitamos un modelo que respete valores enteros no negativos y corrija las diferencias de área A_i en las celdas fronterizas mediante el offset log(A_i).",
      intuitiveQuestion:
        "¿Por qué falla el enlace identidad sobre intersecciones poligonales y cómo detectamos cuándo Poisson subestima la varianza real?",
      plainExplanation:
        "Fijar el offset ln(A_i) con coeficiente igual a 1 equivale a modelar la tasa de intersecciones o excedencias por km² manteniendo la verosimilitud de conteo discreto. Comparar la varianza observada por estratos frente a la recta teórica de Poisson (Var = μ) y calcular φ̂ = χ² / gl revela si existe sobredispersión masiva entre celdas activas y pasivas.",
      stepByStep: [
        "Modelar el conteo entero de intersecciones poligonales (mask_hits) y la excedencia discreta P90 (excedencia_p90) con offset log(A_i).",
        "Contrastar el enlace identidad sin offset frente al enlace logarítmico sin y con offset a lo largo del gradiente Oeste–Este.",
        "Exponer los predictores geográficos como Razones de Tasas de Incidencia IRR = exp(β) con intervalos al 95 %.",
        "Aplicar los diagnósticos de dispersión de Pearson φ̂ y prueba de Cameron–Trivedi sobre los estratos media–varianza.",
      ],
      readingGuide: [
        { signal: "Offset ln(A_i) incluido", meaning: "Corrige el menor tamaño de las celdas recortadas en el borde de W sin distorsionar la tasa territorial." },
        { signal: "φ̂ = χ² / gl ≫ 1,0", meaning: "Sobredispersión severa: la varianza empírica de máscaras supera con creces la media esperada." },
        { signal: "Desajuste en ceros de excedencia", meaning: "Poisson suele subestimar la barra k = 0 cuando la mitad del dominio queda por debajo de la mediana P90." },
      ],
      bullets: [
        "Dos regímenes areales complementarios: mask_hits totales y excedencia P90 discreta.",
        "Comparación visual de enlace identidad vs. logarítmico y diagnóstico Media–Varianza.",
        "Tabla de especificaciones con predicciones negativas y bosque de tasas IRR.",
      ],
      equations: [
        { id: "cap20_poisson_eq", ...TOPIC_FORMULAS.cap20_poisson_link },
        { id: "cap20_overdisp_eq", ...TOPIC_FORMULAS.cap20_overdispersion },
      ],
    },
    discussion: [
      "El solapamiento amplio de las máscaras convectivas (mediana ≈ 25 celdas por polígono) induce razones varianza/media elevadas (φ̂ > 1), haciendo insuficiente la hipótesis equidispersa de Poisson.",
    ],
    conclusion: [
      "Poisson con offset ln(A_i) captura adecuadamente las tasas medias por km², pero exige pasar a Binomial Negativa NB2 (2.0.4) para inferencia válida bajo sobredispersión.",
    ],
  },
  cap20_nb: {
    id: "cap20_nb",
    shortLabel: "2.0.4 · Binomial Negativa (Areal)",
    eyebrow: "Bloque 2.0.4 · Tema 2 · GLM Binomial Negativo NB2 sobre Máscaras Poligonales (geometry)",
    title:
      "Regresión Binomial Negativa areal (NB2 · geometry): sobredispersión e inferencia robusta",
    lead: "Extensión Binomial Negativa cuadrática NB2 sobre las intersecciones totales mask_hits y la excedencia extrema P90 de máscaras poligonales (geometry): estimación MLE de α (θ = 1/α), prueba de razón de verosimilitudes LR frente a Poisson y corrección de errores estándar e intervalos de tasas IRR.",
    mentorRef: "04_GLMPhyton (Binomial Negativa NB2) adaptado al soporte poligonal geometry de Tema 2",
    methodology: {
      summary:
        "Cuando cada celda experimenta variabilidad no observada —tanto por la arquitectura sinóptica regional como por el solapamiento múltiple de máscaras extensas— la varianza crece cuadráticamente con la media (Var = μ + αμ²). El modelo NB2 estima esa curvatura directamente por máxima verosimilitud.",
      intuitiveQuestion:
        "¿Qué cambia en nuestras conclusiones territoriales cuando pasamos de Poisson a Binomial Negativa NB2 sobre máscaras poligonales?",
      plainExplanation:
        "Mientras Poisson confía demasiado en su media y estrecha artificialmente los intervalos de confianza (inflando falsos positivos), NB2 incorpora el parámetro de sobredispersión α (o θ = 1/α). Esto ajusta la parábola media–varianza real, reduce drásticamente el AIC (prueba LR con p < 0,0001) y reescala el error estándar de cada predictor geográfico al nivel realista observado en el mapa.",
      stepByStep: [
        "Estimar el modelo NB2 con enlace log y offset ln(A_i) para mask_hits y excedencia_p90 en cada conjunto P1–P6.2.",
        "Comparar frente a Poisson la caída de AIC (ΔAIC), devianza y razón media de inflación de errores estándar SE_NB / SE_Poisson.",
        "Superponer la curva cuadrática teórica Var = μ + αμ² sobre los deciles empíricos de media–varianza.",
        "Evaluar el ajuste en la masa k = 0 y en las colas altas de conteos de máscaras.",
      ],
      readingGuide: [
        { signal: "α > 0 y p_LR < 0,0001", meaning: "Confirma heterogeneidad latente estadísticamente significativa que Poisson ignoraba." },
        { signal: "SE_NB / SE_Pois > 1,0×", meaning: "Cuantifica cuánto subestimaba Poisson la incertidumbre real de las pendientes geográficas." },
        { signal: "Ajuste en k = 0", meaning: "NB2 ensancha la masa en cero respecto a Poisson; si aun así persiste exceso en k = 0, pasa a ZIP/ZINB (2.0.5)." },
      ],
      bullets: [
        "Comparación directa Poisson vs. NB2 en AIC, BIC, LR, RMSE y ceros predichos.",
        "Gráfico cuadrático Media–Varianza y distribución empírica frente a PMF Poisson y NB2.",
        "Corrección realista de errores estándar e IRR con intervalos conservadores.",
      ],
      equations: [{ id: "cap20_nb_eq", ...TOPIC_FORMULAS.cap20_negbin }],
    },
    discussion: [
      "En intersecciones mask_hits de máscaras poligonales, NB2 reduce sustancialmente el AIC frente a Poisson y evita declarar significativos gradientes territoriales espurios.",
    ],
    conclusion: [
      "NB2 resuelve la sobredispersión de conteos poligonales continuos, dejando al descubierto si el exceso específico de ceros en excedencias requiere modelos de dos procesos (2.0.5).",
    ],
  },
  cap20_zi: {
    id: "cap20_zi",
    shortLabel: "2.0.5 · Ceros Inflados (Areal)",
    eyebrow: "Bloque 2.0.5 · Tema 2 · Modelos Zero-Inflated ZIP y ZINB sobre Máscaras Poligonales (geometry)",
    title:
      "Ceros inflados areales ZIP y ZINB (geometry): mezcla logística y de conteo sobre excedencias",
    lead: "Debido a que la superposición bruta de máscaras poligonales cubre todas las 775 celdas sin ceros vacíos, el análisis Zero-Inflated evalúa excedencias discretas respecto a umbrales basales (excedencia P90 sobre mediana con ~50–51 % ceros y excedencia de cobertura sobre Q25 con ~25 % ceros) en un torneo exacto entre Poisson, NB2, ZIP y ZINB.",
    mentorRef: "04_GLMPhyton (ZIP y ZINB) adaptado al soporte poligonal geometry de Tema 2",
    methodology: {
      summary:
        "Ningún modelo cero-inflado puede identificarse cuando un vector tiene 0 % de ceros. Dado que todas las 775 celdas registran intersecciones positivas de máscaras poligonales (mediana de ~25 celdas por polígono), en 2.0.5 modelamos la excedencia discreta sobre el nivel basal mediano de cobertura extrema P90 (~50–51 % ceros) y sobre el cuartil Q25 de cobertura global (~25 % ceros), comparando los cuatro modelos sobre exactamente la misma variable respuesta.",
      intuitiveQuestion:
        "¿Por qué evaluamos excedencias sobre umbrales basales en ZIP/ZINB y cómo separa la mezcla las celdas sin superávit convectivo?",
      plainExplanation:
        "Cada celda cae en uno de dos regímenes: (1) zonas que nunca superan el umbral basal (cero estructural con probabilidad logística π_i), y (2) zonas activas por encima del umbral donde el excedente discreto fluctúa según Poisson (ZIP) o Binomial Negativa (ZINB). La tabla de coeficientes separa ambos mecanismos —OR de permanecer en cero vs. IRR del superávit— y la prueba de Vuong compara verosimilitudes observadas contra modelos de una sola parte.",
      stepByStep: [
        "Construir las excedencias discretas enteras desde las máscaras geometry (excedencia P90 sobre mediana y excedencia de cobertura sobre Q25).",
        "Ajustar Poisson, NB2, ZIP y ZINB exactamente sobre el mismo vector respuesta y el mismo offset ln(A_i) para validez estricta de AIC y Vuong.",
        "Cartografiar la probabilidad de cero estructural π̂_i y la excedencia esperada Ŷ_ZIP / Ŷ_ZINB sobre W.",
        "Evaluar la reconstrucción barra a barra de frecuencias k = 0..6+ y concluir el bloque 2.0 dando paso al diagnóstico espacial de dependencia (Cap. 12: Pesos W y GISA).",
      ],
      readingGuide: [
        { signal: "Error de ceros cercano a 0", meaning: "ZIP y ZINB reproducen fielmente el porcentaje exacto de celdas sin excedencia convectiva." },
        { signal: "Prueba de Vuong z > +1,96", meaning: "Evidencia estadística de dos regímenes distintos frente al modelo simple correspondiente (Poisson o NB2)." },
        { signal: "Transición al Capítulo 12", meaning: "Los mapas residuales de 2.0.1–2.0.5 muestran continuidad espacial; en Cap. 12–18 la modelamos explícitamente con W." },
      ],
      bullets: [
        "Torneo válido sobre idéntica respuesta (Poisson vs. NB2 vs. ZIP vs. ZINB) y prueba de Vuong.",
        "Descomposición explícita entre probabilidad estructural π̂_i (Logit) e intensidad condicional (IRR).",
        "Puente directo hacia las matrices de pesos W, GISA e I de Moran en el Capítulo 12.",
      ],
      equations: [{ id: "cap20_zi_eq", ...TOPIC_FORMULAS.cap20_zi_mixture }],
    },
    discussion: [
      "Definir excedencias discretas sobre umbrales basales preserva la trazabilidad física con las máscaras geometry y habilita la comparación no sesgada entre modelos de una parte (Poisson/NB2) y mezclas de dos partes (ZIP/ZINB).",
    ],
    conclusion: [
      "Concluido el bloque 2.0 sobre máscaras poligonales sin dependencia espacial explícita, el siguiente paso natural en Tema 2 es formalizar los pesos espaciales W y medir GISA/Moran (Capítulo 12).",
    ],
  },
  cap12: {
    id: "cap12",
    shortLabel: "Cap. 12 · Pesos W y GISA",
    eyebrow: "Capítulo 12 · Tema 2 · Pesos Espaciales y GISA (#/14/00–25)",
    title:
      "Matriz de pesos espaciales W, rezago espacial y autocorrelación global (GISA)",
    lead: "Formalización del vecindario mediante matrices W (Queen, Rook, KNN-4, KNN-8, banda de distancia y kernel adaptativo), inspección interactiva de unidad focal y sus vecinos, matriz estandarizada por filas, cálculo de rezago Wy, estadísticos globales (Join Counts binario, I de Moran con permutaciones y campana normal) y correlograma por anillos de 50 km.",
    mentorRef: "07_MatrizCorrelacion (§Pesos W y Autocorrelación Global) · Diapositivas #/14/00–25",
    methodology: {
      summary:
        "Para probar matemáticamente la Primera Ley de Tobler en datos de área debemos definir primero qué polígonos son 'vecinos' mediante una matriz de pesos W y medir luego si la variable se parece más entre vecinos que entre unidades alejadas.",
      intuitiveQuestion:
        "¿Cómo codificamos numéricamente quién es vecino de quién en el territorio y hasta qué distancia en kilómetros perdura la similitud convectiva?",
      plainExplanation:
        "Una matriz de pesos W es una tabla donde cada fila representa una unidad areal y cada columna a sus posibles vecinas. En contigüidad Rook solo cuentan bordes compartidos; en Queen cuentan también los vértices; y en KNN se conectan siempre las k unidades vecinas más próximas. Al estandarizar cada fila (suma = 1), multiplicar W por nuestro vector y produce automáticamente el promedio espacial de los vecinos (Wy). Sobre esa vecindad evaluamos si las celdas altas colindan con otras altas mediante Join Counts sobre la mediana, la I de Moran (vía permutaciones Monte Carlo y aproximación normal) y el diagrama de dispersión z vs. Wz.",
      stepByStep: [
        "Comparar seis definiciones de vecindad W (Queen, Rook, KNN-4, KNN-8, banda de distancia y kernel triangular) resaltando una unidad focal y sus vecinas reales sobre el mapa.",
        "Inspeccionar el mapa binario sobre la mediana (Join Counts: negro ≥ mediana vs. blanco < mediana) y contrastar el rezago espacial Wy junto a la matriz estandarizada 24 × 24.",
        "Evaluar significancia estadística global con 999 permutaciones Monte Carlo, campana normal analítica N(0,1), diagrama de Moran (z vs. Wz) y Join Counts BB/BW.",
        "Trazar el correlograma de Moran en anillos de 50 km (25 a 475 km) para identificar el alcance métrico de la dependencia espacial.",
      ],
      readingGuide: [
        { signal: "Moran I > 0 (y p_sim ≤ 0,05)", meaning: "Autocorrelación positiva: unidades activas colindan sistemáticamente con unidades activas." },
        { signal: "Join Counts BB > E[BB]", meaning: "Exceso significativo de parejas vecinas con cobertura simultánea por encima de la mediana." },
        { signal: "Correlograma en anillos 50 km", meaning: "Las barras o marcadores significativos revelan hasta qué rango de separación perdura la similitud regional." },
      ],
      bullets: [
        "Grafo espacial y selector interactivo de unidad focal + mapa binario Join Counts sobre Base Satelital EPSG:9377.",
        "Contraste dual plot_moran (permutaciones, campana normal y diagrama z vs. Wz) junto a cardinalidad y matriz 24 × 24.",
        "Correlograma métrico en anillos de 50 km hasta 500 km.",
      ],
      equations: [{ id: "cap12_weights_moran", ...TOPIC_FORMULAS.cap12_weights_moran }],
    },
    discussion: [
      "La estandarización por filas estabiliza polígonos con distinto número de fronteras (especialmente en departamentos GADM y celdas costeras), garantizando |Wz| ≤ máx|z| y arrojando Moran I fuertemente positivo en todos los esquemas W.",
    ],
    conclusion: [
      "La autocorrelación espacial global es robusta entre definiciones de W y se extiende de forma continua varios cientos de kilómetros.",
    ],
  },
  cap13: {
    id: "cap13",
    shortLabel: "Cap. 13 · LISA y clústeres locales",
    eyebrow: "Capítulo 13 · Tema 2 · Autocorrelación Local LISA (#/14/26–33)",
    title:
      "Autocorrelación espacial local (LISA), diagrama de Moran y sensibilidad por distancia",
    lead: "Descomposición local del índice de Moran (I_i) en panel canónico 2 × 2 (valor I_i, cuadrantes brutos HH/LL/HL/LH, mapa de significancia y clústeres significativos), diagrama interactivo de Moran, corrección por multiplicidad (FDR Benjamini–Hochberg y Bonferroni), sensibilidad a bandas de distancia (25–150 km) y resumen por departamento.",
    mentorRef: "07_MatrizCorrelacion & 08_ClusterEspacial (§LISA Local) · Diapositivas #/14/26–33",
    methodology: {
      summary:
        "Un estadístico global resume todo el dominio en un solo número, pero oculta dónde ocurren exactamente las agrupaciones y si existen enclaves tranquilos en zonas tormentosas o focos aislados en zonas estables.",
      intuitiveQuestion:
        "¿Dónde se localizan con certeza estadística los núcleos cálidos (HH), los corredores fríos (LL) y las anomalías locales (HL/LH) tras controlar múltiples pruebas y cambiar el radio vecinal?",
      plainExplanation:
        "Al graficar cada celda estandarizada (z_i) frente al promedio de sus vecinas (Wz_i) emergen cuatro cuadrantes: arriba-derecha agrupa núcleos cálidos HH; abajo-izquierda corredores fríos LL; y las diagonales opuestas revelan anomalías locales HL y LH. El panel completo 2 × 2 permite ver al mismo tiempo la magnitud bruta de I_i, los cuatro cuadrantes geométricos, qué celdas superan la significancia estadística (tras ajuste FDR o Bonferroni para evitar falsos positivos entre 775 pruebas simultáneas) y el mapa depurado final.",
      stepByStep: [
        "Inspeccionar los cuatro paneles del diagnóstico LISA: valor local I_i, cuadrantes crudos (HH/LL/HL/LH), significancia binaria y mapa final filtrado por p bruto, FDR o Bonferroni.",
        "Sincronizar el diagrama de dispersión de Moran (z vs. Wz) con los clústeres locales para filtrar cuadrantes individualmente.",
        "Evaluar cómo cambian los núcleos HH/LL FDR y el Moran global al variar la banda de distancia W entre 25, 50, 100 y 150 km.",
        "Auditar la concentración territorial consolidada por cada departamento GADM.",
      ],
      readingGuide: [
        { signal: "HH (Rojo) vs. LL (Azul)", meaning: "Regímenes territoriales continuos de alta o baja actividad convectiva." },
        { signal: "HL (Naranja) / LH (Celeste)", meaning: "Atípicos espaciales locales frente a su vecindario contiguo." },
        { signal: "Filtro FDR vs. Crudo y distancia", meaning: "FDR filtra hallazgos espurios por multiplicidad; ampliar la banda de distancia suaviza o fusiona los núcleos locales." },
      ],
      bullets: [
        "Panel canónico LISA 2 × 2 sincronizado con diagrama de dispersión de Moran (z vs. Wz).",
        "Sensibilidad completa a multiplicidad (p bruto, FDR Benjamini–Hochberg, Bonferroni) y a bandas de distancia (25–150 km).",
        "Desglose cuantitativo departamental de núcleos HH/LL y atípicos.",
      ],
      equations: [{ id: "cap13_lisa_gi", ...TOPIC_FORMULAS.cap13_lisa_gi }],
    },
    discussion: [
      "Los núcleos cálidos HH persisten tras el control estricto FDR sobre los corredores Chocó–Pacífico y Bajo Magdalena–Córdoba a todas las escalas evaluadas (25–150 km), mientras los Andes Orientales forman bloques fríos LL.",
    ],
    conclusion: [
      "LISA con control FDR identifica con precisión cartográfica dónde falla la hipótesis de homogeneidad global, motivando las regresiones espaciales.",
    ],
  },
  cap14: {
    id: "cap14",
    shortLabel: "Cap. 14 · Regresión espacial y LM",
    eyebrow: "Capítulo 14 · Tema 2 · Regresión Espacial Base (#/15/00–10)",
    title:
      "Regresión espacial base (OLS) y diagnóstico de Multiplicadores de Lagrange (Anselin)",
    lead: "Ajuste Mínimos Cuadrados Ordinarios con matriz de pesos W sobre la malla areal: verificación de supuestos clásicos (Jarque–Bera, Breusch–Pagan, Koenker–Bassett, VIF), prueba I de Moran en residuos y batería completa de Multiplicadores de Lagrange siguiendo el árbol de decisión de Anselin.",
    mentorRef: "09_SpatialRegression (§OLS y diagnósticos espaciales) · Diapositivas #/15/00–10",
    methodology: {
      summary:
        "En datos geográficos rara vez basta ajustar OLS y mirar su R²: si los errores siguen correlacionados en el mapa, las estimaciones de significancia quedan sesgadas y necesitamos decidir con rigor si el problema exige un modelo de heterogeneidad o de dependencia espacial.",
      intuitiveQuestion:
        "¿Cumple una regresión lineal ordinaria los supuestos clásicos sobre las celdas convectivas y qué prueba matemática nos dice exactamente hacia qué modelo espacial avanzar?",
      plainExplanation:
        "Cuando ajustamos OLS sobre celdas de 20 × 20 km usando ubicación, costa, mar, duración y tamaño nuboso, primero revisamos normalidad de errores (Jarque–Bera), varianza constante (Breusch–Pagan/Koenker) y colinealidad (VIF). Luego miramos los residuos en el mapa: si manchas rojas siguen agrupadas cerca de otras rojas (Moran I positivo significativo), usamos los cinco Multiplicadores de Lagrange de Anselin (LM-Lag, LM-Error y sus versiones robustas) como brújula diagnóstica.",
      stepByStep: [
        "Ajustar la ecuación OLS base para cobertura logarítmica de máscaras ln(C_i + 1) o intensidad max_pp ponderada por área y auditar sus pendientes con VIF.",
        "Revisar los diagnósticos clásicos de normalidad y heterocedasticidad.",
        "Evaluar la autocorrelación residual mediante mapa de errores y diagrama de Moran de residuos.",
        "Seguir paso a paso el árbol de decisión de Anselin (LM-Lag vs. LM-Error y RLM-Lag vs. RLM-Error).",
      ],
      readingGuide: [
        { signal: "Moran I residual significativo", meaning: "Demuestra que OLS omitió dependencia o variación estructural espacial." },
        { signal: "RLM-Lag vs. RLM-Error", meaning: "Indica si predomina interacción directa entre y vecinas (SAR) o perturbaciones latentes en el error (SEM)." },
      ],
      bullets: [
        "Evaluación integrada de supuestos OLS + VIF + mapa de predicción y residuos.",
        "Árbol interactivo de Anselin con las cinco pruebas LM/RLM/SARMA.",
      ],
      equations: [{ id: "cap14_ols_lm", ...TOPIC_FORMULAS.cap14_ols_lm }],
    },
    discussion: [
      "El diagnóstico confirma fuerte autocorrelación residual no capturada por predictores globales, abriendo explícitamente las dos vías del curso: heterogeneidad (Cap. 15–16) y dependencia (Cap. 17–18).",
    ],
    conclusion: [
      "OLS sirve como línea base diagnóstica indispensable pero insuficiente para inferencia válida sobre la malla convectiva.",
    ],
  },
  cap15: {
    id: "cap15",
    shortLabel: "Cap. 15 · Regímenes y multinivel",
    eyebrow: "Capítulo 15 · Tema 2 · Heterogeneidad Espacial I (#/16–#/17)",
    title:
      "Heterogeneidad espacial I: paradoja de Simpson, regímenes (Chow) y modelos multinivel (ICC)",
    lead: "Análisis de heterogeneidad estructural discreta entre macrorregiones fisiográficas y jerarquía territorial por departamentos: evidencia empírica de la paradoja de Simpson, efectos fijos, regímenes espaciales con prueba de Chow y modelos lineales mixtos jerárquicos (MixedLM) con cálculo de ICC.",
    mentorRef: "12_Jerarquicos (§Regímenes y Modelos Multinivel) · Diapositivas #/16–#/17",
    methodology: {
      summary:
        "Las relaciones físicas entre distancia al mar, duración o área nubosa y actividad convectiva no tienen por qué operar con la misma pendiente ni el mismo nivel base en los Andes, el Pacífico, el Caribe y el mar abierto.",
      intuitiveQuestion:
        "¿Puede una tendencia global promedio ocultar o incluso invertir lo que ocurre dentro de cada región (paradoja de Simpson), y cuánta varianza pertenece al nivel departamental?",
      plainExplanation:
        "Si mezclamos datos de regiones muy distintas, la recta global puede dar una pendiente engañosa que no describe bien a ninguna región por separado. En este capítulo avanzamos en tres escalones: primero añadimos un nivel propio por región (efectos fijos); luego dejamos que cada macrorregión tenga también sus propias pendientes y verificamos si difieren con la prueba de Chow; finalmente anidamos las 775 celdas dentro de los 24 departamentos en un modelo jerárquico multinivel para medir mediante el ICC cuánta variación total explica la escala departamental.",
      stepByStep: [
        "Visualizar la paradoja de Simpson contrastando la recta global contra las pendientes dentro de cada macrorregión.",
        "Comparar la escalera completa de modelos: OLS → Efectos Fijos → Regímenes Espaciales → Multinivel Nulo / Random Intercept / Random Slope.",
        "Evaluar la prueba global y por variable de Chow para detectar qué predictores cambian más entre regiones.",
        "Inspeccionar el gráfico de efectos aleatorios departamentales (û_j) y el Índice de Correlación Intraclase (ICC).",
      ],
      readingGuide: [
        { signal: "Prueba de Chow p < 0,05", meaning: "Rechaza coeficientes constantes: las pendientes varían significativamente entre macrorregiones." },
        { signal: "ICC (0 a 100 %)", meaning: "Proporción de varianza atribuible a diferencias entre departamentos; valores > 10 % justifican modelado jerárquico." },
      ],
      bullets: [
        "Contrastación empírica de la paradoja de Simpson sobre cinco macrorregiones fisiográficas.",
        "Regímenes espaciales con estadístico de Chow por covariable y efectos aleatorios departamentales MixedLM.",
      ],
      equations: [{ id: "cap15_regimes_icc", ...TOPIC_FORMULAS.cap15_regimes_icc }],
    },
    discussion: [
      "Tanto los regímenes con prueba de Chow como el componente aleatorio departamental capturan gran parte de la heterogeneidad discreta, aunque persiste variación suave dentro de cada región.",
    ],
    conclusion: [
      "Modelar jerarquías y regímenes corrige el sesgo de agregación discreta y prepara el terreno para variaciones locales continuas en GWR/MGWR (Cap. 16).",
    ],
  },
  cap16: {
    id: "cap16",
    shortLabel: "Cap. 16 · GWR y MGWR",
    eyebrow: "Capítulo 16 · Tema 2 · Heterogeneidad Espacial II (#/18/00–11)",
    title:
      "Heterogeneidad espacial II: Regresión Geográficamente Ponderada (GWR y MGWR)",
    lead: "Calibración de pendientes localmente variables β_k(u_i, v_i) mediante mínimos cuadrados ponderados locales: comparación de kernels adaptativos vs. fijos y Bisquare vs. Gaussiano por AICc, mapas de coeficientes significativos (t crítico ajustado), multicolinealidad local y extensión multiescala MGWR.",
    mentorRef: "13_MGWR (§Regresión Geográficamente Ponderada) · Diapositivas #/18/00–11",
    methodology: {
      summary:
        "En lugar de trazar fronteras fijas entre departamentos, GWR permite que los coeficientes cambien suavemente en cada ubicación del mapa usando una ventana móvil ponderada por distancia; MGWR lleva esto un paso más allá permitiendo que cada variable actúe a su propia escala espacial.",
      intuitiveQuestion:
        "¿Dónde el efecto de la cercanía al mar o de la duración es fuerte, nulo o incluso cambia de signo, y qué procesos operan a escala local frente a escala regional o global?",
      plainExplanation:
        "Para cada celda focal (u_i, v_i), GWR ajusta una regresión propia dando mayor peso a las celdas cercanas dentro de un ancho de banda óptimo encontrado por AICc. Una ventaja crucial de la versión adaptativa (por número k de vecinos) es que en bordes o zonas costeras mantiene siempre suficiente tamaño muestral. Luego MGWR permite que, por ejemplo, la duración convectiva tenga efectos muy locales mientras la distancia a la costa actúe como un gradiente amplio regional.",
      stepByStep: [
        "Comparar cuatro especificaciones de kernel (Adaptativo vs. Fijo × Bisquare vs. Gaussiano) examinando la curva de selección de ancho de banda por AICc.",
        "Cartografiar los coeficientes locales β̂_k(u_i, v_i), la bondad R² local y los números de condición para auditar multicolinealidad local.",
        "Evaluar la significancia estadística local con el umbral t ajustado por el número efectivo de parámetros (ENP).",
        "Contrastar OLS global vs. GWR vs. MGWR mediante anchos de banda específicos por variable y caída de autocorrelación residual.",
      ],
      readingGuide: [
        { signal: "ΔAICc < −3 frente a OLS", meaning: "Confirma ganancia estadística sustancial al permitir parámetros locales." },
        { signal: "Ancho de banda MGWR por variable", meaning: "k pequeño (< 120) = proceso local; k intermedio = regional; k ≈ 775 = efecto casi constante global." },
      ],
      bullets: [
        "Sensibilidad de cuatro combinaciones de kernel y curva AICc en función del ancho de banda.",
        "Cartografía interactiva por variable de coeficientes locales GWR, MGWR, R² local y número de condición.",
      ],
      equations: [{ id: "cap16_gwr_mgwr", ...TOPIC_FORMULAS.cap16_gwr_mgwr }],
    },
    discussion: [
      "GWR y MGWR desploman la autocorrelación residual y mejoran drásticamente AICc y R² ajustado frente a OLS global, diferenciando escalas físicas locales de gradientes costeros amplios.",
    ],
    conclusion: [
      "MGWR completa el estudio de la heterogeneidad espacial al revelar la escala geográfica propia de cada predictor físico.",
    ],
  },
  cap17: {
    id: "cap17",
    shortLabel: "Cap. 17 · Familia SAR y spillover",
    eyebrow: "Capítulo 17 · Tema 2 · Dependencia Espacial I (#/19–#/20)",
    title:
      "Dependencia espacial I: familia autoregresiva SAR e impactos Directo, Indirecto y Total",
    lead: "Econometría espacial completa estimando por Máxima Verosimilitud las ocho especificaciones anidadas (OLS, SLX, SAR/SLM, SEM, SDM, SDEM, SAC y GNS Manski): descomposición formal LeSage & Pace en impactos Directo, Indirecto (spillover) y Total, propagación espacial de choques y matriz de covarianza densa Σ.",
    mentorRef: "10_SAR (§Modelos de dependencia espacial SAR) · Diapositivas #/19–#/20",
    methodology: {
      summary:
        "Cuando la actividad convectiva en una celda influye directamente sobre sus vecinas (o comparte choques continuos entre celdas), la matriz W entra explícitamente en la ecuación de regresión. Según dónde entre W (en X, en y o en el error u), el efecto se propaga solo a vecinos inmediatos o recorre todo el dominio.",
      intuitiveQuestion:
        "¿Qué modelo de la familia espacial explica mejor el catálogo convectivo y qué fracción del impacto de un cambio en X se desborda (spillover) hacia celdas vecinas?",
      plainExplanation:
        "La taxonomía espacial conecta siete modelos anidados: SLX incluye predictores de los vecinos (WX) produciendo un spillover estrictamente local; SEM solo modela correlación en el error (λWu) sin spillover de covariables; SAR introduce el rezago de la propia respuesta (ρWy), creando un efecto multiplicador (I − ρW)⁻¹ que viaja por toda la red; y SDM combina ambos (ρWy + WXθ). Como una perturbación rebota entre vecinos, LeSage & Pace demostraron que β ya no mide el impacto total: hay que calcular promedios Directo, Indirecto (spillover) y Total.",
      stepByStep: [
        "Ejecutar el torneo completo de ocho modelos (OLS, SLX, SAR, SEM, SDM, SDEM, SAC y GNS Manski) evaluando verosimilitud, AIC, BIC y eliminación del Moran residual.",
        "Seleccionar cualquier modelo de la familia para inspeccionar sus coeficientes β, θ, ρ, λ y sus mapas de predicción y error.",
        "Analizar los impactos Directo, Indirecto (spillover) y Total junto al término de retroalimentación (feedback).",
        "Simular en el mapa satelital la propagación de un choque desde Chocó, Urabá o Valle de Aburrá comparando SAR global vs. SLX local vs. SEM aislado.",
      ],
      readingGuide: [
        { signal: "ρ (Wy) significativo", meaning: "Existe interacción endógena y efecto multiplicador global (I − ρW)⁻¹ en toda la malla." },
        { signal: "Impacto Indirecto / Total", meaning: "Cuantifica el porcentaje de respuesta inducida en el resto del territorio por cambiar una celda." },
      ],
      bullets: [
        "Torneo exacto de los 8 modelos espaciales por Máxima Verosimilitud (incluyendo GNS de Manski débilmente identificado).",
        "Descomposición LeSage & Pace con errores estándar simulados y gráfica agrupada.",
        "Simulador cartográfico de propagación de choques en 3 nodos clave de Colombia.",
      ],
      equations: [{ id: "cap17_sar_impacts", ...TOPIC_FORMULAS.cap17_sar_impacts }],
    },
    discussion: [
      "SDM, SAC y SAR capturan eficazmente la dependencia sustantiva (ρ > 0), reduciendo a casi cero el Moran residual mientras cuantifican el spillover entre celdas vecinas.",
    ],
    conclusion: [
      "La descomposición de impactos sustituye la lectura ingenua de β y permite cuantificar con precisión la propagación espacial en red.",
    ],
  },
  cap18: {
    id: "cap18",
    shortLabel: "Cap. 18 · Modelos CAR y BYM",
    eyebrow: "Capítulo 18 · Tema 2 · Dependencia Espacial II (#/21/00–17)",
    title:
      "Dependencia espacial II: modelos autoregresivos condicionales CAR, ICAR, Leroux y BYM",
    lead: "Formulación condicional markoviana basada en matriz de precisión dispersa Q = D − W: estimación y contraste entre Gaussiano IID, CAR Propio, ICAR intrínseco (∑ u_i = 0), Leroux CAR (mezcla λ) y modelo BYM (descomposición estructurada vs. no estructurada), frente a la familia SAR.",
    mentorRef: "11_CAR (§Modelos autoregresivos CAR / ICAR / Leroux / BYM) · Diapositivas #/21/00–17",
    methodology: {
      summary:
        "A diferencia de SAR —que define una relación simultánea global cuya matriz de covarianza Σ resulta densa— los modelos CAR especifican la distribución condicional de cada celda dados únicamente sus vecinos directos, produciendo una matriz de precisión Q altamente dispersa.",
      intuitiveQuestion:
        "¿Qué ganamos computacional e interpretativamente al especificar la dependencia sobre la matriz de precisión dispersa Q = D − W, y cuánta variación no explicada sigue estructura espacial latente en BYM?",
      plainExplanation:
        "En un campo aleatorio de Markov (CAR), cada celda solo depende directamente de sus vecinos contiguos en la matriz de precisión Q = D − W: casi el 80 % de las entradas de Q son exactamente cero, en fuerte contraste con la matriz de covarianza densa del SAR. El modelo ICAR impone dependencia pura con restricción de suma cero (∑ u_i = 0); Leroux añade un botón continuo λ ∈ [0, 1] entre independencia y dependencia total; y el modelo BYM separa el término latente en una superficie espacial suave (ICAR) más ruido local independiente (IID).",
      stepByStep: [
        "Comparar visualmente la matriz densa de correlación espacial SAR (Σ) frente a la matriz dispersa de precisión CAR (Q = D − W) sobre los 24 departamentos.",
        "Ajustar y contrastar cinco modelos: Gaussiano IID, CAR Propio, ICAR intrínseco, Leroux CAR y BYM.",
        "Evaluar la curva de perfil de verosimilitud de Leroux según λ ∈ [0, 1] y la fracción de varianza estructurada en BYM.",
        "Cartografiar sobre el mapa satelital el campo aleatorio espacial latente û_i frente al error residual no estructurado y revisar la tabla resumen SAR vs. SDM vs. CAR/BYM.",
      ],
      readingGuide: [
        { signal: "Q dispersa vs. Σ densa", meaning: "Q solo tiene entradas no nulas entre vecinos directos, haciendo más escalable el cálculo condicional." },
        { signal: "λ de Leroux y φ_struct de BYM", meaning: "Valores altos cercanos a 1 (o > 70 %) indican predominio de estructura espacial continua latente." },
      ],
      bullets: [
        "Contraste visual de matriz densa Σ (SAR) vs. matriz de precisión dispersa Q (CAR).",
        "Estimación conjunta IID, CAR Propio, ICAR, Leroux CAR y BYM con campo latente û_i cartografiado.",
        "Síntesis comparativa final SAR vs. SDM vs. CAR/BYM cerrando Tema 2 · Datos Areales.",
      ],
      equations: [{ id: "cap18_car_bym", ...TOPIC_FORMULAS.cap18_car_bym }],
    },
    discussion: [
      "Leroux y BYM alcanzan alta fracción de varianza espacialmente estructurada y reducen sustancialmente el AIC frente al ajuste IID, interpretando la dependencia como estructura latente continua más que retroalimentación causal.",
    ],
    conclusion: [
      "Con los modelos CAR, ICAR, Leroux y BYM queda completo todo el bloque riguroso de Datos Areales (#/12–#/21), complementando el modelado espacial y GLM del Tema 1.",
    ],
  },
  cap19_det: {
    id: "cap19_det",
    shortLabel: "Cap. 19 · Superficies determinísticas",
    eyebrow: "Capítulo 19 · Tema 3 · Análisis de Superficies y Geoestadística (#14_Kriging)",
    title:
      "Interpolación determinística sobre ubicaciones físicas de P_max (A2.2): Voronoi, Delaunay e IDW",
    lead: "Reconstrucción continua de los picos instantáneos de lluvia max_pp retenidos en sus píxeles físicos IMERG (id_xmax, Ec. A7–A10) mediante Vecino más Cercano (Voronoi/Thiessen), Triangulación Lineal de Delaunay y Ponderación Inversa de la Distancia (IDW) con análisis de sensibilidad en potencia p y vecindad k.",
    mentorRef: "14_Kriging (§Interpolación Determinística y Variabilidad Espacial)",
    methodology: {
      summary:
        "Antes de modelar la covarianza espacial con Kriging, se evalúan métodos puramente geométricos sobre las ubicaciones físicas id_xmax de max_pp siguiendo exactamente el protocolo climatológico A2.2.",
      intuitiveQuestion:
        "¿Cómo se comportan los interpoladores geométricos simples frente a los gradientes locales de precipitación máxima convectiva, y qué tanto cambia la superficie al variar p y k en IDW?",
      plainExplanation:
        "De acuerdo con el protocolo A2.2 (Ecuaciones A7–A10), cada sistema convectivo deposita el valor íntegro de max_pp sobre los píxeles IMERG id_xmax que reportaron el máximo, sin dividirlo por los empates. Luego se promedia dentro de cada año y entre años activos en cada píxel de 0,1°. Sobre esa nube física en kilómetros (EPSG:9377), Voronoi asigna a cualquier sitio el valor del píxel más próximo (mapa escalonado), Delaunay traza planos triangulares continuos y IDW promedia k vecinos ponderando por 1/d^p.",
      stepByStep: [
        "Consolidar la climatología por píxel físico id_xmax (Ec. A7–A8) excluyendo pasos secos sin precipitación antes de explotar empates y manteniendo intacto max_pp cuando n_xmax_pixels > 1, junto a la mediana mensual CPmax (Ec. A10).",
        "Construir superficies base determinísticas en EPSG:9377 sobre la malla regular (50 × 62, 2.880 celdas activas dentro de W): Vecino más Cercano (Voronoi/Thiessen) y Triangulación Lineal de Delaunay.",
        "Barrer sistemáticamente la sensibilidad de IDW en potencias p ∈ {0,5; 1,0; 1,5; 2,0; 3,0; 4,0} y tamaños de vecindad k ∈ {4; 8; 12; 16; 24} mediante validación cruzada dejando uno fuera (LOOCV).",
        "Diagnosticar dónde fallan los métodos sin modelo estocástico (escalones de Voronoi, efecto ojo de buey en IDW para p alto y ausencia de mapa de incertidumbre σ).",
      ],
      readingGuide: [
        { signal: "IDW con p = 0,5–1,0 vs. p ≥ 4,0", meaning: "Potencias bajas suavizan en exceso la superficie hacia la media global; potencias altas crean halos o 'ojos de buey' alrededor de picos aislados y suben el error." },
        { signal: "NN (Voronoi) vs. IDW óptimo", meaning: "NN produce menor varianza artificial cerca de datos pero saltos abruptos en bordes de Thiessen y alto RMSE en validación cruzada." },
      ],
      bullets: [
        "Retención física exacta A2.2 de max_pp en píxeles id_xmax con conteo de empates y cobertura IMERG en W.",
        "Mapa interactivo conmutando entre Voronoi (NN), Delaunay e IDW (p óptimo, p=1, p=2, p=4) con aristas de teselación.",
        "Matriz mensual macrorregional de mediana CPmax (Ec. A10) y barrido completo p × k de sensibilidad IDW.",
      ],
      equations: [{ id: "cap19_a22_idw", ...TOPIC_FORMULAS.cap19_a22_idw }],
    },
    discussion: [
      "Los interpoladores determinísticos capturan el patrón de primer orden de la lluvia convectiva máxima en las cuencas del Pacífico–Chocó y Bajo Magdalena, pero carecen de cuantificación de error local.",
    ],
    conclusion: [
      "El ajuste óptimo de IDW fija la línea base geométrica que el Kriging y la variografía espacial deben mejorar en los Capítulos 20 y 21.",
    ],
  },
  cap20_vario: {
    id: "cap20_vario",
    shortLabel: "Cap. 20 · Variografía y anisotropía",
    eyebrow: "Capítulo 20 · Tema 3 · Análisis de Superficies y Geoestadística (#14_Kriging)",
    title:
      "Semivariograma experimental, robustez a atípicos, anisotropía y ajuste de modelos teóricos",
    lead: "Diagnóstico de la continuidad espacial de max_pp mediante cuatro estimadores empíricos (Matheron, Cressie–Hawkins, Dowd y Genton), sensibilidad al número de intervalos (lags) y distancia máxima (cutoff), variogramas direccionales a 0°, 45°, 90° y 135° y ajuste ponderado de cinco modelos teóricos sobre campo bruto y residual.",
    mentorRef: "14_Kriging (§Variograma Experimental, Estimadores Robustos y Modelos Teóricos)",
    methodology: {
      summary:
        "Todo esquema de Kriging depende críticamente de cómo se estima y parametriza la estructura de correlación espacial γ(h) mediante pepita C_0, meseta parcial C_1 y rango a.",
      intuitiveQuestion:
        "¿Hasta cuántos kilómetros persiste la similitud entre picos convectivos vecinos, cuánto peso corresponde a ruido local no resuelto (pepita C_0) y difiere esa dependencia según la dirección cardinal?",
      plainExplanation:
        "La variografía mide cómo crece la diferencia cuadrática media entre pares de píxeles a medida que se separan en el espacio. El estimador clásico de Matheron es sensible a valores extremos aislados de lluvia convectiva; por eso se contrasta con los estimadores robustos de Cressie–Hawkins, Dowd y Genton. Además, al dividir las parejas según cuatro rumbos cardinales verificamos si los sistemas convectivos mantienen correlación a mayor distancia a lo largo de la costa Pacífica o valles andinos (anisotropía).",
      stepByStep: [
        "Calcular la nube de semivarianza por pares γ_ij y la dispersión distancia–diferencia |Z_i − Z_j| antes de agrupar en Matheron y en tres estimadores robustos (Cressie–Hawkins, Dowd, Genton Q_n).",
        "Evaluar la estabilidad de pepita, meseta y rango al modificar el número de lags (10, 15, 20, 25, 30) y el cutoff máximo (100 a 300 km).",
        "Estimar variogramas direccionales (0°, 45°, 90°, 135° con tolerancia ±22,5°) sobre Z(s) para calcular la razón de anisotropía R_max / R_min.",
        "Ajustar por mínimos cuadrados ponderados de Cressie cinco familias válidas (Esférico, Exponencial, Gaussiano, Cúbico y Matérn ν = 1,5) para cada estimador en bruto y sobre residuos sin tendencia (lineal, cuadrática y fisiográfica sin MDE).",
      ],
      readingGuide: [
        { signal: "Razón pepita/meseta C_0/(C_0 + C_1)", meaning: "< 0,25 indica fuerte continuidad espacial resuelta; > 0,75 advierte alta variabilidad convectiva a microescala o interanual no resuelta por la grilla." },
        { signal: "Matheron vs. Cressie–Hawkins / Dowd", meaning: "Cuando Matheron sube por encima de Cressie y Genton, unos pocos píxeles extremos inflan artificialmente la meseta muestral." },
      ],
      bullets: [
        "Gráfico dual de semivariograma empírico + nube por pares + histograma de pares N(h) y ajuste de 5 modelos teóricos.",
        "Comparativa de variogramas sobre Z(s) bruto vs. residuos de tendencia lineal, cuadrática y fisiográfica sin MDE.",
        "Tabla de sensibilidad completa a estimadores, lags, cutoff y rumbos de anisotropía con interpretación paramétrica.",
      ],
      equations: [{ id: "cap20_variograma", ...TOPIC_FORMULAS.cap20_variograma }],
    },
    discussion: [
      "La remoción previa de la deriva geográfica reduce la meseta residual y permite aislar la correlación estocástica pura de pequeña escala respecto al gradiente regional mar–continente.",
    ],
    conclusion: [
      "Los parámetros ajustados (C_0, C_1, a) y su familia ganadora alimentan directamente los sistemas lineales de Kriging Simple, Ordinario y Universal en el Capítulo 21.",
    ],
  },
  cap21_kriging: {
    id: "cap21_kriging",
    shortLabel: "Cap. 21 · Kriging (SK/OK/UK) y CV",
    eyebrow: "Capítulo 21 · Tema 3 · Análisis de Superficies y Geoestadística (#14_Kriging)",
    title:
      "Kriging Simple, Ordinario y Universal con sensibilidad y torneo de validación cruzada",
    lead: "Estimación lineal insesgada óptima (BLUE) de max_pp sobre Colombia en EPSG:9377 mediante Kriging Simple (SK), Kriging Ordinario (OK) y Kriging Universal (UK con derivas lineal, cuadrática y fisiográfica offline), junto a mapas pareados de predicción e incertidumbre σ_K, análisis paramétrico completo y validación cruzada apagando píxeles conocidos bajo LOOCV, 10-Fold y 5-Fold por bloques espaciales.",
    mentorRef: "14_Kriging (§Kriging Simple, Ordinario, Universal y Validación Cruzada)",
    methodology: {
      summary:
        "Kriging resuelve un sistema lineal basado en el variograma para asignar pesos óptimos, ofreciendo predicciones insesgadas y mapas continuos de desviación estándar esperada σ_K.",
      intuitiveQuestion:
        "¿Qué familia geoestadística (SK, OK o UK con deriva) reconstruye con menor error los píxeles de max_pp cuando los ocultamos en validación cruzada, y cómo cambia el desempeño entre interpolación densa (LOOCV) y extrapolación por bloques?",
      plainExplanation:
        "Kriging Simple asume media global conocida y constante; Kriging Ordinario permite que la media varíe localmente imponiendo que los pesos sumen 1; y Kriging Universal (formulado mediante deriva global sobre el dominio de entrenamiento más Kriging de residuos y propagación exacta de incertidumbre de tendencia) separa el campo en una deriva determinística externa (coordenadas, gradiente mar–tierra y distancia a costa sin MDE) más residuos espacialmente correlacionados. Para evaluar honestamente todos los interpoladores sin autoengaño, ocultamos (‘apagamos’) valores observados de max_pp bajo tres exigencias: un píxel por vez (LOOCV), el 10 % aleatorio (10-Fold) y macrorregiones contiguas completas (5-Fold espacial).",
      stepByStep: [
        "Comparar simultáneamente sobre el mapa base las superficies gemelas de Predicción Ẑ(s_0) y Desviación Estándar Kriging σ_K(s_0) para SK, OK y los tres esquemas UK (con varianza sándwich de tendencia).",
        "Barrer la sensibilidad de SK (media supuesta y vecinos k), OK (modelo teórico, k y perturbaciones de pepita C_0 y rango a) y UK (deriva × modelo residual × k).",
        "Apagar sistemáticamente observaciones reales de max_pp en LOOCV, 10-Fold aleatorio y 5-Fold por bloques espaciales contiguos (reajustando tendencia y variograma dentro de cada pliegue), e inspeccionar residuos obs − pred.",
        "Consolidar el torneo final entre NN, Delaunay, IDW, SK, OK y los tres UK reportando sesgo ME = media(Z − Ẑ), MAE, RMSE, R²_CV, r, Spearman, MSDR y cobertura empírica del IC 95 %.",
      ],
      readingGuide: [
        { signal: "MSDR cercano a 1,0 y cobertura IC 95 % cercana al 95 %", meaning: "Confirma que la varianza σ_K² está bien calibrada ni subestimando ni sobreestimando la incertidumbre real del error." },
        { signal: "Caída entre LOOCV y 5-Fold por bloques espaciales", meaning: "En bloques contiguos apagados las covariables globales (UK) y modelos con buen rango sostienen la predicción donde OK regresa hacia la media local." },
      ],
      bullets: [
        "Visores espaciales sincronizados Predicción Ẑ(s_0) vs. Incertidumbre σ_K(s_0) en el mapa base EPSG:9377.",
        "Laboratorio interactivo de validación cruzada apagando píxeles reales con resaltado del fold oculto y residuos estandarizados z_i.",
        "Matrices de sensibilidad completas de SK, OK y UK y torneo comparativo de 8 métodos en los 3 protocolos.",
      ],
      equations: [{ id: "cap21_kriging_sk_ok_uk", ...TOPIC_FORMULAS.cap21_kriging_sk_ok_uk }],
    },
    discussion: [
      "El torneo demuestra en qué conjuntos (P1–P6.2) la estructura de covarianza Kriging supera al suavizado puramente geométrico IDW y aporta intervalos de confianza probabilísticos calibrados.",
    ],
    conclusion: [
      "La integración determinística–geoestadística completa el diagnóstico multi-soporte sobre el territorio colombiano: puntos (Tema 1), polígonos (Tema 2) y superficies físicas continuas (Tema 3).",
    ],
  },
  cap22_gp_foundations: {
    id: "cap22_gp_foundations",
    shortLabel: "Cap. 22 · Procesos Gaussianos I",
    eyebrow: "Capítulo 22 · Tema 3 · Análisis de Superficies y Geoestadística (#15_GP · #/24/00–22)",
    title:
      "Procesos Gaussianos (GP): distribuciones sobre funciones, Cholesky, kernels ARD y log-verosimilitud marginal",
    lead: "Formulación bayesiana no paramétrica exacta sobre los píxeles físicos id_xmax de max_pp en EPSG:9377: transición de vectores gaussianos 2D–20D hacia funciones continuas, factorización triangular de Cholesky K_y = L L^T, aprendizaje automático de hiperparámetros en 8 kernels (incluyendo ARD espacial y fisiográfico sin MDE), muestreo posterior en transecto y equilibrio Ajuste–Complejidad (LML).",
    mentorRef: "15_GP (§Intuición, Cholesky, Kernels, Full GP LML) · Diapositivas #/24/00–22",
    methodology: {
      summary:
        "A diferencia de la regresión paramétrica clásica —que ajusta pesos fijos sobre columnas—, un Proceso Gaussiano define una distribución de probabilidad conjunta directamente sobre valores de la función y(s), gobernada por la covarianza entre observaciones.",
      intuitiveQuestion:
        "¿Cómo se pasa de una campana gaussiana 2D a una distribución sobre mapas completos en Colombia, por qué la LML elige automáticamente la escala ℓ sin sobreajustar, y cuánto gana un kernel Matérn ARD al incorporar costa y mar?",
      plainExplanation:
        "Un GP concibe el campo de max_pp como una colección infinita de variables normalmente distribuidas cuya similitud entre dos píxeles se dicta mediante una función kernel k(x_i, x_j). Al condicionar ese saco de funciones previas sobre los n ≈ 2.300 píxeles observados con ruido σ_n², solo sobreviven las superficies compatibles con los datos: su promedio entrega la predicción μ*(s₀) y su dispersión entrega σ*(s₀). Para entrenar el modelo sin ajustar un variograma a mano, maximizamos la log-verosimilitud marginal (LML), donde el término cuadrático premia el ajuste y −∑log L_ii penaliza automáticamente la complejidad excesiva (Navaja de Occam).",
      stepByStep: [
        "Simular en el Laboratorio 22A el paso de dimensión d=2 hasta d=40 observando K, su factor triangular de Cholesky L (L L^T = K) y trayectorias f = L u bajo 7 kernels (incluyendo Identidad, Lineal y Periódico).",
        "Explorar en el Laboratorio 22B el condicionamiento bayesiano Prior → Posterior al activar nodos y variar σ_n², distinguiendo interpolación exacta (σ_n² → 0) de suavizado ruidoso y la regresión hacia la media a priori fuera del rango.",
        "Optimizar exactamente vía Cholesky float64 y L-BFGS-B con gradientes analíticos de LML los 8 kernels sobre los píxeles id_xmax: RBF, Matérn (ν=0,5 / 1,5 / 2,5), Rational Quadratic, RBF+Lineal, Matérn ARD 2D y Matérn ARD 4D con fisiografía offline.",
        "Diagnosticar el transecto zonal Pacífico–Andes–Magdalena con 10 realizaciones muestreadas vía Cholesky, el perfil LML vs. RMSE entrenamiento/prueba (15–350 km), la sensibilidad al multiplicador de ruido σ_n² y la relevancia inversa ARD (1/ℓ_d).",
      ],
      readingGuide: [
        {
          signal: "LML = Ajuste − Complejidad − Constante",
          meaning:
            "El máximo de LML ocurre en una longitud de escala ℓ intermedia que evita tanto curvas muy rugosas sobreajustadas (ℓ pequeño) como superficies demasiado planas (ℓ grande).",
        },
        {
          signal: "RBF (C^∞) vs. Matérn ν = 0,5 / 1,5 / 2,5",
          meaning:
            "RBF supone suavidad infinitamente diferenciable; en extremos convectivos reales los kernels Matérn ν = 0,5 y ν = 1,5 acomodan transiciones abruptas costa–montaña con mejor NLPD.",
        },
      ],
      bullets: [
        "Laboratorios interactivos de dimensión d → ∞, factorización L L^T = K y condicionamiento Prior → Posterior con ruido.",
        "Evaluación L-BFGS-B exacta de 8 kernels sobre max_pp con mapas gemelos μ*(s₀) y σ*(s₀) y relevancia ARD.",
        "Transecto Oeste–Este con 10 realizaciones Cholesky, perfil LML vs. RMSE (train/test) y barrido de ruido observacional.",
      ],
      equations: [{ id: "cap22_gp_bayes", ...TOPIC_FORMULAS.cap22_gp_bayes }],
    },
    discussion: [
      "Optimizar directamente la log-verosimilitud marginal equilibra fidelidad local y parsimonia espacial, evitando tanto el subajuste global como la oscilación ruidosa en celdas aisladas.",
    ],
    conclusion: [
      "Los Procesos Gaussianos entregan mapas predictivos, intervalos de credibilidad calibrados y selección de relevancia ARD sobre covariables sin requerir ajuste visual previo del variograma.",
    ],
  },
  cap23_gp_kriging_ext: {
    id: "cap23_gp_kriging_ext",
    shortLabel: "Cap. 23 · GP vs. Kriging, GPC y LGCP",
    eyebrow: "Capítulo 23 · Tema 3 · Análisis de Superficies y Geoestadística (#15_GP · #/24/23–26)",
    title:
      "Equivalencia GP ↔ Kriging, torneo unificado con NLPD y extensiones Laplace (GPC y LGCP)",
    lead: "Cierre algebraico y probabilístico del Tema 3: demostración numérica exacta de que GP y Kriging coinciden bajo covarianza C(h) = σ² − γ(h), contraste operacional LML vs. WLS sobre la malla EPSG:9377, torneo CV unificado de 11 métodos bajo LOOCV, 10-Fold y 5-Fold por bloques espaciales incluyendo NLPD, y extensión Laplace hacia clasificación extrema GPC (P_max ≥ P75) y conteos doblemente estocásticos LGCP en 775 celdas.",
    mentorRef: "15_GP (§Conexión GP–Kriging, Tabla 2–4, LGCP y GPC) · Diapositivas #/24/23–26",
    methodology: {
      summary:
        "Kriging y los Procesos Gaussianos comparten el mismo corazón lineal gaussiano expresado desde dos tradiciones: variograma geoestadístico (Matheron) y covarianza probabilística bayesiana (Rasmussen–Williams).",
      intuitiveQuestion:
        "¿Son realmente idénticos GP y Kriging cuando comparten función y parámetros, qué cambia en la práctica al estimar por LML en lugar de WLS, y qué ganamos al acoplar un GP latente a lluvia binaria extrema (GPC) o conteos celulares (LGCP)?",
      plainExplanation:
        "Si fijamos C₀ = σ_n², C₁ = σ_f² y el alcance equivalente (ℓ = a/√2 para Gaussiano↔RBF y ℓ = a/3 para Exponencial↔Matérn 0,5), las ecuaciones de Kriging Simple y Ordinario arrojan idéntica predicción y varianza que un GP con precisión de máquina. En la práctica divergen solo porque Kriging ajusta el variograma por mínimos cuadrados ponderados en parejas agrupadas (WLS), mientras el GP maximiza la LML exacta conjunta. Además, el mismo campo latente Z ~ GP(0, k) puede acoplarse mediante aproximación de Laplace a una verosimilitud Bernoulli para clasificar eventos extremos (GPC) o a una intensidad Poisson log-normal A_i exp(x_i^T β + Z_i) para absorber la sobredispersión espacial que deja intacta el Poisson PPM determinístico (LGCP).",
      stepByStep: [
        "Verificar mediante el Laboratorio 23 y los datos reales de Colombia la identidad exacta GP ↔ SK/OK (error máximo < 10⁻⁵) y mapear la diferencia operacional GP (LML) − OK (WLS).",
        "Ejecutar el torneo unificado de 11 métodos (IDW, SK, OK, UK lineal/fisiográfico y 6 kernels GP) exactamente sobre las mismas particiones de LOOCV, 10-Fold y 5-Fold por bloques espaciales (con reajuste in-fold en bloques), añadiendo NLPD.",
        "Ajustar GPC vía aproximación de Laplace sobre excedencias convectivas severas (P_max ≥ P75) comparando AUC-ROC, Brier y Log-Loss respecto a regresión logística lineal y mapeando p̂(s₀) y entropía H(p̂).",
        "Estimar LGCP vía Laplace exacto sobre las 775 celdas de 20 × 20 km midiendo cuánto reduce Z(s) la sobredispersión de Pearson φ̂ y el I de Moran residual respecto al Poisson PPM determinístico.",
      ],
      readingGuide: [
        {
          signal: "NLPD (Negative Log Predictive Density)",
          meaning:
            "A diferencia del RMSE (que solo juzga la media), NLPD evalúa simultáneamente exactitud y calibración probabilística σ: menor NLPD indica mejor densidad predictiva.",
        },
        {
          signal: "Poisson PPM vs. LGCP en φ̂ y Moran residual",
          meaning:
            "Cuando el campo latente Z(s) de LGCP absorbe la estructura espacial omitida, la dispersión residual cae hacia 1 y el I de Moran de residuos desciende drásticamente.",
        },
      ],
      bullets: [
        "Tabla de equivalencia algebraica GP ↔ Kriging fijada (< 10⁻⁶) y mapa diferencial operacional LML vs. WLS.",
        "Gran torneo CV unificado de 11 estimadores bajo 3 protocolos con mapa de residuos, calibración z_i y NLPD.",
        "Extensiones no gaussianas de Laplace: probabilidad/calibración GPC (≥ P75) e intensidad/campo latente LGCP en 775 celdas.",
      ],
      equations: [{ id: "cap23_gp_equiv_ext", ...TOPIC_FORMULAS.cap23_gp_equiv_ext }],
    },
    discussion: [
      "La unificación GP–Kriging cierra la brecha conceptual entre geoestadística clásica y aprendizaje bayesiano espacial, mientras GPC y LGCP demuestran el poder de los campos latentes gaussianos fuera de la regresión normal.",
    ],
    conclusion: [
      "Con Cap. 19–23 queda completo el análisis continuo de superficies y campos latentes en Colombia: desde Voronoi/IDW y variografía/Kriging hasta GP exactos, clasificación extrema GPC y procesos de Cox LGCP.",
    ],
  },
};

export const HOME_COPY = {
  eyebrow:
    "Análisis Geoespacial · Tema 1 (Puntos #/10 · GLM #/11), Tema 2 (Areales #/12–#/21) y Tema 3 (Kriging #14 · GP #15/#24)",
  title: "Patrones Puntuales, Datos Areales, Geoestadística y Procesos Gaussianos de SCM sobre Colombia",
  lead: "Exploración sistemática y parametrizable sobre los conjuntos P1 a P6.2 en EPSG:9377: Tema 1 (Cap. 1–10: centrografía, CSR, KDE, Ripley, DBSCAN, Ward/K-Means/KNN y modelos GLM), Tema 2 Datos Areales (Cap. 11–18: coropletas, W/GISA/LISA, OLS–LM, multinivel, GWR/MGWR, SAR y CAR) y Tema 3 Superficies y Campos Latentes (Cap. 19–23: Voronoi/Delaunay/IDW sobre A2.2, variografía, Kriging SK/OK/UK y Procesos Gaussianos GP/GPC/LGCP).",
  processVsPattern: [
    {
      title: "Proceso Puntual vs. Patrón Realizado",
      body: "El proceso puntual representa el mecanismo estocástico generador sobre W ⊂ ℝ² (296.021,12 km², EPSG:9377), mientras cada conjunto paramétrico (P1–P6.2) constituye una realización empírica extraída de las trayectorias convectivas.",
    },
    {
      title: "Estructura Paramétrica P1–P6.2",
      body: "El panel lateral conmuta dinámicamente entre iniciación (P1), disipación (P2), ocupación lagrangiana completa (P3), picos de lluvia (P4) y área fría (P5), fase madura del ciclo de vida normalizado 1/3 ≤ p < 2/3 (P6.1) y duración acumulada t + 1 h en sistemas longevos (P6.2).",
    },
  ],
};
