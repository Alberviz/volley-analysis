# Estado (2026-12-09)

Probado de punta a punta sobre un partido real de pista cubierta (25 min, una cámara móvil, 61 puntos en el marcador).

## Qué es fiable y qué no

| Pieza | Estado | Cómo se ha comprobado |
|---|---|---|
| Puntos, ganador y tanteo | **Fiable** | Marcador leído con plantillas y revisado en una hoja por set (`score_fix.json` corrige duplicados y huecos) |
| Inicio y fin de cada punto | **Aproximado** | El fin es el cambio de marcador. El inicio sale del saque cuando se ve (11 de 61 puntos, casi todos saques desde el campo cercano a la cámara: el sacador del campo lejano queda fuera del encuadre); si no, del momento en que los jugadores dejan de estar quietos esperando el saque (44 puntos; en hojas de 18 inicios, todos muestran a los jugadores preparados antes del saque o al sacador lanzando el balón); y en los 6 restantes, de una ventana fija de 16 s. El montaje «Sin vacíos» pasa de 16 a 12 minutos sin perder ninguna acción detectada. Los silbatos no sirven de inicio: hay silbatos falsos en mitad de las jugadas |
| Quién saca, puntos ganados recibiendo y sacando | **Fiable** | Sale del marcador (saca quien ganó el punto anterior). En los 11 saques vistos coincide siempre. Solo falta en el primer punto de cada set |
| Lectura del vídeo | **Exacta** | ffmpeg con rejilla fija ([ADR 0003](adr/0003-lectura-exacta-del-video.md)) |
| Identidad de los jugadores seguidos | **Fiable cuando asigna** | Hojas de revisión: todas las acciones asignadas eran del jugador correcto; se queda sin asignar cuando duda |
| Remate y bloqueo | **Bloqueo fiable; remate bueno, a veces confundido con bloqueo** | Hoja de 20 acciones al azar del partido (09:40 del 2026-12-09): 9–10 de 10 bloqueos correctos; de 10 remates, 7 claros y 3 que podrían ser bloqueos (salto junto a la red con los dos brazos arriba). Con la posición tomada solo con los pies en el suelo, el doble bloqueo y el bloqueo frente al remate rival salen 98 bloqueos y 67 remates (antes, 53 bloqueos). Se escapan los que no se ven bien (de espaldas, tapados, sin tobillos visibles) |
| Colocación | **Buena** | 29 en el partido (25 por la pose, 4 por el balón). En una hoja de las 25 por la pose, unas 20 eran colocaciones; las falsas, alguien con las manos en la cabeza o agachado. Los dos jugadores seguidos casi no colocan |
| Saque | **Solo el del campo cercano** | 11 en el partido, todos revisados (el balón tiene que estar sobre el sacador). El sacador del campo lejano queda fuera del encuadre o demasiado pequeño |
| Recepción y defensa | **Muy pocas, fiables** | Por el balón: donde deja de bajar y vuelve a subir junto a unos antebrazos juntos (o unas manos juntas por encima de la cabeza, si es el primer toque tras el saque). Salen 4 recepciones y 2 defensas en el partido porque el balón solo se ve en vuelo en ~1 de cada 3 fotogramas |
| Salto y alcance | **Estimado** | ±5 cm en la prueba detallada de abajo; en el partido completo, contra el alcance de pie configurado |
| Rastro del balón | **Fiable donde se dibuja** | 361 tramos de vuelo en 60 de los 61 puntos, ~190 s de 740 s de juego. En hojas de fotogramas con el rastro encima, el rastro acaba sobre el balón. Donde no se sigue el balón no se dibuja nada |
| Altura de contacto del remate | **Estimado** | 29 de 67 remates (2,2–3,1 m). Rayo de la cámara cortado con el plano del rematador; en una hoja de 12 contactos, en casi todos el aro cae sobre el balón junto a la mano. Es la altura del centro del balón |
| Velocidad del remate | **Pocas medidas, estrictas** | 4 de 29 contactos (36, 47, 49 y 110 km/h) con el detector propio a 60 fps tras el contacto. El balón rematado casi nunca se ve salir; solo se da con el balón yendo hacia el otro campo y bajando |
| Balón en todo el partido | **Insuficiente, mejorando** | Fotogramas de juego con el balón en un tramo de vuelo, en los puntos 40–61: 22,3 % con YOLO COCO y 31,4 % con el detector propio autoetiquetado (`balls.jsonl`), que es el que usa el motor para recepciones y defensas. Inferir a 1920 px no mejora (32,2 %) |

## Pendiente

- Detector de balón propio (autoetiquetado con los tramos balísticos buenos o dataset de VolleyVision) para detectar toques, recepciones y defensas.
- Ver los saques del campo lejano (personas pequeñas, registro menos preciso); hoy su inicio se estima por la quietud previa al saque.
- Recalibración automática cuando el ancla ORB pierde la referencia (cambios grandes de encuadre).
- Configuración asistida en la app: elegir jugadores ya está (vista *Jugadores*); recalcular el partido con los jugadores elegidos, también; faltan calibración, marcador y lanzar el escaneo completo desde la app ([06-configuracion-asistida.md](06-configuracion-asistida.md)).

## Análisis fino de un punto: un bloqueo

Pipeline ejecutado sobre 1394,8–1397,6 s del vídeo:

1. `detect_window.py`: YOLO11m (personas y balón) + YOLO11m-pose a 60 fps en GPU. El jugador seguido se identifica por el color dominante de su camiseta.
2. `ball_track.py`: descarta balones parados (celdas con detecciones persistentes) y enlaza el balón en movimiento en tramos.
3. `register.py`: la cámara se mueve y hace zoom; cada fotograma se ancla al de referencia (1318 s) con ORB + RANSAC sobre el fondo (personas enmascaradas). Mínimo 825 puntos de anclaje por fotograma.
4. `calibrate.py`: calibración del fotograma de referencia con las líneas amarillas (bandas, central, ataque) y la cinta de la red a 2,43 m. Error 1,6 px.
5. `fit3d.py`: parábola 3D con gravedad conocida ajustada a las detecciones (error 2,7 px), anclando el contacto al plano del jugador.
6. `hand_net.py`: altura de las yemas (muñeca + 10,8 % de la estatura en la dirección del antebrazo) cortando el rayo de la cámara con el plano de la red. La cámara está a ~3,1 m de altura, así que a alturas de 2,5–3 m un error de ±1 m en la profundidad cambia la altura menos de 3 cm: la medida es robusta. Salto = alcance en el bloqueo − alcance parado (`players.json` de la carpeta del partido). `jump.py` (escala del torso, tobillos) queda como comprobación: da 64–74 cm.

Medir hasta la muñeca y no hasta las yemas daba ~20 cm de menos. La altura del remate es la del centro del balón; la mano que lo golpea está ~10 cm (un radio) por encima.
7. `spike.py`: velocidad del remate = distancia en 3D del punto de contacto al punto donde defendemos ÷ tiempo entre ambos. El instante de contacto sale del cruce del tramo de la colocación con el del remate (≈1396,65 s, coincide con el ajuste); la defensa es el fotograma en que el balón cambia de sentido, y su posición la de los pies del defensor (0,3 m por delante, a 0,4 m de altura). Ajustar una parábola solo al tramo del remate no funciona con una cámara: con 7 puntos y el balón casi en línea con la cámara, la profundidad queda indeterminada y la defensa salía bajo el suelo. Resultado: 8,1 m en 0,35 s ≈ 85 km/h (horquilla 74–97 km/h; la incertidumbre principal es el instante exacto, ±1 fotograma = ±4 km/h).
8. `reproject.py` y `render_overlay.py`: trayectoria en cada fotograma y clip con los datos incrustados.

Resultado: colocación alta del rival (6,3 m/s a 62°, ápice 4,46 m, 1,16 s de vuelo) a su zona 2; remate rival a 2,73 m, a 1,3 m de la red; el jugador seguido bloquea con las yemas a 2,92 m, unos 70 cm por encima de su alcance de pie.

Lección: la primera versión asignó el contacto al jugador seguido forzando el ajuste hacia nuestro campo. El ajuste 3D sin anclar ya situaba el contacto en campo rival. Regla del motor: el contacto se asigna al jugador del lado de la red que indique la trayectoria, nunca se ancla a un jugador sin comprobar el lado.

