"""Constructores del Programa editorial independiente (artículo base y guía a cuatro artículos derivados Q1/Q2)."""
from __future__ import annotations

from .nb_helpers import write_markdown


def build_programa_editorial() -> list[str]:
    """Genera las páginas de ``programa_editorial/`` sin numeración de capítulo."""
    written: list[str] = []

    write_markdown(
        "programa_editorial/index.md",
        r"""
        ---
        title: "Programa editorial: artículo base y manuscritos derivados"
        ---

        # Programa editorial: artículo base y manuscritos derivados

        Los capítulos metodológicos del libro consolidan una base empírica completa sobre los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) en Colombia durante 2001–2020: **11,531 trayectorias** y **108,484 pasos horarios** proyectados en `EPSG:9377`, procesados tanto como centroides geométricos (**Soporte I**), mediante envolventes convexas del escudo nuboso frío (**Soporte II**) y como campos continuos sobre píxeles físicos $P_{\max}$ mediante geoestadística Kriging y Procesos Gaussianos (**Soporte III**, Capítulo 4). Este apartado editorial independiente traslada ese capital analítico al plano de la publicación científica internacional en dos documentos complementarios (señalando también cómo el nuevo Capítulo 4 refuerza el Artículo C sobre severidad pluvial y abre espacio para un eventual estudio geoestadístico/GP sin solapar el manuscrito base):

        - **Artículo científico base en curso:** expone con detalle de qué trata el manuscrito principal ya redactado para *Atmospheric Research* (Elsevier, Q1), cuál es su contexto hidrometeorológico y metodológico, qué secuencia argumental sigue, cuál es su pregunta problema, cómo formula las hipótesis ($H_0$ frente a $H_1$) con sus pruebas estadísticas y qué resultados verificados sostiene.
        - **Invitación a investigar y guía para cuatro artículos derivados (Q1/Q2):** abre cuatro rutas concretas de investigación que aprovechan datos, tablas y diagnósticos ya disponibles en el repositorio, explicando paso a paso cómo formular cada manuscrito nuevo sin repetir ni superponerse con el artículo base.

        ## Arquitectura de cinco publicaciones sin solapamiento

        | Publicación | Pregunta central diferenciada | Geometría y variable objetivo principal | Frontera editorial respecto al artículo base |
        | :--- | :--- | :--- | :--- |
        | **Artículo Base** *(borrador ES completo)* | ¿Cómo altera el cambio de soporte geométrico la detección de agrupamiento, la sobredispersión GLM, la no estacionariedad y los derrames espaciales? | Centroides vs. envolventes convexas CCS; conteos y cobertura $\ln(1 + C_u)$ | Fija la referencia metodológica estática 2001–2020 entre Soporte I y Soporte II |
        | **Artículo A** *(Dinámica y ENSO/MJO)* | ¿Cómo cambian por hora local, trimestre y fases ENSO/MJO las tasas normalizadas y los vectores lagrangianos de propagación? | Trayectorias horarias completas (`u`, `v`, dirección, velocidad) y exposición válida | Introduce dimensión dinámica estacional/diurna/climática ausente en el estudio base |
        | **Artículo B** *(Procesos puntuales avanzados)* | Tras remover la tendencia de primer orden (`IPP`), ¿qué interacción de segundo orden, acoplamiento de marcas y segregación persiste en lluvias extremas? | Núcleos puntuales (`P1`–`P4`, `id_xmax`) y marcas físicas (`max_pp`, `pp_10rate`) | Profundiza en teoría estadística de procesos inhomogéneos, marcados y bivariados |
        | **Artículo C** *(Severidad pluvial y riesgo)* | ¿Por qué la severidad de lluvia (`mean_max_pp`) responde a regímenes y derrames distintos a la cobertura nubosa, y cómo colapsa MAUP la alerta? | Malla $20\text{ km}$ vs. $24$ departamentos; `mean_max_pp`, `HDBSCAN` y `KNN` | Sustituye la variable cobertura por severidad de lluvia y zonificación operativa |
        | **Artículo D** *(Metrología e incertidumbre)* | ¿En cuánto sesgan las climatologías satelitales MCS el contacto con bordes, el desfase de centroides, la censura de lotes y la partición MAUP? | Banderas de calidad `qc_*` en `108,484` pasos y `77` corridas de sensibilidad | Se dedica a control metrológico, sesgos de muestreo y protocolo de depuración |
        """,
    )
    written.append("programa_editorial/index.md")

    write_markdown(
        "programa_editorial/01_articulo_base_actual.md",
        r"""
        ---
        title: "El artículo científico base en curso (Atmospheric Research, Q1)"
        ---

        # El artículo científico base en curso (*Atmospheric Research*, Q1)

        Antes de abrir líneas nuevas conviene comprender con claridad qué ya resuelve y protege el **manuscrito científico base**, redactado íntegramente en español en formato IMRaD como etapa previa a la revisión humana y a su traducción técnica al inglés para envío a revista Q1.

        ## Ficha técnica y contexto observacional

        El manuscrito está diseñado conforme al perfil editorial de ***Atmospheric Research*** (Elsevier, cuartil Q1 en *Atmospheric Science*). Su estructura contempla un resumen de hasta $250$ palabras, cinco aspectos destacados (*Highlights* de máximo $85$ caracteres), una extensión objetivo entre $5{,}500$ y $9{,}500$ palabras, seis figuras principales en el cuerpo (`fig01`–`fig06`), cinco tablas maestras (`table01`–`table05`), siete anexos técnicos (`A`–`G`) acompañados de nueve figuras complementarias (`figA01`–`figA09`) y las declaraciones obligatorias de autoría CRediT, conflicto de intereses, disponibilidad abierta de datos y uso de herramientas asistidas.

        Desde el punto de vista geofísico, el estudio contextualiza los MCS sobre Colombia y sus cuencas marítimas del Pacífico y el Caribe [@Houze2004; @Velasco1987; @Roca2014] bajo la interacción del desplazamiento estacional de la Zona de Convergencia Intertropical, el chorro de bajo nivel del Chocó, los alisios del Caribe, las ondas del este, los canales amazónicos y la orografía de las tres cordilleras andinas [@Poveda2014; @Poveda2020; @Yepes2019; @Zuluaga2015; @Jaramillo2017]. Para caracterizarlos se emplea la climatología satelital horaria 2001–2020 publicada en Zenodo ([doi:10.5281/zenodo.22899270](https://doi.org/10.5281/zenodo.22899270), [@Segura2026]), obtenida con el algoritmo *Automated Tracking of Convective Systems* (ATRACKCS modificado) [@Robledo2024; @atrackcs_software]. El conjunto completo comprende **11,531 trayectorias** y **108,484 pasos horarios** proyectados en coordenadas métricas `EPSG:9377` dentro de una ventana de estudio fija $W$ de $296{,}021.12\text{ km}^2$ (perímetro $|\partial W| = 2{,}189.80\text{ km}$), evaluados sobre siete muestras del ciclo de vida convectivo (`P1` a `P6.2`), una malla regular de $775$ celdas ($20 \times 20\text{ km}$) y $24$ unidades territoriales y marítimas GADM 4.1.

        ## Tres brechas científicas que responde el manuscrito

        La introducción del artículo articula tres vacíos concretos detectados en la literatura contemporánea sobre convección mesoescalar en el norte de Suramérica [@Salas2024; @Serna2018; @Rehbein2018]:

        1. **Brecha de soporte geométrico (COSP y MAUP):** buena parte de los trabajos previos representa cada MCS únicamente por su centroide geométrico puntual [@Feng2023; @Robledo2024]. Cuando la envolvente convexa del escudo nuboso frío (*Cold Cloud Shield*, CCS, $T_b \le 225\text{ K}$) cubre decenas de miles de kilómetros cuadrados, reducirla a un punto activa sesgos severos de cambio de soporte (*Change of Support Problem*, COSP) [@Gotway2002; @Gelfand2001] y de unidad areal modificable (MAUP) [@Fotheringham1991]. En la actualidad faltaba una evaluación paralela de ambos soportes sobre Colombia en un marco reproducible [@Bivand2022; @Rey2022].
        2. **Brecha en sobredispersión GLM y ceros estructurales:** al pasar de conteos puntuales a intersecciones de polígonos nubosos extensos sobre celdas de mesoescala, desaparecen las celdas vacías (`0.0%` de ceros brutos) y se multiplica la sobredispersión frente al supuesto Poisson [@VerHoef2007; @Zeileis2008]. Esto invalida las formulaciones cero-infladas aplicadas sobre conteos totales y exige reformular los modelos ZIP/ZINB sobre **excedencias discretas extremas** ($P_{90}$) evaluadas mediante la prueba de [@Vuong1989; @Lambert1992].
        3. **Brecha de articulación entre heterogeneidad local y derrames autorregresivos:** los ajustes globales OLS o GLM dejan autocorrelación espacial residual muy alta. Sin embargo, en meteorología regional aplicada rara vez se integran dentro de un mismo diseño el análisis local LISA con control de falsos descubrimientos FDR [@Anselin1995; @Benjamini1995], los diagnósticos de Anselin [@Anselin1988b], la regresión geográficamente ponderada multiescala (GWR/MGWR) [@Brunsdon1996; @Fotheringham2017; @Oshan2019], la taxonomía autorregresiva SDM e impactos de LeSage–Pace [@Elhorst2010; @LeSage2014] y los campos condicionales CAR/ICAR/Leroux/BYM [@Riebler2016].

        ## Secuencia argumental, pregunta problema, tesis y objetivos

        El artículo desarrolla una **secuencia argumental deductiva en cuatro eslabones**: comienza caracterizando la geometría de centroides puntuales en Soporte I; continúa midiendo cómo se distorsionan la calibración logística, la sobredispersión y la inflación de ceros al migrar las cinco familias GLM hacia envolventes CCS en Soporte II; demuestra después que los residuales areales rompen la independencia y la estacionariedad global (mediante Moran, LISA-FDR, Chow, análisis multinivel y GWR/MGWR); y culmina separando cuánto responde a derrames espaciales entre celdas vecinas (`SDM`) y cuánto a estructura latente departamental (`ICAR/BYM`).

        - **Pregunta problema central:** ¿En qué medida la transición de soporte geométrico espacial desde centroides geométricos hacia envolventes convexas del escudo nuboso frío altera la detección de agrupamiento, la sobredispersión de conteos, la no estacionariedad espacial y el acoplamiento autorregresivo de los sistemas convectivos de mesoescala en Colombia durante 2001–2020?
        - **Tesis central:** La representación puntual captura con nitidez la iniciación y deriva convectiva sobre la vertiente Pacífico–Chocó y los valles andinos, pero subestima la exposición areal real; al pasar a envolventes convexas CCS sobre celdas de $20 \times 20\text{ km}$ y $24$ departamentos, las áreas medianas se expanden casi ocho veces (con progreso normalizado estructurado entre génesis andina y madurez marítima), multiplican por un orden de magnitud la sobredispersión Poisson, eliminan los ceros brutos y muestran que más de nueve décimas partes de la estructura areal residual obedecen a regímenes no estacionarios y derrames espaciales gobernados por `GWR/MGWR`, `SDM` e `ICAR/BYM`.
        - **Objetivo general:** Evaluar comparativamente la estructura espacial multiescalar, la sobredispersión de conteos, la heterogeneidad no estacionaria y la dependencia autorregresiva de los MCS en Colombia (2001–2020) bajo dos soportes geométricos complementarios: centroides geométricos puntuales y envolventes convexas del escudo nuboso frío.
        - **Objetivos específicos:**
          1. **OE1 (Soporte I puntual):** cuantificar la geometría de primer y segundo orden de centroides en `P1`–`P6.2` mediante elipses SDE, desplazamiento neto, razón de Clark–Evans, funciones $L(r)-r$, $G(r)$ y $F(r)$, densidad KDE, DBSCAN y agrupamiento marcado.
          2. **OE2 (Contraste GLM entre soportes):** comparar desempeño predictivo y relación varianza–media de cinco familias GLM (Gaussiano OLS, Logístico, Poisson, NB2 y ZIP/ZINB) entre conteos puntuales y cobertura de envolventes CCS sobre $775$ celdas.
          3. **OE3 (Exploración areal y heterogeneidad):** caracterizar autocorrelación global y local (`I` de Moran y `LISA-FDR`), regímenes continentales y marítimos, varianza jerárquica multinivel y coeficientes locales `GWR/MGWR` sobre cobertura equivalente $\ln(1 + C_u)$.
          4. **OE4 (Dependencia autorregresiva y campos condicionales):** identificar dentro de la jerarquía anidada `OLS` a `GNS` (impactos de LeSage–Pace) y en la familia `CAR` (`Proper CAR`, `ICAR`, `Leroux` y `BYM`) los modelos estructurales que mejor capturan el acoplamiento espacial.

        ## Hipótesis científicas y matriz de pruebas estadísticas

        El artículo contrasta de manera estricta la **hipótesis nula ($H_0$)** de invarianza estadística entre soportes geométricos (según la cual pasar de centroides a envolventes CCS no alteraría la dispersión de conteos, la discriminación logística ni la autocorrelación residual, haciendo redundantes a `GWR/MGWR` y `SDM/CAR`) frente a la **hipótesis alternativa ($H_1$)** de transformación estructural significativa en dispersión, discriminación, no estacionariedad y derrames espaciales.

        | Objetivo | Prueba o criterio estadístico | Umbral / regla de decisión | Evidencia numérica verificada (`P1–P6.2`) | Dictamen |
        | :--- | :--- | :--- | :--- | :--- |
        | **OE1** | Clark–Evans $R$ con corrección Donnelly + $199$ simulaciones Monte Carlo | $R \neq 1$ y $p_{\text{MC}} \le 0.05$ | $R \in [0.201, 0.670]$, $p_{\text{MC}} \le 0.02$ en todas las fases ($z = -72.42$ en `P1`) | Se rechaza $H_0$ (fuerte agrupamiento) |
        | **OE1** | Funciones de segundo orden $K(r)/L(r)-r$, $G(r)$, $F(r)$ y `pcf` frente a $99$ envolventes CSR | Curva observada fuera de envolvente MC ($p \le 0.01$) | $L(r)-r > 0$ y $g(r) \gg 1$ en todas las escalas cortas y medias dentro de $W$ | Se rechaza $H_0$ (atracción espacial) |
        | **OE2** | Dispersión Pearson $\hat{\phi}$, razón de verosimilitud Poisson vs. NB2 ($\Delta\text{AIC}$) y `AUC-ROC` (`5-Fold CV`) | $\hat{\phi} \gg 1$, caída de $\text{AIC}$ y ganancia sostenida de `AUC` | $\hat{\phi}$ salta de $5.97\text{–}56.34$ (I) a $41.83\text{–}680.08$ (II); $\text{AUC}$ sube hasta $0.9476\text{–}0.9923$ | Se rechaza $H_0$ (COSP altera varianza) |
        | **OE2** | Prueba de Vuong (`ZINB` vs. `NB2`) sobre excedencias extremas $P_{90}$ | $|z_{\text{Vuong}}| > 1.96$ ($\alpha = 0.05$) | En Soporte II, $z \in [+9.52, +12.74]$ en todas las fases (`+12.14` en `P1`) | Se rechaza $H_0$ (exige ZINB en exc.) |
        | **OE3** | $I$ de Moran global ($999$ permutaciones) y LISA local con ajuste FDR Benjamini–Hochberg | $p_{\text{perm}} \le 0.001$ y $p_{(k)} \le \frac{k}{n}(0.05)$ | $I \in [0.9327, 0.9750]$ ($p = 0.001$); malla `P1` detecta $170$ `HH` / $119$ `LL` vs. $0/0$ en GADM | Se rechaza $H_0$ (estructura local) |
        | **OE3** | Multiplicadores de Lagrange (`RLM`), prueba de Chow, $\text{ICC}_0$ multinivel y $\text{AIC}_c$ de `GWR/MGWR` | $p < 0.001$ y mejora de $R^2_{\text{adj}}$ e $I_{\text{resid}}$ | Chow $F \le 6{,}948.74$; $\text{ICC}_0 \in [0.6986, 0.8597]$; GWR $R^2_{\text{adj}} \in [0.9701, 0.9933]$ | Se rechaza $H_0$ (no estacionariedad) |
        | **OE4** | Jerarquía `OLS`–`GNS` (impactos de LeSage–Pace) y mezcla condicional `Leroux` / `BYM` | Menor $\text{AIC}$ identificado, reducción de $I_{\text{resid}}$ y $\varphi_{\text{struct}}$ | `SDM` logra $\rho \in [0.9984, 0.9995]$, derrames $5\times\text{–}63\times$ y `BYM` asigna $100.0\%$ a $u_i$ | Se rechaza $H_0$ (derrames espaciales) |

        ## Resumen integrado de resultados, delimitaciones y frontera protegida

        En síntesis, el manuscrito base demuestra cuantitativamente cuatro pilares:

        1. **Cinemática y tendencia en Soporte I:** en iniciación (`P1`) el centro medio se sitúa al oriente respecto a la disipación (`P2`), revelando una deriva neta ciclo-vital de $39.14\text{ km}$ hacia el noroeste, con núcleos densos DBSCAN consistentes alrededor del codo $\varepsilon = 11.43\text{–}12.42\text{ km}$ antes de percolar a $20\text{ km}$.
        2. **Expansión geométrica y ciclo normalizado en Soporte II:** la mediana del escudo nuboso frío crece casi ocho veces desde $4{,}234.2\text{ km}^2$ (`P1`) hasta $32{,}511.4\text{ km}^2$ (`P6.2`; $31{,}953.0\text{ km}^2$ en `P5` y $26{,}383.6\text{ km}^2$ en `P6.1`), cubriendo el $100\%$ de las $775$ celdas. A lo largo del ciclo adimensional $p_{j,i} \in [0, 1]$, la intensidad media local alcanza su techo en etapa inicial ($2.58\text{ mm\,h}^{-1}$) mientras las magnitudes extensivas culminan en etapa madura, generando un gradiente espacial altamente estructurado del progreso medio $\bar{p}$ ($I = 0.9651$) entre génesis andina y maduración marítima ($\bar{p} = 0.5502$).
        3. **Transformación paramétrica bajo COSP:** al pasar de centroides a envolventes CCS, la sobredispersión Poisson salta un orden de magnitud, los errores estándar no corregidos quedan subestimados hasta en $6.87\times$ frente a NB2, la clasificación logística extrema alcanza `AUC` $\ge 0.9476$ y las excedencias $P_{90}$ requieren formulación ZINB con significancia unánime.
        4. **Regímenes, heterogeneidad y derrames:** `GWR` y `MGWR` ($k = 46\text{–}47$ vecinos en `P5`) capturan inversiones de signo entre vertientes, mientras `SDM` abate la autocorrelación residual hasta $I \approx 0.27\text{–}0.33$ con dominancia amplia de los efectos indirectos entre celdas vecinas y saturación completa del componente espacial estructurado en `ICAR/BYM`.

        Para preservar coherencia editorial y rigor metodológico, el artículo declara explícitamente cuatro delimitaciones asumidas: (i) sensibilidad inherente de la detección infrarroja/IMERG y de la simplificación mediante envolvente convexa; (ii) diferencia de escala MAUP/COSP entre $775$ celdas y $24$ polígonos GADM; (iii) identificación débil de `GNS` y saturación numérica $\rho_{\text{CAR}} = 0.98$ (razón por la cual se priorizan `SDM` e `ICAR/BYM`); y (iv) su **carácter observacional transversal sobre agregados estáticos 2001–2020** sobre cobertura nubosa (`log_cov`), dejando deliberadamente abiertos los frentes dinámicos, estadísticos avanzados y metrológicos desarrollados en las rutas de artículos derivados.
        """,
    )
    written.append("programa_editorial/01_articulo_base_actual.md")

    write_markdown(
        "programa_editorial/02_articulos_derivados_q1_q2.md",
        r"""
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

        ### Insumos verificados ya disponibles en el repositorio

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

        ### Insumos verificados ya disponibles en el repositorio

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

        ### Insumos verificados ya disponibles en el repositorio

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

        ### Insumos verificados ya disponibles en el repositorio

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
        """,
    )
    written.append("programa_editorial/02_articulos_derivados_q1_q2.md")

    return written
