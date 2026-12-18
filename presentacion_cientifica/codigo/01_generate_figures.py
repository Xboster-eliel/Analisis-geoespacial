"""Orquestador de generación dual (.png a 300 DPI + .pdf vectorial) de todas las figuras."""
from __future__ import annotations

import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from data_loader import FIG_DIR
from figs_part1_concept_points_glm import gen_part1_figures
from figs_part2_areal_surface import gen_part2_figures
from figs_part3_equations import gen_equation_plates


def main() -> None:
    stems: list[str] = []
    stems.extend(gen_part1_figures())
    stems.extend(gen_part2_figures())
    stems.extend(gen_equation_plates())

    missing: list[str] = []
    for s in stems:
        png = FIG_DIR / f"{s}.png"
        pdf = FIG_DIR / f"{s}.pdf"
        if not png.is_file() or png.stat().st_size == 0:
            missing.append(str(png))
        if not pdf.is_file() or pdf.stat().st_size == 0:
            missing.append(str(pdf))

    if missing:
        raise RuntimeError(f"Figuras faltantes o vacías: {missing}")
    print(f"FIGURES GENERATED: {len(stems)} pares (.png 300 DPI + .pdf vectorial) en {FIG_DIR}")


if __name__ == "__main__":
    main()
