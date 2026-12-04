"""Convierte docs/reporte-final.md en docs/reporte-final.pdf (usa Edge o Chrome ya instalados).

Uso:  python src/generar_reporte.py
Requiere:  python -m pip install markdown
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown  # type: ignore

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / "docs" / "reporte-final.md"
SALIDA = RAIZ / "docs" / "reporte-final.pdf"

CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1a1a1a; }
h1 { font-size: 22pt; margin: 0 0 4pt; color: #0e3d7e; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; color: #0e3d7e; border-bottom: 1px solid #cce3fd; padding-bottom: 2pt; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #c8ccd2; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #eef4fc; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9pt; background: #f2f3f5; padding: 0 2pt; border-radius: 2pt; }
pre { background: #f2f3f5; padding: 7pt 9pt; border-radius: 4pt; font-size: 8.8pt; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
"""

NAVEGADORES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def buscar_navegador():
    for ruta in NAVEGADORES:
        if os.path.exists(ruta):
            return ruta
    for nombre in ("msedge", "google-chrome", "chromium", "chrome"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    raise SystemExit("No encontré Edge ni Chrome. Instala uno de los dos o abre el .html y usa Imprimir > Guardar como PDF.")


def main():
    if not FUENTE.exists():
        raise SystemExit(f"Falta {FUENTE.relative_to(RAIZ)}")
    cuerpo = markdown.markdown(FUENTE.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
    html = f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Reporte Técnico Ejecutivo</title><style>{CSS}</style></head><body>{cuerpo}</body></html>'
    (RAIZ / "docs" / "reporte-final.html").write_text(html, encoding="utf-8")

    with tempfile.TemporaryDirectory() as perfil:
        cmd = [buscar_navegador(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
               f"--user-data-dir={perfil}", f"--print-to-pdf={SALIDA}", (RAIZ / "docs" / "reporte-final.html").as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            cmd.insert(1, "--no-sandbox")
        subprocess.run(cmd, check=False, capture_output=True, timeout=120)
    if not SALIDA.exists() or SALIDA.stat().st_size == 0:
        raise SystemExit("No se generó el PDF. Abre docs/reporte-final.html en el navegador y usa Imprimir > Guardar como PDF.")
    print(f"Listo: {SALIDA.relative_to(RAIZ)} ({SALIDA.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()