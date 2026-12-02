
# Datasheet · Observatorio de precios y tiendas de Colima

**Proyecto:** Trusted Data Lab (Ingeniería de Datos, Instituto Tecnológico de Colima)
**Autor y contacto:** Kevin Gilberto Borjas Avalos · 23460309@colima.tecnm.mx
**Repositorio:** https://github.com/23460309-stack/trusted-data-lab
**Carpeta del dataset:** `dataset/` · **Licencia:** ODbL 1.0 (ver `dataset/LICENCIA.md`)
**Formato de la ficha:** Datasheets for Datasets (Gebru et al.), adaptado.

## 1. Motivación

- **¿Para qué se creó?** Para tener, en un solo lugar y con calidad verificada, la evolución de los precios (inflación), el tipo de cambio y la distribución de tiendas de abarrotes y supermercados en Colima. Es el producto final (capa Oro) de un pipeline Bronce → Plata → Oro que valida, limpia y documenta cada dato.
- **¿Quién lo creó y con qué fin?** Kevin Gilberto Borjas Avalos, como proyecto integrador de Ingeniería de Datos. Fin académico y de demostración; no se creó por encargo ni con financiamiento externo.
- **Problema que atiende:** las fuentes públicas (INEGI, Banxico, OpenStreetMap) se publican en formatos distintos, con huecos y sin trazabilidad. Aquí se integran, se controlan y se documentan.

## 2. Composición

El paquete tiene 4 archivos de datos más metadatos:

| Archivo                       | Filas        | Columnas | Contenido                                                                                        |
| ----------------------------- | ------------ | -------- | ------------------------------------------------------------------------------------------------ |
| `serie_mensual_oro.csv`     | 694          | 39       | Serie mensual de enero de 1969 a octubre de 2026: INPC, tipo de cambio FIX y variables derivadas |
| `tiendas_colima.csv`        | 209          | 11       | Una fila por tienda (tipo, marca, coordenadas, municipio)                                        |
| `tiendas_por_municipio.csv` | 10           | 17       | Conteos, densidad (tiendas por 100 km²) y porcentaje con marca por municipio                    |
| `municipios_colima.geojson` | 10 elementos | —       | Límites municipales                                                                             |

Archivos de apoyo: `diccionario_datos.csv` (cada columna: tipo, nulos, mínimo, máximo, ejemplo), `metadatos.json`, `SHA256SUMS.txt` (sumas para verificar integridad) y `LICENCIA.md`.

**Columnas de la serie mensual, por familia** (detalle completo en el diccionario):

- **Identificador de periodo:** `mes`, `anio`, `decada`, `semestre`, `trimestre`, `trimestre_num`.
- **Valores originales:** `inpc_inegi`, `inpc_banxico` (dos fuentes del mismo índice), `tc_fix_prom` y `tc_fix_cierre` (promedio y cierre mensual del tipo de cambio), `tc_dias` y `tc_mes_parcial` (días con dato y si el mes está incompleto).
- **Imputación:** `inpc_banxico_imputado`, `tc_fix_prom_imputado`, `tc_fix_cierre_imputado` (indican si el valor fue completado), `tc_fix_prom_suav` (versión suavizada).
- **Variaciones y atípicos:** `var_inpc_pct`, `var_tc_pct` (variación porcentual mensual), sus puntajes z (`*_z`), banderas de atípico (`*_atipico`) y versiones recortadas (`*_w`).
- **Escalados:** columnas `*_minmax` y `*_zscore` para modelado.
- **Categorías:** `inflacion_cat`, `inflacion_grupo`, `tc_nivel_ancho`, `tc_nivel_frec`, `tc_var_cuartil` (discretizaciones del proceso de preprocesamiento).
- **Linaje:** `fuentes_bronce`, `fecha_ingesta_utc` (de dónde y cuándo se obtuvo cada fila).

**Columnas de `tiendas_colima.csv`:** `id_origen`, `osm_type`, `osm_id` (identificadores en OpenStreetMap), `shop` (tipo: tienda de conveniencia, supermercado o general), `brand` (marca, si existe), `lat`, `lon`, `municipio`, y columnas de linaje (`archivo_origen`, `fecha_ingesta_utc`, `osm_base_timestamp`). `archivo_origen` es una ruta interna del repositorio, solo para trazabilidad.

- **Cobertura:** el INPC es **nacional** (no hay serie de Colima en la fuente consultada). El INPC de INEGI cubre desde enero de 1969; el INPC de Banxico y el tipo de cambio FIX solo desde enero de 2020, por lo que esas columnas no tienen valores antes de esa fecha. Las tiendas cubren los 10 municipios de Colima, con tiendas registradas en 9 de ellos (Ixtlahuacán tiene 0).
- **Datos faltantes:** existen y están marcados con las columnas de imputación y `tc_mes_parcial`; el número de nulos por columna está en `diccionario_datos.csv`.
- **Datos sensibles o personales:** no. Las tiendas son establecimientos; no se conserva el nombre del negocio, solo el tipo y la marca. No hay información de personas.
- **Registros en cuarentena:** en la última corrida, 0 de 2510 registros de series y 0 de 209 de tiendas fueron rechazados por la puerta de calidad.

## 3. Proceso de recolección

| Fuente                                   | Qué se obtuvo                                                                    | Cómo                                    |
| ---------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------- |
| INEGI (Banco de Información Económica) | INPC nacional (serie 910392)                                                      | API de Indicadores, con token            |
| Banxico (SIE)                            | Tipo de cambio FIX (SF43718) e INPC (SP1)                                         | API del SIE, con token                   |
| OpenStreetMap                            | Tiendas con `shop` = conveniencia, supermercado o general; límites municipales | API Overpass, una consulta por municipio |

- **Frecuencia:** el flujo de GitHub Actions se ejecuta cada lunes (14:00 UTC) y también a demanda. La extracción de tiendas de este paquete es del 24 de noviembre de 2026.
- **Condiciones de uso:** se revisó `robots.txt` y los términos de las fuentes; no se encontraron restricciones para este uso. Se evaluó el DENUE de INEGI como alternativa para las tiendas, pero se descartó porque su API no devolvió resultados.
- **Consentimiento:** no aplica; son datos públicos agregados o de establecimientos, no de personas.

## 4. Preprocesamiento, limpieza y etiquetado

1. **Bronce:** se guarda cada descarga tal cual llegó, con un manifiesto.
2. **Integración y conciliación** de las fuentes en una tabla mensual.
3. **Puerta de Calidad** (validaciones con Pandera): lo que no cumple va a cuarentena, no se borra, y queda registrado en una bitácora.
4. **Valores faltantes:** se imputan y se marca cada valor imputado.
5. **Atípicos y ruido:** se detectan y se marcan; los valores extremos se recortan en columnas separadas (`*_w`), sin eliminar los originales.
6. **Normalización:** escalados mínimo-máximo y z-score, con sus parámetros guardados.
7. **Discretización y jerarquías:** categorías de inflación, niveles de tipo de cambio, cuartiles y calendario.
8. **Plata y Oro geoespacial:** las tiendas se asignan a un municipio y se calculan conteos, densidad y porcentaje con marca.
9. **Linaje:** cada fila conserva su fuente (`fuentes_bronce`) y fecha de ingesta.

Los datos originales nunca se modifican: el procesamiento solo agrega columnas. Todo el código está en `src/` y se ejecuta con `python src/pipeline.py`.

## 5. Usos

**Recomendados:**

- Ver la evolución de la inflación y del tipo de cambio, y su estacionalidad.
- Explorar la distribución relativa de tiendas por municipio y la presencia de marcas.
- Enseñanza y prácticas de ingeniería de datos: calidad, linaje, preprocesamiento.
- Punto de partida para análisis exploratorios y modelos sencillos (las columnas ya vienen escaladas y marcadas).

**No recomendados:**

- **Como censo de comercios.** OpenStreetMap lo editan voluntarios y su cobertura es desigual entre municipios: más tiendas registradas no significa más comercio. Una marca (35.4 % de las tiendas la tienen) puede estar mejor mapeada que un negocio pequeño.
- **Para afirmar la inflación específica de Colima.** El INPC es nacional.
- **Para tomar decisiones sobre personas** o sobre negocios individuales: no es su propósito ni su precisión.
- **Para pronósticos o decisiones financieras** sin validación adicional.
- **Para navegación o logística de precisión:** las coordenadas son las de OpenStreetMap en la fecha de extracción y pueden estar desactualizadas.

**Sesgos y riesgos conocidos:** cobertura muy desigual de OpenStreetMap (Manzanillo concentra 93 de las 209 tiendas, Cuauhtémoc y Minatitlán tienen 1 cada una e Ixtlahuacán ninguna; eso refleja el mapeo, no el comercio real), el cambio de base del INPC a lo largo de 57 años y los meses parciales. Todos están señalados en columnas o en este documento.

## 6. Distribución

Se publica en el repositorio del proyecto, carpeta `dataset/`, bajo **ODbL 1.0** (porque incluye datos derivados de OpenStreetMap). Atribución obligatoria: © colaboradores de OpenStreetMap, INEGI, Banxico y el autor (texto completo en `dataset/LICENCIA.md`). No hay restricciones adicionales ni controles de exportación conocidos. Integridad verificable con `SHA256SUMS.txt`.

## 7. Mantenimiento

- **Responsable:** Kevin Gilberto Borjas Avalos (contacto arriba).
- **Actualización:** semanal y automática con GitHub Actions; el paquete de `dataset/` se regenera con `python src/publicar_dataset.py` después del pipeline.
- **Versiones:** cada entrega se marca con una etiqueta de Git (`e0`, `e1`, `e2`, `e3`).
- **Errores y correcciones:** se reportan por *issues* en el repositorio o por correo; no hay obligación de soporte posterior a la vigencia del curso.



## 8. Seguridad y privacidad (PII)

- **¿Contiene datos personales (PII)?** No. Las tres tablas publicadas contienen únicamente
  indicadores económicos agregados (`serie_mensual_oro.csv`), conteos por municipio
  (`tiendas_por_municipio.csv`) y puntos de comercios (`tiendas_colima.csv`).
- **Campos revisados:** `tiendas_colima.csv` incluye `osm_type`, `osm_id`, `shop`, `brand`,
  `lat`, `lon`, `municipio` y columnas de trazabilidad. No incluye nombre, teléfono,
  correo, operador ni ningún campo de contacto. `brand` es una marca comercial, no una persona.
- **Mecanismo aplicado:** exclusión por diseño. En la capa Plata solo se conservan las
  columnas necesarias para el análisis; los campos de contacto de OpenStreetMap
  no se extraen / se descartan antes de publicar.
- **Anonimización/enmascaramiento:** no fue necesario, porque no hay campos personales
  que enmascarar.
- **Riesgo residual:** las coordenadas (`lat`, `lon`) corresponden a comercios, pero un
  negocio pequeño podría coincidir con el domicilio de quien lo atiende. Estos datos ya son
- públicos en OpenStreetMap, y el dataset no agrega nombres ni datos de contacto que
  permitan identificar a una persona.
- **Entrevista de campo:** la entrevista al dueño de una tienda de abarrotes se usó solo
  como contexto cualitativo; ningún dato personal del entrevistado forma parte del dataset.
- **Secretos:** los tokens de INEGI y Banxico se guardan en GitHub Secrets y no aparecen
  en el repositorio.
- **Mecanismo aplicado:** exclusión por diseño. En las capas Plata y Oro solo se conservan
  las columnas listadas en `dataset/diccionario_datos.csv`; cualquier otra etiqueta de
  OpenStreetMap (incluidos campos de contacto como teléfono, correo u operador) no pasa a
  la capa publicada.
- **Mecanismo aplicado:** exclusión por diseño. En las capas Plata y Oro solo se conservan
  las columnas listadas en `dataset/diccionario_datos.csv`; cualquier otra etiqueta de
  OpenStreetMap (incluidos campos de contacto como teléfono, correo u operador) no pasa a
  la capa publicada.
- **Mecanismo aplicado:** exclusión por diseño. En las capas Plata y Oro solo se conservan
  las columnas listadas en `dataset/diccionario_datos.csv`; cualquier otra etiqueta de
  OpenStreetMap (incluidos campos de contacto como teléfono, correo u operador) no pasa a
  la capa publicada.


## 9. Limitaciones reales de las fuentes

| Fuente                                     | Límite de uso (rate limit)                                                                                                                                                                                                     | Cobertura histórica                                                                                                                 | Cumplimiento                                                                                |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------- |
| API de Indicadores INEGI (INPC, ID 910392) | Requiere token personal. Límite numérico de peticiones:  (no lo publica en la documentación consultada).                                                                                                                    | Serie nacional, no estatal: no se halló serie de Colima. Rango usado: [primer mes] a [último mes].                                 | Uso conforme a los Términos de Libre Uso del INEGI; se da crédito al INEGI como autor.    |
| API SIE de Banxico (FIX, INPC)             | Requiere token en cada consulta. La documentación oficial establece límites de consulta:  consultas por periodo,  series por consulta (confirmar en banxico.org.mx/SieAPIRest).                                             | FIX: solo días hábiles (por eso se agrega a nivel mensual). INPC Banxico:  observaciones, cobertura menor que la del INEGI.       | Token guardado en GitHub Secrets; se cita a Banxico como fuente.                            |
| OpenStreetMap vía Overpass                | Política de uso del servidor principal: menos de 10,000 consultas y 1 GB de descarga por día; para uso regular se recomienda dividir esos números entre 100. El pipeline hace  consulta(s) por corrida, una vez por semana. | Es una instantánea de la fecha de captura (`osm_base_timestamp`), sin historia. Cobertura voluntaria y desigual entre municipios. | `robots.txt` y términos revisados; atribución © OpenStreetMap contributors (ODbL 1.0). |

**Otras limitaciones**

- Los datos nacionales no representan específicamente a Colima; solo la capa de tiendas es local.
- Las columnas `*_imputado` indican valores completados; el análisis debe distinguirlos de los observados.
- La disponibilidad depende de APIs externas. Plan B: la capa Bronce conserva las últimas capturas y el pipeline puede reconstruir Plata y Oro sin volver a consultar.
