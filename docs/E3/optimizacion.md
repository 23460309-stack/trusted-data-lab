
# E3 · Optimización medida del pipeline

**Proyecto:** Trusted Data Lab · **Autor:** Kevin Gilberto Borjas Avalos

## 1. Qué se midió y cómo

- **Tiempo total** de ejecución del pipeline completo (10 etapas), **memoria pico** (suma del proceso principal y sus subprocesos) y **errores** (líneas de error en el log y corridas fallidas).
- Herramienta: `src/benchmark.py` (usa `psutil`). Cada versión se ejecutó **3 veces** y se reporta la **mediana**, porque la primera corrida suele ser más lenta (caché del sistema).
- Mismo equipo para todas las mediciones (Windows, Python 3.13). Los logs y el JSON de cada medición están en `docs/E3/`.
- Perfil previo (`cProfile`): `pipeline.py` lanzaba cada etapa como un proceso Python aparte (10 en total), y cada uno reimportaba pandas. Las etapas más ligeras (`integrar`, `discretizar`, `reducir`) tardaban 1.4-1.5 s, casi todo arranque.

## 2. Resultados

| Versión                          | Tiempo (mediana)                              | Memoria pico     | Errores en log | Corridas fallidas |
| --------------------------------- | --------------------------------------------- | ---------------- | -------------- | ----------------- |
| Antes (`secuencial`, original)  | 25.55 s                                       | 210.1 MB         | 0              | 0                 |
| `enproceso` (**elegida**) | **8.21 s** (−68 %, 3.1× más rápido) | 228.3 MB (+9 %)  | 0              | 0                 |
| `paralelo`                      | 19.90 s (−22 %)                              | 290.4 MB (+38 %) | 0              | 0                 |

**Decisión:** el modo por defecto es `enproceso`. Ahorra casi 17 s por ejecución a cambio de un 9 % más de memoria. El modo `paralelo` se descartó: mejora poco el tiempo y cuesta mucha más memoria, porque dos procesos reimportan las librerías a la vez. El modo `secuencial` se conserva (`--modo secuencial`) para reproducir la línea base.

## 3. Verificación de equivalencia

Se calculó el hash SHA-256 de los archivos de Plata y Oro (excepto el linaje, que guarda fechas de ejecución) antes y después de cada optimización. La comparación entre la versión original y las versiones `enproceso` y `paralelo` **no mostró diferencias**: la optimización no cambió ningún dato de salida.

## 4. Reducción de errores

**Problema encontrado:** el pipeline solo verificaba que los archivos de salida existieran. Si una etapa dejaba de generar su salida, quedaba el archivo de la corrida anterior y el pipeline reportaba éxito con datos viejos (fallo silencioso).

**Mejora:** además de existir, cada salida debe haberse **regenerado en la corrida actual**; si no, el pipeline falla con código de salida 1 y lista los archivos viejos.

**Prueba de fallo** (se omite a propósito la etapa `plata_osm.py` con `--omitir`):

| Escenario                         | Antes                                                        | Después                                                                                       |
| --------------------------------- | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| Una etapa no regenera sus salidas | `Pipeline completado.` (código 0, **falso éxito**) | `[FALLO] Salidas sin regenerar... tiendas_colima.csv, municipios_colima.geojson` (código 1) |

Además, en los modos `enproceso` y `paralelo` una etapa que falla se reporta con su nombre y su traza, y detiene el pipeline.

## 5. Limitaciones

- Mediciones en un solo equipo y con 3 corridas por versión; los tiempos absolutos variarán en otra máquina, pero la proporción debería mantenerse.
- La capa Bronce (descarga desde las APIs) no forma parte de estas mediciones: depende de la red y de servicios externos.
- En `enproceso`, las etapas comparten un proceso; si alguna dejara estado global, podría afectar a las siguientes. Se verificó que los resultados son idénticos a los de la versión original.
