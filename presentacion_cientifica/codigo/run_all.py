"""Orquestador maestro reproducible para la presentación científica MCS Colombia (2001–2020).

Ejecuta secuencialmente:
1. 01_generate_figures.py
2. 02_export_tables_and_traceability.py
3. 03_build_pptx_and_script.py
4. 04_export_pdf_and_visual_qa.py (--phase check y, opcionalmente, --phase render)

Uso:
    python presentacion_cientifica/codigo/run_all.py
    python presentacion_cientifica/codigo/run_all.py --skip-render
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent


def _has_mods(*mods: str) -> bool:
    return all(importlib.util.find_spec(m) is not None for m in mods)


def _run_script(script_name: str, extra_args: list[str] | None = None, *, needs_office_deps: bool = False) -> None:
    script_path = CODE_DIR / script_name
    args = extra_args or []

    if needs_office_deps and not _has_mods("pptx", "openpyxl"):
        uv_exe = shutil.which("uv")
        if uv_exe is None:
            raise RuntimeError(
                f"El intérprete actual ({sys.executable}) no tiene python-pptx/openpyxl y 'uv' no está en PATH."
            )
        env = os.environ.copy()
        env.setdefault("UV_LINK_MODE", "copy")
        cmd = [
            uv_exe, "run",
            "--with", "python-pptx",
            "--with", "openpyxl",
            "--with", "pillow",
            "--with", "pandas",
            "--with", "numpy",
            "python", str(script_path), *args,
        ]
    else:
        env = os.environ.copy()
        cmd = [sys.executable, str(script_path), *args]

    print(f">>> Ejecutando {' '.join(cmd)}")
    subprocess.run(cmd, env=env, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reproduce todos los entregables de presentacion_cientifica.")
    parser.add_argument("--skip-render", action="store_true", help="Omite la exportación PDF vía PowerPoint COM y pdftoppm.")
    args = parser.parse_args()

    _run_script("01_generate_figures.py", needs_office_deps=False)
    _run_script("02_export_tables_and_traceability.py", needs_office_deps=True)
    _run_script("03_build_pptx_and_script.py", needs_office_deps=True)
    _run_script("04_export_pdf_and_visual_qa.py", ["--phase", "check"], needs_office_deps=True)
    if not args.skip_render:
        _run_script("04_export_pdf_and_visual_qa.py", ["--phase", "render"], needs_office_deps=False)

    print("RUN_ALL COMPLETE")


if __name__ == "__main__":
    main()
