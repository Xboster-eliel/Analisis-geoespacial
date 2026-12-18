"""Construye el sitio unificado para GitHub Pages (Jupyter Book 2 + Dashboard interactivo en /dashboard/).

Uso:
    python scripts/build_gh_pages_site.py
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = REPO_ROOT / "_build"
HTML_DIR = BUILD_DIR / "html"
SITE_DIR = BUILD_DIR / "gh-pages-site"
WEB_DIR = REPO_ROOT / "dashboard" / "web"
SERVER_DIR = REPO_ROOT / "dashboard" / "server"
SERVER_EXE = SERVER_DIR / "target" / "pages" / "release" / "mcs-dashboard-server.exe"


def _tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt":
        found_cmd = shutil.which(f"{name}.cmd")
        if found_cmd:
            return found_cmd
    raise RuntimeError(f"No se encontró la herramienta '{name}' en PATH.")


def _run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    print(f">>> [{cwd.name}] {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(cwd), env=env, check=True)


def serve_site(port: int = 8765) -> None:
    if not SITE_DIR.is_dir():
        raise RuntimeError(f"No existe {SITE_DIR}; compila primero sin --serve.")
    root = SITE_DIR.resolve()

    class GhPagesHandler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path: str) -> str:
            clean = path.split("?", 1)[0].split("#", 1)[0]
            if clean == "/":
                clean = "/Analisis-geoespacial/"
            if clean.startswith("/Analisis-geoespacial/"):
                clean = clean[len("/Analisis-geoespacial") :]
            elif clean == "/Analisis-geoespacial":
                clean = "/"
            parts = [x for x in clean.split("/") if x and x not in (".", "..")]
            return str(root.joinpath(*parts))

        def log_message(self, format: str, *args: object) -> None:
            return

    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", port),
        functools.partial(GhPagesHandler, directory=str(root)),
    )
    print(f"STATIC_QA_SERVER on http://127.0.0.1:{port}/Analisis-geoespacial/", flush=True)
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", type=int, nargs="?", const=8765, default=None)
    args = parser.parse_args()
    if args.serve is not None:
        serve_site(args.serve)
        return

    _run([_tool("cargo"), "build", "--release", "--target-dir", "target/pages"], cwd=SERVER_DIR)

    # 1. Limpieza de artefactos previos para evitar archivos duplicados en _build/html
    if HTML_DIR.exists():
        shutil.rmtree(HTML_DIR)
    if SITE_DIR.exists():
        shutil.rmtree(SITE_DIR)

    # 2. Compilar Jupyter Book 2 / MyST con BASE_URL=/Analisis-geoespacial
    myst_env = os.environ.copy()
    myst_env["BASE_URL"] = "/Analisis-geoespacial"
    _run([_tool("npx"), "-y", "mystmd", "build", "--html"], cwd=REPO_ROOT, env=myst_env)

    if not (HTML_DIR / "index.html").is_file():
        raise RuntimeError(f"No se generó {HTML_DIR / 'index.html'}")

    # 3. Copiar libro a _build/gh-pages-site/
    shutil.copytree(HTML_DIR, SITE_DIR)

    # 4. Compilar frontend en modo estático para GitHub Pages y copiar a /dashboard/
    _run([_tool("npm"), "run", "build:pages"], cwd=WEB_DIR)
    dash_dir = SITE_DIR / "dashboard"
    shutil.copytree(WEB_DIR / "dist", dash_dir)

    # 5. Materializar todos los endpoints JSON, mapas base, CSVs, figuras y PDF desde el servidor Rust
    _run([str(SERVER_EXE), "--export-static", str(dash_dir)], cwd=REPO_ROOT)

    # 5b. Preparar lector web del Artículo Q1 en inglés en /articulo/
    art_src = REPO_ROOT / "articulo"
    art_dst = SITE_DIR / "articulo"
    if not (art_src / "web" / "index.html").is_file():
        raise RuntimeError(f"Falta {art_src / 'web' / 'index.html'}")
    if not (art_src / "manuscript_mcs_colombia_en.pdf").is_file():
        raise RuntimeError("Falta articulo/manuscript_mcs_colombia_en.pdf; ejecuta scripts/sync_article_snapshot.py")
    art_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(art_src / "web" / "index.html", art_dst / "index.html")
    shutil.copy2(art_src / "manuscript_mcs_colombia_en.pdf", art_dst / "manuscript_mcs_colombia_en.pdf")
    shutil.copy2(art_src / "metadata.json", art_dst / "metadata.json")
    if (art_src / "figures").is_dir():
        shutil.copytree(art_src / "figures", art_dst / "figures")

    # 6. Desactivar Jekyll en GitHub Pages
    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")

    # 7. Auditoría de tamaños e integridad antes de publicar
    required = [
        SITE_DIR / "index.html",
        SITE_DIR / ".nojekyll",
        dash_dir / "index.html",
        dash_dir / "static-api" / "overview.json",
        dash_dir / "static-api" / "maps" / "basemap.json",
        dash_dir / "static-api" / "maps" / "basemap-satellite.jpg",
        dash_dir / "static-api" / "parametric" / "first-order" / "P1.json",
        dash_dir / "static-api" / "areal" / "exploratory" / "P1.json",
        dash_dir / "static-api" / "surface" / "kriging" / "P1.json",
        dash_dir / "static-api" / "surface" / "gp" / "P1.json",
        dash_dir / "static-api" / "export" / "sensitivity_matrix.csv",
        art_dst / "index.html",
        art_dst / "manuscript_mcs_colombia_en.pdf",
        art_dst / "metadata.json",
        art_dst / "figures" / "fig_graphical_abstract.png",
    ]
    missing = [str(p.relative_to(SITE_DIR)) for p in required if not p.is_file()]
    if missing:
        raise RuntimeError(f"Faltan archivos esenciales en _build/gh-pages-site: {missing}")

    all_files = [p for p in SITE_DIR.rglob("*") if p.is_file()]
    total_mb = sum(p.stat().st_size for p in all_files) / (1024 * 1024)
    largest = max(all_files, key=lambda p: p.stat().st_size)
    largest_mb = largest.stat().st_size / (1024 * 1024)

    print(
        f"GH_PAGES_SITE READY: files={len(all_files)}, total_mb={total_mb:.2f} MB, "
        f"max_file={largest.relative_to(SITE_DIR)} ({largest_mb:.2f} MB)"
    )
    if total_mb > 900:
        raise RuntimeError(f"El sitio excede 900 MB ({total_mb:.2f} MB)")
    if largest_mb > 50:
        raise RuntimeError(f"Archivo demasiado grande para GitHub ({largest_mb:.2f} MB)")


if __name__ == "__main__":
    main()
