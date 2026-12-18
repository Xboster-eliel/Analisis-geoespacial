---
title: "Sistemas convectivos de mesoescala en Colombia (2001–2020): Análisis espacial combinado por soportes espaciales"
subtitle: "Análisis interpretativo del curso de Análisis Geoespacial (#/10–#/24)"
site:
  hide_title_block: true
  hide_outline: true
---

::::{div}
:class: book-cover-hero col-page

```{image} assets/portada_mcs_colombia.jpg
:alt: Portada del libro Sistemas convectivos de mesoescala en Colombia (2001–2020): Análisis espacial combinado por soportes espaciales
:class: book-cover-img
:width: 680px
:align: center
```
::::

:::{tip} Suite interactiva en vivo
Explora los **28 módulos analíticos interactivos**, mapas satelitales, selectores `P1`–`P6.2`, tablas exportables en CSV, el **[Visor 4D interactivo hora a hora (2001–2020)](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/?cap=replay_mcs)** y el **[Artículo científico Q1 en inglés (*Atmospheric Research*)](https://xboster-eliel.github.io/Analisis-geoespacial/articulo/)** directamente en el navegador: **[Abrir Dashboard Interactivo en Vivo](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/)**.
:::

## Acerca de esta obra

Esta obra reúne el **análisis interpretativo completo** del análisis espacial combinado por soportes espaciales aplicado a los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) registrados sobre Colombia y sus cuencas marítimas vecinas durante 2001–2020. A diferencia del [tablero operativo interactivo](https://xboster-eliel.github.io/Analisis-geoespacial/dashboard/) (disponible localmente en `http://127.0.0.1:3200` durante el desarrollo), concebido para inspección modular interactiva, este libro organiza la materia en **cuatro capítulos metodológicos** acompañados de un **programa editorial independiente**. En cada subsección de resultados se articulan la intuición física y estadística, las ecuaciones numeradas con sus términos definidos paso a paso, ejemplos numéricos verificados sobre celdas concretas del dominio y todas las tablas, mapas y gráficos ejecutados con código Python oculto por defecto.

La base empírica proviene de la climatología satelital horaria generada con ATRACKCS [@Robledo2024; @atrackcs_software; @Segura2026]: **11,531 trayectorias independientes** y **108,484 pasos horarios** proyectados en el sistema métrico oficial colombiano MAGNA-SIRGAS Origen Nacional (`EPSG:9377`), dentro de una ventana de estudio fija $W$ de $296{,}021.12\text{ km}^2$.

## Mapa de cobertura integral (#/10–#/24)

| Bloque del libro | Correspondencia con el curso y el dashboard (`:3200`) | Enfoque geométrico y pregunta guía |
| :--- | :--- | :--- |
| **Cap. 1 · Introducción y Metodología** | Fundamentos (`#/10/00–06`), COSP [@Gotway2002] y síntesis matemática `#/10–#/24` | ¿Cómo distinguir proceso subyacente de patrón observado, qué cambia entre punto, polígono y superficie continua, y cuál es la estructura del catálogo? |
| **Cap. 2 · Análisis de Patrones de Puntos (Soporte I)** | Tema 1.1 (Cap. 1–5), HDBSCAN, Dinámica temporal/marcas y Tema 1.2 GLM puntuales (Cap. 6–10) | ¿Dónde nacen y se disipan los centroides, a qué escala se agrupan frente a CSR y cómo explican las cinco familias GLM los conteos puntuales? |
| **Cap. 3 · Análisis de Datos Areales (Soporte II)** | Tema 2 · Cap. 11 (Coropletas y Ciclo Normalizado), Tema 2.0 (GLM areales) y Cap. 12–18 (`log_cov` + `mean_max_pp`) | ¿Cómo transforma la envolvente convexa CCS la sobredispersión GLM, qué revela LISA bajo FDR, y qué gobierna la cobertura frente a la severidad de lluvia: heterogeneidad local GWR/MGWR o *spatial spillovers* SAR/SDM/CAR? |
| **Cap. 4 · Superficies Continuas (Soporte III)** | Tema 3 · Cap. 19–23 (`14_Kriging`, `15_GP`, `#/24`): IDW/Delaunay, Variografía, KS/KO/KU, GP exactos, GPC y LGCP | ¿Cómo reconstruir el campo continuo de intensidad máxima $P_{\max}$ sobre sus píxeles físicos IMERG, bajo qué diccionario equivalen GP y Kriging, y cómo absorbe un campo latente LGCP la sobredispersión residual? |
| **Programa editorial (Q1/Q2)** | Manuscrito base (*Atmospheric Research*, Q1) y guía de cuatro artículos derivados | ¿Qué responde, prueba y concluye el artículo base ya redactado, y cómo iniciar cuatro manuscritos derivados Q1/Q2 sin solapamiento? |
| **Cierre y Referencias** | Síntesis comparativa entre los tres soportes, correspondencia `:3200` y bibliografía general | ¿Qué queda demostrado al combinar los tres soportes geométricos y cómo reproducir íntegramente el libro? |

:::{note} Lectura minimalista y reproducibilidad
Todas las celdas de código llevan la etiqueta `hide-input`: el código permanece oculto por defecto bajo el botón **Mostrar código**, dejando en primer plano la prosa explicativa, las ecuaciones, las tablas interpretativas y las figuras científicas generadas con rutas relativas sobre `dashboard/data/`.
:::
