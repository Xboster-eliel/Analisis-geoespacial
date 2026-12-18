# Informe de Auditoría Técnica, Visual y Científica — Presentación MCS Colombia (2001–2020)

**Autoría:** M.Sc. (c) Eliel de Jesús Segura Pérez — Análisis Geoespacial, Universidad Nacional de Colombia  
**Alcance:** Auditoría integral de los diez entregables generados en `presentacion_cientifica/` a partir del dashboard operativo (`http://127.0.0.1:3200`) y de los datos verificados en `dashboard/data/`, `docs/validation_report.md` y `outputs/part_01/tables/sensitivity_matrix.csv`.

---

## 1. Resumen ejecutivo de verificación

| Dimensión auditada | Verificación ejecutada | Resultado observado | Estado |
| :--- | :--- | :--- | :--- |
| Cobertura de diapositivas | `04_export_pdf_and_visual_qa.py --phase check` | `slides=55` | **APROBADO** |
| Límites geométricos (overflow/recorte) | Revisión automática de cajas en PPTX (16:9, 13.333 × 7.5 in) | `oob=0` | **APROBADO** |
| Notas del presentador sincronizadas | Verificación por diapositiva y extracción a guion | `notes=55/55` (87,148 bytes en `Guion_Completo_Exposicion.md`) | **APROBADO** |
| Paridad numérica datos ↔ PPTX | Comparación automática en 7 indicadores clave contra JSON/CSV | `parity=7/7` | **APROBADO** |
| Paridad previa con suite de referencia | `mentor_parity_audit.json` (auditoría del proyecto origen) | `12/12` pruebas en estado PASS | **APROBADO** |
| Figuras duales reproducibles | `01_generate_figures.py` | `38` pares (`.png` a 300 DPI + `.pdf` vectorial) | **APROBADO** |
| Tablas y datos consolidados | `02_export_tables_and_traceability.py` | `20` CSV UTF-8-SIG + `Tablas_Consolidadas_Datos_Originales.xlsx` | **APROBADO** |
| Bibliografía verificada | Extracción desde `book/references_book.bib` | `57` entradas en `referencias_apa7.md` y `.bib` | **APROBADO** |
| Renderizado nativo y hojas de contacto | PowerPoint 16.0 COM + `pdftoppm` 150 DPI + Pillow | PDF (7,196,878 bytes), `55` PNGs, `5` contact sheets | **APROBADO** |

---

## 2. Cobertura integral del dashboard operativo (`:3200`) y trazabilidad

La auditoría del código fuente del dashboard (`dashboard/server/src/main.rs` y componentes `.tsx` en `dashboard/web/src/`) confirmó **29 rutas de interfaz** (`inicio` más **28 módulos analíticos** entre `cap1`–`cap23_gp` y vistas transversales) alimentadas por **33 endpoints Axum `/api/*`**:

- **Bloque I · Contexto, inventario y QC (Diap. S01–S15):** Portada institucional, planteamiento del problema, cinco preguntas e hipótesis operativas, objetivo general y cinco objetivos específicos (`OE1`–`OE5`), marco conceptual de equifinalidad/COSP/MAUP, placas de ecuaciones verificadas (`eq_plate_01`–`04`), ventana `W` en `EPSG:9377` (`|W| = 296,021.12 km²`, 775 celdas `20×20 km`, 24 unidades GADM 4.1), 7 realizaciones paramétricas (`P1`–`P6_2`, 11,531 trayectorias, 108,484 pasos horarios), expansión `CCS` (`7.55×` de `P1` a `P5`) y auditoría QC no destructiva (`71,437` pasos `65.85%` tocan borde de `W`, `107,648` pasos `99.23%` con desfase centroide–polígono y `522` empates retenidos bajo A2.2).
- **Tema 1.1 · Patrones puntuales (Diap. S16–S21):** Centrografía (`P1→P2 = 39.12 km ONO`), cuadrantes/`GADM`/`MAUP` (`VMR = 35.01–440.0`), KDE de Diggle / Nadaraya–Watson / PPM en `10×10 km` (`2,983` celdas), segundo orden (`R = 0.201–0.670`, `K(d)`/`L(d)`/`g(d)`/`G`/`F`), `DBSCAN` (percolación en `ε ≈ 20 km`, `96.9%–99.8%`, `HDBSCAN` jerárquico) y regionalización multivariada (`Ward`, `UPGMA`, `K-Means` `k=6`, `KNN` `k=15` con reducción de dispersión espacial de 37% a costa de continuidad física).
- **Dinámica temporal y Tema 1.2 · 5 GLMs puntuales vs. COSP (Diap. S22–S27):** Ciclo diurno `UTC-5`/`LST` y desacople `P4` vs. `P5` en `80.8%` de trayectorias, además del contraste completo `Gaussiano`, `Logit`, `Poisson`, `Binomial Negativa (NB2)` y `Cero-Inflados (ZINB/ZIP + Vuong)` sobre 775 celdas entre Soporte I (centroides) y Soporte II (cobertura `CCS`), demostrando cómo la sobredispersión en `CCS` escala de `φ̂ ≈ 5.97` (`P1` puntual) hasta `680.08` (`P3` areal) y cómo `NB2` reduce AIC hasta en `-498,621`.
- **Tema 2 · Datos areales y econometría espacial (Diap. S28–S36):** Coropletas con 9 clasificadores (`Fisher-Jenks` / `Max-P` `GADF ≥ 0.802`), 6 matrices de pesos `W` (`Moran I ∈ [0.9327, 0.9750]` en malla `775` vs. `[0.546, 0.715]` en 24 `GADM`), `LISA` con control Benjamini–Hochberg `FDR` (170–288 `HH` que colapsan a `0` en `GADM`), diagnósticos `OLS`/`LM` de Anselin, regímenes de Chow / paradoja de Simpson / modelos multinivel (`ICC = 63.9%–86.0%`), `GWR`/`MGWR` (salto a `R²_adj ≈ 0.993`), jerarquía espacial `SAR`/`SDM`/`GNS` (`AIC = -1,907.3` en `P1 log_cov`, `ρ̂ ≈ 1`, derrames LeSage–Pace) y precisión dispersa `CAR`/`Leroux`/`BYM` (`20.8%` de entradas no nulas en `Q`) junto con el puente de retención física `A2.2` (`id_xmax`).
- **Tema 3 · Superficies continuas Kriging y Procesos Gaussianos (Diap. S37–S42):** Variografía (`pepita 47%–86%`, anisotropía `≤ 4.76×`), `KS`/`KO`/`KU` (`MSDR ∈ [0.981, 1.109]`, torneo `LOOCV` y `Spatial Block 5-Fold`), Procesos Gaussianos exactos por Cholesky (`8` núcleos, `LML` Navaja de Occam, relevancia `ARD 4D = 87.8%` espacial en `P1`), equivalencia algebraica verificada `GP ↔ Kriging` (`|Δ| ≤ 9.70e-08 mm/h` en máquina), torneo unificado de `NLPD` (ventaja de Matérn `1.5`), clasificación `GPC Laplace` (`P3 AUC = 0.8578` vs. `0.8027` Logit) y proceso `LGCP Laplace` (`φ̂: 60.94 → 1.93` en `P3`, `pseudo-R²: 8.0% → 90.1%` en `P1`).
- **Bloques VI–VIII y Anexos (Diap. S43–S55):** Síntesis comparativa entre los tres soportes, mecanismos físicos e hipótesis, guía práctica de decisión, tabla explícita de limitaciones e incertidumbres, conclusiones vinculadas `OE1`–`OE5`, contribuciones y agenda futura (artículo base y cuatro manuscritos derivados Q1/Q2), bibliografía APA 7 (`57` referencias) y Anexos `A`–`D` (`77` corridas de sensibilidad sobre `11` ejes, diccionario de variables/equivalencias, matriz sinóptica de `28` módulos / `33` rutas API y paquete reproducible de `10` entregables).

La vinculación fila por fila entre cada módulo del dashboard, archivo fuente, figura/tabla, diapositiva y endpoint REST queda registrada en `Matriz_Trazabilidad_Dashboard_PPTX.xlsx`.

---

## 3. Verificación visual en dos pases (inspección de renders PDF/PNG)

Todas las diapositivas se exportaron a PDF nativo mediante `PowerPoint.Application` (v16.0) y se rasterizaron a 150 DPI con `pdftoppm` para inspección directa en 5 hojas de contacto y diapositivas críticas a resolución completa:

1. **Pase 1 (detección de defectos visuales menores):**
   - En `S07` (`eq_plate_02_areal_spatial`) y `S08` (`eq_plate_03_geostats_gp`), las fracciones `\frac` y sumatorias `\sum` altas comprimían ligeramente los títulos de bloque superiores.
   - En `S17` (`fig08_csr_quadrats_gadm_maup`), las etiquetas largas del eje Y en el panel `(c)` se acercaban en exceso a la barra de color del panel `(b)`.
   - En `S30` (`fig21_lisa_fdr_maup_collapse`), los títulos de los subpaneles `(b)` y `(c)` quedaban casi tocándose horizontalmente.
   - En `S52` (`fig34_sensitivity_11_axes`), los identificadores crudos con guiones bajos (`eje4_dbscan_params`, etc.) reducían legibilidad en el margen izquierdo del panel `(a)`.
   - En `S40` (`fig31_gp_cholesky_occam_ard`), el eje X logarítmico del panel `(b)` mostraba etiquetas menores (`2×10¹`) superpuestas con los ticks mayores.
   - En `S42`, un literal de plantilla (`{p3_lgcp_p0:.2f} → {p3_lgcp_p1:.2f}`) apareció sin interpolar por ausencia del prefijo `f` en la cadena de `slide_specs.py`.

2. **Pase 2 (corrección y verificación final):**
   - Se amplió el lienzo y reajustó el espaciado interno en `figs_part3_equations.py` (`figsize=(12.4, 5.65)`), se acortaron etiquetas y amplió ancho horizontal en `fig08`, `fig21` y `fig34`, se aplicó `NullFormatter()` a ticks menores del panel logarítmico en `fig31`, y se corrigió la cadena `f"..."` en `slide_specs.py` (confirmando por búsqueda en todo el archivo `0` llaves sin interpolar).
   - Se regeneraron las `38` figuras, se reconstruyó el PPTX (`14,105,660` bytes) y el PDF (`7,196,878` bytes), `04_export_pdf_and_visual_qa.py --phase check` volvió a aprobar (`slides=55, oob=0, notes=55/55, parity=7/7`), y se re-inspeccionaron visualmente las hojas de contacto y los renders completos `slide-01.png`, `slide-07.png`, `slide-08.png`, `slide-17.png`, `slide-30.png`, `slide-34.png`, `slide-40.png`, `slide-42.png`, `slide-50.png` y `slide-52.png`, verificando corrección completa.

---

## 4. Exclusiones declaradas e incertidumbres metodológicas

No se omitió silenciosamente ningún módulo ni endpoint. Quedan documentados de forma explícita los siguientes elementos no incluidos como tablas crudas o módulos activos:

- **Falta de DEM externo y variables ERA5 en covariables offline:** Los modelos espaciales (`PPM`, `GWR`, `SAR`, `GP`) operan sobre 4 covariables fisiográficas reproducibles en `EPSG:9377` (`x_km`, `y_km`, `dist_coast_km`, `is_maritime`), sin incorporar elevación de alta resolución ni variables de reanálisis atmosférico en esta versión.
- **Muestreos y excepciones documentadas del tablero:** `HDBSCAN` en `P3`/`P6.2` submuestrea a 12,000 puntos respecto al catálogo horario/extendido por restricción de memoria; `GNS` (`ρ ≈ 1`) presenta identificabilidad débil frente a `SDM`; las animaciones interactivas (`DBSCAN` WebSocket/JS y exploración 3D React) quedan representadas mediante cortes paramétricos multiestado y gráficas de percolación en PowerPoint (formato estático reproducible).
- **Alcance inferencial:** Todas las regresiones y asociaciones espaciales describen patrones estadísticos y geometrías satelitales (`Tb ≤ 225 K` e `IMERG`); no establecen causalidad dinámica atmosférica sin experimentos numéricos o forzantes externos independientes.
