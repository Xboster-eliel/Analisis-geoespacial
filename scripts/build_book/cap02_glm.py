"""Constructores del Capítulo 2 (Tema 1.2: Modelos GLM 2.7–2.8 en Soporte I)."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_notebook


def build_cap02_glm() -> list[str]:
    """Genera los cuadernos 2.7 y 2.8 de GLM puntuales."""
    written: list[str] = []

    # --------------------------------------------------------------------------
    # 2.7 GLM Soporte I: Gaussiano OLS y Logístico Binario
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/07_glm_gaussiano_y_logistico_puntual.ipynb",
        [
            md_cell(
                r"""
                # 2.7 GLM en Soporte I: Regresión Gaussiana OLS y Logística Binaria

                ## Por qué usar Modelos Lineales Generalizados (GLM)

                Al proyectar los centroides puntuales sobre la grilla regular de $N_{\text{cel}} = 775$ celdas de $20 \times 20\text{ km}$, surge el bloque **Tema 1.2** del curso: explicar cuántos centroides $C_i^{\text{pt}}$ ocurren en cada celda o cuál es la probabilidad de superar un régimen extremo a partir de covariables fisiográficas estandarizadas (`x_km`, `y_km`, distancia a la costa, indicador marítimo, área útil de celda y atributos físicos locales) [@Zeileis2008; @aristizabal_repo].

                La **Regresión Lineal Gaussiana (OLS)** transforma el conteo mediante $Y_i = \ln(C_i^{\text{pt}} + 1)$ con enlace identidad ($\mathbb{E}[Y_i] = \eta_i$). Aunque ofrece una primera aproximación continua, sufre de dos límites cuando se interpreta físicamente: no modela directamente probabilidades binarias ni garantiza no-negatividad en escala original sin transformaciones. Para predecir riesgo extremo (por ejemplo, celdas en el decil superior $\ge P_{90}$ o eventos intensos $\ge 10\text{ mm\,h}^{-1}$), la **Regresión Logística** reemplaza el enlace identidad por el logaritmo de momios (*logit*):

                ```{math}
                :label: eq-glm-gauss-logit
                Y_i = \ln(C_i^{\text{pt}} + 1) = \beta_0 + \sum_{m=1}^{p}\beta_m x_{im} + \varepsilon_i, \qquad \ln\!\left(\frac{\pi_i}{1 - \pi_i}\right) = \beta_0 + \sum_{m=1}^{p}\beta_m x_{im}
                ```

                donde los términos y métricas derivadas se interpretan así:

                - $C_i^{\text{pt}} \in \{0, 1, 2, \dots\}$: número de centroides puntuales registrados dentro de la celda $i$ ($i = 1, \dots, 775$). Sumar $1$ antes del logaritmo evita $\ln(0)$ en celdas vacías.
                - $x_{im}$: $m$-ésima covariable fisiográfica estandarizada ($m = 1, \dots, p$; media cero y desviación estándar igual a $1$ en toda la malla).
                - $\beta_0$ y $\beta_m$: intercepto y pendientes parciales estimadas; $\varepsilon_i \sim \mathcal{N}(0, \sigma^2)$ es el error gaussiano independiente supuesto en OLS.
                - $\pi_i = P(Z_i = 1 \mid \mathbf{x}_i) = \left[1 + \exp(-\eta_i)\right]^{-1}$: probabilidad logística predicha de que la celda $i$ pertenezca al régimen binario objetivo ($Z_i = 1$, por ejemplo excedencia $\ge P_{90}$).
                - **Odds Ratio ($\text{OR}_m = \exp(\beta_m)$):** factor por el cual se multiplican los momios $\pi_i/(1-\pi_i)$ al aumentar una desviación estándar la covariable $x_{im}$. Si $\text{OR}_m > 1$, la variable eleva la probabilidad de episodio extremo; si $\text{OR}_m < 1$, la reduce.
                - **Evaluación probabilística:** el ajuste de calibración se mide con el puntaje de Brier $\frac{1}{N}\sum_{i=1}^{N}(\hat{\pi}_i - Z_i)^2$, el umbral de clasificación óptimo $\tau^*$ maximiza el índice de Youden ($J = \text{Sensibilidad} + \text{Especificidad} - 1$), y la capacidad predictiva fuera de muestra se verifica con validación cruzada estratificada de 5 pliegues (*5-Fold CV*).

                **Ejemplo numérico (`P1`):** En iniciación puntual, el modelo OLS completo alcanza $R^2 = 0.6084$ ($\text{AIC} = 1{,}464.5$), mientras que en el objetivo logístico de presencia extrema ($\ge P_{90}$, prevalencia $0.5935$), el modelo logra $\text{AUC-ROC} = 0.7323$ y $\text{AUC CV 5-Fold} = 0.7191$ bajo umbral óptimo $\tau^* = 0.494$. Si una celda presenta $\eta_i = 0.405$, su probabilidad predicha es $\hat{\pi}_i = 1/(1 + e^{-0.405}) = 0.600$ ($60.0\%$), con momios $0.600/0.400 = 1.50$.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                s_ols, c_ols = bv.table_glm_gauss_details("point", "P1")
                display(bv.style_table(s_ols, caption="Tabla 2.21. Evolución de cuatro especificaciones OLS sobre ln(conteo+1) en Soporte I (P1).", fmt={"R²": "{:.4f}", "R² aj.": "{:.4f}", "AIC": "{:,.1f}", "RMSE": "{:.4f}"}))
                display(bv.style_table(c_ols, caption="Tabla 2.22. Coeficientes estandarizados y factor de inflación de varianza (VIF) en OLS completo (Soporte I, P1).", fmt={"β": "{:.4f}", "EE": "{:.4f}", "t": "{:.2f}", "p-valor": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_gauss_spatial_and_diag("point", "P1")
                """
            ),
            md_cell(
                r"""
                Las Figuras 2.16b–d muestran con claridad tanto la utilidad como el límite del supuesto de errores independientes en OLS sobre Soporte I: aunque las colas del Q-Q (Shapiro $W = 0.9906$) son relativamente suaves y no existen problemas graves de colinealidad ($\text{VIF} < 4$ en todos los predictores lineales), los residuales $Y - \hat{Y}$ exhiben zonas geográficas enteras subestimadas (Pacífico–Chocó y norte del Bajo Magdalena en rojo) o sobreestimadas (Andes Orientales en azul), anticipando la necesidad de modelar explicitamente estructura espacial y familias de conteo.

                Pasando a clasificación binaria (Tablas 2.23–2.25 y Figura 2.17), la discriminación logística puntualmente es alta al detectar actividad por encima de la mediana ($\text{AUC} = 0.8147$ en `P1`), moderada al aislar extremos $P_{90}$ en iniciación ($\text{AUC} = 0.7323$, donde múltiples focos esporádicos nacen fuera del corredor principal) y sólida en validación cruzada de 5 pliegues sin sobreajuste aparente.
                """
            ),
            code_cell(
                r"""
                t_lg, c_lg, cv_lg = bv.table_glm_logit_details("point", "P1", "presencia_extrema")
                display(bv.style_table(t_lg, caption="Tabla 2.23. Desempeño de los tres objetivos logísticos binarios en Soporte I (P1).", fmt={"Prevalencia": "{:.4f}", "AUC-ROC": "{:.4f}", "R² Nagelkerke": "{:.4f}", "Brier": "{:.4f}", "Umbral Youden τ*": "{:.3f}"}))
                display(bv.style_table(c_lg, caption="Tabla 2.24. Coeficientes logísticos y Odds Ratios (OR) para presencia extrema P90 en Soporte I (P1).", fmt={"β": "{:.4f}", "z": "{:.2f}", "p-valor": "{:.4f}", "Odds Ratio (OR)": "{:.4f}"}))
                display(bv.style_table(cv_lg, caption="Tabla 2.25. Validación cruzada estratificada 5-Fold para presencia extrema P90 (Soporte I, P1).", fmt={"AUC-ROC": "{:.4f}", "Exactitud": "{:.4f}", "Precisión": "{:.4f}", "Sensibilidad": "{:.4f}", "F1": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_logit_spatial_and_eval("point", "P1")
                """
            ),
        ],
    )
    written.append("cap02/07_glm_gaussiano_y_logistico_puntual.ipynb")

    # --------------------------------------------------------------------------
    # 2.8 GLM Soporte I: Poisson, Binomial Negativa y Modelos Cero-Inflados
    # --------------------------------------------------------------------------
    write_notebook(
        "cap02/08_glm_poisson_nb_zi_puntual.ipynb",
        [
            md_cell(
                r"""
                # 2.8 GLM en Soporte I: Poisson, Binomial Negativa y Cero-Inflados

                ## De la equidispersión ideal a la sobredispersión empírica y el exceso de ceros

                Modelar conteos enteros de tormentas mediante regresión lineal tradicional viola el dominio discreto no negativo. La **Regresión de Poisson** resuelve el soporte usando enlace logarítmico con *offset* de área efectiva $\ln(A_i)$, de manera que $\mu_i = A_i \exp(\beta_0 + \sum_{m=1}^{p}\beta_m x_{im})$ garantiza $\mu_i > 0$ e interpreta $\text{IRR}_m = \exp(\beta_m)$ como la **Razón de Tasas de Incidencia**. Sin embargo, Poisson impone **equidispersión estricta** ($\operatorname{Var}(C_i) = \mu_i$). Cuando los eventos se agrupan en corredores climáticos y persisten variables no observadas, la varianza observada crece cuadráticamente más rápido que la media ($\hat{\phi} = \frac{1}{N-p}\sum_i (C_i - \hat{\mu}_i)^2 / \hat{\mu}_i \gg 1$) y Poisson subestima artificialmente los errores estándar, produciendo falsos positivos estadísticos.

                La **Regresión Binomial Negativa tipo 2 (NB2)** introduce un parámetro de heterogeneidad latente $\alpha > 0$ (donde la sobredispersión sigue $\operatorname{Var}_{\text{NB2}}(C_i) = \mu_i + \alpha\mu_i^2$, con $\alpha = 1/\theta$) que absorbe la varianza extra y corrige los errores estándar. Finalmente, cuando un régimen extremo presenta un exceso pronunciado de celdas vacías ($C_i = 0$) que ni siquiera NB2 logra explicar, los **modelos cero-inflados (ZIP y ZINB)** combinan mediante mezcla de dos procesos una probabilidad logística estructural de ausencia ($\psi_i$) y un conteo condicional NB2 ($\mu_i, \alpha$) [@Lambert1992; @Vuong1989; @Feng2021]:

                ```{math}
                :label: eq-nb2-zinb
                \operatorname{Var}_{\text{NB2}}(C_i) = \mu_i + \alpha\mu_i^2, \qquad P(C_i = y \mid \text{ZINB}) = \psi_i\,\mathbf{1}_{y=0} + (1 - \psi_i)\, f_{\text{NB2}}(y \mid \mu_i, \alpha)
                ```

                donde cada símbolo queda definido así:

                - $C_i \in \{0, 1, 2, \dots\}$: conteo de eventos en la celda $i$; $y$ es un valor específico del conteo ($\mathbf{1}_{y=0}$ vale $1$ cuando $y = 0$ y $0$ si $y \ge 1$).
                - $\mu_i = \mathbb{E}[C_i \mid \text{conteo}] = \exp(\beta_0 + \sum_m \beta_m x_{im} + \ln A_i)$: tasa media condicional del componente de conteo NB2 ($\text{eventos}$ esperados en celda $i$ dada su área útil $A_i$).
                - $\alpha \ge 0$: parámetro cuadrático de sobredispersión ($\alpha \to 0$ recupera el modelo Poisson con $\operatorname{Var}(C_i) = \mu_i$).
                - $\psi_i = \left[1 + \exp\!\left(-(\gamma_0 + \sum_q \gamma_q z_{iq})\right)\right]^{-1} \in (0, 1)$: probabilidad logística de pertenecer al grupo estructuralmente inactivo ("cero estructural", gobernado por coeficientes $\gamma_q$).
                - $f_{\text{NB2}}(y \mid \mu_i, \alpha)$: función de probabilidad de la Binomial Negativa tipo 2 (que también puede generar ceros muestrales cuando $y=0$, llamados "ceros de muestreo").

                **Ejemplo numérico (`P1`, Soporte I):** En conteo total de iniciaciones, el parámetro de dispersión de Poisson es $\hat{\phi} = 6.44$ (prueba de Cameron–Trivedi $t = 14.82, p < 0.001$). Al estimar NB2 ($\hat{\alpha} = 0.4871$) para una celda con media predicha $\hat{\mu}_i = 15$ centroides, la varianza predicha pasa de $15$ (Poisson) a $15 + 0.4871 \times 15^2 = 124.6$ ($8.3\times$ mayor), el $\text{AIC}$ cae de $8{,}292.3$ a $5{,}533.8$ ($\Delta\text{AIC} = -2{,}758.5$), y los errores estándar de Poisson estaban subestimados en un factor promedio de $3.09\times$ ($2.86\times$ en el intercepto).
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_glm_point(),
                    caption="Tabla 2.26. Síntesis comparativa de las cinco familias GLM aplicadas a los conteos puntuales en Soporte I (N = 775 celdas).",
                    fmt={
                        "OLS R²": "{:.4f}",
                        "AUC med.": "{:.4f}",
                        "AUC P90": "{:.4f}",
                        "Ceros brutos (%)": "{:.1f}",
                        "VMR": "{:.2f}",
                        "Poisson φ̂": "{:.2f}",
                        "NB2 α": "{:.4f}",
                        "Vuong z (P90)": "{:.2f}",
                    },
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_point_diagnostics()
                """
            ),
            md_cell(
                r"""
                Las Tablas 2.27–2.31 y la Figura 2.19 detallan el comportamiento interno de los modelos de conteo y ceros inflados sobre iniciación (`P1`) en Soporte I:

                - **Enlace identidad vs. logarítmico en Poisson (Tabla 2.27 y Figura 2.19a):** El enlace identidad lineal dispara el $\text{AIC}$ a $9{,}900.1$ ($\hat{\phi} = 8.90$), mientras que introducir enlace logarítmico con *offset* areal $\ln(A_i)$ y términos cuadráticos reduce la devianza hasta $5{,}166.2$ ($\text{AIC} = 8{,}292.3$).
                - **Corrección NB2 sobre los errores estándar (Tablas 2.28–2.29 y Figura 2.19b):** La varianza muestral por decil crece de forma parabólica por encima de la recta $1:1$ de Poisson; NB2 corrige el sesgo de precisión multiplicando los errores estándar entre $2.7\times$ y $3.3\times$ y elevando la predicción de celdas vacías desde $0.1$ (Poisson) hasta $14.6$.
                - **Inflación de ceros moderada en Soporte I (Tablas 2.30–2.31 y Figura 2.19c–d):** En los conteos extremos $P_{90}$ de `P1` existen $315$ celdas vacías ($40.6\%$). Sin embargo, NB2 logra capturar una gran fracción de esos ceros mediante cola larga ($\text{AIC}_{\text{NB}} = 2{,}363.2$ vs. $\text{AIC}_{\text{ZINB}} = 2{,}371.6$; estadístico de Vuong $z = -2.88$). La ventaja significativa de ZINB en Soporte I aparece únicamente cuando se agregan múltiples pasos horarios por sistema (`P3`: $z = +2.66$; `P6.1`: $z = +2.16$) o en tormentas longevas persistentes (`P6.2`: $z = +6.52$). Veremos en el Capítulo 3 cómo el cambio al **Soporte II (envolventes CCS)** transforma radicalmente esta conclusión.
                """
            ),
            code_cell(
                r"""
                po_sp, nb_cmp, nb_c, zi_t, zi_c = bv.table_glm_poisson_nb_zi("point", "P1")
                display(bv.style_table(po_sp, caption="Tabla 2.27. Especificaciones de enlace y offset en regresión Poisson (Soporte I, P1).", fmt={"AIC": "{:,.1f}", "Devianza": "{:,.1f}", "Dispersión φ̂": "{:.2f}", "Mín. pred.": "{:.2f}"}))
                display(bv.style_table(nb_cmp, caption="Tabla 2.28. Contraste directo Poisson vs. Binomial Negativa NB2 (Soporte I, P1).", fmt={"AIC": "{:,.1f}", "BIC": "{:,.1f}", "RMSE": "{:.3f}"}))
                display(bv.style_table(nb_c, caption="Tabla 2.29. Inflación de errores estándar bajo Poisson frente a NB2 e IRR estimados (Soporte I, P1).", fmt={"β (NB2)": "{:.4f}", "EE (Poisson)": "{:.4f}", "EE (NB2)": "{:.4f}", "Razón EE (NB/Pois)": "{:.2f}", "IRR = exp(β)": "{:.4f}"}))
                display(bv.style_table(zi_t, caption="Tabla 2.30. Torneo de cuatro modelos discretos en excedencias extremas P90 (Soporte I, P1).", fmt={"AIC": "{:,.1f}", "Error ceros": "{:.1f}", "RMSE": "{:.3f}", "Vuong z": "{:.2f}"}))
                display(bv.style_table(zi_c, caption="Tabla 2.31. Coeficientes de inflación de ceros (γ) y conteo condicional (β) en ZINB (Soporte I, P1).", fmt={"Coeficiente": "{:.4f}", "z": "{:.2f}", "p-valor": "{:.4f}", "exp(coef)": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_glm_poisson_nb_zi_detail("point", "P1")
                """
            ),
        ],
    )
    written.append("cap02/08_glm_poisson_nb_zi_puntual.ipynb")

    return written
