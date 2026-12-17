#!/usr/bin/env python
r"""Build exhaustive formal DOCX scientific report following scientific-report-writer.

Uses python-docx + lxml + Pillow inside isolated uv runtime:
- Native Office MathML (m:oMathPara / m:oMath) with Cambria Math & symbol legends
- Native SEQ captions (Tabla, Figura, Ecuacion) & clickable REF \h cross-references
- Native TOC, LOT, LOF + two-pass updateFields=true in word/settings.xml
- Fixed-width tables (portrait 16.5 cm, landscape 25.7 cm) with tblHeader & cantSplit
- 100% physically embedded PNG figures (zero local disk paths in report text/links)
- 1:1 reconciled APA 7 bibliography with genuine external w:hyperlink DOI/URLs
- Landscape Annexes A, B (7/7 dataset plates), C (24/24 GADM departments) with numId=0
"""

from __future__ import annotations

import csv
import json
import pathlib
import re
from typing import Any

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from lxml import etree
from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "outputs" / "informe_final"
FIG_DIR = OUT_DIR / "figures"
PART1_FIG_DIR = ROOT / "outputs" / "part_01" / "figures"
DOCX_PATH = OUT_DIR / "Informe_Final_Hallazgos_SCM_Colombia_2001_2020.docx"

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

NAVY_HEX = "1B365D"
SLATE_HEX = "334155"
ZEBRA_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
CALLOUT_HEX = "F1F5F9"


def set_cell_shading(cell: Any, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell: Any, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_table_borders(table: Any, color: str = BORDER_HEX, sz: str = "4") -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def clear_table_borders(table: Any) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_fixed_widths(table: Any, col_widths_cm: list[float]) -> None:
    table.autofit = False
    tblPr = table._tbl.tblPr
    tblLayout = parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>')
    tblPr.append(tblLayout)
    total_dxa = int(round(sum(col_widths_cm) * 566.929))
    tblW = parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>')
    for existing in tblPr.findall(qn("w:tblW")):
        tblPr.remove(existing)
    tblPr.append(tblW)

    # Rebuild tblGrid accurately
    old_grid = table._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        table._tbl.remove(old_grid)
    grid = OxmlElement("w:tblGrid")
    col_dxas = [int(round(w * 566.929)) for w in col_widths_cm]
    for dxa in col_dxas:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(dxa))
        grid.append(gc)
    tblPr.addnext(grid)

    for row in table.rows:
        for cell, dxa in zip(row.cells, col_dxas):
            tcPr = cell._tc.get_or_add_tcPr()
            for existing in tcPr.findall(qn("w:tcW")):
                tcPr.remove(existing)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{dxa}" w:type="dxa"/>'))


def prevent_row_split(row: Any, is_header: bool = False) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    if is_header:
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


def suppress_annex_numbering(paragraph: Any) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    for existing in pPr.findall(qn("w:numPr")):
        pPr.remove(existing)
    pPr.append(parse_xml(f'<w:numPr {nsdecls("w")}><w:numId w:val="0"/></w:numPr>'))


def add_field_runs(paragraph: Any, instr: str, placeholder: str = "1", bold: bool = False, italic: bool = False, size_pt: float | None = None, color: RGBColor | None = None) -> None:
    def _style_run(r: Any) -> None:
        r.bold = bold
        r.italic = italic
        if size_pt is not None:
            r.font.size = Pt(size_pt)
        if color is not None:
            r.font.color.rgb = color

    r_begin = paragraph.add_run()
    _style_run(r_begin)
    r_begin._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))

    r_instr = paragraph.add_run()
    _style_run(r_instr)
    it = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {instr} </w:instrText>')
    r_instr._r.append(it)

    r_sep = paragraph.add_run()
    _style_run(r_sep)
    r_sep._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'))

    r_val = paragraph.add_run(placeholder)
    _style_run(r_val)

    r_end = paragraph.add_run()
    _style_run(r_end)
    r_end._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))


class RefRegistry:
    """Manages unique OOXML bookmark IDs, SEQ captions, and REF \\h links."""

    def __init__(self, doc: Document) -> None:
        self.doc = doc
        self._bm_id = self._scan_max_bookmark_id() + 1
        self.created_refs: dict[str, str] = {}
        self.used_refs: set[str] = set()

    def _scan_max_bookmark_id(self) -> int:
        max_id = 0
        for el in self.doc.element.xpath(".//w:bookmarkStart"):
            val = el.get(qn("w:id"))
            if val and val.isdigit():
                max_id = max(max_id, int(val))
        return max_id

    def _next_id(self) -> int:
        val = self._bm_id
        self._bm_id += 1
        return val

    def add_seq_caption(
        self,
        seq_name: str,
        prefix_label: str,
        ref_key: str,
        description: str,
        keep_with_next: bool = False,
        align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.LEFT,
    ) -> Any:
        bm_name = f"_Ref_{ref_key}"
        bm_id = self._next_id()
        self.created_refs[ref_key] = bm_name

        p = self.doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.keep_with_next = keep_with_next
        pf.space_before = Pt(6 if keep_with_next else 3)
        pf.space_after = Pt(4 if keep_with_next else 8)

        p._p.append(parse_xml(f'<w:bookmarkStart {nsdecls("w")} w:id="{bm_id}" w:name="{bm_name}"/>'))
        r_lbl = p.add_run(f"{prefix_label} ")
        r_lbl.bold = True
        r_lbl.font.size = Pt(9.5)
        r_lbl.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

        add_field_runs(
            p,
            f"SEQ {seq_name} \\* ARABIC",
            placeholder="1",
            bold=True,
            size_pt=9.5,
            color=RGBColor(0x1B, 0x36, 0x5D),
        )
        p._p.append(parse_xml(f'<w:bookmarkEnd {nsdecls("w")} w:id="{bm_id}"/>'))

        r_desc = p.add_run(f". {description}")
        r_desc.font.size = Pt(9.5)
        r_desc.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        return p

    def add_ref(self, paragraph: Any, ref_key: str, bold: bool = False) -> None:
        self.used_refs.add(ref_key)
        bm_name = self.created_refs.get(ref_key, f"_Ref_{ref_key}")
        add_field_runs(paragraph, f"REF {bm_name} \\h", placeholder="[Ref]", bold=bold)

    def add_equation_ref_target(self, cell_para: Any, ref_key: str) -> None:
        bm_name = f"_Ref_{ref_key}"
        bm_id = self._next_id()
        self.created_refs[ref_key] = bm_name

        cell_para._p.append(parse_xml(f'<w:bookmarkStart {nsdecls("w")} w:id="{bm_id}" w:name="{bm_name}"/>'))
        r_l = cell_para.add_run("Ecuación ")
        r_l.font.size = Pt(9.5)
        r_l.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        add_field_runs(
            cell_para,
            "SEQ Ecuacion \\* ARABIC",
            placeholder="1",
            bold=False,
            size_pt=9.5,
            color=RGBColor(0x33, 0x41, 0x55),
        )
        cell_para._p.append(parse_xml(f'<w:bookmarkEnd {nsdecls("w")} w:id="{bm_id}"/>'))


class OmmlHelper:
    """Builds clean Office MathML (m:oMathPara) expressions with zero empty <m:e>."""

    @staticmethod
    def _m(tag: str) -> etree._Element:
        return etree.Element(f"{{{M_NS}}}{tag}", nsmap={"m": M_NS, "w": W_NS})

    @staticmethod
    def _w(tag: str) -> etree._Element:
        return etree.Element(f"{{{W_NS}}}{tag}", nsmap={"w": W_NS})

    @classmethod
    def _r(cls, text: str, italic: bool = True) -> etree._Element:
        r = cls._m("r")
        rPr = cls._m("rPr")
        if not italic:
            sty = cls._m("sty")
            sty.set(f"{{{M_NS}}}val", "p")
            rPr.append(sty)
        r.append(rPr)
        wrPr = cls._w("rPr")
        rFonts = cls._w("rFonts")
        rFonts.set(f"{{{W_NS}}}ascii", "Cambria Math")
        rFonts.set(f"{{{W_NS}}}hAnsi", "Cambria Math")
        wrPr.append(rFonts)
        sz = cls._w("sz")
        sz.set(f"{{{W_NS}}}val", "21")
        wrPr.append(sz)
        r.append(wrPr)
        t = cls._m("t")
        t.text = text
        r.append(t)
        return r

    @classmethod
    def _wrap(cls, tag: str, children: list[etree._Element]) -> etree._Element:
        el = cls._m(tag)
        for ch in children:
            el.append(ch)
        return el

    @classmethod
    def e(cls, items: list[etree._Element]) -> etree._Element:
        if not items:
            raise ValueError("Empty <m:e> node is invalid in OMML")
        return cls._wrap("e", items)

    @classmethod
    def frac(cls, num: list[etree._Element], den: list[etree._Element]) -> etree._Element:
        return cls._wrap("f", [cls._wrap("num", num), cls._wrap("den", den)])

    @classmethod
    def sub(cls, base: list[etree._Element], sub_items: list[etree._Element]) -> etree._Element:
        return cls._wrap("sSub", [cls.e(base), cls._wrap("sub", sub_items)])

    @classmethod
    def sup(cls, base: list[etree._Element], sup_items: list[etree._Element]) -> etree._Element:
        return cls._wrap("sSup", [cls.e(base), cls._wrap("sup", sup_items)])

    @classmethod
    def subsup(cls, base: list[etree._Element], sub_items: list[etree._Element], sup_items: list[etree._Element]) -> etree._Element:
        return cls._wrap("sSubSup", [cls.e(base), cls._wrap("sub", sub_items), cls._wrap("sup", sup_items)])

    @classmethod
    def delim(cls, items: list[etree._Element], beg: str = "(", end: str = ")") -> etree._Element:
        dPr = cls._m("dPr")
        b = cls._m("begChr")
        b.set(f"{{{M_NS}}}val", beg)
        e_chr = cls._m("endChr")
        e_chr.set(f"{{{M_NS}}}val", end)
        dPr.append(b)
        dPr.append(e_chr)
        return cls._wrap("d", [dPr, cls.e(items)])

    @classmethod
    def nary(cls, chr_val: str, sub_items: list[etree._Element], sup_items: list[etree._Element], body: list[etree._Element]) -> etree._Element:
        nPr = cls._m("naryPr")
        c = cls._m("chr")
        c.set(f"{{{M_NS}}}val", chr_val)
        nPr.append(c)
        return cls._wrap("nary", [nPr, cls._wrap("sub", sub_items), cls._wrap("sup", sup_items), cls.e(body)])

    @classmethod
    def hat(cls, base: list[etree._Element]) -> etree._Element:
        accPr = cls._m("accPr")
        c = cls._m("chr")
        c.set(f"{{{M_NS}}}val", "\u0302")
        accPr.append(c)
        return cls._wrap("acc", [accPr, cls.e(base)])

    @classmethod
    def bar(cls, base: list[etree._Element]) -> etree._Element:
        accPr = cls._m("accPr")
        c = cls._m("chr")
        c.set(f"{{{M_NS}}}val", "\u0304")
        accPr.append(c)
        return cls._wrap("acc", [accPr, cls.e(base)])

    @classmethod
    def append_omath_para(cls, paragraph: Any, nodes: list[etree._Element]) -> None:
        omath = cls._wrap("oMath", nodes)
        omath_para = cls._wrap("oMathPara", [omath])
        paragraph._p.append(omath_para)


class BibRegistry:
    """Manages 1:1 verified APA 7 citations and clickable DOI/URL references."""

    def __init__(self, bundle: dict[str, Any]) -> None:
        self.catalog: dict[str, dict[str, str]] = {}
        self.cited: set[str] = set()
        self._load_sources(bundle)

    def _load_sources(self, bundle: dict[str, Any]) -> None:
        # 1. Part 1 verified references (excluding goodchild2007 and dorman_webmapping)
        p1_author_map = {
            "aristizabal_repo": ("Aristizábal", "s. f."),
            "aristizabal_nb_10": ("Aristizábal", "s. f."),
            "aristizabal_libro_03": ("Aristizábal", "s. f."),
            "atrackcs_software": ("Robledo et al.", "2025"),
            "feng2021": ("Feng et al.", "2021"),
            "feng2023": ("Feng et al.", "2023"),
            "houze2004": ("Houze", "2004"),
            "robledo2024": ("Robledo et al.", "2024"),
            "baddeley2000": ("Baddeley et al.", "2000"),
            "baddeley2014": ("Baddeley et al.", "2014"),
            "baddeley2015": ("Baddeley et al.", "2015"),
            "berman1989": ("Berman y Diggle", "1989"),
            "besag1977": ("Besag", "1977"),
            "clark1954": ("Clark y Evans", "1954"),
            "cronie2018": ("Cronie y van Lieshout", "2018"),
            "davison1997": ("Davison y Hinkley", "1997"),
            "diggle1985": ("Diggle", "1985"),
            "diggle2003": ("Diggle", "2003"),
            "diggle2013": ("Diggle", "2013"),
            "donnelly1978": ("Donnelly", "1978"),
            "ester1996": ("Ester et al.", "1996"),
            "loosmore2006": ("Loosmore y Ford", "2006"),
            "morisita1959": ("Morisita", "1959"),
            "myllymaki2017": ("Myllymäki et al.", "2017"),
            "myllymaki2024": ("Myllymäki y Mrkvička", "2024"),
            "nadaraya1964": ("Nadaraya", "1964"),
            "north2002": ("North et al.", "2002"),
            "openshaw1984": ("Openshaw", "1984"),
            "ripley1976": ("Ripley", "1976"),
            "ripley1977": ("Ripley", "1977"),
            "ripley1988": ("Ripley", "1988"),
            "scott2015": ("Scott", "2015"),
            "silverman1986": ("Silverman", "1986"),
            "stoyan1994": ("Stoyan y Stoyan", "1994"),
            "vanlieshout1996": ("van Lieshout y Baddeley", "1996"),
            "wasserstein2016": ("Wasserstein y Lazar", "2016"),
            "watson1964": ("Watson", "1964"),
            "yuill1971": ("Yuill", "1971"),
            "baddeley2005": ("Baddeley y Turner", "2005"),
            "get_cran": ("Myllymäki y Mrkvička", "2026"),
            "pointpats_sw": ("Rey et al.", "2026"),
            "rcoreteam": ("R Core Team", "2026"),
            "rey2022": ("Rey et al.", "2022"),
            "spatstat_cran": ("Baddeley et al.", "2026"),
            "bivand2013": ("Bivand et al.", "2013"),
            "grekousis2020": ("Grekousis", "2020"),
            "osullivan2010": ("O'Sullivan y Unwin", "2010"),
        }
        for key, item in bundle["part1_bibliography"].items():
            if item.get("excluded_from_part1") or key not in p1_author_map:
                continue
            auth, yr = p1_author_map[key]
            self.catalog[key] = {
                "short_author": auth,
                "year": yr,
                "apa_md": item["apa_text"],
            }

        # Verified editors for kopczewska2021 & yamagata2020 from references.bib (D3)
        self.catalog["kopczewska2021"] = {
            "short_author": "Kopczewska",
            "year": "2021",
            "apa_md": "Kopczewska, K. (Ed.). (2021). *Applied Spatial Statistics and Econometrics: Data Analysis in R*. Routledge. https://doi.org/10.4324/9781003033219",
        }
        self.catalog["yamagata2020"] = {
            "short_author": "Yamagata y Seya",
            "year": "2020",
            "apa_md": "Yamagata, Y., y Seya, H. (Eds.). (2020). *Spatial Analysis Using Big Data: Methods and Urban Applications*. Academic Press. https://doi.org/10.1016/C2016-0-02101-0",
        }

        # 2. Crossref-verified & web-verified GLM / Areal foundational references
        cr = bundle["crossref_foundational"]
        cr_short = {
            "mccullagh1989": ("McCullagh y Nelder", "1989", cr["mccullagh1989"]["apa_citation"]),
            "lambert1992": (
                "Lambert",
                "1992",
                "Lambert, D. (1992). Zero-inflated Poisson regression, with an application to defects in manufacturing. *Technometrics*, *34*(1), 1–14. https://doi.org/10.1080/00401706.1992.10485228",
            ),
            "moran1950": (
                "Moran",
                "1950",
                "Moran, P. A. P. (1950). Notes on continuous stochastic phenomena. *Biometrika*, *37*(1–2), 17–23. https://doi.org/10.1093/biomet/37.1-2.17",
            ),
            "anselin1988": ("Anselin", "1988", cr["anselin1988"]["apa_citation"]),
            "anselin1995": ("Anselin", "1995", cr["anselin1995"]["apa_citation"]),
            "benjamini1995": ("Benjamini y Hochberg", "1995", cr["benjamini1995"]["apa_citation"]),
            "chow1960": ("Chow", "1960", cr["chow1960"]["apa_citation"]),
            "fotheringham2002": (
                "Fotheringham et al.",
                "2002",
                "Fotheringham, A. S., Brunsdon, C., y Charlton, M. (2002). *Geographically Weighted Regression: The Analysis of Spatially Varying Relationships* (ISBN 978-0-471-49616-8). John Wiley & Sons.",
            ),
            "fotheringham2017": ("Fotheringham et al.", "2017", cr["fotheringham2017"]["apa_citation"]),
            "lesage2009": ("LeSage y Pace", "2009", cr["lesage2009"]["apa_citation"]),
            "besag1974": ("Besag", "1974", cr["besag1974"]["apa_citation"]),
            "besag1991": (
                "Besag et al.",
                "1991",
                "Besag, J., York, J., y Mollié, A. (1991). Bayesian image restoration, with two applications in spatial statistics. *Annals of the Institute of Statistical Mathematics*, *43*(1), 1–20. https://doi.org/10.1007/BF00116466",
            ),
            "leroux2000": ("Leroux et al.", "2000", cr["leroux2000"]["apa_citation"]),
        }
        for k, (auth, yr, apa) in cr_short.items():
            self.catalog[k] = {"short_author": auth, "year": yr, "apa_md": apa}

    def cite_paren(self, keys: list[str]) -> str:
        items = []
        for k in keys:
            self.cited.add(k)
            meta = self.catalog[k]
            items.append((meta["short_author"].lower(), meta["year"], f"{meta['short_author']}, {meta['year']}"))
        items.sort(key=lambda x: (x[0], x[1]))
        return "(" + "; ".join(it[2] for it in items) + ")"

    def cite_narr(self, key: str) -> str:
        self.cited.add(key)
        meta = self.catalog[key]
        return f"{meta['short_author']} ({meta['year']})"


def add_hyperlink(paragraph: Any, url: str, text: str) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, R_NS + "/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rColor = OxmlElement("w:color")
    rColor.set(qn("w:val"), "0B5394")
    rU = OxmlElement("w:u")
    rU.set(qn("w:val"), "single")
    rSz = OxmlElement("w:sz")
    rSz.set(qn("w:val"), "19")
    rPr.append(rColor)
    rPr.append(rU)
    rPr.append(rSz)
    run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def write_apa_entry(doc: Document, apa_md: str) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(1.0)
    pf.first_line_indent = Cm(-1.0)
    pf.space_before = Pt(2)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.15

    # Split URLs and *italics* safely
    url_pat = re.compile(r"(https?://[^\s\)]+)")
    tokens = url_pat.split(apa_md)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("http://") or tok.startswith("https://"):
            add_hyperlink(p, tok.rstrip("."), tok.rstrip("."))
            if tok.endswith("."):
                r = p.add_run(".")
                r.font.size = Pt(9.5)
        else:
            ital_parts = re.split(r"(\*[^\*]+\*)", tok)
            for ip in ital_parts:
                if not ip:
                    continue
                if ip.startswith("*") and ip.endswith("*") and len(ip) > 2:
                    r = p.add_run(ip[1:-1])
                    r.italic = True
                else:
                    r = p.add_run(ip)
                r.font.size = Pt(9.5)


def add_styled_table(
    doc: Document,
    refs: RefRegistry,
    ref_key: str,
    caption: str,
    headers: list[str],
    rows: list[list[Any]],
    col_widths_cm: list[float],
    right_align_cols: set[int] | None = None,
    font_size_pt: float = 8.2,
    note: str | None = None,
) -> None:
    right_cols = right_align_cols or set()
    refs.add_seq_caption("Tabla", "Tabla", ref_key, caption, keep_with_next=True, align=WD_ALIGN_PARAGRAPH.LEFT)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    set_fixed_widths(tbl, col_widths_cm)

    # Header row
    hdr_row = tbl.rows[0]
    prevent_row_split(hdr_row, is_header=True)
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, NAVY_HEX)
        set_cell_margins(cell, top=80, bottom=80, left=85, right=85)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if c_idx in right_cols else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(font_size_pt)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Body rows
    for r_idx, row_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        prevent_row_split(row, is_header=False)
        bg = ZEBRA_HEX if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=60, bottom=60, left=85, right=85)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if c_idx in right_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if isinstance(val, tuple) and val[0] == "REF":
                refs.add_ref(p, val[1], bold=True)
            else:
                txt = str(val)
                if txt in ("NaN", "None", "null", "nan"):
                    txt = "N/D"
                r = p.add_run(txt)
                r.font.size = Pt(font_size_pt)
                r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    if note:
        pn = doc.add_paragraph()
        pn.paragraph_format.space_before = Pt(2)
        pn.paragraph_format.space_after = Pt(8)
        rn = pn.add_run(f"Nota. {note}")
        rn.italic = True
        rn.font.size = Pt(8.2)
        rn.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
    else:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)


def add_embedded_figure(
    doc: Document,
    refs: RefRegistry,
    img_path: pathlib.Path,
    ref_key: str,
    caption: str,
    width_cm: float,
) -> None:
    if not img_path.is_file():
        raise FileNotFoundError(f"Missing figure: {img_path}")
    with Image.open(img_path) as im:
        im.verify()

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.add_run().add_picture(str(img_path), width=Cm(width_cm))

    refs.add_seq_caption(
        "Figura",
        "Figura",
        ref_key,
        caption,
        keep_with_next=False,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )


def add_numbered_equation(
    doc: Document,
    refs: RefRegistry,
    ref_key: str,
    omath_nodes: list[OxmlElement],
    legend_text: str,
    usable_width_cm: float = 16.5,
) -> None:
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    clear_table_borders(tbl)
    eq_w = round(usable_width_cm - 2.3, 2)
    set_fixed_widths(tbl, [eq_w, 2.3])
    row = tbl.rows[0]
    prevent_row_split(row, is_header=False)

    c0 = row.cells[0]
    c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    p0.paragraph_format.keep_with_next = True
    OmmlHelper.append_omath_para(p0, omath_nodes)

    c1 = row.cells[1]
    c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    p1.paragraph_format.keep_with_next = True
    p1.add_run("(").font.size = Pt(9.5)
    refs.add_equation_ref_target(p1, ref_key)
    p1.add_run(")").font.size = Pt(9.5)

    p_leg = doc.add_paragraph()
    p_leg.paragraph_format.space_before = Pt(2)
    p_leg.paragraph_format.space_after = Pt(8)
    r_leg = p_leg.add_run(legend_text)
    r_leg.font.size = Pt(9.5)
    r_leg.font.color.rgb = RGBColor(0x33, 0x41, 0x55)


def add_prose_with_refs(doc: Document, segments: list[Any], space_after: float = 6.0, bold_lead: str | None = None) -> Any:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    if bold_lead:
        rb = p.add_run(bold_lead)
        rb.bold = True
        rb.font.size = Pt(10.5)
    return p


def emit_rich(doc: Document, refs: RefRegistry, segments: list[Any], space_after: float = 6.0) -> Any:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.18
    for seg in segments:
        if isinstance(seg, tuple):
            kind = seg[0]
            if kind == "REF":
                refs.add_ref(p, seg[1], bold=False)
            elif kind == "B":
                r = p.add_run(seg[1])
                r.bold = True
                r.font.size = Pt(10.5)
            elif kind == "I":
                r = p.add_run(seg[1])
                r.italic = True
                r.font.size = Pt(10.5)
        else:
            r = p.add_run(str(seg))
            r.font.size = Pt(10.5)
    return p


def add_bullet(doc: Document, refs: RefRegistry, segments: list[Any]) -> Any:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    for seg in segments:
        if isinstance(seg, tuple):
            if seg[0] == "REF":
                refs.add_ref(p, seg[1])
            elif seg[0] == "B":
                r = p.add_run(seg[1])
                r.bold = True
                r.font.size = Pt(10.0)
        else:
            r = p.add_run(str(seg))
            r.font.size = Pt(10.0)
    return p


def add_heading(doc: Document, text: str, level: int, annex_no_num: bool = False) -> Any:
    p = doc.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(4)
    if annex_no_num:
        suppress_annex_numbering(p)
    return p


def configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    for lvl, sz, col in [
        (1, 15.0, RGBColor(0x1B, 0x36, 0x5D)),
        (2, 12.5, RGBColor(0x1E, 0x40, 0xAF)),
        (3, 11.0, RGBColor(0x33, 0x41, 0x55)),
    ]:
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Calibri"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = col

    # Enable updateFields in word/settings.xml
    settings = doc.settings.element
    for old in settings.findall(qn("w:updateFields")):
        settings.remove(old)
    settings.append(parse_xml(f'<w:updateFields {nsdecls("w")} w:val="true"/>'))


def setup_section_portrait(sec: Any, margin_cm: float = 2.25) -> None:
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(margin_cm)
    sec.bottom_margin = Cm(margin_cm)
    sec.left_margin = Cm(margin_cm)
    sec.right_margin = Cm(margin_cm)


def setup_section_landscape(sec: Any, margin_cm: float = 2.0) -> None:
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width = Cm(29.7)
    sec.page_height = Cm(21.0)
    sec.top_margin = Cm(margin_cm)
    sec.bottom_margin = Cm(margin_cm)
    sec.left_margin = Cm(margin_cm)
    sec.right_margin = Cm(margin_cm)


def set_header_footer(sec: Any, header_text: str) -> None:
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run(header_text)
    hr.font.size = Pt(8.5)
    hr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr1 = fp.add_run("Página ")
    fr1.font.size = Pt(8.5)
    fr1.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    add_field_runs(fp, "PAGE", placeholder="1", size_pt=8.5, color=RGBColor(0x64, 0x74, 0x8B))
    fr2 = fp.add_run(" de ")
    fr2.font.size = Pt(8.5)
    fr2.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    add_field_runs(fp, "NUMPAGES", placeholder="1", size_pt=8.5, color=RGBColor(0x64, 0x74, 0x8B))


def main() -> None:
    bundle = json.loads((OUT_DIR / "_verified_metrics_bundle.json").read_text(encoding="utf-8"))
    with (OUT_DIR / "trazabilidad_auditoria.csv").open(encoding="utf-8-sig") as f:
        trace_rows = list(csv.DictReader(f))
    with (OUT_DIR / "registro_discrepancias.csv").open(encoding="utf-8-sig") as f:
        disc_rows = list(csv.DictReader(f))

    doc = Document()
    configure_styles(doc)
    refs = RefRegistry(doc)
    bib = BibRegistry(bundle)

    # ------------------------------------------------------------------
    # SECTION 1: PORTADA INSTITUCIONAL (Portrait)
    # ------------------------------------------------------------------
    sec1 = doc.sections[0]
    setup_section_portrait(sec1)
    sec1.different_first_page_header_footer = True

    p_top = doc.add_paragraph()
    p_top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_top.paragraph_format.space_before = Pt(36)
    p_top.paragraph_format.space_after = Pt(12)
    r_inst = p_top.add_run("INFORME TÉCNICO-CIENTÍFICO INTEGRAL DE HALLAZGOS")
    r_inst.bold = True
    r_inst.font.size = Pt(11.5)
    r_inst.font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(14)
    r_t = p_title.add_run(
        "Análisis Geoespacial de Sistemas Convectivos de Mesoescala sobre Colombia (2001–2020): "
        "Patrones de Puntos Marcados, Modelos Lineales Generalizados, Heterogeneidad y Dependencia Areal"
    )
    r_t.bold = True
    r_t.font.size = Pt(19.0)
    r_t.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(28)
    r_sub = p_sub.add_run(
        "Auditoría reproducible del catálogo satelital ATRACKCS (N = 108,484 observaciones; n = 11,531 trayectorias) "
        "en soporte MAGNA-SIRGAS / Origen Nacional (EPSG:9377) y síntesis de los Temas 1.1, 1.2\u00A0y\u00A02"
    )
    r_sub.italic = True
    r_sub.font.size = Pt(11.0)
    r_sub.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # Cover metadata box table
    meta_rows = [
        ["Catálogo fuente auditado", "Climatología satelital ATRACKCS (2001-01-01 22:00 UTC a 2020-12-25 18:00 UTC)"],
        ["Huella criptográfica SHA-256", bundle["source_integrity"]["sha256"]],
        ["Soporte geodésico y ventana", "EPSG:9377 (km) · W = [-77.65°, -73.25°] × [3.95°, 9.45°] · |W| = 296,021.12 km²"],
        ["Unidades político-administrativas", "24 polígonos reales GADM en W (296,018.08 km²; diferencia de área 0.001 %)"],
        ["Cobertura curricular integrada", "Tema 1.1 (Cap. 1–5) · Tema 1.2 GLM (Cap. 6–10) · Tema 2 Datos Areales (Cap. 11–18)"],
        ["Estado de paridad y pruebas", f"Auditoría de paridad {bundle['parity_audit_status']} · Cero fugas en Tema 2 · 19/19 vistas QA OK"],
        ["Fecha de emisión", "8 de diciembre de 2026"],
    ]
    tbl_meta = doc.add_table(rows=len(meta_rows), cols=2)
    tbl_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_meta)
    set_fixed_widths(tbl_meta, [5.4, 11.1])
    for idx_m, (mk, mv) in enumerate(meta_rows):
        row = tbl_meta.rows[idx_m]
        prevent_row_split(row)
        set_cell_shading(row.cells[0], CALLOUT_HEX)
        set_cell_shading(row.cells[1], "FFFFFF")
        for ci, txt in enumerate((mk, mv)):
            set_cell_margins(row.cells[ci], top=75, bottom=75, left=100, right=100)
            p = row.cells[ci].paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(txt)
            r.bold = ci == 0
            r.font.size = Pt(9.0)

    # ------------------------------------------------------------------
    # SECTION 2: RESUMEN EJECUTIVO & INDICES (Portrait)
    # ------------------------------------------------------------------
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section_portrait(sec2)
    set_header_footer(sec2, "Informe Científico Final · Resumen Ejecutivo e Índices")

    add_heading(doc, "Resumen Ejecutivo", level=1, annex_no_num=True)
    emit_rich(doc, refs, [
        "La presente investigación caracteriza cuantitativamente la organización espacial, el comportamiento multiescalar de marcas físicas y la estructura de heterogeneidad y dependencia territorial de los sistemas convectivos de mesoescala (SCM) registrados sobre el noroccidente de Sudamérica entre 2001 y 2020 mediante el algoritmo ATRACKCS ",
        bib.cite_paren(["atrackcs_software", "robledo2024"]),
        ". A partir de un archivo maestro inmutable de 108,484 registros horarios distribuidos en 11,531 trayectorias lagrangianas únicas (",
        ("I", "track_id"),
        ") y 258 lotes fuente, el estudio separa estrictamente las realizaciones puntuales independientes por trayectoria de las agregaciones areales sobre máscaras nubosas reales en soporte métrico EPSG:9377 (|W| = 296,021.12 km²).",
    ])
    emit_rich(doc, refs, [
        "En el Tema 1.1 (análisis de patrones de puntos y procesos marcados), los resultados demuestran una marcada heterogeneidad de primer orden y un agrupamiento significativo que rechaza sistemáticamente tanto la aleatoriedad espacial completa (CSR) como procesos de Poisson inhomogéneos (IPP, ",
        ("I", "h"),
        " = 130 km) en las 41 pruebas ejecutadas con ",
        ("I", "M"),
        " = 999 simulaciones de Monte Carlo (",
        ("I", "p"),
        " = 0.001). Entre la iniciación convectiva (P1) y la disipación (P2), el centro medio migra aproximadamente 39.1 km hacia el oeste-noroeste, la razón varianza-media en cuadrantes de 50 km alcanza 35.01 (χ² = 3,575.76) y el índice de Clark–Evans ",
        ("I", "R"),
        " aumenta desde 0.201 en la serie lagrangiana completa (pseudorreplicación intra-trayectoria con mediana de 0.000026 km entre pasos horarios) hasta 0.640 en P1.",
    ])
    emit_rich(doc, refs, [
        "En el Tema 1.2 (Modelos Lineales Generalizados sobre malla regular de 20×20 km, ",
        ("I", "n"),
        " = 775 celdas), el modelamiento paramétrico evidencia no normalidad en los residuos Gaussianos (Shapiro–Wilk ",
        ("I", "W"),
        " = 0.9845, ",
        ("I", "p"),
        " < 0.001 en P1) y severa sobredispersión en los conteos de Poisson (φ̂ = 6.44 en P1 hasta 56.34 en ocupación horaria). La especificación Binomial Negativa reduce el criterio AIC de 8,292.3 a 5,533.8 en P1 total (ΔAIC = −2,758.5), mientras que en el régimen extremo superior al percentil 90 (≥ 24.68 mm/h, con 40.6 % de celdas nulas) el modelo Binomial Negativa Cero-Inflado (ZINB) logra el mejor ajuste (AIC = 2,371.6; 310.7 ceros predichos frente a 315 observados) y la regresión logística alcanza un área bajo la curva ROC de 0.815 en P1 y 0.925 en sistemas de larga duración P6.2.",
    ])
    emit_rich(doc, refs, [
        "En el Tema 2 (datos areales sobre polígonos de máscaras reales y 24 unidades político-administrativas GADM), las pruebas globales y locales confirman una fuerte autocorrelación espacial positiva (I de Moran = 0.9327 bajo contigüidad Queen en P1, ",
        ("I", "z"),
        " = 49.98, ",
        ("I", "p"),
        " = 0.001) con 170 celdas en núcleo cálido HH tras ajuste FDR de Benjamini–Hochberg, concentradas en el corredor Pacífico–Chocó. La modelación de heterogeneidad revela cinco regímenes fisiográficos diferenciados (Chow = 1,708.08, ",
        ("I", "p"),
        " < 0.001), una correlación intraclase nula de 69.9 % y coeficientes localmente variables en MGWR (",
        ("I", "R"),
        "² ajustado = 0.9574; GWR = 0.9701). Finalmente, los modelos autorregresivos espaciales (SDM AIC = −1,907.34; SAC AIC = −1,986.47) y los campos aleatorios de Markov condicionales (ICAR AIC = −1,176.78; BYM AIC = −1,174.78 sobre matriz de precisión dispersa con 20.8 % de entradas no nulas) reducen la autocorrelación residual de Moran desde 0.8918 en OLS hasta 0.3108, documentándose con transparencia la débil identificabilidad estructural del modelo GNS y seis discrepancias auditadas (D1–D6).",
    ])

    add_heading(doc, "Tabla de Contenido", level=2, annex_no_num=True)
    p_toc = doc.add_paragraph()
    add_field_runs(p_toc, 'TOC \\o "1-3" \\h \\z \\u', placeholder="[Tabla de contenido — actualizar campos en Word]")

    add_heading(doc, "Lista de Tablas", level=2, annex_no_num=True)
    p_lot = doc.add_paragraph()
    add_field_runs(p_lot, 'TOC \\h \\z \\c "Tabla"', placeholder="[Lista de tablas — actualizar campos en Word]")

    add_heading(doc, "Lista de Figuras", level=2, annex_no_num=True)
    p_lof = doc.add_paragraph()
    add_field_runs(p_lof, 'TOC \\h \\z \\c "Figura"', placeholder="[Lista de figuras — actualizar campos en Word]")

    # ------------------------------------------------------------------
    # SECTION 3: MAIN BODY CHAPTERS 1..10 (Portrait)
    # ------------------------------------------------------------------
    sec3 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section_portrait(sec3)
    set_header_footer(sec3, "Informe Científico Final · Patrones Espaciales de SCM en Colombia (2001–2020)")

    # ==================== CHAPTER 1 ====================
    add_heading(doc, "1. Contexto hidroclimatológico, objetivos y arquitectura metodológica", level=1)
    emit_rich(doc, refs, [
        "Los sistemas convectivos de mesoescala constituyen estructuras nubosas organizadas de gran extensión espacial y prolongado ciclo de vida que concentran una proporción sustancial de la precipitación intensa sobre el trópico americano ",
        bib.cite_paren(["houze2004", "feng2021"]),
        ". En el noroccidente de Sudamérica, la interacción entre la circulación oceánica del Pacífico oriental, la dinámica del mar Caribe y la compleja orografía de las tres cordilleras andinas genera gradientes marcados de iniciación, propagación y disipación convectiva ",
        bib.cite_paren(["robledo2024"]),
        ". El seguimiento lagrangiano mediante el algoritmo ATRACKCS v2.0.0 permite reconstruir simultáneamente la trayectoria del centroide y el contorno poligonal de cada sistema a escala horaria ",
        bib.cite_paren(["atrackcs_software"]),
        ".",
    ])
    emit_rich(doc, refs, [
        "El proyecto articula el currículo completo de estadística espacial del curso Análisis Geoespacial ",
        bib.cite_paren(["aristizabal_repo", "aristizabal_libro_03", "aristizabal_nb_10"]),
        " en tres bloques analíticos complementarios pero estrictamente delimitados por su soporte geométrico. El ",
        ("B", "Tema 1.1 (Capítulos 1–5 del tablero)"),
        " trata las realizaciones espaciales como eventos puntuales marcados en el plano proyectado; el ",
        ("B", "Tema 1.2 (Capítulos 6–10)"),
        " proyecta la recurrencia, presencia e intensidad de eventos sobre una malla regular de 775 celdas mediante Modelos Lineales Generalizados ",
        bib.cite_paren(["mccullagh1989", "lambert1992"]),
        "; y el ",
        ("B", "Tema 2 (Capítulos 11–18)"),
        " opera exclusivamente sobre polígonos areales reales (celdas de 20×20 km y 24 polígonos GADM) cuantificando la cobertura fraccional de las máscaras nubosas (",
        ("I", "geometry"),
        ") sin filtraciones de métricas puntuales.",
    ])
    emit_rich(doc, refs, [
        "Para responder de manera rigurosa y auditable a las cinco preguntas científicas rectoras del estudio (",
        ("B", "Q1"),
        ": variación espacial de primer orden y ciclo de vida; ",
        ("B", "Q2"),
        ": separación entre agregación física y pseudorreplicación lagrangiana en segundo orden; ",
        ("B", "Q3"),
        ": acoplamiento espacial de las marcas físicas ",
        ("I", "max_pp"),
        " y ",
        ("I", "area_tb"),
        "; ",
        ("B", "Q4"),
        ": validez de modelos GLM y modelos de heterogeneidad/dependencia areal; y ",
        ("B", "Q5"),
        ": estabilidad ante borde, escala MAUP, censura de lotes y control múltiple), se ejecutó la secuencia completa de auditoría de fuentes, verificación matemática y síntesis reproducibles que se documenta en los capítulos siguientes.",
    ])

    # ==================== CHAPTER 2 ====================
    add_heading(doc, "2. Auditoría de fuentes, soporte geodésico y control de calidad", level=1)
    add_heading(doc, "2.1. Integridad criptográfica y soporte geodésico (EPSG:9377)", level=2)
    emit_rich(doc, refs, [
        "La auditoría primaria de custodia confirmó que el archivo maestro de entrada contiene exactamente 108,484 observaciones horarias por 25 variables originales distribuidas en 11,531 trayectorias únicas (",
        ("I", "track_id"),
        ") y 258 archivos de lote entre el 1 de enero de 2001 (22:00 UTC) y el 25 de diciembre de 2020 (18:00 UTC), con huella SHA-256 inmutable verificada sin mutaciones destructivas. Con el fin de garantizar que toda medición de distancia, área y vecindad opere en unidades métricas euclidianas, las geometrías se transformaron desde coordenadas geográficas WGS 84 al sistema oficial colombiano MAGNA-SIRGAS / Origen Nacional (EPSG:9377, en kilómetros), obteniéndose una distorsión máxima de 0.2506 % en longitud y 0.5019 % en área sobre 750 nodos de control dentro de la ventana formal ",
        ("I", "W"),
        " = [−77.65°, −73.25°] × [3.95°, 9.45°] (",
        ("REF", "fig_dominio"),
        ").",
    ])
    emit_rich(doc, refs, [
        "Asimismo, la auditoría geodésica verificó la validez de conservar la variable ",
        ("I", "area_tb"),
        " directamente en km², ya que sobre el rango latitudinal [3.95°, 9.45°] N el factor cos(φ) varía únicamente entre 0.997625 y 0.987824 (variación areal de píxel de 0.1° entre 121.63 y 122.81 km², equivalente al 0.9565 %). En el eje temporal, los 108,484 registros se convirtieron a hora legal colombiana (UTC−5, meridiano −75.0°), donde el desfase solar local máximo observado sobre el dominio longitudinal [−77.55°, −73.35°] fue de 10.20 minutos, y la auditoría de exposición temporal identificó 117 brechas de calendario ≥ 5 días que reducen el tiempo efectivo de observación a ",
        ("I", "T"),
        "_válido = 80,193 horas (",
        ("REF", "tbl_inventario"),
        ").",
    ])

    add_styled_table(
        doc, refs, "tbl_inventario",
        "Resumen verificado de custodia de datos, soporte geodésico EPSG:9377 y auditoría temporal",
        ["Dimensión auditada", "Parámetro / Fuente", "Magnitud verificada", "Estado"],
        [
            ["Archivo maestro", "Catálogo ATRACKCS (Parquet inmutable)", "108,484 filas × 25 cols (42.12 MB)", "Verificado"],
            ["Trayectorias y lotes", "Identificadores track_id y source_file", "11,531 trayectorias; 258 lotes", "Verificado"],
            ["Ventana formal W", "Polígono geodésico en EPSG:9377", "|W| = 296,021.12 km²; |∂W| = 2,189.80 km", "Verificado"],
            ["Polígonos GADM en W", "24 unidades político-administrativas", "296,018.08 km² (diferencia 0.001 %)", "Verificado"],
            ["Distorsión CRS EPSG:9377", "750 nodos de control en W", "0.2506 % lineal máx.; 0.5019 % areal máx.", "Verificado"],
            ["Área de píxel 0.1°", "Banda latitudinal 3.95°–9.45° N", "121.63–122.81 km² (variación 0.9565 %)", "Verificado"],
            ["Exposición temporal UTC−5", "Desfase solar y brechas ≥ 5 días", "T_válido = 80,193 h; 117 brechas; máx. 10.20 min", "Verificado"],
            ["Paridad curricular Tema 2", "Auditoría automatizada de 12 compuertas", "PASS (12/12); 0 fugas en JSON areales", "Verificado"],
        ],
        [4.0, 5.2, 5.2, 2.1],
        note="Fuente: Reconstrucción verificada sobre registros de custodia y diagnósticos del proyecto.",
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig01_dominio_ventana_w.png",
        "fig_dominio",
        "Dominio espacial de estudio W en proyección EPSG:9377 (km), límites departamentales e inventario de observaciones ATRACKCS (2001–2020).",
        width_cm=15.8,
    )

    add_heading(doc, "2.2. Control de calidad de observaciones y censura espacial", level=2)
    emit_rich(doc, refs, [
        "El protocolo de control de calidad aceptó el 100 % de los registros primarios (0 duplicados por ",
        ("I", "polygon_id"),
        " o por par sistema-instante, 0 geometrías WKT inválidas y 0 discrepancias en ",
        ("I", "volumen_mean_pp"),
        "), preservando simultáneamente once banderas diagnósticas sin eliminar registros de forma silenciosa (",
        ("REF", "tbl_qc"),
        "). Destaca la elevada frecuencia de contactos de las máscaras nubosas con los bordes de la ventana ",
        ("I", "W"),
        " (71,437 pasos, equivalentes al 65.85 % del catálogo, con predominio en el borde occidental: 42,747 contactos) y el desfase sistemático entre el centroide ponderado ",
        ("I", "centroids"),
        " del rastreador y el centroide geométrico del polígono (",
        ("I", "geometry.centroid"),
        ") en el 99.23 % de los casos (mediana 0.102°), razón por la cual el Tema 1 emplea ",
        ("I", "centroids"),
        " y el Tema 2 utiliza íntegramente los polígonos ",
        ("I", "geometry"),
        ".",
    ])

    add_styled_table(
        doc, refs, "tbl_qc",
        "Banderas de control de calidad, anomalías físicas en origen y tratamiento aplicado",
        ["Condición verificada", "Conteo (filas)", "% catálogo", "Tratamiento metodológico aplicado"],
        [
            ["Duplicados, WKT inválidos o coords. fuera de W", "0", "0.00 %", "Integridad 100 % confirmada en capa primaria"],
            ["Contactos de máscara con bordes de W", "71,437", "65.85 %", "Evaluado en eje 1 de sensibilidad (recorte 25 km y sin borde)"],
            ["Desfase centroids vs. geometry.centroid > 1e−4°", "107,648", "99.23 %", "Tema 1 usa centroids oficiales; Tema 2 usa polígonos geometry"],
            ["Censura en frontera de 258 lotes source_file", "538", "0.496 %", "Evaluado en eje 9 de sensibilidad (sin_censura_lote)"],
            ["Empates de píxel máximo en id_xmax", "630", "0.581 %", "Preservado sin pérdida de registros"],
            ["Discrepancia volumen_max_pp (> 1e−4)", "397", "0.366 %", "Señalado mediante bandera; no utilizado como filtro primario"],
            ["Cinemática NaN tras primer paso (26 pistas)", "174", "0.160 %", "Preservado en P1–P4; filtrado en variante qc_missing_strict"],
            ["Precipitación nula (max_pp = 0.0 mm/h)", "108", "0.100 %", "Conservado; manejado con desplazamiento +1 en escala log"],
            ["Fracción lluvia intensa > 1.0 (hasta 1.3038)", "10", "0.009 %", "Excluido en subconjuntos estratificados de hvy_prec_frac"],
            ["Clase binaria degenerada tb_overshoot = False", "1", "0.001 %", "Bloqueado por salvaguarda estadística en Kcross/Lcross"],
        ],
        [5.4, 2.0, 2.0, 7.1],
        right_align_cols={1, 2},
    )

    add_heading(doc, "2.3. Subconjuntos derivados y registro de discrepancias (D1–D6)", level=2)
    emit_rich(doc, refs, [
        "La auditoría comparativa entre los entregables de la Parte 1 y el catálogo paramétrico del tablero interactivo identificó seis discrepancias técnicas relevantes (",
        ("I", "D1–D6"),
        ") que fueron documentadas formalmente sin ocultar resultados contradictorios (",
        ("REF", "tbl_subconjuntos"),
        " y ",
        ("REF", "tbl_disc_resumen"),
        "). En particular, la discrepancia ",
        ("B", "D1"),
        " radica en la permutación de etiquetas ",
        ("I", "P3/P4/P5"),
        ": mientras los informes de Parte 1 designan como ",
        ("I", "P3"),
        " al paso de máxima precipitación y ",
        ("I", "P4"),
        " a la serie lagrangiana completa (108,484 filas), el catálogo multi-conjunto utilizado por los capítulos de GLM (Cap. 6–10) y Datos Areales (Cap. 11–18) reserva ",
        ("I", "P3"),
        " para la ocupación completa, ",
        ("I", "P4"),
        " para máximo ",
        ("I", "max_pp"),
        ", ",
        ("I", "P5"),
        " para máximo ",
        ("I", "area_tb"),
        ", ",
        ("I", "P6.1"),
        " para el centroide medio por trayectoria y ",
        ("I", "P6.2"),
        " para las 1,212 trayectorias de larga duración (≥ P90, 21,561 pasos).",
    ])

    add_styled_table(
        doc, refs, "tbl_subconjuntos",
        "Equivalencia verificada de subconjuntos entre Parte 1 (Cap. 1–5) y catálogo paramétrico (Cap. 6–18)",
        ["Definición física", "Etiqueta Parte 1", "Etiqueta Catálogo GLM/Areales", "Registros (n)", "Trayectorias", "Tipo de proceso"],
        [
            ["Iniciación (primer paso horario)", "P1", "P1", "11,531", "11,531", "Realización independiente"],
            ["Disipación (último paso horario)", "P2", "P2", "11,531", "11,531", "Realización independiente"],
            ["Pico de precipitación (máx. max_pp)", "P3", "P4", "11,531", "11,531", "Realización independiente"],
            ["Ocupación horaria completa", "P4", "P3", "108,484", "11,531", "Serie lagrangiana (pseudorep.)"],
            ["Pico de extensión nubosa (máx. area_tb)", "—", "P5", "11,531", "11,531", "Realización independiente"],
            ["Centroide medio y duración total", "—", "P6.1", "11,531", "11,531", "Resumen por trayectoria"],
            ["Larga duración (D ≥ P90)", "—", "P6.2", "21,561", "1,212", "Subserie lagrangiana extrema"],
        ],
        [4.5, 2.0, 2.8, 2.0, 2.0, 3.2],
        right_align_cols={3, 4},
        note="Adicionalmente, la Parte 1 evalúa 57 subconjuntos estratificados (P5) por regímenes físicos y cuantiles.",
    )

    add_styled_table(
        doc, refs, "tbl_disc_resumen",
        "Síntesis de discrepancias auditadas (D1–D6) y tratamiento adoptado en el informe",
        ["ID", "Componente", "Discrepancia observada en código o datos", "Tratamiento en este informe"],
        [[r["id_discrepancia"], r["componente"], r["evidencia_observada"], r["tratamiento_informe"]] for r in disc_rows],
        [1.1, 3.3, 6.2, 5.9],
        font_size_pt=7.8,
        note="El registro completo de expectativas previas y trazabilidad detallada figura en el Anexo A.",
    )

    # ==================== CHAPTER 3 ====================
    add_heading(doc, "3. Marco matemático unificado y formulaciones implementadas", level=1)
    emit_rich(doc, refs, [
        "Las formulaciones matemáticas que sustentan los análisis de primer orden, segundo orden, procesos marcados, GLM y modelación areal se presentan mediante ecuaciones nativas numeradas secuencialmente, en correspondencia exacta con los algoritmos implementados en Python y R (",
        ("REF", "eq_kde"),
        " a ",
        ("REF", "eq_bym"),
        ").",
    ])

    # Eq 1: KDE Diggle
    add_numbered_equation(
        doc, refs, "eq_kde",
        [
            OmmlHelper.hat([OmmlHelper._r("λ")]), OmmlHelper._r("("),
            OmmlHelper._r("u", italic=True), OmmlHelper._r(") = "),
            OmmlHelper.frac(
                [OmmlHelper._r("1")],
                [OmmlHelper.sub([OmmlHelper._r("e")], [OmmlHelper._r("W")]), OmmlHelper._r("("), OmmlHelper._r("u"), OmmlHelper._r(")")],
            ),
            OmmlHelper.nary("∑", [OmmlHelper._r("i=1")], [OmmlHelper._r("n")], [
                OmmlHelper.sub([OmmlHelper._r("k")], [OmmlHelper._r("h")]),
                OmmlHelper._r("("), OmmlHelper._r("u"), OmmlHelper._r(" − "),
                OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]), OmmlHelper._r(")")
            ]),
        ],
        "donde λ̂(u) es la intensidad espacial estimada en eventos/km² para u ∈ W ⊂ R² (EPSG:9377), k_h(·) es el núcleo gaussiano isotrópico con ancho de banda h = 25 km, x_i son las ubicaciones proyectadas de los n = 11,531 sistemas (o N = 108,484 pasos divididos entre T_válido = 80,193 h para P4) y e_W(u) = ∫_W k_h(u − v) dv es el factor de corrección de borde de Diggle (Diggle, 1985).",
    )
    bib.cited.add("diggle1985")

    # Eq 2: Nadaraya-Watson
    add_numbered_equation(
        doc, refs, "eq_nw",
        [
            OmmlHelper.hat([OmmlHelper._r("m")]), OmmlHelper._r("("), OmmlHelper._r("u"), OmmlHelper._r(") = "),
            OmmlHelper.frac(
                [OmmlHelper.nary("∑", [OmmlHelper._r("i=1")], [OmmlHelper._r("n")], [
                    OmmlHelper.sub([OmmlHelper._r("k")], [OmmlHelper._r("h")]),
                    OmmlHelper._r("("), OmmlHelper._r("u"), OmmlHelper._r(" − "),
                    OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]), OmmlHelper._r(")"),
                    OmmlHelper.sub([OmmlHelper._r("M")], [OmmlHelper._r("i")])
                ])],
                [OmmlHelper.nary("∑", [OmmlHelper._r("i=1")], [OmmlHelper._r("n")], [
                    OmmlHelper.sub([OmmlHelper._r("k")], [OmmlHelper._r("h")]),
                    OmmlHelper._r("("), OmmlHelper._r("u"), OmmlHelper._r(" − "),
                    OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]), OmmlHelper._r(")")
                ])],
            ),
        ],
        "donde m̂(u) representa el valor esperado espacialmente suavizado de la marca física M_i (max_pp en mm/h o area_tb en km²) mediante regresión de núcleo de Nadaraya–Watson, con cancelación del factor de borde en el cociente (Nadaraya, 1964; Watson, 1964).",
    )
    bib.cited.update(["nadaraya1964", "watson1964"])

    # Eq 3: Clark-Evans Donnelly
    add_numbered_equation(
        doc, refs, "eq_ce",
        [
            OmmlHelper.sub([OmmlHelper._r("R")], [OmmlHelper._r("CE")]), OmmlHelper._r(" = "),
            OmmlHelper.frac(
                [OmmlHelper.bar([OmmlHelper._r("d")]), OmmlHelper._r("₁")],
                [
                    OmmlHelper._r("0.5"),
                    OmmlHelper.sup(
                        [OmmlHelper.delim([OmmlHelper.frac([OmmlHelper._r("|W|")], [OmmlHelper._r("n")])])],
                        [OmmlHelper._r("1/2")],
                    ),
                    OmmlHelper._r(" + "),
                    OmmlHelper.delim([
                        OmmlHelper._r("0.0514 + "),
                        OmmlHelper.frac([OmmlHelper._r("0.0412")], [OmmlHelper.sup([OmmlHelper._r("n")], [OmmlHelper._r("1/2")])]),
                    ]),
                    OmmlHelper.frac([OmmlHelper._r("|∂W|")], [OmmlHelper._r("n")]),
                ],
            ),
        ],
        "donde d̄₁ es la distancia media observada al vecino más cercano en km, |W| = 296,021.12 km² es el área de la ventana, |∂W| = 2,189.80 km es su perímetro y la corrección de Donnelly (1978) ajusta el denominador esperado bajo CSR considerando efectos de frontera (Clark y Evans, 1954; Donnelly, 1978).",
    )
    bib.cited.update(["clark1954", "donnelly1978"])

    # Eq 4: K_inhom
    add_numbered_equation(
        doc, refs, "eq_kinhom",
        [
            OmmlHelper.sub([OmmlHelper.hat([OmmlHelper._r("K")])], [OmmlHelper._r("inhom", italic=False)]),
            OmmlHelper._r("("), OmmlHelper._r("r"), OmmlHelper._r(") = "),
            OmmlHelper.frac([OmmlHelper._r("1")], [OmmlHelper._r("|W|")]),
            OmmlHelper.nary("∑", [OmmlHelper._r("i≠j")], [OmmlHelper._r("n")], [
                OmmlHelper.frac(
                    [OmmlHelper._r("I(‖"), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]),
                     OmmlHelper._r(" − "), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("j")]),
                     OmmlHelper._r("‖ ≤ "), OmmlHelper._r("r"), OmmlHelper._r(")"),
                     OmmlHelper.sub([OmmlHelper._r("w")], [OmmlHelper._r("ij")])],
                    [OmmlHelper.hat([OmmlHelper._r("λ")]), OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]), OmmlHelper._r(")"),
                     OmmlHelper.hat([OmmlHelper._r("λ")]), OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("j")]), OmmlHelper._r(")")],
                )
            ]),
        ],
        "donde K̂_inhom(r) estima la acumulación esperada de vecinos a distancia r ∈ [0, 120] km descontando el campo de intensidad de fondo λ̂(·) calibrado con ancho de banda h_bg = 130 km y corrección de borde w_ij (Baddeley et al., 2000).",
    )
    bib.cited.add("baddeley2000")

    # Eq 5: K_mark
    add_numbered_equation(
        doc, refs, "eq_kmark",
        [
            OmmlHelper.sub([OmmlHelper._r("k")], [OmmlHelper._r("mm")]), OmmlHelper._r("("), OmmlHelper._r("r"), OmmlHelper._r(") = "),
            OmmlHelper.frac(
                [OmmlHelper._r("E[ "), OmmlHelper.sub([OmmlHelper._r("M")], [OmmlHelper._r("i")]),
                 OmmlHelper.sub([OmmlHelper._r("M")], [OmmlHelper._r("j")]),
                 OmmlHelper._r(" | ‖"), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("i")]),
                 OmmlHelper._r(" − "), OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("j")]),
                 OmmlHelper._r("‖ = "), OmmlHelper._r("r"), OmmlHelper._r(" ]")],
                [OmmlHelper.sup([OmmlHelper._r("μ")], [OmmlHelper._r("2")])],
            ),
        ],
        "donde k_mm(r) evalúa la correlación espacial normalizada entre marcas continuas positivas M_i, M_j (max_pp en mm/h o area_tb en km²) separadas una distancia r, con valor de referencia unitario bajo etiquetado aleatorio (Stoyan y Stoyan, 1994; Baddeley et al., 2015).",
    )
    bib.cited.update(["stoyan1994", "baddeley2015"])

    # Eq 6: Logistic GLM
    add_numbered_equation(
        doc, refs, "eq_logit",
        [
            OmmlHelper._r("logit(", italic=False), OmmlHelper.sub([OmmlHelper._r("π")], [OmmlHelper._r("i")]), OmmlHelper._r(") = ln", italic=False),
            OmmlHelper.delim([
                OmmlHelper.frac([OmmlHelper.sub([OmmlHelper._r("π")], [OmmlHelper._r("i")])], [OmmlHelper._r("1 − "), OmmlHelper.sub([OmmlHelper._r("π")], [OmmlHelper._r("i")])])
            ]),
            OmmlHelper._r(" = "), OmmlHelper.sub([OmmlHelper._r("β")], [OmmlHelper._r("0")]), OmmlHelper._r(" + "),
            OmmlHelper.sup([OmmlHelper._r("x")], [OmmlHelper._r("T")]), OmmlHelper._r("β"),
        ],
        "donde π_i = P(Y_i = 1 | x_i) denota la probabilidad binaria en la celda i ∈ {1, …, 775} (alta recurrencia ≥ mediana, presencia extrema ≥ P90 o escala del evento), y x_i agrupa los predictores geométricos y físicos estandarizados (McCullagh y Nelder, 1989).",
    )
    bib.cited.add("mccullagh1989")

    # Eq 7: NB2 & ZINB
    add_numbered_equation(
        doc, refs, "eq_zinb",
        [
            OmmlHelper._r("P("), OmmlHelper.sub([OmmlHelper._r("Y")], [OmmlHelper._r("i")]), OmmlHelper._r(" = "), OmmlHelper._r("y"),
            OmmlHelper._r(") = "), OmmlHelper.sub([OmmlHelper._r("ω")], [OmmlHelper._r("i")]), OmmlHelper._r("I("), OmmlHelper._r("y"), OmmlHelper._r("=0) + (1 − "),
            OmmlHelper.sub([OmmlHelper._r("ω")], [OmmlHelper._r("i")]), OmmlHelper._r(")"),
            OmmlHelper.sub([OmmlHelper._r("f")], [OmmlHelper._r("NB2")]), OmmlHelper._r("("), OmmlHelper._r("y"), OmmlHelper._r("; "),
            OmmlHelper.sub([OmmlHelper._r("μ")], [OmmlHelper._r("i")]), OmmlHelper._r(", α)"),
        ],
        "donde ω_i ∈ (0, 1) es la probabilidad de cero estructural en el componente inflado (logit), f_NB2 es la función de masa Binomial Negativa con media μ_i = exp(x_i^T β) y varianza μ_i + α μ_i², reduciéndose al modelo NB2 estándar cuando ω_i = 0 y a Poisson cuando α → 0 (Lambert, 1992).",
    )
    bib.cited.add("lambert1992")

    # Eq 8: Moran I
    add_numbered_equation(
        doc, refs, "eq_moran",
        [
            OmmlHelper._r("I = "),
            OmmlHelper.frac([OmmlHelper._r("N")], [OmmlHelper.sub([OmmlHelper._r("S")], [OmmlHelper._r("0")])]),
            OmmlHelper.frac(
                [OmmlHelper.nary("∑", [OmmlHelper._r("i")], [OmmlHelper._r("N")], [
                    OmmlHelper.nary("∑", [OmmlHelper._r("j")], [OmmlHelper._r("N")], [
                        OmmlHelper.sub([OmmlHelper._r("w")], [OmmlHelper._r("ij")]),
                        OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("y")], [OmmlHelper._r("i")]), OmmlHelper._r(" − "), OmmlHelper.bar([OmmlHelper._r("y")]), OmmlHelper._r(")"),
                        OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("y")], [OmmlHelper._r("j")]), OmmlHelper._r(" − "), OmmlHelper.bar([OmmlHelper._r("y")]), OmmlHelper._r(")")
                    ])
                ])],
                [OmmlHelper.nary("∑", [OmmlHelper._r("i")], [OmmlHelper._r("N")], [
                    OmmlHelper.sup([OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("y")], [OmmlHelper._r("i")]), OmmlHelper._r(" − "), OmmlHelper.bar([OmmlHelper._r("y")]), OmmlHelper._r(")")], [OmmlHelper._r("2")])
                ])],
            ),
        ],
        "donde N = 775 celdas (o 24 polígonos GADM), w_ij son los pesos espaciales estandarizados por fila (S_0 = ∑_i ∑_j w_ij = N) y y_i mide la cobertura areal equivalente de máscaras o los residuos de regresión (Moran, 1950).",
    )
    bib.cited.add("moran1950")

    # Eq 9: LISA I_i
    add_numbered_equation(
        doc, refs, "eq_lisa",
        [
            OmmlHelper.sub([OmmlHelper._r("I")], [OmmlHelper._r("i")]), OmmlHelper._r(" = "),
            OmmlHelper.sub([OmmlHelper._r("z")], [OmmlHelper._r("i")]),
            OmmlHelper.nary("∑", [OmmlHelper._r("j")], [OmmlHelper._r("N")], [
                OmmlHelper.sub([OmmlHelper._r("w")], [OmmlHelper._r("ij")]),
                OmmlHelper.sub([OmmlHelper._r("z")], [OmmlHelper._r("j")]),
            ]),
        ],
        "donde z_i = (y_i − ȳ)/s_y es el valor estandarizado en la unidad i y su descomposición en cuadrantes HH, LL, HL y LH se evalúa mediante 999 permutaciones condicionales bajo control de tasa de falsos descubrimientos FDR (Anselin, 1995; Benjamini y Hochberg, 1995).",
    )
    bib.cited.update(["anselin1995", "benjamini1995"])

    # Eq 10: MGWR
    add_numbered_equation(
        doc, refs, "eq_mgwr",
        [
            OmmlHelper.sub([OmmlHelper._r("y")], [OmmlHelper._r("i")]), OmmlHelper._r(" = "),
            OmmlHelper.nary("∑", [OmmlHelper._r("k=0")], [OmmlHelper._r("p")], [
                OmmlHelper.sub([OmmlHelper._r("β")], [OmmlHelper._r("bw_k")]),
                OmmlHelper._r("("), OmmlHelper.sub([OmmlHelper._r("u")], [OmmlHelper._r("i")]), OmmlHelper._r(", "), OmmlHelper.sub([OmmlHelper._r("v")], [OmmlHelper._r("i")]), OmmlHelper._r(")"),
                OmmlHelper.sub([OmmlHelper._r("x")], [OmmlHelper._r("ik")]),
            ]),
            OmmlHelper._r(" + "), OmmlHelper.sub([OmmlHelper._r("ε")], [OmmlHelper._r("i")]),
        ],
        "donde y_i = ln(C_i + 1) es la cobertura logarítmica de máscaras en la celda i con centroide (u_i, v_i) ∈ EPSG:9377 y cada covariable k opera con un ancho de banda adaptativo propio bw_k calibrado mediante algoritmo de retroajuste (backfitting) con núcleo Bisquare (Fotheringham et al., 2002; Fotheringham et al., 2017).",
    )
    bib.cited.update(["fotheringham2002", "fotheringham2017"])

    # Eq 11: SDM
    add_numbered_equation(
        doc, refs, "eq_sdm",
        [
            OmmlHelper._r("y = ρWy + Xβ + WXθ + ε,   y = "),
            OmmlHelper.sup([OmmlHelper._r("(I − ρW)")], [OmmlHelper._r("−1")]),
            OmmlHelper._r("(Xβ + WXθ + ε)"),
        ],
        "donde ρ es el coeficiente autorregresivo espacial de la variable dependiente, θ captura los efectos contextuales de las covariables vecinas WX y el multiplicador denso (I − ρW)⁻¹ propaga perturbaciones a través de todo el grafo espacial (Anselin, 1988; LeSage y Pace, 2009).",
    )
    bib.cited.update(["anselin1988", "lesage2009"])

    # Eq 12: CAR / BYM / Leroux
    add_numbered_equation(
        doc, refs, "eq_bym",
        [
            OmmlHelper._r("y = Xβ + u + v,   "),
            OmmlHelper.sub([OmmlHelper._r("Q")], [OmmlHelper._r("Leroux", italic=False)]),
            OmmlHelper._r(" = λ(D − W) + (1 − λ)I"),
        ],
        "donde u representa el efecto latente espacialmente estructurado bajo campo aleatorio condicional intrínseco (ICAR, ∑ u_i = 0, matriz de precisión dispersa Q = D − W) y v ~ N(0, σ_v² I) captura el ruido local no estructurado; en la parametrización de Leroux, λ = 1 recupera ICAR puro y λ = 0 recupera independencia IID (Besag, 1974; Besag et al., 1991; Leroux et al., 2000).",
    )
    bib.cited.update(["besag1974", "besag1991", "leroux2000"])

    # ==================== CHAPTER 4 (TEMA 1.1) ====================
    add_heading(doc, "4. Hallazgos del Tema 1.1: Patrones de puntos y procesos marcados", level=1)
    add_heading(doc, "4.1. Centrografía direccional y migración ciclo de vida", level=2)
    p1c, p2c, p3c, p4c = bundle["part1_tables"]["centrography"]
    emit_rich(doc, refs, [
        "El análisis centrográfico en coordenadas proyectadas revela una asimetría sistemática en la distribución espacial de los sistemas convectivos a lo largo de su ciclo de vida (",
        ("REF", "tbl_centro"),
        " y ",
        ("REF", "fig_centro"),
        "). Mientras la iniciación (P1) presenta su centro medio en (4,707.42; 2,304.33) km con una distancia estándar ",
        ("I", "R_s"),
        " = 228.93 km, la disipación (P2) se desplaza aproximadamente 39.1 km hacia el oeste-noroeste hasta (4,676.17; 2,327.89) km, manteniendo una orientación predominante suroeste–noreste en su elipse desviacional estándar (θ = 61.87° en P1 y 65.44° en P2). Por el contrario, el instante de máxima intensidad de lluvia (P3 en Parte 1) exhibe la mayor compacidad territorial (",
        ("I", "R_s"),
        " = 207.72 km) y la mayor anisotropía entre conjuntos puntuales únicos (0.257).",
    ])

    add_styled_table(
        doc, refs, "tbl_centro",
        "Métricas centrográficas, distancia estándar y elipse SDE en EPSG:9377 (Parte 1)",
        ["Patrón", "n", "Centro medio (E, N km)", "Mediana esp. (km)", "R_s (km)", "θ SDE (°)", "Anisotropía", "Área Casco (km²)"],
        [
            [
                r["pattern"], f"{int(r['n_points']):,}",
                f"{r['mean_x_km']:.2f}, {r['mean_y_km']:.2f}",
                f"{r['median_x_km']:.2f}, {r['median_y_km']:.2f}",
                f"{r['std_distance_km']:.2f}", f"{r['sde_angle_deg']:.2f}",
                f"{r['anisotropy']:.3f}", f"{r['hull_area_km2']:,.1f}",
            ]
            for r in bundle["part1_tables"]["centrography"]
        ],
        [1.5, 1.5, 3.3, 3.2, 1.6, 1.6, 1.7, 2.1],
        right_align_cols={1, 4, 5, 6, 7},
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig02_centrografia_sde.png",
        "fig_centro",
        "Centrografía de primer orden: centros medios, medianas espaciales, radios R_s y elipses desviacionales estándar (±1σ) para P1, P2, P3 y P4.",
        width_cm=15.8,
    )

    add_heading(doc, "4.2. Cuadrantes recortados a W y sensibilidad al Problema de Unidad Areal Modificable (MAUP)", level=2)
    emit_rich(doc, refs, [
        "La partición exacta de la ventana ",
        ("I", "W"),
        " (Σ área = 296,021.12 km²) rechaza de manera categórica la hipótesis nula de distribución uniforme por cuadrantes bajo cualquier escala y geometría evaluada ",
        bib.cite_paren(["morisita1959", "openshaw1984"]),
        " (",
        ("REF", "tbl_maup"),
        " y ",
        ("REF", "fig_maup"),
        "). En la grilla cuadrada base de 50 km (130 celdas), P1 alcanza χ² = 3,575.76, razón varianza-media (VMR) de 35.01 e índice de Morisita de 1.300 (",
        ("I", "p"),
        "_MC = 0.001). Al variar la resolución de 25 km a 100 km, la VMR se multiplica por 9.6 veces (de 13.60 a 131.08), mientras que un desplazamiento de medio paso o una rotación de 15° eleva la VMR a 46.26 y 51.12 respectivamente, demostrando la sensibilidad de las métricas de agregación ante el MAUP.",
    ])

    add_styled_table(
        doc, refs, "tbl_maup",
        "Resultados de conteo por cuadrantes y matriz de sensibilidad MAUP en P1 (M = 999)",
        ["Variante / Geometría", "Celdas", "χ² observado", "VMR", "Morisita (I_δ)", "p_MC", "Celdas E < 5 (%)"],
        [
            [
                f"{r['variant_id']} ({r['grid_type']} {r['cell_size_km']:.0f} km)",
                f"{int(r['n_cells'])}", f"{r['chi2']:,.2f}",
                f"{r['vmr']:.2f}", f"{r['morisita']:.3f}", f"{r['p_mc']:.3f}", f"{r['pct_expected_lt_5']:.2f}",
            ]
            for r in bundle["part1_tables"]["maup"]
        ],
        [4.8, 1.5, 2.5, 1.8, 2.0, 1.5, 2.4],
        right_align_cols={1, 2, 3, 4, 5, 6},
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig03_cuadrantes_maup.png",
        "fig_maup",
        "Distribución espacial por cuadrantes recortados a W (cuadrícula de 50 km, malla hexagonal y sensibilidad MAUP en P1).",
        width_cm=15.8,
    )

    add_heading(doc, "4.3. Estimación de densidad de kernel (KDE) y razón de Nadaraya–Watson", level=2)
    emit_rich(doc, refs, [
        "La estimación continua de intensidad mediante kernel gaussiano (",
        ("I", "h"),
        " = 25 km) sobre malla de 5×5 km (11,852 píxeles válidos en ",
        ("I", "W"),
        ") conserva la masa esperada dentro del 2.11 % al 2.73 % tras aplicar la corrección de borde de Diggle (",
        ("REF", "fig_kde"),
        "). La densidad máxima de iniciación P1 alcanza 0.1153 eventos/km² (media 0.0397 eventos/km²), mientras que la superficie de ocupación normalizada de P4 por ",
        ("I", "T"),
        "_válido = 80,193 h alcanza un máximo de 1.49 × 10⁻⁵ observaciones/(km²·h). Por su parte, el cociente suavizado de Nadaraya–Watson (",
        ("REF", "eq_nw"),
        ") para la precipitación máxima en el pico convectivo oscila entre 13.30 y 40.61 mm/h a través del dominio.",
    ])

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig04_kde_comparativo.png",
        "fig_kde",
        "Superficies KDE con corrección de Diggle (h = 25 km, EPSG:9377) para P1, P2, P3, ocupación temporal P4 y razón de Nadaraya–Watson.",
        width_cm=15.8,
    )

    add_heading(doc, "4.4. Vecino más cercano y separación de la pseudorreplicación lagrangiana", level=2)
    emit_rich(doc, refs, [
        "El contraste entre las realizaciones independientes por trayectoria (P1, P2, P3) y la serie lagrangiana completa de pasos horarios (P4 en Parte 1) cuantifica rigurosamente el sesgo por pseudorreplicación temporal (",
        ("REF", "tbl_nn"),
        " y ",
        ("REF", "fig_nn"),
        "). En los conjuntos independientes, el índice de Clark–Evans ",
        ("I", "R"),
        " vale 0.640 en P1 (",
        ("I", "z"),
        " = −72.42, ",
        ("I", "d̄"),
        "₁ = 1.628 km), 0.653 en P2 y 0.670 en P3; en contraste, incluir simultáneamente los 108,484 pasos horarios colapsa la distancia mediana ",
        ("I", "d"),
        "₁ a 0.000026 km (coincidencia en la malla de 0.1°) y reduce ",
        ("I", "R"),
        " hasta 0.201 (",
        ("I", "z"),
        " = −495.40). La descomposición explícita de vecinos verifica una distancia media intra-trayectoria de 23.10 km (mediana 17.06 km) frente a 0.167 km inter-trayectoria.",
    ])

    add_styled_table(
        doc, refs, "tbl_nn",
        "Distancias al vecino más cercano e índice Clark–Evans con corrección de Donnelly",
        ["Conjunto", "n", "d̄₁ (km)", "Mediana d₁ (km)", "E[d₁] Donnelly (km)", "R_CE", "Estadístico z", "Modo de cálculo"],
        [
            [
                r["pattern"], f"{int(r['n_points']):,}", f"{r['mean_d1_km']:.3f}",
                f"{r['median_d1_km']:.6f}" if r["median_d1_km"] < 0.01 else f"{r['median_d1_km']:.3f}",
                f"{r['expected_d1_donnelly_km']:.3f}", f"{r['clark_evans_R']:.3f}",
                f"{r['clark_evans_z']:.2f}", r["mode"],
            ]
            for r in bundle["part1_tables"]["nearest_neighbor"]
        ],
        [1.6, 1.6, 1.7, 2.2, 2.4, 1.5, 2.0, 3.5],
        right_align_cols={1, 2, 3, 4, 5, 6},
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig05_vecino_cercano_p4.png",
        "fig_nn",
        "Separación de distancias al vecino más cercano en P4 (intra-trayectoria vs. inter-trayectoria) y comparación del índice R_CE.",
        width_cm=15.6,
    )

    add_heading(doc, "4.5. Análisis de segundo orden (CSR e IPP) e inferencia Monte Carlo", level=2)
    emit_rich(doc, refs, [
        "La evaluación integrada mediante ",
        ("I", "spatstat"),
        " 3.6-2 y ",
        ("I", "GET"),
        " 1.0-9 ",
        bib.cite_paren(["baddeley2005", "myllymaki2017", "myllymaki2024"]),
        " sobre ",
        ("I", "r"),
        " ∈ [0, 120] km con ",
        ("I", "M"),
        " = 999 réplicas ejecutó 41 pruebas formales de hipótesis (",
        ("REF", "tbl_hyp"),
        " y ",
        ("REF", "fig_sec_order"),
        "). Tanto bajo hipótesis nula homogénea (CSR) como bajo procesos de Poisson inhomogéneos (IPP con fondo ",
        ("I", "h"),
        "_bg = 130 km), las pruebas globales MAD, DCLF y GET_erl rechazan ",
        ("I", "H"),
        "₀ de forma consistente en P1, P2 y P3 (",
        ("I", "p"),
        "_emp = 0.001). Adicionalmente, el remuestreo espacial mediante desplazamiento toroidal por bloques completos de ",
        ("I", "track_id"),
        " en P4 (50 km, ",
        ("I", "T"),
        "_obs = 10,819.98, ",
        ("I", "p"),
        " = 0.001) confirma que la interacción de corto alcance persiste incluso al preservar intacta la estructura lagrangiana de cada tormenta.",
    ])

    hyp_sel_ids = {
        "P1_L_hom_mad", "P1_L_inhom_mad", "P1_L_inhom_get_erl",
        "P2_L_inhom_mad", "P3_L_inhom_mad", "P4_toroidal_track_50km",
        "P4_perm_track_max_pp", "P1_Kmark_max_pp_mad", "P1_Lcross_pp10_get_erl",
        "P2_Lcross_pp10_mad", "P3_Lcross_pp10_get_erl",
    }
    hyp_rows_sel = [r for r in bundle["part1_tables"]["hypothesis_sample"] if r["test_id"] in hyp_sel_ids]
    add_styled_table(
        doc, refs, "tbl_hyp",
        "Selección representativa de pruebas de hipótesis de segundo orden y procesos marcados (de 41 ejecutadas; M = 999)",
        ["ID Prueba", "Patrón", "Función / Estadístico", "Modelo nulo", "Test global", "T_obs", "p_emp", "Decisión"],
        [
            [
                r["test_id"], r["pattern"], r["function"], r["null_model"],
                r["global_test"], f"{r['T_obs']:,.3f}", f"{r['p_empirical']:.3f}", r["decision"],
            ]
            for r in hyp_rows_sel
        ],
        [3.1, 1.3, 2.3, 2.6, 1.9, 1.9, 1.3, 2.1],
        right_align_cols={5, 6},
        font_size_pt=7.8,
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig06_segundo_orden_hom_inhom.png",
        "fig_sec_order",
        "Funciones de segundo orden L(r) − r homogéneas (CSR) e inhomogéneas (IPP, h_bg = 130 km) con envolventes globales al 95 % para P1, P2 y P3.",
        width_cm=15.8,
    )

    add_heading(doc, "4.6. Procesos marcados, salvaguarda de clase degenerada y agrupamiento", level=2)
    emit_rich(doc, refs, [
        "El análisis de marcas físicas —excluyendo estrictamente las coordenadas del vector de marcas— verifica correlación positiva moderada entre el área nubosa ",
        ("I", "area_tb"),
        " y la intensidad ",
        ("I", "max_pp"),
        " (Spearman ρ = 0.310 en P1 y 0.434 en P3, ",
        ("I", "p"),
        " < 10⁻¹⁰⁰), rechazo del etiquetado aleatorio en ",
        ("I", "K"),
        "_mark (",
        ("I", "max_pp"),
        ", ",
        ("I", "p"),
        " = 0.001) y diferenciación por envolventes globales ",
        ("I", "GET_erl"),
        " entre regímenes ",
        ("I", "pp_10rate"),
        " (",
        ("REF", "fig_marked"),
        "). Las tres pruebas bivariadas sobre ",
        ("I", "tb_overshoot"),
        " fueron bloqueadas de manera trazable por salvaguarda estadística al registrarse una única observación en la clase minoritaria (",
        ("I", "n"),
        " = 1). En el dominio de agrupamiento, DBSCAN métrico (",
        ("I", "eps"),
        " = 15.0 km, ",
        ("I", "minPts"),
        " = 5; codo ",
        ("I", "k-dist"),
        " ≈ 12.42 km) delimita 2 núcleos densos con apenas 0.29 % de ruido en P1, diferenciándose conceptualmente tanto de los objetos lagrangianos ",
        ("I", "track_id"),
        " como de las superficies continuas KDE (",
        ("REF", "tbl_contraste_db"),
        ", ",
        ("REF", "fig_dbscan"),
        " y ",
        ("REF", "fig_hdb_km"),
        ").",
    ])

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig07_patrones_marcados_kcross.png",
        "fig_marked",
        "Análisis de procesos marcados: correlación espacial K_mark(max_pp) y diferencia bivariada L_cross(r) − r según régimen pp_10rate.",
        width_cm=15.6,
    )

    add_styled_table(
        doc, refs, "tbl_contraste_db",
        "Diferenciación conceptual y operativa entre trayectoria lagrangiana, KDE y DBSCAN métrico",
        ["Método", "Concepto / Naturaleza", "Soporte espacial", "Manejo de ruido y bordes"],
        [
            [r["method"], r["concept"], r["spatial_support"], f"{r['noise_concept']}. {r['edge_treatment']}"]
            for r in bundle["part1_tables"]["dbscan_contrast"]
        ],
        [2.7, 4.3, 4.3, 5.2],
        font_size_pt=8.0,
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig08_dbscan_estabilidad.png",
        "fig_dbscan",
        "Curvas k-dist y estabilidad de particiones DBSCAN métrico en EPSG:9377 (P1, P2 y P3).",
        width_cm=15.6,
    )

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig_clustering_hdbscan_kmeans.png",
        "fig_hdb_km",
        "Extensiones de agrupamiento (HDBSCAN multi-escala, perfil de silueta K-Means en marcas) y densidad puntual en los 10 principales polígonos GADM.",
        width_cm=15.8,
    )

    add_heading(doc, "4.7. Estratificación temporal y matriz de sensibilidad en once ejes", level=2)
    emit_rich(doc, refs, [
        "La estratificación temporal por hora local colombiana (UTC−5) documenta un pronunciado ciclo diurno convectivo (",
        ("REF", "fig_sens"),
        "): la iniciación P1 alcanza su máximo vespertino a las 16 h HL (1.406 × 10⁻⁶ sistemas/(km²·h)), seguida por las 15 h HL (1.281 × 10⁻⁶) y las 17 h HL (1.242 × 10⁻⁶), frente a mínimos matutinos entre las 08 h y 10 h HL (~1.97–2.18 × 10⁻⁷ sistemas/(km²·h)). En la matriz de sensibilidad de 11 ejes (77 variantes evaluadas con cero valores nulos), la tendencia al agrupamiento se mantiene estable al recortar los 25 km perimetrales (",
        ("I", "R"),
        " = 0.698 vs. 0.640 base), excluir máscaras que tocan fronteras (",
        ("I", "R"),
        " = 0.691) o remover trayectorias censuradas por lote (",
        ("REF", "tbl_sens"),
        ").",
    ])

    add_styled_table(
        doc, refs, "tbl_sens",
        "Extracto de la matriz de sensibilidad en ejes representativos (sobre 77 variantes en P1)",
        ["Eje de sensibilidad", "Variante", "n", "Métrica", "Valor", "Base", "Δ (%)", "Estabilidad"],
        [
            [
                r["axis_name"], r["variant_id"], f"{int(r['n_points']):,}",
                r["metric_name"], f"{r['metric_value']:.4f}", f"{r['baseline_value']:.4f}",
                f"{r['delta_pct']:+.2f} %", r["stability"],
            ]
            for r in bundle["part1_tables"]["sensitivity_summary"]
        ],
        [3.1, 3.0, 1.4, 2.2, 1.7, 1.7, 1.7, 1.7],
        right_align_cols={2, 4, 5, 6},
        font_size_pt=7.8,
    )

    add_embedded_figure(
        doc, refs,
        PART1_FIG_DIR / "fig09_estratificacion_temporal_sensibilidad.png",
        "fig_sens",
        "Ciclo diurno (UTC−5), estacionalidad, estratificación espacial y matriz de sensibilidad multiparamétrica de la Parte 1.",
        width_cm=15.6,
    )

    # ==================== CHAPTER 5 (TEMA 1.2 GLM) ====================
    add_heading(doc, "5. Hallazgos del Tema 1.2: Modelos Lineales Generalizados en malla 20×20 km", level=1)
    emit_rich(doc, refs, [
        "Con el propósito de cuantificar la respuesta de la recurrencia convectiva y la ocurrencia de eventos extremos frente a gradientes espaciales y atributos físicos sobre la malla regular de 20×20 km (",
        ("I", "n"),
        " = 775 celdas), se ajustaron cinco familias de Modelos Lineales Generalizados para los siete conjuntos del catálogo paramétrico ",
        bib.cite_paren(["mccullagh1989", "lambert1992"]),
        " (",
        ("REF", "tbl_glm_all"),
        " y ",
        ("REF", "fig_glm_sintesis"),
        "). La regresión lineal Gaussiana sobre ",
        ("I", "log(conteo + 1)"),
        " explica entre el 49.19 % (P6.1) y el 81.25 % (P3 ocupación) de la varianza agregada, pero incumple el supuesto de normalidad residual en P1 (Shapiro–Wilk ",
        ("I", "W"),
        " = 0.9845, ",
        ("I", "p"),
        " < 0.001), motivando el tránsito hacia enlaces binarios y distribuciones discretas de conteo.",
    ])

    add_styled_table(
        doc, refs, "tbl_glm_all",
        "Síntesis comparativa de las cinco familias GLM en los siete conjuntos del catálogo (n = 775 celdas)",
        ["Conjunto", "Gaussiano OLS R²", "Logístico AUC ROC", "Dispersión Poisson φ̂", "Parámetro NB α̂", "Mejor AIC extremos P90"],
        [
            [
                r["dataset"], f"{r['ols_r2']:.4f}", f"{r['logit_auc']:.4f}",
                f"{r['poisson_disp']:.2f}", f"{r['nb_alpha']:.4f}", f"{r['zinb_best_aic']:.1f} (ZINB)",
            ]
            for r in bundle["glm_summary"]
        ],
        [2.2, 2.7, 2.7, 2.8, 2.5, 3.6],
        right_align_cols={1, 2, 3, 4, 5},
    )

    emit_rich(doc, refs, [
        "La discriminación logística binaria del objetivo ",
        ("I", "alta_recurrencia"),
        " supera el umbral de 0.80 en los siete conjuntos evaluados, oscilando entre AUC = 0.8147 en P1 (prevalencia 53.16 %, 412 de 775 celdas, puntaje Brier = 0.1733, pseudo-",
        ("I", "R"),
        "² de Nagelkerke = 0.4102) y 0.9253 en sistemas de larga duración P6.2. En cuanto a los conteos brutos de iniciación P1 (media = 14.88, varianza = 136.06, VMR = 9.14, 8.4 % de ceros), la regresión Poisson exhibe severa sobredispersión (φ̂ = 6.44, prueba de Cameron–Trivedi ",
        ("I", "t"),
        " = 14.82, ",
        ("I", "p"),
        " < 0.001, AIC = 8,292.3), que es corregida por el modelo Binomial Negativo NB2 (α̂ = 0.4871, AIC = 5,533.8, ΔAIC = −2,758.5, inflando errores estándar en factor promedio 3.09×).",
    ])

    emit_rich(doc, refs, [
        "El contraste crítico emerge en el régimen de eventos extremos ",
        ("I", "extremos_p90"),
        " (",
        ("I", "max_pp"),
        " ≥ 24.68 mm/h en P1), donde la proporción de celdas con cero eventos asciende al 40.6 % (315 de 775 celdas) (",
        ("REF", "tbl_glm_zi"),
        " y ",
        ("REF", "fig_glm_mapas"),
        "). Mientras el modelo Poisson predice apenas 250.0 ceros (error de −65.0 celdas, AIC = 2,525.4), tanto Binomial Negativa (AIC = 2,372.7; 311.5 ceros) como ZINB (AIC = 2,371.6; 310.7 ceros predichos; prueba de Vuong ",
        ("I", "z"),
        " = −2.88 frente a ZIP) reproducen fielmente el exceso de ceros observado, situando los máximos predichos a lo largo del litoral pacífico chocoano.",
    ])

    add_styled_table(
        doc, refs, "tbl_glm_zi",
        "Torneo de modelos de conteo y exceso de ceros en iniciación P1 (régimen extremos_p90 ≥ 24.68 mm/h; 315 ceros obs.)",
        ["Modelo", "Log-verosimilitud", "AIC", "BIC", "Ceros predichos", "Error ceros", "RMSE", "MAE"],
        [
            [
                r["model"], f"{r['log_likelihood']:.2f}", f"{r['aic']:.1f}",
                f"{r['bic']:.1f}", f"{r['pred_zeros']:.1f}", f"{r['zero_error']:+.1f}",
                f"{r['rmse']:.3f}", f"{r['mae']:.3f}",
            ]
            for r in bundle["glm_p1"]["zi_extremos_tournament"]
        ],
        [4.5, 2.2, 1.5, 1.5, 2.0, 1.8, 1.5, 1.5],
        right_align_cols={1, 2, 3, 4, 5, 6, 7},
    )

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig10_glm_sintesis_comparativa.png",
        "fig_glm_sintesis",
        "Comparación de desempeño entre los cinco Modelos Lineales Generalizados a través de los siete conjuntos del catálogo (P1–P6.2).",
        width_cm=15.8,
    )

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig11_glm_mapas_p1.png",
        "fig_glm_mapas",
        "Superficies espaciales predichas para iniciación convectiva P1 (Gaussiano OLS, probabilidad Logística y conteo extremo ZINB ≥ P90).",
        width_cm=15.8,
    )

    # ==================== CHAPTER 6 (TEMA 2 AREAL) ====================
    add_heading(doc, "6. Hallazgos del Tema 2: Datos areales, heterogeneidad y dependencia espacial", level=1)
    add_heading(doc, "6.1. Geovisualización areal y clasificación de coropletas (Cap. 11)", level=2)
    emit_rich(doc, refs, [
        "El análisis areal del Tema 2 evalúa la cobertura equivalente de las máscaras poligonales reales (",
        ("I", "mask_cov_equiv"),
        ") agregada sobre la malla de 775 celdas (rango en P1: 41.06 a 645.00, mediana = 257.25) y sobre los 24 polígonos GADM reales dentro de ",
        ("I", "W"),
        " (",
        ("REF", "fig_areal_choro"),
        "). Entre los nueve algoritmos de clasificación de intervalos evaluados sobre cinco clases, ",
        ("I", "Fisher–Jenks"),
        " óptimo (",
        ("I", "GADF"),
        " = 0.7490, ",
        ("I", "ADCM"),
        " = 18,926.9) y ",
        ("I", "NaturalBreaks"),
        " (0.7490) maximizan la homogeneidad intraclase, superando a Cuantiles (0.7111), Intervalos Iguales (0.7127) y Head–Tail Breaks (0.6217). En el visor interactivo del Cap. 11, la superposición de las 12 máscaras poligonales individuales se conserva desactivada por defecto para preservar la lectura limpia de la coropleta areal.",
    ])

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig12_areal_coropletas_cap11.png",
        "fig_areal_choro",
        "Coropletas de cobertura areal equivalente de máscaras en P1 sobre malla 20×20 km y 24 polígonos GADM junto con eficiencia GADF.",
        width_cm=15.8,
    )

    add_heading(doc, "6.2. Matrices de pesos W, Join Counts y análisis LISA (Cap. 12–13)", level=2)
    emit_rich(doc, refs, [
        "La autocorrelación espacial global es intensamente positiva bajo las seis definiciones de matriz de pesos ",
        ("I", "W"),
        " estandarizadas por fila en P1 (",
        ("REF", "tbl_weights"),
        " y ",
        ("REF", "fig_lisa"),
        "): el índice I de Moran alcanza 0.9327 con contigüidad Queen (",
        ("I", "z"),
        " = 49.98, ",
        ("I", "p"),
        " = 0.001), 0.9540 con Rook y 0.9491 con KNN4, verificándose en el 100 % de los casos el invariante algebraico max|",
        ("I", "Wz"),
        "| ≤ max|",
        ("I", "z"),
        "|. El contraste binario ",
        ("I", "Join Counts"),
        " sobre la mediana confirma 1,319 uniones Negro–Negro observadas frente a 734.8 esperadas bajo aleatoriedad espacial, mientras que el correlograma por anillos de 50 km exhibe decaimiento monotónico desde I = 0.8712 (0–50 km) hasta valores negativos regionales más allá de 250 km.",
    ])

    w_labels = {
        "queen": "Contigüidad Queen (lados + vértices)",
        "rook": "Contigüidad Rook (solo lados)",
        "knn4": "k = 4 vecinos más cercanos",
        "knn8": "k = 8 vecinos más cercanos",
        "dist": "Banda de distancia inversa",
        "kernel": "Núcleo adaptativo triangular",
    }
    add_styled_table(
        doc, refs, "tbl_weights",
        "Autocorrelación global I de Moran y estadística binaria Join Counts en P1 según esquema W (775 celdas; 999 perm.)",
        ["Esquema W", "I de Moran", "z simulado", "p_sim", "Pares BB obs.", "E[BB] esperado", "Pares mixtos BW"],
        [
            [
                w_labels.get(wk, wk), f"{wv['moran_I']:.4f}", f"{wv['moran_z']:.2f}",
                f"{wv['moran_p']:.3f}", f"{wv['bb']:.0f}", f"{wv['mean_bb']:.1f}", f"{wv['bw']:.0f}",
            ]
            for wk, wv in bundle["areal_p1_weights_grid"].items()
        ],
        [4.8, 1.9, 1.9, 1.5, 2.1, 2.2, 2.1],
        right_align_cols={1, 2, 3, 4, 5, 6},
    )

    emit_rich(doc, refs, [
        "La descomposición local LISA ",
        bib.cite_paren(["anselin1995", "benjamini1995"]),
        " bajo contigüidad Queen en P1 identifica 200 celdas HH crudas y 135 celdas LL crudas; al controlar multiplicidad mediante Benjamini–Hochberg (FDR, α = 0.05) permanecen 170 núcleos cálidos HH y 119 núcleos fríos LL (0 atípicos HL/LH), centrados en el departamento del Chocó y la vertiente del Pacífico, así como un foco secundario en el Catatumbo–Zulia. Por su parte, la corrección conservadora de Bonferroni arroja 0 celdas significativas porque el umbral crítico α / 775 = 6.45 × 10⁻⁵ es inferior a la resolución mínima alcanzable con 999 permutaciones Monte Carlo (",
        ("I", "p"),
        "_min = 0.001).",
    ])

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig13_areal_moran_lisa_cap12_13.png",
        "fig_lisa",
        "Diagrama de dispersión de Moran, correlograma de 50 km, mapa LISA con control FDR (P1) y sensibilidad al control múltiple en núcleos HH.",
        width_cm=15.8,
    )

    add_heading(doc, "6.3. Heterogeneidad espacial: OLS, regímenes, multinivel y MGWR (Cap. 14–16)", level=2)
    emit_rich(doc, refs, [
        "La regresión OLS global sobre la cobertura logarítmica de máscaras ",
        ("I", "ln(C_i + 1)"),
        " en P1 explica apenas ",
        ("I", "R"),
        "² = 0.3815 (AIC = 840.31) y deja residuos fuertemente autocorrelacionados (Moran I = 0.8918, ",
        ("I", "z"),
        " = 49.41, ",
        ("I", "p"),
        " < 0.001) junto con heterocedasticidad severa (Koenker–Bassett = 200.90) (",
        ("REF", "fig_het"),
        "). Las pruebas diagnósticas de Multiplicadores de Lagrange (LM-Lag = 2,297.94; LM-Error = 2,285.51; Robust LM-Lag = 22.16; Robust LM-Error = 9.73; LM-SARMA = 2,307.67) señalan la rama ",
        ("I", "BOTH_RLM"),
        ", indicando coexistencia de dependencia en el rezago y en el término de error.",
    ])
    emit_rich(doc, refs, [
        "Al modelar explícitamente la heterogeneidad territorial mediante cinco regímenes fisiográficos (Andes Occidentales, Andes Orientales, Caribe–Bajo Magdalena, Pacífico–Chocó y Sector Marítimo), la prueba global de Chow confirma rupturas estructurales altamente significativas (Chow = 1,708.08, ",
        ("I", "p"),
        " < 0.001) ",
        bib.cite_paren(["chow1960"]),
        ", invirtiendo el signo de la pendiente de distancia a la costa desde −1.122 en Pacífico–Chocó hasta +1.104 en Andes Orientales. En la formulación jerárquica multinivel sobre los 24 polígonos GADM, la correlación intraclase nula es ICC = 0.6986 (69.9 % de la varianza reside entre departamentos) y la especificación completa de intercepto y pendiente aleatoria (MLM RI+RS) alcanza ",
        ("I", "R"),
        "²/ICC = 0.9081 (AIC = 221.34; LRT = 491.68 frente a OLS).",
    ])
    emit_rich(doc, refs, [
        "Cuando los parámetros varían de forma continua en el espacio mediante GWR adaptativo (ancho ",
        ("I", "k"),
        " = 36 vecinos, ENP = 146.2) y MGWR multiescala (anchos [47, 46, 47, 47], ENP = 97.53) ",
        bib.cite_paren(["fotheringham2002", "fotheringham2017"]),
        ", la bondad de ajuste asciende a ",
        ("I", "R"),
        "² ajustado = 0.9701 (AICc = −1,318.68) en GWR y 0.9574 (AICc = −1,127.52; RSS = 7.94) en MGWR (",
        ("REF", "tbl_het"),
        "). Como documenta la discrepancia ",
        ("B", "D6"),
        ", aunque el resumen JSON reporta 0.0 para la suma residual de cuadrados de GWR, el recálculo exacto sobre sus residuos locales verifica RSS = 5.1774, manteniéndose además autocorrelación residual positiva moderada (I = 0.3384 en GWR y 0.5167 en MGWR) que justifica modelos autorregresivos explícitos.",
    ])

    gwr_comp = bundle["areal_p1_heterogeneity"]["gwr_comparison"]
    add_styled_table(
        doc, refs, "tbl_het",
        "Escalera de máxima verosimilitud (Cap. 15) y comparación GWR / MGWR en P1 (log_cov, n = 775)",
        ["Familia / Especificación", "Parámetro / Complejidad", "R² / ICC", "AIC / AICc", "Moran I residual"],
        [
            [r["model"], "Global (7 params.)", f"{r['r2_or_icc']:.4f}", f"{r['aic']:.2f}", f"{r['moran_resid']:.4f}"]
            for r in bundle["areal_p1_heterogeneity"]["ml_ladder"]
        ] + [
            [
                gwr_comp[1]["model"], f"bw={gwr_comp[1]['bw']} (ENP={gwr_comp[1]['enp']})",
                f"{gwr_comp[1]['r2_adj']:.4f} (adj)", f"{gwr_comp[1]['aicc']:.2f}", f"{gwr_comp[1]['moran_resid_i']:.4f}",
            ],
            [
                gwr_comp[2]["model"], f"bw={gwr_comp[2]['bw']} (ENP={gwr_comp[2]['enp']})",
                f"{gwr_comp[2]['r2_adj']:.4f} (adj)", f"{gwr_comp[2]['aicc']:.2f}", f"{gwr_comp[2]['moran_resid_i']:.4f}",
            ],
        ],
        [5.2, 4.0, 2.4, 2.4, 2.5],
        right_align_cols={2, 3, 4},
        note="Para GWR adaptativo Bisquare, el RSS recomputado desde resid_gwr es 5.1774 (ver Discrepancia D6).",
    )

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig14_areal_heterogeneidad_cap14_16.png",
        "fig_het",
        "Residuos OLS globales, cinco regímenes fisiográficos (Chow), escalera ML de heterogeneidad y pendiente local MGWR de distancia a la costa (P1).",
        width_cm=15.8,
    )

    add_heading(doc, "6.4. Dependencia espacial: taxonomía SAR (8 modelos) y modelos CAR/BYM (Cap. 17–18)", level=2)
    emit_rich(doc, refs, [
        "La estimación por máxima verosimilitud de la taxonomía completa de ocho modelos autorregresivos ",
        bib.cite_paren(["anselin1988", "lesage2009"]),
        " confirma mejoras sustanciales frente a OLS (AIC = 840.31) y SLX (AIC = 748.99) al incorporar el multiplicador global o la estructura autorregresiva del error (",
        ("REF", "tbl_dep"),
        " y ",
        ("REF", "fig_dep"),
        "). Tanto SDM (ρ = 0.9988, AIC = −1,907.34, Moran residual = 0.3269) como SAC (ρ = 0.5902, λ = 0.9850, AIC = −1,986.47) capturan la difusión espacial regional. Aunque el modelo general GNS arroja el menor AIC numérico (−2,197.55), la auditoría técnica señala explícitamente su débil identificabilidad empírica (",
        ("I", "weakly_identified = true"),
        ", discrepancia D4), reflejada en un incremento espurio del Moran residual hasta 0.6343.",
    ])
    emit_rich(doc, refs, [
        "Desde la perspectiva bayesiana y markoviana condicional ",
        bib.cite_paren(["besag1974", "besag1991", "leroux2000"]),
        ", la comparación estructural sobre los 24 departamentos demuestra que la matriz de precisión dispersa CAR ",
        ("I", "Q = D − W"),
        " posee únicamente 20.8 % de entradas distintas de cero, frente al 100.0 % de densidad de la matriz de covarianzas inducida Σ_SAR. En P1, la incorporación del campo latente estructurado reduce la autocorrelación residual de Moran desde 0.8918 (Gaussiano IID, AIC = 842.31) hasta 0.6567 en CAR Propio (ρ_CAR = 0.980, AIC = −921.37) y 0.3108 tanto en ICAR Intrínseco (AIC = −1,176.78) como en BYM (AIC = −1,174.78), mientras el parámetro óptimo de mezcla de Leroux converge a λ = 1.000 (estructura ICAR pura).",
    ])

    dep_rows = [
        [
            m["key"], m["spillover_type"],
            f"ρ={m['rho']:.4f} / λ={m['lambda']:.4f}",
            f"{m['aic']:.2f}", f"{m['moran_resid_i']:.4f}",
            "N/D (ρ→1)" if m["r2"] == 0.0 and m["key"] not in ("OLS", "SLX") else f"{m['r2']:.4f}",
        ]
        for m in bundle["areal_p1_sar_tournament"]
    ] + [
        [
            f"CAR:{m['key']}", m["label"], m["param_desc"],
            f"{m['aic']:.2f}", f"{m['moran_resid_i']:.4f}", f"{m['r2_fit']:.4f}",
        ]
        for m in bundle["areal_p1_car"]["tournament"] if m["key"] != "IID"
    ]
    add_styled_table(
        doc, refs, "tbl_dep",
        "Torneo de modelos de dependencia espacial SAR (Cap. 17) y Markovianos CAR/BYM (Cap. 18) en P1 (log_cov)",
        ["Modelo", "Tipo de derrame / Estructura", "Parámetros espaciales", "AIC", "Moran I resid.", "R² / Ajuste"],
        dep_rows,
        [2.7, 4.1, 3.4, 2.0, 2.1, 2.2],
        right_align_cols={3, 4, 5},
        font_size_pt=7.8,
        note="GNS porta bandera weakly_identified=True (D4); ICAR y BYM muestran R²_fit=1.000 por absorción total en û_i (Var(u)=0.2445, Var(v)=0.0000).",
    )

    add_embedded_figure(
        doc, refs,
        FIG_DIR / "fig15_areal_dependencia_sar_car_cap17_18.png",
        "fig_dep",
        "Taxonomía SAR de 8 modelos, contraste de dispersión matricial Σ_SAR vs. Q_CAR, reducción del Moran residual y campo latente BYM en P1.",
        width_cm=15.8,
    )

    # ==================== CHAPTER 7 (VALIDACIÓN) ====================
    add_heading(doc, "7. Validación integral, paridad curricular e incertidumbre", level=1)
    emit_rich(doc, refs, [
        "La validación técnica del ecosistema completo superó todas las compuertas automatizadas sin intervención manual ni relajación de aserciones (",
        ("REF", "tbl_qa_summary"),
        "). La auditoría determinista de paridad curricular obtuvo calificación PASS (12/12), verificando la ausencia total de métricas puntuales o técnicas fuera de temario en los tres archivos JSON de datos areales, la consistencia geométrica de los 24 polígonos GADM reales y el cumplimiento estricto del invariante de estandarización de pesos en todos los conjuntos ",
        ("I", "P1–P6.2"),
        ". Asimismo, la batería de pruebas de software aprobó en Python, TypeScript/Vitest, Rust/Cargo y Chrome sin cabeza sobre las 19 vistas del tablero.",
    ])

    add_styled_table(
        doc, refs, "tbl_qa_summary",
        "Resumen consolidado de verificaciones ejecutadas en el repositorio y el tablero interactivo",
        ["Componente / Suite", "Alcance verificado", "Resultado observado"],
        [
            ["Suite unitaria y E2E Python (Parte 1)", "tests/test_point_patterns/ y tests/e2e/ (--e2e-strict)", "43/43 unitarias y 240/240 E2E aprobadas (documentado)"],
            ["Compilación libro científico MyST", "XeLaTeX sobre book/ (8 capítulos, 59 refs.)", "63 páginas compiladas, cero marcadores sin resolver (documentado)"],
            ["Auditoría de paridad Tema 1–Tema 2", "dashboard/scripts/audit_mentor_parity.py", "PASS (12/12 compuertas); 0 fugas en Tema 2 (verificado)"],
            ["Frontend TypeScript + Vitest + Vite", "dashboard/web (imrdc.test.tsx y bundle dist)", "tsc exit 0; 11/11 pruebas Vitest; build OK (verificado)"],
            ["Servidor API Rust (Axum)", "dashboard/server (cargo test)", "7/7 pruebas aprobadas (verificado)"],
            ["QA visual y DOM en Chrome headless", "19 vistas (inicio + cap1–cap18) en puerto 3200", "19/19 OK; 0 errores consola/HTTP/excepciones (verificado)"],
        ],
        [4.8, 5.7, 6.0],
    )

    # ==================== CHAPTER 8 (DISCUSIÓN) ====================
    add_heading(doc, "8. Discusión comparativa y limitaciones metodológicas", level=1)
    emit_rich(doc, refs, [
        "La convergencia de evidencia entre el enfoque puntual (Tema 1.1), el paramétrico en malla regular (Tema 1.2) y el areal poligonal (Tema 2) confirma que la actividad convectiva sobre Colombia dista de ser espacialmente homogénea y obedece a acoplamientos geográficos diferenciados entre la cuenca del Pacífico–Chocó, los valles interandinos y el Caribe–Bajo Magdalena ",
        bib.cite_paren(["robledo2024", "grekousis2020"]),
        ". La migración WNW observada entre iniciación y disipación (~39.1 km), junto con la concentración de máximos extremos ZINB y núcleos LISA HH sobre la franja pacífica y estribaciones occidentales, es consistente con la advección zonal de mesoescala y el forzamiento orográfico-costero; sin embargo, al carecer de covariables dinámicas externas (cizalladura vertical, CAPE o transporte de humedad), los resultados se formulan estrictamente como asociaciones espacio-estadísticas verificadas y no como relaciones causales directas.",
    ])
    emit_rich(doc, refs, [
        "Desde el punto de vista metodológico, el estudio demuestra la necesidad de separar explícitamente tres trampas inferenciales frecuentes en climatología satelital ",
        bib.cite_paren(["wasserstein2016", "baddeley2015", "bivand2013"]),
        ". En primer lugar, tratar pasos horarios lagrangianos como eventos puntuales independientes (P4 en Parte 1 vs. P1–P3) artificialmente triplica la apariencia de agrupamiento (",
        ("I", "R"),
        " = 0.201 vs. 0.640). En segundo lugar, ajustar modelos Poisson o OLS areales ignorando la sobredispersión (φ̂ = 6.44–56.34), el exceso de ceros extremos (40.6 %) o la no estacionariedad regional (Chow = 1,708.08) produce errores estándar severamente subestimados y residuos con Moran ",
        ("I", "I"),
        " ≈ 0.89. En tercer lugar, la selección de modelos espaciales debe priorizar identificabilidad sobre optimización ciega del AIC: tanto la débil identificabilidad de GNS en Cap. 17 como la absorción total de varianza en ",
        ("I", "û_i"),
        " dentro de ICAR/BYM sin componente de error libre en Cap. 18 (discrepancia D4) exigen interpretar las especificaciones SDM, SAC y Leroux con cautela.",
    ])
    emit_rich(doc, refs, [
        "Las principales limitaciones declaradas del conjunto de datos incluyen: (a) la discretización de los centroides sobre la grilla satelital original de 0.1°, causante de aproximadamente 5 % de empates puntuales exactos; (b) la truncación espacial en las fronteras de la ventana ",
        ("I", "W"),
        ", donde el 65.85 % de los escudos nubosos entra en contacto con el borde; (c) la censura temporal en 538 pasos fronterizos de lote y 117 brechas de registro ≥ 5 días; y (d) la no disponibilidad de variables atmosféricas in situ o reanálisis acoplados dentro del alcance de la presente etapa.",
    ])

    # ==================== CHAPTER 9 (CONCLUSIONES) ====================
    add_heading(doc, "9. Conclusiones y recomendaciones operativas", level=1)
    emit_rich(doc, refs, [
        "La integración auditada de los 18 capítulos temáticos permite responder de manera verificada y trazable a las cinco preguntas científicas planteadas al inicio de la investigación:",
    ])
    add_bullet(doc, refs, [
        ("B", "Q1 (Primer orden y ciclo de vida): "),
        "Los SCM exhiben heterogeneidad fuerte y anisotropía SO–NE en W, con traslado neto WNW de ~39.1 km entre iniciación (P1) y disipación (P2), máxima concentración espacial en el pico de precipitación (R_s = 207.72 km) y máximo diurno vespertino a las 16 h HL.",
    ])
    add_bullet(doc, refs, [
        ("B", "Q2 (Segundo orden e independencia lagrangiana): "),
        "Se rechazan CSR e IPP en las 41 pruebas ejecutadas (p = 0.001), demostrándose que la dependencia espacial inter-sistema sobrevive incluso bajo desplazamiento toroidal por bloques completos de track_id (T_obs = 10,819.98).",
    ])
    add_bullet(doc, refs, [
        ("B", "Q3 (Procesos marcados y agrupamiento): "),
        "Existe acoplamiento positivo entre extensión nubosa y precipitación máxima (Spearman ρ = 0.310–0.434, K_mark p = 0.001), delimitación de núcleos densos en DBSCAN métrico (0.29 % ruido en P1) y separación nítida frente a track_id y KDE.",
    ])
    add_bullet(doc, refs, [
        ("B", "Q4 (Modelación GLM, heterogeneidad y dependencia areal): "),
        "ZINB y Logístico resuelven la sobredispersión y el exceso de ceros extremos en malla de 20×20 km (AUC hasta 0.925), mientras que en soporte areal de máscaras reales la combinación de regímenes fisiográficos, MGWR (R²_adj = 0.9574), SDM/SAC y CAR/BYM captura los gradientes regionales y abate la autocorrelación residual de 0.8918 a 0.3108.",
    ])
    add_bullet(doc, refs, [
        ("B", "Q5 (Robustez y recomendaciones): "),
        "Los resultados primarios son estables frente a recortes perimetrales de 25 km, filtrado estricto QC y control FDR; se recomienda para investigaciones futuras acoplar covariables de reanálisis atmosférico (ERA5) en el predictor lineal de modelos SDM/BYM, ampliar el dominio W más allá del borde occidental oceánico y extender la inferencia hacia análisis espacio-temporal continuo.",
    ])

    # ==================== CHAPTER 10 (REFERENCIAS APA 7) ====================
    add_heading(doc, "10. Referencias bibliográficas (APA 7.ª edición)", level=1)
    emit_rich(doc, refs, [
        "Las referencias listadas a continuación mantienen reconciliación bidireccional exacta 1:1 con las fuentes citadas en el cuerpo y ecuaciones del informe, ordenadas alfabéticamente y verificadas contra fuentes primarias y registros Crossref."
    ])
    sorted_cited = sorted(
        bib.cited,
        key=lambda k: (bib.catalog[k]["short_author"].lower(), bib.catalog[k]["year"], k),
    )
    for key in sorted_cited:
        write_apa_entry(doc, bib.catalog[key]["apa_md"])

    (OUT_DIR / "_bib_audit.json").write_text(
        json.dumps({"cited_count": len(sorted_cited), "cited_keys": sorted_cited}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # ------------------------------------------------------------------
    # SECTION 4: LANDSCAPE ANNEXES A, B, C (no chapter numbering!)
    # ------------------------------------------------------------------
    sec4 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section_landscape(sec4, margin_cm=2.0)
    set_header_footer(sec4, "Anexos Técnicos y Placas Diagnósticas Exhaustivas (Orientación Apaisada)")

    # ==================== ANEXO A ====================
    add_heading(doc, "Anexo A. Matriz de Trazabilidad Completa (OP-01–OP-24) y Registro de Discrepancias (D1–D6)", level=1, annex_no_num=True)
    emit_rich(doc, refs, [
        "Este anexo consolida la cadena completa de evidencia reproducible desde la ingesta del catálogo ATRACKCS hasta la estimación de modelos espaciales (",
        ("REF", "tbl_anexo_traza"),
        ") junto con el registro formal de discrepancias (",
        ("REF", "tbl_anexo_disc"),
        ").",
    ])
    add_styled_table(
        doc, refs, "tbl_anexo_traza",
        "Matriz completa de trazabilidad de operaciones ejecutadas (OP-01 a OP-24)",
        ["ID", "Etapa", "Operación", "Script / Módulo", "Parámetros clave", "Resultado verificado", "Ubicación", "Estado"],
        [
            [
                r["id_op"], r["etapa"], r["operacion"], r["script_modulo"],
                r["parametros_reales"], r["resultado_verificado"], r["ubicacion_informe"], r["estado_verificacion"],
            ]
            for r in trace_rows
        ],
        [1.3, 2.3, 4.1, 3.6, 4.1, 5.9, 2.4, 2.0],
        font_size_pt=7.2,
    )

    add_styled_table(
        doc, refs, "tbl_anexo_disc",
        "Registro exhaustivo de discrepancias técnicas auditadas (D1–D6)",
        ["ID", "Componente", "Expectativa previa", "Evidencia observada en disco y código", "Tratamiento adoptado"],
        [
            [r["id_discrepancia"], r["componente"], r["expectativa_previa"], r["evidencia_observada"], r["tratamiento_informe"]]
            for r in disc_rows
        ],
        [1.2, 3.6, 5.5, 8.2, 7.2],
        font_size_pt=7.5,
    )

    # ==================== ANEXO B ====================
    doc.add_page_break()
    add_heading(doc, "Anexo B. Índice de Correspondencia y Placas Diagnósticas Exhaustivas por Conjunto (P1–P6.2)", level=1, annex_no_num=True)
    emit_rich(doc, refs, [
        "Para garantizar cobertura del 100 % sin omisiones ni sustitución por rutas externas, la ",
        ("REF", "tbl_idx_anexo_b"),
        " enlaza mediante referencias cruzadas dinámicas clicables a las siete placas multipanel integradas (P1 a P6.2), cada una acompañada de su ficha cuantitativa resumida.",
    ])

    ae_sum = {r["dataset"]: r for r in bundle["areal_exploratory_summary"]}
    glm_sum = {r["dataset"]: r for r in bundle["glm_summary"]}
    het_sum = {r["dataset"]: r for r in bundle["areal_heterogeneity_summary"]}
    dep_sum = {r["dataset"]: r for r in bundle["areal_dependence_summary"]}
    ds_order = ["P1", "P2", "P3", "P4", "P5", "P6_1", "P6_2"]
    ds_names = {
        "P1": "P1 · Iniciación convectiva",
        "P2": "P2 · Disipación convectiva",
        "P3": "P3 · Ocupación horaria completa",
        "P4": "P4 · Máximo físico (max_pp)",
        "P5": "P5 · Máxima extensión (area_tb)",
        "P6_1": "P6.1 · Centroide medio",
        "P6_2": "P6.2 · Larga duración (D ≥ P90)",
    }

    idx_b_rows = []
    for ds in ds_order:
        a = ae_sum[ds]
        g = glm_sum[ds]
        h = het_sum[ds]
        d = dep_sum[ds]
        idx_b_rows.append([
            ds_names[ds],
            f"{a['n_masks']:,}",
            f"{g['ols_r2']:.3f} / {g['logit_auc']:.3f}",
            f"{a['moran_i_queen']:.4f} ({a['hh_fdr']} HH)",
            f"{h['gwr_r2_adj']:.4f} / {h['mgwr_r2_adj']:.4f}",
            f"{d['sdm_aic']:.1f} / {d['bym_aic']:.1f}",
            ("REF", f"fig_anexo_b_{ds}"),
        ])

    add_styled_table(
        doc, refs, "tbl_idx_anexo_b",
        "Índice de correspondencia clicable del 100 % de los conjuntos analizados (P1–P6.2)",
        ["Conjunto", "Máscaras / Registros", "GLM R² / AUC", "Moran I (HH FDR)", "GWR / MGWR R²_adj", "AIC SDM / BYM", "Placa diagnóstica"],
        idx_b_rows,
        [4.8, 2.7, 3.0, 3.5, 3.5, 3.8, 4.4],
        right_align_cols={1, 2, 3, 4, 5},
        font_size_pt=8.0,
    )

    for idx_ds, ds in enumerate(ds_order, start=1):
        doc.add_page_break()
        add_heading(doc, f"B.{idx_ds}. Ficha diagnóstica y placa multipanel: {ds_names[ds]}", level=2, annex_no_num=True)
        a = ae_sum[ds]
        g = glm_sum[ds]
        h = het_sum[ds]
        d = dep_sum[ds]
        emit_rich(doc, refs, [
            "Sobre un universo de ",
            f"{a['n_masks']:,}",
            " máscaras poligonales proyectadas en 775 celdas de 20×20 km (mediana de área = ",
            f"{a['median_mask_area_km2']:,.1f}",
            " km²), el conjunto ",
            ds_names[ds],
            " alcanza GADF Fisher–Jenks = ",
            f"{a['gadf_fisher_grid']:.4f}",
            ", I de Moran = ",
            f"{a['moran_i_queen']:.4f}",
            " (",
            f"{a['hh_fdr']}",
            " celdas HH bajo FDR), ajuste MGWR ",
            ("I", "R"),
            "²_adj = ",
            f"{h['mgwr_r2_adj']:.4f}",
            " y mejor especificación GLM ZINB con AIC = ",
            f"{g['zinb_best_aic']:.1f}",
            " (",
            ("REF", f"fig_anexo_b_{ds}"),
            ").",
        ], space_after=4.0)
        add_embedded_figure(
            doc, refs,
            FIG_DIR / f"annex_b_plate_{ds}.png",
            f"fig_anexo_b_{ds}",
            f"Placa diagnóstica integral 2×2 para {ds_names[ds]}: coropleta areal, LISA FDR, torneo GLM de conteos extremos y comparación espacial Tema 2.",
            width_cm=23.2,
        )

    # ==================== ANEXO C ====================
    doc.add_page_break()
    add_heading(doc, "Anexo C. Cobertura Completa de las 24 Unidades Político-Administrativas GADM en W", level=1, annex_no_num=True)
    emit_rich(doc, refs, [
        "La ",
        ("REF", "tbl_idx_anexo_c"),
        " reporta la totalidad de las 24 unidades político-administrativas reales recortadas a la ventana ",
        ("I", "W"),
        " (suma areal = 296,018.08 km²), vinculando cada unidad mediante referencia cruzada dinámica hacia la placa espacial multipanel (",
        ("REF", "fig_anexo_c"),
        ").",
    ])

    depts_sorted = sorted(bundle["departments_24"], key=lambda r: r["n_p1"], reverse=True)
    add_styled_table(
        doc, refs, "tbl_idx_anexo_c",
        "Índice completo y métricas observadas sobre las 24 unidades GADM dentro de W",
        ["ID", "Departamento / Unidad", "País / Dominio", "Área en W (km²)", "Iniciaciones P1", "Densidad P1 (1/km²)", "Ocupación P3", "max_pp medio P1", "Placa asociada"],
        [
            [
                r["dept_id"], r["department"], r["country"],
                f"{r['area_km2']:,.2f}", f"{int(r['n_p1']):,}",
                f"{r['density_p1_km2']:.5f}", f"{int(r['n_p3']):,}",
                f"{r['mean_max_pp_p1']:.2f}", ("REF", "fig_anexo_c"),
            ]
            for r in depts_sorted
        ],
        [1.7, 4.3, 2.5, 3.0, 2.5, 2.9, 2.5, 2.7, 3.6],
        right_align_cols={3, 4, 5, 6, 7},
        font_size_pt=7.6,
    )

    doc.add_page_break()
    add_embedded_figure(
        doc, refs,
        FIG_DIR / "annex_c_departments_24.png",
        "fig_anexo_c",
        "Diagnóstico espacial integrado de las 24 unidades GADM en W (EPSG:9377): cobertura de máscaras P1, interceptos aleatorios multinivel, grado k_i en Q = D − W y ranking completo.",
        width_cm=19.6,
    )

    missing_refs = refs.used_refs - set(refs.created_refs.keys())
    if missing_refs:
        raise RuntimeError(f"Dangling REF bookmarks detected: {sorted(missing_refs)}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(DOCX_PATH)
    print(f"Saved DOCX: {DOCX_PATH} ({DOCX_PATH.stat().st_size / 1024:.1f} KB)")
    print(f"Citations reconciled: {len(sorted_cited)} unique keys")


if __name__ == "__main__":
    main()
