"""Constructor del Capítulo 4 (Soporte III: Geoestadística, Kriging y Procesos Gaussianos)."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_markdown, write_notebook


def build_cap04_surface() -> list[str]:
    """Genera ``cap04/index.md`` y los 5 cuadernos del Capítulo 4 (Cap. 19-23 del dashboard)."""
    written: list[str] = []

    write_markdown(
        "cap04/index.md",
        r"""
        ---
        title: "Capítulo 4 · Análisis de Superficies Continuas (Soporte III: Geoestadística y Procesos Gaussianos)"
        ---

        # Capítulo 4 · Análisis de Superficies Continuas (Soporte III)

        Mientras el **Capítulo 2** analiza dónde se localizan los centroides puntuales de los MCS (**Soporte I**) y el **Capítulo 3** modela coberturas agregadas sobre celdas y departamentos (**Soporte II**), el **Capítulo 4** da el salto al dominio espacial continuo (**Soporte III**, correspondiendo a los Capítulos `19–23` del dashboard `:3200` y a los capítulos `14_Kriging` y `15_GP` del curso guía [@aristizabal_libro_14; @aristizabal_libro_15]). En este tercer soporte, el campo objetivo es la **precipitación máxima puntual asociada a cada evento convectivo ($P_{\max}$, en $\text{mm\,h}^{-1}$)** retenida en la ubicación física exacta del píxel GPM-IMERG (`id_xmax`) donde se registró el pico de intensidad, sin asignarla artificialmente al centroide geométrico ni diluirla sobre toda la envolvente fría CCS.

        1. **Sección 4.1 (`#/14` · Determinismo y píxeles $P_{\max}$):** formaliza las ecuaciones climatológicas A7–A10 sobre píxeles físicos empatados y contrasta Vecino más cercano, triangulación de Delaunay, *Thin-Plate Spline* e IDW con sensibilidad $(p, k)$.
        2. **Sección 4.2 (`14_Kriging` · Variografía y anisotropía):** desarrolla la estacionariedad intrínseca, el semivariograma empírico de Matheron frente a estimadores robustos (Cressie–Hawkins, Dowd, Genton), cinco modelos teóricos WLS, anisotropía direccional y variogramas residuales con derivas offline.
        3. **Sección 4.3 (`14_Kriging` · Kriging KS, KO, KU y validación cruzada):** deduce los sistemas BLUP y la varianza $\sigma_K^2(s_0)$ para Kriging Simple, Ordinario y Universal, evalúa sensibilidad paramétrica y ejecuta un torneo completo en `LOOCV`, `10-Fold` y `Spatial Block 5-Fold` con diagnóstico `MSDR`.
        4. **Sección 4.4 (`15_GP`, `#/24` · Procesos Gaussianos y núcleos):** introduce los Procesos Gaussianos como distribuciones sobre funciones, las realizaciones por Cholesky sobre transectos reales, ocho núcleos exactos optimizados por log-verosimilitud marginal (LML y navaja de Occam), sensibilidad al ruido $\sigma_n^2$ y relevancia ARD en espacio y fisiografía.
        5. **Sección 4.5 (`15_GP`, `#/24` · Equivalencia exacta, GPC y LGCP):** demuestra algebraica y numéricamente la equivalencia GP ↔ Kriging Ordinario (error $< 1.56 \times 10^{-7}\text{ mm\,h}^{-1}$), unifica Kriging y GP con `NLPD`, clasifica excedencias extremas ($\ge P_{75}$) mediante GPC Laplace y cierra con el Modelo de Cox Log-Gaussiano (LGCP) sobre las $775$ celdas.
        """,
    )
    written.append("cap04/index.md")

    # --------------------------------------------------------------------------
    # 4.1 Píxeles físicos P_max e interpolación determinística
    # --------------------------------------------------------------------------
    write_notebook(
        "cap04/01_interpolacion_deterministica_y_pmax.ipynb",
        [
            setup_cell(),
            md_cell(
                r"""
                # 4.1 Píxeles físicos $P_{\max}$ e interpolación determinística

                En climatologías convectivas derivadas de satélite, promediar la intensidad máxima sobre la huella fría completa mezcla núcleos convectivos activos con amplios yunques estratiformes. Por ello, siguiendo la formulación A2.2 del estudio climatológico, para cada sistema convectivo $k$ y etapa del ciclo de vida $\phi$ retenemos $P_{\max, k, \phi}$ en la ubicación física exacta $x^{\max}_{k, \phi, r}$ de los píxeles GPM-IMERG (`id_xmax`) que alcanzaron el máximo instantáneo [@Segura2026].

                ```{math}
                :label: eq-pmax-a8
                \overline{P}^{\max}_{p, y, \phi} = \operatorname{mean}\!\left(P_{\max, k, \phi} : x^{\max}_{k, \phi, r} \in A_p,\; k \in K_y\right), \qquad
                \overline{P}^{\max}_{p, \phi} = \frac{1}{N_p} \sum_{y \in Y_p} \overline{P}^{\max}_{p, y, \phi}
                ```

                donde $\overline{P}^{\max}_{p, y, \phi}$ es la media anual en el píxel $p$ para el año $y$ dentro de la fase $\phi$, $x^{\max}_{k, \phi, r} \in A_p$ identifica cada píxel de intensidad máxima que cae en la celda IMERG $A_p$ (asignando el valor completo $P_{\max, k, \phi}$ a cada píxel empatado cuando `n_xmax_pixels` $> 1$), $K_y$ es el conjunto de eventos válidos del año $y$, $Y_p$ reúne los $N_p$ años con al menos un máximo registrado en $p$, y $\overline{P}^{\max}_{p, \phi}$ es el promedio climatológico multianual sin sesgo hacia años de muestreo anómalo.

                Para resumir la estacionalidad sin distorsión por colas extremas, el diagnóstico mensual regional $C^{P_{\max}}_{m, g, \phi}$ (Ecuación A10) toma la mediana por macrorregión $Z_g$ y mes $m \in \{1, \dots, 12\}$. Todo el análisis del Capítulo 4 interpola la superficie continua $Z(s)$ sobre una malla regular proyectada en `EPSG:9377` de $50 \times 62$ celdas ($10.0 \times 10.08\text{ km}$, $2{,}880$ nodos dentro de $W$) a partir de los $n \in [2{,}254, 2{,}466]$ píxeles IMERG observados (sobre $2{,}520$ posibles dentro de $W$). La Tabla 4.1 reúne la cobertura muestral y los estadísticos descriptivos de las siete fases, y la Figura 4.1 muestra su distribución espacial y el ciclo estacional regional.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_surface_pmax_overview(),
                    caption="Tabla 4.1. Cobertura muestral en píxeles IMERG físicos (id_xmax) y climatología P_max (Ec. A8-A9) en P1..P6.2.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_surface_pmax_and_monthly_a10()
                """
            ),
            md_cell(
                r"""
                ## Interpoladores determinísticos y ponderación inversa a la distancia (IDW)

                Antes de introducir modelos estocásticos con estructura de covarianza espacial, evaluamos métodos puramente geométricos [@aristizabal_libro_14; @Cressie1993]. El **vecino más cercano** (teselación de Voronoi) asigna a cada nodo $s_0$ el valor del píxel observado más próximo, generando saltos discontinuos entre polígonos. La **triangulación de Delaunay** construye planos lineales continuos sobre triángulos sin puntos interiores, garantizando interpolación exacta ($C^0$) pero sin suavizado ni extrapolación fuera de la envolvente convexa muestral.

                Por su parte, la **Ponderación Inversa a la Distancia (IDW)** estima el valor en $s_0$ como promedio ponderado de sus $k$ vecinos observados más cercanos $\{s_i\}_{i=1}^{k}$:

                ```{math}
                :label: eq-idw
                \hat{Z}_{\text{IDW}}(s_0) = \frac{\sum_{i=1}^{k} w_i(s_0)\, Z(s_i)}{\sum_{i=1}^{k} w_i(s_0)}, \qquad w_i(s_0) = \frac{1}{\|s_0 - s_i\|^p + \epsilon}
                ```

                donde $\hat{Z}_{\text{IDW}}(s_0)$ es la precipitación máxima estimada en el nodo $s_0$ ($\text{mm\,h}^{-1}$), $Z(s_i)$ es el valor climatológico observado en el píxel vecino $s_i$, $\|s_0 - s_i\|$ es la distancia euclidiana en kilómetros sobre `EPSG:9377`, $p > 0$ controla la rapidez de decaimiento del peso con la distancia, $k$ limita la vecindad local y $\epsilon > 0$ evita la división por cero cuando $s_0 = s_i$.

                La sensibilidad $(p, k)$ mediante validación cruzada dejando uno fuera (`LOOCV`) revela un resultado hidrometeorológico claro en la Tabla 4.2 y la Figura 4.2: debido a la alta variabilidad de pequeña escala de $P_{\max}$, exponentes altos ($p = 3$ o $p = 4$) producen artefactos concéntricos (*ojos de buey*) alrededor de cada píxel extremo y elevan el error cuadrático. En cambio, suavizados con $p = 0.5$ o $p = 1.0$ y $k = 24$ vecinos minimizan el RMSE (`6.5733 mm/h` en `P1`, `5.9803` en `P2`, `10.5673` en `P4`), salvo en ocupación horaria `P3`, donde la densidad muestral del $97.9\%$ permite aprovechar $p = 2.0, k = 24$ (`RMSE = 3.2475 mm/h`).
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_idw_sensitivity("P1"),
                    caption="Tabla 4.2. Sensibilidad LOOCV de IDW respecto a la potencia p y vecindad k en iniciación (P1).",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_deterministic_surfaces_and_idw("P1")
                """
            ),
        ],
    )
    written.append("cap04/01_interpolacion_deterministica_y_pmax.ipynb")

    # --------------------------------------------------------------------------
    # 4.2 Variografía, estacionariedad y anisotropía
    # --------------------------------------------------------------------------
    write_notebook(
        "cap04/02_variografia_estacionariedad_y_anisotropia.ipynb",
        [
            setup_cell(),
            md_cell(
                r"""
                # 4.2 Variografía, estacionariedad y anisotropía

                Los interpoladores determinísticos ignoran la correlación espacial empírica entre mediciones y no entregan medidas de incertidumbre local. En geoestadística clásica [@Matheron1963; @Goovaerts1997; @aristizabal_libro_14], modelamos la intensidad climatológica como una realización de un campo aleatorio $\{Z(s) : s \in W\}$. Bajo **estacionariedad de segundo orden** la media es constante ($\mathbb{E}[Z(s)] = \mu$) y la covarianza depende solo del vector de separación $h = s_i - s_j$: $C(h) = \operatorname{Cov}(Z(s), Z(s+h))$. Cuando solo los incrementos $Z(s+h) - Z(s)$ tienen media cero y varianza finita, aplica la **hipótesis intrínseca**, gobernada por el semivariograma teórico $\gamma(h) = \frac{1}{2}\operatorname{Var}[Z(s+h) - Z(s)]$.

                ## Estimadores empíricos: Matheron frente a Cressie–Hawkins

                A partir de los pares de píxeles $(s_i, s_j)$ cuya distancia cae en el intervalo (*lag*) $h_k \pm \delta h$ (denotado $N(h_k)$ con cardinalidad $|N(h_k)|$), el estimador clásico de Matheron [@Matheron1963] y el estimador robusto de Cressie–Hawkins [@Cressie1993] se calculan como:

                ```{math}
                :label: eq-variograma-matheron
                \hat{\gamma}_M(h_k) = \frac{1}{2|N(h_k)|} \sum_{(i, j) \in N(h_k)} \left[Z(s_i) - Z(s_j)\right]^2
                ```

                ```{math}
                :label: eq-cressie-hawkins
                \hat{\gamma}_{CH}(h_k) = \frac{1}{2}\left[\frac{1}{|N(h_k)|} \sum_{(i, j) \in N(h_k)} \left|Z(s_i) - Z(s_j)\right|^{1/2}\right]^4 \left(0.457 + \frac{0.494}{|N(h_k)|}\right)^{-1}
                ```

                donde $\hat{\gamma}_M(h_k)$ y $\hat{\gamma}_{CH}(h_k)$ representan la semivarianza empírica en el intervalo de distancia centrado en $h_k$ ($\text{mm}^2\,\text{h}^{-2}$), $|N(h_k)|$ es el número de pares en ese intervalo, $Z(s_i) - Z(s_j)$ es la diferencia de intensidad máxima entre dos píxeles, y la potencia $1/2$ seguida de la cuarta potencia en {eq}`eq-cressie-hawkins` amortigua el impacto cuadrático de valores atípicos extremos sin perder consistencia asintótica bajo normalidad.

                ## Ajuste teórico por mínimos cuadrados ponderados (WLS)

                Para garantizar matrices de covarianza definidas positivas en Kriging, ajustamos modelos autorizados mediante mínimos cuadrados ponderados (`Cressie WLS`, ponderando cada *lag* por $|N(h_k)| / \gamma(h_k)^2$). Un modelo prototípico acotado, como el **esférico**, se parametriza con tres cantidades interpretables:

                ```{math}
                :label: eq-variograma-esferico
                \gamma(h) =
                \begin{cases}
                0, & h = 0 \\
                C_0 + C_1\left[\frac{3h}{2a} - \frac{1}{2}\left(\frac{h}{a}\right)^3\right], & 0 < h \le a \\
                C_0 + C_1, & h > a
                \end{cases}
                ```

                donde $C_0 \ge 0$ es el **efecto pepita** (*nugget*, varianza a distancia nula atribuible a microvariabilidad convectiva sub-píxel de $< 10\text{ km}$ y muestreo finito), $C_1 \ge 0$ es la **meseta parcial** (*partial sill*, varianza espacialmente estructurada), $C_0 + C_1$ es el **umbral total** (*sill*), $h = \|s_i - s_j\|$ es la distancia métrica en km y $a > 0$ es el **rango práctico** más allá del cual los pares dejan de estar correlacionados. De manera análoga evaluamos las familias Exponencial ($1 - \exp(-3h/a)$), Gaussiana ($1 - \exp(-3h^2/a^2)$), Cúbica y Matérn [@Cressie1993].

                La Tabla 4.3 muestra un rasgo geofísico determinante de $P_{\max}$: en todas las fases de eventos individuales (`P1`, `P2`, `P4`, `P5`, `P6.1`, `P6.2`), la razón pepita $C_0/(C_0+C_1)$ oscila entre $0.686$ y $0.861$, confirmando que entre $68\%$ y $86\%$ de la varianza de la lluvia pico ocurre a escala de celda convectiva puntual. Solo en ocupación horaria `P3` ($n=2{,}466$ píxeles promediados sobre $108{,}484$ pasos), la acumulación suaviza la variabilidad local y reduce la razón pepita a $0.470$. La Figura 4.3 presenta la nube de pares, la estabilidad de estimadores y el ajuste de las cinco familias en `P1`.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_variography_summary(),
                    caption="Tabla 4.3. Parámetros del mejor semivariograma WLS y anisotropía direccional en las siete fases (EPSG:9377).",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_variogram_cloud_and_models("P1")
                """
            ),
            md_cell(
                r"""
                ## Anisotropía direccional, sensibilidad a *cutoff* y variografía residual

                La convección colombiana no es isotrópica: las cordilleras andinas y la línea de costa pacífica imponen ejes preferenciales N–S y NE–SO. Al calcular semivariogramas direccionales en cuatro acimutes ($0^\circ, 45^\circ, 90^\circ, 135^\circ$), detectamos razones de anisotropía de hasta $4.76\times$ en `P1` y $2.90\times$ en `P3`, que descienden hacia $1.26\text{–}1.43\times$ en los escudos maduros expandidos (`P5`–`P6.2`). Asimismo, al extraer primero una tendencia determinística externa (**derivas offline**: coordenadas lineales, cuadráticas o fisiográficas con distancia a costa e indicador marítimo), el variograma residual captura exclusivamente la correlación de fluctuaciones locales (Tabla 4.4 y Figura 4.4). Este paso prepara la transición entre Kriging Ordinario y Kriging Universal.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_variography_sensitivity("P1"),
                    caption="Tabla 4.4. Sensibilidad del semivariograma de P1 frente a estimador robusto y derivas residuales offline.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_variogram_anisotropy_and_residuals("P1")
                """
            ),
        ],
    )
    written.append("cap04/02_variografia_estacionariedad_y_anisotropia.ipynb")

    # --------------------------------------------------------------------------
    # 4.3 Kriging Simple, Ordinario, Universal y Validación Cruzada
    # --------------------------------------------------------------------------
    write_notebook(
        "cap04/03_kriging_y_validacion_cruzada.ipynb",
        [
            setup_cell(),
            md_cell(
                r"""
                # 4.3 Kriging (KS, KO, KU) y validación cruzada

                El Kriging constituye el **mejor predictor lineal insesgado** (*Best Linear Unbiased Predictor*, BLUP) bajo un modelo de covarianza espacial $C(h) = (C_0 + C_1) - \gamma(h)$ [@Matheron1963; @Goovaerts1997; @aristizabal_libro_14]. Para estimar $\hat{Z}(s_0) = \sum_{i=1}^{k} \lambda_i Z(s_i)$ en una vecindad local de $k$ observaciones, la arquitectura cambia según el tratamiento de la media espacial $\mu(s)$:

                - **Kriging Simple (KS):** supone conocida y constante la media poblacional $\mu(s) = \mu_0$ en todo $W$, y estima el residuo ponderando los vecinos sin restricción de suma unidad ($\sum \lambda_i \ne 1$, tendiendo hacia $\mu_0$ lejos de los datos).
                - **Kriging Ordinario (KO):** trata $\mu(s) = \mu$ como una constante desconocida localmente e impone $\sum_{i=1}^{k} \lambda_i = 1$ mediante un multiplicador de Lagrange $\nu$, resolviendo el sistema ampliado:

                ```{math}
                :label: eq-kriging-sistema
                \begin{bmatrix} C & \mathbf{1} \\ \mathbf{1}^\top & 0 \end{bmatrix}
                \begin{bmatrix} \boldsymbol{\lambda} \\ \nu \end{bmatrix}
                = \begin{bmatrix} \mathbf{c}_0 \\ 1 \end{bmatrix},
                \qquad
                \sigma^2_{\text{KO}}(s_0) = C(0) - \boldsymbol{\lambda}^\top \mathbf{c}_0 - \nu
                ```

                donde $C \in \mathbb{R}^{k \times k}$ tiene entradas $C_{ij} = C(\|s_i - s_j\|)$ entre píxeles observados, $\mathbf{c}_0 \in \mathbb{R}^{k}$ recoge las covarianzas entre el punto objetivo $s_0$ y los $k$ vecinos, $\mathbf{1}$ es un vector de unos, $\boldsymbol{\lambda}$ es el vector de pesos óptimos, $\nu$ es el multiplicador de Lagrange asociado a la condición de insesgamiento y $\sigma^2_{\text{KO}}(s_0)$ es la **varianza de estimación de Kriging**, la cual depende de la geometría muestral y del variograma pero no de los valores numéricos de $Z(s_i)$.

                - **Kriging Universal (KU):** descompone el campo en una deriva determinística paramétrica $\mu(s) = \sum_{l=0}^{p} \beta_l f_l(s)$ (evaluada aquí con derivas `lineal`, `cuadrática` y `fisiográfica` offline) más un proceso residual estacionario con covarianza ajustada sobre el variograma residual (Sección 4.2), reemplazando la columna $\mathbf{1}$ de {eq}`eq-kriging-sistema` por la matriz de diseño $F \in \mathbb{R}^{k \times (p+1)}$.

                ## Calibración estadística (`MSDR`) y torneo de validación cruzada

                Además del error cuadrático medio (`RMSE`), del error medio absoluto (`MAE`) y del sesgo medio (`ME`), la calidad probabilística de la varianza $\sigma_{K,i}^2$ fuera de muestra se evalúa con el **cociente medio de desviación estandarizada** (`MSDR`):

                ```{math}
                :label: eq-kriging-msdr
                z_i = \frac{Z(s_i) - \hat{Z}_{-i}(s_i)}{\sigma_{K,-i}(s_i)}, \qquad
                \text{MSDR} = \frac{1}{n} \sum_{i=1}^{n} z_i^2
                ```

                donde $\hat{Z}_{-i}(s_i)$ y $\sigma_{K,-i}(s_i)$ son la predicción y desviación estándar en el píxel $s_i$ tras apagarlo en la validación cruzada. En un modelo bien calibrado, $\text{MSDR} \approx 1.0$ y la cobertura del intervalo del $95\%$ ($\pm 1.96\,\sigma_{K,-i}$) ronda el $95\%$. Valores $\text{MSDR} \gg 1$ revelan subestimación del efecto pepita o sobreconfianza geométrica, como muestra la Tabla 4.5 cuando $C_0$ se reduce artificialmente a $0.5\times$ (`MSDR = 1.8253` frente a `1.0636–1.1078`). La Figura 4.5 compara las superficies y mapas de incertidumbre $\sigma_K(s_0)$ para `KS`, `KO` y `KU`.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_kriging_sensitivity("P1"),
                    caption="Tabla 4.5. Análisis de sensibilidad paramétrica de Kriging Simple, Ordinario y Universal en P1.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_kriging_surfaces_and_variance("P1")
                """
            ),
            md_cell(
                r"""
                ## Desempeño transversal y generalización por bloques espaciales (`Spatial Block 5-Fold`)

                Para evitar el optimismo artificial de `LOOCV` cuando existen píxeles contiguos correlacionados, complementamos `LOOCV` y `10-Fold` aleatorio con partición geográfica en **5 bloques espaciales estratificados** (`Spatial Block 5-Fold`). Las Tablas 4.6–4.7 y la Figura 4.6 confirman dos hallazgos sostenidos: (1) todas las variantes de Kriging superan a IDW y calibran su incertidumbre con $\text{MSDR} \in [0.9809, 1.1089]$ en las siete fases; (2) cuando se fuerza interpolación a distancia sobre bloques enteros suprimidos (`Block 5-Fold`), **Kriging Universal (`UK_linear`, `UK_quad` o `UK_phys`)** gana en las siete fases al sostener la tendencia gradiente costeño-andina allí donde los vecinos locales escasean.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_kriging_cv_all_phases(),
                    caption="Tabla 4.6. Comparativa transversal IDW vs. Kriging en validación cruzada (LOOCV y Spatial Block 5-Fold) en P1..P6.2.",
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_kriging_cv_p1_detail("P1"),
                    caption="Tabla 4.7. Torneo completo de ocho interpoladores determinísticos y geoestadísticos en P1.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_kriging_cv_residuals_and_msdr("P1")
                """
            ),
        ],
    )
    written.append("cap04/03_kriging_y_validacion_cruzada.ipynb")

    # --------------------------------------------------------------------------
    # 4.4 Procesos Gaussianos: fundamentos, Cholesky, kernels y LML
    # --------------------------------------------------------------------------
    write_notebook(
        "cap04/04_procesos_gaussianos_fundamentos_y_kernels.ipynb",
        [
            setup_cell(),
            md_cell(
                r"""
                # 4.4 Procesos Gaussianos: fundamentos, núcleos, Cholesky y LML

                Un **Proceso Gaussiano** (GP) generaliza la distribución normal multivariada a un espacio de dimensión infinita, definiendo una distribución *a priori* directamente sobre funciones $f(s) \sim \mathcal{GP}(m(s), k(s, s'))$ tal que cualquier colección finita de ubicaciones $\{s_1, \dots, s_n\}$ sigue una distribución normal conjunta [@Rasmussen2006; @aristizabal_libro_15]. A diferencia de la geoestadística en dos pasos (variograma experimental + ajuste WLS), el GP concentra todo el modelado espacial en la **función de covarianza o núcleo (*kernel*)** $k_\theta(s, s')$ y estima sus hiperparámetros $\theta$ directamente a partir de los datos observados $y = f(X) + \varepsilon$, con $\varepsilon \sim \mathcal{N}(0, \sigma_n^2 I)$.

                ## Ecuaciones predictivas a posteriori y muestreo por Cholesky

                Dado el conjunto observado $(X, y)$ con matriz de covarianza ruidosa $K_y = K(X, X) + \sigma_n^2 I \in \mathbb{R}^{n \times n}$ y un conjunto de nodos objetivo $X_*$, el condicionamiento gaussiano exacto entrega una distribución predictiva cerrada $f_* \mid X, y, X_* \sim \mathcal{N}(\boldsymbol{\mu}_*, \Sigma_*)$ resuelta numéricamente mediante factorización de Cholesky $L L^\top = K_y$:

                ```{math}
                :label: eq-gp-posterior
                \boldsymbol{\mu}_* = K(X_*, X)\, K_y^{-1} y = K(X_*, X)\, \boldsymbol{\alpha},
                \qquad
                \Sigma_* = K(X_*, X_*) - K(X_*, X)\, K_y^{-1} K(X, X_*)
                ```

                donde $\boldsymbol{\alpha} = L^{-\top} L^{-1} y$ son los pesos en el espacio de datos, $\boldsymbol{\mu}_*$ es la media predictiva posterior ($\text{mm\,h}^{-1}$), $\Sigma_*$ es la matriz de covarianza posterior latente sobre los nodos $X_*$ (sumando $\sigma_n^2$ en su diagonal para obtener la varianza predictiva de nuevas observaciones $\sigma_{\text{pred}, i}^2 = [\Sigma_*]_{ii} + \sigma_n^2$). Factorizando a su vez $\Sigma_* + \epsilon I = L_* L_*^\top$, es posible generar funciones individuales continuas coherentes $f_*^{(m)} = \boldsymbol{\mu}_* + L_* \mathbf{u}^{(m)}$ con $\mathbf{u}^{(m)} \sim \mathcal{N}(0, I)$, visualizadas sobre un transecto real oeste–este en la Figura 4.7.

                ## Log-verosimilitud marginal (LML) y navaja de Occam bayesiana

                En lugar de ajustar curvas a intervalos agrupados, los Procesos Gaussianos optimizan mediante gradientes analíticos el logaritmo de la verosimilitud marginal $\ln p(y \mid X, \theta)$:

                ```{math}
                :label: eq-gp-lml
                \ln p(y \mid X, \theta) = \underbrace{-\frac{1}{2} y^\top K_y^{-1} y}_{\text{ajuste a los datos}} \underbrace{-\frac{1}{2} \ln |K_y|}_{\text{penalización de complejidad}} - \frac{n}{2} \ln(2\pi)
                ```

                donde $-\frac{1}{2} y^\top K_y^{-1} y$ recompensa la capacidad del modelo para explicar los datos observados (disminuyendo cuando $\ell \to 0$ o $\sigma_n^2 \to 0$), mientras $-\frac{1}{2} \ln |K_y| = -\sum_i \ln L_{ii}$ penaliza automáticamente modelos excesivamente flexibles que dispersan masa de probabilidad sobre funciones arbitrarias (**navaja de Occam automática** [@Rasmussen2006]). El equilibrio óptimo maximiza la LML sin necesidad de particionar los datos, aunque luego verificamos la generalización con `LOOCV`, `MSDR` y densidad log-predictiva negativa (`NLPD`).

                Evaluamos **ocho familias de núcleos** exactas en las siete fases: `RBF` (infinitamente diferenciable), `Matérn` con rugosidad creciente ($\nu = 0.5$ equivalente al Exponencial de procesos continuos no diferenciables, $\nu = 1.5$ diferenciable una vez, $\nu = 2.5$ dos veces), `Rational Quadratic` (mezcla multiescala de RBF), núcleo compuesto `RBF + Lineal (DotProduct)` y dos modelos con **Determinación Automática de Relevancia (ARD)** que asignan una longitud de escala independiente a cada coordenada o covariable fisiográfica (`matern15_ard` en 2D y `matern15_phys_ard` en 4D con distancia a costa y sector marítimo). Las Tablas 4.8–4.9 y la Figura 4.8 ilustran la superioridad física de núcleos compuestos y Matérn de baja regularidad sobre la suavidad excesiva del RBF puro.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_gp_kernels_comparison("P1"),
                    caption="Tabla 4.8. Comparación exacta de ocho núcleos de Procesos Gaussianos optimizados por LML analítico en P1.",
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_gp_all_phases_summary(),
                    caption="Tabla 4.9. Selección por LML frente a mejor error LOOCV entre los ocho núcleos GP en las siete fases.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_gp_transects_and_posterior_draws("P1")
                """
            ),
            code_cell(
                r"""
                bv.fig_gp_lml_occam_and_noise_sweep("P1")
                """
            ),
            md_cell(
                r"""
                ## Relevancia fisiográfica ARD y sensibilidad al ruido observacional ($\sigma_n^2$)

                El mecanismo **ARD** transforma la longitud de escala en un selector directo de importancia dimensional ($1/\ell_d$ sobre covariables estandarizadas). Como detalla la Tabla 4.10 y la Figura 4.9 para `P1`, la posición espacial pura retiene el $87.8\%$ de la relevancia inversa ($57.6\%$ en coordenada norte $y$ y $30.2\%$ en este $x$), mientras la distancia a la costa ($4.8\%$) y el sector marítimo ($7.3\%$) actúan con escalas estandarizadas largas ($\ell > 7.4$) porque su señal ya está parcialmente contenida en la geometría espacial $(x, y)$. Por otro lado, perturbar $\sigma_n^2$ por debajo del óptimo LML ($0.05\times$) dispara el `MSDR` a `19.02` y degrada la `NLPD` de `3.30` a `10.83`, confirmando la importancia de estimar conjuntamente señal y ruido.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_gp_ard_and_occams("P1"),
                    caption="Tabla 4.10. Ponderación de relevancia ARD 4D y barrido del multiplicador de varianza de ruido σ_n² en P1.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_gp_surfaces_and_ard("P1")
                """
            ),
        ],
    )
    written.append("cap04/04_procesos_gaussianos_fundamentos_y_kernels.ipynb")

    # --------------------------------------------------------------------------
    # 4.5 Equivalencia GP <-> Kriging, Torneo NLPD, GPC y LGCP
    # --------------------------------------------------------------------------
    write_notebook(
        "cap04/05_gp_equivalencia_kriging_gpc_lgcp.ipynb",
        [
            setup_cell(),
            md_cell(
                r"""
                # 4.5 Equivalencia GP ↔ Kriging, torneo unificado, GPC y LGCP

                Desde el punto de vista matemático, la regresión por Procesos Gaussianos y el Kriging resuelven el mismo problema lineal en espacios de Hilbert reproductivos [@Rasmussen2006; @Cressie1993; @aristizabal_libro_15]. Con hiperparámetros idénticos, un GP de media cero equivale exactamente a **Kriging Simple** centrado; un GP con media constante desconocida bajo prior difuso ($\beta_0 \sim \mathcal{N}(0, \infty)$) reproduce al **Kriging Ordinario**, y un GP con función media lineal o polinomial en las covariables converge al **Kriging Universal**.

                ## Diccionario algebraico exacto de rangos prácticos

                Para comprobar esta identidad sin discrepancias de convención entre paquetes, debe traducirse el **rango práctico** $a$ del semivariograma geoestadístico a la **longitud de escala característica** $\ell$ del núcleo GP. Bajo las parametrizaciones del Capítulo 4 ($\gamma_{\text{Exp}}(h) = C_0 + C_1(1 - e^{-3h/a})$ y $\gamma_{\text{Gauss}}(h) = C_0 + C_1(1 - e^{-3h^2/a^2})$):

                ```{math}
                :label: eq-gp-equiv-rango
                \ell_{\text{Matérn-}0.5} = \frac{a_{\text{Exp}}}{3},
                \qquad
                \ell_{\text{RBF}} = \frac{a_{\text{Gauss}}}{\sqrt{6}},
                \qquad
                \sigma_f^2 = C_1, \qquad \sigma_n^2 = C_0
                ```

                donde $\ell_{\text{Matérn-}0.5}$ y $\ell_{\text{RBF}}$ son las longitudes de escala en km, $a_{\text{Exp}}$ y $a_{\text{Gauss}}$ son los rangos prácticos donde $\gamma(a) = C_0 + 0.95\,C_1$, $\sigma_f^2$ equivale a la meseta parcial $C_1$ y $\sigma_n^2$ equivale al efecto pepita $C_0$. Al aplicar este diccionario en la Tabla 4.11, la diferencia máxima absoluta entre GP y Kriging cae a $3.55 \times 10^{-14}\text{ mm\,h}^{-1}$ frente a KS y a $\le 1.56 \times 10^{-7}\text{ mm\,h}^{-1}$ frente a KO en todas las fases (`P1`–`P6.2`), con correlación espacial $r = 1.000000$.

                ## Torneo unificado por `NLPD` y diferencias operacionales LML vs. WLS

                Las diferencias entre GP y Kriging mostradas en la Figura 4.10a ($r = 0.9888$ en `P1`) no provienen de la matemática predictiva sino de **cómo se estiman los parámetros**: WLS ajusta distancias agregadas con vecindad local móvil ($k = 32$), mientras LML optimiza la verosimilitud exacta global con toda la matriz $n \times n$. Al unificar ambos enfoques sobre exactamente los mismos pliegues `LOOCV`, `10-Fold` y `Spatial Block 5-Fold` evaluando la pérdida probabilística `NLPD`:

                ```{math}
                :label: eq-gp-nlpd
                \text{NLPD} = \frac{1}{n} \sum_{i=1}^{n} \left[\frac{1}{2}\ln\!\left(2\pi \sigma_{\text{pred}, -i}^2\right) + \frac{\left(y_i - \mu_{-i}\right)^2}{2\sigma_{\text{pred}, -i}^2}\right]
                ```

                donde $\mu_{-i}$ y $\sigma_{\text{pred}, -i}^2$ son la media y varianza predictiva obtenidas fuera de muestra en la observación $y_i$. En la Tabla 4.11 y la Figura 4.10, ambos enfoques muestran paridad estrecha: los GP ganan el torneo `LOOCV` en cuatro fases (`P2`, `P3`, `P4`, `P6.1` por precisión y rugosidad Matérn), mientras Kriging Universal (`UK_linear`, `UK_phys` o `UK_quad`) domina seis de siete fases en `Spatial Block 5-Fold` al proyectar mejor tendencias lineales hacia bloques suprimidos.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_gp_kriging_equivalence_and_tournament("P1"),
                    caption="Tabla 4.11. Comprobación algebraica GP ↔ Kriging y torneo emparejado Kriging vs. GP (RMSE y NLPD) en P1.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_gp_kriging_equivalence_and_tournament("P1")
                """
            ),
            md_cell(
                r"""
                ## Extensiones no gaussianas por aproximación de Laplace: `GPC` y `LGCP`

                Cuando la variable objetivo abandona la normalidad condicional, el marco GP incorpora verosimilitudes Bernoulli (clasificación) o Poisson (conteos sobre malla) manteniendo un campo latente gaussiano $f \sim \mathcal{GP}(0, K)$ e integrando la posterior mediante la **aproximación de Laplace** alrededor de la moda $\hat{f}$ con matriz de curvatura negativa $W = -\nabla\nabla \ln p(y \mid \hat{f})$ [@Rasmussen2006]:

                ```{math}
                :label: eq-gpc-laplace
                q(f \mid y) = \mathcal{N}\!\left(\hat{f},\, (K^{-1} + W)^{-1}\right), \qquad
                p(y_* = 1 \mid X, y, x_*) \approx \int \sigma(f_*)\, \mathcal{N}(f_* \mid \mu_{f_*}, \sigma_{f_*}^2)\, df_*
                ```

                ```{math}
                :label: eq-lgcp-laplace
                Y_j \mid Z_j \sim \operatorname{Poisson}\!\left(\lambda_{\text{PPM}, j} \exp(Z_j)\right), \qquad
                Z \sim \mathcal{GP}\!\left(0,\, k_{\text{Matérn-}1.5}(s_j, s_k)\right)
                ```

                donde en {eq}`eq-gpc-laplace` $\sigma(\cdot)$ es la función logística que proyecta el campo latente hacia la probabilidad de excedencia extrema ($P_{\max} \ge P_{75}$ de cada fase) en **Clasificación por Proceso Gaussiano (`GPC`)**, y en {eq}`eq-lgcp-laplace` $Y_j$ es el conteo puntual observado en cada una de las $N_{\text{cel}} = 775$ celdas ($20 \times 20\text{ km}$), $\lambda_{\text{PPM}, j}$ es la tasa determinística base ajustada en el Capítulo 2 y $Z_j$ es un campo espacial latente continuo que da lugar al **Proceso de Cox Log-Gaussiano (`LGCP`)** [@Moller1998].

                La Tabla 4.12 y la Figura 4.11 demuestran el salto explicativo en las siete fases:
                - En **`GPC` Laplace**, la discriminación fuera de muestra supera de forma sistemática al GLM logístico lineal (`AUC = 0.8578` frente a `0.8027` en `P3`, y `0.6927–0.7680` en el resto del ciclo), capturando bolsas no lineales de lluvias extremas con calibración probabilística ajustada.
                - En **`LGCP` Laplace**, el campo gaussiano latente $Z(s)$ absorbe la variabilidad no capturada por las covariables fisiográficas lineales del PPM determinístico: el parámetro de sobredispersión de Pearson $\hat{\phi}$ colapsa desde `60.937 -> 1.927` en `P3`, `26.507 -> 1.124` en `P6.1` y `7.21 -> 1.238` en `P1`, mientras el índice global $I$ de Moran residual cambia de autocorrelación positiva severa ($+0.440$ a $+0.736$) a ausencia total de agrupamiento residual ($-0.079$ a $-0.197$) en todas las fases. Con ello se cierra el puente analítico unificado entre **patrones de puntos**, **datos areales** y **superficies estocásticas continuas**.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_gpc_and_lgcp_summary(),
                    caption="Tabla 4.12. Desempeño de Clasificación GPC Laplace (>= P75) y Proceso de Cox Log-Gaussiano LGCP en las 7 fases.",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_gpc_and_lgcp_spatial("P3")
                """
            ),
        ],
    )
    written.append("cap04/05_gp_equivalencia_kriging_gpc_lgcp.ipynb")

    return written
