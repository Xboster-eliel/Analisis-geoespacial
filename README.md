# Análisis Geoespacial de Sistemas Convectivos de Mesoescala en Colombia (2001–2020)

<p align="center">
  <img src="book/assets/portada_mcs_colombia.jpg" alt="Sistemas convectivos de mesoescala en Colombia (2001–2020): Análisis espacial combinado" width="460" />
</p>

Proyecto científico reproducible que estudia la climatología satelital horaria **ATRACKCS ampliada** (`11,531` trayectorias; `108,484` pasos horarios en `EPSG:9377`, ventana fija $W$ de $296{,}021.12\text{ km}^2$) sobre Colombia y sus cuencas marítimas vecinas en tres soportes geométricos complementarios, integrando el curso *Análisis Geoespacial* (Prof. Edier Aristizábal, Universidad Nacional de Colombia, secciones `#/10–#/24`) en un **Jupyter Book 2 / MyST** y un **dashboard operativo** en Rust + React.

- **Libro interpretativo (GitHub Pages, rama `gh-pages`):** [https://xboster-eliel.github.io/Analisis-geoespacial/](https://xboster-eliel.github.io/Analisis-geoespacial/)

---

## Cobertura por soportes espaciales

1. **Capítulo 1 · Introducción y Metodología (`book/cap01/`):** contexto hidrometeorológico, distinción proceso vs. patrón, cambio de soporte espacial (COSP), diccionario completo del inventario `data/climatologia_mcs_2001_2020.parquet` y síntesis matemática (`#/10–#/24`).
2. **Capítulo 2 · Soporte I: Patrones de Puntos (`book/cap02/`):** centrografía, elipses SDE, cuadrantes e irregularidad MAUP, KDE de Diggle, Nadaraya–Watson, procesos de Poisson inhomogéneos (PPM), funciones de segundo orden ($R$, $ANN_k$, $G$, $F$, $K$, $g$), DBSCAN/HDBSCAN, regionalización multivariada, dinámica diurna/anual y cinco familias GLM puntuales.
3. **Capítulo 3 · Soporte II: Datos Areales (`book/cap03/`):** coropletas `mapclassify`, ciclo de vida normalizado sobre envolventes convexas del escudo nuboso frío (CCS), contraste COSP en cinco familias GLM (`775` celdas de $20\times 20\text{ km}$), matrices de pesos $W$, Moran, LISA con control FDR, regímenes/Chow/multinivel, `GWR`/`MGWR` y jerarquía autorregresiva (`SAR`, `SDM`, `CAR`/`ICAR`/`Leroux`/`BYM`) sobre `log_cov` y `mean_max_pp`.
4. **Capítulo 4 · Soporte III: Superficies Continuas (`book/cap04/`):** píxeles físicos de máxima intensidad $P_{\max}$ (`id_xmax`), interpoladores determinísticos (Voronoi, Delaunay, IDW), variografía (Matheron, Cressie–Hawkins, WLS, anisotropía, derivas offline), Kriging (KS, KO, KU) y Procesos Gaussianos exactos (8 núcleos, Cholesky, LML, ARD, equivalencia algebraica GP↔KO, torneo `NLPD`, `GPC` Laplace y `LGCP` sobre 775 celdas).
5. **Programa editorial (`book/programa_editorial/`):** ficha del manuscrito base y guía hacia cuatro artículos derivados Q1/Q2 sin solapamiento.

---

## Estructura del repositorio

```text
├── config/analysis.yaml                # Configuración central del pipeline de procesos puntuales
├── data/climatologia_mcs_2001_2020.parquet
├── src/point_patterns/                 # Paquete Python modular (Soporte I)
├── r_scripts/                          # Puentes estadísticos R (spatstat)
├── dashboard/
│   ├── data/                           # Artefactos JSON verificados (puntos, GLM, areal, surface)
│   ├── scripts/                        # Pipelines compute_surface_kriging.py, compute_surface_gp.py, etc.
│   ├── server/                         # API y servidor estático en Rust (Axum, puerto 3200)
│   └── web/                            # Interfaz interactiva React + TypeScript + Vite
├── book/
│   ├── _utils/                         # book_core.py, viz_point.py, viz_glm.py, viz_areal.py, viz_surface.py
│   ├── cap01/ .. cap04/                # 4 capítulos (33 páginas, 22 cuadernos pre-ejecutados)
│   ├── programa_editorial/             # Estrategia de publicación científica
│   └── references_book.bib             # Bibliografía verificada con DOI/URL
├── myst.yml                            # Configuración Jupyter Book 2 / MyST
├── scripts/
│   ├── build_jupyter_book.py           # Genera las 33 páginas y valida citas/@eq
│   └── execute_and_verify_book.py      # Ejecuta los 22 cuadernos y verifica estilo y paridad
└── tests/                              # Pruebas unitarias y E2E
```

---

## Reproducción local

### 1. Reconstruir y previsualizar el Jupyter Book

```powershell
# Activar entorno (ej. analisis-geoespacial)
C:\Users\eliel\miniconda3\envs\analisis-geoespacial\python.exe scripts\build_jupyter_book.py
C:\Users\eliel\miniconda3\envs\analisis-geoespacial\python.exe scripts\execute_and_verify_book.py
npx -y mystmd build --html
npx -y mystmd start
```

### 2. Ejecutar el dashboard operativo (`http://127.0.0.1:3200`)

```powershell
cd dashboard\web
npm install
npm run build
cd ..\server
cargo test
cargo build --release
.\target\release\mcs-dashboard-server.exe
```
