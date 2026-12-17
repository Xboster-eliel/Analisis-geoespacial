"""Constructores del Capítulo 3 (Tema 2: Secciones 3.1–3.5 en Soporte II)."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_markdown, write_notebook


def build_cap03_explore_glm() -> list[str]:
    """Genera ``cap03/index.md`` y los cuadernos 3.1 a 3.5 de Soporte II."""
    written: list[str] = []

    write_markdown(
        "cap03/index.md",
        r"""
        ---
        title: "Capítulo 3 · Análisis de Datos Areales (Soporte II)"
        ---

        # Capítulo 3 · Análisis de Datos Areales (Soporte II)

        El Capítulo 3 abandona la abstracción puntual y evalúa las **envolventes convexas reales del escudo nuboso frío (CCS)** intersectadas sobre la malla regular de $N_{\text{cel}} = 775$ celdas ($20 \times 20\text{ km}$) y las $N_{\text{dep}} = 24$ unidades territoriales GADM 4.1 (**Soporte II**). Este cambio de soporte geométrico modifica profundamente todas las propiedades inferenciales observadas en el Capítulo 2:

        - **3.1 Coropletas, 24 departamentos y ciclo de vida normalizado (`#/12–#/13`)**: evaluación de nueve algoritmos de clasificación `mapclassify`, desacoplamiento físico extensivo–intensivo en el ciclo normalizado $p \in [0, 1]$ y ranking territorial completo.
        - **3.2–3.3 Tema 2.0: GLM areales y contraste de cambio de soporte (`#/11 · geometry`)**: réplica exacta de las cinco familias GLM sobre intersecciones de polígonos CCS y cuantificación del salto COSP frente al Capítulo 2.
        - **3.4 Pesos espaciales $W$, *Join Counts* y autocorrelación global GISA (`#/14/00–25`)**: sensibilidad ante seis definiciones de vecindad (`Queen`, `Rook`, `k-NN`, distancia y kernel) en ambas particiones.
        - **3.5 Clústeres locales LISA y colapso MAUP departamental (`#/14/26–33`)**: panel clásico $2\times 2$, correcciones FDR de Benjamini–Hochberg y Bonferroni, estabilidad por bandas de distancia y contraste malla vs. departamentos.
        - **3.6–3.8 Heterogeneidad y dependencia espacial (`#/15–#/21`)**: diagnósticos de Anselin, Paradoja de Simpson, Chow, multinivel, GWR, MGWR, SAR/SDM/GNS, propagación de choques, CAR/ICAR/Leroux/BYM y contraste combinado entre cobertura (`log_cov`) y severidad (`mean_max_pp`).
        """,
    )
    written.append("cap03/index.md")

    # --------------------------------------------------------------------------
    # 3.1 Coropletas, ciclo de vida normalizado y 24 departamentos
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/01_coropletas_y_ciclo_normalizado.ipynb",
        [
            md_cell(
                r"""
                # 3.1 Geovisualización coroplética, 24 departamentos y ciclo normalizado

                ## Clasificación de mapas coropléticos (GADF y ADCM)

                En cartografía areal, elegir cómo cortar una variable continua en $k=5$ clases cromáticas modifica la historia visual del mapa. Para evitar decisiones subjetivas se comparan los nueve algoritmos estándar de `mapclassify` mediante dos métricas objetivas: la **desviación absoluta respecto a la mediana de clase** ($\text{ADCM}$, que se minimiza) y la **bondad de ajuste de varianza** ($\text{GADF} = 1 - \sum \text{SSD}_c / \text{SSD}_{\text{total}} \in [0, 1]$, que se maximiza):

                ```{math}
                :label: eq-gadf
                \text{GADF} = 1 - \frac{\sum_{c=1}^{k}\sum_{i \in c}(y_i - \bar{y}_c)^2}{\sum_{i=1}^{N}(y_i - \bar{y})^2}, \qquad \text{ADCM} = \sum_{c=1}^{k}\sum_{i \in c}|y_i - \operatorname{med}(y_c)|
                ```

                donde $N = 775$ es el total de celdas, $k = 5$ es el número de intervalos cromáticos, $y_i$ es el valor areal observado en la celda $i$, $\bar{y}$ es el promedio nacional, $\bar{y}_c$ es la media dentro de la clase $c$ y $\operatorname{med}(y_c)$ es su mediana. El cociente en $\text{GADF}$ mide la fracción de varianza que permanece *dentro* de los intervalos; por ello $\text{GADF} \to 1$ indica clases internamente homogéneas, mientras $\text{ADCM}$ mide el error absoluto frente a la mediana de cada clase (robusto ante valores extremos asimétricos).

                Igualmente necesario es distinguir **variables intensivas o de cobertura equivalente** ($C_u$ de la Ecuación {eq}`eq-cov-equiv` en la Sección 1.3, normalizada por el área útil de cada unidad) frente a **variables extensivas** (área nubosa acumulada sin normalizar, que tiende a resaltar por tamaño bruto los polígonos extensos).

                ## Ciclo de vida normalizado $p_{j,i} \in [0,1]$ y desacoplamiento físico

                Al agrupar los $108{,}484$ pasos horarios en las tres etapas de progreso relativo (Ecuación {eq}`eq-ciclo-vida`, Sección 1.2), se mide por separado la **recurrencia anual media por celda** ($\text{año}^{-1}$) en Soporte II frente a Soporte I y el **progreso medio normalizado** $\bar{p}$ de los MCS que cruzan cada macrorregión colombiana [@Segura2026].

                **Lectura numérica:** En fase de máxima expansión `P5`, el algoritmo óptimo de **Fisher–Jenks** alcanza $\text{GADF} = 0.8023$ ($\text{ADCM} = 105{,}824.5$), es decir, el $80.23\%$ de la suma de cuadrados total queda explicada entre los cinco intervalos y apenas un $19.77\%$ permanece dentro de las clases.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_choropleth_classifiers("P5"),
                    caption="Tabla 3.1. Desempeño de los nueve algoritmos de clasificación coroplética (k = 5 clases) sobre cobertura CCS en P5 (malla 775 celdas).",
                    fmt={"GADF": "{:.4f}", "ADCM": "{:,.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_choropleth_vars_and_breaks("P5")
                """
            ),
            md_cell(
                r"""
                La Figura 3.1 contrasta la geografía física de la cobertura equivalente CCS (`P5`), el área nubosa bruta acumulada, la severidad media de precipitación `mean_max_pp` (que se acentúa nítidamente en el suroccidente Pacífico–Chocó respecto al centro-norte nuboso) y la partición óptima de Fisher–Jenks superpuesta sobre el histograma KDE empírico.

                En el ciclo de vida normalizado (Tablas 3.2–3.3 y Figura 3.2), se verifica cuantitativamente el **desacoplamiento extensivo–intensivo** esperado en la física convectiva [@Houze2004; @Segura2026]: mientras las variables extensivas alcanzan su apogeo en la fase madura ($1/3 \le p < 2/3$, donde el área mediana $A_{T_b}$ pasa de $12{,}306.9$ a $26{,}897.1\text{ km}^2$ y $Vol_{\max}$ salta $2.6\times$ hasta $4.24 \times 10^8\text{ m}^3\,\text{h}^{-1}$), la intensidad media $P_{\text{mean}}$ alcanza su techo desde la fase inicial ($2.58\text{ mm\,h}^{-1}$) y desciende luego de manera continua por expansión del yunque estratiforme ($2.37 \to 1.84\text{ mm\,h}^{-1}$). A escala regional (Tabla 3.3 y Figura 3.2a,d), las cuencas andinas y del Pacífico–Chocó muestran menor $\bar{p}$ ($0.4775\text{–}0.4914$, con predominio de génesis y madurez temprana), en contraste con el **Sector Marítimo** ($\bar{p} = 0.5502$ en Soporte II y $0.6024$ en Soporte I), donde transitan sistemas en fase madura-tardía. Además, la recurrencia areal en Soporte II ($340.91\text{–}763.38\text{ año}^{-1}$) supera en alrededor de **dos órdenes de magnitud** a la de centroides puntuales ($3.16\text{–}10.47\text{ año}^{-1}$).
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_normalized_lifecycle_phases(),
                    caption="Tabla 3.2. Desacoplamiento entre magnitudes extensivas e intensivas a lo largo del ciclo de vida normalizado.",
                    fmt={"Proporción (%)": "{:.2f}", "A_Tb med. (km²)": "{:,.1f}", "P_max med. (mm/h)": "{:.2f}", "P_mean med. (mm/h)": "{:.2f}"},
                ))
                display(bv.style_table(
                    bv.table_normalized_lifecycle_macroregions(),
                    caption="Tabla 3.3. Recurrencia anual media por celda y progreso medio normalizado p̄ por macrorregión: Soporte II vs. Soporte I.",
                    fmt={"Rec. anual S-II (año⁻¹)": "{:.2f}", "p̄ Soporte II": "{:.4f}", "Rec. anual S-I (año⁻¹)": "{:.2f}", "p̄ Soporte I": "{:.4f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_normalized_lifecycle()
                """
            ),
            md_cell(
                r"""
                Finalmente, las Tablas 3.4–3.5 y la Figura 3.3 proyectan esta cobertura real de escudos nubosos sobre las $24$ unidades territoriales GADM 4.1. En iniciación (`P1`), **Chocó** ocupa el primer lugar nacional ($C_{\text{eq}} = 437.73$ y la mayor tasa media de lluvia extrema entre los líderes, $19.68\text{ mm\,h}^{-1}$), seguido por Cesar, Norte de Santander y Magdalena. Al expandirse los escudos nubosos en `P5`, departamentos extensos del norte y occidente como **Antioquia** (`2,756.20`), **Córdoba** (`2,542.48`), **Bolívar** (`2,529.99`) y **Chocó** (`2,515.87`) concentran la mayor carga acumulada, mientras unidades andinas orientales como Cundinamarca o Bogotá D.C. presentan exposición equivalente de cinco a seis veces menor.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_departments_top(),
                    caption="Tabla 3.4. Primeras ocho unidades territoriales colombianas ordenadas por cobertura equivalente CCS en iniciación (P1).",
                    fmt={"Área (km²)": "{:,.1f}", "Cob. eq. P1": "{:.2f}", "Cob. eq. P5": "{:.2f}", "max_pp media P1 (mm/h)": "{:.2f}"},
                ))
                display(bv.style_table(
                    bv.table_departments_all24(),
                    caption="Tabla 3.5. Balance completo de cobertura equivalente CCS y severidad pluvial en las 24 unidades territoriales y marítimas GADM 4.1.",
                    fmt={"Área en W (km²)": "{:,.1f}", "Cob. eq. P1": "{:.2f}", "Cob. eq. P5": "{:.2f}", "Cob. eq. P6.2": "{:.2f}", "max_pp P1 (mm/h)": "{:.2f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_departments_coverage()
                """
            ),
        ],
    )
    written.append("cap03/01_coropletas_y_ciclo_normalizado.ipynb")

    # --------------------------------------------------------------------------
    # 3.2 Tema 2.0 GLM Areales: Gaussiano OLS y Logístico
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/02_glm_areales_gaussiano_logistico.ipynb",
        [
            md_cell(
                r"""
                # 3.2 Tema 2.0 · GLM Areales (Soporte II): Gaussiano OLS y Logístico

                ## Mismo experimento GLM sobre envolventes convexas reales (`geometry`)

                Para aislar el efecto puro del cambio de soporte espacial (COSP), en el bloque **Tema 2.0** se mantienen exactamente las mismas $775$ celdas y el mismo conjunto de predictores estandarizados del Capítulo 2, aplicando exactamente las formulaciones de la Ecuación {eq}`eq-glm-gauss-logit` (Sección 2.7) tras reemplazar el conteo puntual $C_i^{\text{pt}}$ por el **conteo de intersecciones de envolventes convexas CCS** $C_i^{\text{CCS}}$ (y sus excedencias extremas). En esta primera subhoja se examinan las dos familias continuas y binarias: **Regresión Lineal Gaussiana (OLS)** sobre $\ln(C_i^{\text{CCS}} + 1)$ y **Regresión Logística Binaria**.

                **Ejemplo numérico (`P1`, Soporte II):** Al evaluar presencia extrema ($P_{90}/Q_{75}$ sobre intersecciones de envolventes en `P1`, prevalencia $0.2503$), la discriminación logística salta de $\text{AUC} = 0.7323$ (centroides puntuales, Tabla 2.23) a **$\text{AUC} = 0.9606$** en Soporte II ($\text{AUC CV 5-Fold} = 0.9558$, índice de Brier $= 0.0552$, umbral óptimo de Youden $\tau^* = 0.329$). La geometría poligonal suaviza el ruido estocástico de punto único y separa con nitidez los corredores extremos del territorio estable.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                s_ols, c_ols = bv.table_glm_gauss_details("areal", "P1")
                display(bv.style_table(s_ols, caption="Tabla 3.6. Evolución de cuatro especificaciones OLS sobre ln(intersecciones CCS + 1) en Soporte II (P1).", fmt={"R²": "{:.4f}", "R² aj.": "{:.4f}", "AIC": "{:,.1f}", "RMSE": "{:.4f}"}))
                display(bv.style_table(c_ols, caption="Tabla 3.7. Coeficientes OLS estandarizados y VIF bajo geometría de envolventes CCS (Soporte II, P1).", fmt={"β": "{:.4f}", "EE": "{:.4f}", "t": "{:.2f}", "p-valor": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_gauss_spatial_and_diag("areal", "P1")
                """
            ),
            md_cell(
                r"""
                Aunque en `P1` (escudos aún compactos) el ajuste OLS global sobre $\ln(\text{conteo}+1)$ resulta moderado ($R^2 = 0.4991$), en cuanto los sistemas se expanden horizontalmente (`P2`–`P6.2`) el $R^2$ areal escala entre $0.7831$ (`P2`) y $0.8672$ (`P6.2`). Sin embargo, los mapas de residuales $Y - \hat{Y}$ y la curva móvil respecto a la distancia costera (Figura 3.4b,d) dejan al descubierto una estructura espacial remanente muy intensa: las celdas contiguas comparten el paso de un mismo escudo frío de decenas de miles de kilómetros cuadrados, violando el supuesto OLS de errores independientes.

                En el dominio binario (Tablas 3.8–3.10 y Figura 3.5), el contraste visual en mapa bajo umbral óptimo de Youden $\tau^* = 0.329$ (Figura 3.5b) muestra mínimos falsos positivos y omisiones, con una estabilidad destacada a lo largo de los cinco pliegues de validación cruzada ($\text{AUC} \in [0.9469, 0.9671]$, $\text{F1} \in [0.853, 0.892]$).
                """
            ),
            code_cell(
                r"""
                t_lg, c_lg, cv_lg = bv.table_glm_logit_details("areal", "P1", "presencia_extrema")
                display(bv.style_table(t_lg, caption="Tabla 3.8. Desempeño de objetivos logísticos binarios en Soporte II (P1).", fmt={"Prevalencia": "{:.4f}", "AUC-ROC": "{:.4f}", "R² Nagelkerke": "{:.4f}", "Brier": "{:.4f}", "Umbral Youden τ*": "{:.3f}"}))
                display(bv.style_table(c_lg, caption="Tabla 3.9. Coeficientes logísticos y Odds Ratios para presencia extrema bajo Soporte II (P1).", fmt={"β": "{:.4f}", "z": "{:.2f}", "p-valor": "{:.4f}", "Odds Ratio (OR)": "{:.4f}"}))
                display(bv.style_table(cv_lg, caption="Tabla 3.10. Validación cruzada estratificada 5-Fold en Soporte II (P1).", fmt={"AUC-ROC": "{:.4f}", "Exactitud": "{:.4f}", "Precisión": "{:.4f}", "Sensibilidad": "{:.4f}", "F1": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_logit_spatial_and_eval("areal", "P1")
                """
            ),
        ],
    )
    written.append("cap03/02_glm_areales_gaussiano_logistico.ipynb")

    # --------------------------------------------------------------------------
    # 3.3 Tema 2.0 GLM Areales: Poisson, NB2, ZINB y Contraste Dual COSP
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/03_glm_areales_conteo_y_cambio_soporte.ipynb",
        [
            md_cell(
                r"""
                # 3.3 Tema 2.0 · GLM Areales de Conteo y Contraste Combinado por Soportes Espaciales (COSP)

                ## Salto de régimen al pasar de centroides a envolventes CCS

                Al modelar conteos de intersecciones de envolventes CCS con Poisson, Binomial Negativa (NB2) y modelos cero-inflados (ZIP/ZINB, Ecuación {eq}`eq-nb2-zinb` de la Sección 2.8), el problema de cambio de soporte (COSP) [@Gotway2002] produce cuatro cambios estructurales profundos frente al Soporte I de las Secciones 2.7–2.8:

                1. **Desaparición total de ceros brutos en conteo general ($0.0\%$):** Como todo polígono convectivo maduro cubre en promedio entre $24.67$ y $149.52$ celdas, ninguna celda de la grilla queda vacía al considerar el conteo total de pasos CCS (`obs_zeros = 0` en `P1`–`P6.2`). La inflación de ceros solo reaparece cuando se define el régimen de **excedencias extremas** ($P_{90}$: $398$ de $775$ celdas en cero en `P1`, equivalentes al $51.4\%$).
                2. **Explosión de la sobredispersión de Poisson ($\hat{\phi}$ un orden de magnitud mayor):** El multiplicador de celdas por escudo nuboso infla $\hat{\phi}$ desde $6.44$ (centroides `P1`) hasta $41.83$ (CCS `P1`), desde $24.81$ hasta $274.35$ (`P6.1`) y desde $56.34$ hasta $680.08$ (`P3`).
                3. **Menor $\alpha$ cuadrático en NB2 pese a mayor $\hat{\phi}$:** Como la varianza escala con $\alpha \mu^2$ y la media $\mu$ de intersecciones CCS es decenas de veces mayor que la puntual, el parámetro $\alpha$ de heterogeneidad relativa resulta menor en Soporte II ($0.0553\text{–}0.1280$) que en Soporte I ($0.3934\text{–}0.8646$). En `P1`, NB2 recorta el $\text{AIC}$ en **$-27{,}771.3$ puntos** frente a Poisson ($37{,}429.3 \to 9{,}658.0$) y revela que Poisson subestimaba los errores estándar en un factor de $6.87\times$.
                4. **Consolidación absoluta de ZINB en excedencias extremas:** Mientras en Soporte I la prueba de Vuong ($z_{\text{ZINB vs NB}}$) oscilaba entre $-2.88$ y $+6.52$, en Soporte II es positiva y altamente significativa en **las siete fases** ($z \in [9.52, 12.74]$; $z = +12.14$ en `P1` y $+12.17$ en `P6.1`).
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_glm_dual(),
                    caption="Tabla 3.11. Contraste paralelo maestro de cinco familias GLM entre Soporte I (Cen.) y Soporte II (Env. CCS) en N = 775 celdas.",
                    fmt={
                        "OLS R² (Cen.)": "{:.4f}",
                        "OLS R² (Env.)": "{:.4f}",
                        "AUC P90 (Cen.)": "{:.4f}",
                        "AUC P90/Q75 (Env.)": "{:.4f}",
                        "Poisson φ̂ (Cen.)": "{:.2f}",
                        "Poisson φ̂ (Env.)": "{:.2f}",
                        "NB2 α (Cen.)": "{:.4f}",
                        "NB2 α (Env.)": "{:.4f}",
                        "Vuong z (Cen.)": "{:.2f}",
                        "Vuong z (Env.)": "{:.2f}",
                    },
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_dual_comparison()
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_dual_diagnostics()
                """
            ),
            md_cell(
                r"""
                Las Tablas 3.12–3.16 y la Figura 3.8 desglosan el detalle interno de los GLM de conteo y cero-inflación sobre `P1` en Soporte II: el transecto zonal 1D (Figura 3.8a) demuestra cómo el enlace logarítmico con términos cuadráticos reproduce la curvatura este–oeste sin los sesgos lineales del enlace identidad; la curva media–varianza (Figura 3.8b) se ajusta con precisión a la parábola NB2 ($\hat{\alpha} = 0.1280$); y el mapa espacial de probabilidad de cero estructural $\hat{\pi}_i$ (Figura 3.8d) delimita nítidamente las regiones andinas orientales y del suroeste seco estructuralmente excluidas del régimen de lluvia convectiva extrema $P_{90}$.
                """
            ),
            code_cell(
                r"""
                po_sp, nb_cmp, nb_c, zi_t, zi_c = bv.table_glm_poisson_nb_zi("areal", "P1")
                display(bv.style_table(po_sp, caption="Tabla 3.12. Especificaciones Poisson de enlace y offset en Soporte II (P1).", fmt={"AIC": "{:,.1f}", "Devianza": "{:,.1f}", "Dispersión φ̂": "{:.2f}", "Mín. pred.": "{:.2f}"}))
                display(bv.style_table(nb_cmp, caption="Tabla 3.13. Contraste Poisson vs. Binomial Negativa NB2 en Soporte II (P1).", fmt={"AIC": "{:,.1f}", "BIC": "{:,.1f}", "RMSE": "{:.3f}"}))
                display(bv.style_table(nb_c, caption="Tabla 3.14. Corrección de errores estándar NB2/Poisson e IRR en Soporte II (P1).", fmt={"β (NB2)": "{:.4f}", "EE (Poisson)": "{:.4f}", "EE (NB2)": "{:.4f}", "Razón EE (NB/Pois)": "{:.2f}", "IRR = exp(β)": "{:.4f}"}))
                display(bv.style_table(zi_t, caption="Tabla 3.15. Torneo de modelos en excedencias extremas P90 en Soporte II (P1).", fmt={"AIC": "{:,.1f}", "Error ceros": "{:.1f}", "RMSE": "{:.3f}", "Vuong z": "{:.2f}"}))
                display(bv.style_table(zi_c, caption="Tabla 3.16. Coeficientes de inflación (γ) y conteo (β) ZINB en Soporte II (P1).", fmt={"Coeficiente": "{:.4f}", "z": "{:.2f}", "p-valor": "{:.4f}", "exp(coef)": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_poisson_nb_zi_detail("areal", "P1")
                """
            ),
        ],
    )
    written.append("cap03/03_glm_areales_conteo_y_cambio_soporte.ipynb")

    # --------------------------------------------------------------------------
    # 3.4 Pesos espaciales W, Join Counts y GISA
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/04_pesos_w_y_gisa.ipynb",
        [
            md_cell(
                r"""
                # 3.4 Matriz de pesos espaciales $W$, *Join Counts* y autocorrelación GISA

                ## Definición geométrica y topológica de vecindad en datos areales

                Los modelos GLM de las secciones anteriores asumieron que las $775$ celdas son observaciones independientes entre sí. En Soporte II, donde cada nube cubre más de un centenar de celdas vecinas, esa suposición se rompe. Para medir e incorporar la vecindad se construye la **matriz de pesos espaciales** $W = [w_{ij}]$ estandarizada por filas ($\sum_j w_{ij} = 1$, con $w_{ii} = 0$), evaluando seis criterios topológicos y métricos [@Rey2022]: contigüidad de reina (`Queen`, lados + vértices, media $k = 7.72$ vecinos), torre (`Rook`, solo lados), $k$ vecinos más cercanos (`k-NN` con $k=4$ y $k=8$), banda de distancia métrica ($\le 150\text{ km}$) y decaimiento continuo por kernel triangular.

                Con $W$ definida se evalúa la **autocorrelación global (GISA)** mediante el índice $I$ de Moran para variables continuas y las pruebas binarias *Join Counts* (`BB` = negro–negro, `BW` = blanco–negro) sobre celdas por encima o debajo de la mediana:

                ```{math}
                :label: eq-moran-gisa
                I = \frac{n}{S_0}\frac{\sum_{i=1}^{n}\sum_{j=1}^{n} w_{ij}(y_i - \bar{y})(y_j - \bar{y})}{\sum_{i=1}^{n}(y_i - \bar{y})^2}, \qquad (W y)_i = \sum_{j=1}^{n} w_{ij} y_j, \qquad S_0 = \sum_{i=1}^{n}\sum_{j=1}^{n} w_{ij}
                ```

                donde $n$ es el número de unidades espaciales ($775$ celdas o $24$ departamentos), $y_i$ es el valor areal observado en la unidad $i$ con promedio $\bar{y}$, $w_{ij} \ge 0$ es el peso espacial entre $i$ y $j$, $(Wy)_i$ es el **rezago espacial** (promedio ponderado de las unidades vecinas a $i$), y $S_0$ es la suma total de pesos (bajo estandarización por filas sin unidades aisladas, $\sum_j w_{ij} = 1 \Rightarrow S_0 = n$, simplificando el factor inicial $n/S_0$ a $1$). Valores de $I$ próximos a $+1$ indican fuerte agrupamiento espacial positivo; bajo ausencia de autocorrelación espacial, su esperanza teórica es $E[I] = -1/(n - 1)$ (aproximadamente $-0.0013$ para $n=775$).

                **Ejemplo numérico (`P1`, celda `c_6_9` en Quibdó–Chocó):** Bajo matriz `Queen`, la celda focal posee $8$ vecinas inmediatas con peso uniforme $w_{ij} = 1/8 = 0.125$ cada una, de modo que su rezago espacial $(Wy)_i$ promedia exactamente esas $8$ celdas contiguas. En `P1`, el índice global de Moran en malla es $I = 0.9327$ ($z_{\text{sim}} = 50.94, p = 0.001$) y las uniones Alto–Alto binarias alcanzan $\text{BB} = 1{,}319$ frente a un esperado aleatorio de $734.8$ ($p = 0.001$).
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_weights_sensitivity(),
                    caption="Tabla 3.17. Sensibilidad del índice global I de Moran de cobertura CCS ante seis esquemas de pesos W en la malla regular (p_perm = 0.001).",
                    fmt={"Queen": "{:.4f}", "Rook": "{:.4f}", "k-NN (k=4)": "{:.4f}", "k-NN (k=8)": "{:.4f}", "Distancia ≤150 km": "{:.4f}", "Kernel triangular": "{:.4f}"},
                ))
                display(bv.style_table(
                    bv.table_weights_grid_vs_dept("P1"),
                    caption="Tabla 3.18. Propiedades estructurales de W, autocorrelación de Moran y Join Counts en P1: malla regular (775) vs. departamentos (24).",
                    fmt={"Vec. med.": "{:.2f}", "% no ceros": "{:.1f}", "I de Moran": "{:.4f}", "z_sim": "{:.2f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_weights_graph_lag_joincounts("P1")
                """
            ),
            md_cell(
                r"""
                Las Tablas 3.17–3.18 y la Figura 3.9 demuestran tres propiedades robustas de la estructura areal:

                1. **Invariancia topológica en malla regular:** El índice $I$ de Moran asciende de $0.9327$ (`P1`) hasta $0.9750$ (`P6.2`) bajo contigüidad `Queen` y se mantiene entre $0.9285$ y $0.9855$ en `Rook`, `k-NN` y kernel triangular. Únicamente la banda amplia $\le 150\text{ km}$ (con $k \approx 138$ vecinos promedio) suaviza $I$ hasta $0.8339\text{–}0.9310$.
                2. **Atenuación MAUP en partición departamental ($N_{\text{dep}} = 24$):** Al agregar a polígonos GADM 4.1 (`P1`), el índice de Moran `Queen` desciende a $I = 0.5461$ ($z_{\text{sim}} = 4.50$), porque promediar dentro de departamentos extensos suaviza gradientes cordilleranos locales y deja apenas $16.67\%$ de entradas no nulas en $W$ (frente a $1.0\%$ en malla $775$).
                3. **Alcance físico del correlograma (`25–475 km`):** En la Figura 3.10b, la autocorrelación espacial decae monotónicamente desde $I > 0.87$ en el primer anillo hasta cruzar el umbral cero alrededor de $225\text{–}275\text{ km}$, delimitando la escala característica de los complejos convectivos regionales colombianos.
                """
            ),
            code_cell(
                r"""
                bv.fig_choropleth_moran_lisa()
                """
            ),
            code_cell(
                r"""
                bv.fig_weights_and_mc_moran()
                """
            ),
        ],
    )
    written.append("cap03/04_pesos_w_y_gisa.ipynb")

    # --------------------------------------------------------------------------
    # 3.5 LISA y colapso MAUP departamental
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/05_lisa_y_clusteres_locales.ipynb",
        [
            md_cell(
                r"""
                # 3.5 Autocorrelación local LISA y sensibilidad MAUP bajo control FDR

                ## Descomponer la señal global en focos y sumideros locales

                Un índice global $I > 0.93$ confirma que valores altos se rodean de valores altos, pero no indica dónde están los núcleos concretos ni si existen islas atípicas. Los **Indicadores Locales de Asociación Espacial (LISA)** [@Anselin1995] descomponen el estadístico global asignando a cada celda $i$ su contribución local $I_i$:

                ```{math}
                :label: eq-lisa
                I_i = \frac{z_i}{m_2}\sum_{j=1}^{n} w_{ij} z_j, \qquad m_2 = \frac{1}{n}\sum_{i=1}^{n} z_i^2, \qquad \sum_{i=1}^{n} I_i = S_0 \, I
                ```

                donde $z_i = y_i - \bar{y}$ es la desviación de la unidad $i$ respecto a la media nacional, $m_2$ es la varianza muestral global (constante para todas las celdas), $\sum_{j=1}^{n} w_{ij} z_j$ es el rezago espacial centrado de los vecinos de $i$, y la identidad aditiva final garantiza que el promedio de los $I_i$ bajo pesos estandarizados por filas ($S_0 = n$) coincide exactamente con el índice global $I$.

                Al probar significancia simultánea en $775$ celdas mediante $999$ permutaciones condicionales, un umbral ingenuo $p < 0.05$ produciría alrededor de $39$ falsos positivos por puro azar. Por ello aplicamos la corrección estricta por **tasa de falsos descubrimientos (FDR) de Benjamini–Hochberg** ($p_{(k)} \le \frac{k}{n}\alpha_{\text{FDR}}$ con $\alpha_{\text{FDR}} = 0.05$) [@Benjamini1995], clasificando cada unidad estadísticamente significativa en puntos calientes **Alto–Alto (`HH`, $z_i > 0, \sum w_{ij}z_j > 0$)**, sumideros fríos **Bajo–Bajo (`LL`, $z_i < 0, \sum w_{ij}z_j < 0$)** o atípicos espaciales (`HL`, `LH`).

                **Hallazgo de escala (MAUP):** Mientras la malla regular de $20\text{ km}$ identifica en `P1` un frente robusto de **$170$ celdas `HH` y $119$ celdas `LL`** tras ajuste FDR (y $0$ atípicos `HL/LH`), al repetir exactamente el mismo cálculo sobre los **$24$ departamentos GADM 4.1**, las unidades `HH` y `LL` colapsan a **`0 / 0`** bajo FDR ($24$ `NS`) por pérdida de potencia estadística al reducir $N$ de $775$ a $24$. Este contraste constituye una evidencia empírica clara en favor del análisis sub-departamental en gestión hidrometeorológica.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_areal_moran_lisa(),
                    caption="Tabla 3.19. Autocorrelación global Queen y conteo de clústeres LISA en malla regular (bruto p < 0.05 vs. corrección FDR).",
                    fmt={"I de Moran (Queen)": "{:.4f}", "p_perm": "{:.3f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_lisa_classic_2x2_and_maup("P1")
                """
            ),
            md_cell(
                r"""
                La Figura 3.12 muestra el contraste visual completo en `P1`: la magnitud continua $I_i$ (panel a) traza el gradiente del Pacífico–Chocó al Bajo Magdalena; los clústeres `FDR` en malla de $20\text{ km}$ (panel b) delimitan nítidamente $170$ celdas `HH` y $119$ `LL`; la partición departamental (panel c) queda completamente silenciada tras corrección FDR (`0 HH / 0 LL`); y el diagrama de dispersión de Moran (panel d) alinea la práctica totalidad de las observaciones en los cuadrantes I (`HH`) y III (`LL`) con pendiente $I = 0.9327$.

                Al desagregar por banda métrica y por jurisdicción (Tablas 3.20 y 3.21), **Chocó** ($81$ de sus $114$ celdas en `HH` FDR, $I_i$ medio $= 1.284$), **Antioquia** y los departamentos del Bajo Magdalena concentran el bloque caliente, mientras la sensibilidad por radio demuestra que solo bandas artificialmente grandes ($\ge 100\text{–}150\text{ km}$) introducen atípicos de transición en frontera (`HL/LH`), ausentes bajo vecindad local compacta (`Queen` o $\le 50\text{ km}$).
                """
            ),
            code_cell(
                r"""
                ds_lisa, dept_lisa = bv.table_lisa_maup_and_departments("P1")
                display(bv.style_table(ds_lisa, caption="Tabla 3.20. Estabilidad de clústeres LISA ante ampliación de banda métrica de vecindad (P1, 25–150 km).", fmt={"Vec. medio": "{:.1f}", "Moran I": "{:.4f}"}))
                display(bv.style_table(dept_lisa, caption="Tabla 3.21. Desagregación departamental de celdas LISA significativas (P1, Queen, primeras 12 unidades).", fmt={"I_i medio": "{:.3f}"}))
                """
            ),
        ],
    )
    written.append("cap03/05_lisa_y_clusteres_locales.ipynb")

    return written
