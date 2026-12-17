"""Constructores del Capítulo 2 (Tema 1.1: Patrones de Puntos 2.1–2.6 en Soporte I)."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_markdown, write_notebook


def build_cap02_point() -> list[str]:
    """Genera ``cap02/index.md`` y los seis cuadernos iniciales de Soporte I."""
    written: list[str] = []

    write_markdown(
        "cap02/index.md",
        r"""
        ---
        title: "Capítulo 2 · Análisis de Patrones de Puntos (Soporte I)"
        ---

        # Capítulo 2 · Análisis de Patrones de Puntos (Soporte I)

        En el **Soporte I**, cada paso horario de un sistema convectivo de mesoescala queda representado por el **centroide geométrico puntual** $s_i = (x_i, y_i) \in W \subset \mathbb{R}^2$ de su envolvente nubosa fría. Este capítulo recorre de forma completa y articulada toda la secuencia analítica del Tema 1 del curso [@Diggle1985; @Baddeley2014; @aristizabal_libro_03]:

        - **2.1 Visualización, centrografía y envolventes geométricas (`#/10/07–12`)**: centro medio, mediana espacial, elipse SDE, desplazamientos estacionales/diurnos/decadales/ponderados y cinco geometrías envolventes.
        - **2.2 Aleatoriedad CSR, cuadrantes, MAUP, KDE, Nadaraya–Watson y PPM (`#/10/13–25`)**: contraste CSR en soporte $W$ frente a Forma Alfa, teselación regular y hexagonal, unidades GADM 4.1, sensibilidad del ancho de banda $h$ en KDE y modelos PPM log-lineales.
        - **2.3 Métodos de distancia y segundo orden (`#/10/26–33`)**: vecino más cercano de Clark–Evans (Donnelly, Naive, Monte Carlo, Bootstrap y control lagrangiano), multi-orden $ANN_k$, $G(r)$, $F(r)$, $K(r)/L(r)$ de Ripley y función de correlación de pares $g(r)$ (`pcf`).
        - **2.4 Agrupamiento por densidad DBSCAN y HDBSCAN (`#/10/34–38`)**: detección de codo $k$-dist, sensibilidad de $24$ escenarios $(\varepsilon \times \text{minPts})$, percolación macro-regional y comparación con HDBSCAN de densidad variable.
        - **2.5 Patrones marcados, Ward, $K$-Medias y regionalización `KNN` (`#/10/39–57`)**: dendrograma y correlación cofenética, análisis PCA y silueta en $K$-Medias y restricción de contigüidad espacial.
        - **2.6 Marcas físicas y dinámica temporal (ciclo diurno, estacional e interanual)**: matrices de correlación de Spearman, tasas normalizadas por horas válidas de muestreo y evolución interna de sistemas longevos `P6.2`.
        - **2.7–2.8 Modelos GLM en Soporte I (`#/11/00–24`)**: las cinco familias GLM aplicadas a los conteos puntuales en las $775$ celdas.
        """,
    )
    written.append("cap02/index.md")

    # --------------------------------------------------------------------------
    # 2.1 Visualización y centrografía
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/01_visualizacion_y_centrografia.ipynb",
        [
            md_cell(
                r"""
                # 2.1 Visualización, centrografía y envolventes geométricas

                ## Qué mide la centrografía y por qué importa la proyección métrica

                Al examinar miles de tormentas sobre Colombia, la primera pregunta exploratoria consiste en localizar el "centro de gravedad" del fenómeno, medir qué tan disperso está alrededor de ese centro e identificar si se alinea en una dirección preferente (por ejemplo, siguiendo las cordilleras o el litoral). Medir esto en grados geográficos (`EPSG:4326`) distorsionaría las distancias norte–sur frente a las este–oeste; por ello todo el estudio trabaja en kilómetros proyectados (`EPSG:9377`).

                La **centrografía** resume la tendencia de primer orden mediante tres indicadores complementarios: el **centro medio** $(\bar{X}, \bar{Y})$, la **mediana espacial** (robusta frente a eventos periféricos extremos en el océano o la Amazonia) y la **distancia estándar isotrópica** $R_s$, junto con los semiejes mayor $a_{\text{SDE}}$, menor $b_{\text{SDE}}$ y orientación $\theta$ de la elipse de desviación estándar (SDE):

                ```{math}
                :label: eq-centrografia
                (\bar{X}, \bar{Y}) = \left(\frac{1}{n}\sum_{i=1}^{n} x_i,\; \frac{1}{n}\sum_{i=1}^{n} y_i\right), \qquad R_s = \sqrt{\frac{1}{n}\sum_{i=1}^{n}\left[(x_i - \bar{X})^2 + (y_i - \bar{Y})^2\right]}, \qquad \text{Anisotropía} = 1 - \frac{b_{\text{SDE}}}{a_{\text{SDE}}}
                ```

                donde $(x_i, y_i)$ son las coordenadas métricas (`EPSG:9377`, en $\text{km}$) de los $n$ centroides de la muestra, $(\bar{X}, \bar{Y})$ es el centro medio geográfico, $R_s$ ($\text{km}$) mide la dispersión radial alrededor de ese centro, y $a_{\text{SDE}}, b_{\text{SDE}}$ ($\text{km}$) son respectivamente los semiejes mayor y menor de la elipse de desviación estándar orientados según el ángulo azimutal $\theta$ (anisotropía nula si $a_{\text{SDE}} = b_{\text{SDE}}$).

                Cuando las ubicaciones se ponderan por una marca física $w_i \ge 0$ (como intensidad `max_pp`, área nubosa `area_tb` o duración $D$), se obtiene el **centro medio ponderado** $\bar{X}_w = \sum_{i=1}^{n} w_i x_i / \sum_{i=1}^{n} w_i$ (análogamente $\bar{Y}_w$), revelando hacia dónde se desplazan los sistemas más energéticos. Finalmente, delimitar la extensión espacial mediante rectángulo mínimo envolvente (`MBR`), casco convexo o **forma alfa cóncava** permite cuantificar cuánto territorio efectivo ocupa la convección dentro de $W$ sin inflar esquinas vacías [@Baddeley2014].

                **Ejemplo numérico:** En iniciación (`P1`, $n = 11{,}531$ centroides), el centro medio se ubica en $(4{,}707.42;\, 2{,}304.33)\text{ km}$ y la disipación (`P2`) en $(4{,}676.17;\, 2{,}327.89)\text{ km}$. Por teorema de Pitágoras sobre el plano métrico, el desplazamiento neto ciclo-vital es $\Delta = \sqrt{(-31.25)^2 + (+23.56)^2} = 39.14\text{ km}$ hacia el **noroeste**.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_point_first_order(),
                    caption="Tabla 2.1. Métricas centrográficas globales de primer orden en Soporte I (MAGNA-SIRGAS Origen Nacional, EPSG:9377).",
                    fmt={"R_s (km)": "{:.2f}", "Ángulo (°)": "{:.2f}", "Anisotropía": "{:.3f}", "Casco convexo (km²)": "{:,.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_centrography_sde_drift()
                """
            ),
            md_cell(
                r"""
                La Tabla 2.1 y la Figura 2.1 muestran tres patrones físicos consistentes:

                1. **Advección media hacia el noroeste (`39.14 km` entre `P1` y `P2`):** La génesis (`P1`) se centra ligeramente más al este y sur que la disipación (`P2`), evidenciando propagación promedio desde las vertientes andinas y valles internos hacia el Pacífico norte y el Caribe occidental [@Poveda2014; @Zuluaga2015].
                2. **Contracción espacial conforme madura el sistema:** La distancia estándar $R_s$ cae de $228.93\text{ km}$ (`P1`) y $228.71\text{ km}$ (`P2`) a $193.48\text{ km}$ (`P5`) y $192.33\text{ km}$ en sistemas de larga duración (`P6.2`). Los MCS más extensos y persistentes no nacen en cualquier sector del dominio, sino concentrados en corredores húmedos específicos.
                3. **Alineación andino-caribeña estable:** El eje mayor de la elipse SDE mantiene una orientación casi constante entre $60.11^\circ$ (`P6.1`) y $65.44^\circ$ (`P2`) (rumbo suroeste–noreste), mientras su anisotropía crece de $0.236$ (`P1`) hasta $0.318$ (`P6.2`).

                Al descomponer la iniciación `P1` según estacionalidad, ciclo diurno, décadas y ponderación por marcas (Tabla 2.2 y Figura 2.2), la señal climatológica se vuelve todavía más elocuente.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_centrography_shifts("P1"),
                    caption="Tabla 2.2. Desplazamientos centrográficos de P1 según estación (DEF–SON), hora local, década y ponderación por marcas físicas.",
                    fmt={"R_s (km)": "{:.2f}", "θ SDE (°)": "{:.1f}", "Desplaz. Δ (km)": "{:.2f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_centrography_marginals()
                """
            ),
            md_cell(
                r"""
                El análisis marginal y de desplazamientos (Figura 2.2a–b, Tabla 2.2) revela la firma directa del ciclo anual de la ZCIT: en el trimestre seco del norte **DEF** el centro medio se repliega al suroeste ($\Delta = 77.0\text{ km}$ respecto a la media anual), mientras en **JJA** y **SON** migra hacia el norte-noreste hasta la llanura Caribe y el valle medio del Magdalena [@Poveda2020]. Asimismo, ponderar por `max_pp` desplaza el baricentro hacia el sur-suroeste por la extrema intensidad pluviométrica del litoral Pacífico–Chocó. Finalmente, al comparar las cinco geometrías de extensión (Tabla 2.3 y Figura 2.2c), la forma alfa y el casco convexo en extremos $P_{90}$ coinciden exactamente en un $89.93\%$ del área de estudio $W$, frente al $91.8\%$ del rectángulo mínimo rotado (`MRR`).
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_extent_envelopes("P1"),
                    caption="Tabla 2.3. Área y cobertura relativa sobre W de las cinco envolventes geométricas en P1.",
                    fmt={"Área (km²)": "{:,.1f}", "% de W": "{:.2f}"},
                ))
                """
            ),
        ],
    )
    written.append("cap02/01_visualizacion_y_centrografia.ipynb")

    # --------------------------------------------------------------------------
    # 2.2 CSR, Cuadrantes, MAUP, Hex-binning, KDE, Nadaraya-Watson y PPM
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/02_csr_cuadrantes_kde_ppm.ipynb",
        [
            md_cell(
                r"""
                # 2.2 Aleatoriedad CSR, cuadrantes, MAUP, KDE, Nadaraya–Watson y PPM

                ## Del conteo en celdas al riesgo del efecto MAUP

                Para contrastar si las tormentas se distribuyen al azar (**Aleatoriedad Espacial Completa**, CSR, con densidad uniforme $\lambda = n / |W|$), la estadística espacial divide primero la ventana $W$ en cuadrantes o hexágonos y compara el conteo observado $O_k$ de cada celda contra su valor esperado $E_k = \lambda A_k$. Dos índices resumen esta desviación: la razón varianza–media ($\text{VMR} = s^2 / \bar{O}$, igual a $1$ en un proceso de Poisson homogéneo) y el estadístico de bondad de ajuste de Pearson:

                ```{math}
                :label: eq-quadrat-chi2
                \chi^2 = \sum_{k=1}^{m} \frac{(O_k - E_k)^2}{E_k}, \qquad I_d = m\,\frac{\sum_{k=1}^{m} O_k(O_k - 1)}{N(N - 1)}
                ```

                donde $m$ es el número de celdas o cuadrantes en los que se divide $W$, $O_k$ es el conteo observado de centroides en el $k$-ésimo cuadrante, $E_k = \lambda A_k$ es el conteo esperado bajo CSR para su área $A_k$ ($\text{km}^2$), $N = \sum_{k=1}^{m} O_k$ es el total de eventos en la muestra, y $I_d$ es el **índice de dispersión de Morisita** ($I_d = 1$ bajo aleatoriedad uniforme, $I_d > 1$ bajo agrupamiento y $I_d < 1$ en patrones regulares). Sin embargo, cambiar el tamaño o la forma de las celdas (cuadrados de $25, 50, 100\text{ km}$, grillas `QStatistic` $2\times 2$ a $6\times 6$, hexágonos o departamentos) modifica sustancialmente la magnitud aparente de $\chi^2$ y $\text{VMR}$, fenómeno conocido como el **Problema de la Unidad Areal Modificable (MAUP)**.

                ## Superficies continuas: KDE de Diggle, Nadaraya–Watson y Poisson PPM

                Para evitar fronteras discretas arbitrarias se estima la intensidad continua $\hat{\lambda}(s)$ en cualquier punto $s = (x, y) \in W$ mediante un **núcleo gaussiano isotrópico bidimensional** $K_h$ de ancho de banda $h$ ($\text{km}$) junto con el factor de **corrección de borde de Diggle** $e_h(s_i)$ [@Diggle1985]:

                ```{math}
                :label: eq-kde-kernel
                K_h(u) = \frac{1}{2\pi h^2}\exp\!\left(-\frac{\|u\|_2^2}{2h^2}\right), \qquad e_h(s_i) = \int_W K_h(s - s_i)\,ds
                ```

                Con estas piezas, la intensidad puntual corregida por borde y el promedio condicional suavizado de una marca física (**estimador de Nadaraya–Watson**) se calculan como:

                ```{math}
                :label: eq-kde-nw
                \hat{\lambda}_{\text{Diggle}}(s) = \sum_{i=1}^{n} \frac{K_h(s - s_i)}{e_h(s_i)}, \qquad \hat{m}_{\text{NW}}(s) = \frac{\sum_{i=1}^{n} K_h(s - s_i)\, m_i}{\sum_{i=1}^{n} K_h(s - s_i)}
                ```

                donde cada término cumple una función precisa:

                - $s = (x, y) \in W$ y $s_i = (x_i, y_i)$: ubicación de evaluación y coordenada observada del $i$-ésimo centroide ($i = 1, \dots, n$, en $\text{km}$).
                - $h > 0$: ancho de banda o desviación estándar espacial del kernel ($\text{km}$), que regula el compromiso entre sesgo y varianza ($h \in \{15, 25, 40, 60\}\text{ km}$).
                - $K_h(s - s_i)$ ($\text{km}^{-2}$): densidad gaussiana bidimensional evaluada a la distancia euclidiana $\|s - s_i\|_2$.
                - $e_h(s_i) \in (0, 1]$: fracción de la masa de probabilidad del núcleo centrado en $s_i$ que cae dentro de la ventana $W$. Para puntos interiores alejados de la frontera, $e_h(s_i) \approx 1$; cerca del litoral Pacífico o del mar Caribe parte de la campana gaussiana sale de $W$ ($e_h(s_i) < 1$), por lo que dividir entre $e_h(s_i)$ evita subestimar la densidad costera y conserva la integral total $\int_W \hat{\lambda}_{\text{Diggle}}(s)\,ds \approx n$.
                - $m_i$: marca física asociada al $i$-ésimo sistema (`max_pp` en $\text{mm\,h}^{-1}$, `area_tb` en $\text{km}^2$ o duración $D$ en $\text{h}$). En $\hat{m}_{\text{NW}}(s)$, el numerador y el denominador comparten el mismo kernel, cancelando la frecuencia espacial de eventos para estimar el valor esperado condicional de la marca dada una ocurrencia en $s$.

                Conviene no confundir ambas superficies: $\hat{\lambda}_{\text{Diggle}}(s)$ responde *dónde ocurren más tormentas* ($\text{eventos}\cdot\text{km}^{-2}$), mientras $\hat{m}_{\text{NW}}(s)$ responde *qué tan intensas, extensas o duraderas son cuando ocurren allí*. Por último, el modelo **Poisson inhomogéneo (PPM)** de la Ecuación {eq}`eq-ppm` (Sección 1.3) explica paramétricamente $\ln\lambda(s)$ ajustando su log-verosimilitud sobre una **malla de cuadratura de Berman–Turner** de $10 \times 10\text{ km}$ ($2{,}983$ celdas más los $n$ eventos) [@Baddeley2000; @Baddeley2014]:

                ```{math}
                :label: eq-ppm-bt
                \ell(\boldsymbol{\beta}) \approx \sum_{k=1}^{M} w_k \left[\tilde{y}_k \ln\lambda(s_k) - \lambda(s_k)\right], \qquad \tilde{y}_k = \frac{\mathbf{1}(s_k \text{ es evento})}{w_k}
                ```

                donde $M = 2{,}983 + n$ es el total de puntos de cuadratura, $w_k > 0$ ($\text{km}^2$) es el peso de área de Berman–Turner asignado a $s_k$ (de modo que $\sum w_k = |W|$), y $\tilde{y}_k$ transforma la verosimilitud puntual continua en una regresión de Poisson ponderada sobre las covariables $z_m(s_k)$ (`x_km`, `y_km` y distancia a la costa).

                **Ejemplo numérico (`P1`):** Con $n = 11{,}531$ eventos en $|W| = 296{,}021.12\text{ km}^2$, la intensidad homogénea teórica bajo CSR es $\lambda_{\text{CSR}} = 11{,}531 / 296{,}021.12 = 0.03895\text{ eventos/km}^2$ ($38.95\text{ eventos por }1{,}000\text{ km}^2$). En KDE con $h = 25\text{ km}$, la integral numérica sobre $W$ reproduce $11{,}510.2$ eventos esperados ($99.8\%$ de conservación de masa) gracias a la corrección de Diggle $e_h(s_i)$.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_quadrats_maup("P1"),
                    caption="Tabla 2.4. Sensibilidad MAUP del análisis de cuadrantes en P1 en nueve particiones (regulares QStatistic, cuadradas y hexagonales).",
                    fmt={"χ²": "{:,.1f}", "VMR": "{:.2f}", "Morisita I_d": "{:.4f}", "p_MC": "{:.3f}"},
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_irregular_departments_point("P1"),
                    caption="Tabla 2.5. Diez unidades territoriales GADM 4.1 con mayor densidad puntual de iniciación convectiva (P1) dentro de W.",
                    fmt={"Área en W (km²)": "{:,.1f}", "Dens. (ev / 10³ km²)": "{:.2f}", "max_pp med. (mm/h)": "{:.2f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_csr_and_quadrats_hex()
                """
            ),
            md_cell(
                r"""
                La Tabla 2.4 confirma el rechazo unánime de CSR ($p_{\text{MC}} \le 0.002$) en todas las geometrías: al pasar de celdas finas ($25\text{ km}$, $514$ celdas, $\text{VMR} = 11.46$) a cuadrantes gruesos $2 \times 2$ ($\text{VMR} = 105.08$), la agregación multiplica artificialmente la razón varianza–media casi diez veces, aunque el índice de Morisita $I_d$ permanece estable alrededor de $1.03\text{–}1.45$. En la partición administrativa real (Tabla 2.5), **Cesar** ($77.5$ eventos/$10^3\text{ km}^2$), **Norte de Santander**, **Magdalena**, **Chocó** y **Bolívar** lideran la densidad puntual de iniciación en `P1`.

                La Figura 2.4 unifica la lectura visual de los seis métodos de primer orden aplicados sobre `P1` (observado frente a CSR, cuadrantes de $50\text{ km}$, unidades GADM 4.1, KDE Diggle $h=25\text{ km}$, Nadaraya–Watson de `max_pp` e intensidad predicha del PPM), mientras la Tabla 2.6 y la Figura 2.5 evalúan el compromiso sesgo–varianza de KDE al variar el ancho de banda $h$ de $15$ a $60\text{ km}$ junto a las superficies condicionales de área nubosa y duración.
                """
            ),
            code_cell(
                r"""
                bv.fig_density_kde_ppm()
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_kde_sensitivity("P1"),
                    caption="Tabla 2.6. Sensibilidad de la intensidad KDE Diggle (P1) ante cuatro anchos de banda h (15 a 60 km).",
                    fmt={"Mín. (ev/km²)": "{:.5f}", "Media (ev/km²)": "{:.5f}", "Pico máx. (ev/km²)": "{:.5f}", "Integral en W": "{:,.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_kde_multibandwidth_and_nw()
                """
            ),
            md_cell(
                r"""
                El contraste entre las Figuras 2.4e y 2.5c–d es físicamente revelador: mientras la frecuencia de iniciación (KDE) se concentra en el valle del Cesar–Magdalena y el litoral del Chocó, la superficie Nadaraya–Watson de `max_pp` alcanza sus máximos al suroeste sobre el **Pacífico–Chocó**, en tanto que la mayor área nubosa esperada (`area_tb`) y mayor duración ($D$) aparecen en los extremos noroccidental y marítimo. Finalmente, el ajuste paramétrico PPM (Tablas 2.7 y 2.8) muestra una reducción pronunciada del criterio de información desde el modelo homogéneo $M_0$ ($\text{AIC} = 18{,}156.3$) hasta $M_2$ con distancia a la costa ($\text{AIC} = 16{,}822.4$), evidenciando que la proximidad al océano ejerce un control estadísticamente significativo sobre la intensidad puntual de iniciación convectiva.
                """
            ),
            code_cell(
                r"""
                m_ppm, c_ppm = bv.table_ppm_models_and_coefs("P1")
                display(bv.style_table(m_ppm, caption="Tabla 2.7. Comparación de modelos Poisson PPM en P1 (M0 homogéneo vs. M1 lineal vs. M2 con distancia a la costa).", fmt={"AIC": "{:,.1f}", "Devianza": "{:,.1f}", "Log-Verosim.": "{:,.1f}", "Pseudo-R²": "{:.4f}"}))
                display(bv.style_table(c_ppm, caption="Tabla 2.8. Coeficientes estimados del modelo Poisson PPM completo (M2, P1).", fmt={"β estimado": "{:.4f}", "exp(β)": "{:.4f}", "EE": "{:.4f}", "z": "{:.2f}", "p-valor": "{:.4f}"}))
                """
            ),
        ],
    )
    written.append("cap02/02_csr_cuadrantes_kde_ppm.ipynb")

    # --------------------------------------------------------------------------
    # 2.3 Métodos de distancia y segundo orden
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/03_distancias_ripley_gf.ipynb",
        [
            md_cell(
                r"""
                # 2.3 Métodos de distancia, vecino más cercano y funciones de segundo orden

                ## Más allá de la densidad: interacción entre pares de tormentas

                Los cuadrantes y el KDE resumen dónde hay más puntos, pero dependen del tamaño de celda o del ancho de banda $h$. Los **métodos basados en distancia** eliminan la partición arbitraria midiendo directamente la separación métrica entre ubicaciones en distintas escalas $r$. En el análisis clásico de segundo orden destacan cuatro herramientas complementarias [@Ripley1976; @Baddeley2014; @Myllymaki2017]:

                1. **Índice de vecino más cercano de Clark–Evans ($R$):** Compara el promedio observado al primer vecino $\bar{d}_{1,\text{obs}}$ frente al esperado bajo CSR con corrección de borde de Donnelly ($|W|$ área y $|\partial W|$ perímetro):

                ```{math}
                :label: eq-donnelly
                E_{\text{Donnelly}}[d_1] = \frac{1}{2}\sqrt{\frac{|W|}{n}} + \left(0.0514 + \frac{0.0412}{\sqrt{n}}\right)\frac{|\partial W|}{n}, \qquad R = \frac{\bar{d}_{1,\text{obs}}}{E_{\text{Donnelly}}[d_1]}, \qquad z = \frac{\bar{d}_{1,\text{obs}} - E_{\text{Donnelly}}[d_1]}{\sqrt{0.0683\,|W|}/n}
                ```

                donde $|W|$ es el área del dominio ($\text{km}^2$), $|\partial W|$ es su perímetro ($\text{km}$), $n$ es el número de centroides, $\bar{d}_{1,\text{obs}} = \frac{1}{n}\sum_{i=1}^{n} d_{i,1}$ ($\text{km}$) es la distancia euclidiana promedio al primer vecino observada, el segundo sumando de $E_{\text{Donnelly}}[d_1]$ compensa el sesgo de borde porque los puntos fronterizos solo tienen vecinos hacia el interior de $W$, y $R < 1$ indica agrupamiento ($R = 1$ bajo CSR; $R > 1$ tendencia a dispersión regular).

                2. **Distancia media multi-orden ($ANN_k$, $k=1\text{–}20$):** Evalúa si el agrupamiento sobrevive más allá del primer vecino o si responde solo a pares duplicados.
                3. **Funciones acumuladas $G(r)$ y de espacio vacío $F(r)$:** $G(r)$ mide la fracción de eventos cuyo vecino más cercano está a distancia $\le r$ (sube rápido si hay núcleos apretados); $F(r)$ mide la distancia desde puntos de prueba aleatorios hacia el evento más próximo (sube lento cuando existen grandes huecos estables vacíos).
                4. **Función $K(r)$ de Ripley, transformación $L(r)-r$ y correlación de pares `pcf` $g(r)$:** Cuentan todos los pares de eventos separados por una distancia euclidiana $d_{ij} = \|s_i - s_j\|_2 \le r$ corregidos por el peso isotrópico de borde $e_{ij} \in (0, 1]$ (Ecuación {eq}`eq-segundo-orden`). Mientras $K(r)$ y $L(r)$ acumulan pares desde $0$ hasta $r$ ($K_{\text{CSR}}(r) = \pi r^2$, luego $L_{\text{CSR}}(r) = 0$), la **función de correlación de pares** $g(r) = K'(r)/(2\pi r)$ aísla anillos específicos de radio $r$ sin arrastrar memoria acumulada de escalas cortas ($g_{\text{CSR}}(r) = 1$, $g(r) > 1$ indica atracción a esa escala exacta):

                ```{math}
                :label: eq-segundo-orden
                K(r) = \frac{|W|}{n(n-1)}\sum_{i=1}^{n}\sum_{j \neq i}\frac{\mathbf{1}(d_{ij} \le r)}{e_{ij}}, \qquad L(r) = \sqrt{\frac{K(r)}{\pi}} - r, \qquad g(r) = \frac{1}{2\pi r}\frac{dK(r)}{dr}
                ```

                **Ejemplo numérico (`P1`):** Con $n = 11{,}531$, $|W| = 296{,}021.12\text{ km}^2$ y $|\partial W| = 2{,}189.80\text{ km}$, la corrección de Donnelly da $E_{\text{Donnelly}}[d_1] = 2.533 + 0.010 = 2.543\text{ km}$, con error estándar teórico $\text{EE} = \sqrt{0.0683 \times 296{,}021.12}/11{,}531 = 0.01233\text{ km}$. Como la distancia observada promedio es apenas $\bar{d}_{1,\text{obs}} = 1.628\text{ km}$, resulta $R = 1.628 / 2.543 = 0.640 < 1$ ($z = -72.42$, rechazo claro de CSR).
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_point_second_order(),
                    caption="Tabla 2.9. Síntesis de segundo orden (Clark–Evans), escala crítica DBSCAN y agrupamiento marcado en Soporte I.",
                    fmt={"d1 obs. (km)": "{:.3f}", "R (Clark–Evans)": "{:.3f}", "z (Clark–Evans)": "{:.2f}", "p_MC": "{:.3f}", "ε codo (km)": "{:.2f}"},
                ))
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_nn_sensitivity(),
                    caption="Tabla 2.10. Sensibilidad de vecindad más cercana: Donnelly vs. Naive, 199 simulaciones MC, 1,000 réplicas Bootstrap y control intra/inter trayectorias.",
                    fmt={"d1 obs. (km)": "{:.3f}", "R Donnelly": "{:.3f}", "R Naive": "{:.3f}", "Media MC CSR (km)": "{:.3f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_point_second_order()
                """
            ),
            md_cell(
                r"""
                La Tabla 2.10 resuelve una posible duda crítica en las series lagrangianas (`P3` y `P6.2`): cuando todos los pasos horarios de una misma trayectoria se incluyen juntos, un punto casi coincide con su propio registro de la hora siguiente ($R = 0.201$ en `P3`, $R = 0.478$ en `P6.2`). Al separar pares *intratrayectoria* frente a *intertrayectoria*, la mediana intratrayectoria es de $50.13\text{ km}$ (`P3`) y $21.94\text{ km}$ (`P6.2`), mientras la media entre sistemas distintos sigue siendo minúscula ($1.33\text{ km}$ y $1.254\text{ km}$), confirmando que la concentración en corredores geográficos es genuina y no un mero artefacto temporal. Asimismo, en las vistas de un solo punto por trayectoria (`P1`, `P2`, `P4`, `P5`) el rechazo de CSR es igualmente consistente ($R \in [0.632, 0.670]$, $p_{\text{MC}} = 0.005$).

                Las Figuras 2.7 y 2.8 junto con la Tabla 2.11 muestran cómo esta señal persiste desde el orden $k=1$ hasta $k=20$ ($ANN_k$), en las curvas $G(r)$ y $F(r)$, en el exceso positivo $L(r)-r$, en la función de correlación de pares `pcf` $g(r) > 1$ y al sustituir el dominio de estudio $W$ por su caja rectangular envolvente (`bbox`).
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_ann_milestones("P1"),
                    caption="Tabla 2.11. Distancia media al k-ésimo vecino (ANN_k) observada vs. teórica CSR en iniciación P1.",
                    fmt={"ANN obs. (km)": "{:.3f}", "Teórico CSR (km)": "{:.3f}", "Razón obs./CSR": "{:.3f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_ripley_ann_gf()
                """
            ),
            code_cell(
                r"""
                bv.fig_ripley_kl_pcf_domain()
                """
            ),
            md_cell(
                r"""
                La Figura 2.8c–d ilustra la importancia metodológica de delimitar exactamente la ventana $W$ [@Baddeley2014]: al calcular $G(r)$ y $F(r)$ dentro de una caja rectangular arbitraria (`bbox`) que incluye mar abierto vacío o territorio externo sin muestreo, la distancia teórica esperada se distorsiona, mientras que en el dominio real $W$ las curvas observadas y sus $99$ envolventes de simulación Monte Carlo permanecen bien calibradas. Además, `pcf` $g(r)$ (Figura 2.8b) confirma que la atracción de segundo orden en iniciación `P1` es más aguda en radios inferiores a $25\text{ km}$ ($g(r) \gg 1$), convergiendo gradualmente hacia la unidad a escala macro-regional.
                """
            ),
        ],
    )
    written.append("cap02/03_distancias_ripley_gf.ipynb")

    # --------------------------------------------------------------------------
    # 2.4 Agrupamiento por densidad DBSCAN y HDBSCAN
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/04_densidad_dbscan_y_hdbscan.ipynb",
        [
            md_cell(
                r"""
                # 2.4 Agrupamiento espacial por densidad: DBSCAN y HDBSCAN

                ## Lógica algorítmica y fenómeno de percolación espacial

                A diferencia de los métodos que exigen especificar de antemano el número de clústeres, **DBSCAN** (*Density-Based Spatial Clustering of Applications with Noise*) descubre conglomerados de forma arbitraria conectando vecindarios densos [@Schubert2017; @aristizabal_nb_10]. Un punto $s_i$ es clasificado como **núcleo** (*core*) si dentro de un radio métrico $\varepsilon$ posee al menos $\text{minPts}$ vecinos:

                ```{math}
                :label: eq-dbscan
                N_{\varepsilon}(s_i) = \left\{s_j \in S : \|s_i - s_j\|_2 \le \varepsilon\right\}, \qquad |N_{\varepsilon}(s_i)| \ge \text{minPts}
                ```

                donde $S = \{s_1, \dots, s_n\} \subset W$ es el conjunto total de centroides, $\|s_i - s_j\|_2$ ($\text{km}$) es la distancia euclidiana entre $s_i$ y $s_j$, $\varepsilon > 0$ ($\text{km}$) define el radio de búsqueda, $N_{\varepsilon}(s_i)$ es el vecindario cerrado de centro $s_i$ y $\text{minPts} \in \mathbb{N}$ es el umbral mínimo de vecinos (incluyendo a $s_i$) necesario para declararlo **punto núcleo** (*core*). Los puntos alcanzables por cadenas de núcleos pertenecen al mismo clúster; los no-núcleos dentro del radio $\varepsilon$ de algún núcleo son puntos de **borde**, y los demás quedan clasificados como **ruido** (etiqueta $-1$). La escala crítica $\varepsilon$ suele sugerirse mediante el "codo" de mayor curvatura en la gráfica ordenada de distancia al $k$-ésimo vecino ($k\text{-dist}$ con $k = \text{minPts}$).

                Complementariamente, **HDBSCAN** generaliza este principio construyendo una jerarquía de densidad variable mediante distancias de alcanzabilidad mutua y extrayendo automáticamente los clústeres más persistentes en exceso de masa, lo cual evita fundir toda la región por **percolación espacial** bajo un único $\varepsilon$ global.

                **Lectura numérica del escenario base (`P1`):** Con $k=10$, el codo automático de la curva $k$-dist en `P1` se sitúa en $\varepsilon_{\text{codo}} = 12.42\text{ km}$. Al evaluar el parámetro base del capítulo ($\varepsilon = 20\text{ km}$, $\text{minPts} = 15$), el $99.7\%$ de los puntos forma una sola componente gigante conectada ($2$ clústeres, apenas $0.1\%$ de ruido): este comportamiento revela que los centroides de MCS en Colombia forman una malla prácticamente continua sin brechas geográficas amplias a escala de $20\text{ km}$.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_dbscan_sensitivity_24("P1"),
                    caption="Tabla 2.12. Rejilla completa de sensibilidad paramétrica DBSCAN en P1 (24 combinaciones de ε × minPts, Silhouette y ARI frente al escenario base).",
                    fmt={"Ruido (%)": "{:.1f}", "Mayor comp. (%)": "{:.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_dbscan_multiregime_and_kdist()
                """
            ),
            md_cell(
                r"""
                La Tabla 2.12 y la Figura 2.9 documentan con detalle la transición física de regímenes en DBSCAN sobre el mapa real colombiano `W`:

                - **Régimen fragmentado ($\varepsilon = 5\text{ km}$):** Al exigir vecindarios de apenas $5\text{ km}$, la nube se atomiza en decenas o cientos de microfocos locales ($627$ clústeres y $54.4\%$ de ruido con $\text{minPts}=5$; $50$ clústeres y $88.7\%$ de ruido con $\text{minPts}=15$), logrando siluetas locales moderadas ($0.43$–$0.46$) pero perdiendo continuidad regional.
                - **Régimen intermedio cercano al codo ($\varepsilon = 10\text{–}15\text{ km}$):** Alrededor del codo $k$-dist ($11.43\text{–}12.42\text{ km}$), el ruido cae por debajo del $11\%$ y emergen entre $3$ y $133$ clústeres regionales que delinean el Chocó, Urabá, Bajo Magdalena y Catatumbo (Figura 2.9c).
                - **Régimen de percolación ($\varepsilon \ge 20\text{ km}$):** En el escenario base ($\varepsilon = 20\text{ km}, \text{minPts} = 15$), el componente gigante captura el $99.7\%$ de los puntos ($0.1\%$ de ruido, $\text{ARI} = 1.000$), comprobando que un radio de $20\text{ km}$ supera el umbral de percolación del dominio convectivo.

                ## Comparación con HDBSCAN (densidad jerárquica variable)

                Al introducir HDBSCAN (`min_samples = 15`, variando tamaño mínimo de clúster `mcs ∈ {50, 100, 200}`; Tabla 2.13 y Figura 2.10), emerge un contraste instructivo entre fases: en iniciación (`P1`, `mcs = 100`), HDBSCAN aísla $3$ dominios macro-regionales con apenas $2.8\%$ de ruido; en cambio, en sistemas longevos (`P6.2`) la densidad multi-escala se fragmenta claramente en **$8$ clústeres con $54.4\%$ de ruido (`mcs = 50`)** y **$7$ clústeres con $55.6\%$ de ruido (`mcs = 100`)**, separando los focos estacionarios más densos de las trayectorias advectivas dispersas. Asimismo, en `P2` y `P6.1` el salto a `mcs = 200` eleva el ruido al $50.0\%\text{–}52.1\%$, evidenciando subestructuras de escala intermedia.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_hdbscan_summary(),
                    caption="Tabla 2.13. Agrupamiento HDBSCAN (min_samples = 15) en P1–P6.2 bajo tres umbrales de tamaño mínimo de clúster.",
                    fmt={"Ruido 50 (%)": "{:.1f}", "Ruido 100 (%)": "{:.1f}", "Ruido 200 (%)": "{:.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_hdbscan_comparison()
                """
            ),
        ],
    )
    written.append("cap02/04_densidad_dbscan_y_hdbscan.ipynb")

    # --------------------------------------------------------------------------
    # 2.5 Patrones marcados, Ward, K-Means y Regionalización KNN
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/05_marcados_y_regionalizacion.ipynb",
        [
            md_cell(
                r"""
                # 2.5 Patrones marcados, clasificación multivariada y regionalización KNN

                ## Agrupar tormentas por lo que miden vs. por dónde están

                Hasta aquí agrupamos los MCS solo por sus coordenadas $(x_i, y_i)$. Sin embargo, cada centroide lleva un vector estandarizado de **marcas físicas** $\mathbf{m}_i = (z_{\text{area\_tb}}, z_{\text{max\_pp}}, z_{\text{mean\_pp}}, z_{\text{duración}}, \dots)$ [@Charrad2014]. Al aplicar clasificación multivariada sobre $\mathbf{m}_i$ (mediante agrupamiento jerárquico de **Ward** que minimiza la suma de cuadrados intragrupo y particional **$K$-Medias** proyectado sobre Componentes Principales, PCA), emergen tipos físicos de tormenta (por ejemplo, sistemas pequeños pero intensos frente a grandes yunques estratiformes persistentes), pero dispersos por todo el país.

                La **regionalización espacialmente restringida (`KNN`)** resuelve esta tensión imponiendo un grafo de $k$ vecinos geográficos más cercanos durante la fusión jerárquica: solo pueden unirse sistemas espacialmente contiguos. La calidad interna de los grupos en atributos y en espacio se evalúa simultáneamente mediante la inercia intragrupo ($\text{WCSS}$), el **coeficiente de silueta** $s_i \in [-1, 1]$ y la dispersión geográfica intragrupo $R_s$:

                ```{math}
                :label: eq-kmeans-sil
                \text{WCSS} = \sum_{c=1}^{K} \sum_{i \in C_c} \|\mathbf{z}_i - \boldsymbol{\mu}_c\|_2^2, \qquad s_i = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}}
                ```

                donde $\mathbf{z}_i$ es el vector de atributos físicos estandarizados del evento $i$ (media cero y desviación estándar $1$), $K$ es el número de grupos, $C_c$ y $\boldsymbol{\mu}_c$ son el $c$-ésimo clúster y su centroide en el espacio de atributos, $a(i) = \frac{1}{|C(i)|-1}\sum_{j\in C(i), j\neq i}\|\mathbf{z}_i - \mathbf{z}_j\|_2$ mide la distancia media de $i$ al resto de su propio grupo (**cohesión**), y $b(i) = \min_{C_c \neq C(i)} \frac{1}{|C_c|}\sum_{j\in C_c}\|\mathbf{z}_i - \mathbf{z}_j\|_2$ mide la distancia media al grupo vecino más próximo (**separación**). Valores $s_i \to +1$ revelan grupos compactos y bien aislados, $s_i \approx 0$ indica eventos en frontera entre dos tipos convectivos, y un promedio bajo ($0.15\text{–}0.25$) señala un **continuo físico gradual** más que compartimentos separados.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                coph, ward_df = bv.table_cophenetic_and_ward_profiles("P1")
                display(bv.style_table(coph, caption="Tabla 2.14. Correlación cofenética de cuatro métodos jerárquicos de ligamiento sobre marcas estandarizadas (P1).", fmt={"Correlación cofenética r": "{:.4f}"}))
                display(bv.style_table(ward_df, caption="Tabla 2.15. Perfiles físicos promedio de la partición jerárquica de Ward (K = 4) en P1.", fmt={"max_pp media (mm/h)": "{:.2f}", "Mediana CCS (km²)": "{:,.1f}", "Duración media (h)": "{:.2f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_ward_dendrogram_and_map("P1")
                """
            ),
            md_cell(
                r"""
                La Tabla 2.14 explica por qué se seleccionan con cautela las soluciones jerárquicas: el ligamiento promedio UPGMA conserva mejor la topología métrica original ($r_{\text{cof}} = 0.6959$), mientras Ward sacrifica fidelidad de árbol ($0.3844$) a cambio de generar clústeres equilibrados en tamaño (Figura 2.11 y Tabla 2.15, aislando un núcleo de alta severidad con `max_pp = 25.53 mm/h` y otro de gran duración y tamaño nuboso).

                Al pasar a $K$-Medias y analizar la curva de distorsión frente a la proyección PCA de los atributos (Figura 2.12 y Tabla 2.16), las dos primeras componentes principales explican un porcentaje dominante de la varianza física multivariada y los diagramas de "cuchillo" de silueta confirman una separación moderada ($s \approx 0.19\text{–}0.23$), sin quiebres bruscos entre $K=2$ y $K=5$.
                """
            ),
            code_cell(
                r"""
                km_df, knn_sens, reg_comp = bv.table_kmeans_and_regionalization("P1")
                display(bv.style_table(km_df, caption="Tabla 2.16. Perfiles de los cinco clústeres K-Medias sobre marcas físicas en P1 (K = 5).", fmt={"max_pp media (mm/h)": "{:.2f}", "Mediana CCS (km²)": "{:,.1f}", "Duración media (h)": "{:.2f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_kmeans_dual_pca_silhouette("P1")
                """
            ),
            md_cell(
                r"""
                Finalmente, las Tablas 2.17–2.18 y la Figura 2.13 cuantifican el **dilema clásico de la regionalización geográfica**: mientras el agrupamiento libre ($K=6$) separa con limpieza los atributos ($s_{\text{atributos}} = 0.1795$ en el bloque de regionalización) pero dispersa cada grupo por todo el país ($R_s = 224\text{ km}$), imponer contigüidad espacial mediante `KNN(15)` compacta fuertemente las seis regiones sobre sectores geográficos coherentes ($R_s = 141.4\text{ km}$, reducción del $37\%$), a costa de reducir la pureza de marcas ($s_{\text{atributos}} = -0.0122$). Dicho resultado demuestra que las distintas morfologías convectivas coexisten espacialmente dentro de cada cuenca colombiana.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(knn_sens, caption="Tabla 2.17. Compromiso entre coherencia de marcas y compacidad geográfica al restringir K = 6 con vecinos KNN (P1).", fmt={"Sil. atributos": "{:.4f}", "Sil. espacial": "{:.4f}", "R_s medio (km)": "{:.1f}"}))
                display(bv.style_table(reg_comp, caption="Tabla 2.18. Comparación detallada de las seis regiones libres frente a las seis regiones contiguas KNN(15) (P1).", fmt={"R_s interno (km)": "{:.1f}", "max_pp (mm/h)": "{:.2f}", "Mediana CCS (km²)": "{:,.1f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_regionalization_knn_dual("P1")
                """
            ),
        ],
    )
    written.append("cap02/05_marcados_y_regionalizacion.ipynb")

    # --------------------------------------------------------------------------
    # 2.6 Marcas físicas y dinámica temporal
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/06_marcas_y_dinamica_temporal.ipynb",
        [
            md_cell(
                r"""
                # 2.6 Marcas físicas y dinámica temporal (ciclo diurno, estacional e interanual)

                ## Correlaciones físicas entre tamaño nuboso e intensidad de lluvia

                Antes de pasar a las regresiones espaciales conviene revisar las distribuciones de las seis marcas físicas asociadas a los centroides y verificar si los sistemas de mayor área nubosa son también los más intensos. Para evitar asumir linealidad gaussiana frente a la fuerte asimetría de áreas y caudales, la asociación monótona entre dos marcas físicas $(X, Y)$ se evalúa mediante la correlación por rangos de **Spearman** $\rho_S$, complementada en el eje temporal por las tasas normalizadas de ocurrencia $\Lambda_c$:

                ```{math}
                :label: eq-spearman-rate
                \rho_S = 1 - \frac{6\sum_{i=1}^{n} d_i^2}{n(n^2 - 1)}, \qquad \Lambda_c = \frac{N_c}{|W|\cdot H_{\text{válidas}, c}}
                ```

                donde $d_i = \operatorname{rango}(X_i) - \operatorname{rango}(Y_i)$ es la diferencia entre los rangos de ambas variables en el evento $i$ (ajustada cuando hay empates), $N_c$ es el conteo de sistemas observados en el estrato temporal $c$ (hora local, estación o año), $|W| = 296{,}021.12\text{ km}^2$ es el área de estudio, y $H_{\text{válidas}, c}$ es el número efectivo de horas con cobertura satelital válida (descontando $117$ brechas horarias del periodo 2001–2020), de modo que $\Lambda_c$ expresa la densidad de frecuencia en $\text{eventos}\cdot\text{km}^{-2}\cdot\text{h}^{-1}$ libre de sesgos por vacíos de muestreo.

                **Ejemplo numérico (`P1`):** En el trimestre `DEF` se registran $N_{\text{DEF}} = 1{,}177$ iniciaciones a lo largo de $H_{\text{válidas, DEF}} = 20{,}000\text{ h}$ efectivas dentro de $|W| = 296{,}021.12\text{ km}^2$; al sustituir en la ecuación se obtiene $\Lambda_{\text{DEF}} = 1{,}177 / (296{,}021.12 \times 20{,}000) = 1.988 \times 10^{-7}\text{ eventos}\cdot\text{km}^{-2}\cdot\text{h}^{-1}$ (Tabla 2.20), frente a $6.065 \times 10^{-7}$ en `JJA`.

                ## Evolución interna lagrangiana en cohorte longeva

                Adicionalmente, para la cohorte de larga duración `P6.2` ($D \ge 15\text{ h}$, $1{,}212$ sistemas) se reconstruye el perfil horario interno ($h = 1, \dots, 20$) para comprobar en qué hora de vida alcanza su máximo la lluvia puntual frente al yunque nuboso.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_marks_summary("P1"),
                    caption="Tabla 2.19. Estadísticos descriptivos de las seis marcas físicas del catálogo ATRACKCS en iniciación (P1, n = 11,531).",
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_marks_correlation_heatmap()
                """
            ),
            md_cell(
                r"""
                La matriz de Spearman (Figura 2.14) aporta una evidencia microfísica fundamental que anticipa los hallazgos areales del Capítulo 3: tanto en iniciación (`P1`) como en madurez (`P6.1`), la correlación entre el tamaño del escudo nuboso (`area_tb`) y la precipitación media (`mean_pp`) es prácticamente nula o levemente negativa ($\rho \approx 0.00$ en `P1` y $-0.16$ en `P6.1`), y moderada con el pico local `max_pp` ($\rho \approx 0.31$ en `P1`), mientras la fracción de lluvia intensa (`hvy_prec_frac`) se acopla estrechamente con `max_pp` y `mean_pp` ($\rho > 0.70$). Es decir, **un escudo nuboso enorme no implica automáticamente mayor intensidad media local**.

                La Tabla 2.20 y la Figura 2.15 integran finalmente la estructura temporal completa: ciclo diurno de 24 horas locales (`UTC−5`), contraste estacional normalizado (`DEF–SON`), trayectoria interanual (`2001–2020`) y el desacoplamiento horario interno en sistemas longevos `P6.2`.
                """
            ),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_temporal_seasonal_summary("P1"),
                    caption="Tabla 2.20. Régimen estacional normalizado por horas válidas de muestreo en P1 (DEF, MAM, JJA, SON).",
                    fmt={"Tasa P1 (×10⁻⁷ km⁻² h⁻¹)": "{:.3f}", "max_pp medio (mm/h)": "{:.2f}", "Mediana area_tb (km²)": "{:,.1f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_temporal_diurnal_seasonal_annual()
                """
            ),
            md_cell(
                r"""
                En el ciclo diurno (Figura 2.15a) sobresale el pulso térmico vespertino-nocturno sobre tierra firme seguido por el mantenimiento nocturno-madrugada marítimo y del Chocó, mientras en la evolución horaria interna de `P6.2` (Figura 2.15d) la tasa máxima de lluvia `max_pp` tiende a estabilizarse o decaer tras las primeras $8\text{–}10\text{ h}$ de madurez convectiva, en tanto la mediana del yunque `area_tb` continúa su fase expansiva durante varias horas adicionales [@Houze2004; @Segura2026]. Esta base temporal y multivariada prepara el terreno para la modelación paramétrica GLM puntual en las Secciones 2.7 y 2.8.
                """
            ),
        ],
    )
    written.append("cap02/06_marcas_y_dinamica_temporal.ipynb")

    return written
