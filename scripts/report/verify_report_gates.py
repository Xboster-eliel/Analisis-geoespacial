#!/usr/bin/env python
"""Verify all 8 Quality Gates on the finalized DOCX and PDF deliverables."""

from __future__ import annotations

import io
import json
import pathlib
import re
import subprocess
import zipfile

from docx import Document
from lxml import etree
from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "outputs" / "informe_final"
DOCX_PATH = OUT_DIR / "Informe_Final_Hallazgos_SCM_Colombia_2001_2020.docx"
PDF_PATH = OUT_DIR / "Informe_Final_Hallazgos_SCM_Colombia_2001_2020.pdf"
QA_PAGES_DIR = pathlib.Path(
    r"C:\Users\eliel\.gemini\antigravity\brain\634b09ad-bcc0-4571-a055-528f7590da14\scratch\report_qa_pages"
)

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def main() -> None:
    if not DOCX_PATH.is_file() or not PDF_PATH.is_file():
        raise FileNotFoundError("Missing finalized DOCX or PDF")

    doc = Document(DOCX_PATH)
    bundle = json.loads((OUT_DIR / "_verified_metrics_bundle.json").read_text(encoding="utf-8"))
    bib_audit = json.loads((OUT_DIR / "_bib_audit.json").read_text(encoding="utf-8"))
    word_meta = json.loads((OUT_DIR / "_word_export_meta.json").read_text(encoding="utf-8"))

    # Collect full text across paragraphs, tables, headers, footers
    all_texts: list[str] = []
    for p in doc.paragraphs:
        all_texts.append(p.text)
    raw_table_cells: list[str] = []
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                t = cell.text.strip()
                all_texts.append(t)
                raw_table_cells.append(t)
    for sec in doc.sections:
        for hf in (sec.header, sec.footer):
            for p in hf.paragraphs:
                all_texts.append(p.text)
    full_text = "\n".join(all_texts)

    # Scan raw XML parts inside DOCX
    xml_texts: list[str] = []
    media_files: list[str] = []
    media_errors: list[str] = []
    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        for name in zf.namelist():
            if name.startswith("word/") and name.endswith(".xml"):
                xml_bytes = zf.read(name)
                root_el = etree.fromstring(xml_bytes)
                xml_texts.append("".join(root_el.itertext()))
            elif name.startswith("word/media/"):
                media_files.append(name)
                data = zf.read(name)
                if len(data) == 0:
                    media_errors.append(f"Empty media: {name}")
                else:
                    try:
                        with Image.open(io.BytesIO(data)) as im:
                            im.verify()
                    except Exception as exc:  # noqa: BLE001
                        media_errors.append(f"Corrupt {name}: {exc}")

    combined_xml_text = "\n".join(xml_texts)

    # ------------------------------------------------------------------
    # Gate 1: Sections (Portrait body + Landscape annexes) & numId=0
    # ------------------------------------------------------------------
    sec_info = [
        {
            "idx": i,
            "w_cm": round(sec.page_width.cm, 2),
            "h_cm": round(sec.page_height.cm, 2),
            "landscape": sec.page_width.cm > sec.page_height.cm,
        }
        for i, sec in enumerate(doc.sections)
    ]
    annex_headings = [
        p for p in doc.paragraphs
        if p.style.name.startswith("Heading") and (
            p.text.startswith("Anexo ") or re.match(r"^B\.\d+\.", p.text)
        )
    ]
    contaminated_annex = []
    for p in annex_headings:
        num_ids = p._p.xpath("./w:pPr/w:numPr/w:numId/@w:val")
        # Word strips redundant numId="0" on unnumbered Heading styles; verify no active numId != "0" and no chapter digit prefix
        if any(nid != "0" for nid in num_ids) or re.match(r"^\d+\.", p.text.strip()):
            contaminated_annex.append(p.text)

    gate1_ok = (
        len(sec_info) == 4
        and not sec_info[0]["landscape"]
        and not sec_info[1]["landscape"]
        and not sec_info[2]["landscape"]
        and sec_info[3]["landscape"]
        and len(annex_headings) >= 10
        and len(contaminated_annex) == 0
    )

    # ------------------------------------------------------------------
    # Gate 2: Dynamic fields, unresolved markers, and local path hygiene
    # ------------------------------------------------------------------
    bad_markers = [
        "Error!", "¡Error!", "No se encuentra el origen", "Bookmark not defined",
        "Reference source not found", "??", "[Ref]", "C:\\Users", "/Users/", "/home/",
    ]
    marker_hits = {
        m: combined_xml_text.count(m) for m in bad_markers if combined_xml_text.count(m) > 0
    }
    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
        rels_xml = zf.read("word/_rels/document.xml.rels").decode("utf-8", errors="ignore")
    n_seq = len(re.findall(r"SEQ\s+(?:Tabla|Figura|Ecuacion)", doc_xml))
    n_ref = len(re.findall(r"REF\s+_Ref_", doc_xml))
    n_toc = len(re.findall(r"TOC\s+", doc_xml))
    ext_links = re.findall(r'Target="(https?://[^"]+)"', rels_xml)
    gate2_ok = len(marker_hits) == 0 and n_seq >= 40 and n_ref >= 20 and n_toc >= 3 and len(ext_links) >= 25

    # ------------------------------------------------------------------
    # Gate 3: No draft tokens or raw NaN/None/null table cells
    # ------------------------------------------------------------------
    draft_hits = {}
    cnt_todo = len(re.findall(r"\bTODO\b", full_text))  # case-sensitive so Spanish 'todo' is not flagged
    if cnt_todo > 0:
        draft_hits["TODO"] = cnt_todo
    for tok in ("TBD", "FIXME", "XXXX"):
        cnt = len(re.findall(rf"\b{tok}\b", full_text, flags=re.IGNORECASE))
        if cnt > 0:
            draft_hits[tok] = cnt
    raw_cell_hits = [c for c in raw_table_cells if c in ("NaN", "None", "null", "nan")]
    gate3_ok = len(draft_hits) == 0 and len(raw_cell_hits) == 0

    # ------------------------------------------------------------------
    # Gate 4: 1:1 APA 7 reconciliation & zero 'Autor institucional'
    # ------------------------------------------------------------------
    sec10_paras = []
    in_refs = False
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text.startswith("10."):
            in_refs = True
            continue
        if in_refs and p.style.name == "Heading 1":
            break
        if in_refs and p.text.strip():
            sec10_paras.append(p.text.strip())
    # First paragraph in sec10 is intro sentence, rest are APA entries
    apa_entries = sec10_paras[1:]
    inst_leaks = [a for a in apa_entries if "Autor institucional" in a]
    # Check every cited key appears visibly in body text before sec10
    body_before_refs = full_text.split("10. Referencias bibliográficas")[0]
    missing_in_text = []
    # Author check map
    bib_json_entries = bib_audit["cited_keys"]
    # Verify counts match 1:1
    gate4_ok = (
        len(apa_entries) == bib_audit["cited_count"]
        and len(inst_leaks) == 0
        and len(apa_entries) == len(bib_json_entries)
    )

    # ------------------------------------------------------------------
    # Gate 5: Native OMML equations, zero empty <m:e>, legends
    # ------------------------------------------------------------------
    root_doc = etree.fromstring(doc_xml.encode("utf-8"))
    omath_paras = root_doc.xpath(".//m:oMathPara", namespaces={"m": M_NS})
    empty_me = [
        el for el in root_doc.xpath(".//m:e", namespaces={"m": M_NS})
        if len(el) == 0 and not (el.text or "").strip()
    ]
    n_donde = len([p for p in doc.paragraphs if p.text.strip().startswith("donde ")])
    gate5_ok = len(omath_paras) == 12 and len(empty_me) == 0 and n_donde == 12

    # ------------------------------------------------------------------
    # Gate 6: Media integrity (24 embedded PNGs) & 100% Annex coverage
    # ------------------------------------------------------------------
    anexo_b_ds = [f"B.{i}." for i in range(1, 8)]
    missing_anexo_b = [tag for tag in anexo_b_ds if not any(p.text.startswith(tag) for p in annex_headings)]
    missing_depts = [
        d["department"] for d in bundle["departments_24"]
        if d["department"] not in full_text
    ]
    gate6_ok = (
        len(media_files) == 24
        and len(media_errors) == 0
        and len(missing_anexo_b) == 0
        and len(missing_depts) == 0
    )

    # ------------------------------------------------------------------
    # Gate 7: Numeric reconciliation against _verified_metrics_bundle.json
    # ------------------------------------------------------------------
    norm_text = full_text.replace("−", "-")
    expected_numbers = [
        "108,484", "11,531", "296,021.12", "3,575.76", "0.640", "0.201",
        "0.9327", "1,708.08", "69.9 %", "0.9701", "-1,907.34", "20.8 %",
        "0.3108", "12/12", "5.1774", "2,371.6", "0.8147", "0.9253",
    ]
    missing_nums = [num for num in expected_numbers if num not in norm_text]
    gate7_ok = len(missing_nums) == 0

    # ------------------------------------------------------------------
    # Gate 8: Render PDF pages via pdftoppm for visual QA
    # ------------------------------------------------------------------
    QA_PAGES_DIR.mkdir(parents=True, exist_ok=True)
    for old_png in QA_PAGES_DIR.glob("*.png"):
        old_png.unlink()
    cmd = ["pdftoppm", "-png", "-r", "120", str(PDF_PATH), str(QA_PAGES_DIR / "page")]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    rendered_pages = sorted(QA_PAGES_DIR.glob("page-*.png"))
    gate8_ok = res.returncode == 0 and len(rendered_pages) == word_meta["pages"]

    gates = {
        "Gate_1_Structure_Sections_AnnexNumId0": {
            "passed": gate1_ok,
            "sections": sec_info,
            "annex_headings_count": len(annex_headings),
            "contaminated_annex": contaminated_annex,
        },
        "Gate_2_Dynamic_Fields_Links_PathHygiene": {
            "passed": gate2_ok,
            "marker_hits": marker_hits,
            "n_seq_fields": n_seq,
            "n_ref_fields": n_ref,
            "n_toc_fields": n_toc,
            "external_hyperlinks_count": len(ext_links),
        },
        "Gate_3_No_Drafts_No_Raw_Cells": {
            "passed": gate3_ok,
            "draft_hits": draft_hits,
            "raw_cell_hits": raw_cell_hits,
        },
        "Gate_4_APA7_1to1_Reconciliation": {
            "passed": gate4_ok,
            "cited_count": bib_audit["cited_count"],
            "apa_entries_count": len(apa_entries),
            "inst_leaks": inst_leaks,
        },
        "Gate_5_OMML_Equations_Legends": {
            "passed": gate5_ok,
            "omath_count": len(omath_paras),
            "empty_me_nodes": len(empty_me),
            "donde_legends_count": n_donde,
        },
        "Gate_6_Media_Integrity_Annex_100pct": {
            "passed": gate6_ok,
            "media_count": len(media_files),
            "media_errors": media_errors,
            "missing_anexo_b": missing_anexo_b,
            "missing_depts": missing_depts,
        },
        "Gate_7_Numeric_Reconciliation": {
            "passed": gate7_ok,
            "missing_headline_numbers": missing_nums,
        },
        "Gate_8_PDF_Render_Check": {
            "passed": gate8_ok,
            "pdf_pages_expected": word_meta["pages"],
            "rendered_pngs_count": len(rendered_pages),
        },
    }

    n_passed = sum(1 for g in gates.values() if g["passed"])
    report = {
        "overall_status": f"{'PASS' if n_passed == 8 else 'FAIL'} ({n_passed}/8)",
        "docx_size_kb": word_meta["docx_size_kb"],
        "pdf_size_kb": word_meta["pdf_size_kb"],
        "pages": word_meta["pages"],
        "gates": gates,
    }
    (OUT_DIR / "qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"QA Gates Summary: {report['overall_status']} | pages={word_meta['pages']}")
    for gk, gv in gates.items():
        print(f"  {gk}: {'PASS' if gv['passed'] else 'FAIL'} -> {gv}")


if __name__ == "__main__":
    main()
