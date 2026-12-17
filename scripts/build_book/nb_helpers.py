"""Utilidades modulares para ensamblar archivos Markdown y cuadernos Jupyter del libro."""
from __future__ import annotations

from pathlib import Path
import re
import textwrap

import nbformat as nbf

REPO_ROOT = Path(__file__).resolve().parents[2]
BOOK_ROOT = REPO_ROOT / "book"
BIB_PATH = BOOK_ROOT / "references_book.bib"

SETUP_CODE = textwrap.dedent(
    """\
    # Inicialización del entorno reproducible del libro
    import sys
    from pathlib import Path

    for _cand in (Path.cwd(), Path.cwd().parent, Path.cwd() / "book"):
        if (_cand / "_utils" / "book_viz.py").is_file():
            if str(_cand) not in sys.path:
                sys.path.insert(0, str(_cand))
            break

    from IPython.display import display
    from _utils import book_viz as bv
    """
)


def md_cell(text: str) -> nbf.NotebookNode:
    """Crea una celda Markdown limpia."""
    return nbf.v4.new_markdown_cell(textwrap.dedent(text).strip() + "\n")


def code_cell(code: str, hidden: bool = True) -> nbf.NotebookNode:
    """Crea una celda de código Python colapsada por defecto mediante ``hide-input``."""
    tags = ["hide-input"] if hidden else []
    return nbf.v4.new_code_cell(
        source=textwrap.dedent(code).strip() + "\n",
        metadata={"tags": tags},
    )


def setup_cell() -> nbf.NotebookNode:
    """Celda inicial portátil de importación oculta también en lectura minimalista."""
    return code_cell(SETUP_CODE, hidden=True)


def write_markdown(rel_path: str, content: str) -> Path:
    """Escribe un archivo Markdown bajo ``book/`` con codificación UTF-8."""
    dest = BOOK_ROOT / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(textwrap.dedent(content).lstrip("\n").rstrip() + "\n", encoding="utf-8")
    return dest


def write_notebook(rel_path: str, cells: list[nbf.NotebookNode]) -> Path:
    """Construye y escribe un cuaderno Jupyter nbformat v4 válido bajo ``book/``."""
    dest = BOOK_ROOT / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    nb = nbf.v4.new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.12",
            },
        },
    )
    nbf.write(nb, dest)
    return dest


def load_bib_keys() -> set[str]:
    """Extrae las claves BibTeX exactas definidas en ``book/references_book.bib``."""
    raw = BIB_PATH.read_text(encoding="utf-8")
    return set(re.findall(r"^@[A-Za-z]+\{([^,\s]+),", raw, flags=re.MULTILINE))
