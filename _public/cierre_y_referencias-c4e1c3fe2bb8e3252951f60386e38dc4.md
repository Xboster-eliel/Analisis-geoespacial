---
title: "Cierre de síntesis, hoja de ruta multipaper y referencias"
---

# Cierre de síntesis, hoja de ruta multipaper y referencias

## Síntesis comparativa del análisis espacial dual (`Soporte I vs. Soporte II`)

A lo largo de los tres capítulos y dieciséis subhojas analíticas verificamos que el cambio de soporte geométrico entre **centroides puntuales** (Soporte I) y **envolventes convexas del escudo nuboso frío CCS** (Soporte II) reconfigura simultáneamente los diagnósticos exploratorios, paramétricos y econométricos:

| Eje metodológico | Soporte I (Centroides puntuales) | Soporte II (Envolventes convexas CCS) | Diagnóstico físico y estadístico |
| :--- | :--- | :--- | :--- |
| **Recurrencia macrorregional** | $3.16\text{–}10.47\text{ año}^{-1}$ por celda | $340.91\text{–}763.38\text{ año}^{-1}$ por celda | El soporte puntual subestima en ~2 órdenes de magnitud la exposición areal real |
| **Discriminación extrema (`AUC`)** | $0.7323\text{ (P1)}\text{–}0.9640\text{ (P3)}$ | $0.9476\text{ (P2)}\text{–}0.9923\text{ (P5)}$ | Las envolventes estabilizan la delimitación logística fuera de muestra (`5-Fold CV`) |
| **Sobredispersión Poisson ($\hat{\phi}$)** | $5.97\text{–}56.34$ | $41.83\text{–}680.08$ | El solapamiento multipolígonos multiplica $\hat{\phi}$ ~10×; NB2 corrige EE hasta $6.87\times$ |
| **Ceros e inflación ZINB** | $7.2\%\text{–}15.9\%$ vacías; Vuong $-2.88\text{–}+6.52$ | $0.0\%$ vacías totales; Vuong $9.52\text{–}12.74$ en exc. $P_{90}$ | ZINB resulta indispensable en régimen de excedencias extremas bajo Soporte II |
| **Autocorrelación y MAUP** | $R \in [0.201, 0.670]$; percolación DBSCAN en $\varepsilon=20\text{ km}$ | Moran $I \in [0.9327, 0.9750]$; LISA colapsa de $170\text{ HH}$ a $0$ en GADM | La agregación departamental destruye potencia LISA bajo control estricto FDR |
| **Heterogeneidad y derrames** | Tendencia KDE + PPM explicada por gradiente costero | Chow $F \le 6{,}948.7$; GWR $R^2_{\text{adj}} \le 0.993$; BYM $100\%$ struct. | Cobertura `log_cov` gobernada por *spatial spillovers* en `SDM`; `mean_max_pp` limpia hasta $I = 0.062$ |

## Trazabilidad entre el libro interpretativo y el dashboard operativo (`:3200`)

Este libro integra de manera continua la totalidad del curso `#/10–#/21` alojado modularmente en `http://127.0.0.1:3200`: Tema 1.1 (`Cap. 1–5` en Secciones `2.1–2.5`), las extensiones verificadas de marcas, ciclo temporal y `HDBSCAN` (`Secciones 2.4 y 2.6`), Tema 1.2 (`Cap. 6–10` en Secciones `2.7–2.8`), Tema 2 (`Cap. 11–18` y ciclo normalizado en Secciones `3.1 y 3.4–3.8`) y Tema 2.0 (`GLM areales` en Secciones `3.2–3.3`), incorporando además la segunda respuesta hidrometeorológica (`mean_max_pp`).

## Hoja de ruta editorial multipaper (cuatro artículos derivados Q1/Q2 sin solapamiento)

El manuscrito español base (*"Modelado espacial dual de sistemas convectivos de mesoescala en Colombia: procesos puntuales y areales"*, protegido para revista Q1 *Atmospheric Research*) cierra y defiende la **comparación metodológica estática 2001–2020 entre Soporte I y Soporte II sobre cobertura convectiva (`log_cov`)**. Sin repetir ni adulterar ese hilo conductor, los activos auditados en el repositorio fundamentan **cuatro artículos científicos derivados independientes**:

| Código | Título tentativo y enfoque propio | Pregunta científica diferenciada | Evidencia y archivos ya verificados en el proyecto | Revistas Q1/Q2 objetivo |
| :--- | :--- | :--- | :--- | :--- |
| **Paper A** | Dinámica espacio-temporal, propagación lagrangiana diurna–estacional y modulación ENSO/MJO de MCS en Colombia | ¿Cómo cambian por hora local, estación (`DEF–SON`) y años El Niño/La Niña los vectores de propagación `(u, v, velocidad)` y tasas normalizadas por exposición? | `marked_temporal_parametric.json`, `stratified_temporal_summary.csv`, `exposure_summary.parquet` ($117$ brechas) y cinemática intacta en `climatologia_mcs_2001_2020.parquet` (`distance_c`, `direction`, `u`, `v`, `mean_velocity`) | *Journal of Climate* (Q1), *Climate Dynamics* (Q1), *Int. J. Climatology* (Q1) |
| **Paper B** | Procesos puntuales inhomogéneos, marcados y bivariados de núcleos extremos de lluvia convectiva tropical | Tras controlar la tendencia fisiográfica de primer orden (`IPP`), ¿qué interacción de segundo orden, acoplamiento físico de marcas y segregación espacial persiste en lluvias extremas (`pp_10rate`)? | `outputs/part_01/tables/`: `Linhom`, `pcfinhom` ($p=0.001$), `Kmark`, `markcorr`, `markvario`, bivariadas `Kcross`/`Lcross`/`pcfcross`, permutaciones por bloques de trayectoria (`50 km`) y núcleo pico `id_xmax` vs. centroide CCS | *Spatial Statistics* (Q1), *SERRA* (Q1), *Water Resources Research* (Q1) |
| **Paper C** | Cobertura nubosa vs. severidad pluviométrica (`mean_max_pp`): regímenes divergentes, `HDBSCAN` y regionalización de amenaza | ¿Por qué la severidad media `mean_max_pp` obedece a controles locales y derrames distintos a `log_cov` y cómo afecta el colapso MAUP departamental a la zonificación hidrometeorológica? | `areal_heterogeneity.json` y `areal_dependence.json` en `mean_max_pp` (OLS $R^2$ $0.89\text{–}0.97$, GWR $0.987\text{–}0.998$, SDM $I_{\text{resid}} = 0.0616$ en `P5`), `hdbscan_results.json`, regionalización `KNN` y colapso LISA-FDR departamental (`170 → 0`) | *Journal of Hydrology* (Q1), *NHESS* (Q1), *Atmospheric Research* (Q1) |
| **Paper D** | Auditoría de incertidumbre en catálogos satelitales MCS: truncamiento de borde, censura de lotes, sesgo de centroide y sensibilidad MAUP | ¿En cuánto sesgan las climatologías tropicales de MCS el contacto con bordes del dominio ($65.85\%$), el desfase entre centroide de seguimiento y poligonal ($\sim 11\text{ km}$) y las rotaciones/traslaciones MAUP? | `data/interim/mcs_qc.parquet` ($71{,}437$ bordes truncados, $107{,}648$ desfases `qc_centroid_geom_offset_deg`, $538$ censuras de lote), `sensitivity_matrix.csv` ($77$ corridas en $11$ ejes), `quadrat_maup_sensitivity.csv`, `crs_distortion.json` | *Remote Sensing of Environment* (Q1), *IJGIS* (Q1), *J. Atmos. Oceanic Technol.* (Q2) |

## Reproducibilidad computacional

Para reconstruir estáticamente o explorar localmente el libro desde la raíz del repositorio:

```powershell
npx -y mystmd build --html
npx -y mystmd start
```

## Referencias bibliográficas

```{bibliography}
```
