export interface TopicFormulaSpec {
  label: string;
  latex: string;
  description: string;
  plainTranslation?: string;
  variables: Array<{ symbol: string; meaning: string }>;
}

export const TOPIC_FORMULAS = {
  cap1_centro_marginal: {
    label: "Tendencia central (media, mediana) y dispersión direccional (R_s, SDE)",
    latex:
      "\\bar{\\mathbf{s}} = \\frac{1}{n}\\sum_{i=1}^{n}\\mathbf{s}_i, \\qquad R_s = \\sqrt{\\frac{1}{n}\\sum_{i=1}^{n}\\|\\mathbf{s}_i - \\bar{\\mathbf{s}}\\|_2^2}, \\qquad A_{\\text{SDE}} = 1 - \\frac{b}{a}",
    description:
      "El centro medio indica el punto de equilibrio promedio del patrón, mientras la mediana espacial marca la ubicación central resistente a eventos extremos en los bordes. R_s mide el radio típico alrededor del centro y la elipse SDE revela si las tormentas se estiran a lo largo de un corredor orientado θ.",
    plainTranslation:
      "Compare la media contra la mediana para detectar sesgos; mire R_s para saber cuán abierta está la nube y observe A_SDE (0 = círculo; cerca de 1 = franja alargada).",
    variables: [
      { symbol: "n", meaning: "Número total de eventos en el conjunto analizado." },
      { symbol: "\\mathbf{s}_i", meaning: "Vector de coordenadas planas (x_i, y_i) del evento i (km, EPSG:9377)." },
      { symbol: "\\bar{\\mathbf{s}}, \\tilde{\\mathbf{s}}", meaning: "Centro medio aritmético y mediana espacial euclidiana L1 (km)." },
      { symbol: "R_s", meaning: "Distancia estándar radial respecto al centro medio (km)." },
      { symbol: "a, b, \\theta", meaning: "Semiejes mayor y menor de la elipse desviacional estándar SDE (km) y orientación (°)." },
      { symbol: "A_{\\text{SDE}}", meaning: "Anisotropía direccional de la elipse (0 = círculo isotrópico; cercano a 1 = corredor elongado)." },
    ],
  },
  cap1_shifts: {
    label: "Centro medio ponderado y vector de desplazamiento centrográfico",
    latex:
      "\\bar{\\mathbf{s}}_w = \\frac{\\sum_{i=1}^{n} w_i \\mathbf{s}_i}{\\sum_{i=1}^{n} w_i}, \\qquad \\Delta = \\|\\bar{\\mathbf{s}}_B - \\bar{\\mathbf{s}}_A\\|_2",
    description:
      "Al agrupar las tormentas por estación del año (DEF–SON), hora del día, década o al darles un peso proporcional a su lluvia, área o duración w_i, la distancia Δ mide cuánto se traslada el centro promedio de actividad convectiva.",
    plainTranslation:
      "Un Δ pequeño significa que el fenómeno ocurre en el mismo lugar todo el año o sin importar la severidad; un Δ de decenas de kilómetros delata una migración territorial real.",
    variables: [
      { symbol: "n", meaning: "Número de eventos en el estrato o realización activa." },
      { symbol: "\\mathbf{s}_i", meaning: "Coordenadas planas (x_i, y_i) del i-ésimo evento (km)." },
      { symbol: "w_i", meaning: "Peso físico no negativo asignado al evento i (mm/h, km² o h)." },
      { symbol: "\\bar{\\mathbf{s}}_w", meaning: "Centro medio ponderado por la marca física seleccionada (km)." },
      { symbol: "\\bar{\\mathbf{s}}_A, \\bar{\\mathbf{s}}_B", meaning: "Centros medios de los dos estratos comparados o referencia vs. estrato ponderado." },
      { symbol: "\\Delta", meaning: "Magnitud del desplazamiento euclidiano entre baricentros (km)." },
    ],
  },
  cap1_extents: {
    label: "Extensión geométrica: Casco Convexo y Forma Alfa",
    latex:
      "\\%W = 100 \\cdot \\frac{A_{\\text{env}}}{|W|}, \\qquad A_{\\text{MBR}} \\ge A_{\\text{MRR}} \\ge A_{\\text{convexo}} \\ge A_{\\alpha}",
    description:
      "Compara envolventes simples como una caja rectangular (MBR) o un polígono convexo frente a la Forma Alfa cóncava, que se ciñe al contorno verdadero y evita contar sectores oceánicos o de montaña vacíos.",
    plainTranslation:
      "%W traduce cada figura a porcentaje del mapa de estudio; cuanta mayor diferencia haya entre el rectángulo MBR y la Forma Alfa, más espacio vacío estaba inflando artificialmente el borde.",
    variables: [
      { symbol: "A_{\\text{env}}", meaning: "Área geométrica de la envolvente evaluada (km²)." },
      { symbol: "|W|", meaning: "Área formal de la ventana de estudio (296.021,12 km²)." },
      { symbol: "\\%W", meaning: "Porcentaje del dominio formal W cubierto por la envolvente (%)." },
      { symbol: "A_{\\text{MBR}}, A_{\\text{MRR}}", meaning: "Áreas del rectángulo alineado a los ejes (MBR) y rotado mínimo (MRR) (km²)." },
      { symbol: "A_{\\text{convexo}}, A_{\\alpha}", meaning: "Áreas del casco convexo y de la Forma Alfa cóncava ajustada (km²)." },
    ],
  },
  cap2_csr: {
    label: "Simulación de un patrón aleatorio completo (CSR) en W y en Forma Alfa",
    latex:
      "N(B) \\sim \\text{Poisson}\\!\\left(\\lambda_{\\Omega} |B|\\right), \\qquad \\lambda_{\\Omega} = \\frac{n}{|\\Omega|}, \\qquad \\Omega \\in \\{W,\\, \\text{Forma Alfa}\\}",
    description:
      "Genera exactamente n puntos totalmente al azar sobre la ventana completa W o restringidos a la Forma Alfa. Comparar ambos escenarios muestra cuánto del agrupamiento aparente nace simplemente de la forma geográfica del territorio observado.",
    plainTranslation:
      "Si repartimos las tormentas completamente al azar dentro del soporte Ω, cada subzona recibe en promedio una cantidad proporcional a su área: esa es la línea base 1,0× CSR.",
    variables: [
      { symbol: "B, |B|", meaning: "Cualquier subconjunto espacial medible dentro de Ω y su área efectiva (km²)." },
      { symbol: "N(B)", meaning: "Conteo aleatorio de eventos que caen dentro del subconjunto B." },
      { symbol: "\\Omega, |\\Omega|", meaning: "Soporte geométrico del sorteo uniforme (W o Forma Alfa) y su área total (km²)." },
      { symbol: "n", meaning: "Número total de eventos simulados, igual al del conjunto observado." },
      { symbol: "\\lambda_{\\Omega}", meaning: "Intensidad constante resultante sobre el soporte elegido (eventos/km²)." },
    ],
  },
  cap2_quadrant_density: {
    label: "Densidad de cuadrantes (Quadrant density), escala relativa × CSR y VMR",
    latex:
      "\\hat{\\lambda}_k = \\frac{O_k}{|A_k \\cap W|}, \\qquad \\rho_k = \\frac{\\hat{\\lambda}_k}{\\bar{\\lambda}} = \\frac{O_k}{E_k}, \\qquad \\text{VMR} = \\frac{s_O^2}{\\bar{O}}",
    description:
      "Divide el mapa en cuadros regulares de 50 × 50 km (= 2.500 km², recortados contra el borde del área de estudio). Dividir el conteo O_k entre el área efectiva hace comparables los bordes con el interior, y dividir entre λ̄ expresa cuántas veces supera el azar (× CSR).",
    plainTranslation:
      "En lugar de mirar eventos sueltos por km², lea ρ_k: 1,0× significa nivel promedio uniforme y 3,0× significa que en esa celda ocurren tres veces más sistemas que lo esperado por azar.",
    variables: [
      { symbol: "A_k", meaning: "Celda k de la malla cuadrada de 50 × 50 km (= 2.500 km² nominales)." },
      { symbol: "|A_k \\cap W|", meaning: "Área efectiva de la celda k dentro de la ventana formal W (km²)." },
      { symbol: "O_k", meaning: "Número observado de eventos contabilizados dentro de la celda k." },
      { symbol: "\\hat{\\lambda}_k", meaning: "Densidad empírica local de la celda k (eventos/km²; × 1.000 = ev/1.000 km²)." },
      { symbol: "\\bar{\\lambda}", meaning: "Intensidad media global del conjunto activo: λ̄ = n / |W| (eventos/km²)." },
      { symbol: "E_k", meaning: "Conteo esperado bajo CSR homogéneo en esa celda: E_k = λ̄ · |A_k ∩ W|." },
      { symbol: "\\rho_k", meaning: "Intensidad relativa estandarizada frente a CSR (múltiplos × CSR; ρ_k > 1 indica exceso)." },
      { symbol: "\\bar{O}, s_O^2", meaning: "Promedio de conteos por celda y varianza muestral de O_k entre todas las celdas de la malla." },
      { symbol: "\\text{VMR}", meaning: "Razón varianza-media: bajo CSR vale ≈ 1; valores >> 1 indican sobredispersión agrupada." },
    ],
  },
  cap2_qstat: {
    label: "Estadística de cuadrantes QStatistic (Observado vs. CSR) y sensibilidad MAUP",
    latex:
      "E_k = \\hat{\\lambda}|A_k \\cap W|, \\qquad \\chi^2 = \\sum_{k=1}^{K}\\frac{(O_k - E_k)^2}{E_k}, \\qquad I_d = K\\frac{\\sum_{k=1}^K O_k(O_k-1)}{n(n-1)}",
    description:
      "Pone a prueba la hipótesis de azar uniforme sumando las diferencias cuadradas entre lo observado O_k y lo esperado E_k en cada cuadrante, y evalúa cómo cambia la prueba al variar el tamaño de celda (efecto MAUP).",
    plainTranslation:
      "Cuanto más alto sea χ² y menor el valor p_MC (< 0,05), más lejos está el mapa de un patrón aleatorio; I_d > 1 y VMR > 1 confirman el mismo veredicto de concentración.",
    variables: [
      { symbol: "K", meaning: "Número total de cuadrantes válidos en la partición (4, 16, 36, 130, etc.)." },
      { symbol: "A_k, |A_k \\cap W|", meaning: "Cuadrante k y su superficie efectiva intersectada con W (km²)." },
      { symbol: "\\hat{\\lambda}", meaning: "Densidad global observada λ̄ = n / |W| (eventos/km²)." },
      { symbol: "O_k, E_k", meaning: "Conteo observado en el cuadrante k y conteo esperado bajo CSR homogéneo." },
      { symbol: "\\chi^2, p_{\\text{MC}}", meaning: "Estadístico ji-cuadrado de Pearson (gl = K − 1) y valor p por simulación Monte Carlo." },
      { symbol: "n", meaning: "Suma total de eventos observados en la ventana W." },
      { symbol: "I_d", meaning: "Índice de dispersión de Morisita (I_d ≈ 1 bajo CSR; I_d > 1 indica agrupamiento)." },
    ],
  },
  cap2_departments: {
    label: "Densidad en mallas irregulares (24 polígonos departamentales GADM 4.1 en W)",
    latex:
      "\\hat{\\lambda}_j = \\frac{n_j}{|D_j \\cap W|}, \\qquad \\rho_j = \\frac{\\hat{\\lambda}_j}{\\bar{\\lambda}}, \\qquad \\sum_{j=1}^{24} |D_j \\cap W| \\approx |W|",
    description:
      "Agrupa los eventos dentro de los 24 límites departamentales reales (GADM 4.1) y franjas fronterizas en W. Dividir los conteos entre la superficie real de cada departamento evita que los departamentos extensos parezcan falsamente más intensos que los pequeños.",
    plainTranslation:
      "Antioquia puede sumar más tormentas en conteo bruto simplemente por ser más extensa; la densidad normalizada ρ_j (× CSR) revela dónde ocurren más eventos por kilómetro cuadrado.",
    variables: [
      { symbol: "D_j \\cap W", meaning: "Polígono efectivo del departamento o sector j recortado contra la ventana W." },
      { symbol: "|D_j \\cap W|", meaning: "Área territorial efectiva del departamento j dentro de W (km²)." },
      { symbol: "n_j", meaning: "Número de eventos observados dentro del departamento j." },
      { symbol: "\\hat{\\lambda}_j", meaning: "Densidad departamental absoluta (eventos/km²)." },
      { symbol: "\\bar{\\lambda}, \\rho_j", meaning: "Intensidad media global de W y densidad relativa del departamento j en múltiplos × CSR." },
      { symbol: "|W|", meaning: "Superficie formal total de observación (296.021,12 km²)." },
    ],
  },
  cap2_hexbin: {
    label: "Mallas regulares hexagonales (Hex-binning) y sensibilidad de escala",
    latex:
      "A_{\\text{hex}} = \\frac{\\sqrt{3}}{2}\\,d^2, \\qquad \\hat{\\lambda}_k = \\frac{O_k}{|H_k \\cap W|}, \\qquad d \\in \\{25,\\; 50,\\; 75\\}\\,\\text{km}",
    description:
      "Reemplaza los cuadros por una colmena de hexágonos equidistantes (541,3, 2.165,1 y 4.871,4 km² en tamaño completo) para evitar sesgos de esquina al detectar dónde persisten los núcleos convectivos.",
    plainTranslation:
      "Los hexágonos suavizan las direcciones mejor que una rejilla cuadrada; si un foco brilla en 25, 50 y 75 km, es un corredor robusto y no un artefacto de la escala.",
    variables: [
      { symbol: "d", meaning: "Anchura entre caras paralelas del hexágono regular (25, 50 o 75 km)." },
      { symbol: "A_{\\text{hex}}", meaning: "Área geométrica de cada hexágono interior completo antes de recortar en ∂W (km²)." },
      { symbol: "H_k, |H_k \\cap W|", meaning: "Hexágono k y su área válida dentro del dominio W (km²)." },
      { symbol: "O_k, \\hat{\\lambda}_k", meaning: "Conteo de eventos y densidad local por hexágono (eventos/km²)." },
    ],
  },
  cap2_kde: {
    label: "Estimación de Densidad de Kernel (KDE) y sensibilidad al ancho de banda h",
    latex:
      "\\hat{\\lambda}_D(u) = \\sum_{i=1}^{n}\\frac{K_h(u - \\mathbf{s}_i)}{e_h(\\mathbf{s}_i)}, \\qquad \\rho(u) = \\frac{\\hat{\\lambda}_D(u)}{\\bar{\\lambda}}, \\qquad h \\in \\{15,\\; 25,\\; 40,\\; 60\\}\\,\\text{km}",
    description:
      "Traza un mapa continuo suavizado de frecuencia espacial sobre píxeles de 5 × 5 km corrigiendo los bordes con el factor de Diggle. Radios h cortos resaltan focos puntuales; radios largos dibujan el gradiente regional.",
    plainTranslation:
      "Imagine reemplazar cada punto por una pequeña colina de anchura h km: donde se superponen muchas colinas la densidad (ev/km² o × CSR) sube con suavidad sin cortes bruscos de celda.",
    variables: [
      { symbol: "u", meaning: "Centro de cada píxel de evaluación de 5 × 5 km dentro de W." },
      { symbol: "\\mathbf{s}_i, n", meaning: "Ubicación del evento observado i y tamaño total de la muestra." },
      { symbol: "h", meaning: "Ancho de banda gaussiano evaluado en 15, 25, 40 y 60 km." },
      { symbol: "K_h", meaning: "Núcleo gaussiano isotrópico normalizado bidimensional con desviación h." },
      { symbol: "e_h(\\mathbf{s}_i)", meaning: "Integral del núcleo dentro de W (factor de corrección de borde de Diggle)." },
      { symbol: "\\hat{\\lambda}_D(u)", meaning: "Intensidad continua estimada en u (eventos/km²)." },
      { symbol: "\\bar{\\lambda}, \\rho(u)", meaning: "Densidad global de W e intensidad relativa continua en múltiplos × CSR." },
    ],
  },
  cap2_nadaraya: {
    label: "Superficie espacial condicional de Nadaraya–Watson (promedio local de marcas)",
    latex:
      "\\hat{m}(u) = \\frac{\\sum_{i=1}^{n} m_i\\,K_h(u - \\mathbf{s}_i)}{\\sum_{i=1}^{n} K_h(u - \\mathbf{s}_i)}, \\qquad h = 25\\,\\text{km}",
    description:
      "A diferencia de KDE (que cuenta cuántas tormentas ocurren por km²), Nadaraya–Watson calcula el valor promedio esperado de lluvia máxima (mm/h), tamaño nuboso (km²) o duración (h) en cada lugar donde ocurren sistemas.",
    plainTranslation:
      "KDE responde dónde llueve más veces; Nadaraya–Watson responde dónde las tormentas, cuando ocurren, alcanzan picos más intensos o mayor duración.",
    variables: [
      { symbol: "u, \\mathbf{s}_i, n", meaning: "Ubicación de evaluación (píxel 5 × 5 km), coordenadas del evento i y total de eventos." },
      { symbol: "m_i", meaning: "Valor de la marca física del evento i (max_pp [mm/h], area_tb [km²] o duración [h])." },
      { symbol: "K_h, h", meaning: "Núcleo gaussiano espacial con ancho de banda h = 25 km." },
      { symbol: "\\hat{m}(u)", meaning: "Esperanza condicional local suavizada de la marca física en el punto u." },
    ],
  },
  cap2_ppm: {
    label: "Modelo paramétrico de Poisson log-lineal (cuadratura de Berman–Turner 10 × 10 km)",
    latex:
      "\\log \\lambda(u) = \\alpha + \\sum_{p=1}^{P} \\beta_p Z_p(u) \\quad \\Longleftrightarrow \\quad \\lambda(u) = e^{\\alpha}\\prod_{p=1}^{P} e^{\\beta_p Z_p(u)}",
    description:
      "Ajusta una ecuación predictiva en celdas de 10 × 10 km (= 100 km²) para cuantificar cómo cambia la densidad de tormentas hacia el Este, el Norte y al alejarse de la línea de costa.",
    plainTranslation:
      "Cada factor exp(β_p) multiplica la densidad basal: si vale 0,74 para la distancia a la costa, la frecuencia esperada cae un 26 % por cada 100 km hacia el interior.",
    variables: [
      { symbol: "u, \\lambda(u)", meaning: "Ubicación en W e intensidad predicha del modelo log-lineal (eventos/km²)." },
      { symbol: "\\alpha, e^{\\alpha}", meaning: "Intercepto logarítmico e intensidad basal en el origen centrado (eventos/km²)." },
      { symbol: "Z_p(u), P", meaning: "p-ésima covariable espacial o geográfica en u y número total de predictores." },
      { symbol: "\\beta_p, e^{\\beta_p}", meaning: "Pendiente log-lineal y razón multiplicativa de intensidad por incremento unitario de Z_p." },
      { symbol: "\\text{AIC}", meaning: "Criterio de información de Akaike para comparar bondad de ajuste y parsimonia." },
    ],
  },
  cap3_nn: {
    label: "Análisis de vecino más cercano (NN), TLC, corrección de Donnelly y Monte Carlo CSR",
    latex:
      "E[d_1]_{\\text{Don}} = \\frac{1}{2\\sqrt{\\lambda}} + \\left(0{,}0514 + \\frac{0{,}041}{\\sqrt{n}}\\right)\\frac{P(W)}{n}, \\qquad R = \\frac{\\bar{d}_1}{E[d_1]}, \\qquad z = \\frac{\\bar{d}_1 - E[d_1]}{\\mathrm{SE}}",
    description:
      "Compara la distancia promedio real al vecino más próximo frente a lo esperado bajo puro azar. Clark–Evans ya usa el Teorema del Límite Central (curva normal); Donnelly solo corrige el sesgo del perímetro de borde P(W), validado también con simulación Monte Carlo directa y bootstrap 1D sobre {d_{i,(1)}}.",
    plainTranslation:
      "R < 1 y z < −1,65 demuestran que las tormentas nacen más juntas de lo normal bajo azar; no se aplica bootstrap remuestreando coordenadas porque los puntos repetidos crearían falsas distancias iguales a 0 km.",
    variables: [
      { symbol: "\\bar{d}_1, E[d_1]", meaning: "Distancia media observada al primer vecino (km) y esperanza bajo CSR (km)." },
      { symbol: "\\lambda, n", meaning: "Intensidad media global n / |W| (eventos/km²) y tamaño muestral." },
      { symbol: "P(W)", meaning: "Perímetro formal de la ventana W (2.189,80 km)." },
      { symbol: "\\mathrm{SE}", meaning: "Error estándar teórico bajo CSR (fórmula de Donnelly) o desviación empírica Monte Carlo." },
      { symbol: "R, z, p_{\\text{MC}}", meaning: "Razón de Clark–Evans (R < 1 agrupado), puntaje normal TLC y valor p empírico CSR." },
    ],
  },
  cap3_ann: {
    label: "Vecino más cercano multi-orden (ANN para k = 1..20)",
    latex:
      "\\bar{d}_k = \\frac{1}{n}\\sum_{i=1}^{n} d_{i,(k)}, \\qquad E[d_k]_{\\text{CSR}} = \\frac{\\Gamma(k + 1/2)}{(k-1)!\\sqrt{\\pi\\,\\lambda}}",
    description:
      "Amplía la prueba del primer vecino mirando desde el vecino 1 hasta el vecino 20 más próximo para verificar hasta qué tamaño de vecindario persiste la concentración espacial.",
    plainTranslation:
      "Si la razón observada/CSR sigue debajo de 1,0 hasta k = 20, el agrupamiento involucra grupos de decenas de sistemas y no solo parejas aisladas.",
    variables: [
      { symbol: "k, n", meaning: "Orden del vecino evaluado (1 a 20) y número total de eventos." },
      { symbol: "d_{i,(k)}, \\bar{d}_k", meaning: "Distancia al k-ésimo vecino del evento i y promedio global (km)." },
      { symbol: "\\Gamma(\\cdot), \\lambda", meaning: "Función Gamma matemática e intensidad global n / |W| (eventos/km²)." },
      { symbol: "E[d_k]_{\\text{CSR}}", meaning: "Distancia media teórica esperada al k-ésimo vecino bajo aleatoriedad completa (km)." },
    ],
  },
  cap3_kl: {
    label: "Función K de Ripley y transformación estabilizada L(r) − r",
    latex:
      "\\hat{K}(r) = \\frac{|W|}{n(n-1)}\\sum_{i=1}^{n}\\sum_{j\\ne i} w_{ij}\\,\\mathbf{1}\\{\\|\\mathbf{s}_i-\\mathbf{s}_j\\|_2 \\le r\\}, \\qquad L(r) - r = \\sqrt{\\frac{\\hat{K}(r)}{\\pi}} - r",
    description:
      "Cuenta pares acumulados a menos de r kilómetros tras compensar los bordes, graficando las 99 trayectorias simuladas CSR (banda oscura), su mediana en cyan y la curva observada en rojo junto al patrón de puntos.",
    plainTranslation:
      "Cuando la curva roja L(d) − d sube por encima de cero y sale de la nube negra de simulaciones, existen significativamente más vecinos dentro de ese radio que los producidos por puro azar.",
    variables: [
      { symbol: "r, r_{\\max}", meaning: "Radio de vecindad (km) y alcance radial máximo en el análisis de sensibilidad." },
      { symbol: "|W|, n", meaning: "Área de la ventana formal (296.021,12 km²) y tamaño muestral." },
      { symbol: "\\mathbf{s}_i, \\mathbf{s}_j", meaning: "Coordenadas de cada par distinto de eventos evaluados." },
      { symbol: "w_{ij}", meaning: "Peso de corrección geométrica de borde para el par (i, j)." },
      { symbol: "\\mathbf{1}\\{\\cdot\\}", meaning: "Función indicadora (vale 1 si la distancia entre i y j es ≤ r; 0 si no)." },
      { symbol: "\\hat{K}(r), L(r) - r", meaning: "Función acumulada de Ripley (km²) y su versión linealizada centrada en 0 (km)." },
    ],
  },
  cap3_gf: {
    label: "Funciones G(d) (vecino más próximo) y F(d) (espacio vacío) frente a CSR",
    latex:
      "\\hat{G}(d) = \\frac{1}{n}\\sum_{i=1}^{n}\\mathbf{1}\\{d_{i,(1)} \\le d\\}, \\qquad F_{\\text{CSR}}(d) = 1 - \\exp\\!\\left(-\\lambda \\pi d^2\\right)",
    description:
      "Representación dual estilo mentor sobre soporte adaptativo desde d = 0 km: G(d) mide cercanía directa entre tormentas y F(d) mide cuán vacíos quedan los claros entre ellas, comparadas contra 99 simulaciones CSR.",
    plainTranslation:
      "En un patrón agrupado ocurren dos cosas a la vez: G(d) sube más rápido que la línea cyan (vecinos pegados) y F(d) sube más lento por debajo (espacios despejados amplios).",
    variables: [
      { symbol: "d, n", meaning: "Distancia umbral (km) sobre soporte adaptativo y total de eventos en la muestra." },
      { symbol: "d_{i,(1)}", meaning: "Distancia del evento i a su primer vecino más cercano (km)." },
      { symbol: "\\mathbf{1}\\{\\cdot\\}", meaning: "Indicadora (1 si d_{i,(1)} ≤ d, 0 en caso contrario)." },
      { symbol: "\\lambda", meaning: "Intensidad global media n / |W| (eventos/km²)." },
      { symbol: "\\hat{G}(d), F_{\\text{CSR}}(d)", meaning: "Distribución acumulada evento–evento y función teórica de espacio vacío bajo CSR." },
    ],
  },
  cap4_dbscan: {
    label: "Agrupamiento por densidad DBSCAN y sensibilidad (ε, minPts)",
    latex:
      "N_{\\varepsilon}(p) = \\left\\{q \\in \\mathcal{P} : \\|p - q\\|_2 \\le \\varepsilon\\right\\}, \\qquad |N_{\\varepsilon}(p)| \\ge \\text{minPts}",
    description:
      "Detecta agrupamientos espaciales continuos conectando puntos cuyo círculo de radio ε contiene al menos minPts eventos, dejando los puntos solitarios como ruido (−1). La curva k-dist y las 24 combinaciones permiten elegir la escala adecuada.",
    plainTranslation:
      "Si un evento junta al menos minPts vecinos dentro de ε km, forma núcleo y encadena a los núcleos contiguos en un mismo corredor; los puntos aislados quedan marcados en gris como ruido.",
    variables: [
      { symbol: "p, q, \\mathcal{P}", meaning: "Punto focal p, evento vecino q y conjunto total de coordenadas en EPSG:9377." },
      { symbol: "N_{\\varepsilon}(p)", meaning: "Vecindad métrica cerrada de radio ε alrededor de p." },
      { symbol: "\\varepsilon", meaning: "Radio métrico de vecindad en kilómetros (EPSG:9377)." },
      { symbol: "\\text{minPts}", meaning: "Densidad mínima de puntos (min_samples) requerida para formar un núcleo." },
      { symbol: "\\text{ARI}", meaning: "Índice de Rand ajustado respecto a la configuración de referencia." },
    ],
  },
  cap5_ward: {
    label: "Clustering jerárquico de Ward y sensibilidad de método de enlace (cofenética)",
    latex:
      "z_{ij} = \\frac{x_{ij} - \\bar{x}_j}{s_j}, \\qquad \\Delta \\text{SSE}(A, B) = \\frac{|A|\\,|B|}{|A| + |B|}\\left\\|\\bar{\\mathbf{z}}_A - \\bar{\\mathbf{z}}_B\\right\\|_2^2",
    description:
      "Primero convierte ubicación, lluvia, área y duración a escala estándar z; luego compara reglas de árbol jerárquico mediante correlación cofenética para elegir Ward y cortar en K = 4 regímenes bien balanceados.",
    plainTranslation:
      "Estandarizar evita que variables con números gigantes (área en miles de km²) opaquen a la lluvia (decenas de mm/h); Ward une los grupos buscando que cada nuevo conglomerado pierda la menor homogeneidad posible.",
    variables: [
      { symbol: "x_{ij}, \\bar{x}_j, s_j", meaning: "Valor original, media y desviación estándar de la variable j en el evento i." },
      { symbol: "z_{ij}", meaning: "Coordenada o marca física estandarizada del evento i (adimensional)." },
      { symbol: "A, B, |A|, |B|", meaning: "Pares de clústeres candidatos a fusionarse y sus tamaños." },
      { symbol: "\\bar{\\mathbf{z}}_A, \\bar{\\mathbf{z}}_B", meaning: "Centroides estandarizados de los clústeres A y B." },
      { symbol: "\\Delta \\text{SSE}", meaning: "Incremento mínimo de suma de errores cuadráticos al unir A y B." },
      { symbol: "r_{\\text{coph}}", meaning: "Correlación cofenética entre distancias originales y árbol del dendrograma." },
    ],
  },
  cap5_kmeans: {
    label: "Partición K-Means: método del codo (WCSS) y Silhouette",
    latex:
      "\\text{WCSS}(K) = \\sum_{k=1}^{K} \\sum_{i \\in C_k} \\|\\mathbf{z}_i - \\boldsymbol{\\mu}_k\\|_2^2, \\qquad s(i) = \\frac{b(i) - a(i)}{\\max\\{a(i),\\, b(i)\\}}",
    description:
      "Organiza los eventos alrededor de K centroides ajustados iterativamente hasta minimizar la dispersión interna (WCSS). Barrer K = 2..10 ayuda a localizar el codo y validar la separación mediante Silhouette.",
    plainTranslation:
      "Cada punto se asigna al centroide más parecido y los centroides se recalculan en bucle hasta estabilizarse; cuando el descenso de WCSS se vuelve suave, añadir más grupos aporta poca información nueva.",
    variables: [
      { symbol: "K, C_k", meaning: "Número de grupos y conjunto de eventos asignados al clúster k." },
      { symbol: "\\mathbf{z}_i, \\boldsymbol{\\mu}_k", meaning: "Vector estandarizado del evento i y centroide multivariado del grupo k." },
      { symbol: "\\text{WCSS}(K)", meaning: "Inercia o suma total de distancias cuadradas dentro de los K clústeres." },
      { symbol: "a(i), b(i)", meaning: "Distancia media al propio grupo y al grupo vecino más cercano para el evento i." },
      { symbol: "s(i)", meaning: "Coeficiente Silhouette individual ∈ [−1, 1]." },
    ],
  },
  cap5_regionalization: {
    label: "Regionalización con restricción espacial (KNN) y sensibilidad de vecindad k",
    latex:
      "\\min_{(A, B) \\in E_{\\text{KNN}(k)}} \\Delta\\text{SSE}_{\\text{marcas}}(A, B), \\qquad \\bar{R}_s = \\frac{1}{K}\\sum_{c=1}^{K} R_s(C_c)",
    description:
      "Compara el agrupamiento libre sobre atributos físicos frente a una regionalización que solo permite fusionar vecinos contiguos en el grafo espacial KNN(k), evaluando k = 8, 15 y 25 vecinos.",
    plainTranslation:
      "Exigir vecindad espacial KNN logra regiones geográficamente compactas y conectadas en el mapa (R̄_s mucho menor), aceptando una leve cesión en pureza estadística sobre las marcas.",
    variables: [
      { symbol: "A, B", meaning: "Regiones contiguas candidatas a fusión dentro del grafo espacial." },
      { symbol: "E_{\\text{KNN}(k)}", meaning: "Matriz dispersa de conectividad entre los k vecinos espaciales más próximos." },
      { symbol: "\\Delta\\text{SSE}_{\\text{marcas}}", meaning: "Costo de fusión evaluado únicamente sobre las marcas físicas." },
      { symbol: "K, C_c, R_s(C_c)", meaning: "Número de regiones, región c y su radio de dispersión espacial (km)." },
      { symbol: "\\bar{R}_s", meaning: "Dispersión espacial media intrarregión (km); menor valor implica regiones más compactas." },
    ],
  },
  cap6_ols: {
    label: "Regresión lineal Gaussiana (OLS) con enlace identidad y diagnóstico VIF",
    latex:
      "\\hat{y}_i = \\hat{\\beta}_0 + \\sum_{j=1}^{p}\\hat{\\beta}_j Z_{ij}, \\qquad \\mathrm{VIF}_j = \\frac{1}{1 - R^2_j}",
    description:
      "Ajusta por mínimos cuadrados la intensidad transformada log(Y + 1) en función de área y geografía, midiendo la independencia entre covariables con VIF.",
    plainTranslation:
      "Cada coeficiente β_j suma o resta directamente unidades a la respuesta; si VIF_j < 5, las covariables no se confunden entre sí.",
    variables: [
      { symbol: "\\hat{y}_i", meaning: "Valor predicho para la celda i en la escala de la respuesta activa." },
      { symbol: "Z_{ij}, \\hat{\\beta}_j", meaning: "Predictor estandarizado j y pendiente estimada por mínimos cuadrados." },
      { symbol: "\\mathrm{VIF}_j", meaning: "Factor de inflación de varianza del predictor j (valores < 5 indican baja colinealidad)." },
    ],
  },
  cap7_logit_odds: {
    label: "Regresión Logística Binomial: enlace Logit, Odds Ratio e IC 95 %",
    latex:
      "\\ln\\left(\\frac{p_i}{1 - p_i}\\right) = \\eta_i = \\beta_0 + \\sum_{j=1}^{p}\\beta_j Z_{ij}, \\qquad \\mathrm{OR}_j = e^{\\hat{\\beta}_j}",
    description:
      "Estima la probabilidad de ocurrencia binaria garantizando resultados entre 0 y 1 mediante la función sigmoide y cuantifica cambios relativos mediante Odds Ratios.",
    plainTranslation:
      "Un Odds Ratio mayor que 1 multiplica las probabilidades relativas de que ocurra el evento; uno menor que 1 las reduce.",
    variables: [
      { symbol: "p_i", meaning: "Probabilidad estimada P(Y_i = 1 | Z_i) en la celda o evento i." },
      { symbol: "\\eta_i", meaning: "Predictor lineal en escala de log-odds." },
      { symbol: "\\mathrm{OR}_j = e^{\\hat{\\beta}_j}", meaning: "Razón de momios por incremento unitario en el predictor j." },
    ],
  },
  cap7_roc_pseudor2: {
    label: "Discriminación ROC–AUC, Youden J y Pseudo-R² (McFadden y Nagelkerke)",
    latex:
      "J(\\tau) = \\mathrm{TPR}(\\tau) - \\mathrm{FPR}(\\tau), \\qquad R^2_{\\mathrm{McF}} = 1 - \\frac{\\ell}{\\ell_0}",
    description:
      "Evalúa la capacidad de separar positivos y negativos en todos los umbrales τ posibles y la mejora de verosimilitud frente al modelo nulo.",
    plainTranslation:
      "Cuanto mayor sea el AUC hacia 1,0 y mayor el Pseudo-R², mejor distingue el modelo entre celdas activas e inactivas.",
    variables: [
      { symbol: "\\tau", meaning: "Umbral de probabilidad para decidir clase positiva (Ŷ = 1 si p̂ ≥ τ)." },
      { symbol: "\\mathrm{TPR}, \\mathrm{FPR}", meaning: "Tasa de verdaderos positivos (sensibilidad) y de falsos positivos (1 − especificidad)." },
      { symbol: "\\ell, \\ell_0", meaning: "Log-verosimilitud del modelo ajustado y del modelo nulo sin covariables." },
    ],
  },
  cap8_poisson_link: {
    label: "Regresión de Poisson con offset de área log(A_i) y Razón de Tasas (IRR)",
    latex:
      "\\ln(\\mu_i) = \\ln(A_i) + \\beta_0 + \\sum_{j=1}^{p}\\beta_j Z_{ij}, \\qquad \\mathrm{IRR}_j = e^{\\hat{\\beta}_j}",
    description:
      "Modela conteos enteros positivos corrigiendo el distinto tamaño de las celdas recortadas de borde mediante el offset log(A_i) con coeficiente fijado en 1.",
    plainTranslation:
      "Garantiza predicciones siempre mayores que cero y permite comparar tasas por km² de forma justa en toda la ventana W.",
    variables: [
      { symbol: "\\mu_i", meaning: "Conteo medio esperado de tormentas en la celda i." },
      { symbol: "\\ln(A_i)", meaning: "Offset de exposición geográfica (logaritmo del área real de celda en km²)." },
      { symbol: "\\mathrm{IRR}_j = e^{\\hat{\\beta}_j}", meaning: "Factor multiplicativo sobre la tasa esperada por +1 unidad en Z_j." },
    ],
  },
  cap8_overdispersion: {
    label: "Diagnóstico de sobredispersión en Poisson (Pearson χ² / gl y Cameron–Trivedi)",
    latex:
      "\\hat{\\phi} = \\frac{\\chi^2_{\\mathrm{Pearson}}}{n - p} = \\frac{1}{n - p}\\sum_{i=1}^{n}\\frac{(y_i - \\hat{\\mu}_i)^2}{\\hat{\\mu}_i}",
    description:
      "Comprueba el supuesto de equidispersión Var(Y) = μ. Valores sustancialmente mayores que 1 demuestran sobredispersión.",
    plainTranslation:
      "Si φ̂ supera claramente 1,0, la varianza real excede la media y los errores estándar de Poisson resultan demasiado estrechos.",
    variables: [
      { symbol: "\\hat{\\phi}", meaning: "Factor de dispersión estimado (1,0 bajo Poisson estricto)." },
      { symbol: "y_i, \\hat{\\mu}_i", meaning: "Conteo observado y valor ajustado por el modelo de Poisson." },
      { symbol: "n - p", meaning: "Grados de libertad residuales." },
    ],
  },
  cap9_negbin: {
    label: "Regresión Binomial Negativa NB2 (α y θ = 1/α) y prueba LR frente a Poisson",
    latex:
      "\\mathrm{Var}(Y_i) = \\mu_i + \\alpha\\,\\mu_i^2 = \\mu_i + \\frac{\\mu_i^2}{\\theta}, \\qquad \\mathrm{LR} = 2(\\ell_{\\mathrm{NB}} - \\ell_{\\mathrm{Pois}})",
    description:
      "Relaja la igualdad media–varianza mediante el parámetro de dispersión α estimado por máxima verosimilitud.",
    plainTranslation:
      "La parábola μ + α·μ² absorbe la variabilidad extra entre focos convectivos y corrige los intervalos de confianza de cada covariable.",
    variables: [
      { symbol: "\\alpha, \\theta", meaning: "Parámetro de sobredispersión α y su recíproco θ = 1/α." },
      { symbol: "\\ell_{\\mathrm{NB}}, \\ell_{\\mathrm{Pois}}", meaning: "Log-verosimilitudes comparadas en la prueba de razón de verosimilitudes." },
    ],
  },
  cap10_zi_mixture: {
    label: "Mezcla Zero-Inflated (ZIP y ZINB): parte binaria π_i y parte de conteo μ_i",
    latex:
      "P(Y_i = 0) = \\pi_i + (1 - \\pi_i)P_{\\mathrm{conteo}}(0 \\mid \\mu_i), \\qquad \\mathbb{E}[Y_i] = (1 - \\pi_i)\\mu_i",
    description:
      "Distingue las celdas estructuralmente inactivas (probabilidad logística π_i) de las celdas activas gobernadas por Poisson o Binomial Negativa.",
    plainTranslation:
      "Explica por qué tantas celdas tienen cero eventos extremos sin distorsionar la tasa de los corredores convectivos.",
    variables: [
      { symbol: "\\pi_i", meaning: "Probabilidad logística de pertenecer al grupo «siempre cero»." },
      { symbol: "\\mu_i", meaning: "Conteo esperado condicional si la celda no es siempre cero." },
      { symbol: "P_{\\mathrm{conteo}}(0\\mid\\mu_i)", meaning: "Probabilidad de obtener cero por azar dentro del proceso de conteo." },
    ],
  },
  cap11_gadf: {
    label: "Cobertura areal de máscaras poligonales (geometry) y ajuste GADF / ADCM",
    latex:
      "C_i = \\frac{1}{A_i}\\sum_{m \\in \\mathcal{M}} \\mathrm{Area}(G_m \\cap U_i), \\qquad \\mathrm{GADF} = 1 - \\frac{\\sum_{c=1}^{K}\\sum_{i \\in C_c}|y_i - \\tilde{y}_c|}{\\sum_{i=1}^{n}|y_i - \\tilde{y}|}",
    description:
      "Superpone las máscaras poligonales reales G_m sobre la unidad territorial U_i para obtener cobertura intensiva comparable C_i y evalúa la homogeneidad interna de las K clases cromáticas (GADF → 1).",
    plainTranslation:
      "Medimos qué fracción del área de cada celda o departamento quedó cubierta por cada polígono convectivo (columna geometry) y evaluamos qué clasificador agrupa valores más parecidos en cada intervalo.",
    variables: [
      { symbol: "G_m, U_i", meaning: "Polígono real de la máscara convectiva m (geometry) y polígono territorial i (área A_i en km²)." },
      { symbol: "C_i", meaning: "Cobertura areal equivalente adimensional (intensiva): suma de intersecciones normalizada por A_i." },
      { symbol: "\\tilde{y}_c, \\tilde{y}", meaning: "Mediana dentro de la clase c y mediana global del dominio." },
      { symbol: "\\mathrm{GADF}", meaning: "Bondad de ajuste de desviación absoluta ∈ [0, 1] (mayor = mejor clasificación)." },
    ],
  },
  cap20_ols: {
    label: "Regresión lineal Gaussiana areal (OLS · geometry) y colinealidad VIF",
    latex:
      "\\hat{y}_i = \\hat{\\beta}_0 + \\sum_{j=1}^{p}\\hat{\\beta}_j Z_{ij}, \\qquad y_i \\in \\{\\ln(C_i + 1),\\; C_i,\\; \\overline{PP}_{i}\\}, \\qquad \\mathrm{VIF}_j = \\frac{1}{1 - R^2_j}",
    description:
      "Ajusta por mínimos cuadrados las métricas areales derivadas de máscaras poligonales geometry sobre covariables geográficas estandarizadas y verifica independencia mediante VIF.",
    plainTranslation:
      "Cada coeficiente suma o resta directamente unidades a la cobertura poligonal (o su logaritmo) en la celda; un VIF < 5 confirma que los predictores geográficos no están redundantes entre sí.",
    variables: [
      { symbol: "C_i", meaning: "Cobertura areal equivalente de máscaras poligonales (geometry) en la celda i." },
      { symbol: "Z_{ij}, \\hat{\\beta}_j", meaning: "Covariable geográfica estandarizada j y pendiente lineal OLS estimada." },
      { symbol: "\\mathrm{VIF}_j", meaning: "Factor de inflación de varianza del predictor j (< 5 indica baja colinealidad)." },
    ],
  },
  cap20_logit_odds: {
    label: "Regresión Logística Binomial areal (geometry): enlace Logit y Odds Ratios",
    latex:
      "\\ln\\left(\\frac{p_i}{1 - p_i}\\right) = \\eta_i = \\beta_0 + \\sum_{j=1}^{p}\\beta_j Z_{ij}, \\qquad \\mathrm{OR}_j = e^{\\hat{\\beta}_j}",
    description:
      "Estima la probabilidad binaria de superar umbrales areales de cobertura poligonal (C_i ≥ mediana, exposición P90 ≥ Q75) o severidad por polígono individual (max_pp ≥ 10 mm/h).",
    plainTranslation:
      "Convierte predictores geográficos o geométricos del polígono en probabilidades entre 0 y 1 y mide mediante Odds Ratios cuánto cambian las chances relativas.",
    variables: [
      { symbol: "p_i", meaning: "Probabilidad estimada P(Y_i = 1 | Z_i) sobre celda areal o máscara poligonal i." },
      { symbol: "\\eta_i", meaning: "Predictor lineal en escala de log-odds." },
      { symbol: "\\mathrm{OR}_j = e^{\\hat{\\beta}_j}", meaning: "Razón de momios por incremento unitario en Z_j." },
    ],
  },
  cap20_roc_pseudor2: {
    label: "Discriminación ROC–AUC areal, índice de Youden J y Pseudo-R²",
    latex:
      "J(\\tau) = \\mathrm{TPR}(\\tau) - \\mathrm{FPR}(\\tau), \\qquad R^2_{\\mathrm{McF}} = 1 - \\frac{\\ell}{\\ell_0}",
    description:
      "Cuantifica la capacidad del modelo Logit areal para discriminar celdas o polígonos positivos a lo largo de todos los umbrales τ y la ganancia de verosimilitud frente al modelo nulo.",
    plainTranslation:
      "Un AUC cercano a 1,0 indica separación sólida entre territorios o polígonos de alta y baja severidad bajo validación cruzada.",
    variables: [
      { symbol: "\\tau", meaning: "Umbral operativo de probabilidad (Ŷ = 1 si p̂ ≥ τ)." },
      { symbol: "\\mathrm{TPR}, \\mathrm{FPR}", meaning: "Sensibilidad y tasa de falsas alarmas." },
      { symbol: "\\ell, \\ell_0", meaning: "Log-verosimilitud del modelo completo y del modelo nulo." },
    ],
  },
  cap20_poisson_link: {
    label: "Regresión de Poisson areal con offset log(A_i) sobre máscaras (geometry)",
    latex:
      "\\ln(\\mu_i) = \\ln(A_i) + \\beta_0 + \\sum_{j=1}^{p}\\beta_j Z_{ij}, \\qquad \\mathrm{IRR}_j = e^{\\hat{\\beta}_j}",
    description:
      "Modela las intersecciones enteras de máscaras poligonales M_i (mask_hits) y la excedencia discreta extrema E_i^(P90) controlando por el área efectiva A_i de cada celda en W.",
    plainTranslation:
      "El enlace logarítmico impide conteos negativos y el offset ln(A_i) normaliza por tamaño de celda para comparar tasas por km² de forma justa.",
    variables: [
      { symbol: "\\mu_i", meaning: "Conteo medio esperado (intersecciones de máscaras o excedencia P90) en la celda i." },
      { symbol: "\\ln(A_i)", meaning: "Offset espacial de exposición (logaritmo del área real de celda en km²)." },
      { symbol: "\\mathrm{IRR}_j = e^{\\hat{\\beta}_j}", meaning: "Factor multiplicativo sobre la tasa areal esperada por +1 unidad en Z_j." },
    ],
  },
  cap20_overdispersion: {
    label: "Diagnóstico de sobredispersión areal en Poisson (φ̂ = χ² / gl)",
    latex:
      "\\hat{\\phi} = \\frac{\\chi^2_{\\mathrm{Pearson}}}{n - p} = \\frac{1}{n - p}\\sum_{i=1}^{n}\\frac{(y_i - \\hat{\\mu}_i)^2}{\\hat{\\mu}_i}",
    description:
      "Evalúa si la dispersión empírica de intersecciones o excedencias de máscaras poligonales supera el límite equidisperso Var(Y) = μ.",
    plainTranslation:
      "Valores de φ̂ mucho mayores que 1 demuestran que las máscaras se solapan con variabilidad extra que Poisson por sí solo no absorbe.",
    variables: [
      { symbol: "\\hat{\\phi}", meaning: "Estadístico de dispersión de Pearson (1,0 bajo equidispersión estricta)." },
      { symbol: "y_i, \\hat{\\mu}_i", meaning: "Conteo areal observado (mask_hits o excedencia_p90) y esperanza ajustada." },
    ],
  },
  cap20_negbin: {
    label: "Binomial Negativa NB2 areal (α, θ = 1/α) sobre máscaras poligonales",
    latex:
      "\\mathrm{Var}(Y_i) = \\mu_i + \\alpha\\,\\mu_i^2 = \\mu_i + \\frac{\\mu_i^2}{\\theta}, \\qquad \\mathrm{LR} = 2(\\ell_{\\mathrm{NB}} - \\ell_{\\mathrm{Pois}})",
    description:
      "Captura la heterogeneidad extra en conteos y excedencias de máscaras poligonales mediante el término cuadrático αμ² y corrige la subestimación de errores estándar de Poisson.",
    plainTranslation:
      "Al permitir que la varianza crezca más rápido que la media, NB2 evita intervalos de confianza artificialmente estrechos sobre los gradientes territoriales.",
    variables: [
      { symbol: "\\alpha, \\theta", meaning: "Parámetro de sobredispersión cuadrática α y su inverso θ = 1/α." },
      { symbol: "\\ell_{\\mathrm{NB}}, \\ell_{\\mathrm{Pois}}", meaning: "Log-verosimilitudes comparadas en la prueba LR." },
    ],
  },
  cap20_zi_mixture: {
    label: "Mezcla Zero-Inflated areal (ZIP y ZINB) sobre excedencias de máscaras",
    latex:
      "P(E_i = 0) = \\pi_i + (1 - \\pi_i)P_{\\mathrm{conteo}}(0 \\mid \\mu_i), \\qquad \\mathbb{E}[E_i] = (1 - \\pi_i)\\mu_i",
    description:
      "Combina un proceso Logit para celdas estructuralmente por debajo del umbral basal (excedencia E_i = 0) con un proceso condicional Poisson o NB2 para la magnitud positiva.",
    plainTranslation:
      "Como toda celda cruza alguna máscara bruta, analizamos la excedencia discreta sobre el nivel basal para separar zonas sin superávit convectivo de los núcleos activos.",
    variables: [
      { symbol: "E_i", meaning: "Excedencia entera discreta sobre el umbral basal (mediana P90 o cuartil Q25)." },
      { symbol: "\\pi_i", meaning: "Probabilidad logística de pertenecer al régimen sin excedencia estructural." },
      { symbol: "\\mu_i", meaning: "Magnitud esperada de excedencia en el régimen activo." },
    ],
  },
  cap12_weights_moran: {
    label: "Matriz estandarizada W, rezago espacial Wy e Índice global I de Moran",
    latex:
      "w_{ij}^* = \\frac{w_{ij}}{\\sum_{k}w_{ik}}, \\qquad (Wy)_i = \\sum_{j=1}^{n} w_{ij}^* y_j, \\qquad I = \\frac{n}{S_0}\\frac{\\sum_i\\sum_j w_{ij}^*(y_i - \\bar{y})(y_j - \\bar{y})}{\\sum_i (y_i - \\bar{y})^2}",
    description:
      "Cuantifica la interacción vecinal mediante pesos estandarizados por filas y contrasta la autocorrelación espacial global frente a permutaciones aleatorias.",
    plainTranslation:
      "El rezago Wy es simplemente el promedio de los vecinos alrededor de cada celda; Moran I mide la correlación entre cada celda y ese promedio vecinal.",
    variables: [
      { symbol: "w_{ij}^*", meaning: "Peso espacial estandarizado por fila entre unidades i y j (∑_j w*_{ij} = 1)." },
      { symbol: "(Wy)_i", meaning: "Promedio ponderado de la variable en el vecindario inmediato de i." },
      { symbol: "S_0", meaning: "Suma total de pesos ∑_i ∑_j w*_{ij} (= n si no hay islas)." },
      { symbol: "I", meaning: "Índice global de Moran (> 0 agrupación espacial, ≈ −1/(n−1) aleatoriedad)." },
    ],
  },
  cap13_lisa_gi: {
    label: "Indicadores Locales de Asociación Espacial LISA (I_i de Moran) y control FDR",
    latex:
      "I_i = z_i\\sum_{j=1}^{n}w_{ij}^* z_j, \\qquad \\sum_{i=1}^n I_i = S_0 \\, I, \\qquad p_{(k)} \\le \\frac{k}{n}\\alpha_{\\mathrm{FDR}}",
    description:
      "Descompone la asociación espacial global unidad por unidad en núcleos cálidos (HH), núcleos fríos (LL) y atípicos espaciales (HL/LH), filtrando falsos descubrimientos mediante Benjamini–Hochberg (FDR) y Bonferroni.",
    plainTranslation:
      "LISA multiplica qué tan alta es una celda (z_i) por qué tan altos son sus vecinos (Wz_i). Valores positivos altos definen núcleos consistentes (HH o LL); valores negativos señalan excepciones frente al vecindario (HL o LH); y la corrección FDR filtra coincidencias debidas al azar múltiple.",
    variables: [
      { symbol: "z_i", meaning: "Valor estandarizado (y_i − ȳ)/s en la celda o departamento i." },
      { symbol: "I_i", meaning: "Contribución local al I global: positiva en HH/LL, negativa en HL/LH." },
      { symbol: "p_{(k)}", meaning: "p-valor ordenado k-ésimo evaluado contra el umbral adaptativo Benjamini–Hochberg (FDR)." },
    ],
  },
  cap14_ols_lm: {
    label: "Diagnósticos de Multiplicadores de Lagrange (Anselin) sobre residuos OLS",
    latex:
      "y = X\\beta + \\varepsilon, \\qquad \\mathrm{LM}_{\\mathrm{Error}} = \\frac{(\\hat{\\varepsilon}^\\top W\\hat{\\varepsilon}/\\hat{\\sigma}^2)^2}{\\mathrm{tr}(W^2 + W^\\top W)}, \\qquad \\mathrm{LM}_{\\mathrm{Lag}} = \\frac{(\\hat{\\varepsilon}^\\top Wy/\\hat{\\sigma}^2)^2}{D_{\\mathrm{Lag}}}",
    description:
      "Contrastan sobre los residuos OLS si la autocorrelación observada proviene de un rezago sustantivo (SAR) o de errores espacialmente correlacionados (SEM).",
    plainTranslation:
      "Después de ajustar la regresión lineal ordinaria, los estadísticos LM preguntan al residuo si lo que quedó pendiente se explica mejor por el vecino (LM-Lag) o por ruido oculto compartido (LM-Error).",
    variables: [
      { symbol: "\\hat{\\varepsilon}", meaning: "Vector de residuos del modelo OLS base sin componente espacial." },
      { symbol: "D_{\\mathrm{Lag}}", meaning: "Factor escalar basado en la varianza de W·Xβ̂ y la traza de W." },
    ],
  },
  cap15_regimes_icc: {
    label: "Heterogeneidad estructural: prueba de Chow e Índice de Correlación Intraclase (ICC)",
    latex:
      "Y_{ij} = \\beta_0 + \\mathbf{X}_{ij}\\boldsymbol{\\beta} + u_j + \\varepsilon_{ij}, \\qquad \\mathrm{ICC} = \\frac{\\sigma_0^2}{\\sigma_0^2 + \\sigma^2}",
    description:
      "Separa efectos fijos y pendientes diferenciadas por régimen (prueba de Chow) frente a modelos jerárquicos donde los departamentos aportan varianza aleatoria σ₀².",
    plainTranslation:
      "El ICC indica qué porcentaje de las diferencias entre celdas proviene realmente de pertenecer a distintos departamentos (σ₀²) frente a variación interna local (σ²).",
    variables: [
      { symbol: "u_j \\sim \\mathcal{N}(0,\\sigma_0^2)", meaning: "Desviación aleatoria del nivel departamental o regional j." },
      { symbol: "\\varepsilon_{ij} \\sim \\mathcal{N}(0,\\sigma^2)", meaning: "Residuo individual de la celda i dentro del grupo j." },
      { symbol: "\\mathrm{ICC}", meaning: "Proporción de la varianza total explicada por la jerarquía territorial." },
    ],
  },
  cap16_gwr_mgwr: {
    label: "Regresión Geográficamente Ponderada (GWR y MGWR) por Mínimos Cuadrados Locales",
    latex:
      "\\hat{\\boldsymbol{\\beta}}(u_i, v_i) = \\big(X^\\top \\mathbf{W}(u_i,v_i) X\\big)^{-1} X^\\top \\mathbf{W}(u_i,v_i) y, \\qquad w_{ij}^{\\mathrm{bisq}} = \\Big[1 - \\Big(\\frac{d_{ij}}{b_k}\\Big)^2\\Big]^2 \\mathbf{1}_{d_{ij} < b_k}",
    description:
      "Estima coeficientes propios β_k(u_i, v_i) en cada celda ponderando vecinos según distancia; MGWR asigna un ancho de banda específico b_k por variable.",
    plainTranslation:
      "En lugar de imponer una sola pendiente para todo el país, GWR calibra una regresión alrededor de cada celda dando mayor peso a los vecinos más próximos dentro del radio o vecindario b_k.",
    variables: [
      { symbol: "(u_i, v_i)", meaning: "Coordenadas proyectadas (km, EPSG:9377) de la celda focal i." },
      { symbol: "\\mathbf{W}(u_i,v_i)", meaning: "Matriz diagonal de pesos espaciales que decaen con la distancia d_{ij}." },
      { symbol: "b_k", meaning: "Ancho de banda óptimo (km o k vecinos) calibrado minimizando AICc." },
    ],
  },
  cap17_sar_impacts: {
    label: "Familia autoregresiva espacial (SAR / SDM / GNS) e impactos LeSage & Pace",
    latex:
      "y = \\rho W y + X\\beta + WX\\theta + u, \\qquad \\frac{\\partial y}{\\partial x_k} = (I - \\rho W)^{-1}(I\\beta_k + W\\theta_k) = S_k(W)",
    description:
      "Unifica OLS, SLX, SAR, SEM, SDM, SDEM, SAC y el modelo general anidado GNS (Manski, débilmente identificado), y descompone la matriz S_k(W) en efecto Directo (diagonal), Indirecto o spillover (fuera de diagonal) y Total.",
    plainTranslation:
      "Cuando hay rezago ρWy, cambiar un predictor en una celda afecta a sus vecinas, a las vecinas de sus vecinas y rebota de regreso por el multiplicador (I − ρW)⁻¹.",
    variables: [
      { symbol: "\\rho, \\lambda", meaning: "Autocorrelación sustantiva en y (ρWy) y en el error (λWu)." },
      { symbol: "\\theta", meaning: "Efecto exógeno de las covariables vecinas WX (spillover local)." },
      { symbol: "S_k(W)", meaning: "Matriz n×n de derivadas parciales: tr(S_k)/n = Directo; Total − Directo = Indirecto." },
    ],
  },
  cap18_car_bym: {
    label: "Especificación condicional CAR, matriz de precisión Q y mezcla Leroux / BYM",
    latex:
      "y_i \\mid y_{-i} \\sim \\mathcal{N}\\!\\Big(X_i\\beta + \\sum_{j}\\phi_{ij}u_j,\\; \\tau^2\\Big), \\qquad Q_{\\mathrm{ICAR}} = D - W, \\qquad Q_{\\mathrm{Leroux}}(\\lambda) = \\lambda(D - W) + (1-\\lambda)I",
    description:
      "Define la dependencia de Markov directamente sobre los vecinos condicionales produciendo una matriz de precisión dispersa Q (inversa de la covarianza).",
    plainTranslation:
      "A diferencia de SAR (que genera una matriz de covarianza llena), CAR solo conecta vecinos directos en la matriz de precisión Q = D − W, y Leroux/BYM mezclan cuánto pesa esa estructura vecinal frente al ruido local independiente.",
    variables: [
      { symbol: "D = \\mathrm{diag}(d_i)", meaning: "Matriz diagonal con el número de vecinos directos de cada celda." },
      { symbol: "Q", meaning: "Matriz de precisión espacial dispersa (Q = Σ⁻¹)." },
      { symbol: "\\lambda \\in [0, 1]", meaning: "Parámetro de mezcla Leroux: 0 = independencia pura IID, 1 = ICAR intrínseco." },
    ],
  },
  cap19_a22_idw: {
    label: "Retención física A2.2 de P_max e interpolación determinística IDW",
    latex:
      "P_{\\max, c, \\phi} = \\frac{1}{N_c}\\sum_{y \\in Y_c} \\mathrm{mean}\\!\\{P_{\\max,k,\\phi} : x^{\\max}_{k,\\phi,r} \\in A_c\\}, \\qquad \\hat{Z}_{\\mathrm{IDW}}(s_0) = \\frac{\\sum_{i=1}^k d_i^{-p} Z(s_i)}{\\sum_{i=1}^k d_i^{-p}}",
    description:
      "Conserva P_max en cada píxel IMERG físico id_xmax sin dividir por empates (Ec. A7–A8 por celda c) y define el interpolador ponderado por inverso de distancia con exponente p y vecindad k.",
    plainTranslation:
      "Cada pico de lluvia max_pp se ancla en su coordenada física real id_xmax antes de promediar por año y entre años activos; luego IDW estima sitios no muestreados dando más peso a los píxeles cercanos según la potencia p.",
    variables: [
      { symbol: "x^{\\max}_{k,\\phi,r}", meaning: "Píxel IMERG donde el sistema k alcanzó su máxima tasa instantánea de lluvia (id_xmax)." },
      { symbol: "N_c", meaning: "Número de años con ocurrencia activa en la celda/píxel c (hasta 20 años)." },
      { symbol: "d_i = \\|s_0 - s_i\\|_2", meaning: "Distancia euclidiana en km (EPSG:9377) entre el punto s_0 y el píxel vecino i." },
      { symbol: "p > 0", meaning: "Exponente de decaimiento por distancia de IDW (valores altos producen superficies más locales)." },
    ],
  },
  cap20_variograma: {
    label: "Semivariograma empírico (Matheron / Cressie) y modelo teórico esférico",
    latex:
      "\\hat{\\gamma}(h) = \\frac{1}{2|N(h)|}\\sum_{(i,j)\\in N(h)}\\!\\big(Z(s_i)-Z(s_j)\\big)^2, \\qquad \\gamma(h) = \\begin{cases} 0, & h = 0 \\\\ C_0 + C_1\\!\\left[\\frac{3h}{2a} - \\frac{1}{2}\\left(\\frac{h}{a}\\right)^3\\right], & 0 < h \\le a \\\\ C_0 + C_1, & h > a \\end{cases}",
    description:
      "Cuantifica la semivarianza promedio en función de la distancia h y ajusta por tramos tres parámetros físicos: pepita C_0 (salto en el origen), meseta parcial C_1 y rango espacial a.",
    plainTranslation:
      "El variograma vale cero a distancia nula, salta a la pepita C_0 apenas h > 0 y crece suavemente hasta estabilizarse en la meseta total C_0 + C_1 cuando h alcanza o supera el rango a.",
    variables: [
      { symbol: "\\hat{\\gamma}(h)", meaning: "Semivariograma empírico de Matheron (mm²/h²) en el intervalo de distancia h." },
      { symbol: "C_0", meaning: "Efecto pepita (discontinuidad en el origen h → 0⁺ por variabilidad subgrilla)." },
      { symbol: "C_1,\\; C_0+C_1", meaning: "Meseta parcial y meseta total (techo de varianza cuando h > a)." },
      { symbol: "a", meaning: "Rango efectivo (km) a partir del cual se alcanza la meseta C_0 + C_1." },
    ],
  },
  cap21_kriging_sk_ok_uk: {
    label: "Sistemas lineales de Kriging (Simple, Ordinario y Universal con deriva F)",
    latex:
      "\\hat{Z}_{\\mathrm{SK}}(s_0) = m + \\sum_{i=1}^k \\lambda_i\\big(Z_i - m\\big), \\qquad \\hat{Z}_{\\mathrm{OK/UK}}(s_0) = \\sum_{i=1}^k \\lambda_i Z_i, \\qquad \\begin{bmatrix} \\Gamma & F \\\\ F^\\top & \\mathbf{0} \\end{bmatrix}\\begin{bmatrix} \\boldsymbol{\\lambda} \\\\ \\boldsymbol{\\nu} \\end{bmatrix} = \\begin{bmatrix} \\boldsymbol{\\gamma}_0 \\\\ \\mathbf{f}_0 \\end{bmatrix}",
    description:
      "Calcula pesos óptimos BLUE λ_i que minimizan la varianza del error σ_K²(s_0) = λ^T γ_0 + f_0^T ν bajo media conocida m (SK), insesgamiento local (OK: F = 1, ∑λ_i = 1) o deriva externa (UK: F^T λ = f_0).",
    plainTranslation:
      "A diferencia de IDW, Kriging usa el variograma ajustado para descontar redundancia entre vecinos agrupados y entrega junto a Ẑ(s_0) la desviación estándar esperada σ_K(s_0).",
    variables: [
      { symbol: "\\Gamma_{ij} = \\gamma(\\|s_i - s_j\\|)", meaning: "Matriz k×k de semivarianzas entre píxeles observados de la vecindad local." },
      { symbol: "\\boldsymbol{\\lambda}", meaning: "Vector de pesos óptimos asignados a los k píxeles vecinos." },
      { symbol: "\\boldsymbol{\\nu},\\; m", meaning: "Multiplicadores de Lagrange ν (insesgamiento OK/UK) y media global conocida m (SK)." },
      { symbol: "\\sigma_K(s_0)", meaning: "Desviación estándar de predicción Kriging (mm/h) en cada celda de destino." },
    ],
  },
  cap22_gp_bayes: {
    label: "Inferencia posterior GP, Cholesky L y Log-Verosimilitud Marginal (LML)",
    latex:
      "\\mu_* = m + K_*^\\top K_y^{-1}(\\mathbf{y}-m), \\quad \\Sigma_* = K_{**} - K_*^\\top K_y^{-1} K_*, \\quad \\log p(\\mathbf{y}|X,\\theta) = -\\tfrac{1}{2}\\mathbf{y}_c^\\top \\boldsymbol{\\alpha} - \\sum_{i=1}^n \\log L_{ii} - \\tfrac{n}{2}\\log(2\\pi)",
    description:
      "Condiciona la distribución a priori de funciones sobre los datos ruidosos K_y = K_f + σ_n² I factorizada vía Cholesky (L L^T = K_y) y calibra los hiperparámetros θ maximizando la LML (ajuste − complejidad).",
    plainTranslation:
      "Un Proceso Gaussiano asigna probabilidad a funciones enteras: el término cuadrático −½ y^T α premia explicar las observaciones, mientras −∑ log L_ii aplica la Navaja de Occam penalizando kernels excesivamente flexibles o ruidosos.",
    variables: [
      { symbol: "L\\;(L L^\\top = K_y)", meaning: "Factor triangular inferior de Cholesky usado para simular f = Lu, resolver α = K_y⁻¹ y_c y evaluar log|K_y| = 2∑log L_ii." },
      { symbol: "k(\\mathbf{x}_i,\\mathbf{x}_j)", meaning: "Kernel de covarianza entre observaciones (RBF, Matérn ν = 0.5/1.5/2.5, RQ, compuesto o ARD)." },
      { symbol: "\\sigma_f^2,\\;\\ell_d,\\;\\sigma_n^2", meaning: "Varianza de señal, escalas de correlación ARD y varianza de ruido observacional (nugget)." },
      { symbol: "\\mu_*,\\;\\sigma_*", meaning: "Media posterior predictiva y desviación estándar bayesiana (mm/h) en cualquier punto nuevo s₀." },
    ],
  },
  cap23_gp_equiv_ext: {
    label: "Equivalencia GP ↔ Kriging y filtros no gaussianos (GPC Bernoulli / LGCP Poisson)",
    latex:
      "C(\\mathbf{h}) = \\sigma^2 - \\gamma(\\mathbf{h}), \\qquad \\hat{p}_{\\mathrm{GPC}}(s_0) = \\sigma\\!\\left(\\frac{\\mu_*}{\\sqrt{1 + \\pi\\sigma_*^2/8}}\\right), \\qquad Y_i \\mid Z_i \\sim \\mathrm{Poisson}\\!\\big(A_i\\exp(\\mathbf{x}_i^\\top\\boldsymbol{\\beta} + Z_i)\\big)",
    description:
      "Formaliza la identidad algebraica entre Kriging y GP bajo media conocida o constante desconocida, y extiende el campo latente Z ~ GP(0, k) vía aproximación de Laplace hacia clasificación binaria (GPC) y conteos espaciales doblemente estocásticos (LGCP).",
    plainTranslation:
      "Con idénticos parámetros, Kriging y GP producen exactamente la misma predicción y varianza; además, conectando el mismo GP latente a un enlace sigmoide (GPC) o exponencial Poisson (LGCP) modelamos eventos extremos y sobre-dispersión areal.",
    variables: [
      { symbol: "C(\\mathbf{h}) = \\sigma^2 - \\gamma(\\mathbf{h})", meaning: "Puente exacto entre función de covarianza GP y semivariograma geoestadístico estacionario." },
      { symbol: "\\hat{p}_{\\mathrm{GPC}}(s_0)", meaning: "Probabilidad posterior probit-corregida de excedencia severa P_max ≥ P75." },
      { symbol: "Z_i \\sim \\mathcal{GP}(0, k)", meaning: "Efecto espacial aleatorio continuo que absorbe la sobredispersión residual no capturada por el Poisson PPM." },
      { symbol: "\\mathrm{NLPD}", meaning: "Log-densidad predictiva negativa promedio en validación cruzada (evalúa calibración completa media + varianza)." },
    ],
  },
} satisfies Record<string, TopicFormulaSpec>;
