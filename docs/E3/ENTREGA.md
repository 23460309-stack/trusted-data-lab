
# Ficha de entrega · E3

**Proyecto:** Trusted Data Lab · **Etapa:** E3 (Optimización y publicación del dataset)
**Autor:** Kevin Gilberto Borjas Avalos (trabajo individual) · **Fecha:** 29 de noviembre de 2026
**Repositorio:** https://github.com/23460309-stack/trusted-data-lab · **Tag:** `e3`

## Entregables

| #  | Entregable                                             | Dónde está                                        |
| -- | ------------------------------------------------------ | --------------------------------------------------- |
| 1  | Optimización medida del pipeline (antes vs. después) | `docs/E3/optimizacion.md`                         |
| 1a | Mediciones crudas (JSON y logs)                        | `docs/E3/benchmark_*.json`, `docs/E3/log_*.txt` |
| 1b | Perfil de ejecución previo                            | `docs/E3/perfil_antes.txt`                        |
| 1c | Script de medición                                    | `src/benchmark.py`                                |
| 2  | Dataset limpio con licencia abierta (ODbL 1.0)         | `dataset/` (`LICENCIA.md`, `SHA256SUMS.txt`)  |
| 2a | Datasheet for Datasets                                 | `docs/E3/datasheet.md`                            |
| 2b | Script que arma el paquete publicable                  | `src/publicar_dataset.py`                         |
| 3  | Ficha de entrega (este documento)                      | `docs/E3/ENTREGA.md`                              |
| 3a | Relatoría de la etapa                                 | `docs/relatoria-E3.md`                            |

## Resultados clave

| Versión                       | Tiempo (mediana de 3)     | Memoria pico     | Errores |
| ------------------------------ | ------------------------- | ---------------- | ------- |
| Antes (secuencial, original)   | 25.55 s                   | 210.1 MB         | 0       |
| **En proceso (elegida)** | **8.21 s (−68 %)** | 228.3 MB (+9 %)  | 0       |
| Paralelo (descartada)          | 19.90 s (−22 %)          | 290.4 MB (+38 %) | 0       |

- Los datos de salida son **idénticos** a los de la versión original (comparación por hash SHA-256).
- **Reducción de errores:** el pipeline ahora detecta salidas que no se regeneraron (antes reportaba éxito con datos viejos). Evidencia en `docs/E3/optimizacion.md`, sección 4.
- **Dataset:** 4 archivos (serie mensual de 694 filas, 209 tiendas, conteo por municipio y límites municipales), con diccionario de datos, metadatos y sumas de verificación.

## Cómo reproducir

```powershell
python -m pip install -r requirements.txt
python src/pipeline.py                                   # modo por defecto: enproceso
python src/benchmark.py --etiqueta antes --corridas 3    # medición (modo secuencial)
python src/benchmark.py --etiqueta enproceso --modo enproceso --corridas 3
python src/publicar_dataset.py                           # arma dataset/
```

## Limitaciones

- Mediciones en un solo equipo y con 3 corridas por versión.
- El INPC es nacional; las tiendas dependen de la cobertura de OpenStreetMap, que es desigual entre municipios.
- La capa Bronce (descargas desde APIs) no se incluye en las mediciones de tiempo.
