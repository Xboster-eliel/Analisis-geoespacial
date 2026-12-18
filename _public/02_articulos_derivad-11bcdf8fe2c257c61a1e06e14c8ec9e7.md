---
title: "Invitación a investigar: guía práctica para cuatro artículos derivados (Q1/Q2)"
---

# Invitación a investigar: guía práctica para cuatro artículos derivados (Q1/Q2)

El artículo base descrito en la sección anterior responde con rigor la pregunta sobre el cambio de soporte geométrico entre centroides y envolventes CCS. Precisamente por haber acotado con exactitud su alcance, **el repositorio del proyecto conserva una riqueza científica enorme ya calculada o lista para explotar**, capaz de sostener **cuatro artículos originales independientes** para revistas Q1 y Q2 sin repetir hipótesis, tablas ni figuras del manuscrito base.

Este documento está escrito como una **invitación abierta y práctica** para tesistas, coinvestigadores y colaboradores que deseen liderar cualquiera de estos cuatro manuscritos. Para cada uno encontrarás la pregunta científica que lo vuelve publicable, los archivos verificados de partida que ya existen en el proyecto y una ruta operativa en cinco pasos para llevarlo desde los datos hasta el envío editorial.

## Panorama comparativo de los cuatro proyectos disponibles

| Código | Título de trabajo sugerido | Nivel de madurez actual de datos en el proyecto | Revistas Q1/Q2 recomendadas |
| :--- | :--- | :--- | :--- |
| **Artículo A** | Dinámica espacio-temporal, cinemática lagrangiana y modulación ENSO/MJO de MCS en Colombia | **Avanzado en ciclo diurno/estacional/exposición;** requiere acoplamiento con índices ENSO/MJO externos | *Journal of Climate* (Q1), *Climate Dynamics* (Q1), *Int. J. Climatology* (Q1) |
| **Artículo B** | Procesos puntuales inhomogéneos, marcados y bivariados de núcleos extremos de lluvia convectiva | **Avanzado:** 41 pruebas Monte Carlo en `spatstat`/`GET` ya ejecutadas en `outputs/part_01/tables/` | *Spatial Statistics* (Q1), *SERRA* (Q1), *Water Resources Research* (Q1) |
| **Artículo C** | Cobertura nubosa frente a severidad pluviométrica (`mean_max_pp`): regímenes divergentes y zonificación de riesgo | **Casi completo en modelado areal:** ramas `mean_max_pp` ya corridas en JSON junto a `HDBSCAN`, `KNN` y MAUP | *Journal of Hydrology* (Q1), *NHESS* (Q1), *Atmospheric Research* (Q1) |
| **Artículo D** | Control de calidad e incertidumbre geométrica en catálogos satelitales de MCS | **Casi completo:** 108,484 registros etiquetados en `mcs_qc.parquet` y matriz de 77 corridas en 11 ejes | *Remote Sensing of Environment* (Q1), *IJGIS* (Q1), *J. Atmos. Oceanic Technol.* (Q2) |

---

## Artículo A · Dinámica espacio-temporal, cinemática lagrangiana y modulación ENSO/MJO

### Por qué vale la pena escribirlo y qué pregunta responde

El artículo base congela 20 años de convección en una fotografía climatológica estática (`2001–2020`). Sin embargo, la atmósfera colombiana cambia de pulso cada seis horas y cada año según la fase de El Niño–Oscilación del Sur (ENSO) y de la Oscilación Madden–Julian (MJO) [@Poveda2014; @Poveda2020; @Martinez2022]. Este manuscrito responde: **¿cómo se transforman los vectores reales de propagación $(u, v, \text{dirección}, \text{velocidad})$ y las tasas normalizadas de génesis convectiva entre día y noche, entre trimestres `DEF–SON` y entre años El Niño, La Niña y fase neutra?** La hipótesis central postula que la velocidad advectiva y la orientación suroeste–noreste o Pacífico–Andes cambian de régimen entre estaciones y se intensifican por modulación del chorro del Chocó bajo fases La Niña.

### Insumos verificados que ya tenés listos en el repositorio

- **`data/climatologia_mcs_2001_2020.parquet` (`108,484` pasos horarios):** conserva intactas las variables cinemáticas lagrangianas que no se explotaron en el artículo base: desplazamiento por paso (`distance_c`), dirección azimutal (`direction`), componentes zonales y meridionales (`u`, `v`), duración total (`total_duration`), distancia recorrida (`total_distance`) y velocidad media (`mean_velocity`).
- **`data/processed/exposure_summary.parquet` (`50` estratos):** tabla de exposición válida por franjas que controla las $117$ brechas horarias del satélite mediante tasas físicas en $\text{eventos}\cdot\text{km}^{-2}\cdot\text{h}^{-1}$.
- **`dashboard/data/parametric/marked_temporal_parametric.json` y `outputs/part_01/tables/stratified_temporal_summary.csv`:** ya contienen el ciclo diurno de $24\text{ h}$ (`UTC−5`), la estacionalidad `DEF–SON`, la serie interanual 2001–2020 y la evolución horaria interna de sistemas longevos `P6.2` ($h = 1, \dots, 20$).

### Ruta clara en cinco pasos para ejecutarlo

1. **Acoplamiento climático externo:** descarga los índices mensuales ONI (NOAA) y diarios RMM1/RMM2 (MJO) para `2001–2020` y crúzalos por `time_utc` con `climatologia_mcs_2001_2020.parquet` y `exposure_summary.parquet`.
2. **Estadística circular y campos vectoriales:** calcula rosas de propagación, media y dispersión circular de `direction` y campos promedio `(u, v)` en celdas de $0.5^\circ$ o $40\text{ km}$ separados por hora local (tarde continental vs. madrugada oceánica) y trimestre.
3. **Contrastes de hipótesis dinámicos:** aplica pruebas de Watson–Williams sobre ángulos de desplazamiento, modelos lineales generalizados temporales o modelos aditivos generalizados (GAM) con estacionalidad cíclica y término ENSO/MJO sobre las tasas normalizadas.
4. **Paquete visual de alto impacto:** construye mapas de flechas vectoriales `(u, v)` por estación, diagramas de Hovmöller hora–longitud cruzando la Cordillera Occidental, compuestos de anomalía Niño menos Niña y el desacople horario entre `max_pp` y `area_tb` en `P6.2`.
5. **Frontera editorial limpia:** evita repetir tablas de sobredispersión GLM o comparaciones estáticas entre centroides y polígonos; cita al artículo base como antecedente metodológico y enfócate en la física lagrangiana y climática.

---

## Artículo B · Procesos puntuales inhomogéneos, marcados y bivariados de núcleos extremos de lluvia

### Por qué vale la pena escribirlo y qué pregunta responde

En el Capítulo 2 comprobamos que los centroides de MCS rechazan la aleatoriedad uniforme (CSR). Una objeción estadística clásica en revistas metodológicas es: *"¿ese agrupamiento obedece únicamente a que llueve más cerca de la costa y los Andes (tendencia de primer orden), o existe interacción real entre tormentas incluso después de controlar el gradiente ambiental?"* [@Baddeley2000; @Baddeley2014; @Myllymaki2017]. Este manuscrito da el salto a la estadística espacial avanzada de puntos para responder: **tras modelar la densidad heterogénea base (`IPP`), ¿persiste atracción de segundo orden (`Linhom`), acoplamiento espacial entre marcas intensivas (`Kmark`) y segregación o atracción bivariada entre lluvias extremas (`pp_10rate`) respecto al resto de eventos?**

### Insumos verificados que ya tenés listos en el repositorio

- **`outputs/part_01/tables/hypothesis_results.csv` (`41` pruebas Monte Carlo verificadas con `999` simulaciones en `R 4.5.3` / `spatstat 3.6.2` / `GET 1.0.9`):**
  - Pruebas inhomogéneas `Linhom` (`MAD`, `DCLF`, `GET_erl`): rechazan el modelo nulo inhomogéneo en `P1`, `P2` y `P3` con $p = 0.001$ (por ejemplo $T_{\text{MAD}} = 10.6793$ en `P1`).
  - Permutación por bloques de trayectoria (`P4_trajectory_block_shift_50km`): confirma que la interacción sobrevive incluso desplazando trayectorias enteras dentro de bloques toroidales de $50\text{ km}$ ($p = 0.001$).
  - Funciones marcadas (`Kmark_norm` sobre `max_pp`) y permutación restringida por trayectoria (`markcorr_track_restricted_25km` en `P4`): rechazan el etiquetado aleatorio con $p = 0.001$.
  - **Hallazgo bivariado sutil en `Lcross` sobre `pp_10rate`:** mientras el estadístico global de rango extremo `GET_erl` detecta desviación significativa en rangos específicos ($p = 0.001$ en `P1–P3`), el estadístico integral `DCLF` no rechaza ($p = 0.379$ en `P1`, $0.111$ en `P2`, $1.000$ en `P3`), un contraste metodológico ideal para discutir potencia estadística en *Spatial Statistics* o *SERRA*.
- **Tablas adicionales y núcleos extremos:** `mark_functions.csv`, `cross_type_functions.csv`, `mark_correlations.csv`, `p5_marked_subsets_comparison.csv` y las coordenadas de píxel de máxima intensidad `id_xmax`, `n_xmax_pixels` y `tb_overshoot` en `climatologia_mcs_2001_2020.parquet`.

### Ruta clara en cinco pasos para ejecutarlo

1. **Ajuste de densidad inhomogénea ampliada:** añade covariables topográficas reales (elevación SRTM/ALOS, pendiente y distancia a cordillera) al modelo PPM log-lineal de Berman–Turner en `spatstat`.
2. **Validación global con `GET` y bloques lagrangianos:** consolida las curvas $L_{\text{inhom}}(r)-r$, $g_{\text{inhom}}(r)$, $K_{\text{mark}}(r)$ y `markvario` con envolventes globales de rango extremo [@Myllymaki2017], diferenciando dónde discrepan `DCLF` y `GET_erl`.
3. **Comparación centroide CCS vs. núcleo de pico pluvial (`id_xmax`):** mide la distancia sistemática entre el centro geométrico del yunque y el núcleo real de precipitación máxima, evaluando cómo cambia la estructura bivariada `Kcross`/`pcfcross`.
4. **Modelos de interacción y agrupamiento explícitos:** ajusta procesos de Thomas, de Matérn y Log-Gaussian Cox (`LGCP`) sobre `P1` y `P4` para estimar el radio de conglomerado físico de tormentas hermanas.
5. **Frontera editorial limpia:** concéntrate en teoría de procesos puntuales marcados, inhomogéneos y bivariados sin duplicar el contraste frente al soporte areal ni los modelos econométricos `SAR/CAR`.

---

## Artículo C · Cobertura nubosa vs. severidad pluviométrica (`mean_max_pp`): regímenes y amenaza

### Por qué vale la pena escribirlo y qué pregunta responde

En hidrología operativa y gestión del riesgo existe un supuesto tentador pero peligroso: asumir que donde pasan más escudos nubosos fríos (`log_cov`) es automáticamente donde caen las lluvias más severas (`mean_max_pp`). Ya observamos en la Sección 2.6 que el tamaño del escudo nuboso (`area_tb`) no correlaciona positivamente con la lluvia media (`mean_pp`), y en las Secciones 3.6–3.8 vimos que **`mean_max_pp` obedece a leyes espaciales muchísimo más locales que la cobertura nubosa**. Este manuscrito responde: **¿por qué la severidad de lluvia convectiva extrema presenta menor difusión de derrames y mayor ajuste fisiográfico directo que la cobertura nubosa, y cómo degrada el colapso MAUP departamental la identificación de focos de amenaza?**

### Insumos verificados que ya tenés listos en el repositorio

- **Rama completa de `mean_max_pp` en `areal_heterogeneity.json` y `areal_dependence.json`:** en severidad pluvial media, OLS con polinomio espacial ya alcanza $R^2 = 0.8926\text{–}0.9677$ (frente a $0.38\text{–}0.65$ en `log_cov`), `GWR` eleva $R^2_{\text{adj}}$ a **$0.9869\text{–}0.9975$**, y `SDM` reduce la autocorrelación residual prácticamente a ruido blanco ($I = 0.0616$ en `P5` y $0.0952$ en `P4`, frente a $0.2880$ y $0.3216$ en cobertura nubosa).
- **Tipologías de densidad multi-escala y regionalización:** `dashboard/data/mentor/hdbscan_results.json` (mostrando cómo `HDBSCAN` fragmenta los sistemas longevos `P6.2` en $8$ subnúcleos con $54.4\%$ de ruido con `mcs = 50`) y `marked_clustering.json` (regionalización espacial `KNN(15)` compactando el radio espacial en $37\%$).
- **Evidencia del colapso MAUP en LISA-FDR:** pasar de $775$ celdas de $20\text{ km}$ ($170$ focos `HH` y $119$ sumideros `LL` tras corrección Benjamini–Hochberg) a $24$ polígonos departamentales destruye toda detección significativa (`0 HH / 0 LL`).

### Ruta clara en cinco pasos para ejecutarlo

1. **Reformulación física extensiva vs. intensiva:** compara espacialmente `log_cov` y `mean_max_pp` junto con `hvy_prec_frac` y `pp_10rate` por macrorregión hidroclimática (`Pacífico–Chocó`, `Caribe`, `Magdalena–Cauca`, `Catatumbo` y cordilleras).
2. **Contraste paralelo de modelos areales:** presenta las tablas completas de regímenes (Chow), `GWR/MGWR` y efectos directos/indirectos `SDM` exclusivamente centradas en `mean_max_pp` frente a `log_cov`.
3. **Zonificación operativa de amenaza (`HDBSCAN` + `KNN`):** combina los subnúcleos persistentes de `HDBSCAN` con regiones contiguas `KNN` ponderadas por severidad para proponer una macrozonificación hidrometeorológica nacional.
4. **Experimento de degradación administrativa (MAUP):** cuantifica cuánta población o infraestructura queda subestimada en los focos de riesgo (`Chocó`, `Urabá`, `Bajo Magdalena`) al usar alertas promediadas por departamento frente a grilla de $20\text{ km}$.
5. **Frontera editorial limpia:** el eje del artículo es la **amenaza pluviométrica y la escala operativa de gestión**, no el problema general de cambio de soporte punto–polígono ya cerrado en el artículo base.

---

## Artículo D · Control de calidad e incertidumbre geométrica en catálogos satelitales de MCS

### Por qué vale la pena escribirlo y qué pregunta responde

Todo algoritmo de seguimiento satelital toma decisiones geométricas y operativas cuyos sesgos rara vez se cuantifican antes de publicar climatologías [@Vila2008; @Robledo2024; @Segura2026]. ¿Qué ocurre cuando una tormenta enorme toca el borde de la ventana de estudio $W$? ¿Coincide el centroide reportado por el algoritmo de rastreo con el centro geométrico real del polígono proyectado? ¿Cuánto cambian los estadísticos si rotamos o desplazamos la malla de análisis? Este manuscrito técnico de alto valor citacional responde: **¿en qué porcentaje y magnitud sesgan los indicadores climatológicos y espaciales el truncamiento de borde, la discrepancia de centroides, la censura entre archivos anuales y las decisiones de proyección y grilla (MAUP)?**

### Insumos verificados que ya tenés listos en el repositorio

- **`data/interim/mcs_qc.parquet` (`108,484` registros revisados con `0` marcas de tiempo inválidas o duplicadas):**
  - **Truncamiento de borde:** `71,437` envolventes ($65.85\%$ del catálogo) tocan al menos un borde de la ventana $W$ (`39.40%` en el borde occidental Pacífico, `22.04%` norte, `18.81%` oriental y `16.58%` sur).
  - **Desfase de centroides:** en `107,648` registros ($99.23\%$) existe un desplazamiento medible entre el centroide almacenado en el catálogo y el centro geométrico de la envolvente convexa (`qc_centroid_geom_offset_deg`, con mediana de $0.1022^\circ$, equivalente a $\sim 11\text{ km}$).
  - **Otras banderas de metrología física:** `538` pasos afectados por censura de borde de lote temporal ($0.50\%$), `630` empates en píxeles de máxima lluvia (`id_xmax`, $0.58\%$), `397` discrepancias en volumen máximo (`0.37%`) y `174` registros con cinemática indefinida (`0.16%`).
- **`outputs/part_01/tables/sensitivity_matrix.csv` (`77` corridas verificadas en `11` ejes de sensibilidad):** cuantifica directamente cuánto cambia cada métrica espacial ante perturbaciones metodológicas (por ejemplo, Clark–Evans $R$ en `P1` sube de $0.6403$ en $W$ completo a $0.6979$ en núcleo interior recortado a $25\text{ km}$ y a $0.6906$ al excluir sistemas que tocan el borde).
- **Diagnósticos especializados en `outputs/part_01/diagnostics/`:** `crs_distortion.json` (error métrico de usar grados frente a `EPSG:9377`), `pixel_area_verification.json`, `timezone_lst_audit.json`, `kde_integral_audit.json` y `quadrat_maup_sensitivity.csv`.

### Ruta clara en cinco pasos para ejecutarlo

1. **Taxonomía empírica de errores geométricos y de frontera:** documenta la distribución espacial y por tamaño nuboso de las banderas `qc_*`, mostrando que los sistemas longevos (`P5`, `P6.2`) concentran el contacto con bordes occidentales.
2. **Experimentos de ablación y sensibilidad sobre los $11$ ejes:** evalúa cuánto varían área mediana, volumen, densidad kernel KDE, Clark–Evans y Moran $I$ entre el catálogo completo y el subconjunto libre de truncamiento de borde.
3. **Evaluación de distorsión cartográfica (`EPSG:4326` vs. `EPSG:9377`):** mide el sesgo en área, distancia y orientación de elipses SDE causado por calcular geometría euclidiana en coordenadas geográficas sin proyectar.
4. **Análisis sistemático de rotaciones, traslaciones y formas de grilla (MAUP):** explota `quadrat_maup_sensitivity.csv` para separar variación real del proceso físico frente a artefactos de agregación.
5. **Entregable práctico para la comunidad:** redacta un protocolo reproducible con reglas de filtrado y corrección de borde para investigadores que utilicen ATRACKCS, `MergeIR` o `GPM-IMERG` en dominios regionales acotados.

---

## Cómo empezar hoy: lista de verificación común para los cuatro manuscritos

Quien decida adoptar cualquiera de estos cuatro proyectos puede ahorrar meses de preparación siguiendo cinco acuerdos técnicos ya resueltos en este repositorio:

1. **Trabaja siempre en sistema métrico proyectado (`EPSG:9377`):** conserva las geometrías dentro de la ventana $W$ de $296{,}021.12\text{ km}^2$ para garantizar comparabilidad directa con los resultados del libro y del artículo base.
2. **Separa unidades físicas antes de interpretar:** distingue explícitamente magnitudes extensivas (escalan con el tamaño del sistema, como `area_tb` y `volumen_max_pp`) de magnitudes intensivas (`mean_pp`, `max_pp`, `hvy_prec_frac`).
3. **Fija semillas aleatorias y documenta correcciones múltiples:** en pruebas Monte Carlo (`spatstat`, `spdep`), fija la semilla reproducible, conserva al menos $999$ simulaciones y aplica ajuste `FDR` de Benjamini–Hochberg en comparaciones espaciales simultáneas.
4. **Prepara figuras reproducibles en doble formato (`.pdf` + `.png` a $\ge 300\text{ dpi}$):** mantén scripts con rutas relativas y evita depender de servicios externos para mapas base.
5. **Define la frontera editorial desde el primer borrador:** deja explícito qué responde tu nuevo artículo respecto al artículo base para blindar la originalidad ante editores y revisores pares Q1/Q2.
