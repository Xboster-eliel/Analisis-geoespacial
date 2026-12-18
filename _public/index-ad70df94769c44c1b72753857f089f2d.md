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
