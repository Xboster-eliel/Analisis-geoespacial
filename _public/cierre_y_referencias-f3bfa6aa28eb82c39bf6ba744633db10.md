---
title: "Cierre de síntesis y referencias"
---

# Cierre de síntesis y referencias

## Síntesis comparativa del análisis espacial combinado por soportes espaciales (`Soporte I vs. Soporte II`)

A lo largo de los tres capítulos y dieciséis subhojas analíticas verificamos que el cambio de soporte geométrico entre **centroides puntuales** (Soporte I) y **envolventes convexas del escudo nuboso frío CCS** (Soporte II) reconfigura simultáneamente los diagnósticos exploratorios, paramétricos y econométricos:

| Eje metodológico | Soporte I (Centroides puntuales) | Soporte II (Envolventes convexas CCS) | Diagnóstico físico y estadístico |
| :--- | :--- | :--- | :--- |
| **Recurrencia macrorregional** | $3.16\text{–}10.47\text{ año}^{-1}$ por celda | $340.91\text{–}763.38\text{ año}^{-1}$ por celda | El soporte puntual subestima en ~2 órdenes de magnitud la exposición areal real |
| **Discriminación extrema (`AUC`)** | $0.7323\text{ (P1)}\text{–}0.9640\text{ (P3)}$ | $0.9476\text{ (P2)}\text{–}0.9923\text{ (P5)}$ | Las envolventes estabilizan la delimitación logística fuera de muestra (`5-Fold CV`) |
| **Sobredispersión Poisson ($\hat{\phi}$)** | $5.97\text{–}56.34$ | $41.83\text{–}680.08$ | El solapamiento multipolígonos multiplica $\hat{\phi}$ ~10×; NB2 corrige EE hasta $6.87\times$ |
| **Ceros e inflación ZINB** | $7.2\%\text{–}15.9\%$ vacías; Vuong $-2.88\text{–}+6.52$ | $0.0\%$ vacías totales; Vuong $9.52\text{–}12.74$ en exc. $P_{90}$ | ZINB resulta necesario en régimen de excedencias extremas bajo Soporte II |
| **Autocorrelación y MAUP** | $R \in [0.201, 0.670]$; percolación DBSCAN en $\varepsilon=20\text{ km}$ | Moran $I \in [0.9327, 0.9750]$; LISA colapsa de $170\text{ HH}$ a $0$ en GADM | La agregación departamental destruye potencia LISA bajo control estricto FDR |
| **Heterogeneidad y derrames** | Tendencia KDE + PPM explicada por gradiente costero | Chow $F \le 6{,}948.7$; GWR $R^2_{\text{adj}} \le 0.993$; BYM $100\%$ struct. | Cobertura `log_cov` gobernada por *spatial spillovers* en `SDM`; `mean_max_pp` limpia hasta $I = 0.062$ |

## Correspondencia entre el libro interpretativo y el dashboard operativo (`:3200`)

Este libro integra de manera continua la totalidad del curso `#/10–#/21` alojado modularmente en `http://127.0.0.1:3200`: Tema 1.1 (`Cap. 1–5` en Secciones `2.1–2.5`), las extensiones verificadas de marcas, ciclo temporal y `HDBSCAN` (`Secciones 2.4 y 2.6`), Tema 1.2 (`Cap. 6–10` en Secciones `2.7–2.8`), Tema 2 (`Cap. 11–18` y ciclo normalizado en Secciones `3.1 y 3.4–3.8`) y Tema 2.0 (`GLM areales` en Secciones `3.2–3.3`), incorporando además la segunda respuesta hidrometeorológica (`mean_max_pp`). El desglose completo del artículo científico base y las guías paso a paso de los cuatro manuscritos derivados Q1/Q2 se desarrollan en la sección **Programa editorial**.

## Reproducibilidad computacional

Para reconstruir estáticamente o explorar localmente el libro desde la raíz del repositorio:

```powershell
npx -y mystmd build --html
npx -y mystmd start
```

## Referencias bibliográficas

```{bibliography}
```
