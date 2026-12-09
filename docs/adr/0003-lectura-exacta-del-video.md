# 0003. Leer el vídeo con ffmpeg en una rejilla de tiempos fija

- Estado: Aceptada
- Fecha: 2026-12-09

## Contexto

El escaneo, el anclaje de cámara y las acciones se calculaban con OpenCV saltando con `CAP_PROP_POS_FRAMES` y fechando cada fotograma como `índice / fps`. En H.264 esa búsqueda no es exacta: en el partido de prueba los tiempos del escaneo iban +0,35 s por delante del vídeo en la primera mitad y −1,9 s en la segunda (tras reanudar el escaneo). Las cajas de acción se cruzaban con personas de otro instante, así que acciones e identidades se asignaban mal, y los saltos del reproductor no coincidían con los datos.

## Decisión

Todo el motor lee el vídeo con `engine/video_io.py`: ffmpeg con `-ss` antes de `-i` (búsqueda exacta) y el filtro `fps`, y cada fotograma se fecha en una rejilla fija `k / fps` con `k` entero. El escaneo usa 15 fps y el anclaje 5 fps, así que sus instantes coinciden exactamente; reanudar un trabajo continúa en la misma rejilla.

## Alternativas consideradas

- Leer `CAP_PROP_POS_MSEC` después de cada lectura con OpenCV: depende del backend y, tras una búsqueda inexacta, también se desvía.
- Corregir a posteriori los desfases medidos: es un parche que oculta el problema y falla en cuanto cambia el vídeo.
- Leer de forma secuencial desde el principio sin buscar: exacto, pero obliga a decodificar los tiempos muertos y no permite reanudar.

## Consecuencias

Los tiempos de `scan.jsonl`, `regs.jsonl` y `match.json` son tiempos reales del vídeo, los mismos que usa el reproductor. Añadir un paso nuevo que lea el vídeo significa usar `video_io`; abrir el vídeo con `cv2.VideoCapture` no se acepta en revisión.

## Corrección posterior (2026-12-09)

El filtro `fps` de ffmpeg, con su redondeo por defecto (`near`), se queda con el último fotograma de origen que cae en cada tic de salida: a 15 fps sobre un vídeo de 60 fps devolvía siempre el fotograma siguiente al de la rejilla (1/60 s tarde). `video_io.frames` usa ahora `fps=<n>:round=up`, que entrega exactamente el fotograma `k / fps`. `tests/test_video_io.py` lo comprueba con un vídeo sintético que lleva el número de fotograma en el brillo. Los escaneos hechos antes de esta corrección van 17 ms tarde, un error despreciable frente a la duración de una acción.
