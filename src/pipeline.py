"""Pipeline completo Bronce -> Plata -> Oro en un solo comando.

Uso:
    python src/pipeline.py                      # modo por defecto (enproceso)
    python src/pipeline.py --modo secuencial    # 10 procesos, uno tras otro (versión original)
    python src/pipeline.py --modo enproceso     # las 10 etapas en un solo proceso Python
    python src/pipeline.py --modo paralelo      # series y OpenStreetMap a la vez, luego linaje

Opciones de prueba (para demostrar la detección de fallos):
    --omitir reducir.py    salta una etapa a propósito
    --sin-frescura         desactiva la verificación de salidas regeneradas

Requiere la capa Bronce ya descargada (python src/extractor.py y python src/extractor_osm.py).
Se detiene en el primer paso que falle (dentro de su rama), verifica que las salidas
existan y que se hayan regenerado en esta corrida.
"""
import argparse
import contextlib
import io
import os
import runpy
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import pandas as pd

from config import CUARENTENA, ORO, PLATA, RAIZ

PASOS = [
    ("Integración y conciliación de fuentes", "integrar.py"),
    ("Puerta de Calidad (Plata y cuarentena)", "puerta_calidad.py"),
    ("Valores faltantes", "faltantes.py"),
    ("Atípicos y ruido", "atipicos.py"),
    ("Normalización (inicio de Oro)", "normalizar.py"),
    ("Discretización y jerarquías", "discretizar.py"),
    ("Reducción de datos", "reducir.py"),
    ("Plata geoespacial (OpenStreetMap)", "plata_osm.py"),
    ("Oro geoespacial y mapa", "oro_osm.py"),
    ("Linaje de datos", "linaje.py"),
]
# Ramas independientes: las etapas de OpenStreetMap no usan las salidas de las series.
RAMA_SERIES = PASOS[:7]
RAMA_OSM = PASOS[7:9]
ETAPA_FINAL = PASOS[9]  # el linaje necesita las dos ramas terminadas

SALIDAS = [
    PLATA / "series_validas.csv",
    PLATA / "tabla_mensual.csv",
    PLATA / "tabla_limpia.csv",
    PLATA / "tiendas_colima.csv",
    PLATA / "municipios_colima.geojson",
    ORO / "tabla_oro.csv",
    ORO / "parametros_escalado.csv",
    ORO / "tabla_modelado.csv",
    ORO / "tabla_trimestral.csv",
    ORO / "tabla_anual.csv",
    ORO / "tiendas_oro.csv",
    ORO / "tiendas_por_municipio.csv",
    ORO / "linaje_mensual.csv",
    RAIZ / "docs" / "E2" / "mapa_tiendas_colima.png",
]

OMITIR = set()  # solo para pruebas de fallo (--omitir etapa.py)
_candado = Lock()


class EtapaFallida(Exception):
    def __init__(self, nombre, script, detalle):
        super().__init__(nombre)
        self.nombre, self.script, self.detalle = nombre, script, detalle


def informar(texto):
    with _candado:
        print(texto, flush=True)


def ejecutar(nombre, script):
    """Una etapa en un proceso Python aparte (aísla fallos, pero reimporta pandas cada vez)."""
    inicio = time.time()
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(
        [sys.executable, str(RAIZ / "src" / script)],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", env=entorno,
    )
    if r.returncode != 0:
        raise EtapaFallida(nombre, script, r.stdout[-2000:] + "\n" + r.stderr[-3000:])
    informar(f"[OK] {nombre} ({time.time() - inicio:.1f} s)")


def ejecutar_en_proceso(nombre, script):
    """Una etapa dentro de este mismo proceso: pandas se importa una sola vez."""
    inicio = time.time()
    salida = io.StringIO()
    argv_original = sys.argv
    sys.argv = [script]
    try:
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
            runpy.run_path(str(RAIZ / "src" / script), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            raise EtapaFallida(nombre, script, salida.getvalue()[-2000:] + f"\nSystemExit({e.code})")
    except Exception:
        raise EtapaFallida(nombre, script, salida.getvalue()[-2000:] + "\n" + traceback.format_exc()[-3000:])
    finally:
        sys.argv = argv_original
    informar(f"[OK] {nombre} ({time.time() - inicio:.1f} s)")


def correr_rama(pasos, ejecutor):
    for nombre, script in pasos:
        if script in OMITIR:
            informar(f"[OMITIDA] {nombre} ({script}) - solo para pruebas")
            continue
        ejecutor(nombre, script)


def correr_etapas(modo):
    if modo == "secuencial":
        correr_rama(PASOS, ejecutar)
    elif modo == "enproceso":
        correr_rama(PASOS, ejecutar_en_proceso)
    elif modo == "paralelo":
        errores = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            futuros = [pool.submit(correr_rama, RAMA_SERIES, ejecutar),
                       pool.submit(correr_rama, RAMA_OSM, ejecutar)]
            for f in futuros:
                try:
                    f.result()
                except EtapaFallida as e:
                    errores.append(e)
        if errores:
            raise errores[0]
        ejecutar(*ETAPA_FINAL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["secuencial", "enproceso", "paralelo"], default="enproceso")
    ap.add_argument("--omitir", nargs="*", default=[], help="[prueba] etapas a saltar, ej. reducir.py")
    ap.add_argument("--sin-frescura", action="store_true", help="[prueba] desactiva la verificación de salidas nuevas")
    args = ap.parse_args()
    modo = args.modo
    OMITIR.update(args.omitir)

    os.chdir(RAIZ)
    print(f"=== Pipeline Bronce -> Plata -> Oro (modo: {modo}) ===")
    t0 = time.time()
    try:
        correr_etapas(modo)
    except EtapaFallida as e:
        print(f"[FALLO] {e.nombre} ({e.script})")
        print(e.detalle)
        sys.exit(1)

    faltan = [s.relative_to(RAIZ).as_posix() for s in SALIDAS if not s.exists() or s.stat().st_size == 0]
    if faltan:
        print(f"[FALLO] Salidas faltantes o vacías: {faltan}")
        sys.exit(1)

    if not args.sin_frescura:
        viejas = [s.relative_to(RAIZ).as_posix() for s in SALIDAS if s.stat().st_mtime < t0 - 1]
        if viejas:
            print(f"[FALLO] Salidas sin regenerar en esta corrida (datos viejos): {viejas}")
            sys.exit(1)

    bitacora = pd.read_csv(CUARENTENA / "bitacora_puerta.csv").iloc[-1]
    bitacora_osm = pd.read_csv(CUARENTENA / "bitacora_puerta_osm.csv").iloc[-1]
    oro = pd.read_csv(ORO / "tabla_oro.csv")
    tiendas = pd.read_csv(ORO / "tiendas_oro.csv")
    print("\n=== Resumen ===")
    print(
        f"Puerta de Calidad (series): entrada {bitacora['registros_entrada']} | "
        f"válidos {bitacora['registros_validos']} | cuarentena {bitacora['registros_cuarentena']}"
    )
    print(
        f"Puerta de Calidad (tiendas): entrada {bitacora_osm['registros_entrada']} | "
        f"válidos {bitacora_osm['registros_validos']} | cuarentena {bitacora_osm['registros_cuarentena']}"
    )
    print(f"Capa Oro: tabla_oro {oro.shape[0]} filas x {oro.shape[1]} columnas | tiendas_oro {len(tiendas)} filas")
    print(f"Último mes con dato: {oro['mes'].iloc[-1]}")
    print(f"Tiempo total: {time.time() - t0:.1f} s")
    print("Pipeline completado.")


if __name__ == "__main__":
    main()