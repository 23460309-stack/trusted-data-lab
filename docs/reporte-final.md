
# Reporte Técnico Ejecutivo · Trusted Data Lab

**Observatorio de precios y tiendas de Colima**

**Autor:** Kevin Gilberto Borjas Avalos (trabajo individual) · Ingeniería de Datos, Instituto Tecnológico de Colima

**Fecha:** 4 de diciembre de 2026 · **Tag final:** `e4`

**Repositorio:** https://github.com/23460309-stack/trusted-data-lab

## 1. Resumen ejecutivo

Trusted Data Lab es un pipeline de datos automatizado que toma tres fuentes públicas (INEGI, Banxico y OpenStreetMap), las valida y las convierte en tablas confiables sobre inflación, tipo de cambio y distribución de tiendas en Colima. Los datos pasan por tres capas (Bronce, Plata y Oro) en 10 etapas, con una puerta de calidad que envía a cuarentena lo que no cumple, linaje en cada fila y una declaración de ética.

Resultados principales:

- **Datos:** serie mensual de 694 filas por 39 columnas (enero de 1969 a octubre de 2026) y 209 tiendas en 9 de los 10 municipios de Colima. La última corrida no envió ningún registro a cuarentena (0 de 2510 en series y 0 de 209 en tiendas).
- **Optimización (E3):** el pipeline pasó de 25.55 s a 8.21 s (68 % menos) con solo 9 % más de memoria, con resultados idénticos comprobados por hash.
- **Confiabilidad:** el pipeline detecta salidas que no se regeneraron; antes podía reportar éxito con datos viejos.
- **Automatización:** un flujo de GitHub Actions lo ejecuta cada lunes.
- **Publicación:** el dataset curado se publica bajo licencia ODbL 1.0 con datasheet, diccionario de datos y sumas de verificación.
- **Presentación:** una página web local muestra gráficas, mapa y calidad de los datos. El proyecto se presentó en el Demo Day del 2 de diciembre.

## 2. Problema y objetivo

Los datos económicos y geográficos de México son públicos, pero están dispersos en formatos distintos, con huecos y sin trazabilidad. Quien quiere analizar precios y comercio local en Colima pierde tiempo limpiando datos y no puede comprobar de dónde viene cada cifra.

**Objetivo:** construir un observatorio reproducible que integre esas fuentes, controle su calidad, documente su origen y limitaciones, y entregue tablas listas para usar, actualizadas de forma automática.

## 3. Arquitectura

```
INEGI, Banxico, OpenStreetMap
          |
          v
BRONCE   dato crudo + manifiesto
          |
          v
PLATA    puerta de calidad y cuarentena
          |
          v
ORO      tablas finales + linaje
          |
          v
dataset/ y web/
```

| Capa   | Función                                                                                    | Carpeta                                 |
| ------ | ------------------------------------------------------------------------------------------- | --------------------------------------- |
| Bronce | Guarda cada descarga tal como llegó, con un manifiesto                                     | `datos/bronce/`                       |
| Plata  | Integra, valida (Pandera), imputa y marca atípicos; lo rechazado va a cuarentena           | `datos/plata/`, `datos/cuarentena/` |
| Oro    | Tablas finales: normalización, discretización, reducción, tiendas por municipio y linaje | `datos/oro/`                          |

**Las 10 etapas de `src/pipeline.py`:**

| #  | Etapa                                   | Script                |
| -- | --------------------------------------- | --------------------- |
| 1  | Integración y conciliación de fuentes | `integrar.py`       |
| 2  | Puerta de Calidad (Plata y cuarentena)  | `puerta_calidad.py` |
| 3  | Valores faltantes                       | `faltantes.py`      |
| 4  | Atípicos y ruido                       | `atipicos.py`       |
| 5  | Normalización (inicio de Oro)          | `normalizar.py`     |
| 6  | Discretización y jerarquías           | `discretizar.py`    |
| 7  | Reducción de datos                     | `reducir.py`        |
| 8  | Plata geoespacial (OpenStreetMap)       | `plata_osm.py`      |
| 9  | Oro geoespacial y mapa                  | `oro_osm.py`        |
| 10 | Linaje de datos                         | `linaje.py`         |

## 4. Fuentes de datos

| Fuente                                      | Datos                                                                            | Acceso                                   |
| ------------------------------------------- | -------------------------------------------------------------------------------- | ---------------------------------------- |
| INEGI, Banco de Información Económica     | INPC nacional (serie 910392), desde 1969                                         | API de Indicadores, con token gratuito   |
| Banxico, Sistema de Información Económica | Tipo de cambio FIX (SF43718) e INPC (SP1), desde 2020                            | API del SIE, con token gratuito          |
| OpenStreetMap (Overpass)                    | Tiendas de conveniencia, supermercados y tiendas generales; límites municipales | API pública, una consulta por municipio |

Decisiones sobre las fuentes: el INPC es nacional porque la serie de Colima no estaba disponible en la fuente consultada. Se evaluó el DENUE de INEGI para las tiendas, pero su API no devolvió resultados y se sustituyó por OpenStreetMap.

## 5. Cómo reproducir y operar el pipeline

**Requisitos:** Python 3.13 (probado en Windows), Git, y un token gratuito de INEGI y otro de Banxico.

**Instalación:**

```
git clone https://github.com/23460309-stack/trusted-data-lab.git
cd trusted-data-lab
python -m pip install -r requirements.txt
```

**Tokens:** los scripts de extracción leen los tokens de INEGI y Banxico de variables de entorno. En GitHub Actions se guardan como secretos del repositorio (Settings, Secrets and variables, Actions). Los nombres exactos de las variables están en `src/extractor.py` y en `.github/workflows/captura.yml`. Los tokens nunca se escriben en el código.

**Ejecución, en orden:**

```
python src/extractor.py          # descarga INEGI y Banxico hacia Bronce
python src/extractor_osm.py      # descarga tiendas y límites de OpenStreetMap
python src/pipeline.py           # Plata y Oro (modo por defecto: enproceso)
python src/publicar_dataset.py   # arma la carpeta dataset/
python src/generar_web.py --servir   # abre la página en http://localhost:8000
```

**Resultado esperado de `pipeline.py`:** diez líneas `[OK]`, un resumen con las cifras de la puerta de calidad (por ejemplo 2510 series y 209 tiendas, ninguna en cuarentena), la tabla Oro de 694 filas por 39 columnas, y `Pipeline completado.` Si falla, imprime `[FALLO]` con el nombre de la etapa y termina con código 1.

**Modos del pipeline:** `--modo enproceso` (por defecto, el más rápido), `--modo secuencial` (versión original, un proceso por etapa) y `--modo paralelo` (descartado por su consumo de memoria).

**Automatización:** el flujo "Pipeline Bronce, Plata y Oro" (`.github/workflows/captura.yml`) se ejecuta cada lunes a las 14:00 UTC y también a demanda. Descarga las fuentes, ejecuta el pipeline y guarda los datos nuevos en el repositorio con un commit del bot. Tarda entre 9 y 25 minutos, sobre todo por la descarga de OpenStreetMap.

**Medición:** `python src/benchmark.py --etiqueta prueba --modo enproceso --corridas 3` mide tiempo, memoria pico y errores.

## 6. Calidad, linaje y ética

- **Puerta de calidad:** validaciones con Pandera sobre series y tiendas; los registros rechazados se envían a cuarentena y quedan en una bitácora.
- **Datos faltantes y atípicos:** se imputan y se marcan en columnas propias; los valores extremos se recortan en columnas separadas, sin borrar el dato original.
- **Linaje:** cada fila conserva su fuente (`fuentes_bronce`) y su fecha de ingesta; las tiendas conservan el archivo de origen y la fecha base de OpenStreetMap.
- **Verificación de salidas:** el pipeline comprueba que las 14 salidas esperadas existan y se hayan regenerado en la corrida actual.
- **Ética:** solo datos públicos y agregados; no se conservan nombres de establecimientos ni datos de personas. Se citan las licencias (ODbL de OpenStreetMap, datos oficiales de INEGI y Banxico).
- **Sesgos declarados:** la cobertura de OpenStreetMap es muy desigual (Manzanillo concentra 93 de las 209 tiendas; Ixtlahuacán no tiene ninguna) y refleja el mapeo, no el comercio real. El INPC es nacional, no de Colima.

## 7. Optimización medida (E3)

| Versión                     | Tiempo (mediana de 3) | Memoria pico     | Errores |
| ---------------------------- | --------------------- | ---------------- | ------- |
| Antes (secuencial, original) | 25.55 s               | 210.1 MB         | 0       |
| En proceso (elegida)         | 8.21 s (-68 %)        | 228.3 MB (+9 %)  | 0       |
| Paralelo (descartada)        | 19.90 s (-22 %)       | 290.4 MB (+38 %) | 0       |

El perfil mostró que el tiempo se iba en arrancar Python y reimportar pandas en cada una de las 10 etapas. Ejecutar las etapas en un solo proceso eliminó ese costo. Los archivos de salida son idénticos a los de la versión original (comparación por hash SHA-256).

**Reducción de errores:** se encontró un fallo silencioso (el pipeline solo comprobaba que las salidas existieran, así que podía reportar éxito con datos viejos). Ahora exige que se hayan regenerado. En la prueba, al omitir una etapa a propósito, antes terminaba con éxito (código 0) y ahora falla (código 1) y lista los archivos viejos.

## 8. Dataset publicado

La carpeta `dataset/` contiene cuatro archivos de datos (serie mensual, tiendas, tiendas por municipio y límites municipales), un diccionario de datos, metadatos, sumas SHA-256 y la licencia. Se publica bajo **ODbL 1.0**, porque incluye datos derivados de OpenStreetMap, cuya licencia exige compartir igual. La ficha completa (motivación, composición, recolección, preprocesamiento y usos recomendados y no recomendados) está en `docs/E3/datasheet.md`.

## 9. Guía de operación y solución de problemas

| Síntoma                                              | Causa                                                      | Solución                                                                                                       |
| ----------------------------------------------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `git push` rechazado con error 403                  | Credencial de otra cuenta guardada en Windows              | Borrar la credencial guardada y autenticarse con la cuenta correcta                                             |
| `ModuleNotFoundError`                               | Dependencias sin instalar                                  | `python -m pip install -r requirements.txt`                                                                   |
| Overpass responde 502, 504 o se agota el tiempo       | Servidores de OpenStreetMap saturados                      | El extractor reintenta con varios servidores; si faltan municipios, repetir con `--solo-limites` o más tarde |
| `git push` rechazado ("fetch first")                | El flujo de GitHub subió datos mientras se trabajaba      | `git pull --no-rebase --no-edit` y volver a subir; no hacer `push` mientras corre el flujo                  |
| `git pull` aborta por cambios locales en `datos/` | El pipeline regeneró archivos que el bot también cambió | `git restore` de esos archivos y repetir el `pull`                                                          |
| `[FALLO] Salidas sin regenerar`                     | Una etapa no produjo su archivo en esta corrida            | Revisar la etapa indicada; correr el pipeline completo                                                          |
| El flujo de GitHub falla al instalar librerías       | `requirements.txt` incompleto                            | Agregar las librerías (geopandas, pyogrio, pyproj, shapely) con sus versiones                                  |

## 10. Relatoría final de aprendizaje

| Etapa | Qué se construyó                                                                                                         |
| ----- | -------------------------------------------------------------------------------------------------------------------------- |
| E0    | Repositorio, propuesta, entrevista de campo a un dueño de abarrotes, extractor de la capa Bronce y flujo automático      |
| E1    | Plata y Oro de series: integración, puerta de calidad, faltantes, atípicos, normalización, discretización y reducción |
| E2    | Datos geoespaciales de OpenStreetMap, linaje, ética y pipeline automático completo                                       |
| E3    | Optimización medida, dataset publicado con datasheet                                                                      |
| E4    | Presentación en el Demo Day y este reporte                                                                                |

**Aprendizajes:**

- **Medir antes de optimizar.** Mi hipótesis era que el cuello de botella estaba en la red o en pandas; era el arranque repetido de procesos.
- **"Sin errores" no es lo mismo que "confiable".** El pipeline podía fallar sin avisar; una verificación pequeña lo arregló.
- **Las fuentes reales fallan.** Una serie que no existía, una API sin resultados y servidores saturados obligaron a cambiar de plan y documentarlo.
- **Documentar las limitaciones da credibilidad.** Declarar los sesgos de OpenStreetMap y el INPC nacional hace más útil el dato, no menos.
- **Registrar los errores ayuda.** Mi sistema de calidad personal acumuló 11 defectos con su corrección; varios se repitieron en forma de patrón (red, entorno, configuración).

## 11. Modelo de negocio y sostenibilidad

**Propuesta de valor:** los datos de origen son gratuitos; lo que se ofrece es tenerlos actualizados, validados, con procedencia documentada y listos para usar, sin que el cliente tenga que limpiarlos.

| Clientes posibles                                   | Qué obtienen                                                                           |
| --------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Comercios y cadenas locales                         | Zonas con poca cobertura de tiendas y seguimiento de la inflación para ajustar precios |
| Importadores y negocios que compran en dólares     | Tipo de cambio e INPC en una sola vista actualizada                                     |
| Gobierno municipal o estatal y cámaras de comercio | Distribución del comercio por municipio con cada cifra rastreable                      |
| Consultores, analistas y estudiantes                | Tablas listas en lugar de semanas de limpieza                                           |
| Empresas de datos                                   | Un esquema Bronce, Plata y Oro reutilizable con otras fuentes                           |

**Posibles ingresos (hipótesis por validar con clientes):** suscripción por actualización periódica de datos y tablero, servicio a la medida (nuevas fuentes o municipios) y consultoría de calidad de datos. Antes de fijar precios habría que validar la disposición a pagar con entrevistas, como la que se hizo en E0.

**Costos:** las fuentes y GitHub Actions son gratuitos en este uso; el costo principal es el tiempo de mantenimiento y, si se vendiera, un alojamiento para la página en línea.

**Sostenibilidad técnica:** ejecución semanal automática, código modular por etapas, dependencias fijadas, pruebas de verificación de salidas y bitácora de calidad.

**Riesgos y cómo mitigarlos:**

- **Dependencia de APIs externas** (cambios o caídas): guardar siempre Bronce, reintentos con varios servidores.
- **Licencia ODbL (compartir igual):** conservar la atribución y publicar las bases derivadas con la misma licencia.
- **Gestión de tokens:** guardarlos solo como secretos y regenerarlos si se exponen.
- **Cobertura desigual de OpenStreetMap:** declararla y, en una versión comercial, complementar con otras fuentes.

## 12. Limitaciones y trabajo futuro

- El INPC es nacional; buscar una fuente con detalle por ciudad.
- Las mediciones se hicieron en un solo equipo, con 3 corridas por versión.
- La descarga de OpenStreetMap depende de servidores públicos y puede alargar el flujo automático hasta cerca de 25 minutos.
- Trabajo futuro: más fuentes (ventas y precios por producto), una versión en línea de la página, y que el flujo de GitHub haga `git pull` antes de subir sus datos para evitar rechazos.

## 13. Anexo: entregas y enlaces

| Entrega | Contenido                                       | Tag    |
| ------- | ----------------------------------------------- | ------ |
| E0      | Propuesta, capa Bronce, flujo automático       | `e0` |
| E1      | Plata y Oro de series                           | `e1` |
| E2      | Geoespacial, linaje, ética y pipeline completo | `e2` |
| E3      | Optimización, dataset y datasheet              | `e3` |
| E4      | Reporte final y Demo Day                        | `e4` |

Documentos clave: `docs/E3/optimizacion.md`, `docs/E3/datasheet.md`, `docs/etica-datos.md`, `docs/relatoria-E1.md` a `docs/relatoria-E3.md` y `dataset/LICENCIA.md`.
