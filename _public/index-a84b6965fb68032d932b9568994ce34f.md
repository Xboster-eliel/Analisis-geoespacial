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
