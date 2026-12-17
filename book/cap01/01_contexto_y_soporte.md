---
title: "1.1 Contexto hidrometeorológico, proceso vs. patrón y cambio de soporte"
---

# 1.1 Contexto hidrometeorológico, proceso vs. patrón y cambio de soporte

## Motores físicos de los sistemas convectivos en Colombia

Los sistemas convectivos de mesoescala (*Mesoscale Convective Systems*, MCS) organizan tormentas individuales en conglomerados de escala regional que dominan la lluvia profunda tropical [@Houze2004; @Velasco1987]. En Colombia y sus márgenes marítimos, su distribución responde al desplazamiento estacional de la Zona de Convergencia Intertropical (ZCIT), la advección de humedad del chorro de bajo nivel del Chocó desde el Pacífico oriental, el chorro nocturno del Caribe, las circulaciones locales valle–montaña sobre las tres cordilleras andinas y la convección costero-continental [@Poveda2014; @Poveda2020; @Jaramillo2017]. Esta compleja orografía genera contrastes agudos entre máximos pluviométricos persistentes en el litoral del Pacífico–Chocó, el golfo de Urabá, el Bajo Magdalena–Cesar y el Catatumbo, frente a altiplanos y valles secos internos [@Yepes2019; @Zuluaga2015; @Mejia2005].

Pese a que existen inventarios satelitales de referencia para el norte de Suramérica [@Salas2024; @Serna2018; @Rehbein2018], en la actualidad existe una brecha metodológica al estudiar un mismo catálogo satelital en paralelo bajo geometría puntual y geometría areal de cobertura nubosa.

## Proceso espacial frente a patrón espacial

Antes de ajustar modelos conviene distinguir dos conceptos fundamentales de la estadística espacial [@Diggle1985; @Baddeley2014; @aristizabal_libro_03]:

- **Proceso espacial (mecanismo generador):** Es el campo estocástico o físico no observado directamente (gradientes de humedad, convergencia orográfica, cizalladura del viento e interacción entre nubes vecinas) que determina dónde es probable que se forme y propague un MCS.
- **Patrón espacial (realización observada):** Es el conjunto concreto de geometrías (coordenadas de centroides o polígonos nubosos) registradas en una ventana acotada $W$ durante 2001–2020. Un patrón fuertemente agrupado puede originarse por dos vías completamente distintas: variación ambiental heterogénea (**tendencia de primer orden**) o atracción/contagio directo entre eventos (**interacción de segundo orden**).

## Combinación geométrica y cambio de soporte espacial (COSP)

En estadística espacial, el **problema de cambio de soporte** (*Change of Support Problem*, COSP) aparece cuando un fenómeno continuo o extenso se resume mediante unidades espaciales de distinta naturaleza geométrica [@Gotway2002; @Bivand2022]:

1. **Soporte I · Centroide geométrico puntual ($s_i = (x_i, y_i) \in W$):** Reduce todo el sistema nuboso a un punto único. Preserva con limpieza la ubicación instantánea del núcleo geométrico (ideal para centrografía, densidad kernel KDE y pruebas de segundo orden), pero asigna un sistema de $30{,}000\text{ km}^2$ a una sola celda de la grilla e ignora las fronteras que realmente cubre.
2. **Soporte II · Envolvente convexa del escudo nuboso frío (*Cold Cloud Shield*, CCS):** Conserva el polígono simplificado (*convex hull*) que delimita la región con temperatura de brillo $T_b \le 225\text{ K}$ [@Robledo2024; @Vila2008]. Cuando se intersecta con la partición regular ($N_{\text{cel}} = 775$ celdas de $20 \times 20\text{ km}$) o con la división político-administrativa ($N_{\text{dep}} = 24$ unidades GADM 4.1), una sola tormenta contribuye simultáneamente a decenas de celdas contiguas y genera **efectos de derrame espacial (*spatial spillovers*)** medibles [@LeSage2014; @Elhorst2010].
3. **Soporte III · Campo continuo sobre píxeles físicos de máxima lluvia ($P_{\max}$):** Retiene la magnitud del pico pluviométrico en su ubicación IMERG exacta (`id_xmax`) sin diluirla ni trasladarla al centroide, para reconstruir la superficie continua $Z(s)$ sobre una malla regular ($10.0 \times 10.08\text{ km}$, $2{,}880$ nodos en $W$) mediante interpoladores determinísticos, Kriging geoestadístico y Procesos Gaussianos exactos [@Cressie1993; @Rasmussen2006].

En las páginas siguientes comprobaremos cuantitativamente cómo esta transición entre soportes geométricos transforma desde la sobredispersión de conteos hasta la calibración predictiva y los campos gaussianos latentes.
