---
title: "Programa editorial: artículo base y manuscritos derivados"
---

# Programa editorial: artículo base y manuscritos derivados

Los capítulos metodológicos del libro consolidan una base empírica completa sobre los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) en Colombia durante 2001–2020: **11,531 trayectorias** y **108,484 pasos horarios** proyectados en `EPSG:9377`, procesados tanto como centroides geométricos (**Soporte I**), mediante envolventes convexas del escudo nuboso frío (**Soporte II**) y como campos continuos sobre píxeles físicos $P_{\max}$ mediante geoestadística Kriging y Procesos Gaussianos (**Soporte III**, Capítulo 4). Este apartado editorial independiente traslada ese capital analítico al plano de la publicación científica internacional en dos documentos complementarios (señalando también cómo el nuevo Capítulo 4 refuerza el Artículo C sobre severidad pluvial y abre espacio para un eventual estudio geoestadístico/GP sin solapar el manuscrito base):

- **Artículo científico base en curso:** expone con detalle de qué trata el manuscrito principal ya redactado para *Atmospheric Research* (Elsevier, Q1), cuál es su contexto hidrometeorológico y metodológico, qué secuencia argumental sigue, cuál es su pregunta problema, cómo formula las hipótesis ($H_0$ frente a $H_1$) con sus pruebas estadísticas y qué resultados verificados sostiene.
- **Invitación a investigar y guía para cuatro artículos derivados (Q1/Q2):** abre cuatro rutas concretas de investigación que aprovechan datos, tablas y diagnósticos ya disponibles en el repositorio, explicando paso a paso cómo formular cada manuscrito nuevo sin repetir ni superponerse con el artículo base.

## Arquitectura de cinco publicaciones sin solapamiento

| Publicación | Pregunta central diferenciada | Geometría y variable objetivo principal | Frontera editorial respecto al artículo base |
| :--- | :--- | :--- | :--- |
| **Artículo Base** *(borrador ES completo)* | ¿Cómo altera el cambio de soporte geométrico la detección de agrupamiento, la sobredispersión GLM, la no estacionariedad y los derrames espaciales? | Centroides vs. envolventes convexas CCS; conteos y cobertura $\ln(1 + C_u)$ | Fija la referencia metodológica estática 2001–2020 entre Soporte I y Soporte II |
| **Artículo A** *(Dinámica y ENSO/MJO)* | ¿Cómo cambian por hora local, trimestre y fases ENSO/MJO las tasas normalizadas y los vectores lagrangianos de propagación? | Trayectorias horarias completas (`u`, `v`, dirección, velocidad) y exposición válida | Introduce dimensión dinámica estacional/diurna/climática ausente en el estudio base |
| **Artículo B** *(Procesos puntuales avanzados)* | Tras remover la tendencia de primer orden (`IPP`), ¿qué interacción de segundo orden, acoplamiento de marcas y segregación persiste en lluvias extremas? | Núcleos puntuales (`P1`–`P4`, `id_xmax`) y marcas físicas (`max_pp`, `pp_10rate`) | Profundiza en teoría estadística de procesos inhomogéneos, marcados y bivariados |
| **Artículo C** *(Severidad pluvial y riesgo)* | ¿Por qué la severidad de lluvia (`mean_max_pp`) responde a regímenes y derrames distintos a la cobertura nubosa, y cómo colapsa MAUP la alerta? | Malla $20\text{ km}$ vs. $24$ departamentos; `mean_max_pp`, `HDBSCAN` y `KNN` | Sustituye la variable cobertura por severidad de lluvia y zonificación operativa |
| **Artículo D** *(Metrología e incertidumbre)* | ¿En cuánto sesgan las climatologías satelitales MCS el contacto con bordes, el desfase de centroides, la censura de lotes y la partición MAUP? | Banderas de calidad `qc_*` en `108,484` pasos y `77` corridas de sensibilidad | Se dedica a control metrológico, sesgos de muestreo y protocolo de depuración |
