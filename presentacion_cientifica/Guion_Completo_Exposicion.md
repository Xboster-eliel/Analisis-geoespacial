# Guion Completo de Exposición Científica

**Presentación:** Análisis Geoespacial de Sistemas Convectivos de Mesoescala en Colombia (2001–2020)  
**Autor:** M.Sc. (c) Eliel de Jesús Segura Pérez — Análisis Geoespacial, Universidad Nacional de Colombia  
**Cobertura:** 55 diapositivas sincronizadas 1:1 con las notas del presentador del archivo PPTX.

## Diapositiva 01/55 — BLOQUE I · PORTADA: Análisis Geoespacial de Sistemas Convectivos de Mesoescala en Colombia (2001–2020)

[1. GUION DE EXPOSICIÓN ORAL]
Bienvenidos a esta sustentación técnica sobre el análisis espacial combinado de Sistemas Convectivos de Mesoescala (MCS) en Colombia entre 2001 y 2020. Presento una arquitectura reproducible que integra patrones puntuales, polígonos de escudo nuboso y superficies continuas de intensidad pluvial máxima.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La portada integra la cartografía temática de los escudos convectivos en el noroccidente suramericano junto con las cifras maestras del inventario: 11,531 trayectorias y 108,484 pasos horarios proyectados en EPSG:9377.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Todo el cálculo métrico opera sobre MAGNA-SIRGAS Origen Nacional (km) dentro de una ventana fija W de 296,021.12 km².

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Observación directa: base satelital horaria de 20 años. Alcance: caracterización estadística espacial multiescala y no predicción sinóptica de tiempo real.

[5. ADVERTENCIAS Y LIMITACIONES]
No se incorporan simulaciones numéricas atmosféricas ni reanálisis ERA5 en los modelos espaciales actuales.

[6. TRANSICIÓN]
Pasemos a contextualizar el problema hidrometeorológico y el vacío metodológico del cambio de soporte.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué estudiar 20 años bajo tres soportes en vez de uno solo? R: Porque reducir un sistema de 32,000 km² a un centroide subestima la exposición en ~2 órdenes de magnitud y altera todos los diagnósticos de dispersión y dependencia.

---

## Diapositiva 02/55 — BLOQUE I · CONTEXTO: La orografía andina y los chorros del Chocó y Caribe generan una brecha crítica de soporte espacial

[1. GUION DE EXPOSICIÓN ORAL]
La convección en Colombia obedece a acoplamientos entre humedad oceánica y relieve andino. El problema central que atacamos no es solo meteorológico sino geométrico: cómo cambia nuestra inferencia cuando pasamos de puntos a polígonos y a superficies.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Cada cuadrante sintetiza respectivamente la física regional, la ruptura COSP/MAUP, el impacto sobre inferencia GLM/econométrica y la frontera exacta de datos del estudio.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El problema de cambio de soporte (Gotway & Young, 2002) ocurre porque la covarianza entre promedios areales difiere algebraicamente de la covarianza puntual.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Diferenciación: es un hecho observado que las envolventes P5 alcanzan 31,953 km²; es una interpretación demostrada que esto induce dependencia entre celdas vecinas.

[5. ADVERTENCIAS Y LIMITACIONES]
El dominio W recorta sistemas en la frontera occidental (65.85% de pasos tocan ∂W), lo cual se audita explícitamente más adelante.

[6. TRANSICIÓN]
A continuación formulamos las preguntas científicas e hipótesis formales que guían todo el dashboard.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué usar Tb ≤ 225 K? R: Sigue exactamente la parametrización de Robledo et al. (2024) para ATRACKCS en el noroeste suramericano.

---

## Diapositiva 03/55 — BLOQUE I · PREGUNTAS E HIPÓTESIS: Cinco preguntas e hipótesis operativas articulan la evaluación paralela en Puntos, Áreas y Superficies

[1. GUION DE EXPOSICIÓN ORAL]
Para evitar análisis exploratorios sueltos, estructuramos cinco preguntas formales con hipótesis nulas explícitas H0 frente a alternativas operativas H1.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La lámina organiza la secuencia completa del proyecto desde los centroides hasta los Procesos Gaussianos de Cox.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Cada hipótesis tiene una prueba estadística asociada: Monte Carlo CSR, Razón de Verosimilitud NB2 vs Poisson, prueba de Vuong, Benjamini-Hochberg FDR, Chow, Multiplicadores de Lagrange, MSDR y NLPD.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Es clave distinguir asociación espacial demostrada de mecanismo causal atmosférico: las covariables son geométricas y fisiográficas (x, y, distancia a costa, sector marítimo).

[5. ADVERTENCIAS Y LIMITACIONES]
No incluimos topografía DEM de alta resolución ni variables termodinámicas CAPE/CIN en el ajuste.

[6. TRANSICIÓN]
Veamos ahora el objetivo general, los cinco objetivos específicos y el diagrama maestro de los tres soportes.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo evitan el sesgo de pruebas múltiples en mapas LISA? R: Aplicamos la tasa de falsos descubrimientos (FDR) de Benjamini-Hochberg (1995) junto con Bonferroni.

---

## Diapositiva 04/55 — BLOQUE I · OBJETIVOS: Objetivo general y cinco objetivos específicos cubiertos íntegramente por el diseño en tres soportes

[1. GUION DE EXPOSICIÓN ORAL]
El objetivo general y los cinco objetivos específicos cubren la totalidad del programa de Análisis Geoespacial (#/10–#/24) adaptado al catálogo real ATRACKCS.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 1.1 resume las tres geometrías paralelas: puntos a la izquierda, polígonos de escudo frío en el centro y píxeles físicos de máxima intensidad a la derecha.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Las proyecciones y agregaciones garantizan consistencia métrica en kilómetros para poder comparar rangos variográficos, anchos de banda KDE/GWR y escalas de correlación GP.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Observación: los 28 capítulos del dashboard materializan exactamente estos 5 objetivos sin módulos huérfanos.

[5. ADVERTENCIAS Y LIMITACIONES]
Las extensiones HDBSCAN y ciclo normalizado completan el marco aunque tengan visibilidad selectiva entre el dashboard operativo y el libro.

[6. TRANSICIÓN]
En el Bloque II revisamos los fundamentos teóricos y matemáticos que sostienen estos tres pilares.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué separar P_max en píxeles id_xmax del análisis areal? R: Porque asignar la lluvia máxima puntual al centroide o diluirla en toda la nube deformaría su verdadera localización física convectiva.

---

## Diapositiva 05/55 — BLOQUE II · FUNDAMENTOS: Equifinalidad empírica, COSP y MAUP exigen separar tendencia de primer orden de interacción local

[1. GUION DE EXPOSICIÓN ORAL]
Antes de mostrar mapas, debemos recordar una regla de oro en estadística espacial: el ojo humano detecta clústeres, pero no distingue si provienen de un gradiente ambiental favorable o de interacción física entre eventos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 2.1 conecta esa equifinalidad en el panel izquierdo con los dos grandes sesgos de escala a la derecha: COSP y MAUP.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Matemáticamente, un Proceso de Poisson Inhomogéneo (IPP) con intensidad variable λ(s) explica desviaciones respecto al CSR homogéneo sin invocar interacción entre puntos.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Distinción clave: la equifinalidad es un teorema de procesos puntuales (Baddeley et al., 2014); aquí la resolvemos contrastando KDE/PPM frente a G, F, K y L.

[5. ADVERTENCIAS Y LIMITACIONES]
El efecto de borde en W también puede simular dispersión o agrupamiento cerca de las costas si no se aplican correcciones de Diggle o Donnelly.

[6. TRANSICIÓN]
Veamos la formulación matemática exacta del Soporte I y los GLMs en la siguiente placa.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo se manifiesta el MAUP en nuestro catálogo? R: En P1, la razón varianza-media VMR varía de 35.01 en celdas de 50 km a 105.08 en cuadrantes 2×2, y en LISA-FDR 170 celdas HH colapsan a 0 en 24 departamentos.

---

## Diapositiva 06/55 — BLOQUE II · ECUACIONES I: Formulación matemática verificada para procesos puntuales (Soporte I) y cinco familias GLM

[1. GUION DE EXPOSICIÓN ORAL]
Esta placa reúne las cuatro ecuaciones centrales del Soporte I y de la transición GLM sobre grilla regular.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En el bloque 1, la corrección de Diggle divide el kernel por su masa dentro de W para no deprimir artificialmente la costa pacífica y el Caribe. En el bloque 2, Donnelly corrige la distancia esperada incorporando el perímetro de W.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
En los bloques 3 y 4, el offset ln(A_i) normaliza celdas costeras truncadas; la varianza NB2 introduce el término cuadrático α·μ² y ZIP/ZINB separa ceros estructurales π_i de ceros de conteo.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Todas las ecuaciones coinciden exactamente con los estimadores programados en statsmodels y spatstat dentro del repositorio.

[5. ADVERTENCIAS Y LIMITACIONES]
Nota: en procesos lagrangianos (P3, P6.1, P6.2), la dependencia temporal viola el supuesto de observaciones independientes en el estadístico z clásico de Clark-Evans.

[6. TRANSICIÓN]
Pasamos ahora a las ecuaciones del Soporte II: datos areales, heterogeneidad y econometría espacial.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el offset ln(A_i) tiene coeficiente fijado en 1? R: Para modelar directamente tasa de ocurrencia por km² (μ_i / A_i) y evitar sesgos en celdas fronterizas parcialmente contenidas en W.

---

## Diapositiva 07/55 — BLOQUE II · ECUACIONES II: Formulación matemática para Soporte II: cobertura CCS, Moran/LISA, GWR/MGWR y jerarquía SAR/CAR

[1. GUION DE EXPOSICIÓN ORAL]
La segunda placa formaliza el Soporte II sobre polígonos reales CCS. Nótese cómo C_u suma áreas fraccionales superpuestas: un píxel puede quedar cubierto decenas o cientos de veces equivalentes.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La ecuación 2 define Moran global y LISA local. La ecuación 3 contrasta GWR (ancho de banda único) frente a MGWR (un ancho b_k específico por covariable). La ecuación 4 unifica la jerarquía autorregresiva GNS/SDM con la precisión condicional dispersa de Leroux/BYM.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
En SDM, el efecto marginal de una covariable no es β_r sino (I - ρW)⁻¹(Iβ_r + Wθ_r), generando derrames directos e indirectos.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Las ecuaciones distinguen con nitidez modelos descriptivos locales (GWR) de modelos generativos globales de covarianza densa (SAR) o condicional dispersa (CAR/BYM).

[5. ADVERTENCIAS Y LIMITACIONES]
Cuando ρ se aproxima a 1 por solapamiento masivo de nubes, la matriz (I - ρW)⁻¹ se vuelve casi singular y amplifica derrames indirectos con altos errores estándar.

[6. TRANSICIÓN]
Completemos el marco teórico con las ecuaciones de Geoestadística, Kriging y Procesos Gaussianos del Soporte III.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Qué diferencia a SAR de CAR en la estructura matricial? R: SAR induce una matriz de covarianza Σ densa (100% no ceros), mientras CAR trabaja directamente con la matriz de precisión Q = D - W dispersa (solo 20.8% de entradas no nulas).

---

## Diapositiva 08/55 — BLOQUE II · ECUACIONES III: Formulación para Soporte III: retención A2.2, variografía, Kriging BLUP y Procesos Gaussianos exactos

[1. GUION DE EXPOSICIÓN ORAL]
La tercera placa conecta dos tradiciones históricas: la geoestadística minera/hidrológica de Matheron y Kriging BLUP frente al aprendizaje bayesiano no paramétrico de Procesos Gaussianos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Arriba definimos el promedio climatológico por píxel físico A2.2 sin prorrateo en empates y el variograma de Matheron. En el bloque 2 está el sistema lineal de Kriging Ordinario y el MSDR. En los bloques 3 y 4 aparecen las ecuaciones exactas de GP, LML (navaja de Occam), el diccionario de rangos prácticos y las extensiones Laplace GPC y LGCP.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Un detalle crucial verificado en código: el factor √6 en lugar de √2 surge porque el variograma gaussiano de Kriging alcanza 95% de su meseta en a mediante e^(-3h²/a²).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Equivalencia demostrada algebraica y numéricamente; las diferencias posteriores entre GP y KO operacionales obedecen al criterio de estimación (LML global vs. WLS local).

[5. ADVERTENCIAS Y LIMITACIONES]
La ausencia de DEM externo restringe UK y GP ARD 4D a covariables fisiográficas planimétricas y costeras.

[6. TRANSICIÓN]
Pasemos ahora al Bloque III para caracterizar el área de estudio, el inventario ATRACKCS y la auditoría de calidad.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo interpreta el término -½ log|K_y| en LML? R: Como una penalización automática de complejidad que evita que la longitud de escala colapse a cero para sobreajustar cada píxel.

---

## Diapositiva 09/55 — BLOQUE III · ÁREA DE ESTUDIO: Ventana W de 296,021.12 km² en EPSG:9377 con distorsión métrica auditada inferior al 0.51%

[1. GUION DE EXPOSICIÓN ORAL]
Trabajar en grados decimales es un error grave cuando calculamos áreas de escudos convectivos, radios de DBSCAN o rangos de variogramas en kilómetros.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 3.1 muestra la ventana oficial W y las cinco macrorregiones fisiográficas empleadas transversalmente en regímenes espaciales y ciclos mensuales.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La auditoría métrica M2 demostró que EPSG:9377 mantiene el error de distancia debajo de 0.25% y el error areal debajo de 0.502% sobre todo el dominio.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Observación verificada: coincidencia del 99.999% entre la ventana W y la suma de las 24 unidades GADM 4.1 recortadas.

[5. ADVERTENCIAS Y LIMITACIONES]
Al incluir sectores marítimos (Mar Caribe y Pacífico), las covariables fisiográficas distinguen explícitamente dominio oceánico vs. continental.

[6. TRANSICIÓN]
A continuación inspeccionamos las siete realizaciones paramétricas derivadas del archivo maestro.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué hay unidades de Panamá y Venezuela en los 24 polígonos? R: Porque el rectángulo de la ventana W cubre sectores limítrofes del Darién/Kuna Yala y Zulia con superficie ≥ 50 km², garantizando cobertura sin huecos.

---

## Diapositiva 10/55 — BLOQUE III · INVENTARIO: Siete realizaciones paramétricas (P1–P6.2) desagregan el ciclo convectivo completo de 108,484 pasos

[1. GUION DE EXPOSICIÓN ORAL]
Para no mezclar fotos instantáneas independientes con secuencias horarias correlacionadas, parametrizamos todo el sistema en siete realizaciones seleccionables globalmente.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La tabla compara las cuatro realizaciones independientes de un punto por trayectoria (P1, P2, P4, P5) frente a las tres realizaciones lagrangianas (P3, P6.1, P6.2).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Nótese que P6.2 aísla el percentil superior de duración (1,212 trayectorias con D ≥ 15 horas, representando el 10.5% de sistemas pero casi el 20% de pasos totales).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Observación crítica verificada en código: P4 y P5 ocurren en pasos horarios distintos en el 80.8% de las trayectorias, probando desacople entre pico de lluvia y expansión máxima del yunque frío.

[5. ADVERTENCIAS Y LIMITACIONES]
Las series lagrangianas (P3, P6.1, P6.2) presentan dependencia temporal secuencial, por lo que sus distancias al vecino más cercano deben interpretarse con cautela.

[6. TRANSICIÓN]
Veamos ahora cómo evolucionan las envolventes CCS y su progreso normalizado sobre Colombia.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué cambia la nomenclatura frente al validation_report antiguo? R: Al ampliar la suite a 7 realizaciones y alinear con el ciclo de vida ATRACKCS, P3 pasó a ser ocupación completa y P4/P5 separaron lluvia máxima de área máxima.

---

## Diapositiva 11/55 — BLOQUE III · CICLO CCS: El escudo nuboso frío CCS crece 7.55× de inicio a madurez e intersecta hasta 149.5 celdas por sistema

[1. GUION DE EXPOSICIÓN ORAL]
Esta diapositiva demuestra por qué un análisis puramente puntual es insuficiente para climatología satelital convectiva.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En el panel (a) se aprecia el salto de 7.55 veces entre iniciación y expansión máxima; el panel (b) cartografía el ciclo normalizado p̄ y el panel (c) compara ambos soportes por macrorregión.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La normalización p_{j,i} = (t_{j,i} - t_{j,1}) / (t_{j,n} - t_{j,1}) permite superponer trayectorias de 6 horas con complejos de más de 24 horas en una escala común [0, 1].

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación física: los MCS suelen nuclearse cerca de valles/orografía andina y expanden su yunque frío al derivar hacia el occidente marítimo.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia clave del texto metodológico: p̄ mide estado relativo del ciclo, no duración absoluta.

[6. TRANSICIÓN]
Antes de pasar a modelos, examinemos la auditoría de calidad y anomalías de los datos fuente.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el progreso medio p̄ se acota entre 0.35 y 0.65? R: Porque en casi todas las celdas transitan sistemas en múltiples fases y el promedio promedia desde 0 hasta 1.

---

## Diapositiva 12/55 — BLOQUE III · CALIDAD Y QC: Auditoría QC no destructiva: 65.85% toca bordes de W y 99.23% exhibe desfase centroide–polígono

[1. GUION DE EXPOSICIÓN ORAL]
La transparencia científica exige auditar el catálogo antes de modelar, preservando banderas qc_* sin borrar ni maquillar datos silenciosamente.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 3.3 cuantifica las dos mayores fuentes estructurales de sesgo potencial en el panel izquierdo y las anomalías menores de registro en el panel derecho.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El protocolo no destructivo separa el archivo crudo (SHA-256 verificado) del archivo intermedio etiquetado mcs_qc.parquet.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Explicación del desfase centroide-envolvente: ATRACKCS calcula su centroide ponderado sobre píxeles originales antes de construir la envolvente convexa simplificada.

[5. ADVERTENCIAS Y LIMITACIONES]
El contacto del 39.40% con el borde occidental implica que varias iniciaciones y disipaciones marinas están censuradas por la frontera de W.

[6. TRANSICIÓN]
Revisado el dato, pasamos al Bloque IV para detallar la arquitectura operativa y el protocolo de validación.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo afectan las 117 brechas temporales a las tasas? R: En dinámica temporal normalizamos por 80,193 horas válidas observadas en vez de asumir 20 años continuos sin interrupciones.

---

## Diapositiva 13/55 — BLOQUE IV · METODOLOGÍA: Flujo computacional reproducible: 14 scripts Python/R alimentan 33 rutas Rust y 28 capítulos

[1. GUION DE EXPOSICIÓN ORAL]
Todo lo que se muestra en esta presentación proviene de código auditado y determinístico con semilla fija igual a 42.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 4.1 traza la tubería completa de cuatro etapas: dato inmutable, motor Python/R, servidor Axum y capa analítica.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
En Tema 2, compute_areal_glm_bundle aplica guardias regex anti-fuga para garantizar cero mezcla entre centroides y envolventes CCS.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Observación de ingeniería: todas las salidas intermedias residen en formato legible y verificable bajo dashboard/data/.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación técnica: el dashboard requiere ejecución previa de los scripts Python cuando cambia el dato fuente; no re-optimiza matrices GP de n=2,300 en vivo.

[6. TRANSICIÓN]
Recordemos el compendio unificado de ecuaciones entre los tres soportes antes de detallar la validación.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿El frontend hace cálculos o solo visualiza? R: Principalmente visualiza artefactos precomputados con precisión float64, aunque incluye labs pedagógicos en tiempo real (como el motor DBSCAN paso a paso o Kriging 2D interactivo).

---

## Diapositiva 14/55 — BLOQUE IV · COMPENDIO: Compendio unificado: cómo se acoplan estadísticamente los tres soportes espaciales del catálogo

[1. GUION DE EXPOSICIÓN ORAL]
Esta vista sinóptica resume las cuatro transiciones matemáticas clave que conectan todo el proyecto.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En cada soporte vemos la ecuación núcleo: intensidad frente a segundo orden en Soporte I; sobredispersión en GLMs entre Soportes I y II; GWR frente a derrames SDM en Soporte II; y equivalencia GP↔KO más LGCP en Soporte III.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El acoplamiento final ocurre mediante LGCP: toma la intensidad PPM determinística del Capítulo 2 y la multiplica por exp(Z(s)) sobre las 775 celdas del Capítulo 3 usando un campo latente gaussiano del Capítulo 23.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Este puente evita tratar puntos, áreas y superficies como capítulos aislados sin diálogo cuantitativo.

[5. ADVERTENCIAS Y LIMITACIONES]
Recordemos que todos los modelos espaciales usan covariables estandarizadas para comparar magnitudes relativas sin distorsión de escala.

[6. TRANSICIÓN]
En la última diapositiva metodológica detallamos el protocolo de validación cruzada y calibración.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué mantener covariables offline en vez de introducir elevación? R: Para garantizar portabilidad reproducible 100% autocontenida sin dependencia de DEMs externos no distribuidos en el repositorio.

---

## Diapositiva 15/55 — BLOQUE IV · VALIDACIÓN: Protocolo estricto de validación: Monte Carlo, FDR, bloques espaciales, MSDR, NLPD y 77 corridas

[1. GUION DE EXPOSICIÓN ORAL]
Un hallazgo sin validación de incertidumbre no tiene peso científico. Esta matriz documenta cómo validamos cada bloque con pruebas ajustadas a su estructura espacial.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Cada fila vincula un dominio con su estrategia de remuestreo o inferencia, métricas principales y el sesgo específico que neutraliza.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Destaca el uso de Spatial Block 5-Fold en Geoestadística y GP: suprime bloques geográficos enteros para impedir que vecinos a 10 km filtren la predicción.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Verificación directa: el código de Cap. 23 importa exactamente los pliegues guardados en Cap. 21 para que la comparación entre Kriging y GP sea estrictamente pareada.

[5. ADVERTENCIAS Y LIMITACIONES]
Límite del 10-Fold aleatorio: tiende a subestimar RMSE frente a Block 5-Fold en ~0.2–0.8 mm/h.

[6. TRANSICIÓN]
Entramos ahora al Bloque V de Resultados por módulo, comenzando por Tema 1.1: Patrones de Puntos.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué 99 simulaciones en Ripley y 999 en Moran? R: 99 simulaciones bastan para bandas de significancia α=0.02–0.05 en envolventes computacionalmente costosas, mientras 999 estabilizan p=0.001 en Moran.

---

## Diapositiva 16/55 — TEMA 1.1 · CAP. 1: Centrografía: deriva noroeste de 39.12 km (P1→P2) y mayor elongación andina en P6.2

[1. GUION DE EXPOSICIÓN ORAL]
Comenzamos los resultados con el Capítulo 1 del dashboard sobre geometría de primer orden en Soporte I.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.1 muestra a la izquierda las elipses de desviación estándar y la flecha de deriva entre iniciación y disipación; a la derecha compara cuatro envolventes geométricas en P1.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La elipse SDE diagonaliza la matriz de covarianza de coordenadas métricas (x, y) obteniendo ejes mayor, menor y ángulo de orientación.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hipótesis explicativa física: la deriva P1→P2 hacia el oeste-noroeste es coherente con la advección troposférica de los vientos alisios y el flujo medio hacia el Pacífico/Caribe.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: las envolventes globales de puntos sensibles a extremos no miden áreas reales de nube sino extensión del dominio de ocurrencia.

[6. TRANSICIÓN]
Pasemos al Capítulo 2 para analizar cuadrantes, unidades GADM y el efecto MAUP.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué cambia R_s entre P1 (228.9 km) y P6.2 (192.3 km)? R: Porque los sistemas longevos de ≥ 15 h tienden a concentrarse en los corredores de mayor humedad persistente (Pacífico y norte andino).

---

## Diapositiva 17/55 — TEMA 1.1 · CAP. 2: Todas las teselaciones rechazan CSR (VMR 35.0–440.0) con fuertes focos en Cesar, Chocó y Pacífico

[1. GUION DE EXPOSICIÓN ORAL]
Al evaluar conteos por cuadrante rechazamos categóricamente la hipótesis nula de aleatoriedad espacial completa (CSR) en todas las realizaciones.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.2 se contrastan la grilla de 50 km, los 24 departamentos GADM reales y el salto del índice VMR al variar escala y forma hexagonal o cuadrada.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El estadístico χ² corrige los valores esperados E_k proporcionalmente al área útil de cada cuadrante recortado por W.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado cuantitativo directo: Cesar y Chocó exhiben más del doble de densidad de iniciación que el promedio nacional (~0.039 ev/km²).

[5. ADVERTENCIAS Y LIMITACIONES]
A pesar de su utilidad exploratoria, los cuadrantes introducen saltos artificiales entre fronteras vecinas; para suavizarlos necesitamos KDE y PPM.

[6. TRANSICIÓN]
Veamos las superficies continuas KDE de Diggle, Nadaraya-Watson y el PPM en la siguiente diapositiva.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué P3 tiene VMR de 439.96 frente a 35.01 en P1? R: Porque P3 acumula los 108,484 pasos horarios, multiplicando ~9.4 veces la media por celda y amplificando mecánicamente la razón varianza/media.

---

## Diapositiva 18/55 — TEMA 1.1 · CAP. 2: KDE de Diggle, Nadaraya–Watson y PPM muestran que la densidad de eventos se desacopla de la lluvia pico

[1. GUION DE EXPOSICIÓN ORAL]
Una confusión frecuente en análisis marcado es confundir frecuencia de tormentas con severidad condicional; aquí las separamos visual y matemáticamente.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.3 compara densidad de eventos en (a), lluvia máxima condicional en (b) y tendencia paramétrica ajustada mediante cuadratura de Berman-Turner en (c).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Nótese que la razón de Nadaraya-Watson divide las marcas ponderadas por la densidad del kernel en cada píxel, anulando la influencia directa de la frecuencia de muestreo.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
El bajo pseudo-R² de devianza del PPM log-lineal (4.34% en P1) demuestra que las coordenadas y la distancia a la costa no bastan para explicar la convección: resta fuerte agrupamiento o heterogeneidad no lineal.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia: en zonas con muy pocos eventos (extremos secos), el estimador Nadaraya-Watson tiene mayor varianza local.

[6. TRANSICIÓN]
Esto nos lleva directo al Capítulo 3 para verificar la interacción de segundo orden más allá de CSR.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué P6.2 sube a 19.78% en PPM frente a 4.34% en P1? R: Porque los sistemas longevos (D ≥ 15 h) tienen preferencia mucho más marcada por corredores marítimo-costeros capturados por dist_costa y latitud.

---

## Diapositiva 19/55 — TEMA 1.1 · CAP. 3: Segundo orden confirma agrupamiento multiescala (R ≤ 0.670) y revela pseudorreplicación en P3

[1. GUION DE EXPOSICIÓN ORAL]
El Capítulo 3 aporta una lección metodológica fundamental sobre datos de trayectorias meteorológicas.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En el panel (a) se distinguen visualmente las barras azul claro (un punto por sistema, R≈0.64) de las barras ámbar (series horarias continuas, R hasta 0.201). Los paneles (b) y (c) muestran L(d)-d, G(d) y F(d) en P1 frente a 99 simulaciones Monte Carlo.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La prueba de Donnelly incorpora el término de borde con perímetro |∂W|=2,189.80 km para evitar el sesgo del estimador ingenuo sin corrección.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación rigurosa: no es que los MCS de P3 sean físicamente tres veces más agrupados entre sí, sino que cada trayectoria aporta ~9.4 posiciones casi contiguas en tiempo.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: las pruebas globales K(d) sin ajustar por intensidad λ(s) confunden gradiente regional con atracción local.

[6. TRANSICIÓN]
Para aislar corredores densos locales sin asumir grilla fija, evaluamos DBSCAN y HDBSCAN en el Capítulo 4.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Qué indica G(d) por encima y F(d) por debajo de la banda CSR? R: Es la firma clásica de agrupamiento: muchos vecinos muy próximos (G sube rápido) dejando grandes vacíos espaciales lejos de puntos aleatorios (F sube lento).

---

## Diapositiva 20/55 — TEMA 1.1 · CAP. 4: DBSCAN alcanza umbral de percolación en ε = 20 km (96.9%–99.8%); HDBSCAN revela estructura jerárquica

[1. GUION DE EXPOSICIÓN ORAL]
DBSCAN ilustra un fenómeno clásico en campos densos continuos: la sensibilidad extrema a la escala de vecindad ε.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.5 muestra el codo k-dist en 12.42 km (P1), el mapa de calor donde colapsa el número de clústeres desde ε=15 km, y la partición multi-densidad obtenida con HDBSCAN.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Mientras DBSCAN fija un corte de densidad global ε único, HDBSCAN construye el árbol mínimo recubridor de densidad mutua alcanzable y extrae clústeres estables por exceso de masa.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación física: la convección colombiana forma un continuo interconectado de alta densidad a escala de 20 km (percolación geográfica) más que islas aisladas.

[5. ADVERTENCIAS Y LIMITACIONES]
Declaración explícita: HDBSCAN se omitió intencionalmente de la UI activa Cap. 1–5 por paridad curricular estricta, pero está calculado en backend y presentado aquí y en el Jupyter Book.

[6. TRANSICIÓN]
Ahora analizamos cómo las marcas físicas permiten regionalizar el territorio en el Capítulo 5.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Sirve un único megaclúster DBSCAN de 99% para regionalizar? R: No; precisamente la percolación a 20 km demuestra que hace falta regionalización multivariada con marcas físicas (Cap. 5).

---

## Diapositiva 21/55 — TEMA 1.1 · CAP. 5: Regionalización multivariada: KNN(k=15) reduce dispersión espacial hasta 37% con pérdida de silueta

[1. GUION DE EXPOSICIÓN ORAL]
Cuando agrupamos por atributos físicos (área nubosa, lluvia máxima, excentricidad, velocidad), las regiones resultantes se fragmentan por todo el mapa.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.6 resume la curva de silueta, la reducción de la distancia estándar R_s al imponer vecindad KNN(15) y el costo inmediato en homogeneidad física.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La regionalización espacialmente restringida resuelve optimización sobre subgrafos conexos del árbol de vecindad k-NN en coordenadas métricas EPSG:9377.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Evidencia comparada: la compacidad geográfica y la homogeneidad en espacio de atributos compiten entre sí en dominios divididos por cordilleras.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: valores de silueta cercanos a 0.20 indican transiciones graduales en el espacio de atributos más que tipologías discretas tajantes.

[6. TRANSICIÓN]
Cerramos Tema 1.1 con la dinámica temporal normalizada y el desacople entre P4 y P5.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué UPGMA tiene mejor correlación cofenética que Ward? R: Porque UPGMA preserva más fielmente las distancias originales entre pares, mientras Ward minimiza suma de cuadrados intraclúster deformando distancias entre grupos muy disímiles.

---

## Diapositiva 22/55 — TEMA 1.1 · DINÁMICA TEMPORAL: Dinámica diurna y estacional: P4 (máx. lluvia) y P5 (máx. área fría) ocurren en pasos distintos en 80.8%

[1. GUION DE EXPOSICIÓN ORAL]
Para cerrar los patrones puntuales examinamos el tiempo local colombiano (UTC-5) y las correlaciones entre marcas físicas.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.7 ilustra tasas por km² y por hora ajustadas por exposición real válida, evitando sesgos por días faltantes en MergeIR/IMERG.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Observación física clave: el pico pluviométrico convectivo (P4, hasta 135.8 mm/h) y el área máxima del escudo (P5) representan momentos distintos del ciclo de vida del MCS en más de cuatro quintas partes del catálogo.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hipótesis explicativa concordante con Houze (2004): la convección profunda genera lluvia intensa antes de dispersar masa en un yunque estratiforme amplio.

[5. ADVERTENCIAS Y LIMITACIONES]
Nota de auditoría: tb_overshoot es True en 108,483 de 108,484 filas (solo 1 False), imposibilitando funciones bivariadas por overshoot térmico.

[6. TRANSICIÓN]
Entramos ahora al Bloque V.B donde confrontamos directamente las 5 familias GLM entre Soporte I (Puntos) y Soporte II (Áreas CCS).

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo se corrigió el sesgo de 117 brechas temporales? R: Dividiendo los conteos por el total exacto de horas de exposición válida (80,193 h) en cada estrato temporal.

---

## Diapositiva 23/55 — TEMA 1.2 vs 2.0 · OLS: GLM Gaussiano (Cap. 6 vs. 2.0.1): Soporte II eleva R²_adj de mean_max_pp hasta 0.917 pero viola independencia

[1. GUION DE EXPOSICIÓN ORAL]
A partir de esta diapositiva y durante cinco láminas compararemos exactamente las mismas cinco familias GLM sobre las mismas 775 celdas, cambiando solo el soporte geométrico.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.8 contrasta el R² ajustado del modelo completo M3 entre centroides puntuales y polígonos CCS reales.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
OLS modela η_i = β_0 + Xβ bajo normalidad homocedástica; sobre conteos bajos (Soporte I) sufre heterocedasticidad y asimetría.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación: la geometría areal actúa como un filtro suavizador espacial sobre mean_max_pp, elevando la varianza explicada por covariables fisiográficas.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia crucial: el R² ajustado en presencia de autocorrelación espacial fuerte está inflado por redundancia vecinal.

[6. TRANSICIÓN]
Pasamos ahora a la familia binomial: Regresión Logística (Cap. 7 vs 2.0.2).

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué no quedarse con OLS si en Soporte II alcanza R²_adj de 0.917? R: Porque viola normalidad (Shapiro-Wilk), homocedasticidad e independencia residual (Moran I > 0.87), invalidando los errores estándar clásicos.

---

## Diapositiva 24/55 — TEMA 1.2 vs 2.0 · LOGÍSTICA: Regresión Logística (Cap. 7 vs. 2.0.2): las envolventes CCS elevan AUC fuera de muestra hasta 0.992

[1. GUION DE EXPOSICIÓN ORAL]
Cuando binarizamos el riesgo convectivo (¿superará esta celda el percentil 90?), la diferencia geométrica vuelve a emerger con claridad.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.9, la curva naranja/verde del Soporte II domina consistentemente en validación cruzada estratificada de 5 pliegues.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El modelo estima ln(μ/(1-μ)) = Xβ e interpreta cada coeficiente como Odds Ratio exp(β_k) por desviación estándar de distancia a la costa o coordenada.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado notable: en presencia de eventos individuales (escala evento), ambos soportes rinden igual (~0.67–0.83), confirmando que la ganancia de Soporte II proviene de la coherencia areal agregada sobre celdas.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: alta separación en AUC puede reflejar también persistencia espacial suave del blanco binario.

[6. TRANSICIÓN]
Veamos ahora qué ocurre cuando modelamos conteos enteros mediante Regresión de Poisson.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué cambia tanto el target extremo en Soporte II (Q75 de intersecciones P90)? R: Porque bajo envolventes extensas casi todas las celdas reciben al menos un evento; el verdadero contraste extremo ocurre sobre frecuencias ≥ Q75.

---

## Diapositiva 25/55 — TEMA 1.2 vs 2.0 · POISSON: Regresión de Poisson (Cap. 8 vs. 2.0.3): el solapamiento CCS multiplica la sobredispersión φ̂ hasta 680.1

[1. GUION DE EXPOSICIÓN ORAL]
Este es uno de los hallazgos centrales más importantes del artículo base y del dashboard.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.10 muestra en escala logarítmica cómo la transición de centroide a polígono multiplica el parámetro de dispersión de Pearson φ̂ por un orden de magnitud completo.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Bajo Poisson estricto, φ̂ = χ²_Pearson / gl_res debe acercarse a 1.0; aquí supera 41 en iniciación CCS y llega a 680 en ocupación CCS.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Mecanismo demostrado: cuando objetos de ~32,000 km² pisan cientos de celdas, las llegadas por celda ya no son eventos independientes de Poisson sino agregaciones fuertemente correlacionadas.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia: usar Poisson sin corregir sobredispersión invalida por completo cualquier prueba de significancia sobre covariables climáticas.

[6. TRANSICIÓN]
La solución paramétrica inmediata es permitir varianza cuadrática en la Regresión Binomial Negativa NB2.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Qué demuestra el panel derecho de media vs. varianza? R: Que la varianza observada crece cuadráticamente respecto a la media, violando la recta identidad de Poisson.

---

## Diapositiva 26/55 — TEMA 1.2 vs 2.0 · NB2: Binomial Negativa NB2 (Cap. 9 vs. 2.0.4) gana hasta 498,621 AIC y corrige errores estándar hasta 28.8×

[1. GUION DE EXPOSICIÓN ORAL]
La Binomial Negativa NB2 restaura la calibración de varianza en conteos sobredispersos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.11 cuantificamos dos resultados indiscutibles: la caída de cientos de miles de puntos AIC en Soporte II y el factor multiplicativo que corrige los errores estándar.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El factor de inflación de errores estándar mide cuánto se ensanchan los intervalos de confianza respecto a Poisson; en Soporte II alcanza casi 29 veces.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación científica: si un investigador publicara razones de tasas de incidencia (IRR) usando Poisson sobre envolventes CCS, reportaría certezas ilusorias ~20 veces mayores a la realidad.

[5. ADVERTENCIAS Y LIMITACIONES]
NB2 sigue asumiendo independencia condicional entre celdas vecinas, lo cual abordaremos más adelante con modelos espaciales y LGCP.

[6. TRANSICIÓN]
Cerramos la comparativa GLM evaluando modelos cero-inflados ZIP y ZINB en la siguiente diapositiva.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el ΔAIC llega a casi medio millón en Soporte II? R: Porque con 775 celdas de conteos elevados y φ̂ = 680, la verosimilitud gaussiana/cuadrática de NB2 explica muchísimo mejor la dispersión que Poisson.

---

## Diapositiva 27/55 — TEMA 1.2 vs 2.0 · ZIP/ZINB: ZINB y prueba de Vuong (Cap. 10 vs. 2.0.5): innecesarios en CCS total (0% ceros), críticos en extremos P90

[1. GUION DE EXPOSICIÓN ORAL]
La última familia GLM corrige un error común: usar modelos cero-inflados indiscriminadamente sin verificar si los ceros exceden lo que NB2 ya predice.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.12 separa con nitidez los conteos totales (donde Soporte II tiene 0% ceros) del régimen de excedencias extremas P90 (donde ~51% de celdas queda en cero en CCS y Vuong supera z=+9.5).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
ZINB mezcla una compuerta binaria logit π_i (celdas fuera del régimen extremo) con una distribución NB2 para las celdas activas.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Conclusión directa: en datos areales CCS, los modelos cero-inflados solo tienen justificación matemática y física cuando discretizamos excedencias severas.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación conocida (Feng, 2021): interpretar π̂ como un proceso físico separado requiere cautela cuando existe autocorrelación residual no modelada.

[6. TRANSICIÓN]
Pasamos ahora al Bloque V.C para explorar a fondo el Tema 2: datos areales sobre envolventes CCS.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué en puntos P90 el estadístico de Vuong llega a -2.88 en alguna fase? R: En P3 (108,484 pasos), solo 14.8% de celdas tiene cero en P90 y NB2 puro ya los explica sin requerir componente inflada adicional.

---

## Diapositiva 28/55 — TEMA 2 · CAP. 11: Coropletas CCS (Cap. 11): Fisher–Jenks logra GADF ≤ 0.802 y revela concentración extrema Pacífico–Caribe

[1. GUION DE EXPOSICIÓN ORAL]
Iniciamos Tema 2 estricto sobre las envolventes poligonales CCS reales (cero puntos en este bloque).

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.13 presenta la coropleta de P5, la evaluación objetiva de nueve esquemas de discretización mediante GADF y el ranking de las diez principales unidades GADM.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
GADF (Goodness of Absolute Variance Fit) mide qué fracción de la varianza total conservan los cortes respecto a los datos continuos.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado notable: unidades pequeñas en bordes como Zulia o Magdalena muestran coberturas equivalentes muy altas precisamente porque dividimos la intersección acumulada por su área útil dentro de W.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: cualquier discretización en k=5 clases pierde varianza continua; los análisis siguientes trabajan con la variable continua ln(1+C_i).

[6. TRANSICIÓN]
Evaluamos ahora la estructura de dependencia global mediante matrices de pesos W en el Capítulo 12.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué Océano Pacífico y Chocó lideran incluso ajustados por área? R: Porque allí confluyen tanto iniciación costera como madurez longeva de escudos que derivan hacia el océano.

---

## Diapositiva 29/55 — TEMA 2 · CAP. 12: Autocorrelación global (Cap. 12): Moran I ∈ [0.9327, 0.9750] robusto ante 6 matrices de pesos W

[1. GUION DE EXPOSICIÓN ORAL]
Para medir dependencia areal necesitamos formalizar quién es vecino de quién mediante matrices W estandarizadas por filas.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.14 demostramos que el índice I de Moran supera 0.92 en casi todas las vecindades locales (y sigue siendo 0.834 incluso con banda de 150 km), además de exhibir un diagrama de Moran casi colineal sobre el eje HH-LL.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El correlograma cuantifica la escala física a la cual dos celdas dejan de compartir cobertura CCS, coincidiendo con el tamaño típico de los escudos maduros (~150–200 km).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hallazgo robusto: la autocorrelación global no es un artefacto de usar Queen vs. Rook, sino una propiedad geométrica intrínseca de las envolventes CCS.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia: Moran global es un resumen único del mapa; oculta si existen focos locales opuestos o anomalías fronterizas.

[6. TRANSICIÓN]
Descomponemos esa señal global en mapas locales LISA en el Capítulo 13.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué puentean islas en W? R: En mallas recortadas por W o fronteras marítimas pueden quedar unidades sin vecinos contiguos; el puenteo simétrico garantiza una matriz W conexa sin filas nulas.

---

## Diapositiva 30/55 — TEMA 2 · CAP. 13: LISA y MAUP (Cap. 13): 170–288 celdas HH bajo FDR colapsan a 0 núcleos en 24 departamentos GADM

[1. GUION DE EXPOSICIÓN ORAL]
El Capítulo 13 provee una demostración contundente del efecto escala MAUP aplicada a alertas hidrometeorológicas.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.15 comparamos el panel local en malla de 20 km (panel b) con exactamente el mismo cálculo LISA-FDR ejecutado sobre las 24 unidades político-administrativas (panel c).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Bajo 24 pruebas múltiples, la corrección de Benjamini-Hochberg exige p-valores mínimos muy estrictos para que un departamento sobreviva con apenas 3–6 vecinos.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación directa: el agrupamiento de cobertura CCS ocurre en corredores físicos que cruzan fronteras departamentales; agregar por departamento promedia montañas y valles y destruye potencia.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: el LISA aquí evalúa asociación local univariada de log_cov; no descuenta aún covariables ni distingue pendiente de derrame.

[6. TRANSICIÓN]
Pasamos ahora al diagnóstico de regresión espacial base OLS y Multiplicadores de Lagrange en el Capítulo 14.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué desaparecen los outliers HL y LH tras aplicar FDR? R: Porque las superficies CCS varían suavemente por el tamaño de las nubes, haciendo raras las inversiones abruptas vecinales estadísticamente robustas.

---

## Diapositiva 31/55 — TEMA 2 · CAP. 14: OLS areal (Cap. 14): residuales conservan Moran I ∈ [0.875, 0.956] y árbol LM exige modelos espaciales

[1. GUION DE EXPOSICIÓN ORAL]
Antes de ajustar GWR o modelos SAR, el protocolo econométrico exige auditar los residuales del modelo lineal OLS básico.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.16 muestra los conglomerados rojos y azules de residuales OLS tanto en cobertura como en intensidad media de lluvia, junto con la magnitud extrema de los estadísticos LM.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El árbol de Anselin evalúa primero LM-Lag y LM-Error; cuando ambos son significativos (como ocurre aquí >2,200), se inspeccionan los Robust LM para decidir si domina rezago endógeno o error correlacionado.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hallazgo clave: la intensidad de lluvia (panel b) y la cobertura nubosa (panel a) muestran patrones residuales distintos, anticipando que no obedecen al mismo mecanismo.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación de LM clásico: no distingue por sí solo entre verdadera dependencia espacial y una covariable omitida suavemente distribuida (como topografía).

[6. TRANSICIÓN]
Exploramos primero la vía de regímenes discretos y modelos multinivel en el Capítulo 15.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué BOTH_RLM aparece en varias fases? R: Porque existen simultáneamente difusión espacial entre celdas vecinas y heterogeneidad omitida no estacionaria.

---

## Diapositiva 32/55 — TEMA 2 · CAP. 15: Regímenes y Multinivel (Cap. 15): Chow (F ≤ 6,948.7) y paradoja de Simpson; GADM retiene hasta 86% ICC

[1. GUION DE EXPOSICIÓN ORAL]
Si un coeficiente promedio nacional oculta comportamientos opuestos entre mar, valles y cordillera, estamos ante una paradoja de Simpson espacial.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.17 ilustra en (a) las pendientes por régimen frente a la recta global, en (b) el gráfico oruga con intervalos del 95% de los 24 interceptos departamentales y en (c) el porcentaje de varianza inter-departamental.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La prueba de Chow evalúa si permitir interceptos y pendientes independientes por macrorregión reduce significativamente la suma de residuos cuadrados.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Interpretación: cerca de tres cuartas partes de la varianza areal de cobertura están estructuradas a escala meso-regional/departamental, pero aún persiste correlación espacial interna (Moran residual de regímenes alto).

[5. ADVERTENCIAS Y LIMITACIONES]
Este resultado motiva pasar de saltos discretos entre regiones a coeficientes que varíen de forma continua por coordenadas en GWR y MGWR.

[6. TRANSICIÓN]
Veamos precisamente qué revelan GWR y MGWR en el Capítulo 16.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Qué significa un ICC condicional del 70%? R: Que incluso después de controlar las covariables fijas, el 70% de la varianza residual restante corresponde a diferencias sistemáticas entre jurisdicciones o macro-zonas.

---

## Diapositiva 33/55 — TEMA 2 · CAP. 16: GWR y MGWR (Cap. 16): ajuste local sube hasta R²_adj = 0.993 y separa escalas locales de regionales

[1. GUION DE EXPOSICIÓN ORAL]
GWR y MGWR resuelven la rigidez espacial de los regímenes discretos permitiendo que cada celda tenga su propia ecuación local ponderada por distancia.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.18 vemos los cambios continuos en la pendiente costera, el alto ajuste local por zonas y la comparación directa de R² ajustado en todas las fases.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
MGWR mejora teóricamente a GWR al estimar por backfitting un ancho de banda óptimo separado b_k para el intercepto, la distancia a la costa, la duración y el tamaño nuboso.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Sin embargo, nótese que incluso después de MGWR persiste autocorrelación residual positiva (Moran 0.517–0.770), lo que sugiere que no todo es heterogeneidad de parámetros: hay interacción directa entre celdas vecinas.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: GWR es una herramienta exploratoria formidable pero menos parsimoniosa que los modelos autorregresivos si la señal proviene de difusión física del escudo.

[6. TRANSICIÓN]
Pasamos ahora al Capítulo 17 para cuantificar esa difusión explícita mediante la familia SAR y SDM.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué GWR tiene mayor R²_adj que MGWR? R: Porque GWR fuerza todos los coeficientes a variar localmente en una ventana muy estrecha (~36 vecinos), sobreajustando estructura espacial que MGWR asigna a escalas regionales más suaves.

---

## Diapositiva 34/55 — TEMA 2 · CAP. 17: Familia SAR/SDM (Cap. 17): SDM domina la jerarquía (AIC -1,907.3 en P1) y mide derrames de escudos CCS

[1. GUION DE EXPOSICIÓN ORAL]
Si los escudos nubosos de 32,000 km² pisan decenas de celdas simultáneamente, la cobertura de una celda depende directamente de la cobertura de sus vecinas: eso es dependencia espacial autorregresiva.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.19 resume el torneo de ocho especificaciones anidadas, los impactos marginales directos e indirectos y la propagación de una perturbación unitaria originada en Chocó.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El Modelo Espacial de Durbin (SDM) incluye tanto rezago en la respuesta (ρWy) como rezago contextual en covariables (WXθ), anidando a SAR, SEM y SLX.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado crítico: el coeficiente ρ cercano a la frontera unitaria (0.998–1.000) refleja la suavidad geométrica extrema creada por las grandes envolventes convexas superpuestas.

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia honesta del dashboard: GNS (Manski) sufre colinealidad entre ρ, θ y λ, por lo que interpretamos impactos únicamente sobre SDM.

[6. TRANSICIÓN]
Veamos finalmente el enfoque condicional bayesiano (CAR/BYM) y el contraste frente a lluvia máxima en el Capítulo 18.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Es causal el spillover de LeSage-Pace? R: En este caso el 'derrame' mide principalmente acoplamiento geométrico por superposición física del escudo nuboso frío sobre múltiples celdas contiguas, más allá de causalidad económica clásica.

---

## Diapositiva 35/55 — TEMA 2 · CAP. 18: CAR/BYM (Cap. 18): precisión dispersa (20.8%) captura 100% estructura; SDM en mean_max_pp limpia I a 0.062

[1. GUION DE EXPOSICIÓN ORAL]
Cerramos el Tema 2 comparando la formulación condicional bayesiana (CAR/BYM) frente a la simultánea (SAR), y revelando una asimetría física fundamental entre nube fría y lluvia máxima.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.20 contrastamos la matriz dispersa Q frente a la matriz densa Σ, mostramos el campo espacial estructurado de BYM y comparamos la limpieza residual entre log_cov y mean_max_pp.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
En el modelo BYM, el término aleatorio se descompone en efecto espacial intrínseco u_i (ICAR) más ruido blanco no estructurado v_i; aquí la varianza estructurada explica virtualmente el 100%.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hallazgo hidrometeorológico mayor: la severidad media de lluvia (mean_max_pp) queda prácticamente limpia de autocorrelación residual tras SDM (I = 0.0616 en P5), demostrando menor alcance de acoplamiento que el escudo nuboso frío.

[5. ADVERTENCIAS Y LIMITACIONES]
Sin embargo, promediar max_pp dentro de celdas de 20 km todavía diluye picos puntuales; para modelar P_max en su ubicación física exacta abrimos ahora el Tema 3 (Soporte III).

[6. TRANSICIÓN]
Pasamos al Bloque V.D: Superficies Continuas, Kriging y Procesos Gaussianos (Capítulos 19 a 23).

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué CAR es preferible en cómputo grande frente a SAR? R: Porque su matriz de precisión Q es muy dispersa (solo vecinos directos tienen entrada ≠ 0), escalando linealmente con el grafo en inferencia bayesiana INLA/MCMC.

---

## Diapositiva 36/55 — TEMA 3 · CAP. 19: Retención física A2.2 (Cap. 19): P_max en 2,254–2,466 píxeles IMERG e IDW suavizado (p ≤ 1)

[1. GUION DE EXPOSICIÓN ORAL]
Entramos al tercer soporte: la precipitación máxima puntual retenida en la ubicación exacta del píxel GPM-IMERG que alcanzó el máximo (Ecuaciones A7–A10).

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.21 presenta los píxeles de máxima intensidad en P4, la estacionalidad mensual regional por medianas y la matriz de error de IDW en P1.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Nótese que al explorar empates id_xmax sin dividir el valor por n_xmax_pixels replicamos exactamente la formulación operativa climatológica publicada.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado clave en IDW: debido a la fuerte variabilidad de celda a celda de la lluvia máxima, ponderar suavemente muchos vecinos (p=0.5, k=24) reduce el error cuadrático frente a interpolación estrictamente local.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: Voronoi, Delaunay e IDW carecen de modelo probabilístico de error y no permiten probar significancia ni calibrar bandas del 95%.

[6. TRANSICIÓN]
Por ello cuantificamos la estructura espacial empírica en el Capítulo 20 mediante variografía.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué P3 cubre el 97.9% de los 2,520 píxeles de W mientras P4 solo el 89.4%? R: Porque P3 evalúa todos los 108,484 pasos horarios, capturando máximos locales en casi cualquier celda del dominio.

---

## Diapositiva 37/55 — TEMA 3 · CAP. 20: Variografía (Cap. 20): alta pepita convectiva (47%–86%) y anisotropía hasta 4.76× reflejan microescala

[1. GUION DE EXPOSICIÓN ORAL]
La variografía traduce las diferencias cuadráticas entre píxeles de lluvia en parámetros estructurales interpretables.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.22 compara estimadores clásicos y robustos en (a), el ajuste WLS de cinco funciones teóricas en (b) y la anisotropía en cuatro acimutes en (c).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El efecto pepita elevado (entre 68% y 86% en eventos individuales) es físicamente esperable: los núcleos convectivos máximos son fenómenos puntuales/sub-mesoescalares con fuerte azar local incluso a 10–15 km de distancia.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Contraste clave: en P3, al promediar 108,484 pasos horarios, el ruido muestral disminuye y la razón pepita cae a 47.0%, elevando la predictibilidad espacial.

[5. ADVERTENCIAS Y LIMITACIONES]
Observación de anisotropía: en P1 (4.76×) los corredores norte–sur/noreste alongan el rango de correlación siguiendo el eje andino-costero.

[6. TRANSICIÓN]
Con estos variogramas ajustados construimos y evaluamos Kriging Simple, Ordinario y Universal en el Capítulo 21.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué elegir Cressie WLS para ajustar los modelos teóricos? R: Porque pondera cada lag proporcionalmente a |N(h_k)| / γ(h_k)², dando prioridad a las distancias cortas bien muestreadas cruciales para Kriging.

---

## Diapositiva 38/55 — TEMA 3 · CAP. 21A: Kriging SK, KO y KU (Cap. 21): mapas continuos calibrados e incertidumbre geométrica σ_K(s₀)

[1. GUION DE EXPOSICIÓN ORAL]
El Capítulo 21 da el salto hacia el Mejor Predictor Lineal Insesgado (BLUP) en geoestadística.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.23 presenta lado a lado las medias estimadas arriba y las desviaciones estándar de Kriging abajo para KS, KO y KU fisiográfico en P1.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Nótese que la varianza de Kriging σ_K²(s_0) = C(0) - λᵀc_0 - ν depende únicamente de la geometría de los datos y del variograma, no de los valores de precipitación cercanos (a diferencia de GP heterocedásticos o campos no gaussianos).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
La sensibilidad confirma dos reglas prácticas: vecindades pequeñas (k=8) degradan la predicción de KO, y subestimar C_0 arruina la calibración de intervalos de confianza.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: sin covariable de elevación DEM, KU explica el ~12% de tendencia global planimétrica, dejando la varianza restante al componente residual.

[6. TRANSICIÓN]
Veamos el desempeño fuera de muestra completo en el torneo de validación cruzada en la siguiente diapositiva.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué las zonas azules en σ_K de KS son más bajas lejos de datos que en KO? R: Porque KS asume conocer exactamente la media global μ_0 sin incertidumbre, mientras KO y KU pagan varianza adicional por estimar la media o deriva.

---

## Diapositiva 39/55 — TEMA 3 · CAP. 21B: Validación cruzada Kriging: MSDR ∈ [0.981, 1.109] y Kriging Universal domina en Spatial Block 5-Fold

[1. GUION DE EXPOSICIÓN ORAL]
No basta con medir RMSE en LOOCV: en geoestadística es indispensable auditar si la incertidumbre prometida coincide con los errores reales y si el modelo resiste extrapolación por bloques.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En la Figura 5.24 vemos la brecha esperada entre LOOCV y Block 5-Fold en (a), la ausencia de sesgo espacial grave en z_i en (b) y la excelente calibración MSDR alrededor de 1.0 en (c).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Un MSDR cercano a 1 significa que, en promedio, el cuadrado del error cometido coincide con la varianza de predicción estimada σ_K².

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado clave: al borrar regiones enteras en Block 5-Fold, Kriging Universal vence sistemáticamente a KO e IDW porque su deriva lineal o fisiográfica guía la extrapolación de largo alcance.

[5. ADVERTENCIAS Y LIMITACIONES]
Aun con calibración sólida, Kriging WLS optimiza curvas variográficas agregadas en dos etapas; veamos cómo lo aborda un Proceso Gaussiano exacto.

[6. TRANSICIÓN]
Pasamos ahora al Capítulo 22: Fundamentos, muestreo por Cholesky, LML y relevancia ARD en Procesos Gaussianos.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué UK_phys no gana siempre sobre UK_linear? R: Porque las coordenadas estandarizadas (x, y) ya absorben buena parte del gradiente pacífico-caribeño respecto a dist_costa, y añadir parámetros puede aportar varianza menor en bloques pequeños.

---

## Diapositiva 40/55 — TEMA 3 · CAP. 22: Procesos Gaussianos exactos (Cap. 22): 8 núcleos, Cholesky, Navaja de Occam LML y ARD 4D (87.8% espacial)

[1. GUION DE EXPOSICIÓN ORAL]
En el Capítulo 22 implementamos Procesos Gaussianos exactos sin aproximaciones dispersas: invertimos la matriz completa n×n mediante Cholesky con gradientes analíticos de log-verosimilitud marginal.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura 5.25 ilustra tres pilares de la teoría GP: realizaciones continuas de Cholesky sobre el transecto real Pacífico-Andes-Magdalena en (a), la descomposición exacta de la Navaja de Occam en (b) y la importancia automática de covariables ARD en (c).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Obsérvese cómo la suma de ajuste a los datos (-½ yᵀ K_y⁻¹ y) y penalización por complejidad (-½ log|K_y|) produce un máximo único claro en la curva LML sin necesidad de validación cruzada.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
En P1, ARD aprende que las coordenadas geográficas (especialmente la dirección Norte-Sur, 57.6%) dominan sobre las métricas costeras explícitas.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación computacional: la inversión exacta O(n³) toma ~2.5–3.5 minutos por realización; para grillas de >10,000 nodos exigiría métodos variacionales o inducidos.

[6. TRANSICIÓN]
En el Capítulo 23 cerramos el círculo verificando la equivalencia exacta GP↔Kriging y las extensiones GPC y LGCP.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué un RBF puro obtiene menor LML que Matérn o RBF+Lineal? R: Porque el núcleo RBF asume trayectorias infinitamente diferenciables, lo cual contradice las transiciones abruptas de lluvia convectiva capturadas por Matérn ν=0.5 o ν=1.5.

---

## Diapositiva 41/55 — TEMA 3 · CAP. 23A: Equivalencia GP ↔ Kriging verificada (Δ ≤ 9.70e-08 mm/h) y torneo pareado unificado por NLPD

[1. GUION DE EXPOSICIÓN ORAL]
Esta es una prueba matemática fundamental del curso (#/24): demostrar computacionalmente que Kriging y Procesos Gaussianos son algebraicamente idénticos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Con el diccionario exacto de rangos prácticos, la diferencia numérica contra Kriging Simple es precisión de máquina (10⁻¹⁴) y contra Kriging Ordinario inferior a 1.56×10⁻⁷ mm/h en todas las fases.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Cuando dejamos que cada método optimice sus propios hiperparámetros (LML frente a WLS, panel a), mantienen una correlación de 0.9888 y compiten cabeza a cabeza en el torneo unificado de los paneles (b) y (c).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hallazgo comparativo: GP brilla en interpolación densa y calibración de densidad predictiva (NLPD), mientras Kriging Universal conserva ligera ventaja en extrapolación sobre bloques enteros omitidos cuando hay deriva lineal.

[5. ADVERTENCIAS Y LIMITACIONES]
Limitación: evaluar NLPD y LOOCV exacto en GP usa la fórmula cerrada de Rasmussen-Williams sobre matriz completa, no truncamiento a k=32.

[6. TRANSICIÓN]
Cerramos el Capítulo 23 extendiendo GP a respuestas binarias (GPC) y conteos espaciales (LGCP) mediante aproximación de Laplace.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué no basta usar ℓ = a/√2 en la equivalencia con variograma gaussiano? R: Porque nuestra función variográfica del proyecto usa el factor práctico 3 en exp(-3h²/a²), lo que implica exactamente 2ℓ² = a²/3, es decir ℓ = a/√6.

---

## Diapositiva 42/55 — TEMA 3 · CAP. 23B: GPC y LGCP Laplace: discriminación ≥ P75 (AUC ≤ 0.8578) y LGCP colapsa φ̂ de 60.9 a 1.93

[1. GUION DE EXPOSICIÓN ORAL]
Concluimos la sección de resultados mostrando cómo los Procesos Gaussianos superan la barrera de la normalidad condicional mediante aproximación de Laplace.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
En los paneles superiores evaluamos clasificación no lineal de excedencias extremas P_max ≥ P75 (GPC); en los inferiores proyectamos el campo latente Z(s) del Proceso de Cox Log-Gaussiano sobre las 775 celdas y la caída del Moran residual.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
En LGCP, la tasa esperada se multiplica por exp(Z(s)) donde Z sigue un GP Matérn 1.5, modelando exactamente la variabilidad atmosférica no capturada por las covariables lineales del PPM.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Resultado cuantitativo contundente: mientras el PPM determinístico dejaba sobredispersión de 60.9 y Moran de +0.709 en P3, LGCP los reduce a φ̂ = 1.93 y Moran negativo (-0.079).

[5. ADVERTENCIAS Y LIMITACIONES]
Advertencia: Z(s) absorbe procesos latentes no observados (como forzantes orográficos o humedad), pero no identifica por sí solo cuál mecanismo físico específico los genera.

[6. TRANSICIÓN]
Entramos ahora al Bloque VI de Discusión Científica Integral.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el Moran residual de LGCP resulta ligeramente negativo (-0.08 a -0.19)? R: Porque el campo latente suave Z(s) sobre-ajusta levemente las fluctuaciones locales suaves dejando residuos ligeramente alternantes entre celdas vecinas, señal típica de haber extraído toda la estructura espacial positiva.

---

## Diapositiva 43/55 — BLOQUE VI · DISCUSIÓN I: Síntesis comparativa entre los tres soportes: el objeto geométrico dicta el diagnóstico estadístico

[1. GUION DE EXPOSICIÓN ORAL]
En la discusión científica integramos los tres soportes lado a lado para responder cómo cambia cada propiedad estadística a través del inventario.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La tabla reúne todas las magnitudes verificadas a lo largo de las 7 realizaciones y los 28 capítulos.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Nótese la coherencia matemática entre bloques: la misma heterogeneidad no capturada por el PPM del Soporte I reaparece como sobredispersión en GLMs, como alto Moran en Soporte II y finalmente es absorbida por el campo latente Z(s) de LGCP en Soporte III.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Distinción interpretativa: ninguna de las correlaciones observadas autoriza por sí sola afirmaciones causales sin variables termodinámicas adicionales.

[5. ADVERTENCIAS Y LIMITACIONES]
Las comparaciones numéricas aquí mostradas son directamente reproducibles mediante los scripts Python del repositorio.

[6. TRANSICIÓN]
Analicemos ahora los mecanismos físicos propuestos frente a la literatura internacional.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cuál es la principal contribución metodológica de esta tabla? R: Demostrar empíricamente sobre un catálogo real de 20 años cómo COSP y MAUP transforman simultáneamente modelos GLM, pruebas locales LISA y regresiones espaciales.

---

## Diapositiva 44/55 — BLOQUE VI · DISCUSIÓN II: Mecanismos físicos y coherencia con literatura: orografía, chorros de bajo nivel y ciclos de vida

[1. GUION DE EXPOSICIÓN ORAL]
La discusión conecta nuestros hallazgos estadísticos con la meteorología tropical publicada para el norte de Suramérica.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Organizamos cuatro ejes interpretativos que vinculan números verificados con referencias primarias revisadas por pares.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Es fundamental separar qué está probado estadísticamente en los datos (desacople 80.8%, deriva 39.12 km, alta pepita convectiva) de las hipótesis dinámicas atmosféricas tomadas de la literatura.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Esta postura prudente blinda el trabajo ante revisores estrictos en revistas Q1 como Atmospheric Research o Journal of Geophysical Research.

[5. ADVERTENCIAS Y LIMITACIONES]
La ausencia de perfiles verticales de viento y humedad (radiosondeos o ERA5) impide probar dinámicamente la fuerza instantánea de los chorros de bajo nivel.

[6. TRANSICIÓN]
Veamos a continuación cuándo conviene elegir cada familia de modelos según la pregunta científica.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo dialoga este resultado con Robledo et al. (2024)? R: Extiende el catálogo climatológico ATRACKCS desde caracterización de trayectorias hacia inferencia espacial formal en puntos, envolventes y superficies continuas.

---

## Diapositiva 45/55 — BLOQUE VI · DISCUSIÓN III: Guía práctica de decisión entre familias de modelos según objetivo científico y soporte geométrico

[1. GUION DE EXPOSICIÓN ORAL]
Para cualquier investigador que herede este dashboard o el libro, esta matriz resume las reglas prácticas de selección de modelos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Cada tarjeta responde qué herramienta elegir, qué error evitar y por qué, cubriendo los cuatro escenarios operativos principales.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Basamos estas recomendaciones directamente en resultados empíricos: NB2 corrige EE 28.8×, FDR en 775 celdas evita falsos positivos y colapso GADM, y Block 5-Fold previene sobreestimación en Kriging/GP.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Separamos criterios basados en ajuste interno (AIC/LML) de criterios basados en generalización espacial (Block 5-Fold, NLPD).

[5. ADVERTENCIAS Y LIMITACIONES]
La regla sigue condicionada a dominios acotados y catálogos satelitales con cobertura comparable.

[6. TRANSICIÓN]
Finalizamos la discusión declarando explícitamente todas las incertidumbres y limitaciones del estudio.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Si tuviera que escoger un solo modelo para mapeo continuo de P_max, elegiría UK o GP? R: Para interpolación local y calibración probabilística (NLPD), GP Matérn/ARD; si es obligatorio extrapolar sobre regiones vacías amplias con deriva lineal clara, Kriging Universal.

---

## Diapositiva 46/55 — BLOQUE VI · LIMITACIONES: Incertidumbres y limitaciones metodológicas declaradas explícitamente sin omisiones

[1. GUION DE EXPOSICIÓN ORAL]
Toda investigación rigurosa se juzga tanto por sus logros como por la honestidad con que delimita sus incertidumbres.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Esta tabla sintetiza las seis limitaciones reales detectadas en nuestra auditoría forense del proyecto.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Obsérvese cómo cada limitación tiene una magnitud numérica verificada y una acción concreta de mitigación o contención en la interpretación.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Por ejemplo, no afirmar que falta de DEM no afecta a Kriging Universal: por el contrario, explicamos que explicar con solo (x, y, dist_costa) deja una fracción mayor en la varianza residual y pepita.

[5. ADVERTENCIAS Y LIMITACIONES]
Ninguna anomalía de origen fue borrada silenciosamente; permanecen documentadas para futuros estudios (como el Artículo D metrológico).

[6. TRANSICIÓN]
Pasamos ahora al Bloque VII de Conclusiones sustentadas 1:1 y Recomendaciones.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿El truncamiento del 65.85% invalida los resultados? R: No dentro de W, donde se aplican correcciones de borde de Diggle y Donnelly y offset areal; sí impide extrapolar estadísticas de ciclo completo para tormentas que entran o salen del Pacífico sin ampliar W.

---

## Diapositiva 47/55 — BLOQUE VII · CONCLUSIONES: Cinco conclusiones verificadas (1:1 con OE1–OE5) y cuantificación de hallazgos principales

[1. GUION DE EXPOSICIÓN ORAL]
Presentamos las conclusiones cerrando exactamente uno a uno los cinco objetivos específicos planteados al comienzo.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Cada conclusión condensa exclusivamente magnitudes observadas y pruebas ejecutadas en el repositorio.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
C4 y C5 se combinan en el último cuadrante integrando Soporte II espacial avanzado y Soporte III geoestadístico y bayesiano.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Todas las afirmaciones están respaldadas por archivos de salida JSON, pruebas automatizadas en Rust/Python y tablas anexas.

[5. ADVERTENCIAS Y LIMITACIONES]
Ninguna conclusión extrapola relaciones de causalidad física más allá de las asociaciones estadísticas y predictivas demostradas.

[6. TRANSICIÓN]
Veamos las contribuciones científicas, aplicaciones prácticas y recomendaciones operativas.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cuál es la cifra más representativa del cambio de soporte en todo el estudio? R: La expansión mediana de 7.55× en área CCS (hasta 149.5 celdas/sistema), que dispara φ̂ de 56 a 680 y derrumba LISA-FDR de 288 celdas a 0 en GADM.

---

## Diapositiva 48/55 — BLOQUE VII · CONTRIBUCIONES: Contribuciones metodológicas, aplicaciones operativas y recomendaciones técnicas

[1. GUION DE EXPOSICIÓN ORAL]
Más allá de los números específicos de Colombia 2001–2020, este trabajo deja herramientas y recomendaciones metodológicas transferibles.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Las tarjetas destacan el aporte técnico-reproducible, la utilidad práctica para diseño de mallas de alerta temprana y cuatro reglas de oro metodológicas.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La separación entre frecuencia de cobertura nubosa y severidad pluvial localizada evita asignar alertas extremas uniformes en zonas donde los yunques fríos no producen las mayores tasas de lluvia.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Recomendación firme para futuros análisis: nunca publicar LISA únicamente sobre divisiones político-administrativas gruesas sin verificar la pérdida de potencia FDR.

[5. ADVERTENCIAS Y LIMITACIONES]
La aplicación operativa en tiempo real requeriría acoplar este motor estadístico a ingestas continuas GOES/IMERG.

[6. TRANSICIÓN]
Cerramos las recomendaciones con la agenda futura de investigación y los cuatro manuscritos Q1/Q2 derivados.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo puede usar esto un organismo hidrometeorológico? R: Adoptando mallas regulares de ~20 km o cuencas hidrográficas para monitoreo LISA/GPC en lugar de promedios departamentales que diluyen núcleos extremos.

---

## Diapositiva 49/55 — BLOQUE VII · AGENDA FUTURA: Líneas futuras de investigación: incorporación de DEM/ERA5 y cuatro manuscritos Q1/Q2 planificados

[1. GUION DE EXPOSICIÓN ORAL]
Toda tesis o proyecto doctoral maduro no termina al cerrar la primera publicación, sino que traza un programa de investigación sostenible.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Aquí resumimos tanto las mejoras físicas pendientes (DEM, ERA5, GP espacio-temporales) como la cartera de cuatro artículos derivados del programa editorial del libro.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Cada artículo derivado ataca una pregunta y geometría distinta para evitar por completo el autoplagio o la fragmentación redundante ('salami slicing').

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Nótese que el nuevo Capítulo 4 (Kriging y GP) fortalece directamente al Artículo C sobre severidad pluvial y abre camino a modelado GP espacio-temporal.

[5. ADVERTENCIAS Y LIMITACIONES]
Las cifras base de metrología para el Artículo D (108,484 registros QC y 77 corridas de sensibilidad) ya están íntegramente auditadas en el repositorio.

[6. TRANSICIÓN]
Entramos ahora en el Bloque VIII: Referencias APA 7 y Anexos técnicos de trazabilidad y reproducibilidad.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cuál mejora física tendría mayor impacto inmediato sobre Kriging/GP de P_max? R: Incorporar altitud, exposición de ladera (DEM) y flujos de humedad en 850 hPa como covariables en UK y GP ARD.

---

## Diapositiva 50/55 — BLOQUE VIII · REFERENCIAS I: Bibliografía verificada APA 7 (Parte 1/2): Climatología de MCS, ATRACKCS y Procesos Puntuales

[1. GUION DE EXPOSICIÓN ORAL]
Estas dos láminas de referencias documentan las fuentes primarias que sustentan datos, física atmosférica y estadística espacial.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Esta primera parte cubre el dataset Zenodo, el software ATRACKCS, la literatura meteorológica de MCS y los fundamentos de procesos puntuales.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Todas las referencias fueron auditadas en BibTeX con DOI o enlace institucional verificable.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Separamos con claridad qué proviene del dataset externo, del software ATRACKCS, de literatura revisada por pares y de los cálculos propios de este proyecto.

[5. ADVERTENCIAS Y LIMITACIONES]
La lista íntegra de las 57 citas en formato APA 7 completo reside en bibliografia/referencias_apa7.md.

[6. TRANSICIÓN]
Continuamos con las referencias de GLMs, Econometría Espacial, Geoestadística y Procesos Gaussianos.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el proyecto distingue 57 referencias en el libro y 59 en el modal del dashboard? R: Porque el inventario base references.json incluye guías/paquetes auxiliares de R/Python mientras el BibTeX del libro consolida las 57 fuentes primarias.

---

## Diapositiva 51/55 — BLOQUE VIII · REFERENCIAS II: Bibliografía verificada APA 7 (Parte 2/2): GLMs, COSP/MAUP, Econometría Espacial, Kriging y GP

[1. GUION DE EXPOSICIÓN ORAL]
Completamos la bibliografía con las referencias de modelación lineal generalizada, econometría espacial, geoestadística clásica y aprendizaje bayesiano con Procesos Gaussianos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Se destacan las obras de Gotway & Young (COSP), Anselin (LM y LISA), LeSage & Pace (impactos SDM), Riebler (BYM), Cressie (variogramas robustos), Rasmussen & Williams (GPML) y Møller (LGCP).

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Adicionalmente se documentan las guías curriculares del profesor Edier Aristizábal en la Universidad Nacional de Colombia (#/10 a #/24).

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Toda cita incluida en el cuerpo de las diapositivas tiene entrada exacta y DOI/enlace comprobado en el repositorio BibTeX.

[5. ADVERTENCIAS Y LIMITACIONES]
Los enlaces se preservan también en tablas/referencias_apa7.md para consulta directa sin abrir el código.

[6. TRANSICIÓN]
En los cuatro anexos finales (S52–S55) entregamos sensibilidad completa en 11 ejes, equivalencia GP↔variograma, auditoría de trazabilidad y reproducibilidad.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Faltó alguna referencia usada en el código que no esté en BibTeX? R: No; scripts/build_jupyter_book.py valida automáticamente 100% de las claves citadas contra references_book.bib.

---

## Diapositiva 52/55 — ANEXO A · SENSIBILIDAD: Anexo A · Auditoría de sensibilidad metodológica: 77 corridas sistemáticas en 11 ejes

[1. GUION DE EXPOSICIÓN ORAL]
El Anexo A documenta la robustez numérica de las decisiones de diseño mediante 77 ejecuciones controladas.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La Figura A.1 cuantifica en el panel (a) qué ejes generan mayor variación porcentual relativa (DBSCAN y MAUP dominan) y en (b) la distribución de estabilidad.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Para cada eje se mantuvo fija la semilla y se midió Δ% contra la configuración base oficial.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Hallazgo tranquilizador: excluir el 65.85% de registros que tocan borde o usar núcleo interior de W sube ligeramente R de 0.6403 a ~0.691–0.698, pero nunca cambia la conclusión de agrupamiento.

[5. ADVERTENCIAS Y LIMITACIONES]
La matriz completa de 77 filas se entrega en tablas/15_matriz_sensibilidad_77_corridas.csv.

[6. TRANSICIÓN]
En el Anexo B resumimos las variables maestras y el diccionario algebraico exacto entre Kriging y GP.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Por qué el Eje 4 (DBSCAN) concentra 35 de las 77 corridas? R: Porque combina una malla completa de radios ε y umbrales minPts debido a su transición crítica de percolación.

---

## Diapositiva 53/55 — ANEXO B · DICCIONARIO: Anexo B · Variables clave del inventario (25 cols.) y diccionario matemático Variograma ↔ Kernel GP

[1. GUION DE EXPOSICIÓN ORAL]
El Anexo B sirve como hoja de referencia rápida sobre las variables de entrada/salida y el puente algebraico exacto entre geoestadística y Procesos Gaussianos.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Las primeras cuatro filas sintetizan la arquitectura de variables del Parquet maestro y las derivadas espaciales; las tres inferiores fijan el diccionario paramétrico exacto.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
El diccionario evita errores clásicos de comparación cuando librerías de Kriging parametrizan por rango práctico a (95% del umbral) y librerías GP parametrizan por longitud de escala característica ℓ.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Todas las comprobaciones empíricas verificaron correlación r = 1.000000 entre ambos estimadores.

[5. ADVERTENCIAS Y LIMITACIONES]
Se recuerda que las covariables offline excluyen DEM externo.

[6. TRANSICIÓN]
Pasamos al Anexo C con el resumen de auditoría integral y trazabilidad del dashboard.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Qué ocurre con el factor √6 si alguien usa 1-exp(-h²/a²)? R: Entonces la equivalencia cambia a ℓ = a/√2; por eso es indispensable inspeccionar la fórmula exacta implementada en el código fuente.

---

## Diapositiva 54/55 — ANEXO C · TRAZABILIDAD: Anexo C · Matriz sinóptica de trazabilidad: 28 módulos UI y 33 rutas API cubiertos al 100%

[1. GUION DE EXPOSICIÓN ORAL]
El Anexo C demuestra que ningún análisis ni archivo del dashboard quedó fuera de esta presentación sin ser inventariado y trazado.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
La tabla resume la vinculación por bloque entre capítulos de la interfaz React, rutas API del servidor Rust, diapositivas de esta presentación y estado de verificación.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
Destaca también el registro explícito de elementos especiales como HDBSCAN o normalized_lifecycle.json que requieren trazabilidad diferenciada entre UI y backend.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Verificación automática confirmada mediante 12/12 checks de paridad curricular y 10/10 pruebas de integración en Rust.

[5. ADVERTENCIAS Y LIMITACIONES]
Los detalles fila por fila se entregan en las 4 hojas del libro Excel de trazabilidad.

[6. TRANSICIÓN]
Cerramos en la diapositiva 55 con el protocolo completo de reproducibilidad y los 10 entregables finales.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo puede un revisor verificar cualquier número de esta presentación en 10 segundos? R: Abriendo Matriz_Trazabilidad_Dashboard_PPTX.xlsx, buscando el número de diapositiva y leyendo el archivo JSON/CSV exacto indicado en la columna Fuente.

---

## Diapositiva 55/55 — ANEXO D · REPRODUCIBILIDAD: Anexo D · Paquete autónomo reproducible y guía de los 10 entregables finales

[1. GUION DE EXPOSICIÓN ORAL]
Concluimos presentando el inventario completo de los diez entregables autónomos organizados bajo presentacion_cientifica/.

[2. EXPLICACIÓN DE FIGURAS Y TABLAS]
Cada fila identifica el archivo exacto, su estándar técnico (300 DPI, PDF vectorial, APA 7, Excel multi-hoja) y el script determinístico con rutas relativas que lo produce.

[3. FUNDAMENTO CIENTÍFICO Y MATEMÁTICO]
La presentación fue exportada a PDF mediante Microsoft PowerPoint 16.0 y verificada visualmente página por página en qa_renders/ para garantizar cero superposiciones ni textos cortados.

[4. INTERPRETACIÓN Y DISTINCIÓN EPISTEMOLÓGICA]
Todo valor numérico se lee dinámicamente desde los archivos JSON y CSV verificados del dashboard (:3200).

[5. ADVERTENCIAS Y LIMITACIONES]
Agradecemos al jurado o auditor por su atención; quedo atento a preguntas técnicas o metodológicas.

[6. TRANSICIÓN]
Fin de la exposición.

[7. POSIBLES PREGUNTAS DEL JURADO Y RESPUESTAS SUSTENTADAS]
P: ¿Cómo puedo regenerar todo el paquete en otro computador? R: Clonar el repositorio, contar con el entorno Python (matplotlib, pandas, python-pptx, openpyxl) y ejecutar run_all.py desde la raíz del proyecto.

---
