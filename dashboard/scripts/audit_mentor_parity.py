"""Deterministic auditor enforcing 1:1 curriculum parity with mentor slides #/10/00-57 & book 03_PointPattern."""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "dashboard" / "data"
WEB_SRC = REPO_ROOT / "dashboard" / "web" / "src"
MANIFEST_PATH = DATA_DIR / "mentor_parity_manifest.json"
REPORT_PATH = DATA_DIR / "mentor_parity_audit.json"


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _check_finite(obj: Any, path_str: str = "root") -> list[str]:
    errs: list[str] = []
    if isinstance(obj, float):
        if not math.isfinite(obj):
            errs.append(f"Non-finite float at {path_str}: {obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            errs.extend(_check_finite(v, f"{path_str}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            errs.extend(_check_finite(v, f"{path_str}[{i}]"))
    return errs


def main() -> int:
    manifest = _load_json(MANIFEST_PATH)
    req_datasets: list[str] = manifest["required_datasets"]
    checks: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # CHECK 1: Real Department Polygons (no "Subregión", no merged megapolygon)
    # ------------------------------------------------------------------
    ip = _load_json(DATA_DIR / "mentor" / "irregular_polygons.json")
    regions = ip.get("regions", [])
    labels = [str(r.get("department") or r.get("label") or "") for r in regions]
    areas = [float(r.get("area_km2", 0.0)) for r in regions]
    total_area = sum(areas)
    win_area = float(manifest["window_area_km2"])
    pct_diff = 100.0 * abs(total_area - win_area) / win_area

    missing_depts = [d for d in manifest["required_departments"] if d not in labels]
    subregion_leaks = [lbl for lbl in labels if re.search(r"Subregi[oó]n|^SR_\d+", lbl, re.I)]
    max_area = max(areas) if areas else 0.0
    dept_ds_missing = []
    for r in regions:
        cnts = r.get("counts", {})
        dens = r.get("densities", {})
        for ds in req_datasets:
            if ds not in cnts or ds not in dens:
                dept_ds_missing.append(f"{r.get('label')}:{ds}")

    c1_pass = (
        len(missing_depts) == 0
        and len(subregion_leaks) == 0
        and max_area <= float(manifest["max_single_department_area_km2"])
        and pct_diff <= float(manifest["area_tolerance_pct"])
        and len(dept_ds_missing) == 0
    )
    checks.append({
        "id": "CHECK_1_DEPARTMENTS_REAL",
        "passed": c1_pass,
        "details": {
            "n_polygons": len(regions),
            "total_area_km2": round(total_area, 2),
            "area_diff_pct": round(pct_diff, 4),
            "max_single_area_km2": round(max_area, 2),
            "missing_required_departments": missing_depts,
            "subregion_leaks": subregion_leaks,
            "dataset_coverage_gaps": dept_ds_missing[:10],
        },
    })

    # ------------------------------------------------------------------
    # CHECK 2: Exact Chapter Navigation Order 1:1 to #/10/00-57 & #/11/00-24
    # ------------------------------------------------------------------
    copy_src = (WEB_SRC / "content" / "chaptersCopy.ts").read_text(encoding="utf-8")
    nav_ids = re.findall(r'id:\s*"(inicio|cap(?:1[0-8]|[1-9])|cap20_(?:gauss|logit|pois|nb|zi))"', copy_src)
    expected_order = [c["id"] for c in manifest["ordered_chapters"]]
    nav_order = nav_ids[: len(expected_order)]
    c2_pass = nav_order == expected_order
    checks.append({
        "id": "CHECK_2_CHAPTER_ORDER_1_TO_1",
        "passed": c2_pass,
        "details": {"observed_nav_order": nav_order, "expected_nav_order": expected_order},
    })

    # ------------------------------------------------------------------
    # CHECK 3: Exact Block Sequence inside Chapters 1..10
    # ------------------------------------------------------------------
    chapter_files = {
        "cap1": WEB_SRC / "chapters" / "Chapter1FirstOrder.tsx",
        "cap2": WEB_SRC / "chapters" / "Chapter2DistanceCsr.tsx",
        "cap3": WEB_SRC / "chapters" / "Chapter3DensityClustering.tsx",
        "cap4": WEB_SRC / "chapters" / "Chapter4MarkedRegionalization.tsx",
        "cap5": WEB_SRC / "chapters" / "Chapter5MarkedTemporal.tsx",
        "cap6": WEB_SRC / "chapters" / "Chapter6GaussianGlm.tsx",
        "cap7": WEB_SRC / "chapters" / "Chapter7LogisticGlm.tsx",
        "cap8": WEB_SRC / "chapters" / "Chapter8PoissonGlm.tsx",
        "cap9": WEB_SRC / "chapters" / "Chapter9NegBinGlm.tsx",
        "cap10": WEB_SRC / "chapters" / "Chapter10ZeroInflatedGlm.tsx",
        "cap11": WEB_SRC / "chapters" / "Chapter11ArealChoropleth.tsx",
        "cap12": WEB_SRC / "chapters" / "Chapter12ArealWeightsGisa.tsx",
        "cap13": WEB_SRC / "chapters" / "Chapter13ArealLisa.tsx",
        "cap14": WEB_SRC / "chapters" / "Chapter14SpatialRegressionBase.tsx",
        "cap15": WEB_SRC / "chapters" / "Chapter15SpatialRegimesMultilevel.tsx",
        "cap16": WEB_SRC / "chapters" / "Chapter16GwrMgwr.tsx",
        "cap17": WEB_SRC / "chapters" / "Chapter17SarModels.tsx",
        "cap18": WEB_SRC / "chapters" / "Chapter18CarModels.tsx",
    }
    chapter_texts = {cid: p.read_text(encoding="utf-8") for cid, p in chapter_files.items()}
    missing_blocks = []
    out_of_order_blocks = []
    last_pos_by_ch: dict[str, int] = {cid: -1 for cid in chapter_files}

    for blk in manifest["ordered_blocks"]:
        cid = blk["chapter"]
        marker = blk["marker"]
        pos = chapter_texts[cid].find(marker)
        if pos < 0:
            missing_blocks.append(f"{cid} ({blk['slide']}): {marker}")
        else:
            if pos <= last_pos_by_ch[cid]:
                out_of_order_blocks.append(f"{cid} ({blk['slide']}): {marker}")
            last_pos_by_ch[cid] = pos

    # Ensure NN Bell Chart component is imported & rendered in Cap. 3
    bell_wired = "NearestNeighborBellChart" in chapter_texts["cap3"] and (WEB_SRC / "components" / "charts" / "NearestNeighborBellChart.tsx").exists()

    app_src = (WEB_SRC / "App.tsx").read_text(encoding="utf-8")
    cap20_wired = all(
        (f'activeChapter === "{cid}"' in app_src) and ('domain="areal"' in app_src)
        for cid in ["cap20_gauss", "cap20_logit", "cap20_pois", "cap20_nb", "cap20_zi"]
    )

    missing_extensions = []
    for ext in manifest.get("approved_extensions", []):
        cid = ext["chapter"]
        marker = ext["marker"]
        if chapter_texts[cid].find(marker) < 0:
            missing_extensions.append(f"{cid}: {marker}")

    c3_pass = (
        len(missing_blocks) == 0
        and len(out_of_order_blocks) == 0
        and bell_wired
        and cap20_wired
        and len(missing_extensions) == 0
    )
    checks.append({
        "id": "CHECK_3_BLOCK_SEQUENCE",
        "passed": c3_pass,
        "details": {
            "missing_blocks": missing_blocks,
            "out_of_order_blocks": out_of_order_blocks,
            "missing_extensions": missing_extensions,
            "nn_bell_chart_wired": bell_wired,
            "cap20_areal_glm_wired": cap20_wired,
        },
    })

    # ------------------------------------------------------------------
    # CHECK 4: Zero Out-of-Scope Methods in Active Chapters, Copy, Formulas & Interpretations
    # ------------------------------------------------------------------
    scope_files = [
        *chapter_files.values(),
        WEB_SRC / "chapters" / "HomeIntroView.tsx",
        WEB_SRC / "content" / "chaptersCopy.ts",
        WEB_SRC / "content" / "topicFormulas.ts",
        WEB_SRC / "content" / "interpretations.ts",
        WEB_SRC / "components" / "layout" / "TopNav.tsx",
    ]
    out_of_scope_hits = []
    for p in scope_files:
        txt = p.read_text(encoding="utf-8")
        for pat in manifest["forbidden_out_of_scope_patterns"]:
            m = re.search(pat, txt, flags=re.I)
            if m:
                out_of_scope_hits.append(f"{p.name}: matched /{pat}/ -> {m.group(0)!r}")

    c4_pass = len(out_of_scope_hits) == 0
    checks.append({
        "id": "CHECK_4_ZERO_OUT_OF_SCOPE",
        "passed": c4_pass,
        "details": {"hits": out_of_scope_hits},
    })

    # ------------------------------------------------------------------
    # CHECK 5: Parametric & Sensitivity Coverage (All 7 Datasets, All Axes)
    # ------------------------------------------------------------------
    fo = _load_json(DATA_DIR / "parametric" / "first_order_all.json")
    kde = _load_json(DATA_DIR / "kde_grids.json")
    dist = _load_json(DATA_DIR / "mentor" / "csr_ann_gf.json")
    dbscan = _load_json(DATA_DIR / "parametric" / "dbscan_parametric.json")
    reg = _load_json(DATA_DIR / "mentor" / "marked_clustering.json")
    glm_data = _load_json(DATA_DIR / "glm" / "glm_models.json")
    areal_glm_data = _load_json(DATA_DIR / "areal" / "areal_glm_models.json")
    areal_exp = _load_json(DATA_DIR / "areal" / "areal_exploratory.json")
    areal_het = _load_json(DATA_DIR / "areal" / "areal_heterogeneity.json")
    areal_dep = _load_json(DATA_DIR / "areal" / "areal_dependence.json")

    sens_gaps = []
    finite_errs = []
    for ds in req_datasets:
        if ds not in fo.get("datasets", {}):
            sens_gaps.append(f"first_order missing {ds}")
            continue
        ds_fo = fo["datasets"][ds]
        if len(ds_fo.get("temporal_shifts", [])) < 8:
            sens_gaps.append(f"temporal_shifts < 8 for {ds}")
        if len(ds_fo.get("weighted_shifts", [])) != 4:
            sens_gaps.append(f"weighted_shifts != 4 for {ds}")
        for h in [15, 25, 40, 60]:
            if f"{ds}_kde_diggle_h{h}" not in kde.get("layers", {}):
                sens_gaps.append(f"kde missing {ds}_kde_diggle_h{h}")
        for nw_sfx in ["nw_max_pp_h25", "nw_area_tb_h25", "nw_duration_h25"]:
            if f"{ds}_{nw_sfx}" not in kde.get("layers", {}):
                sens_gaps.append(f"nw missing {ds}_{nw_sfx}")
        for gk in ["qstat_2x2", "qstat_4x4", "qstat_6x6", "square_25km", "square_50km", "square_100km", "hex_25km", "hex_50km", "hex_75km"]:
            if not any(q.get("grid_type") == gk for q in ds_fo.get("quadrats_summary", [])):
                sens_gaps.append(f"quadrats missing {ds}:{gk}")
        csr_ds = dist.get("csr_comparison", {}).get("by_dataset", {}).get(ds, {})
        if not csr_ds.get("csr_w_sample_points") or not csr_ds.get("csr_alpha_sample_points"):
            sens_gaps.append(f"csr dual missing for {ds}")
        if not csr_ds.get("qstat_comparison", {}).get("qstat_4x4"):
            sens_gaps.append(f"qstat_comparison missing for {ds}")
        if "K" not in dist.get("second_order_curves", {}).get(ds, {}):
            sens_gaps.append(f"ripley K missing for {ds}")
        if len(dbscan.get("datasets", {}).get(ds, {}).get("stability_grid", [])) < 12:
            sens_gaps.append(f"dbscan stability grid missing for {ds}")
        reg_pat = reg.get("patterns", {}).get(ds, {})
        knn_s = reg_pat.get("regionalization", {}).get("knn_sensitivity", [])
        if sorted([x.get("k") for x in knn_s]) != [8, 15, 25]:
            sens_gaps.append(f"knn_sensitivity missing [8,15,25] for {ds}")
        if not reg_pat.get("kmeans_distortion_curve") or not reg_pat.get("kmeans_pca_points") or not reg_pat.get("kmeans_pca_by_k"):
            sens_gaps.append(f"kmeans dual PCA/silhouette missing for {ds}")
        glm_pat = glm_data.get("patterns", {}).get(ds, {})
        for fam in ["gaussian", "logistic", "poisson", "negbin", "zero_inflated"]:
            if fam not in glm_pat:
                sens_gaps.append(f"glm missing {ds}:{fam}")
        areal_glm_pat = areal_glm_data.get("patterns", {}).get(ds, {})
        for fam in ["gaussian", "logistic", "poisson", "negbin", "zero_inflated"]:
            if fam not in areal_glm_pat:
                sens_gaps.append(f"areal_glm missing {ds}:{fam}")
        if ds not in areal_exp.get("patterns", {}):
            sens_gaps.append(f"areal_exploratory missing {ds}")
        else:
            ch = areal_exp["patterns"][ds].get("choropleth", {})
            if not ch.get("mask_stats") or not ch.get("sample_masks"):
                sens_gaps.append(f"areal_exploratory missing mask_stats/sample_masks for {ds}")
            if "mask_cov_equiv" not in ch.get("supports", {}).get("grid", {}).get("variables", {}):
                sens_gaps.append(f"areal_exploratory missing mask_cov_equiv for {ds}")
            if not areal_exp["patterns"][ds].get("lisa", {}).get("distance_sensitivity"):
                sens_gaps.append(f"areal_exploratory missing distance_sensitivity for {ds}")
        if ds not in areal_het.get("patterns", {}):
            sens_gaps.append(f"areal_heterogeneity missing {ds}")
        elif "log_cov" not in areal_het["patterns"][ds].get("responses", {}):
            sens_gaps.append(f"areal_heterogeneity missing log_cov for {ds}")
        if ds not in areal_dep.get("patterns", {}):
            sens_gaps.append(f"areal_dependence missing {ds}")
        elif "log_cov" not in areal_dep["patterns"][ds].get("responses", {}):
            sens_gaps.append(f"areal_dependence missing log_cov for {ds}")

    finite_errs.extend(_check_finite(fo.get("centrography_all", []), "first_order.centrography_all"))
    finite_errs.extend(_check_finite(ip.get("regions", []), "irregular_polygons.regions"))
    finite_errs.extend(_check_finite(glm_data.get("all_datasets_summary", []), "glm.all_datasets_summary"))
    finite_errs.extend(_check_finite(areal_glm_data.get("all_datasets_summary", []), "areal_glm.all_datasets_summary"))
    finite_errs.extend(_check_finite(areal_exp.get("all_datasets_summary", []), "areal_exp.all_datasets_summary"))
    finite_errs.extend(_check_finite(areal_het.get("all_datasets_summary", []), "areal_het.all_datasets_summary"))
    finite_errs.extend(_check_finite(areal_dep.get("all_datasets_summary", []), "areal_dep.all_datasets_summary"))

    c5_pass = len(sens_gaps) == 0 and len(finite_errs) == 0
    checks.append({
        "id": "CHECK_5_SENSITIVITY_COVERAGE",
        "passed": c5_pass,
        "details": {"sensitivity_gaps": sens_gaps[:15], "non_finite_errors": finite_errs[:10]},
    })

    # ------------------------------------------------------------------
    # CHECK 6: Editorial Hygiene (Zero Internal Audit Jargon)
    # ------------------------------------------------------------------
    hygiene_pats = [
        r"\bFrente\s+[A-F]\b",
        r"audit_frente_f",
        r"\bpytest\b",
        r"\bSHA-256\b",
        r"\bPASS\b",
        r"\bFAIL\b",
        r"\bgate\b",
        r"\bT[1-4]-F\d",
        r"\bD0[1-9]\b|\bD1[0-6]\b",
        r"\bM[1-6]\b",
        r"\bR6\b",
    ]
    hygiene_hits = []
    for p in scope_files:
        txt = p.read_text(encoding="utf-8")
        for pat in hygiene_pats:
            m = re.search(pat, txt)
            if m:
                hygiene_hits.append(f"{p.name}: matched /{pat}/ -> {m.group(0)!r}")

    c6_pass = len(hygiene_hits) == 0
    checks.append({
        "id": "CHECK_6_EDITORIAL_HYGIENE",
        "passed": c6_pass,
        "details": {"hits": hygiene_hits},
    })

    # ------------------------------------------------------------------
    # CHECK 7: Pedagogy, Complete Formula Legends & Worked Examples
    # ------------------------------------------------------------------
    math_block_src = (WEB_SRC / "components" / "common" / "MathBlock.tsx").read_text(encoding="utf-8")
    worked_path = WEB_SRC / "content" / "workedExamples.ts"
    worked_src = worked_path.read_text(encoding="utf-8") if worked_path.exists() else ""
    formulas_src = (WEB_SRC / "content" / "topicFormulas.ts").read_text(encoding="utf-8")

    ped_gaps = []
    if "workedExample" not in math_block_src:
        ped_gaps.append("MathBlock.tsx missing workedExample support")
    for fn_name in [
        "buildCap1Examples",
        "buildCap2Examples",
        "buildCap3Examples",
        "buildCap4Examples",
        "buildCap5Examples",
        "buildCap6Examples",
        "buildCap7Examples",
        "buildCap8Examples",
        "buildCap9Examples",
        "buildCap10Examples",
        "buildCap11Examples",
        "buildCap12Examples",
        "buildCap13Examples",
        "buildCap14Examples",
        "buildCap15Examples",
        "buildCap16Examples",
        "buildCap17Examples",
        "buildCap18Examples",
        "buildCap20GaussExamples",
        "buildCap20LogitExamples",
        "buildCap20PoisExamples",
        "buildCap20NbExamples",
        "buildCap20ZiExamples",
    ]:
        if fn_name not in worked_src:
            ped_gaps.append(f"workedExamples.ts missing {fn_name}")
    for cid, ctxt in chapter_texts.items():
        if "workedExample=" not in ctxt:
            ped_gaps.append(f"{cid} not passing workedExample to MathBlock")
    for req_sym in ["cap1_shifts", "cap2_nadaraya", "s_O^2", "\\bar{O}", "E_k", "|A_k \\\\cap W|"]:
        if req_sym not in formulas_src:
            ped_gaps.append(f"topicFormulas.ts missing required key/symbol {req_sym}")

    c7_pass = len(ped_gaps) == 0
    checks.append({
        "id": "CHECK_7_PEDAGOGY_AND_EXAMPLES",
        "passed": c7_pass,
        "details": {"gaps": ped_gaps},
    })

    # ------------------------------------------------------------------
    # CHECK 8: Zero Point/Centroid/Invented-Method Leakage in Tema 2
    # ------------------------------------------------------------------
    tema2_files = [
        WEB_SRC / "chapters" / "Chapter11ArealChoropleth.tsx",
        WEB_SRC / "chapters" / "Chapter12ArealWeightsGisa.tsx",
        WEB_SRC / "chapters" / "Chapter13ArealLisa.tsx",
        WEB_SRC / "chapters" / "Chapter14SpatialRegressionBase.tsx",
        WEB_SRC / "chapters" / "Chapter15SpatialRegimesMultilevel.tsx",
        WEB_SRC / "chapters" / "Chapter16GwrMgwr.tsx",
        WEB_SRC / "chapters" / "Chapter17SarModels.tsx",
        WEB_SRC / "chapters" / "Chapter18CarModels.tsx",
        WEB_SRC / "components" / "charts" / "ArealCharts.tsx",
        WEB_SRC / "components" / "methodology" / "ArealMethodologyLabs.tsx",
    ]
    tema2_leaks = []
    leak_pat = re.compile(
        r"\b(puntos?|puntual(es)?|centroides?|cartogram|mask_audit|geary|getis|gi_star|gi_z|G_Local|puntos calientes)\b",
        flags=re.I,
    )
    for p in tema2_files:
        txt = p.read_text(encoding="utf-8")
        for m in leak_pat.finditer(txt):
            tema2_leaks.append(f"{p.name}: {m.group(0)!r}")

    for label_j, raw_j in [
        ("areal_glm_models.json", json.dumps(areal_glm_data, ensure_ascii=False)),
        ("areal_exploratory.json", json.dumps(areal_exp, ensure_ascii=False)),
        ("areal_heterogeneity.json", json.dumps(areal_het, ensure_ascii=False)),
        ("areal_dependence.json", json.dumps(areal_dep, ensure_ascii=False)),
    ]:
        for bad_k in ["mask_audit", "centroid", "geary", "getis_g", "gi_z", "gi_p", "gi_cat", "cartogram"]:
            if bad_k in raw_j:
                tema2_leaks.append(f"{label_j}: contains {bad_k}")
        if label_j == "areal_glm_models.json":
            for m in leak_pat.finditer(raw_j):
                tema2_leaks.append(f"{label_j}: {m.group(0)!r}")

    # Also verify cap20_* sections in copy, formulas, interpretations & workedExamples contain zero point leaks
    cap20_slices = [
        ("chaptersCopy.ts(cap20)", copy_src[copy_src.find("cap20_gauss:"): copy_src.find("\n  cap12:")]),
        ("topicFormulas.ts(cap20)", formulas_src[formulas_src.find("cap20_ols:"): formulas_src.find("\n  cap12_weights_moran:")]),
        (
            "interpretations.ts(cap20)",
            (WEB_SRC / "content" / "interpretations.ts")
            .read_text(encoding="utf-8")
            .split("export function buildCap20GaussInterpretations")[1]
            .split("export function buildCap11Interpretations")[0],
        ),
        (
            "workedExamples.ts(cap20)",
            worked_src.split("export function buildCap20GaussExamples")[1].split("export function buildCap11Examples")[0],
        ),
    ]
    for slabel, stxt in cap20_slices:
        for m in leak_pat.finditer(stxt):
            tema2_leaks.append(f"{slabel}: {m.group(0)!r}")

    c8_pass = len(tema2_leaks) == 0
    checks.append({
        "id": "CHECK_8_TEMA2_PURE_POLYGON",
        "passed": c8_pass,
        "details": {"leaks": tema2_leaks[:20]},
    })

    # ------------------------------------------------------------------
    # CHECK 9: Mathematical Invariants across Areal Datasets
    # ------------------------------------------------------------------
    math_errs = []
    for ds in req_datasets:
        lisa_q = areal_exp["patterns"][ds]["lisa"]["supports"]["grid"]["by_weight"]["queen"]
        max_z = max(abs(x) for x in lisa_q["z"])
        max_wz = max(abs(x) for x in lisa_q["wz"])
        if max_wz > max_z + 1e-6:
            math_errs.append(f"{ds}: row-std lag violated |wz|={max_wz:.3f} > |z|={max_z:.3f}")
        het_r = areal_het["patterns"][ds]["responses"]["log_cov"]
        cn = het_r["cap14_ols"]["fit"].get("cond_number", 0.0)
        if cn <= 1.0:
            math_errs.append(f"{ds}: cap14 cond_number invalid ({cn})")
        ladder = het_r["cap15_regimes_multilevel"]["ladder"]
        if len(ladder) != 6 or any(abs(m.get("moran_resid", 0.0)) < 1e-6 for m in ladder):
            math_errs.append(f"{ds}: cap15 ladder length or zero moran_resid")
        dep_r = areal_dep["patterns"][ds]["responses"]["log_cov"]
        sar_keys = [m["key"] for m in dep_r["cap17_sar"]["tournament"]]
        if len(sar_keys) != 8 or "GNS" not in sar_keys:
            math_errs.append(f"{ds}: cap17 tournament expected 8 models incl GNS, got {sar_keys}")
        car_r = dep_r["cap18_car"]
        if not car_r.get("moran_sequence") or not car_r.get("resid_boxplots_by_macro", {}).get("iid"):
            math_errs.append(f"{ds}: cap18 missing moran_sequence or resid_boxplots_by_macro")

        aglm_pat = areal_glm_data["patterns"][ds]
        for tkey in ["alta_recurrencia", "presencia_extrema", "escala_evento"]:
            auc_v = aglm_pat["logistic"]["targets"][tkey]["model_summary"]["auc_roc"]
            if not (0.5 <= auc_v <= 1.0):
                math_errs.append(f"{ds}: areal_glm logistic {tkey} invalid auc={auc_v}")
        p_disp = aglm_pat["poisson"]["regimes"]["total"]["primary_summary"]["pearson_dispersion"]
        p_aic = aglm_pat["poisson"]["regimes"]["total"]["primary_summary"]["aic"]
        nb_aic = aglm_pat["negbin"]["regimes"]["total"]["summary"]["aic"]
        if p_disp <= 1.0 or nb_aic >= p_aic:
            math_errs.append(f"{ds}: areal_glm expected disp>1 & nb_aic<p_aic, got disp={p_disp}, pois_aic={p_aic}, nb_aic={nb_aic}")
        for zreg in ["extremos_p90", "total"]:
            oz = aglm_pat["zero_inflated"]["regimes"][zreg]["summary"]["obs_zeros"]
            if oz <= 0:
                math_errs.append(f"{ds}: areal_glm zero_inflated {zreg} expected obs_zeros>0, got {oz}")

    c9_pass = len(math_errs) == 0
    checks.append({
        "id": "CHECK_9_MATH_INVARIANTS",
        "passed": c9_pass,
        "details": {"errors": math_errs[:15]},
    })

    # ------------------------------------------------------------------
    # CHECK 10: 100% "Interpretación detallada" Table Column Coverage
    # ------------------------------------------------------------------
    table_files = [WEB_SRC / "chapters" / "HomeIntroView.tsx", *chapter_files.values()]
    interp_gaps = []
    for p in table_files:
        txt = p.read_text(encoding="utf-8")
        if "<DataTable" in txt and "Interpretación detallada" not in txt:
            interp_gaps.append(f"{p.name}: missing Interpretación detallada column")

    c10_pass = len(interp_gaps) == 0
    checks.append({
        "id": "CHECK_10_TABLE_INTERPRETATIONS",
        "passed": c10_pass,
        "details": {"gaps": interp_gaps},
    })

    # ------------------------------------------------------------------
    # CHECK 11: Legend, Colorbar & Axis Helpers Across Chart Components
    # ------------------------------------------------------------------
    charts_dir = WEB_SRC / "components" / "charts"
    vis_gaps = []
    map_src = (charts_dir / "SpatialMapCanvas.tsx").read_text(encoding="utf-8")
    if "map-colorbar-panel" not in map_src:
        vis_gaps.append("SpatialMapCanvas.tsx missing map-colorbar-panel")
    if not (charts_dir / "chartAxisHelpers.ts").exists():
        vis_gaps.append("chartAxisHelpers.ts missing")
    for ch_name in ["ArealCharts.tsx", "GlmCharts.tsx", "KMeansDualCharts.tsx", "DendrogramChart.tsx", "ElbowSilhouetteChart.tsx", "NearestNeighborBellChart.tsx", "JointMarginalPlot.tsx", "ClusterBoxplot.tsx"]:
        c_txt = (charts_dir / ch_name).read_text(encoding="utf-8")
        if "chart-legend-row" not in c_txt:
            vis_gaps.append(f"{ch_name} missing chart-legend-row")

    c11_pass = len(vis_gaps) == 0
    checks.append({
        "id": "CHECK_11_LEGEND_COLORBAR_COVERAGE",
        "passed": c11_pass,
        "details": {"gaps": vis_gaps},
    })

    # ------------------------------------------------------------------
    # CHECK 12: Zero Forbidden Audit Tokens in Content & Chapters
    # ------------------------------------------------------------------
    all_copy_paths = [*(WEB_SRC / "content").glob("*.ts"), *chapter_files.values(), WEB_SRC / "chapters" / "HomeIntroView.tsx"]
    t12_hits = []
    for p in all_copy_paths:
        txt = p.read_text(encoding="utf-8")
        for pat in hygiene_pats:
            m = re.search(pat, txt)
            if m:
                t12_hits.append(f"{p.name}: {m.group(0)!r}")

    c12_pass = len(t12_hits) == 0
    checks.append({
        "id": "CHECK_12_CONTENT_HYGIENE",
        "passed": c12_pass,
        "details": {"hits": t12_hits},
    })

    all_passed = all(c["passed"] for c in checks)
    report = {
        "status": "PASS" if all_passed else "FAIL",
        "n_checks": len(checks),
        "n_passed": sum(1 for c in checks if c["passed"]),
        "checks": checks,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    for c in checks:
        mark = "OK" if c["passed"] else "FAIL"
        print(f"[{mark}] {c['id']} -> {c['details']}")
    print(f"\nOverall parity audit: {report['status']} ({report['n_passed']}/{report['n_checks']})")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
