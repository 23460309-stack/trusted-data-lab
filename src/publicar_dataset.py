"""Arma el paquete del dataset curado en dataset/ (copias de la capa Oro + diccionario + sumas SHA-256).

Uso:  python src/publicar_dataset.py
Ejecútalo después de python src/pipeline.py.
"""
import hashlib
import json
import shutil
from datetime import datetime, timezone

import pandas as pd

from config import ORO, PLATA, RAIZ

DESTINO = RAIZ / "dataset"
ARCHIVOS = [
    (ORO / "tabla_oro.csv", "serie_mensual_oro.csv",
     "Serie mensual integrada y normalizada: INPC (INEGI) y tipo de cambio FIX (Banxico)"),
    (ORO / "tiendas_oro.csv", "tiendas_colima.csv",
     "Tiendas de Colima (OpenStreetMap) con su municipio asignado"),
    (ORO / "tiendas_por_municipio.csv", "tiendas_por_municipio.csv",
     "Conteo de tiendas por municipio"),
    (PLATA / "municipios_colima.geojson", "municipios_colima.geojson",
     "Límites municipales de Colima (OpenStreetMap)"),
]

LICENCIA = """# Licencia del dataset

**Open Database License (ODbL) 1.0** — https://opendatacommons.org/licenses/odbl/1-0/

Puedes copiar, distribuir, adaptar y usar estos datos con cualquier fin, siempre que:

1. **Atribuyas** las fuentes (ver abajo).
2. **Compartas igual**: si publicas una base de datos derivada, debe ir bajo ODbL.
3. **Mantengas abierto**: no uses medidas técnicas que impidan a otros ejercer estos mismos derechos.

## Atribución

- Tiendas y límites municipales: © colaboradores de OpenStreetMap (https://www.openstreetmap.org/copyright), licencia ODbL.
- Índice Nacional de Precios al Consumidor: INEGI, Banco de Información Económica (https://www.inegi.org.mx).
- Tipo de cambio FIX: Banco de México, Sistema de Información Económica (https://www.banxico.org.mx).
- Procesamiento y curaduría: Kevin Gilberto Borjas Avalos, proyecto Trusted Data Lab (Instituto Tecnológico de Colima).

Nota: la ODbL se eligió porque el conjunto incluye datos derivados de OpenStreetMap, cuya licencia exige compartir igual.
Los datos de INEGI y Banxico son información pública de esas instituciones.
"""


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def diccionario(df, archivo):
    filas = []
    for col in df.columns:
        s = df[col]
        num = pd.api.types.is_numeric_dtype(s)
        ej = s.dropna().iloc[0] if s.notna().any() else ""
        filas.append({
            "archivo": archivo, "columna": col, "tipo": str(s.dtype),
            "no_nulos": int(s.notna().sum()), "nulos": int(s.isna().sum()),
            "minimo": s.min() if num and s.notna().any() else "",
            "maximo": s.max() if num and s.notna().any() else "",
            "ejemplo": str(ej)[:60],
        })
    return filas


def main():
    DESTINO.mkdir(exist_ok=True)
    meta, dicc = {"generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "archivos": []}, []
    for origen, nombre, descripcion in ARCHIVOS:
        if not origen.exists():
            raise SystemExit(f"Falta {origen.relative_to(RAIZ)}. Corre primero: python src/pipeline.py")
        shutil.copyfile(origen, DESTINO / nombre)
        info = {"archivo": nombre, "descripcion": descripcion, "bytes": (DESTINO / nombre).stat().st_size,
                "sha256": sha256(DESTINO / nombre)}
        if nombre.endswith(".csv"):
            df = pd.read_csv(DESTINO / nombre)
            info.update(filas=len(df), columnas=len(df.columns))
            dicc += diccionario(df, nombre)
            if "mes" in df.columns:
                info["cobertura_temporal"] = f"{df['mes'].min()} a {df['mes'].max()}"
        else:
            geo = json.loads((DESTINO / nombre).read_text(encoding="utf-8"))
            info.update(elementos=len(geo.get("features", [])))
        meta["archivos"].append(info)
        print(f"  [ok] {nombre}: " + ", ".join(f"{k}={v}" for k, v in info.items() if k in ("filas", "columnas", "elementos", "cobertura_temporal")))

    pd.DataFrame(dicc).to_csv(DESTINO / "diccionario_datos.csv", index=False, encoding="utf-8")
    (DESTINO / "LICENCIA.md").write_text(LICENCIA, encoding="utf-8")
    (DESTINO / "metadatos.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    sumas = [f"{sha256(DESTINO / a['archivo'])}  {a['archivo']}" for a in meta["archivos"]]
    (DESTINO / "SHA256SUMS.txt").write_text("\n".join(sumas) + "\n", encoding="utf-8")
    print(f"\nPaquete listo en {DESTINO.relative_to(RAIZ)}/ ({len(meta['archivos'])} archivos de datos + diccionario, licencia, metadatos y sumas)")


if __name__ == "__main__":
    main()