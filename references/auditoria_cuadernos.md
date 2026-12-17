# Auditoría de Cuadernos del Profesor Edier Aristizábal y Trazabilidad Metodológica (Frente A)

## 1. Propósito y regla de atribución estricta

Este documento sintetiza la auditoría celda a celda de los dos cuadernos originales del curso *Análisis Geoespacial* del Prof. Edier Aristizábal (Universidad Nacional de Colombia, repositorio [`aristizabal_repo`](https://github.com/edieraristizabal/AnalisisGeoespacial)) y fija la frontera estricta entre los métodos originales del profesor y las extensiones estadísticas incorporadas para el análisis de sistemas convectivos ATRACKCS ampliado (Parte 1).

> **Regla de atribución estricta**: En `references/matriz_metodologica.csv` (37 filas totales) únicamente las **10 filas** con `prof_original_flag=True` corresponden a métodos literalmente presentes en los cuadernos del profesor. Las **27 filas** restantes (`prof_original_flag=False`) corresponden a extensiones metodológicas, correcciones de borde, pruebas globales Monte Carlo, análisis marcado y arquitectura reproducible introducidas para la Parte 1. Ninguna metodología ausente en los cuadernos originales se atribuye al Prof. Aristizábal.

---

## 2. Fuentes originales auditadas

| Fuente | Archivo en el curso | Celdas | Rol y contenido verificado |
|---|---|---|---|
| **Cuaderno A** (`[aristizabal_nb_10]`) | `Notebooks/Python/10_PointPatternAnalysis.ipynb` | 162 (76 Markdown, 86 Código) | Cuaderno práctico de clase sobre datos de Flickr en Tokio (`tokyo_clean.csv`, `tokyo_admin_boundaries.geojson`) y Airbnbs en San Diego (`regression_db.geojson`). Incluye `gpd.sjoin`, coropletas, `hexbin`, `seaborn.kdeplot`, bloques HTML/JS de Leaflet/Turf.js, centrografía (`mean_center`, `euclidean_median`, `std_distance`, `ellipse`), 5 envolventes, `random.poisson`, `QStatistic`, `g_test`/`f_test`, `DBSCAN` con widget `ipywidgets`, y sección final de `HDBSCAN` sin ejecutar. |
| **Cuaderno B** (`[aristizabal_libro_03]`) | `libro/03_PointPattern.ipynb` | 71 (35 Markdown, 36 Código) | Capítulo del libro guía del curso. Introduce la ontología conceptual punto fijo vs. evento estocástico en dominio aleatorio $D^*$ (Celda `B-C1`, único fragmento con notación $I(s)$), objetivos y prerrequisitos (`B-C2`), visualización básica (`hexbin`, `kdeplot`), centrografía (`B-C24..B-C41`: tendencia, dispersión y 2 envolventes), simulación CSR (`B-C43..B-C47`), `QStatistic` (`B-C48..B-C54`), `g_test`/`f_test` (`B-C55..B-C63`), `DBSCAN()` (`B-C64..B-C68`), actividades aplicadas a deslizamientos (`B-C69`) y recursos adicionales (`B-C70`). Omite `gpd.sjoin`, coropletas y bloques Leaflet/Turf.js. |

---

## 3. Reconciliación estricta con `references/matriz_metodologica.csv`

### 3.1 Métodos originales del profesor (`prof_original_flag=True`, 10 filas literales)

| `method_id` | Frente | Método literalmente presente en los cuadernos | Referencia en cuadernos / API original |
|---|---|---|---|
| `M_B02` | Frente B | Ontología conceptual punto fijo $Z(s)$ vs. evento estocástico en $D^*$ y patrón marcado | `03_PointPattern.ipynb` (`B-C1`, solo Markdown/conceptual) |
| `M_C01` | Frente C | Unión espacial puntos-polígonos y agregación irregular por área | `10_PointPatternAnalysis.ipynb` (`A-C31..A-C43`: `geopandas.sjoin`, `groupby`, `to_crs`) |
| `M_C02` | Frente C | Centrografía de tendencia no ponderada (centro medio y mediano euclidiano) | `A-C54..A-C58`, `B-C25..B-C27` (`pointpats.centrography`: `mean_center`, `euclidean_median`) |
| `M_C04` | Frente C | Centrografía de dispersión (distancia estándar y elipse estándar) | `A-C60..A-C65`, `B-C29..B-C32` (`std_distance`, `ellipse`, `matplotlib.patches.Ellipse`) |
| `M_C05` | Frente C | Envolventes descriptivas (`hull`, `alpha_shape_auto`, rectángulos y círculo mínimo) | `A-C68..A-C88`, `B-C34..B-C41` (`pointpats.centrography`, `libpysal.cg.alpha_shape_auto`) |
| `M_C06` | Frente C | Agregación exploratoria en malla hexagonal (`hexbin`) y cuadrantes (`QStatistic`) | `A-C46`, `B-C19`, `A-C100..A-C111`, `B-C49..B-C54` (`ax.hexbin`, `pointpats.QStatistic`) |
| `M_C08` | Frente C | Estimación de densidad kernel 2D (KDE) descriptiva básica | `A-C48`, `B-C22` (`seaborn.kdeplot`) |
| `M_C12` | Frente C | Simulación CSR homogénea exploratoria sin semilla aleatoria | `A-C94..A-C98`, `B-C43..B-C47` (`pointpats.random.poisson`) |
| `M_D04` | Frente D | Agrupamiento exploratorio por densidad `DBSCAN` | `A-C122..A-C145`, `B-C66..B-C68` (`sklearn.cluster.DBSCAN`) |
| `M_E02` | Frente E | Progresión didáctica en español en seis pasos | Cuadernos A y B (pregunta, concepto, código mínimo, gráfica, interpretación, transferencia) |

### 3.2 Extensiones metodológicas de la Parte 1 (`prof_original_flag=False`, 27 filas)

Las **27 filas** con `prof_original_flag=False` en `references/matriz_metodologica.csv` cubren las adaptaciones científicas y de ingeniería ausentes en los cuadernos originales:
- **Frente A (`M_A01`, `M_A02`)**: auditoría celda a celda y publicación reproducible MyST / Jupyter Book 2 con `references.bib` APA 7 verificado.
- **Frente B (`M_B01`, `M_B02b`, `M_B03`, `M_B04`, `M_B05`)**: verificación SHA-256 no destructiva, diccionario científico de datos, proyección métrica con auditoría de distorsión, ventana formal no convexa $W$ y formalización $X=\{(s_i,t_i,m_i,\mathrm{id}_i)\}$ en patrones `P1`–`P5`.
- **Frente C (`M_C02b`, `M_C03`, `M_C07`, `M_C09`, `M_C10`, `M_C11`, `M_C12b`, `M_C13`, `M_C14`, `M_C15`, `M_C16`)**: mediana de Manhattan L1, centro medio ponderado (`M_C03`, solo ejercicio en `B-C69` nunca codificado), cuadrantes con recorte exacto $Q_k \cap W$ + VMR/Morisita/Monte Carlo/MAUP, KDE acotada a $W$ con corrección de Diggle y selectores `bw.diggle`/`bw.CvL`, suavizado Nadaraya-Watson con umbral $\tau_{\min}$, `cKDTree` + Clark-Evans (Donnelly) + separación intra/inter-trayectoria, simulación CSR reproducible sobre $W$ (`spatstat.random::rpoispp`), funciones $G/F/J/K/L/g(r)$ homogéneas e inhomogéneas con correcciones de borde verificadas en `spatstat`, e inferencia Monte Carlo ($M \ge 999$) con pruebas globales (`mad.test`, `dclf.test`, `GET`) y remuestreo por trayectoria completa.
- **Frente D (`M_D01`, `M_D02`, `M_D03`, `M_D04b`, `M_D05`, `M_D06`)**: análisis marginal y recuperación verificada de área de píxel (`P5`), `markcorr`/`markvario`/`Kmark`/`Kcross`/`Lcross`/`pcfcross`, pruebas `rlabel` y permutaciones restringidas por `track_id`, calibración métrica `DBSCAN` en km (`k`-dist, ARI/silueta), estratificación temporal normalizada por exposición (UTC $\to$ UTC-5) y matriz de sensibilidad en 9 dimensiones.
- **Frente E y F (`M_E01`, `M_E02b`, `M_F01`)**: cartografía estática vectorial offline en español, redacción IMRD con ecuaciones LaTeX y auditoría científica independiente.

---

## 4. Catálogo de los 16 defectos de los cuadernos originales evitados (`D01`–`D16`)

| ID | Celdas afectadas | Defecto / bug observado en los cuadernos originales | Corrección aplicada en ATRACKCS Parte 1 |
|---|---|---|---|
| `D01` | `A-C79` | `centrography.minimum_rotated_rectangle` falla con `ModuleNotFoundError: OpenCV2` (`cv2`). | Uso de `shapely.minimum_rotated_rectangle` nativo (`shapely >= 2.0`), sin dependencia `cv2`. |
| `D02` | `A-C84..C85`, `A-C87`, `B-C41` | `from descartes import PolygonPatch` falla con `ModuleNotFoundError: No module named 'descartes'`. | Graficación nativa mediante `geopandas.GeoSeries.plot()` y `matplotlib.patches.Polygon`. |
| `D03` | `A-C85` | Bug lógico silencioso en rectángulo envolvente: `min_rect_height = min_rect_vertices[2] - min_rect_vertices[0]` repite $x_{\max}-x_{\min}$ en vez de $y_{\max}-y_{\min}$ (`[3] - [1]`). | Uso directo de geometrías `shapely` (`bounds`) y dimensiones verificadas mediante pruebas unitarias. |
| `D04` | `A-C65`, `A-C120`, `A-C128`, `A-C136`, `A-C138` | Llamadas a `numpy.rad2deg`, `numpy.median`, `numpy.round` y `pandas.Series` sin importar `numpy`/`pandas` (solo `np`/`pd`), causando `NameError` en ejecución limpia. | Módulos Python independientes en `src/point_patterns/` con importaciones explícitas y notebooks ejecutables de principio a fin. |
| `D05` | `A-C27`, `A-C31`, `A-C36`, `A-C43`, `A-C151`, `A-C158` | Mapas base retirados `Stamen.TonerLite` y `Stamen.Toner` en `contextily`. | Cartografía vectorial local offline completamente en español en `point_patterns.plotting`, sin tiles remotos. |
| `D06` | `A-C48` | `seaborn.kdeplot(..., shade=True)` usa parámetro deprecado (`FutureWarning`, removido en `seaborn >= 0.14`). | Uso de KDE acotada a $W$ (`point_patterns.kde` / `spatstat::density.ppp`) y `fill=True` cuando aplique. |
| `D07` | `A-C38` | Columna nombrada `area_sqm` tras multiplicar `.area * 1e-6` (valores reales en $\text{km}^2$, no $\text{m}^2$). | Nomenclatura explícita (`area_km2`, `eventos/km²`, `mm/h`, `m³/h`) verificada en `docs/data_dictionary.md`. |
| `D08` | `A-C25..C144`, `B-C8..C68` | Uso de Pseudo-Mercator (`EPSG:3857`, distorsión ~+23.1% lineal y ~+51.5% areal en Tokio) o grados (`EPSG:4326`) para distancias, áreas, KDE y `DBSCAN`. | Prohibición explícita de `EPSG:3857` y `EPSG:4326` como CRS de análisis; proyección métrica calibrada con auditoría de distorsión (`M_B03`). |
| `D09` | `A-C47..C48`, `B-C21..C22` | Texto KDE promete submuestra de 1,000 puntos pero ejecuta los 10,000; sin selector de ancho de banda, sin recorte a $W$ y sin distinguir densidad de intensidad. | Selectores explícitos (`bw.diggle`, `bw.CvL`, Scott), corrección de borde de Diggle sobre $W$ y separación intensidad vs. Nadaraya-Watson. |
| `D10` | `A-C100..C111`, `B-C49..C54` | `QStatistic` inconsistente: texto dice malla `3×3`, código usa `nx=200, ny=400` (A) o `nx=2, ny=2` (B), y salida conserva `3.10e-37` sin re-ejecutar; sin recorte en $W$ ni Monte Carlo. | Mallas cuadradas/hexagonales recortadas exactamente a $W$ ($A_k = |Q_k \cap W|$), esperado $E_k \propto A_k$ y prueba Monte Carlo (`M >= 999`). |
| `D11` | `A-C122`, `B-C66` | `DBSCAN()` ejecutado con hiperparámetros por defecto (`eps=0.5` m en Web Mercator, `min_samples=5`) sin justificación física. | Grilla métrica de `eps` en km, curva $k$-dist y evaluación de estabilidad (ARI, silueta, fracción de ruido) en `P1`–`P3`. |
| `D12` | `A-C126..C127` | Confusión de indexación base 0: `labels_[:5] = [-1, 0, -1, -1, -1]` interpretado en texto como "clúster 1". | Indexación explícita y distinción entre ruido (`-1`), clústeres `DBSCAN` (`0, 1, ...`) y sistemas `track_id` de ATRACKCS. |
| `D13` | `A-C94..C98`, `A-C115..C120`, `B-C43..B-C47`, `B-C58..C63` | `pointpats.random.poisson` sin semilla, `g_test`/`f_test` con `edge_correction=None`, `hull=None` (bbox en vez de $W$), sin $p$-valor ni prueba global, y texto "banda 95%/promedio" graficando todas las curvas y mediana. | Semillas determinísticas (`SeedSequence`/`set.seed`), ventana $W$ formal, correcciones `km`/`han`/`rs` e `isotropic`/`translate`/`border` en `spatstat`, y pruebas globales `MAD`/`DCLF`/`GET`. |
| `D14` | `A-C68..C120`, `B-C34..C63` | Pseudorreplicación: 419 fotos del único usuario `95795770@N00` tratadas como eventos independientes bajo CSR. | Separación estricta de `P1`–`P3` (1 punto por `track_id`) frente a `P4` (ocupación), separación `cKDTree` intra/inter-trayectoria y remuestreo por trayectoria completa. |
| `D15` | `A-C149..C160` | Celdas finales de `HDBSCAN` en San Diego sin ejecutar (`exec=None`) y contradicción `min_cluster_size=25` vs. texto "100 o más". | Ejecución integral verificada de todos los notebooks del Jupyter Book con reconciliación automatizada texto-código. |
| `D16` | `A-C3..C150`, `B-C3..C12` | Títulos mixtos inglés/español, sintaxis Sphinx/JB1 huérfana (`{cite}`, `{ref}`, `06_spatial_autocorrelation`), errata `"Ripley (1991)"` / `"David Sullivanb"` y carga remota dependiente de internet. | Redacción 100 % en español bajo MyST / Jupyter Book 2, citas válidas contra `references.bib` verificado (`ripley1988`, `osullivan2010`) y lectura local inmutable del Parquet. |
