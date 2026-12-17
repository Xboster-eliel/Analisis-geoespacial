# Bibliografía de Referencia — Parte 1 (Formato APA 7)

## Nota de verificación y trazabilidad

Todas las referencias de este documento corresponden a las **59 claves canónicas** registradas en `references.bib` y trazadas metodológicamente en `references/matriz_metodologica.csv`. Cada entrada ha sido verificada contra fuentes primarias (CrossRef/DOI, Zenodo, CRAN, *Journal of Statistical Software*, editoriales académicas y actas de *SciPy Proceedings*) evitando citas inventadas o enlaces rotos.

- **Convenciones APA 7 en español**:
  - Se emplea `(s. f.)` para los materiales docentes en línea del Prof. Edier Aristizábal que no consignan año de publicación explícito.
  - Se utiliza la conjunción `y` antes del último autor en las referencias en español.
  - Los títulos de libros, revistas y números de volumen se presentan en *cursiva*; todos los DOI se resuelven con URL canónica `https://doi.org/...`.
  - Para obras con más de 20 autores (p. ej., `virtanen2020`, con 35 autores), se aplica la regla APA 7 de listar los 19 primeros autores, puntos suspensivos (`...`) y el último autor.
- **Entorno computacional verificado (`analisis-geoespacial`)**:
  - **Python**: `3.12.16` (`pointpats 2.6.0`, `shapely 2.2.0`, `geopandas 1.2.0`, `scikit-learn 1.9.1`, `scipy 1.18.1`, `pyarrow 25.0.1`, `jupyter-book 2.1.7`, `mystmd 1.13.0`).
  - **R**: `4.5.3` (`spatstat 3.6-2`, `GET 1.0-9`, `arrow 25.0.1`, `jsonlite 2.0.0`).
  - **Compilación PDF**: `MiKTeX-XeTeX 4.16 (MiKTeX 25.12)` con `biblatex-apa`.

---

## 1. Material base del curso (Prof. Edier Aristizábal, Universidad Nacional de Colombia)

Nota de trazabilidad documental: en el repositorio del curso se distinguen dos cuadernos complementarios sobre patrones de puntos: **Cuaderno A** (`10_PointPatternAnalysis.ipynb`, 162 celdas prácticas) y **Cuaderno B** (`03_PointPattern.ipynb`, 71 celdas del libro guía). Ambos se encuentran referenciados de forma explícita y diferenciada en `references/matriz_metodologica.csv` (`prof_original_flag=True` únicamente para los métodos efectivamente implementados por el profesor).

- `[aristizabal_repo]` Aristizábal, E. (s. f.). *Análisis Geoespacial* [Repositorio de curso y cuadernos Jupyter]. Universidad Nacional de Colombia, Sede Medellín, GitHub. https://github.com/edieraristizabal/AnalisisGeoespacial
- `[aristizabal_nb_10]` Aristizábal, E. (s. f.). *10_PointPatternAnalysis.ipynb: Cuaderno práctico de análisis de patrones de puntos* [Cuaderno Jupyter]. Repositorio Análisis Geoespacial, Universidad Nacional de Colombia. https://github.com/edieraristizabal/AnalisisGeoespacial/blob/main/Notebooks/Python/10_PointPatternAnalysis.ipynb
- `[aristizabal_libro_03]` Aristizábal, E. (s. f.). Patrón de puntos (Capítulo 3). En *Análisis Geoespacial* [Libro guía]. Universidad Nacional de Colombia. https://github.com/edieraristizabal/AnalisisGeoespacial/blob/main/libro/03_PointPattern.ipynb (portal del curso en https://edieraristizabal.github.io/AnalisisGeoespacial/html/AnalisisGeoespacial.html)

---

## 2. Algoritmo ATRACKCS y literatura meteorológica sobre sistemas convectivos

- `[atrackcs_software]` Robledo, V., Mehta, N., Mejia, J., y Vergara, H. (2025). *ATRACKCS: Algorithm for TRACKing Convective Systems* (Versión 2.0.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.17388137 (repositorio en https://github.com/ATRACKCS/ATRACKCS; versión inicial v1.0 de Ramírez-Cardona et al., 2022, en https://doi.org/10.5281/zenodo.7025990; DOI de concepto v1.0 https://doi.org/10.5281/zenodo.7025989)
- `[feng2021]` Feng, Z., Leung, L. R., Liu, N., Wang, J., Houze, R. A., Jr., Li, J., Hardin, J. C., Chen, D., y Guo, J. (2021). A global high-resolution mesoscale convective system database using satellite-derived cloud tops, surface precipitation, and tracking. *Journal of Geophysical Research: Atmospheres*, *126*(8), Artículo e2020JD034202. https://doi.org/10.1029/2020JD034202
- `[feng2023]` Feng, Z., Hardin, J., Barnes, H. C., Li, J., Leung, L. R., Varble, A., y Zhang, Z. (2023). PyFLEXTRKR: A flexible feature tracking Python software for convective cloud analysis. *Geoscientific Model Development*, *16*(10), 2753–2776. https://doi.org/10.5194/gmd-16-2753-2023
- `[houze2004]` Houze, R. A., Jr. (2004). Mesoscale convective systems. *Reviews of Geophysics*, *42*(4), Artículo RG4003. https://doi.org/10.1029/2004RG000150
- `[robledo2024]` Robledo, V., Henao, J. J., Mejía, J. F., Ramírez-Cardona, Á., Hernández, K. S., Gómez-Ríos, S., y Rendón, Á. M. (2024). Climatological tracking and lifecycle characteristics of mesoscale convective systems in Northwestern South America. *Journal of Geophysical Research: Atmospheres*, *129*(19), Artículo e2024JD041159. https://doi.org/10.1029/2024JD041159

---

## 3. Fundamentos estadísticos de patrones de puntos, inferencia Monte Carlo y agrupamiento

- `[baddeley2000]` Baddeley, A. J., Møller, J., y Waagepetersen, R. (2000). Non- and semi-parametric estimation of interaction in inhomogeneous point patterns. *Statistica Neerlandica*, *54*(3), 329–350. https://doi.org/10.1111/1467-9574.00144
- `[baddeley2014]` Baddeley, A., Diggle, P. J., Hardegen, A., Lawrence, T., Milne, R. K., y Nair, G. (2014). On tests of spatial pattern based on simulation envelopes. *Ecological Monographs*, *84*(3), 477–489. https://doi.org/10.1890/13-2042.1
- `[baddeley2015]` Baddeley, A., Rubak, E., y Turner, R. (2015). *Spatial Point Patterns: Methodology and Applications with R*. Chapman and Hall/CRC. https://book.spatstat.org/
- `[berman1989]` Berman, M., y Diggle, P. J. (1989). Estimating weighted integrals of the second-order intensity of a spatial point process. *Journal of the Royal Statistical Society: Series B (Methodological)*, *51*(1), 81–92. https://doi.org/10.1111/j.2517-6161.1989.tb01750.x
- `[besag1977]` Besag, J. E. (1977). Contribution to the discussion of Dr. Ripley's paper. *Journal of the Royal Statistical Society: Series B (Methodological)*, *39*(2), 193–195. https://doi.org/10.1111/j.2517-6161.1977.tb01616.x
- `[clark1954]` Clark, P. J., y Evans, F. C. (1954). Distance to nearest neighbor as a measure of spatial relationships in populations. *Ecology*, *35*(4), 445–453. https://doi.org/10.2307/1931034
- `[cronie2018]` Cronie, O., y van Lieshout, M.-C. N. M. (2018). A non-model-based approach to bandwidth selection for kernel estimators of spatial intensity functions. *Biometrika*, *105*(2), 455–462. https://doi.org/10.1093/biomet/asy001
- `[davison1997]` Davison, A. C., y Hinkley, D. V. (1997). *Bootstrap Methods and Their Application*. Cambridge University Press. https://doi.org/10.1017/CBO9780511802843
- `[diggle1985]` Diggle, P. J. (1985). A kernel method for smoothing point process data. *Journal of the Royal Statistical Society: Series C (Applied Statistics)*, *34*(2), 138–147. https://doi.org/10.2307/2347366
- `[diggle2003]` Diggle, P. J. (2003). *Statistical Analysis of Spatial Point Patterns* (2.ª ed.). Arnold. https://www.gbv.de/dms/goettingen/355062208.pdf (registro adicional en https://books.google.com/books/about/Statistical_Analysis_of_Spatial_Point_Pa.html?id=fnFhQgAACAAJ)
- `[diggle2013]` Diggle, P. J. (2013). *Statistical Analysis of Spatial and Spatio-Temporal Point Patterns* (3.ª ed.). Chapman and Hall/CRC. https://doi.org/10.1201/b15326
- `[donnelly1978]` Donnelly, K. P. (1978). Simulations to determine the variance and edge effect of total nearest-neighbour distance. En I. Hodder (Ed.), *Simulation Studies in Archaeology* (pp. 91–95). Cambridge University Press. https://lccn.loc.gov/78051670
- `[ester1996]` Ester, M., Kriegel, H.-P., Sander, J., y Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. En *Proceedings of the Second International Conference on Knowledge Discovery and Data Mining (KDD-96)* (pp. 226–231). AAAI Press. https://aaai.org/papers/kdd96-037/
- `[loosmore2006]` Loosmore, N. B., y Ford, E. D. (2006). Statistical inference using the G or K point pattern spatial statistics. *Ecology*, *87*(8), 1925–1931. https://doi.org/10.1890/0012-9658(2006)87[1925:SIUTGO]2.0.CO;2
- `[morisita1959]` Morisita, M. (1959). Measuring of the dispersion of individuals and analysis of the distributional patterns. *Memoirs of the Faculty of Science, Kyushu University, Series E (Biology)*, *2*(4), 215–235. https://openalex.org/W3212656869 (CiNii CRID 1570291225954359808)
- `[myllymaki2017]` Myllymäki, M., Mrkvička, T., Grabarnik, P., Seijo, H., y Hahn, U. (2017). Global envelope tests for spatial processes. *Journal of the Royal Statistical Society: Series B (Statistical Methodology)*, *79*(2), 381–404. https://doi.org/10.1111/rssb.12172
- `[myllymaki2024]` Myllymäki, M., y Mrkvička, T. (2024). GET: Global envelopes in R. *Journal of Statistical Software*, *111*(3), 1–40. https://doi.org/10.18637/jss.v111.i03
- `[nadaraya1964]` Nadaraya, E. A. (1964). On estimating regression. *Theory of Probability and Its Applications*, *9*(1), 141–142. https://doi.org/10.1137/1109020
- `[north2002]` North, B. V., Curtis, D., y Sham, P. C. (2002). A note on the calculation of empirical P values from Monte Carlo procedures. *The American Journal of Human Genetics*, *71*(2), 439–441. https://doi.org/10.1086/341527
- `[openshaw1984]` Openshaw, S. (1984). *The Modifiable Areal Unit Problem* (CATMOG n.º 38). Geo Books. https://raw.githubusercontent.com/qmrg/CATMOG/Main/38-maup-openshaw.pdf (portal oficial QMRG en https://qmrg.github.io/CATMOG/)
- `[ripley1976]` Ripley, B. D. (1976). The second-order analysis of stationary point processes. *Journal of Applied Probability*, *13*(2), 255–266. https://doi.org/10.2307/3212829
- `[ripley1977]` Ripley, B. D. (1977). Modelling spatial patterns. *Journal of the Royal Statistical Society: Series B (Methodological)*, *39*(2), 172–192. https://doi.org/10.1111/j.2517-6161.1977.tb01615.x
- `[ripley1988]` Ripley, B. D. (1988). *Statistical Inference for Spatial Processes*. Cambridge University Press. https://doi.org/10.1017/CBO9780511624131
- `[scott2015]` Scott, D. W. (2015). *Multivariate Density Estimation: Theory, Practice, and Visualization* (2.ª ed.). John Wiley & Sons. https://doi.org/10.1002/9781118575574
- `[silverman1986]` Silverman, B. W. (1986). *Density Estimation for Statistics and Data Analysis*. Chapman and Hall. https://doi.org/10.1007/978-1-4899-3324-9
- `[stoyan1994]` Stoyan, D., y Stoyan, H. (1994). *Fractals, Random Shapes and Point Fields: Methods of Geometrical Statistics*. John Wiley & Sons. https://www.wiley.com/en-us/fractals-random-shapes-and-point-fields-methods-of-geometrical-statistics-p-9780471937579 (LCCN 94010488 en https://lccn.loc.gov/94010488)
- `[vanlieshout1996]` van Lieshout, M.-C. N. M., y Baddeley, A. J. (1996). A nonparametric measure of spatial interaction in point patterns. *Statistica Neerlandica*, *50*(3), 344–361. https://doi.org/10.1111/j.1467-9574.1996.tb01501.x
- `[wasserstein2016]` Wasserstein, R. L., y Lazar, N. A. (2016). The ASA statement on p-values: Context, process, and purpose. *The American Statistician*, *70*(2), 129–133. https://doi.org/10.1080/00031305.2016.1154108
- `[watson1964]` Watson, G. S. (1964). Smooth regression analysis. *Sankhyā: The Indian Journal of Statistics, Series A*, *26*(4), 359–372. https://www.jstor.org/stable/25049340
- `[yuill1971]` Yuill, R. S. (1971). The standard deviational ellipse; an updated tool for spatial description. *Geografiska Annaler: Series B, Human Geography*, *53*(1), 28–39. https://doi.org/10.1080/04353684.1971.11879353

---

## 4. Ecosistema computacional y de publicación científica

- `[baddeley2005]` Baddeley, A., y Turner, R. (2005). spatstat: An R package for analyzing spatial point patterns. *Journal of Statistical Software*, *12*(6), 1–42. https://doi.org/10.18637/jss.v012.i06
- `[cockett2024]` Cockett, R., Purves, S., Koch, F., y Morrison, M. (2024). Continuous tools for scientific publishing: Using MyST Markdown and Curvenote to encourage continuous science practices. En *Proceedings of the 23rd Python in Science Conference (SciPy 2024)* (pp. 121–136). https://doi.org/10.25080/nkvc9349
- `[get_cran]` Myllymäki, M., y Mrkvička, T. (2026). *GET: Global Envelopes* (Versión 1.0-9) [Software]. Comprehensive R Archive Network (CRAN). https://doi.org/10.32614/CRAN.package.GET (https://cran.r-project.org/package=GET)
- `[gillies_shapely]` Gillies, S., van der Wel, C., Van den Bossche, J., Taves, M. W., Arnott, J., Ward, B. C., y Shapely Contributors. (2026). *Shapely: Manipulation and analysis of geometric objects* (Versión 2.2.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.5597138
- `[jordahl_geopandas]` Fleischmann, M., Van den Bossche, J., Jordahl, K., Richards, M. J., McBride, J., Wasserman, J., Ward, B., y Wolf, L. J. (2026). *GeoPandas: Geographic pandas extensions* (Versión 1.2.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.23022944 (DOI de concepto https://doi.org/10.5281/zenodo.2585848; sitio oficial https://geopandas.org/)
- `[jupyterbook2025]` Project Jupyter, Bolyen, E., Caporaso, J. G., Cockett, R., Garside, D., Holdgraf, C., Hollands, A., Kent, J., Koch, F., Madge, J., McKay, M., Morrison, M., Pérez, F., Purves, S., Ragan-Kelley, M., Rose, B. E. J., Sharan, M., Sipőcz, B. M., van der Walt, S. J., y Whitaker, K. J. (2025). Jupyter Book 2 and the MyST Document Stack: A modular, extensible, web-native stack for authoring and publishing computational narratives. En *Proceedings of the 24th Python in Science Conference (SciPy 2025)* (pp. 173–193). https://doi.org/10.25080/hwcj9957
- `[pedregosa2011]` Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., y Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, *12*, 2825–2830. https://jmlr.org/papers/v12/pedregosa11a.html (versión arXiv en https://doi.org/10.48550/arXiv.1201.0490)
- `[pointpats_sw]` Rey, S. J., Kang, W., Wolf, L. J., Gaboardi, J., Knaap, E., Fleischmann, M., Shao, H., Seth, M., Srivastava, S., Virinchi, R., privateAGI, Palla, G., Arribas-Bel, D., Richards, M., Wu, Q., Chegini, T., y stevee404. (2026). *pointpats: Planar Point Pattern Analysis in PySAL* (Versión 2.6.0) [Software]. Zenodo. https://doi.org/10.5281/zenodo.20814583 (https://pysal.org/pointpats/)
- `[rcoreteam]` R Core Team. (2026). *R: A Language and Environment for Statistical Computing* (Versión 4.5.3) [Software]. R Foundation for Statistical Computing. https://www.r-project.org/
- `[rey2022]` Rey, S., Anselin, L., Amaral, P., Arribas-Bel, D., Cortes, R. X., Gaboardi, J. D., Kang, W., Knaap, E., Li, Z., Lumnitz, S., Oshan, T. M., Shao, H., y Wolf, L. J. (2022). The PySAL ecosystem: Philosophy and implementation. *Geographical Analysis*, *54*(3), 467–487. https://doi.org/10.1111/gean.12276
- `[spatstat_cran]` Baddeley, A., Turner, R., y Rubak, E. (2026). *spatstat: Spatial Point Pattern Analysis, Model-Fitting, Simulation, Tests* (Versión 3.6-2) [Software]. Comprehensive R Archive Network (CRAN). https://doi.org/10.32614/CRAN.package.spatstat (https://cran.r-project.org/package=spatstat)
- `[virtanen2020]` Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., Jones, E., Kern, R., Larson, E., ... SciPy 1.0 Contributors. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods*, *17*(3), 261–272. https://doi.org/10.1038/s41592-019-0686-2

---

## 5. Referencias bibliográficas citadas en los cuadernos del profesor (trazabilidad histórica y exclusiones)

Nota editorial: los textos `goodchild2007` (geografía voluntaria y fotografías georreferenciadas de Flickr en Tokio) y `dorman_webmapping` (mapeo web interactivo con Leaflet/CARTO) aparecen citados en el material original del profesor como contexto de los ejemplos de clase; **no** se emplean como fundamentos estadísticos en el análisis de sistemas convectivos ATRACKCS de la Parte 1. Asimismo, la cita informal `"Ripley (1991)"` detectada en las celdas `A-C112` y `B-C55` de los cuadernos originales corresponde en la literatura primaria a *Statistical Inference for Spatial Processes* (`ripley1988`, Cambridge University Press, 1988).

- `[bivand2013]` Bivand, R. S., Pebesma, E., y Gómez-Rubio, V. (2013). *Applied Spatial Data Analysis with R* (2.ª ed.). Springer. https://doi.org/10.1007/978-1-4614-7618-4
- `[dorman_webmapping]` Dorman, M. (2020). *Introduction to Web Mapping*. Chapman and Hall/CRC. https://doi.org/10.1201/9780429352874 (acceso web abierto en https://web-mapping.surge.sh/index.html; referencia contextual del curso excluida de la implementación estadística de la Parte 1)
- `[goodchild2007]` Goodchild, M. F. (2007). Citizens as sensors: The world of volunteered geography. *GeoJournal*, *69*(4), 211–221. https://doi.org/10.1007/s10708-007-9111-y (referencia contextual de los datos Flickr de Tokio; no aplicable a ATRACKCS)
- `[grekousis2020]` Grekousis, G. (2020). *Spatial Analysis Methods and Practice: Describe – Explore – Explain through GIS*. Cambridge University Press. https://doi.org/10.1017/9781108614528
- `[kopczewska2021]` Kopczewska, K. (Ed.). (2021). *Applied Spatial Statistics and Econometrics: Data Analysis in R*. Routledge. https://doi.org/10.4324/9781003033219
- `[osullivan2010]` O'Sullivan, D., y Unwin, D. J. (2010). *Geographic Information Analysis* (2.ª ed.). John Wiley & Sons. https://doi.org/10.1002/9780470549094
- `[rey2023]` Rey, S. J., Arribas-Bel, D., y Wolf, L. J. (2023). *Geographic Data Science with Python*. Chapman and Hall/CRC. https://doi.org/10.1201/9780429292507
- `[schabenberger2005]` Schabenberger, O., y Gotway, C. A. (2005). *Statistical Methods for Spatial Data Analysis*. Chapman and Hall/CRC. https://doi.org/10.1201/9781315275086
- `[yamagata2020]` Yamagata, Y., y Seya, H. (Eds.). (2020). *Spatial Analysis Using Big Data: Methods and Urban Applications*. Academic Press. https://doi.org/10.1016/C2016-0-02101-0

---

## Tabla de correspondencia con los cuadernos del profesor

| Bloque en cuadernos del profesor | Celdas de referencia (Cuaderno A / Cuaderno B) | Métodos originales retenidos (`prof_original_flag=True`) | Defectos documentados (`D01`–`D16`) evitados en Parte 1 | Extensiones científicas incorporadas (`prof_original_flag=False`) |
|---|---|---|---|---|
| Ontología espacial e introducción | `B-C1`..`B-C12` | Distinción entre campo fijo $Z(s)$ y proceso puntual en dominio aleatorio (`M_B02`), progresión didáctica en seis pasos (`M_E02`) | `D08`, `D16` | Diccionario científico de datos (`M_B02b`), formalización $X=\{(s_i,t_i,m_i,\mathrm{id}_i)\}$, proyección métrica con auditoría de distorsión (`M_B03`), ventana $W$ no convexa (`M_B04`), patrones P1–P5 (`M_B05`), redacción IMRD + Jupyter Book 2/MyST (`M_E02b`) |
| Unión espacial y agregación poligonal | `A-C31`..`A-C43` | Conteo en polígonos `sjoin` y densidad normalizada por área (`M_C01`) | `D05`, `D07`, `D08` | Unidades métricas verificadas ($\text{eventos/km}^2$), cartografía vectorial offline en español (`M_E01`) |
| Visualización hexagonal y KDE inicial | `A-C46`..`A-C48` / `B-C18`..`B-C23` | Agregación hexagonal exploratoria (`M_C06`) y KDE 2D básica como referencia visual (`M_C08`) | `D06`, `D07`, `D08`, `D09`, `D10` | KDE acotada a $W$ con corrección de Diggle y selectores `bw.diggle`/`bw.CvL` (`M_C09`), suavizado Nadaraya-Watson con umbral $\tau_{\min}$ (`M_C10`) |
| Centrografía y envolventes | `A-C54`..`A-C88` / `B-C24`..`B-C41` | Centro medio y mediana euclidiana (`M_C02`), distancia y elipse estándar (`M_C04`), envolventes descriptivas (`M_C05`) | `D01`, `D02`, `D03`, `D04`, `D08`, `D14` | Mediana de Manhattan L1 (`M_C02b`), centro medio ponderado por marcas (`M_C03`, solo ejercicio teórico en `B-C69`), reemplazo de `OpenCV2`/`descartes` por `shapely`, separación P1–P3 |
| Simulación CSR y cuadrantes | `A-C94`..`A-C111` / `B-C42`..`B-C54` | Simulación Poisson homogénea exploratoria sin semilla (`M_C12`) y mallas `hexbin`/`QStatistic` (`M_C06`) | `D08`, `D10`, `D13`, `D14` | Simulación CSR reproducible acotada a $W$ (`M_C12b`), recorte exacto $Q_k \cap W$, esperado proporcional al área $E_k$, VMR, Morisita $I_\delta$, prueba Monte Carlo y sensibilidad MAUP (`M_C07`) |
| Vecinos cercanos y funciones de distancia | `A-C113`..`A-C120` / `B-C55`..`B-C63` | `knn(1)` y noción de funciones $G$/$F$ sin corrección (`M_C11`, `M_C13` parcial) | `D04`, `D08`, `D13`, `D14` | `cKDTree` sin matriz $N\times N$, Clark-Evans con Donnelly, separación intra/inter-trayectoria (`M_C11`), `spatstat` $G/F/J/K/L/g(r)$ homogéneas e inhomogéneas (`M_C13`–`M_C15`), pruebas globales MAD/DCLF/GET y remuestreo por trayectoria (`M_C16`) |
| Agrupamiento por densidad DBSCAN | `A-C122`..`A-C145` / `B-C64`..`B-C68` | Uso exploratorio de `DBSCAN` (`M_D04`) | `D04`, `D08`, `D11`, `D12`, `D15` | Grilla métrica en km, codo $k$-dist, estabilidad ARI/silueta, distinción DBSCAN vs. KDE vs. `track_id` (`M_D04b`), análisis marcado (`M_D01`–`M_D03`), estratificación temporal normalizada (`M_D05`), sensibilidad en 9 ejes (`M_D06`) |
