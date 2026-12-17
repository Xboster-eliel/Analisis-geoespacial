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
