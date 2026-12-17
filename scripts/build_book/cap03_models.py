"""Constructores del Capítulo 3 (Secciones 3.6–3.8) y cierre de síntesis y referencias."""
from __future__ import annotations

from .nb_helpers import code_cell, md_cell, setup_cell, write_markdown, write_notebook


def build_cap03_models_and_closing() -> list[str]:
    """Genera los cuadernos 3.6 a 3.8 y ``cierre_y_referencias.md``."""
    written: list[str] = []

    # --------------------------------------------------------------------------
    # 3.6 Regresión espacial base (OLS, LM/White), regímenes y multinivel
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/06_regresion_ols_regimenes_multinivel.ipynb",
        [
            md_cell(
                r"""
                # 3.6 Regresión espacial base, diagnósticos de Anselin, regímenes y multinivel

                ## Por qué falla OLS global y cómo decide el árbol de multiplicadores de Lagrange

                Cuando ajustamos un modelo lineal clásico $y = X\beta + \varepsilon$ sobre la cobertura log-transformada $\ln(1 + C_i)$ en Soporte II, los residuales heredan una fuerte estructura espacial ($I_{\text{OLS}} = 0.8746\text{–}0.9563$). Antes de elegir entre incorporar un rezago espacial en la variable respuesta ($\rho W y$, modelo SAR/SDM) o en el término de error ($\lambda W u$, modelo SEM), el **árbol de decisión de Anselin** [@Anselin1988b] compara dos parejas de multiplicadores de Lagrange sobre los residuales OLS: primero las versiones clásicas (`LM-Lag`, `LM-Error`) y, cuando ambas son significativas, sus variantes **robustas** (`RLM-Lag`, `RLM-Error`) junto al estadístico conjunto `LM-SARMA`:

                ```{math}
                :label: eq-ols-lm
                y = X\beta + \varepsilon,\;\; \varepsilon \sim \mathcal{N}(0, \sigma^2 I) \qquad\text{frente a}\qquad \text{SAR: } y = \rho W y + X\beta + \varepsilon \quad\text{o}\quad \text{SEM: } y = X\beta + u,\; u = \lambda W u + \varepsilon
                ```

                donde $y \in \mathbb{R}^{N}$ es el vector de $\ln(1 + C_i)$, $X \in \mathbb{R}^{N \times (p+1)}$ es la matriz de covariables fisiográficas con pendientes globales $\beta$, $\varepsilon$ es ruido blanco de varianza constante $\sigma^2$, $W$ es la matriz de vecindad espacial, $\rho$ captura la difusión endógena entre respuestas vecinas (`SAR`) y $\lambda$ captura choques espacialmente correlacionados en el error (`SEM`). Si ambos multiplicadores robustos ($\text{RLM}_{\text{Lag}}$ y $\text{RLM}_{\text{Error}}$) resultan significativos, el árbol apunta hacia especificaciones mixtas como **SDM**.

                ## Heterogeneidad discreta: Paradoja de Simpson, prueba de Chow y modelos multinivel

                Antes de concluir que todo obedece a difusión espacial entre vecinos, conviene verificar si los parámetros globales mezclan dos o más regímenes territoriales distintos (**heterogeneidad estructural discreta**). Si al agrupar todo el país emerge una pendiente negativa frente a la distancia costera, pero dentro de cada vertiente andina o litoral la pendiente cambia de magnitud o signo, estamos ante una **Paradoja de Simpson espacial**. La prueba de **Chow** contrasta estadísticamente la igualdad de coeficientes entre macrorregiones, mientras el **modelo jerárquico multinivel** mide mediante el coeficiente de correlación intraclase ($\text{ICC}_0$) qué proporción de la varianza total reside en diferencias entre departamentos $j = 1, \dots, 24$:

                ```{math}
                :label: eq-multilevel
                y_{ij} = (\gamma_{00} + u_{0j}) + \sum_{m=1}^{p}\beta_m x_{m,ij} + \varepsilon_{ij}, \qquad \text{ICC}_0 = \frac{\tau_0^2}{\tau_0^2 + \sigma^2}
                ```

                donde $y_{ij}$ es el valor de cobertura log-transformada en la celda $i$ anidada dentro del departamento $j$, $\gamma_{00}$ es el intercepto promedio nacional, $u_{0j} \sim \mathcal{N}(0, \tau_0^2)$ es el desvío aleatorio específico del departamento $j$ ($\tau_0^2$: varianza *entre* departamentos), $x_{m,ij}$ son los predictores con pendientes fijas $\beta_m$, y $\varepsilon_{ij} \sim \mathcal{N}(0, \sigma^2)$ es la perturbación dentro de cada departamento ($\sigma^2$: varianza *intra-departamental*). En el modelo nulo de `P1`, $\text{ICC}_0 = \tau_0^2 / (\tau_0^2 + \sigma^2) = 0.6986$, lo que significa que el $69.86\%$ de la variabilidad entre celdas responde al nivel departamental.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                diag_df, lad_df, mac_df = bv.table_ols_diagnostics_and_regimes("P1")
                display(bv.style_table(diag_df, caption="Tabla 3.22. Diez pruebas diagnósticas clásicas (incluyendo White) y multiplicadores de Lagrange de Anselin sobre OLS (Soporte II, P1).", fmt={"Estadístico": "{:,.2f}", "p-valor": "{:.4f}"}))
                display(bv.style_table(lad_df, caption="Tabla 3.23. Escalera de seis modelos desde OLS global hasta intercepto y pendiente aleatoria multinivel (P1).", fmt={"R² / ICC": "{:.4f}", "AIC": "{:,.1f}", "Log-Verosim.": "{:,.1f}", "Moran resid.": "{:.4f}"}))
                display(bv.style_table(mac_df, caption="Tabla 3.24. Regresiones por régimen macrorregional (prueba de Chow, P1).", fmt={"Media Y": "{:.3f}", "R² interno": "{:.4f}", "β_costa": "{:.3f}", "β_duración": "{:.3f}", "β_área": "{:.3f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_ols_maps_and_diagnostics("P1")
                """
            ),
            md_cell(
                r"""
                Las Tablas 3.22–3.24 y las Figuras 3.13–3.14 documentan la ruptura estructural bajo OLS global en Soporte II:

                1. **Rechazo amplio de homocedasticidad e independencia:** En `P1`, Jarque–Bera ($p < 0.001$), Breusch–Pagan ($p < 0.001$), Koenker–Bassett ($200.90$), White ($26.00$) y Moran residual ($I = 0.8918, z = 49.41$) invalidan los errores estándar clásicos, generando clústeres `HH` y `LL` enteros en los residuales OLS (Figura 3.13b) y distribuciones claramente bimodales entre el dominio Costero–Marítimo y el Andino–Interior (Figura 3.13c–d). Tanto `RLM-Lag` ($22.16$) como `RLM-Error` ($9.73$) permanecen significativos (`BOTH_RLM` en `P1`, `P5` y `P6.1`).
                2. **Paradoja de Simpson y $\text{ICC}_0 = 0.6986\text{–}0.8597$:** En la Tabla 3.24 y la Figura 3.14b, la recta global frente a distancia costera es descendente ($-0.00225$), pero en los **Andes Occidentales** ($\beta_{\text{costa}} = +1.061$) y el **Pacífico–Chocó** invierte marcadamente su pendiente e intercepto ($F_{\text{Chow}} = 1{,}708.08$ en `P1` hasta $6{,}948.74$ en `P6.2`). Asimismo, entre el $69.9\%$ (`P1`) y el $86.0\%$ (`P6.2`) de la varianza nula corresponde a heterogeneidad departamental ($\text{ICC}_0$), con **Cesar** ($+0.794$) y **Chocó** en la cima del diagrama *caterpillar* (Figura 3.14c).
                3. **Divergencia frente a la segunda respuesta `mean_max_pp` (Tabla 3.27 en Sección 3.7):** Mientras en `log_cov` OLS solo alcanza $R^2 = 0.3815$ (`P1`) a $0.6496$ (`P6.1`), al modelar la severidad media de lluvia (`mean_max_pp`) OLS completo con polinomio espacial alcanza $R^2 = 0.8926$ (`P1`) hasta $0.9677$ (`P6.1`), revelando que la tasa de lluvia extrema obedece a gradientes fisiográficos macroescalares mucho más marcados que el área nubosa acumulada.
                """
            ),
            code_cell(
                r"""
                bv.fig_regimes_multilevel_gwr_diag()
                """
            ),
        ],
    )
    written.append("cap03/06_regresion_ols_regimenes_multinivel.ipynb")

    # --------------------------------------------------------------------------
    # 3.7 Heterogeneidad espacial continua: GWR y MGWR
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/07_heterogeneidad_gwr_mgwr.ipynb",
        [
            md_cell(
                r"""
                # 3.7 Heterogeneidad espacial continua: GWR y MGWR multiescala

                ## De regímenes discretos a coeficientes que varían en cada celda

                Mientras la prueba de Chow corta el territorio en bloques macrorregionales fijos, la **Regresión Geográficamente Ponderada (GWR)** permite que el intercepto y cada pendiente $\beta_k(u_i, v_i)$ cambien de forma continua en cada coordenada $(u_i, v_i)$ mediante mínimos cuadrados ponderados localmente [@Brunsdon1996]. El peso asignado a cada celda vecina $j$ se calcula con un **kernel bicuadrado (*bisquare*) adaptativo** calibrado sobre los $k$ vecinos más cercanos mediante minimización del criterio $\text{AIC}_c$:

                ```{math}
                :label: eq-gwr
                y_i = \beta_0(u_i, v_i) + \sum_{k=1}^{p} \beta_k(u_i, v_i)\, x_{ik} + \varepsilon_i, \qquad \hat{\boldsymbol{\beta}}(u_i, v_i) = \left(X^T W(u_i, v_i) X\right)^{-1} X^T W(u_i, v_i)\, y
                ```

                ```{math}
                :label: eq-gwr-kernel
                w_{ij} = \begin{cases} \left[1 - \left(\dfrac{d_{ij}}{b_i}\right)^2\right]^2 & \text{si } d_{ij} < b_i \\ 0 & \text{si } d_{ij} \ge b_i \end{cases}, \qquad y_i = \beta_0(u_i, v_i) + \sum_{k=1}^{p} \beta_{bw_k, k}(u_i, v_i)\, x_{ik} + \varepsilon_i
                ```

                donde $(u_i, v_i)$ son las coordenadas proyectadas del centro de la celda $i$ (`EPSG:9377`, en $\text{km}$), $W(u_i, v_i) = \operatorname{diag}(w_{i1}, \dots, w_{iN})$ es la matriz diagonal de pesos locales centrada en $i$, $d_{ij} = \sqrt{(u_i - u_j)^2 + (v_i - v_j)^2}$ ($\text{km}$) es la distancia euclidiana entre la celda focal $i$ y la celda vecina $j$, y $b_i$ ($\text{km}$) es el radio de vecindad adaptativo igual a la distancia al $k^*$-ésimo vecino más cercano (de modo que el soporte espacial se contrae en sectores densos y se amplía en bordes; por ejemplo, si $d_{ij} = b_i / 2$, el peso bicuadrado vale $w_{ij} = [1 - (0.5)^2]^2 = 0.5625$, cayendo suavemente a $0$ en $d_{ij} = b_i$). La **Regresión Geográficamente Ponderada Multiescala (MGWR)** (segunda expresión de {eq}`eq-gwr-kernel`) elimina la restricción de imponer un único ancho de banda compartido para todas las covariables, calibrando una escala operativa propia $bw_k$ para cada proceso físico mediante ajuste retroalimentado (*backfitting*) [@Fotheringham2017; @Oshan2019].

                **Lectura numérica de referencia:** En `P1`, con el mismo subconjunto parsimonioso de $3$ predictores (`dist_coast_std`, `mean_duration_std`, `log_area_tb_std`), OLS logra $R^2 = 0.3528$ ($\text{AIC}_c = 869.62$), mientras **GWR adaptativo bicuadrado ($k^* = 36$ vecinos)** eleva $R^2_{\text{adj}}$ a **$0.9701$** ($\text{AIC}_c = -1{,}318.68$) y abate el índice $I$ de Moran residual desde $0.8995$ hasta $0.3384$. En `P5`, MGWR converge en escalas compactas ($k = 46\text{–}47$ vecinos) alcanzando $R^2_{\text{adj}} = 0.9534$.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_areal_heterogeneity(),
                    caption="Tabla 3.25. Síntesis de heterogeneidad espacial sobre ln(cobertura): OLS, ruta de Anselin, Chow, ICC multinivel, GWR y MGWR.",
                    fmt={"OLS R²": "{:.4f}", "I_OLS": "{:.4f}", "Chow F": "{:.2f}", "ICC₀": "{:.4f}", "ICC_cond": "{:.4f}", "GWR R²_adj": "{:.4f}", "I_GWR": "{:.4f}", "MGWR R²_adj": "{:.4f}"},
                ))
                display(bv.style_table(
                    bv.table_areal_dual_response_contrast(),
                    caption="Tabla 3.26. Contraste combinado de respuestas areales: cobertura nubosa (log_cov) frente a severidad de lluvia (mean_max_pp) en P1–P6.2.",
                    fmt={"OLS R² (cov)": "{:.4f}", "OLS R² (pp)": "{:.4f}", "GWR R² (cov)": "{:.4f}", "GWR R² (pp)": "{:.4f}", "I_SDM (cov)": "{:.4f}", "I_SDM (pp)": "{:.4f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_heterogeneity_gwr_mgwr()
                """
            ),
            md_cell(
                r"""
                Las Tablas 3.27–3.28 y las Figuras 3.15–3.16 profundizan en la estabilidad local de parámetros y la sensibilidad al kernel:

                - **Inversión de signo territorial en GWR y MGWR (Tabla 3.27 y Figura 3.16a–c):** En iniciación `P1`, la pendiente global OLS de la distancia a la costa es negativa ($-0.2839$), pero GWR revela un rango local que va desde $-3.22$ hasta $+1.34$ (siendo positiva en el $39.4\%$ del dominio y significativa en el $33.3\%$ de las celdas). El tamaño nuboso medio (`log_area_tb_std`) cambia igualmente de signo desde los corredores húmedos occidentales hasta los bordes cordilleranos orientales ($54.8\%$ de celdas significativas).
                - **Superioridad del kernel bicuadrado adaptativo (Tabla 3.28):** Frente al kernel gaussiano ($R^2_{\text{adj}} = 0.8367$, $\text{AIC}_c = -169.9$) o al bicuadrado fijo en kilómetros ($\text{AIC}_c = -1{,}033.6$), el esquema **adaptativo bicuadrado** alcanza simultáneamente el menor $\text{AIC}_c$ ($-1{,}318.7$) y la mayor reducción de autocorrelación residual.
                - **Comportamiento paralelo en `mean_max_pp` (Tabla 3.26 y Figura 3.16d):** Con los $3$ predictores reducidos sobre severidad de lluvia (`mean_max_pp`), GWR alcanza $R^2_{\text{adj}} = 0.9869\text{–}0.9975$ y abate $I_{\text{resid}}$ hasta $0.171\text{–}0.261$. Sin embargo, en ambas respuestas permanece una autocorrelación positiva residual moderada ($I_{\text{GWR}} \approx 0.17\text{–}0.38$) que justifica pasar a modelos con interacción espacial endógena directa (Sección 3.8).
                """
            ),
            code_cell(
                r"""
                gwr_b, gwr_k = bv.table_gwr_mgwr_details("P1")
                display(bv.style_table(gwr_b, caption="Tabla 3.27. Distribución espacial de pendientes locales GWR y escalas multiescala MGWR en P1 (ln cobertura).", fmt={"β OLS": "{:.4f}"}))
                display(bv.style_table(gwr_k, caption="Tabla 3.28. Sensibilidad de GWR ante cuatro combinaciones de kernel (Adaptativo vs. Fijo × Bicuadrado vs. Gaussiano, P1).", fmt={"ENP": "{:.1f}", "AICc": "{:,.1f}", "R² aj.": "{:.4f}", "I_resid": "{:.4f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_gwr_mgwr_local_betas("P5")
                """
            ),
        ],
    )
    written.append("cap03/07_heterogeneidad_gwr_mgwr.ipynb")

    # --------------------------------------------------------------------------
    # 3.8 Dependencia espacial: SAR, SDM, GNS, Choques, CAR, ICAR, Leroux y BYM
    # --------------------------------------------------------------------------
    write_notebook(
        "cap03/08_dependencia_sar_sdm_car_bym.ipynb",
        [
            md_cell(
                r"""
                # 3.8 Dependencia espacial global (`SAR/SDM/GNS`) y campos condicionales (`CAR/BYM`)

                ## De efectos locales a cascadas espaciales y derrames de LeSage–Pace

                Cuando las tormentas vecinas comparten el mismo flujo convectivo y los yunques nubosos cruzan fronteras, un cambio en las condiciones de una celda $j$ repercute en la celda focal $i$ y rebota en cascada a través del multiplicador inverso de Leontief/Neumann $(I - \rho W)^{-1} = I + \rho W + \rho^2 W^2 + \dots$ (válido cuando $|\rho| < 1$) [@Elhorst2010; @LeSage2014]. En la Ecuación general anidada {eq}`eq-gns` (Sección 1.3), restringir parámetros genera la familia completa de modelos autorregresivos espaciales: `OLS` ($\rho = \theta = \lambda = 0$), `SLX` ($\rho = \lambda = 0$), `SAR` ($\theta = \lambda = 0$), `SEM` ($\rho = \theta = 0$), **Modelo Espacial de Durbin (`SDM`, $\lambda = 0$)**, `SDEM`, `SAC` y `GNS`.

                Dado que en presencia de $\rho \neq 0$ los coeficientes $\beta_r$ y $\theta_r$ no miden directamente el cambio marginal total de $x_r$, **LeSage y Pace** demuestran que la matriz $N \times N$ de derivadas parciales de $\mathbb{E}[y]$ respecto a la $r$-ésima covariable se descompone en tres promedios escalares:

                ```{math}
                :label: eq-sdm-impacts
                S_r(W) = \frac{\partial \mathbb{E}[y]}{\partial x_r'} = (I - \rho W)^{-1}\left(I\beta_r + W\theta_r\right), \qquad \text{Directo} = \frac{\operatorname{tr}[S_r(W)]}{N}, \qquad \text{Total} = \frac{\mathbf{1}^T S_r(W)\mathbf{1}}{N}
                ```

                donde $I$ es la matriz identidad de orden $N = 775$, $\beta_r$ es el coeficiente local de la covariable $r$ y $\theta_r$ es el coeficiente de su rezago espacial $Wx_r$, $\mathbf{1}$ es el vector columna de unos, $\operatorname{tr}[\cdot]$ suma la diagonal principal (capturando el efecto propio en la celda $i$ más los rebotes que regresan a $i$), y la diferencia $\text{Indirecto} = \text{Total} - \text{Directo}$ cuantifica exactamente el **derrame espacial (*spatial spillover*)** que la celda $j$ transmite al resto del dominio.

                ## Campos latentes condicionales: Proper CAR, ICAR, Leroux y BYM

                Por su parte, los modelos autorregresivos condicionales (`CAR`) formulan la dependencia sobre los $24$ departamentos mediante la matriz **dispersa de precisión** $Q = \Sigma^{-1}$ definida sobre vecinos directos [@Riebler2016; @VerHoef2007]:

                ```{math}
                :label: eq-car-leroux
                Q_{\text{Leroux}}(\lambda) = \lambda (D - W) + (1 - \lambda) I, \qquad u_{\text{BYM}} = u_{\text{ICAR}} + v_{\text{IID}}, \qquad \varphi_{\text{struct}} = \frac{\operatorname{Var}(u_{\text{ICAR}})}{\operatorname{Var}(u_{\text{ICAR}}) + \operatorname{Var}(v_{\text{IID}})}
                ```

                donde $W$ es la matriz de adyacencia binaria simétrica entre departamentos, $D = \operatorname{diag}(d_1, \dots, d_{24})$ contiene el número de vecinos $d_i = \sum_j w_{ij}$ de cada unidad (de modo que $D - W$ es el laplaciano del grafo espacial), $\lambda \in [0, 1]$ es el parámetro de mezcla espacial de **Leroux** ($\lambda = 0$ recupera independencia IID $Q = I$, mientras $\lambda \to 1$ colapsa en el límite intrínseco **ICAR**), y el modelo **BYM** suma un campo espacialmente estructurado $u_{\text{ICAR}}$ más un término independiente $v_{\text{IID}}$, midiendo con $\varphi_{\text{struct}} \in [0, 1]$ la fracción de varianza residual debida exclusivamente a estructura geográfica continua.
                """
            ),
            setup_cell(),
            code_cell(
                r"""
                display(bv.style_table(
                    bv.table_sar_car(),
                    caption="Tabla 3.29. Síntesis de modelos autorregresivos espaciales (SAR, SDM, GNS) y condicionales (CAR, ICAR, Leroux, BYM) sobre ln(cobertura) en Soporte II.",
                    fmt={"AIC OLS": "{:.2f}", "AIC SAR": "{:.2f}", "ρ_SDM": "{:.4f}", "AIC SDM": "{:.2f}", "I_SDM": "{:.4f}", "AIC GNS": "{:.2f}", "AIC CAR": "{:.2f}", "AIC ICAR": "{:.2f}", "λ_Leroux": "{:.4f}", "BYM (%)": "{:.1f}"},
                ))
                display(bv.style_table(
                    bv.table_sar_tournament_8("P1"),
                    caption="Tabla 3.30. Torneo completo de los ocho modelos espaciales anidados (OLS a GNS) en iniciación P1 (Soporte II).",
                    fmt={"ρ": "{:.4f}", "λ": "{:.4f}", "AIC": "{:,.2f}", "Pseudo-R²": "{:.4f}", "Moran resid.": "{:.4f}"},
                ))
                display(bv.style_table(
                    bv.table_sdm_impacts("P1"),
                    caption="Tabla 3.31. Descomposición de LeSage–Pace (efectos directos, spatial spillovers indirectos y retroalimentación) en SDM para P1.",
                    fmt={"Efecto directo": "{:.4f}", "Efecto indirecto (derrame)": "{:.4f}", "Efecto total": "{:.4f}", "Retroalimentación": "{:.4f}"},
                ))
                """
            ),
            code_cell(
                r"""
                bv.fig_sar_car_impacts()
                """
            ),
            md_cell(
                r"""
                La evidencia de las Tablas 3.29–3.31 y la Figura 3.17 consolida tres conclusiones econométricas mayores:

                1. **Mejora sustancial frente a OLS y elección identificada de `SDM`:** Pasar de OLS al modelo `SDM` reduce el $\text{AIC}$ en más de $2{,}700\text{–}3{,}500$ puntos en todas las fases (`P1`: $+840.31 \to -1{,}907.34$; `P6.1`: $+671.83 \to -2{,}393.23$; `P6.2`: $+1{,}107.24 \to -2{,}451.58$), con $\rho_{\text{SDM}} \in [0.9984, 0.9995]$ y caída del índice $I$ de Moran residual desde $0.88\text{–}0.96$ hasta $0.27\text{–}0.33$. Aunque `GNS` logra el menor $\text{AIC}$ nominal, sufre colinealidad e identificación débil entre $\rho$ y $\lambda$, manteniendo a **`SDM`** como especificación estructural de referencia [@LeSage2014].
                2. **Predominio absoluto de los *spatial spillovers*:** En la Tabla 3.31 (`P1`), los derrames indirectos multiplican entre $5\times$ y $63\times$ los impactos directos locales: el dominio marítimo suma apenas $-0.0763$ directo pero $-4.8594$ indirecto (total $-4.9357$); el gradiente este combina $+0.1378$ directo y $-2.0244$ indirecto; y el logaritmo del área nubosa media ($-0.3033$ directo vs. $+1.5762$ indirecto) confirma que la cobertura observada en una celda está regida principalmente por la propagación de escudos vecinos.
                3. **Simulación de choque desde Quibdó–Chocó (Figura 3.18):** Un choque unitario inyectado en el núcleo chocoano se difunde en cascada por todo el corredor occidental bajo `SAR global`, queda confinado al vecindario inmediato bajo `SLX local` y no produce propagación alguna sobre $Y$ bajo `SEM aislado`.
                """
            ),
            code_cell(
                r"""
                bv.fig_sar_shock_propagation("P1")
                """
            ),
            md_cell(
                r"""
                ## Jerarquía condicional CAR/BYM, síntesis `#/21/17` y respuesta `mean_max_pp`

                En la rama bayesiana condicional (Tablas 3.32–3.33 y Figuras 3.19–3.20), la matriz de precisión $Q$ mantiene un $20.8\%$ de entradas no nulas entre los $24$ departamentos frente a la densidad completa ($100.0\%$) de la matriz de correlaciones $\Sigma$ de SAR (Figura 3.19a). El parámetro de mezcla espacial de **Leroux** converge al límite intrínseco ($\lambda_L = 0.9970\text{–}1.0000$) y la descomposición **BYM** asigna exactamente **`100.0 %`** de la varianza residual al componente espacial estructurado $u_i$ ($\varphi_{\text{struct}} = 1.0$, colapsando la dispersión residual no estructurada $v_i \approx 0$ en la Figura 3.20b).

                Por último, la Figura 3.20c contrasta ambas variables areales del estudio: en **severidad media de precipitación (`mean_max_pp`)**, el modelo `SDM` limpia casi por completo la autocorrelación residual hasta $I = 0.0616$ en `P5` y $0.0952$ en `P4` (frente a $0.2880$ y $0.3216$ en cobertura `log_cov`), abriendo una línea directa de investigación para artículos hidrometeorológicos independientes.
                """
            ),
            code_cell(
                r"""
                car_t, syn_df = bv.table_car_and_synthesis("P1")
                display(bv.style_table(car_t, caption="Tabla 3.32. Torneo de cinco modelos condicionales (IID, Proper CAR, ICAR, Leroux y BYM) en P1 (Soporte II).", fmt={"AIC": "{:,.2f}", "R² ajuste": "{:.4f}", "I_resid": "{:.4f}"}))
                display(bv.style_table(syn_df, caption="Tabla 3.33. Síntesis conceptual y empírica SAR vs. SDM vs. ICAR/BYM (#/21/17) en Soporte II (P1).", fmt={"AIC (P1)": "{:,.1f}"}))
                """
            ),
            code_cell(
                r"""
                bv.fig_car_leroux_latent_field()
                """
            ),
            code_cell(
                r"""
                bv.fig_car_latent_vs_unstructured_and_pp("P1")
                """
            ),
        ],
    )
    written.append("cap03/08_dependencia_sar_sdm_car_bym.ipynb")

    # --------------------------------------------------------------------------
    # Cierre, Trazabilidad :3200, Hoja de Ruta Multipaper y Referencias
    # --------------------------------------------------------------------------
    write_markdown(
        "cierre_y_referencias.md",
        r"""
        ---
        title: "Cierre de síntesis y referencias"
        ---

        # Cierre de síntesis y referencias

        ## Síntesis comparativa del análisis espacial combinado por soportes espaciales (`Soporte I, II y III`)

        A lo largo de los cuatro capítulos y veintiuna subhojas analíticas verificamos cómo el cambio de soporte geométrico entre **centroides puntuales** (Soporte I), **envolventes convexas CCS** (Soporte II) y **superficies continuas de $P_{\max}$ sobre píxeles IMERG** (Soporte III) reconfigura los diagnósticos exploratorios, paramétricos, geoestadísticos y probabilísticos:

        | Eje metodológico | Soporte I (Centroides puntuales) | Soporte II (Envolventes convexas CCS) | Soporte III (Superficies continuas $P_{\max}$) |
        | :--- | :--- | :--- | :--- |
        | **Recurrencia / Cobertura** | $3.16\text{–}10.47\text{ año}^{-1}$ por celda | $340.91\text{–}763.38\text{ año}^{-1}$ por celda | Cobertura física del $89.4\%\text{–}97.9\%$ de los $2{,}520$ píxeles en $W$ |
        | **Discriminación extrema (`AUC`)** | $0.7323\text{ (P1)}\text{–}0.9640\text{ (P3)}$ | $0.9476\text{ (P2)}\text{–}0.9923\text{ (P5)}$ | GPC Laplace ($\ge P_{75}$): `AUC` $0.6927\text{–}0.8578$ superando al logit lineal |
        | **Sobredispersión Poisson ($\hat{\phi}$)** | $5.97\text{–}56.34$ (`GLM`) | $41.83\text{–}680.08$ (`GLM`); Vuong ZINB $9.52\text{–}12.74$ en exc. $P_{90}$ | `LGCP` Laplace colapsa $\hat{\phi}$ hasta $60.94 \to 1.93$ (`P3`) y $7.21 \to 1.24$ (`P1`) |
        | **Autocorrelación y estructura** | $R \in [0.201, 0.670]$; percolación DBSCAN $\varepsilon=20\text{ km}$ | Moran $I \in [0.9327, 0.9750]$; LISA colapsa en GADM | Razón pepita $0.470\text{–}0.861$; LGCP elimina Moran residual ($+0.736 \to -0.148$) |
        | **Calibración y generalización** | Tendencia KDE + PPM explicada por gradiente costero | Chow $F \le 6{,}948.7$; GWR $R^2_{\text{adj}} \le 0.993$; BYM $100\%$ struct. | Equivalencia GP ↔ KO ($\le 1.56 \times 10^{-7}\text{ mm\,h}^{-1}$); `MSDR` $\in [0.981, 1.109]$ y torneo `NLPD` |

        ## Correspondencia entre el libro interpretativo y el dashboard operativo (`:3200`)

        Este libro integra de manera continua la totalidad del curso `#/10–#/24` alojado modularmente en `http://127.0.0.1:3200`: Tema 1.1 (`Cap. 1–5` en Secciones `2.1–2.5`), las extensiones verificadas de marcas, ciclo temporal y `HDBSCAN` (`Secciones 2.4 y 2.6`), Tema 1.2 (`Cap. 6–10` en Secciones `2.7–2.8`), Tema 2 (`Cap. 11–18` y ciclo normalizado en Secciones `3.1 y 3.4–3.8`), Tema 2.0 (`GLM areales` en Secciones `3.2–3.3`) y Tema 3 (`Cap. 19–23`: Interpolación determinística, Variografía, Kriging KS/KO/KU y Procesos Gaussianos exactos, GPC y LGCP en Secciones `4.1–4.5`). El desglose completo del artículo científico base y las guías paso a paso de los cuatro manuscritos derivados Q1/Q2 se desarrollan en la sección **Programa editorial**.

        ## Reproducibilidad computacional

        Para reconstruir estáticamente o explorar localmente el libro desde la raíz del repositorio:

        ```powershell
        npx -y mystmd build --html
        npx -y mystmd start
        ```

        ## Referencias bibliográficas

        ```{bibliography}
        ```
        """,
    )
    written.append("cierre_y_referencias.md")

    return written
