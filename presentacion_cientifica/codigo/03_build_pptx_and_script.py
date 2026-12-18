"""Construye la presentación editable de 55 diapositivas (16:9) y el guion oral sincronizado."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from data_loader import FIG_DIR, PRES_DIR, REPO_ROOT
from slide_specs import build_all_slide_specs

NAVY = RGBColor(15, 41, 66)
SLATE = RGBColor(51, 65, 85)
MUTED = RGBColor(100, 116, 139)
WHITE = RGBColor(255, 255, 255)
BG_LIGHT = RGBColor(248, 250, 252)
BG_BLUE = RGBColor(239, 246, 255)
BG_AMBER = RGBColor(255, 251, 235)
BORDER_GRAY = RGBColor(203, 213, 225)
DARK_TEXT = RGBColor(15, 23, 42)


def _module_color(mod: str) -> RGBColor:
    if "TEMA 1.1" in mod:
        return RGBColor(2, 132, 199)
    if "TEMA 1.2" in mod:
        return RGBColor(29, 78, 216)
    if "TEMA 2" in mod:
        return RGBColor(15, 118, 110)
    if "TEMA 3" in mod:
        return RGBColor(217, 119, 6)
    if "BLOQUE VI" in mod or "BLOQUE VII" in mod:
        return RGBColor(124, 58, 237)
    if "ANEXO" in mod or "REFERENCIAS" in mod:
        return RGBColor(71, 85, 105)
    return NAVY


def _add_picture_fit(slide, img_path: Path, left: float, top: float, width: float, height: float) -> None:
    """Inserta imagen preservando relación de aspecto exacta sin distorsión."""
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_ratio = width / height
    img_ratio = iw / ih
    if img_ratio > box_ratio:
        w = width
        h = width / img_ratio
        l = left
        t = top + (height - h) / 2.0
    else:
        h = height
        w = height * img_ratio
        t = top
        l = left + (width - w) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    body: str,
    *,
    fill: RGBColor = WHITE,
    border: RGBColor = BORDER_GRAY,
    accent: RGBColor = NAVY,
    title_pt: float = 10.0,
    body_pt: float = 9.0,
) -> None:
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    rect.adjustments[0] = 0.03
    rect.fill.solid()
    rect.fill.fore_color.rgb = fill
    rect.line.color.rgb = border
    rect.line.width = Pt(1.0)

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.06), Inches(0.06), Inches(height - 0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.14), Inches(top + 0.06), Inches(width - 0.22), Inches(height - 0.12))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Pt(2)
    tf.margin_top = tf.margin_bottom = Pt(2)

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = "Calibri"
    p0.font.size = Pt(title_pt)
    p0.font.bold = True
    p0.font.color.rgb = accent
    p0.space_after = Pt(3)

    for line in body.split("\n"):
        p = tf.add_paragraph()
        p.text = line
        p.font.name = "Calibri"
        p.font.size = Pt(body_pt)
        p.font.color.rgb = DARK_TEXT
        p.space_after = Pt(2)


def _add_header_and_footer(slide, spec: dict, idx: int, total: int) -> None:
    accent = _module_color(spec["module"])

    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.35), Inches(0.12), Inches(3.25), Inches(0.24))
    badge.adjustments[0] = 0.15
    badge.fill.solid()
    badge.fill.fore_color.rgb = accent
    badge.line.fill.background()
    btf = badge.text_frame
    btf.margin_left = btf.margin_right = Pt(6)
    btf.margin_top = btf.margin_bottom = Pt(1)
    bp = btf.paragraphs[0]
    bp.text = spec["module"]
    bp.font.name = "Calibri"
    bp.font.size = Pt(8.5)
    bp.font.bold = True
    bp.font.color.rgb = WHITE

    num_tb = slide.shapes.add_textbox(Inches(12.00), Inches(0.12), Inches(0.98), Inches(0.26))
    np0 = num_tb.text_frame.paragraphs[0]
    np0.text = f"{idx:02d} / {total:02d}"
    np0.alignment = PP_ALIGN.RIGHT
    np0.font.name = "Calibri"
    np0.font.size = Pt(9.5)
    np0.font.bold = True
    np0.font.color.rgb = MUTED

    title_tb = slide.shapes.add_textbox(Inches(0.35), Inches(0.37), Inches(12.63), Inches(0.48))
    ttf = title_tb.text_frame
    ttf.word_wrap = True
    ttf.margin_top = ttf.margin_bottom = Pt(1)
    ttf.margin_left = ttf.margin_right = Pt(0)
    tp = ttf.paragraphs[0]
    tp.text = spec["title"]
    tp.font.name = "Calibri"
    tp.font.size = Pt(14.5 if len(spec["title"]) > 88 else 15.5)
    tp.font.bold = True
    tp.font.color.rgb = NAVY

    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), Inches(0.88), Inches(12.63), Inches(0.018))
    rule.fill.solid()
    rule.fill.fore_color.rgb = BORDER_GRAY
    rule.line.fill.background()

    foot_l = slide.shapes.add_textbox(Inches(0.35), Inches(7.10), Inches(9.20), Inches(0.30))
    fp_l = foot_l.text_frame.paragraphs[0]
    fp_l.text = f"Fuente: {spec['source']}"
    fp_l.font.name = "Calibri"
    fp_l.font.size = Pt(8.0)
    fp_l.font.color.rgb = MUTED

    foot_r = slide.shapes.add_textbox(Inches(9.65), Inches(7.10), Inches(3.33), Inches(0.30))
    fp_r = foot_r.text_frame.paragraphs[0]
    fp_r.text = "Análisis Geoespacial · MCS Colombia (2001–2020)"
    fp_r.alignment = PP_ALIGN.RIGHT
    fp_r.font.name = "Calibri"
    fp_r.font.size = Pt(8.0)
    fp_r.font.color.rgb = MUTED


def _render_cover(slide, spec: dict) -> None:
    left_bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(0.0), Inches(8.25), Inches(7.50))
    left_bg.fill.solid()
    left_bg.fill.fore_color.rgb = NAVY
    left_bg.line.fill.background()

    right_bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.25), Inches(0.0), Inches(5.083), Inches(7.50))
    right_bg.fill.solid()
    right_bg.fill.fore_color.rgb = RGBColor(241, 245, 249)
    right_bg.line.fill.background()

    accent_strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.95), Inches(1.40), Inches(0.08))
    accent_strip.fill.solid()
    accent_strip.fill.fore_color.rgb = RGBColor(234, 88, 12)
    accent_strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(1.18), Inches(7.30), Inches(5.30))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = spec["title"]
    p0.font.name = "Calibri"
    p0.font.size = Pt(24.0)
    p0.font.bold = True
    p0.font.color.rgb = WHITE
    p0.space_after = Pt(14)

    p1 = tf.add_paragraph()
    p1.text = spec["subtitle"]
    p1.font.name = "Calibri"
    p1.font.size = Pt(13.0)
    p1.font.color.rgb = RGBColor(203, 213, 225)
    p1.space_after = Pt(22)

    p2 = tf.add_paragraph()
    p2.text = spec["metrics_line"]
    p2.font.name = "Calibri"
    p2.font.size = Pt(10.5)
    p2.font.bold = True
    p2.font.color.rgb = RGBColor(253, 186, 116)
    p2.space_after = Pt(26)

    p3 = tf.add_paragraph()
    p3.text = spec["author"]
    p3.font.name = "Calibri"
    p3.font.size = Pt(12.0)
    p3.font.bold = True
    p3.font.color.rgb = WHITE
    p3.space_after = Pt(6)

    p4 = tf.add_paragraph()
    p4.text = f"Fuente operativa: {spec['source']}"
    p4.font.name = "Calibri"
    p4.font.size = Pt(9.5)
    p4.font.color.rgb = RGBColor(148, 163, 184)

    cover_img = REPO_ROOT / "book" / "assets" / "portada_mcs_colombia.jpg"
    _add_picture_fit(slide, cover_img, left=8.45, top=0.55, width=4.65, height=6.40)


def _render_cards_2x2(slide, spec: dict, idx: int, total: int) -> None:
    _add_header_and_footer(slide, spec, idx, total)
    accent = _module_color(spec["module"])
    coords = [(0.35, 0.98), (6.80, 0.98), (0.35, 3.76), (6.80, 3.76)]
    for (lx, ty), (ct, cb) in zip(coords, spec["cards"]):
        _add_card(slide, lx, ty, 6.18, 2.66, ct, cb, fill=WHITE, border=BORDER_GRAY, accent=accent, title_pt=10.5, body_pt=9.4)
    _add_card(slide, 0.35, 6.52, 12.63, 0.48, "Síntesis integradora", spec["takeaway"], fill=BG_BLUE, border=accent, accent=accent, title_pt=8.8, body_pt=8.8)


def _render_fig_plus_analysis(slide, spec: dict, idx: int, total: int) -> None:
    _add_header_and_footer(slide, spec, idx, total)
    accent = _module_color(spec["module"])
    img_path = FIG_DIR / f"{spec['figure']}.png"

    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.35), Inches(0.96), Inches(7.85), Inches(5.52))
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = BORDER_GRAY
    frame.line.width = Pt(0.8)

    _add_picture_fit(slide, img_path, left=0.40, top=1.00, width=7.75, height=5.44)

    cap_tb = slide.shapes.add_textbox(Inches(0.35), Inches(6.52), Inches(7.85), Inches(0.50))
    ctf = cap_tb.text_frame
    ctf.word_wrap = True
    ctf.margin_top = ctf.margin_bottom = Pt(1)
    cp = ctf.paragraphs[0]
    cp.text = spec["caption"]
    cp.font.name = "Calibri"
    cp.font.size = Pt(8.5)
    cp.font.italic = True
    cp.font.color.rgb = SLATE

    _add_card(slide, 8.35, 0.96, 4.63, 1.24, spec["box1_title"], spec["box1_body"],
              fill=BG_BLUE, border=accent, accent=accent, title_pt=9.8, body_pt=9.1)
    _add_card(slide, 8.35, 2.28, 4.63, 3.16, spec["box2_title"], spec["box2_body"],
              fill=WHITE, border=BORDER_GRAY, accent=NAVY, title_pt=9.8, body_pt=8.9)
    _add_card(slide, 8.35, 5.52, 4.63, 1.48, spec["box3_title"], spec["box3_body"],
              fill=BG_AMBER, border=RGBColor(245, 158, 11), accent=RGBColor(180, 83, 9), title_pt=9.5, body_pt=8.6)


def _render_equation_plate(slide, spec: dict, idx: int, total: int) -> None:
    _add_header_and_footer(slide, spec, idx, total)
    accent = _module_color(spec["module"])
    img_path = FIG_DIR / f"{spec['figure']}.png"
    _add_picture_fit(slide, img_path, left=0.35, top=0.94, width=12.63, height=5.04)
    _add_card(slide, 0.35, 6.06, 6.18, 0.94, spec["box_left_title"], spec["box_left_body"],
              fill=BG_LIGHT, border=BORDER_GRAY, accent=accent, title_pt=9.2, body_pt=8.5)
    _add_card(slide, 6.80, 6.06, 6.18, 0.94, spec["box_right_title"], spec["box_right_body"],
              fill=BG_BLUE, border=accent, accent=accent, title_pt=9.2, body_pt=8.5)


def _render_table_full(slide, spec: dict, idx: int, total: int) -> None:
    _add_header_and_footer(slide, spec, idx, total)
    accent = _module_color(spec["module"])
    headers = spec["headers"]
    rows = spec["rows"]
    col_widths = spec["col_widths"]
    n_rows = len(rows) + 1
    n_cols = len(headers)

    tbl_h = min(4.80, 0.42 + len(rows) * 0.40)
    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(0.35), Inches(0.96), Inches(sum(col_widths)), Inches(tbl_h))
    table = table_shape.table
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)

    for j, htxt in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = htxt
        p.font.name = "Calibri"
        p.font.size = Pt(9.0)
        p.font.bold = True
        p.font.color.rgb = WHITE

    body_pt = 8.4 if len(rows) >= 9 else 8.8
    for i, rdata in enumerate(rows, start=1):
        bg = BG_LIGHT if i % 2 == 0 else WHITE
        for j, val in enumerate(rdata):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.name = "Calibri"
            p.font.size = Pt(body_pt)
            p.font.bold = (j == 0)
            p.font.color.rgb = DARK_TEXT

    top_take = max(0.96 + tbl_h + 0.14, 5.88)
    _add_card(slide, 0.35, top_take, 12.63, 7.00 - top_take, "Síntesis científica y alcances", spec["takeaway"],
              fill=BG_BLUE, border=accent, accent=accent, title_pt=9.5, body_pt=9.0)


def build_presentation_and_script() -> tuple[Path, Path, int]:
    specs = build_all_slide_specs()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.500)
    blank = prs.slide_layouts[6]

    script_lines = [
        "# Guion Completo de Exposición Científica",
        "",
        "**Presentación:** Análisis Geoespacial de Sistemas Convectivos de Mesoescala en Colombia (2001–2020)  ",
        "**Autor:** M.Sc. (c) Eliel de Jesús Segura Pérez — Análisis Geoespacial, Universidad Nacional de Colombia  ",
        f"**Cobertura:** {len(specs)} diapositivas sincronizadas 1:1 con las notas del presentador del archivo PPTX.",
        "",
    ]

    total = len(specs)
    for idx, spec in enumerate(specs, start=1):
        slide = prs.slides.add_slide(blank)
        layout = spec["layout"]
        if layout == "cover":
            _render_cover(slide, spec)
        elif layout == "cards_2x2":
            _render_cards_2x2(slide, spec, idx, total)
        elif layout == "fig_plus_analysis":
            _render_fig_plus_analysis(slide, spec, idx, total)
        elif layout == "equation_plate":
            _render_equation_plate(slide, spec, idx, total)
        elif layout == "table_full":
            _render_table_full(slide, spec, idx, total)
        else:
            raise ValueError(f"Layout desconocido: {layout}")

        notes_frame = slide.notes_slide.notes_text_frame
        notes_frame.text = spec["notes"]

        script_lines.append(f"## Diapositiva {idx:02d}/{total:02d} — {spec['module']}: {spec['title']}")
        script_lines.append("")
        script_lines.append(spec["notes"])
        script_lines.append("")
        script_lines.append("---")
        script_lines.append("")

    pptx_path = PRES_DIR / "Presentacion_Cientifica_MCS_Colombia_2001_2020.pptx"
    script_path = PRES_DIR / "Guion_Completo_Exposicion.md"
    prs.save(pptx_path)
    script_path.write_text("\n".join(script_lines), encoding="utf-8")
    return pptx_path, script_path, total


def main() -> None:
    pptx_p, script_p, n = build_presentation_and_script()
    print(f"BUILT PPTX: {pptx_p.name} ({n} slides, {pptx_p.stat().st_size/1e6:.2f} MB)")
    print(f"BUILT SCRIPT: {script_p.name} ({script_p.stat().st_size/1e3:.1f} KB)")


if __name__ == "__main__":
    main()
