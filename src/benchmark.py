"""Mide tiempo, memoria y errores del pipeline.

Uso:
    python src/benchmark.py --etiqueta antes --corridas 3
    python src/benchmark.py --etiqueta enproceso --modo enproceso --corridas 3
    python src/benchmark.py --etiqueta paralelo --modo paralelo --corridas 3
"""
import argparse
import json
import platform
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil  # type: ignore

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "E3"
PATRON_ERROR = re.compile(r"traceback|error|exception|fall[oó]", re.IGNORECASE)


def filas_cuarentena() -> int:
    """Total de filas en las bitácoras de la puerta de calidad."""
    total = 0
    for ruta in (RAIZ / "datos" / "cuarentena").glob("bitacora_puerta*.csv"):
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            total += max(0, sum(1 for _ in f) - 1)
    return total


def una_corrida(n: int, etiqueta: str, modo: str) -> dict:
    SALIDA.mkdir(parents=True, exist_ok=True)
    log = SALIDA / f"log_{etiqueta}_{n}.txt"
    t0 = time.perf_counter()
    pico = 0
    with open(log, "w", encoding="utf-8") as f:
        proc = subprocess.Popen([sys.executable, str(RAIZ / "src" / "pipeline.py"), "--modo", modo],
                                cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT)
        p = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                rss = p.memory_info().rss + sum(c.memory_info().rss for c in p.children(recursive=True))
                pico = max(pico, rss)
            except psutil.Error:
                pass
            time.sleep(0.05)
    seg = time.perf_counter() - t0
    with open(log, encoding="utf-8", errors="replace") as f_log:
        lineas_error = sum(1 for linea in f_log if PATRON_ERROR.search(linea))
    return {
        "corrida": n,
        "segundos": round(seg, 2),
        "memoria_pico_mb": round(pico / 1024 / 1024, 1),
        "codigo_salida": proc.returncode,
        "lineas_error_en_log": lineas_error,
        "filas_bitacora_calidad": filas_cuarentena(),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--etiqueta", required=True, help="antes | enproceso | paralelo")
    ap.add_argument("--corridas", type=int, default=3)
    ap.add_argument("--modo", default="secuencial", choices=["secuencial", "enproceso", "paralelo"])
    a = ap.parse_args()

    corridas = []
    for n in range(1, a.corridas + 1):
        print(f"Corrida {n}/{a.corridas} ...", flush=True)
        r = una_corrida(n, a.etiqueta, a.modo)
        print("  ", r)
        corridas.append(r)

    resumen = {
        "etiqueta": a.etiqueta,
        "modo": a.modo,
        "fecha_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "equipo": f"{platform.system()} {platform.release()}, Python {platform.python_version()}, {psutil.cpu_count()} CPU",
        "mediana_segundos": statistics.median(c["segundos"] for c in corridas),
        "mediana_memoria_pico_mb": statistics.median(c["memoria_pico_mb"] for c in corridas),
        "mediana_lineas_error": statistics.median(c["lineas_error_en_log"] for c in corridas),
        "corridas_fallidas": sum(1 for c in corridas if c["codigo_salida"] != 0),
        "corridas": corridas,
    }
    destino = SALIDA / f"benchmark_{a.etiqueta}.json"
    destino.write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nGuardado: {destino.relative_to(RAIZ)}")
    print(f"Mediana: {resumen['mediana_segundos']} s | {resumen['mediana_memoria_pico_mb']} MB | "
          f"errores en log: {resumen['mediana_lineas_error']} | corridas fallidas: {resumen['corridas_fallidas']}")


if __name__ == "__main__":
    main()