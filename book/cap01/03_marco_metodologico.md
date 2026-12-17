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
