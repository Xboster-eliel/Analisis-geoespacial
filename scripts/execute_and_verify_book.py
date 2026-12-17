"""Ejecuta en sitio los 22 cuadernos del libro y verifica salidas, etiquetas, estilo y paridad."""
from __future__ import annotations

import os
from pathlib import Path
import re
import sys

import nbformat
from nbclient import NotebookClient

REPO_ROOT = Path(__file__).resolve().parents[1]
BOOK_ROOT = REPO_ROOT / "book"

NOTEBOOKS = [
    "cap01/02_catalogo_y_ciclo_vida.ipynb",
    "cap02/01_visualizacion_y_centrografia.ipynb",
    "cap02/02_csr_cuadrantes_kde_ppm.ipynb",
    "cap02/03_distancias_ripley_gf.ipynb",
    "cap02/04_densidad_dbscan_y_hdbscan.ipynb",
    "cap02/05_marcados_y_regionalizacion.ipynb",
    "cap02/06_marcas_y_dinamica_temporal.ipynb",
    "cap02/07_glm_gaussiano_y_logistico_puntual.ipynb",
    "cap02/08_glm_poisson_nb_zi_puntual.ipynb",
    "cap03/01_coropletas_y_ciclo_normalizado.ipynb",
    "cap03/02_glm_areales_gaussiano_logistico.ipynb",
    "cap03/03_glm_areales_conteo_y_cambio_soporte.ipynb",
    "cap03/04_pesos_w_y_gisa.ipynb",
    "cap03/05_lisa_y_clusteres_locales.ipynb",
    "cap03/06_regresion_ols_regimenes_multinivel.ipynb",
    "cap03/07_heterogeneidad_gwr_mgwr.ipynb",
    "cap03/08_dependencia_sar_sdm_car_bym.ipynb",
    "cap04/01_interpolacion_deterministica_y_pmax.ipynb",
    "cap04/02_variografia_estacionariedad_y_anisotropia.ipynb",
    "cap04/03_kriging_y_validacion_cruzada.ipynb",
    "cap04/04_procesos_gaussianos_fundamentos_y_kernels.ipynb",
    "cap04/05_gp_equivalencia_kriging_gpc_lgcp.ipynb",
]

STALE_TOKENS = [
    "42,450",
    "42450",
    "185.07",
    "0.9945",
    "-3,192.49",
    "-3192.49",
    "-2,113.20",
    "-2113.20",
    "0.9931",
    "0.9996",
    "0.9708",
    "0.5491",
    "0.9663",
    "-2,838.42",
    "-2838.42",
]


BANNED_STYLE_RE = re.compile(
    r"\b("
    r"dual|duales|dualidad|"
    r"se\s+auditan|audita|auditar|auditados|auditado|auditoría|"
    r"formal|formalmente|crucial|indispensable|masivo|masiva|masivamente|colosal|"
    r"inequívocamente|categórico|categórica|contundente|con\s+total\s+precisión|"
    r"ponen\s+de\s+manifiesto|hilo\s+conductor|hoja\s+de\s+ruta|"
    r"trazable|trazabilidad|drásticamente|dramáticos|dramáticas|"
    r"notablemente|sobresaliente|vertebrarán|compendio"
    r")\b",
    re.IGNORECASE,
)


def execute_and_verify(execute: bool = True) -> None:
    os.environ.pop("MPLBACKEND", None)
    summary: list[tuple[str, int, int, int]] = []

    for rel in NOTEBOOKS:
        nb_path = BOOK_ROOT / rel
        if not nb_path.is_file():
            raise FileNotFoundError(f"Cuaderno faltante: {nb_path}")
        nb = nbformat.read(nb_path, as_version=4)
        if execute:
            client = NotebookClient(
                nb,
                timeout=240,
                kernel_name="python3",
                resources={"metadata": {"path": str(nb_path.parent)}},
            )
            client.execute()
            nbformat.write(nb, nb_path)

        code_cells = [c for c in nb.cells if c.cell_type == "code"]
        html_count = 0
        png_count = 0

        for idx, cell in enumerate(code_cells):
            tags = cell.metadata.get("tags", [])
            if "hide-input" not in tags:
                raise AssertionError(f"{rel} celda {idx} carece de tag hide-input")
            if not cell.get("execution_count"):
                raise AssertionError(f"{rel} celda {idx} no ejecutada")
            for out in cell.get("outputs", []):
                if out.get("output_type") == "error":
                    raise RuntimeError(f"Error en {rel} celda {idx}: {out.get('evalue')}")
                data = out.get("data", {})
                if "text/html" in data:
                    html_count += 1
                if "image/png" in data:
                    png_count += 1

        if html_count == 0 or png_count == 0:
            raise AssertionError(f"{rel} salidas incompletas: html={html_count}, png={png_count}")

        summary.append((rel, len(code_cells), html_count, png_count))

    # Verificar ausencia de valores obsoletos y guiones largos (em-dash) en prosa
    all_docs = [
        BOOK_ROOT / "index.md",
        BOOK_ROOT / "cierre_y_referencias.md",
        *sorted(BOOK_ROOT.glob("cap*/index.md")),
        *sorted(BOOK_ROOT.glob("cap01/*.md")),
        *sorted(BOOK_ROOT.glob("programa_editorial/*.md")),
        *[BOOK_ROOT / n for n in NOTEBOOKS],
    ]
    seen = set()
    unique_docs = []
    for d in all_docs:
        rp = d.resolve()
        if rp not in seen:
            seen.add(rp)
            unique_docs.append(d)

    for doc in unique_docs:
        if doc.suffix == ".ipynb":
            nb_obj = nbformat.read(doc, as_version=4)
            prose = "\n".join(c.source for c in nb_obj.cells if c.cell_type == "markdown")
            txt = prose + "\n" + "\n".join(
                str(o.get("data", {}).get("text/html", ""))
                for c in nb_obj.cells
                if c.cell_type == "code"
                for o in c.get("outputs", [])
            )
        else:
            prose = doc.read_text(encoding="utf-8")
            txt = prose
        for tok in STALE_TOKENS:
            if tok == "0.9708" and doc.name == "02_variografia_estacionariedad_y_anisotropia.ipynb":
                # P4 variogram WLS R^2 in surface_kriging.json is legitimately 0.9708
                continue
            if tok in txt:
                raise AssertionError(f"Valor obsoleto '{tok}' encontrado en {doc}")
        if "—" in prose:
            raise AssertionError(f"Guión largo (em-dash '—') en prosa detectado en {doc}")
        m_ban = BANNED_STYLE_RE.search(prose)
        if m_ban:
            raise AssertionError(f"Expresión restringida '{m_ban.group(0)}' detectada en prosa de {doc}")
        html_out = "\n".join(
            str(o.get("data", {}).get("text/html", ""))
            for c in (nb_obj.cells if doc.suffix == ".ipynb" else [])
            if c.cell_type == "code"
            for o in c.get("outputs", [])
        )
        m_html = BANNED_STYLE_RE.search(html_out)
        if m_html:
            raise AssertionError(f"Expresión restringida '{m_html.group(0)}' detectada en salida HTML de {doc}")

    myst_yml_txt = (REPO_ROOT / "myst.yml").read_text(encoding="utf-8")
    if BANNED_STYLE_RE.search(myst_yml_txt):
        raise AssertionError("Expresión restringida detectada en myst.yml")
    if not (BOOK_ROOT / "assets" / "portada_mcs_colombia.jpg").is_file():
        raise AssertionError("Falta la portada book/assets/portada_mcs_colombia.jpg")
    if not (BOOK_ROOT / "assets" / "custom.css").is_file():
        raise AssertionError("Falta la hoja de estilo book/assets/custom.css")

    # Verificar paridad contra book_viz y CSV v14 de 04_results + nuevos módulos (mean_max_pp, HDBSCAN, temporal)
    if str(BOOK_ROOT) not in sys.path:
        sys.path.insert(0, str(BOOK_ROOT))
    import pandas as pd
    from _utils import book_viz as bv

    t_sar = bv.table_sar_car().set_index("Fase")
    t_glm_d = bv.table_glm_dual().set_index("Fase")
    t_moran = bv.table_areal_moran_lisa().set_index("Fase")
    t_het = bv.table_areal_heterogeneity().set_index("Fase")
    t_dual_r = bv.table_areal_dual_response_contrast().set_index("Fase")
    t_hd = bv.table_hdbscan_summary().set_index("Fase")

    assert float(t_sar.loc["P6.1", "AIC SDM"]) == -2393.23
    assert float(t_glm_d.loc["P6.1", "Poisson φ̂ (Env.)"]) == 274.35
    assert float(t_moran.loc["P6.1", "I de Moran (Queen)"]) == 0.9678
    assert float(t_het.loc["P6.1", "GWR R²_adj"]) == 0.9897
    assert float(t_dual_r.loc["P5", "I_SDM (pp)"]) == 0.0616
    assert int(t_hd.loc["P6.2", "Cl. (mcs=50)"]) == 8
    assert float(t_hd.loc["P6.2", "Ruido 50 (%)"]) == 54.4
    assert int(t_hd.loc["P6.2", "Cl. (mcs=100)"]) == 7
    assert float(t_hd.loc["P6.2", "Ruido 100 (%)"]) == 55.6

    # Verificar paridad Capítulo 4 (Kriging + Procesos Gaussianos)
    t_kr = bv.table_kriging_cv_all_phases().set_index("Fase")
    t_gp_eq = bv.table_gp_kriging_equivalence_and_tournament("P1")
    t_gpc = bv.table_gpc_and_lgcp_summary().set_index("Fase")
    assert float(t_kr.loc["P1", "RMSE OK"]) == 6.5389
    assert float(t_gpc.loc["P3", "GPC AUC"]) == 0.8578
    assert len(t_gp_eq) == 14
    gp_raw = bv.load_json("surface/surface_gp.json")
    for pid_gp in bv.PATTERNS:
        s_gp = gp_raw["patterns"][pid_gp]["summary"]
        assert float(s_gp["equiv_ok_max_diff"]) < 1e-6
        assert float(s_gp["lgcp_moran_gp"]) < float(s_gp["lgcp_moran_ppm"])

    v14_dir = Path(r"C:\Users\eliel\OneDrive\Documentos\Redalic (redaccion cientifica)\Papers\2026-mcs-dual-spatial-colombia-es\04_results")
    if v14_dir.is_dir():
        t1 = pd.read_csv(v14_dir / "table01_catalog_and_mask_geometry.csv")
        t_cat = bv.table_catalog_geometry()
        assert len(t1) == len(t_cat) == 7
        assert all(int(a) == int(b) for a, b in zip(t1["n_events"], t_cat["Eventos"]))

        t2 = pd.read_csv(v14_dir / "table02_point_pattern_summary.csv")
        t_fo = bv.table_point_first_order().set_index("Fase")
        t_so = bv.table_point_second_order().set_index("Fase")
        for idx, lbl in enumerate(bv.SHORT_1L):
            assert abs(float(t2.loc[idx, "std_distance_km"]) - float(t_fo.loc[lbl, "R_s (km)"])) < 1e-2
            assert abs(float(t2.loc[idx, "clark_evans_R"]) - float(t_so.loc[lbl, "R (Clark–Evans)"])) < 1e-3

        t3 = pd.read_csv(v14_dir / "table03_glm_point_vs_areal.csv")
        t_gp = bv.table_glm_point().set_index("Fase")
        for idx, lbl in enumerate(bv.SHORT_1L):
            assert abs(float(t3.loc[idx, "pt_ols_r2"]) - float(t_gp.loc[lbl, "OLS R²"])) < 1e-4
            assert abs(float(t3.loc[idx, "areal_poisson_disp"]) - float(t_glm_d.loc[lbl, "Poisson φ̂ (Env.)"])) < 1e-2
            assert abs(float(t3.loc[idx, "areal_vuong_zinb_nb"]) - float(t_glm_d.loc[lbl, "Vuong z (Env.)"])) < 1e-2

        t4 = pd.read_csv(v14_dir / "table04_areal_moran_lisa_regimes.csv")
        for idx, lbl in enumerate(bv.SHORT_1L):
            assert abs(float(t4.loc[idx, "moran_i_queen"]) - float(t_moran.loc[lbl, "I de Moran (Queen)"])) < 1e-4
            assert abs(float(t4.loc[idx, "gwr_r2_adj"]) - float(t_het.loc[lbl, "GWR R²_adj"])) < 1e-4

        t5 = pd.read_csv(v14_dir / "table05_sar_car_models.csv")
        for idx, lbl in enumerate(bv.SHORT_1L):
            assert abs(float(t5.loc[idx, "sdm_aic"]) - float(t_sar.loc[lbl, "AIC SDM"])) < 1e-2
            assert abs(float(t5.loc[idx, "bym_struct_pct"]) - float(t_sar.loc[lbl, "BYM (%)"])) < 1e-1

    tot_html = sum(r[2] for r in summary)
    tot_png = sum(r[3] for r in summary)
    print(f"EXECUTED & VERIFIED NOTEBOOKS: {len(summary)} (total HTML={tot_html}, total PNG={tot_png})")
    for rel, n_code, n_html, n_png in summary:
        print(f"  - {rel}: code={n_code}, html={n_html}, png={n_png}")
    print("PARITY & STALE CHECK: PASSED")


if __name__ == "__main__":
    execute_and_verify(execute="--verify-only" not in sys.argv)
