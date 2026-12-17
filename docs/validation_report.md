# Reporte de Validación y Control de Calidad — ATRACKCS Ampliado (Parte 1)

## 1. Resumen ejecutivo e integridad criptográfica

- **Archivo original auditado**: `data/climatologia_mcs_2001_2020.parquet` (conservado intacto, sin escritura ni duplicación).
- **Huella SHA-256 verificada**: `d51a7085b2741e04177f54d30b858132881a3130383add2e7804a2146dff828e` (`42,116,969` bytes).
- **Totales globales verificados**: `108,484` observaciones horarias distribuidas en `25` columnas originales, `11,531` trayectorias únicas (`track_id`) y `258` archivos fuente de lote (`source_file`) entre `2001-01-01 22:00:00 UTC` y `2020-12-25 18:00:00 UTC`.
- **Artefactos generados**: `data/interim/mcs_qc.parquet` (`108,484` filas × `52` columnas incluyendo todas las banderas `qc_*`) y `data/interim/raw_checksum_manifest.json`.

---

## 2. Registro de observaciones por estado de validación

### 2.1. Observaciones aceptadas

Se aceptan íntegramente en el conjunto primario (`qc_accepted_primary = True`) las **`108,484` observaciones (`100.00 %`)** del registro original (`11,531` trayectorias completas), tras comprobar:
- **`0`** duplicados de identificador `polygon_id` (`qc_duplicate_polygon_id = 0`).
- **`0`** duplicados por par sistema-instante `(track_id, time)` (`qc_duplicate_track_time = 0`).
- **`0`** estampas temporales inválidas o no analizables (`qc_invalid_time = 0`).
- **`0`** geometrías WKT inválidas o vacías en `geometry` y `centroids` (`qc_invalid_wkt = 0`).
- **`0`** coordenadas fuera de rangos geográficos válidos (`lon` $\in [-77.55^\circ, -73.35^\circ]$, `lat` $\in [4.05^\circ, 9.35^\circ]$, `qc_invalid_coords = 0`).
- **`0`** trayectorias que crucen entre los `258` lotes `source_file`.
- **`0`** discrepancias relativas $> 10^{-4}$ en `volumen_mean_pp` respecto a `area_tb * mean_pp * 1000` (`qc_vol_mean_mismatch = 0`).

### 2.2. Observaciones corregidas

Siguiendo la política no destructiva del estudio, **no se alteró ni sobrescribió ningún valor del archivo fuente** (`0` mutaciones en crudo). Todas las adaptaciones se realizaron mediante columnas derivadas trazables:
- Proyección geodésica de los `108,484` centroides desde `EPSG:4326` a coordenadas métricas en kilómetros (`x_km`, `y_km`) en `EPSG:9377` (distorsión lineal máxima `0.2506 %` y areal máxima `0.5019 %`).
- Conversión temporal documentada de `time_utc` a hora legal colombiana `time_local` (`UTC-5`), con desfase máximo respecto a la hora solar local de `10.6 minutos`.
- Construcción de la ventana de observación $W$ (`data/processed/window_w.gpkg`) ajustada al dominio efectivo $[-77.65^\circ, -73.25^\circ] \times [3.95^\circ, 9.45^\circ]$ con margen numérico de `1e-4°` para absorber el redondeo de coma flotante `float32` detectado en las esquinas (`-77.6500015°`, `3.9499998°`), garantizando `100 %` de inclusión de centroides sin emplear una envolvente convexa ciega.

### 2.3. Observaciones excluidas

En el nivel primario (`qc_accepted_primary`) se excluyen **`0` observaciones** del archivo maestro `mcs_qc.parquet`. Para análisis específicos que requieren variables físicas o cinemáticas estrictas, se documentan exclusiones condicionadas en módulos especializados y en la matriz de sensibilidad (Ejes 6, 7 y 8):
- **`tb_overshoot == False` (`1` observación)**: excluida únicamente del análisis bivariado entre tipos (`Kcross`/`Lcross`), ya que una clase con $n = 1$ impide estimación estadística no degenerada.
- **`qc_zero_precip` (`108` observaciones con `max_pp = 0.0 mm/h`)** y **`qc_kinematic_nan` (`174` pasos no iniciales con cinemática `NaN` en `26` trayectorias)**: conservadas en `P1`–`P4` para no sesgar el conteo de sistemas (`11,531`), y evaluadas mediante subconjunto de sensibilidad estricta (`qc_missing_strict`) en `sensitivity_matrix.csv`.

### 2.4. Observaciones pendientes de verificación

Se registran explícitamente como **pendientes de verificación física en origen** (conservadas con banderas `qc_*` para análisis de sensibilidad, sin alteración automática):

| Anomalía / Condición verificada | Bandera en `mcs_qc.parquet` | Conteo exacto (filas) | Trayectorias / Porcentaje | Diagnóstico y manejo en Parte 1 |
|---|---|---:|---:|---|
| Cinemática `NaN` tras el primer paso (`distance_c`, `direction`, `u`, `v`) | `qc_kinematic_nan` | `174` | `26` trayectorias (`0.16 %`) | Primer paso (`11,531`) es `NaN` por definición; estas `26` trayectorias (`200` filas completas) carecen de vector cinemático en su ciclo íntegro (`total_distance = 0`). |
| Desplazamiento nulo entre pasos sucesivos (`distance_c = 0`) | `qc_zero_disp` | `18` | `0.017 %` | Provoca `18` valores adicionales de `NaN` en `direction`, `u`, `v` (`11,723` vs. `11,705` en `distance_c`). |
| Fracción de lluvia intensa $> 1.0$ (`hvy_prec_frac` hasta `1.3038`) | `qc_hvy_frac_gt1` | `10` | `0.009 %` | Inconsistencia numérica menor en origen; excluida en particiones `P5` de `hvy_prec_frac` y evaluada en sensibilidad QC. |
| Discrepancia en `volumen_max_pp` vs. `area_tb * max_pp * 1000` ($> 10^{-4}$) | `qc_vol_max_mismatch` | `397` | `0.366 %` | Se conserva el valor original con bandera y se evalúa su impacto en análisis de marcas y sensibilidad. |
| Pasos con precipitación nula (`max_pp <= 0.0 mm/h`) | `qc_zero_precip` | `108` | `0.100 %` | Conservadas en `P1`–`P4`; tratadas en análisis log-transformados mediante desplazamiento o sensibilidad. |
| Empates de píxel máximo delimitados por `|` en `id_xmax` | `qc_id_xmax_tie` | `630` | `0.581 %` | Coincide con `n_xmax_pixels > 1`; analizado sintácticamente sin pérdida de registros. |
| Diferencia entre `centroids` y `geometry.centroid` ($> 10^{-4\circ}$) | `qc_centroid_differs_from_geom` | `107,648` | `99.23 %` | Desfase mediano `0.102°` (máx. `2.111°`) por ponderación/discretización de grilla en ATRACKCS; se adopta el campo `centroids` oficial del rastreador. |
| Redundancia `mean_pp_above_rate == mean_pp` | *(verificada en manifiesto)* | `108,484` | `100.00 %` | Idénticas bit a bit; se descarta `mean_pp_above_rate` como marca independiente redundante. |
| Contactos de borde de máscara con el dominio $W$ | `qc_edge_contact_*` | `71,437` | `65.85 %` (`W: 42,747`; `N: 23,914`; `E: 20,404`; `S: 17,990`) | Alta frecuencia de escudos extendiéndose más allá de $[-77.65, -73.25] \times [3.95, 9.45]$; propagada a `border_truncated` y `censoring_*`. |
| Censura por inicio/fin de lote `source_file` (`258` lotes) o serie | `qc_batch_censored` | `538` | `0.496 %` | Registrada explícitamente en `P1`, `P2` y `P3`; se evalúa exclusión en eje de sensibilidad de trayectorias censuradas. |
| Brechas temporales en el registro (`2001–2020`) | *(auditoría temporal)* | `117` brechas $\ge 5$ días (`94` brechas $\ge 120\ \text{h}$) | `2001–2020` | Exposición temporal desigual corregida mediante `exposure_summary.parquet` (`valid_timesteps`). |

---

## 3. Reconciliación con los subconjuntos derivados (`data/processed/`)

| Subconjunto | Archivo Parquet | Filas | Trayectorias únicas | Regla determinística aplicada |
|---|---|---:|---:|---|
| `P1` — Iniciación observada | `data/processed/p1_initiation.parquet` | `11,531` | `11,531` | Primer instante cronológico (`time_utc` asc, `polygon_id` asc) por `track_id` |
| `P2` — Disipación observada | `data/processed/p2_dissipation.parquet` | `11,531` | `11,531` | Último instante cronológico por `track_id` |
| `P3` — Máximo físico (`max_pp`) | `data/processed/p3_max_attr.parquet` | `11,531` | `11,531` | Máximo `max_pp` desc, desempate `time_utc` asc, `area_tb` desc, `polygon_id` asc |
| `P4` — Ocupación temporal | `data/processed/p4_occupation.parquet` | `108,484` | `11,531` | La totalidad de registros aceptados manteniendo `track_id` para control de pseudorreplicación |
| `P5` — Subconjuntos marcados | `data/processed/p5_subsets.parquet` | `57` | Estratificación | Regímenes físicos (`pp_10rate`, `hvy_prec_frac`) y cuantiles (`Q25`–`P90`) sin particionar por coordenadas |
