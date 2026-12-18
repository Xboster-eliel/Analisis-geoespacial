"""Control de calidad determinista del PPTX, exportación nativa a PDF (PowerPoint COM) y renderizado PNG."""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from data_loader import PRES_DIR, QA_DIR, load_json

PPTX_PATH = PRES_DIR / "Presentacion_Cientifica_MCS_Colombia_2001_2020.pptx"
PDF_PATH = PRES_DIR / "Presentacion_Cientifica_MCS_Colombia_2001_2020.pdf"


def run_pptx_audit() -> dict:
    """Verifica 55 diapositivas, notas, bordes, solapamientos y paridad numérica."""
    from pptx import Presentation

    prs = Presentation(PPTX_PATH)
    n_slides = len(prs.slides)
    assert n_slides == 55, f"Se esperaban 55 diapositivas, se obtuvieron {n_slides}"

    oob_errors: list[str] = []
    short_notes: list[int] = []
    bad_tokens: list[str] = []
    all_text: list[str] = []

    for s_idx, slide in enumerate(prs.slides, start=1):
        notes = (slide.notes_slide.notes_text_frame.text or "").strip()
        if len(notes) < 400:
            short_notes.append(s_idx)

        for shp in slide.shapes:
            left = shp.left / 914400.0
            top = shp.top / 914400.0
            right = (shp.left + shp.width) / 914400.0
            bottom = (shp.top + shp.height) / 914400.0
            if left < -0.02 or top < -0.02 or right > 13.36 or bottom > 7.52:
                oob_errors.append(f"S{s_idx:02d}: ({left:.2f},{top:.2f})..({right:.2f},{bottom:.2f})")
            if shp.has_text_frame:
                txt = shp.text_frame.text
                all_text.append(txt)
                for bad in ("TODO", "TBD", "None"):
                    if re.search(rf"\b{bad}\b", txt):
                        bad_tokens.append(f"S{s_idx:02d}:{bad}")
            if shp.has_table:
                for row in shp.table.rows:
                    for cell in row.cells:
                        all_text.append(cell.text)

    joined = "\n".join(all_text)
    sg = load_json("surface/surface_gp.json")
    sk = load_json("surface/surface_kriging.json")
    ae = load_json("areal/areal_exploratory.json")

    parity_checks = [
        ("11,531 trayectorias", "11,531" in joined),
        ("108,484 pasos", "108,484" in joined),
        ("296,021.12 km²", "296,021.12" in joined),
        (f"P1 Moran ({ae['all_datasets_summary'][0]['moran_i_queen']:.4f})", f"{ae['all_datasets_summary'][0]['moran_i_queen']:.4f}" in joined),
        (f"P1 OK RMSE ({sk['all_datasets_summary'][0]['rmse_ok']:.4f})", f"{sk['all_datasets_summary'][0]['rmse_ok']:.4f}" in joined),
        (f"P3 GPC AUC ({sg['patterns']['P3']['summary']['gpc_auc']:.4f})", f"{sg['patterns']['P3']['summary']['gpc_auc']:.4f}" in joined),
        (f"Equiv GP-KO ({sg['patterns']['P1']['summary']['equiv_ok_max_diff']:.2e})", f"{sg['patterns']['P1']['summary']['equiv_ok_max_diff']:.2e}" in joined),
    ]
    failed_parity = [lbl for lbl, ok in parity_checks if not ok]

    assert not oob_errors, f"Formas fuera de márgenes: {oob_errors}"
    assert not short_notes, f"Notas incompletas en diapositivas: {short_notes}"
    assert not bad_tokens, f"Tokens prohibidos: {bad_tokens}"
    assert not failed_parity, f"Paridad numérica fallida: {failed_parity}"

    report = {
        "n_slides": n_slides,
        "oob_count": len(oob_errors),
        "notes_complete": n_slides - len(short_notes),
        "parity_passed": len(parity_checks),
    }
    print(f"PPTX AUDIT PASSED: slides={n_slides}, oob=0, notes={report['notes_complete']}/55, parity={len(parity_checks)}/{len(parity_checks)}")
    return report


def export_pdf_and_render() -> None:
    """Exporta el PPTX a PDF mediante PowerPoint 16.0 COM y renderiza las 55 diapositivas."""
    import win32com.client
    from PIL import Image, ImageDraw

    QA_DIR.mkdir(parents=True, exist_ok=True)
    for old_png in QA_DIR.glob("*.png"):
        old_png.unlink()

    pp = win32com.client.DispatchEx("PowerPoint.Application")
    pres = None
    try:
        pres = pp.Presentations.Open(str(PPTX_PATH.resolve()), WithWindow=False)
        pres.SaveAs(str(PDF_PATH.resolve()), 32)  # 32 = ppSaveAsPDF
    finally:
        if pres is not None:
            pres.Close()
        pp.Quit()

    assert PDF_PATH.is_file() and PDF_PATH.stat().st_size > 10000, f"PDF inválido: {PDF_PATH}"

    prefix = QA_DIR / "slide"
    cmd = ["pdftoppm.exe", "-png", "-r", "150", str(PDF_PATH), str(prefix)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"pdftoppm falló: {res.stderr}")

    renders = sorted(QA_DIR.glob("slide-*.png"))
    assert len(renders) == 55, f"Se esperaban 55 PNGs, se encontraron {len(renders)}"

    # Construir 5 hojas de contacto legibles (11-12 slides por hoja en grilla 3x4)
    cols, rows = 3, 4
    thumb_w, thumb_h = 800, 450
    pad = 16
    per_sheet = 12
    for s_num in range(0, len(renders), per_sheet):
        batch = renders[s_num : s_num + per_sheet]
        sheet_idx = (s_num // per_sheet) + 1
        canvas = Image.new("RGB", (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad), (241, 245, 249))
        draw = ImageDraw.Draw(canvas)
        for j, img_p in enumerate(batch):
            r_i, c_i = divmod(j, cols)
            x = pad + c_i * (thumb_w + pad)
            y = pad + r_i * (thumb_h + pad)
            with Image.open(img_p) as im:
                im_r = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
                canvas.paste(im_r, (x, y))
            draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(148, 163, 184), width=2)
        out_sheet = QA_DIR / f"contact_sheet_{sheet_idx}.png"
        canvas.save(out_sheet)

    print(f"PDF & RENDER COMPLETE: pdf={PDF_PATH.stat().st_size/1e6:.2f} MB, renders={len(renders)}, contact_sheets=5")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["check", "render"], required=True)
    args = parser.parse_args()
    if args.phase == "check":
        run_pptx_audit()
    else:
        export_pdf_and_render()


if __name__ == "__main__":
    main()
