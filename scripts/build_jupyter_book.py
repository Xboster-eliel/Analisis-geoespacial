"""Generador principal de los 33 documentos Markdown y Jupyter del libro en ``book/``."""
from __future__ import annotations

from pathlib import Path
import re
import sys

import nbformat

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_book.cap01 import build_home_and_cap01
from build_book.cap02_glm import build_cap02_glm
from build_book.cap02_point import build_cap02_point
from build_book.cap03_explore_glm import build_cap03_explore_glm
from build_book.cap03_models import build_cap03_models_and_closing
from build_book.cap04_surface import build_cap04_surface
from build_book.programa_editorial import build_programa_editorial
from build_book.nb_helpers import BOOK_ROOT, load_bib_keys

CITE_RE = re.compile(r"@([A-Za-z][A-Za-z0-9_]+)")
EQ_REF_RE = re.compile(r"\{eq\}`([^`]+)`")
EQ_LABEL_RE = re.compile(r":label:\s*(eq-[A-Za-z0-9_-]+)")
EQ_DOLLAR_RE = re.compile(r"\$\$\s*\(([^)]+)\)\s*$", flags=re.MULTILINE)


def _extract_prose(path: Path) -> str:
    if path.suffix == ".ipynb":
        nb = nbformat.read(path, as_version=4)
        return "\n\n".join(c.source for c in nb.cells if c.cell_type == "markdown")
    return path.read_text(encoding="utf-8")


def validate_citations_and_equations(rel_files: list[str]) -> tuple[int, int]:
    """Verifica que todas las citas @Clave y referencias {eq} existan exactamente."""
    bib_keys = load_bib_keys()
    missing_cites: list[tuple[str, str]] = []
    eq_defs: set[str] = set()
    eq_refs: list[tuple[str, str]] = []
    cite_count = 0

    for rel in rel_files:
        text = _extract_prose(BOOK_ROOT / rel)
        for match in re.finditer(r"\[[^\]]*\]", text):
            for key in CITE_RE.findall(match.group(0)):
                cite_count += 1
                if key not in bib_keys:
                    missing_cites.append((rel, key))
        eq_defs.update(EQ_LABEL_RE.findall(text))
        eq_defs.update(EQ_DOLLAR_RE.findall(text))
        for ref in EQ_REF_RE.findall(text):
            eq_refs.append((rel, ref))

    missing_eqs = [(r, q) for r, q in eq_refs if q not in eq_defs]
    if missing_cites:
        raise ValueError(f"Claves bibliográficas inexistentes: {missing_cites}")
    if missing_eqs:
        raise ValueError(f"Referencias de ecuaciones inexistentes: {missing_eqs}")
    return cite_count, len(eq_defs)


def main() -> None:
    written: list[str] = []
    written.extend(build_home_and_cap01())
    written.extend(build_cap02_point())
    written.extend(build_cap02_glm())
    written.extend(build_cap03_explore_glm())
    written.extend(build_cap03_models_and_closing())
    written.extend(build_cap04_surface())
    written.extend(build_programa_editorial())
    n_cites, n_eqs = validate_citations_and_equations(written)
    print(f"BOOK FILES WRITTEN: {len(written)} (citas validadas={n_cites}, ecuaciones etiquetadas={n_eqs})")
    for rel in written:
        print(f"  - book/{rel}")


if __name__ == "__main__":
    main()
