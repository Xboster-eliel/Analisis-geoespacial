"""Constructores de portada y Capítulo 1 (Introducción y Metodología completa #/10–#/21)."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_markdown, write_notebook


def build_home_and_cap01() -> list[str]:
    """Genera ``index.md`` y los archivos de ``cap01/``."""
    written: list[str] = []

    write_markdown(
        "index.md",
        r"""
        ---
        title: "Sistemas convectivos de mesoescala en Colombia (2001–2020): Análisis espacial combinado por soportes espaciales"
        subtitle: "Análisis interpretativo del curso de Análisis Geoespacial (#/10–#/24)"
        site:
          hide_title_block: true
          hide_outline: true
        ---

        ::::{div}
        :class: book-cover-hero col-page

        ```{image} assets/portada_mcs_colombia.jpg
        :alt: Portada del libro Sistemas convectivos de mesoescala en Colombia (2001–2020): Análisis espacial combinado por soportes espaciales
        :class: book-cover-img
        :width: 680px
        :align: center
        ```
        ::::

        :::{tip} Suite interactiva en vivo
        Explora los **28 módulos analíticos interactivos**, mapas satelitales, selectores `P1`–`P6.2`, tablas exportables en CSV, el **[Visor 4D interactivo hora a hora (2001–2020)](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/?cap=replay_mcs)** y el **[Artículo científico Q1 en inglés (*Atmospheric Research*)](https://xboster-eliel.github.io/Analisis-geoespacial/articulo/)** directamente en el navegador: **[Abrir Dashboard Interactivo en Vivo](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/)**.
        :::

        ## Acerca de esta obra

        Esta obra reúne el **análisis interpretativo completo** del análisis espacial combinado por soportes espaciales aplicado a los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) registrados sobre Colombia y sus cuencas marítimas vecinas durante 2001–2020. A diferencia del [tablero operativo interactivo](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/) (disponible localmente en `http://127.0.0.1:3200` durante el desarrollo), concebido para inspección modular interactiva, este libro organiza la materia en **cuatro capítulos metodológicos** acompañados de un **programa editorial independiente**. En cada subsección de resultados se articulan la intuición física y estadística, las ecuaciones numeradas con sus términos definidos paso a paso, ejemplos numéricos verificados sobre celdas concretas del dominio y todas las tablas, mapas y gráficos ejecutados con código Python oculto por defecto.

        La base empírica proviene de la climatología satelital horaria generada con ATRACKCS [@Robledo2024; @atrackcs_software; @Segura2026]: **11,531 trayectorias independientes** y **108,484 pasos horarios** proyectados en el sistema métrico oficial colombiano MAGNA-SIRGAS Origen Nacional (`EPSG:9377`), dentro de una ventana de estudio fija $W$ de $296{,}021.12\text{ km}^2$.

        ## Mapa de cobertura integral (#/10–#/24)

        | Bloque del libro | Correspondencia con el curso y el dashboard (`:3200`) | Enfoque geométrico y pregunta guía |
        | :--- | :--- | :--- |
        | **Cap. 1 · Introducción y Metodología** | Fundamentos (`#/10/00–06`), COSP [@Gotway2002] y síntesis matemática `#/10–#/24` | ¿Cómo distinguir proceso subyacente de patrón observado, qué cambia entre punto, polígono y superficie continua, y cuál es la estructura del catálogo? |
        | **Cap. 2 · Análisis de Patrones de Puntos (Soporte I)** | Tema 1.1 (Cap. 1–5), HDBSCAN, Dinámica temporal/marcas y Tema 1.2 GLM puntuales (Cap. 6–10) | ¿Dónde nacen y se disipan los centroides, a qué escala se agrupan frente a CSR y cómo explican las cinco familias GLM los conteos puntuales? |
        | **Cap. 3 · Análisis de Datos Areales (Soporte II)** | Tema 2 · Cap. 11 (Coropletas y Ciclo Normalizado), Tema 2.0 (GLM areales) y Cap. 12–18 (`log_cov` + `mean_max_pp`) | ¿Cómo transforma la envolvente convexa CCS la sobredispersión GLM, qué revela LISA bajo FDR, y qué gobierna la cobertura frente a la severidad de lluvia: heterogeneidad local GWR/MGWR o *spatial spillovers* SAR/SDM/CAR? |
        | **Cap. 4 · Superficies Continuas (Soporte III)** | Tema 3 · Cap. 19–23 (`14_Kriging`, `15_GP`, `#/24`): IDW/Delaunay, Variografía, KS/KO/KU, GP exactos, GPC y LGCP | ¿Cómo reconstruir el campo continuo de intensidad máxima $P_{\max}$ sobre sus píxeles físicos IMERG, bajo qué diccionario equivalen GP y Kriging, y cómo absorbe un campo latente LGCP la sobredispersión residual? |
        | **Programa editorial (Q1/Q2)** | Manuscrito base (*Atmospheric Research*, Q1) y guía de cuatro artículos derivados | ¿Qué responde, prueba y concluye el artículo base ya redactado, y cómo iniciar cuatro manuscritos derivados Q1/Q2 sin solapamiento? |
        | **Cierre y Referencias** | Síntesis comparativa entre los tres soportes, correspondencia `:3200` y bibliografía general | ¿Qué queda demostrado al combinar los tres soportes geométricos y cómo reproducir íntegramente el libro? |

        :::{note} Lectura minimalista y reproducibilidad
        Todas las celdas de código llevan la etiqueta `hide-input`: el código permanece oculto por defecto bajo el botón **Mostrar código**, dejando en primer plano la prosa explicativa, las ecuaciones, las tablas interpretativas y las figuras científicas generadas con rutas relativas sobre `dashboard/data/`.
        :::
        """,
    )
    written.append("index.md")

    write_markdown(
        "cap01/index.md",
        r"""
        ---
        title: "Capítulo 1 · Introducción y Metodología"
        ---

        # Capítulo 1 · Introducción y Metodología

        El Capítulo 1 fija las definiciones físicas, geométricas y matemáticas antes de calcular cualquier estadístico. En la **Sección 1.1** se separa con claridad el *proceso espacial* (los mecanismos atmosféricos que generan convección) del *patrón observado* (la muestra satelital finita) y se plantea el problema de **cambio de soporte espacial** (*Change of Support Problem*, COSP) [@Gotway2002]. En la **Sección 1.2** se verifican las cotas métricas del dominio $W$, la parametrización de ATRACKCS y el ciclo de vida adimensional $p_{j,i} \in [0, 1]$, precisando los alcances geométricos de las siete muestras `P1`–`P6.2`. Finalmente, la **Sección 1.3** reúne el conjunto de ecuaciones numeradas que estructuran los Capítulos 2, 3 y 4.
        """,
    )
    written.append("cap01/index.md")

    write_markdown(
        "cap01/01_contexto_y_soporte.md",
        r"""
        ---
        title: "1.1 Contexto hidrometeorológico, proceso vs. patrón y cambio de soporte"
        ---

        # 1.1 Contexto hidrometeorológico, proceso vs. patrón y cambio de soporte

        ## Motores físicos de los sistemas convectivos en Colombia

        Los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) organizan tormentas individuales en conglomerados de escala regional que dominan la lluvia profunda tropical [@Houze2004; @Velasco1987]. En Colombia y sus márgenes marítimos, su distribución responde al desplazamiento estacional de la Zona de Convergencia Intertropical (ZCIT), la advección de humedad del chorro de bajo nivel del Chocó desde el Pacífico oriental, el chorro nocturno del Caribe, las circulaciones locales valle–montaña sobre las tres cordilleras andinas y la convección costero-continental [@Poveda2014; @Poveda2020; @Jaramillo2017]. Esta compleja orografía genera contrastes agudos entre máximos pluviométricos persistentes en el litoral del Pacífico–Chocó, el golfo de Urabá, el Bajo Magdalena–Cesar y el Catatumbo, frente a altiplanos y valles secos internos [@Yepes2019; @Zuluaga2015; @Mejia2005].

        Pese a que existen inventarios satelitales de referencia para el norte de Suramérica [@Salas2024; @Serna2018; @Rehbein2018], en la actualidad existe una brecha metodológica al estudiar un mismo catálogo satelital en paralelo bajo geometría puntual y geometría areal de cobertura nubosa.

        ## Proceso espacial frente a patrón espacial

        Antes de ajustar modelos conviene distinguir dos conceptos fundamentales de la estadística espacial [@Diggle1985; @Baddeley2014; @aristizabal_libro_03]:

        - **Proceso espacial (mecanismo generador):** Es el campo estocástico o físico no observado directamente (gradientes de humedad, convergencia orográfica, cizalladura del viento e interacción entre nubes vecinas) que determina dónde es probable que se forme y propague un MCS.
        - **Patrón espacial (realización observada):** Es el conjunto concreto de geometrías (coordenadas de centroides o polígonos nubosos) registradas en una ventana acotada $W$ durante 2001–2020. Un patrón fuertemente agrupado puede originarse por dos vías completamente distintas: variación ambiental heterogénea (**tendencia de primer orden**) o atracción/contagio directo entre eventos (**interacción de segundo orden**).

        ## Combinación geométrica y cambio de soporte espacial (COSP)

        En estadística espacial, el **problema de cambio de soporte** (*Change of Support Problem*, COSP) aparece cuando un fenómeno continuo o extenso se resume mediante unidades espaciales de distinta naturaleza geométrica [@Gotway2002; @Bivand2022]:

        1. **Soporte I · Centroide geométrico puntual ($s_i = (x_i, y_i) \in W$):** Reduce todo el sistema nuboso a un punto único. Preserva con limpieza la ubicación instantánea del núcleo geométrico (ideal para centrografía, densidad kernel KDE y pruebas de segundo orden), pero asigna un sistema de $30{,}000\text{ km}^2$ a una sola celda de la grilla e ignora las fronteras que realmente cubre.
        2. **Soporte II · Envolvente convexa del escudo nuboso frío (*Cold Cloud Shield*, CCS):** Conserva el polígono simplificado (*convex hull*) que delimita la región con temperatura de brillo $T_b \le 225\text{ K}$ [@Robledo2024; @Vila2008]. Cuando se intersecta con la partición regular ($N_{\text{cel}} = 775$ celdas de $20 \times 20\text{ km}$) o con la división político-administrativa ($N_{\text{dep}} = 24$ unidades GADM 4.1), una sola tormenta contribuye simultáneamente a decenas de celdas contiguas y genera **efectos de derrame espacial (*spatial spillovers*)** medibles [@LeSage2014; @Elhorst2010].
        3. **Soporte III · Campo continuo sobre píxeles físicos de máxima lluvia ($P_{\max}$):** Retiene la magnitud del pico pluviométrico en su ubicación IMERG exacta (`id_xmax`) sin diluirla ni trasladarla al centroide, para reconstruir la superficie continua $Z(s)$ sobre una malla regular ($10.0 \times 10.08\text{ km}$, $2{,}880$ nodos en $W$) mediante interpoladores determinísticos, Kriging geoestadístico y Procesos Gaussianos exactos [@Cressie1993; @Rasmussen2006].

        En las páginas siguientes comprobaremos cuantitativamente cómo esta transición entre soportes geométricos transforma desde la sobredispersión de conteos hasta la calibración predictiva y los campos gaussianos latentes.
        """,
    )
    written.append("cap01/01_contexto_y_soporte.md")

    write_notebook(
        "cap01/02_catalogo_y_ciclo_vida.ipynb",
        [
            md_cell(
                r"""
                # 1.2 Catálogo satelital ATRACKCS y ciclo de vida normalizado

                ## Parametrización física del catálogo satelital

                La base observacional proviene del catálogo horario publicado en Zenodo ([doi:10.5281/zenodo.22899270](https://doi.org/10.5281/zenodo.22899270)) [@Segura2026], construido mediante el algoritmo *Automated Tracking of Convective Systems* (ATRACKCS) [@Robledo2024; @atrackcs_software]. Su consolidación para el periodo 2001–2020 combina dos sensores complementarios remuestreados a grilla y resolución horaria común:

                - **Campo térmico infrarrojo (`CPC/NOAA MergeIR V1 L3`):** Identifica el escudo nuboso frío (*Cold Cloud Shield*, CCS) mediante temperatura de brillo $T_b \le 225\text{ K}$ y área continua mínima de $2{,}000\text{ km}^2$ [@Robledo2024].
                - **Campo de precipitación (`NASA GPM IMERG Final Run V06B`):** Cuantifica la lluvia asociada dentro de cada envolvente nubosa con umbral mínimo de $2.0\text{ mm\,h}^{-1}$, exigiendo además duración mínima de trayectoria de $6\text{ h}$ y solapamiento espacial mínimo de $10\%$ entre polígonos horarios consecutivos [@Robledo2024; @Vila2008; @Segura2026].

                El postprocesamiento distingue explícitamente **métricas extensivas** (que escalan con el tamaño del sistema: área del escudo frío $A_{T_b}$ y volúmenes máximo y medio de precipitación $Vol_{\max}, Vol_{\text{mean}}$ en $\text{m}^3\,\text{h}^{-1}$) de **métricas intensivas** (tasas locales independientes del tamaño: precipitación máxima $P_{\max}$, media $P_{\text{mean}}$ y fracción de lluvia intensa `hvy_prec_frac`).

                ## Normalización adimensional del ciclo de vida

                Dado que los sistemas rastreados duran entre $6\text{ h}$ y $54\text{ h}$ (mediana de $8\text{ h}$, percentil $P_{90} = 15\text{ h}$), comparar instantes absolutos mezclaría tormentas efímeras en colapso con sistemas longevos apenas iniciándose. Para homologar su evolución relativa, cada trayectoria $j$ con instante inicial $t_{j,1}$ y final $t_{j,n}$ (duración $T_j = t_{j,n} - t_{j,1}$) se transforma a la escala normalizada adimensional [@Segura2026]:

                ```{math}
                :label: eq-ciclo-vida
                p_{j,i} = \frac{t_{j,i} - t_{j,1}}{t_{j,n} - t_{j,1}} \in [0, 1], \qquad T_j = t_{j,n} - t_{j,1}
                ```

                donde cada término representa:

                - $j$: índice de la trayectoria convectiva independiente ($j = 1, \dots, 11{,}531$).
                - $t_{j,1}$ y $t_{j,n}$: instantes horarios de inicio y fin observados para la trayectoria $j$, cuya diferencia $T_j$ es el lapso transcurrido entre extremos ($T_j = \text{total\_duration} - 1\text{ h}$ en sistemas sin brechas horarias, mientras el catálogo almacena la duración inclusiva `total_duration` $\ge 6\text{ h}$).
                - $t_{j,i}$: instante del $i$-ésimo paso horario intermedio ($t_{j,1} \le t_{j,i} \le t_{j,n}$).
                - $p_{j,i} \in [0, 1]$: progreso relativo adimensional, donde $p_{j,i} = 0$ marca la iniciación y $p_{j,i} = 1$ la disipación.

                Esta normalización no altera la duración física ni las tasas de precipitación; ubica cada observación como fracción de su propio ciclo y permite discretizarlo en tres etapas: **inicial** ($0 \le p < 1/3$), **madura** ($1/3 \le p < 2/3$) y **final** ($2/3 \le p \le 1$).

                **Ejemplo numérico de cálculo:** Un sistema de duración mediana $T_j = 8\text{ h}$ observado a las $3\text{ h}$ desde su inicio registra $p_{j,i} = 3 / 8 = 0.375$, quedando clasificado en **etapa madura (`P6.1`)**; en cambio, a la misma hora absoluta ($3\text{ h}$), un sistema longevo de $T_j = 20\text{ h}$ apenas alcanza $p_{j,i} = 3 / 20 = 0.150$ (**etapa inicial**).

                Sobre el catálogo proyectado en `EPSG:9377` se evalúan en paralelo **siete muestras complementarias (`P1`–`P6.2`)**:

                | Código | Definición operativa | Naturaleza muestral | Papel dentro del análisis |
                | :--- | :--- | :--- | :--- |
                | `P1` | Primer paso horario observado ($p = 0$) | $1$ punto/polígono por trayectoria ($11{,}531$) | Focos y coberturas de iniciación convectiva |
                | `P2` | Último paso horario observado ($p = 1$) | $1$ por trayectoria ($11{,}531$) | Regiones de lisis y disipación térmica |
                | `P3` | Serie horaria completa del catálogo | Completa lagrangiana ($108{,}484$ pasos) | Ocupación climatológica total del dominio |
                | `P4` | Paso horario con máximo de `max_pp` | $1$ por trayectoria ($11{,}531$) | Instante de máxima severidad local de lluvia |
                | `P5` | Paso horario con máxima área `area_tb` | $1$ por trayectoria ($11{,}531$) | Máxima expansión horizontal del yunque nuboso |
                | `P6.1` | Pasos en fase madura ($1/3 \le p < 2/3$) | Submuestra normalizada ($32{,}720$ pasos; $11{,}531$ sist.) | Madurez operativa estandarizada del ciclo |
                | `P6.2` | Trayectorias longevas ($D \ge P_{90} = 15\text{ h}$) | Submuestra persistente ($21{,}561$ pasos; $1{,}212$ sist.) | Sistemas convectivos de larga duración y mayor tamaño |
                """
            ),
            setup_cell(),
            md_cell(
                r"""
                ## Esquema real e inspección del inventario (`data/climatologia_mcs_2001_2020.parquet`)

                El inventario maestro almacenado en formato columnar Parquet consta de **$108{,}484$ registros horarios** distribuidos en **$25$ columnas verificadas**. En particular, la tríada compuesta por `max_pp` (magnitud máxima en $\text{mm\,h}^{-1}$), `id_xmax` (coordenadas IMERG de $0.1^\circ \times 0.1^\circ$ separadas por `|` cuando ocurre un empate) y `n_xmax_pixels` (número de píxeles que comparten exactamente ese máximo: $630$ registros con empate en total, de los cuales $522$ corresponden a pasos con lluvia positiva `max_pp > 0` y hasta $4$ píxeles empatados, mientras los $108$ pasos secos con `max_pp = 0` pueden empatar hasta $97$ píxeles de yunque frío) conserva la ubicación física exacta de los núcleos de lluvia intensa, evitando asignarlos erróneamente al centroide o diluirlos sobre toda la envolvente convexa. La Tabla 1.1 presenta la vista `.head(10)` completa con las $25$ columnas reales del catálogo y la Tabla 1.2 detalla el diccionario físico y operativo de cada variable.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_catalog_head10(),
                    caption="Tabla 1.1. Muestra directa .head(10) de las 25 columnas reales del inventario MCS (data/climatologia_mcs_2001_2020.parquet).",
                    scrollable=True,
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_catalog_dictionary(),
                    caption="Tabla 1.2. Diccionario descriptivo completo de las 25 variables del inventario satelital ATRACKCS.",
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.load_catalog_bounds(),
                    caption="Tabla 1.3. Especificaciones métricas del dominio de estudio W, partición areal y catálogo satelital (EPSG:9377).",
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_catalog_geometry(),
                    caption="Tabla 1.4. Geometría proyectada de envolventes CCS e intersección sobre la malla regular (N=775) y departamentos (N=24).",
                    fmt={
                        "P90 (mm/h)": "{:.2f}",
                        "Mediana CCS (km²)": "{:,.1f}",
                        "Celdas/CCS": "{:.2f}",
                        "Unid./CCS": "{:.2f}",
                        "GADF": "{:.4f}",
                    },
                ))
                """
            ),
            md_cell(
                r"""
                La Tabla 1.4 sintetiza el contraste físico que justifica todo el libro: en iniciación (`P1`), la mediana del escudo nuboso frío es de $4{,}234.2\text{ km}^2$ e intersecta en promedio $24.67$ celdas de $20 \times 20\text{ km}$ y $2.76$ departamentos. En contraste, al alcanzar máxima expansión horizontal (`P5`, $31{,}953.0\text{ km}^2$) o en sistemas de larga duración (`P6.2`, $32{,}511.4\text{ km}^2$), el escudo multiplica su extensión por más de $7.5$ veces e intersecta entre $141.72$ y $149.52$ celdas simultáneamente (casi una quinta parte de la grilla nacional por cada evento), abarcando entre $6.50$ y $6.97$ unidades administrativas en promedio. Al mismo tiempo, la Tabla 1.4 confirma que el umbral $P_{90}$ de precipitación máxima alcanza su techo en `P4` ($52.45\text{ mm\,h}^{-1}$), superando con claridad al de `P5` ($36.95\text{ mm\,h}^{-1}$). La Figura 1.1 visualiza este contraste espacial de escalas sobre la ventana $W$ y la relación directa entre área CCS y número de celdas intersectadas.
                """
            ),
            code_cell(
                r"""
                bv.fig_domain_and_ccs_expansion()
                """
            ),
        ],
    )
    written.append("cap01/02_catalogo_y_ciclo_vida.ipynb")

    write_markdown(
        "cap01/03_marco_metodologico.md",
        r"""
        ---
        title: "1.3 Síntesis metodológica (#/10–#/24)"
        ---

        # 1.3 Síntesis metodológica (`#/10–#/24`)

        Toda la analítica del libro opera sobre el sistema proyectado `EPSG:9377` (unidades métricas en kilómetros) e integra cinco bloques matemáticos acoplados. La deducción aplicada, las sustituciones numéricas y los diagnósticos completos se desarrollan en cada subcapítulo de los Capítulos 2, 3 y 4.

        ## 1. Procesos puntuales de primer y segundo orden (Capítulo 2 · Soporte I)

        La tendencia de primer orden evalúa la distribución global de ubicaciones $s_i = (x_i, y_i) \in W$ mediante el centro medio $(\bar{X}, \bar{Y})$, la distancia estándar $R_s$, la anisotropía de la elipse de desviación estándar (SDE) y los estimadores continuos de intensidad $\lambda(s)$ por densidad kernel (KDE) corregida por borde [@Diggle1985] y procesos de Poisson inhomogéneos (PPM) [@Baddeley2000; @Baddeley2014]:

        ```{math}
        :label: eq-ppm
        \ln \lambda(s) = \beta_0 + \sum_{m=1}^{p} \beta_m z_m(s)
        ```

        donde $\lambda(s) \ge 0$ es la intensidad puntual esperada en la ubicación $s = (x, y) \in W$ ($\text{eventos}\cdot\text{km}^{-2}$), $\beta_0$ es la intensidad logarítmica de referencia cuando todas las covariables valen cero, $z_m(s)$ corresponde a la $m$-ésima covariable fisiográfica continua evaluada en $s$ (como coordenadas métricas o distancia a la costa) y $\beta_m$ mide el cambio log-lineal de la densidad esperada por unidad de $z_m$.

        La interacción espacial de segundo orden frente a aleatoriedad espacial completa (CSR) se contrasta mediante la razón de Clark–Evans con corrección de borde de Donnelly ($|W|$ área y $|\partial W|$ perímetro de la ventana), las distancias multi-orden $ANN_k$, las funciones $G(r)$ y $F(r)$, la función $K(r)$ de Ripley [@Ripley1976; @Myllymaki2017] y su derivada normalizada o función de correlación de pares $g(r)$ (`pcf`), complementadas por agrupamiento de densidad DBSCAN [@Schubert2017; @aristizabal_nb_10], HDBSCAN y regionalización multivariada Ward, $K$-Medias y $KNN$ [@Charrad2014].

        ## 2. Familia combinada de Modelos Lineales Generalizados (Secciones 2.7–2.8 y 3.2–3.3)

        Sobre las $N_{\text{cel}} = 775$ celdas de la malla regular ($20 \times 20\text{ km}$) se especifican exactamente cinco familias paramétricas [@Zeileis2008; @aristizabal_repo], comparando de manera controlada conteos puntuales en Soporte I frente a intersecciones de envolventes CCS en Soporte II:

        ```{math}
        :label: eq-glm
        g(\mu_i) = \eta_i = \beta_0 + \sum_{m=1}^{p} \beta_m x_{im} + \ln(A_i)
        ```

        donde $\mu_i = \mathbb{E}[Y_i]$ es el valor esperado de la respuesta en la celda $i$ ($i = 1, \dots, 775$), $g(\cdot)$ es la función de enlace (identidad, logit o logaritmo natural según la familia), $\eta_i$ es el predictor lineal, $x_{im}$ son las covariables fisiográficas estandarizadas con coeficientes $\beta_m$, y $\ln(A_i)$ actúa como *offset* areal en los modelos de tasas para controlar la fracción útil de celda dentro de $W$ (área efectiva $A_i$ en $\text{km}^2$, con coeficiente fijo igual a $1$). Se contrastan OLS Gaussiano sobre $\ln(C_i + 1)$, regresión logística binaria (evaluada con curvas ROC, calibración decílica y validación cruzada de 5 pliegues), Poisson log-lineal ($\operatorname{Var}(C_i) = \mu_i$), Binomial Negativa NB2 ($\operatorname{Var}(C_i) = \mu_i + \alpha\mu_i^2$) y modelos cero-inflados ZIP/ZINB evaluados por la prueba de Vuong [@Lambert1992; @Vuong1989; @Feng2021; @Feng2023].

        ## 3. Geovisualización, pesos espaciales $W$, Moran, LISA y heterogeneidad (Secciones 3.1 y 3.4–3.7)

        La cobertura equivalente acumulada por unidad $u$ de área $A_u$ se define como la suma fraccional de intersecciones con las envolventes CCS $M_k$:

        ```{math}
        :label: eq-cov-equiv
        C_u = \sum_{k=1}^{n} \frac{\text{Área}(M_k \cap u)}{A_u}
        ```

        donde $M_k$ es la $k$-ésima envolvente convexa CCS ($k = 1, \dots, n$), $M_k \cap u$ es la porción geométrica de ese escudo que cae dentro de la celda o departamento $u$, y $A_u = \text{Área}(u)$ es la superficie útil de la unidad dentro de $W$ (de modo que $C_u$ es adimensional y expresa cuántas veces equivalentes quedó cubierta la unidad $u$).

        Esta métrica se discretiza mediante nueve algoritmos `mapclassify` evaluados por bondad de ajuste de varianza ($\text{GADF}$) y desviación absoluta media ($\text{ADCM}$). A continuación se evalúan seis matrices de pesos espaciales estandarizadas por filas $W$ (`Queen`, `Rook`, `k-NN` $4$ y $8$, banda $\le 150\text{ km}$ y kernel triangular) [@Rey2022] mediante el índice global $I$ de Moran, pruebas *Join Counts* y descomposición local LISA ($I_i$) con control Benjamini–Hochberg ($\text{FDR}$) [@Anselin1995; @Benjamini1995]. Ante la ruptura de independencia residual, el árbol de multiplicadores de Lagrange [@Anselin1988b], la prueba de Chow, el modelo jerárquico multinivel ($\text{ICC}$) y la regresión geográficamente ponderada adaptativa y multiescala (`GWR` y `MGWR`) [@Brunsdon1996; @Fotheringham2017; @Oshan2019] separan regímenes estructurales discretos y no estacionariedad continua.

        ## 4. Dependencia autorregresiva global y campos condicionales (Sección 3.8)

        El nivel superior de la modelación espacial explica simultáneamente dos respuestas físicas ($\ln(1 + C_i)$ y severidad media de lluvia $\overline{P}_{\max, i}$) mediante la jerarquía anidada espacial completa desde OLS hasta el Modelo Espacial General Anidado (`GNS`) [@Elhorst2010; @LeSage2014]:

        ```{math}
        :label: eq-gns
        y = \rho W y + X\beta + W X\theta + u, \qquad u = \lambda W u + \varepsilon
        ```

        donde $y \in \mathbb{R}^{N}$ es el vector de respuesta observada en las $N=775$ celdas, $W \in \mathbb{R}^{N\times N}$ es la matriz de pesos espaciales estandarizada por filas, $\rho$ mide la interacción endógena entre respuestas vecinas ($W y$), $X$ reúne las covariables locales con pendientes $\beta$ mientras $W X\theta$ recoge los efectos contextuales de covariables en celdas vecinas, $u$ es el término de perturbación con coeficiente autorregresivo $\lambda$ sobre errores vecinos ($W u$), y $\varepsilon \sim \mathcal{N}(0, \sigma^2 I)$ representa ruido blanco independiente. En el Modelo Espacial de Durbin (`SDM`, con $\lambda = 0$), los efectos marginales de cada covariable exigen descomponer la matriz $(I - \rho W)^{-1}(I\beta_r + W\theta_r)$ en **impacto directo**, **impacto indirecto (*spatial spillover*)** y **efecto total**. En paralelo, el bloque bayesiano condicional (`PROPER CAR`, `ICAR`, híbrido de **Leroux** y **BYM**) [@Riebler2016; @VerHoef2007] particiona la varianza residual no explicada en campo espacial estructurado $u_i$ y ruido blanco independiente $v_i$.

        ## 5. Geoestadística, Kriging y Procesos Gaussianos (Capítulo 4 · Soporte III)

        Para reconstruir la intensidad máxima continua $Z(s)$ ($P_{\max}$ retenida en píxeles IMERG `id_xmax`) sin perder calibración de incertidumbre, articulamos el semivariograma empírico de Matheron–Cressie [@Matheron1963; @Cressie1993] y el predictor BLUP Kriging (KS, KO, KU) [@Goovaerts1997; @aristizabal_libro_14] con la formulación exacta de Procesos Gaussianos optimizada por log-verosimilitud marginal ($\text{LML}$) y las extensiones Laplace `GPC` y `LGCP` [@Rasmussen2006; @Moller1998; @aristizabal_libro_15]:

        ```{math}
        :label: eq-gp-kriging
        \mu_*(s_0) = \mathbf{k}_0^\top (K + \sigma_n^2 I)^{-1} y, \qquad
        \sigma_{\text{pred}}^2(s_0) = k(s_0, s_0) + \sigma_n^2 - \mathbf{k}_0^\top (K + \sigma_n^2 I)^{-1} \mathbf{k}_0
        ```

        donde $\mathbf{k}_0 \in \mathbb{R}^n$ contiene las covarianzas entre el nodo de predicción $s_0$ y los $n$ píxeles observados, $K \in \mathbb{R}^{n \times n}$ es la matriz de covarianza inducida por el núcleo (RBF, Matérn $\nu \in \{0.5, 1.5, 2.5\}$, Rational Quadratic, compuesto o ARD 2D/4D), $\sigma_n^2$ corresponde a la varianza de ruido (equivalente al efecto pepita $C_0$ bajo el diccionario de rangos prácticos) y $\sigma_{\text{pred}}^2(s_0)$ cuantifica la varianza predictiva calibrada mediante `MSDR` y `NLPD`.
        """,
    )
    written.append("cap01/03_marco_metodologico.md")

    return written
