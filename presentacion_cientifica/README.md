# Paquete Reproducible — Presentación Científica MCS Colombia (2001–2020)

**Autor:** M.Sc. (c) Eliel de Jesús Segura Pérez — Análisis Geoespacial, Universidad Nacional de Colombia  
**Alcance:** Presentación científica autónoma de 55 diapositivas y 10 entregables sincronizados con la suite operativa del dashboard (`http://127.0.0.1:3200`) sobre 11,531 trayectorias y 108,484 pasos horarios del catálogo ATRACKCS (2001–2020) en `EPSG:9377` (`|W| = 296,021.12 km²`).

---

## 1. Inventario de los 10 entregables

| # | Ruta relativa en `presentacion_cientifica/` | Descripción |
| :---: | :--- | :--- |
| 1 | `Presentacion_Cientifica_MCS_Colombia_2001_2020.pptx` | Presentación panorámica 16:9 editable de 55 diapositivas con figuras, tablas, ecuaciones y notas de exposición en las 55 láminas. |
| 2 | `Presentacion_Cientifica_MCS_Colombia_2001_2020.pdf` | Exportación PDF nativa generada mediante Microsoft PowerPoint 16.0 COM. |
| 3 | `Guion_Completo_Exposicion.md` | Guion oral estructurado (transición, explicación de figuras/tablas, limitaciones y preguntas del jurado) sincronizado 1:1 con las 55 diapositivas. |
| 4 | `figuras/` | 38 pares reproducibles (`38 × .png` a 300 DPI + `38 × .pdf` vectoriales, incluyendo 4 láminas matemáticas `eq_plate_01..04`). |
| 5 | `tablas/` | 20 tablas `.csv` (UTF-8 con BOM) + libro consolidado `Tablas_Consolidadas_Datos_Originales.xlsx`. |
| 6 | `codigo/` | Pipeline Python autónomo con rutas relativas: `data_loader.py`, `figs_part1_concept_points_glm.py`, `figs_part2_areal_surface.py`, `figs_part3_equations.py`, `01_generate_figures.py`, `02_export_tables_and_traceability.py`, `slide_specs.py`, `03_build_pptx_and_script.py`, `04_export_pdf_and_visual_qa.py` y `run_all.py`. |
| 7 | `bibliografia/` | 57 referencias verificadas desde `book/references_book.bib` en formato APA 7 (`referencias_apa7.md`) y BibTeX (`referencias_presentacion.bib`). |
| 8 | `Matriz_Trazabilidad_Dashboard_PPTX.xlsx` | Matriz de auditoría en 4 hojas (Módulos y Resultados → Diapositivas, Cobertura 33 Rutas API, Cobertura 38 Figuras + 20 Tablas, Exclusiones Declaradas). |
| 9 | `Informe_Auditoria_Tecnica_Cientifica.md` | Informe de auditoría numérica (`7/7`), geométrica (`oob=0`), de completitud (`28` módulos / `33` rutas API) e inspección visual en dos pases. |
| 10 | `README.md` | Guía de reproducción y estructura del paquete (este archivo). |

---

## 2. Requisitos previos

- **Python 3.12+** con `numpy`, `pandas`, `matplotlib`, `scipy`, `pillow`, `python-pptx`, `openpyxl` (o gestor `uv` disponible en el sistema para resolver dependencias de Office automáticamente).
- **Entorno origen del repositorio:** datos verificados presentes en `dashboard/data/`, `outputs/part_01/tables/sensitivity_matrix.csv` y `book/references_book.bib`.
- **Opcional para exportación PDF y renders QA (`--phase render`):** Microsoft PowerPoint instalado en Windows (`pywin32` / `win32com.client`) y `pdftoppm` (Poppler) en `PATH`.

---

## 3. Instrucciones de reproducción

Desde la raíz del repositorio (`Analisis geoespacial`):

### Reproducción completa (figuras + tablas + PPTX + guion + auditoría + PDF/renders)
```powershell
python presentacion_cientifica/codigo/run_all.py
```

### Reproducción sin renderizado COM/PDF (entornos headless o sin PowerPoint)
```powershell
python presentacion_cientifica/codigo/run_all.py --skip-render
```

### Ejecución paso a paso
```powershell
# 1. Regenerar las 38 figuras (.png 300 DPI + .pdf)
python presentacion_cientifica/codigo/01_generate_figures.py

# 2. Exportar las 20 tablas CSV, el libro Excel consolidado, bibliografía y matriz de trazabilidad
uv run --with openpyxl --with pandas python presentacion_cientifica/codigo/02_export_tables_and_traceability.py

# 3. Construir la presentación PPTX (55 láminas) y Guion_Completo_Exposicion.md
uv run --with python-pptx --with pillow --with pandas --with numpy python presentacion_cientifica/codigo/03_build_pptx_and_script.py

# 4. Auditar PPTX (límites, notas 55/55 y paridad numérica 7/7) y renderizar PDF/PNGs
uv run --with python-pptx --with openpyxl --with pillow --with pandas --with numpy python presentacion_cientifica/codigo/04_export_pdf_and_visual_qa.py --phase check
python presentacion_cientifica/codigo/04_export_pdf_and_visual_qa.py --phase render
```
