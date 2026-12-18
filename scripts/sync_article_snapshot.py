#!/usr/bin/env python3
"""Synchronize the verified English Q1 manuscript from Redalic into articulo/ and build docs/assets/articulo_preview.png."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EN_PAPER = Path(
    r"C:\Users\eliel\OneDrive\Documentos\Redalic (redaccion cientifica)\Papers\2026-mcs-dual-spatial-colombia-en"
)
ART_DIR = REPO_ROOT / "articulo"
LATEX_OUT = ART_DIR / "latex"
FIG_OUT = ART_DIR / "figures"
PDF_NAME = "manuscript_mcs_colombia_en.pdf"
PREVIEW_OUT = REPO_ROOT / "docs" / "assets" / "articulo_preview.png"

SKIP_EXTS = {".aux", ".log", ".bbl", ".bcf", ".blg", ".out", ".xml", ".toc", ".lof", ".lot", ".fls", ".fdb_latexmk", ".synctex.gz"}


def clean_latex_text(s: str) -> str:
    s = re.sub(r"%.*", "", s)
    s = re.sub(r"\\SI\{([^}]*)\}\{\\kilo\\meter\\squared\}", r"\1 km²", s)
    s = re.sub(r"\\SI\{([^}]*)\}\{\\kilo\\meter\}", r"\1 km", s)
    s = re.sub(r"\\SI\{([^}]*)\}\{\\percent\}", r"\1%", s)
    s = re.sub(r"\\SI\{([^}]*)\}\{[^}]*\}", r"\1", s)
    s = re.sub(r"\\num\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\textit\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\textbf\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\texttt\{([^}]*)\}", r"\1", s)
    s = s.replace("~", " ").replace("--", "–").replace("\\&", "&").replace("\\cdot", "·")
    s = s.replace("$p_{j,i}\\in[0,1]$", "p_(j,i) ∈ [0, 1]")
    s = s.replace("$W = 296021.12 km²", "W = 296,021.12 km²")
    s = s.replace("$R^2_{\\text{adj}}$", "R²_adj").replace("R^2_adj", "R²_adj")
    s = s.replace("\\rho", "ρ").replace("\\le", "≤").replace("\\ge", "≥").replace("\\bar{p}", "p̄")
    s = s.replace("$^2$", "²").replace("$", "").replace("\\,", " ")
    s = re.sub(r"\\[a-zA-Z]+", "", s)
    s = s.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", s).strip()


def format_thousands_in_metrics(text: str) -> str:
    text = text.replace("296021.12", "296,021.12")
    text = text.replace("108484", "108,484")
    text = text.replace("11531", "11,531")
    text = text.replace("32511.4", "32,511.4")
    text = text.replace("31953.0", "31,953.0")
    text = text.replace("26383.6", "26,383.6")
    text = text.replace("4234.2", "4,234.2")
    return text


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibrib.ttf" if bold else r"C:\Windows\Fonts\calibri.ttf",
    ]
    for c in candidates:
        if Path(c).is_file():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def build_preview_card(pdf_path: Path, out_png: Path, pages: int, score_label: str) -> None:
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        cond_bin = Path(r"C:\Users\eliel\miniconda3\envs\analisis-geoespacial\Library\bin\pdftoppm.exe")
        pdftoppm = str(cond_bin) if cond_bin.is_file() else "pdftoppm"

    with tempfile.TemporaryDirectory(prefix="art_prev_") as td:
        td_path = Path(td)
        subprocess.run(
            [pdftoppm, "-png", "-r", "160", "-f", "1", "-l", "2", str(pdf_path), str(td_path / "pg")],
            check=True,
        )
        p1_file = next(td_path.glob("pg-01.png"), None) or next(td_path.glob("pg-1.png"))
        p2_file = next(td_path.glob("pg-02.png"), None) or next(td_path.glob("pg-2.png"))

        p1 = Image.open(p1_file).convert("RGBA")
        p2 = Image.open(p2_file).convert("RGBA")

        W, H = 1400, 880
        canvas = Image.new("RGBA", (W, H), (11, 22, 43, 255))
        draw = ImageDraw.Draw(canvas)

        # Subtle background diagonal bands & glowing accents
        for i in range(H):
            t = i / H
            r = int(11 + 8 * t)
            g = int(22 + 16 * t)
            b = int(43 + 22 * t)
            draw.line([(0, i), (W, i)], fill=(r, g, b, 255))

        draw.rectangle([(0, 0), (W, 5)], fill=(234, 88, 12, 255))

        f_tag = load_font(18, bold=True)
        f_title = load_font(27, bold=True)
        f_sub = load_font(18, bold=False)

        badge_txt = "ENGLISH Q1 MANUSCRIPT  ·  PDF"
        bb = draw.textbbox((0, 0), badge_txt, font=f_tag)
        badge_w = (bb[2] - bb[0]) + 28
        draw.rounded_rectangle([(48, 28), (48 + badge_w, 60)], radius=6, fill=(234, 88, 12, 255))
        draw.text((62, 33), badge_txt, font=f_tag, fill=(255, 255, 255, 255))

        draw.text(
            (48 + badge_w + 22, 33),
            f"Atmospheric Research (Elsevier)   ·   {pages} pages   ·   {score_label}",
            font=f_sub,
            fill=(191, 219, 254, 255),
        )
        draw.text(
            (48, 70),
            "Dual Spatial-Support Modeling of Mesoscale Convective Systems in Colombia",
            font=f_title,
            fill=(248, 250, 252, 255),
        )
        draw.text(
            (48, 108),
            "Eliel De Jesus Segura Perez  ·  Universidad Nacional de Colombia  ·  11,531 MCS Tracks (2001–2020)  ·  16 Figures",
            font=f_sub,
            fill=(148, 163, 184, 255),
        )

        # Resize pages cleanly to sit side by side with depth shadow
        target_h = 678
        p1_w = int(p1.width * (target_h / p1.height))
        p2_w = int(p2.width * ((target_h - 32) / p2.height))
        p1_r = p1.resize((p1_w, target_h), Image.Resampling.LANCZOS)
        p2_r = p2.resize((p2_w, target_h - 32), Image.Resampling.LANCZOS)

        def paste_with_shadow(img: Image.Image, xy: tuple[int, int], border_col: tuple[int, int, int, int]) -> None:
            pad = 26
            sh = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            sd.rounded_rectangle(
                [(pad, pad + 8), (pad + img.width, pad + img.height + 8)],
                radius=4,
                fill=(0, 0, 0, 150),
            )
            sh = sh.filter(ImageFilter.GaussianBlur(14))
            canvas.alpha_composite(sh, (xy[0] - pad, xy[1] - pad))
            canvas.paste(img, xy, img)
            d = ImageDraw.Draw(canvas)
            d.rectangle([(xy[0], xy[1]), (xy[0] + img.width, xy[1] + img.height)], outline=border_col, width=2)

        total_w = p1_w + 56 + p2_w
        x1 = (W - total_w) // 2
        y1 = 152
        x2 = x1 + p1_w + 56
        y2 = 168

        paste_with_shadow(p2_r, (x2, y2), (100, 116, 139, 180))
        paste_with_shadow(p1_r, (x1, y1), (226, 232, 240, 220))

        # Subtle badge labels under pages
        f_cap = load_font(14, bold=True)
        draw.text((x1 + p1_w // 2, y1 + target_h + 10), "Page 1 · Title, Abstract & Highlights", font=f_cap, fill=(203, 213, 225, 255), anchor="ma")
        draw.text((x2 + p2_w // 2, y2 + (target_h - 32) + 10), "Page 2 · Introduction & Literature Gap", font=f_cap, fill=(148, 163, 184, 255), anchor="ma")

        out_png.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(out_png, "PNG", optimize=True)
        print(f"Saved preview card: {out_png} ({out_png.stat().st_size // 1024} KB)")


def copy_clean_latex(src_ms: Path, dst_latex: Path) -> None:
    if dst_latex.exists():
        shutil.rmtree(dst_latex)
    dst_latex.mkdir(parents=True, exist_ok=True)
    for item in src_ms.rglob("*"):
        if item.is_dir():
            continue
        rel = item.relative_to(src_ms)
        if any(part == "build" for part in rel.parts):
            continue
        if rel.name.startswith(".") or item.suffix.lower() in SKIP_EXTS:
            continue
        if rel.suffix.lower() == ".pdf" and rel.parent == Path("."):
            continue
        if "Copy" in rel.name:
            continue
        target = dst_latex / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def build_figure_manifest() -> list[dict[str, str]]:
    return [
        {"stem": "fig_graphical_abstract", "group": "Summary", "label": "Graphical Abstract", "title": "Dual Spatial-Support Synthesis (Colombia, 2001–2020)"},
        {"stem": "fig01_dominio_mascaras_soporte", "group": "Main Text", "label": "Fig. 1", "title": "Formal domain W (296,021 km²), 20×20 km grid, and CCS convex-hull expansion"},
        {"stem": "fig02_patron_puntual_centro_ripley_dbscan", "group": "Main Text", "label": "Fig. 2", "title": "Support I: centrography, SDE ellipses, Besag L(r)−r, Clark–Evans, and DBSCAN"},
        {"stem": "fig03_glm_puntual_vs_areal_comparacion", "group": "Main Text", "label": "Fig. 3", "title": "Dual GLM comparison: OLS R², Logit AUC, Poisson dispersion, and Vuong ZINB"},
        {"stem": "fig04_coropletas_moran_lisa_fdr", "group": "Main Text", "label": "Fig. 4", "title": "Support II: P5 choropleth, Moran's I correlogram, and FDR-adjusted LISA clusters"},
        {"stem": "fig05_heterogeneidad_regimenes_gwr_mgwr", "group": "Main Text", "label": "Fig. 5", "title": "Spatial heterogeneity: OLS vs. MGWR/GWR fit, local R², and covariate bandwidths"},
        {"stem": "fig06_dependencia_sar_car_impactos", "group": "Main Text", "label": "Fig. 6", "title": "Eight-model spatial taxonomy, LeSage–Pace SDM impacts, and CAR/ICAR/BYM"},
        {"stem": "figA01_soporte1_centrografia_envolventes", "group": "Appendix E", "label": "Fig. A.1", "title": "Support I joint/marginal distributions, temporal shifts, and extent envelopes"},
        {"stem": "figA02_soporte1_densidad_kde_ppm", "group": "Appendix E", "label": "Fig. A.2", "title": "Multiscale intensity: CSR, quadrats, GADM 4.1, Diggle KDE, NW, and Poisson PPM"},
        {"stem": "figA03_soporte1_distancias_ripley_gf", "group": "Appendix E", "label": "Fig. A.3", "title": "Distance-based second order: Clark–Evans z-test, ANN_k, G(r), and F(r)"},
        {"stem": "figA04_soporte1_dbscan_clustering_marcado", "group": "Appendix E", "label": "Fig. A.4", "title": "DBSCAN map, k-dist elbows, Ward profiles, and K-means elbow/silhouette"},
        {"stem": "figA05_glm_dual_diagnosticos_completos", "group": "Appendix F", "label": "Fig. A.5", "title": "Dual GLM diagnostics: Q–Q residuals, ROC curves, mean–variance, and ZINB fit"},
        {"stem": "figA06_soporte2_coropletas_pesos_moran_lisa", "group": "Appendix G", "label": "Fig. A.6", "title": "Choropleth classifiers, Queen W matrix, Moran permutations, and LISA bands"},
        {"stem": "figA07_soporte2_regimenes_multinivel_gwr", "group": "Appendix G", "label": "Fig. A.7", "title": "Anselin LM tests, Simpson's paradox, multilevel intercepts, and GWR AICc curve"},
        {"stem": "figA08_soporte2_sar_car_campo_latente", "group": "Appendix G", "label": "Fig. A.8", "title": "Sparse CAR vs. dense SAR matrices, Leroux profile, BYM collapse, and latent u_i"},
        {"stem": "figA09_ciclo_vida_normalizado", "group": "Appendix G", "label": "Fig. A.9", "title": "Normalized life cycle: p̄ map, annual recurrence, decoupling, and Support I vs. II"},
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--paper-dir", type=Path, default=DEFAULT_EN_PAPER)
    parser.add_argument("--allow-unreleased", action="store_true")
    args = parser.parse_args()

    paper_dir = args.paper_dir.resolve()
    ms_dir = paper_dir / "06_manuscript"
    pdf_src = ms_dir / "main.pdf"
    gate_file = paper_dir / "07_audits" / "release_gate.json"

    if not pdf_src.is_file():
        raise FileNotFoundError(f"Missing compiled PDF: {pdf_src}")

    gate_data: dict = {}
    if gate_file.is_file():
        gate_data = json.loads(gate_file.read_text(encoding="utf-8"))
    if not args.allow_unreleased and not gate_data.get("release_ready", False):
        raise RuntimeError(f"Release gate not passed! Check {gate_file}")

    ART_DIR.mkdir(parents=True, exist_ok=True)
    FIG_OUT.mkdir(parents=True, exist_ok=True)

    pdf_dst = ART_DIR / PDF_NAME
    shutil.copy2(pdf_src, pdf_dst)

    copy_clean_latex(ms_dir, LATEX_OUT)

    fig_src = paper_dir / "05_figures"
    for p in sorted(fig_src.glob("*")):
        if p.suffix.lower() in {".png", ".pdf"}:
            shutil.copy2(p, FIG_OUT / p.name)

    reader = PdfReader(str(pdf_dst))
    num_pages = len(reader.pages)
    pdf_sha = sha256_file(pdf_dst)

    ab_tex = (ms_dir / "sections" / "00_abstract.tex").read_text(encoding="utf-8")
    ab_match = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", ab_tex, re.S)
    abstract_text = format_thousands_in_metrics(clean_latex_text(ab_match.group(1))) if ab_match else ""
    kw_match = re.search(r"\\textbf\{Keywords:\}\s*(.+?)\n", ab_tex)
    keywords = [k.strip().rstrip(".") for k in clean_latex_text(kw_match.group(1)).split(";") if k.strip()] if kw_match else []
    highlights = [format_thousands_in_metrics(clean_latex_text(h)) for h in re.findall(r"\\item\s+(.+)", ab_tex)]

    ed_detail = gate_data.get("gates", {}).get("editorial_review_ready_and_fresh", {}).get("detail", "Verified")
    score_m = re.search(r"score=(\d+/100)", ed_detail)
    score_str = f"Redalic {score_m.group(1)}" if score_m else "Redalic Verified"

    metadata = {
        "paper_id": "2026-mcs-dual-spatial-colombia-en",
        "title": "Dual Spatial-Support Modeling of Mesoscale Convective Systems in Colombia Using Point and Areal Frameworks",
        "author": "Eliel De Jesus Segura Perez",
        "affiliation": "Universidad Nacional de Colombia",
        "journal_target": "Atmospheric Research (Elsevier, Q1)",
        "language": "en",
        "date": "December 2026",
        "pdf_filename": PDF_NAME,
        "pdf_sha256": pdf_sha,
        "pdf_size_mb": round(pdf_dst.stat().st_size / (1024 * 1024), 2),
        "pages": num_pages,
        "manuscript_sha256": gate_data.get("current_manuscript_sha256", ""),
        "release_status": gate_data.get("status", "UNKNOWN"),
        "release_ready": bool(gate_data.get("release_ready", False)),
        "audit_gates": gate_data.get("gates", {}),
        "zenodo_doi": "https://doi.org/10.5281/zenodo.22899270",
        "github_latex_url": "https://github.com/Xboster-eliel/Analisis-geoespacial/tree/main/articulo/latex",
        "abstract": abstract_text,
        "keywords": keywords,
        "highlights": highlights,
        "structure": [
            {"id": "1", "title": "Introduction", "file": "sections/01_introduction.tex"},
            {"id": "2", "title": "Data and methods", "file": "sections/02_methods.tex"},
            {"id": "3", "title": "Results", "file": "sections/03_results.tex"},
            {"id": "4", "title": "Discussion", "file": "sections/04_discussion.tex"},
            {"id": "5", "title": "Conclusions & Editorial Declarations", "file": "sections/05_conclusions.tex"},
            {"id": "App. A", "title": "Data protocol and dual spatial-support aggregation", "file": "appendices/A_data_procedures.tex"},
            {"id": "App. B", "title": "Extended mathematical specification of the models", "file": "appendices/B_equations_and_assumptions.tex"},
            {"id": "App. C", "title": "Supplementary results by macro-unit and support", "file": "appendices/C_supplementary_results.tex"},
            {"id": "App. D", "title": "Sensitivity analysis, spatial weight matrices, and uncertainty", "file": "appendices/D_sensitivity_uncertainty.tex"},
            {"id": "App. E", "title": "Extended visual evidence in Support I (point processes)", "file": "appendices/E_point_support_evidence.tex"},
            {"id": "App. F", "title": "Extended visual evidence for dual-support GLMs", "file": "appendices/F_dual_glm_evidence.tex"},
            {"id": "App. G", "title": "Extended visual evidence in Support II (areal)", "file": "appendices/G_areal_support_evidence.tex"},
        ],
        "figures": build_figure_manifest(),
    }

    (ART_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    build_preview_card(pdf_dst, PREVIEW_OUT, num_pages, score_str)
    print(f"SYNC_ARTICLE OK: pages={num_pages}, size={metadata['pdf_size_mb']} MB, figs={len(metadata['figures'])}, status={metadata['release_status']}")


if __name__ == "__main__":
    main()
