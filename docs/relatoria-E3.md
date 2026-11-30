
# Relatoría · E3

**Proyecto:** Trusted Data Lab · **Autor:** Kevin Gilberto Borjas Avalos · **Fecha:** 29 de noviembre de 2026

## Objetivo de la etapa

Optimizar el pipeline demostrando mejoras medibles (tiempo, memoria y errores) y publicar el dataset curado con su datasheet y una licencia abierta.

## Qué se hizo

1. **Línea base.** Construí `src/benchmark.py`, que ejecuta el pipeline varias veces y mide tiempo, memoria pico y errores. Resultado inicial: 25.55 s, 210 MB y 0 errores (mediana de 3 corridas).
2. **Diagnóstico.** Con `cProfile` vi que `pipeline.py` lanzaba cada etapa como un proceso Python aparte, y que las etapas más ligeras tardaban 1.4-1.5 s casi solo por arrancar Python e importar pandas.
3. **Optimización.** Implementé dos alternativas: ejecutar las etapas en un solo proceso (`enproceso`) y correr en paralelo las ramas independientes (`paralelo`). Medí ambas contra la línea base.
4. **Reducción de errores.** Encontré un fallo silencioso: el pipeline solo comprobaba que las salidas existieran. Agregué la verificación de que se regeneren en cada corrida y la probé omitiendo una etapa a propósito.
5. **Publicación.** Armé el paquete `dataset/` (datos, diccionario, metadatos, sumas SHA-256 y licencia) y escribí el datasheet.

## Decisiones

- **Modo por defecto: `enproceso`.** Redujo el tiempo de 25.55 s a 8.21 s (−68 %) con solo 9 % más de memoria.
- **Modo `paralelo` descartado.** Mejoró 22 %, pero subió la memoria 38 % porque dos procesos reimportan las librerías a la vez. Mantuve el código por si sirve en otro equipo.
- **Licencia ODbL 1.0 para todo el paquete.** Las tiendas derivan de OpenStreetMap, cuya licencia obliga a compartir igual; una sola licencia simplifica la publicación.
- **Verificar equivalencia.** Antes de aceptar cada optimización comparé los hashes de los archivos de salida: sin diferencias.

## Problemas y cómo se resolvieron

- Al instalar `psutil` pegué varios comandos juntos y la instalación se canceló. Lo resolví ejecutando el comando solo y esperando a que terminara.
- VS Code mostraba una advertencia de Pylance sobre `psutil`; era solo falta de ayudas de tipos, no un error del código, y la silencié con un comentario.
- Mi primera prueba de fallo (omitir `reducir.py`) no detectó nada, así que la repetí con otra etapa cuyas salidas son exclusivas (`plata_osm.py`), y ahí sí falló como debía.
- La serie empieza en 1969, lo que hacía que la gráfica de inflación quedara dominada por los años 80; lo documenté en el datasheet.

## Aprendizajes

- Medir antes de optimizar cambió mi hipótesis: pensé que el cuello de botella era la red o pandas, y era el arranque repetido de procesos.
- Una mejora de tiempo puede costar memoria; por eso se reportan ambas y se justifica la decisión.
- "Sin errores" no es lo mismo que "confiable": el pipeline podía fallar sin avisar, y eso se arregló con una verificación pequeña.

## Pendientes y limitaciones

- Las mediciones son de un solo equipo y 3 corridas por versión.
- El INPC sigue siendo nacional; la serie de Colima no estaba disponible.
- La cobertura de tiendas depende de OpenStreetMap y es desigual entre municipios (el datasheet lo documenta).
