# Motor de análisis

Objetivo: analizar un vídeo completo con la GPU y reglas deterministas, y dejar a la IA solo la revisión de hojas de imágenes pequeñas (una por set para el marcador y, si hace falta, una por punto dudoso). Cada partido vive en su carpeta (`projects/<partido>/` o `work/`, fuera de git) y todos los pasos se ejecutan desde ella.

Todos los pasos leen el vídeo con `engine/video_io.py` ([ADR 0003](adr/0003-lectura-exacta-del-video.md)): ffmpeg con búsqueda exacta y tiempos en una rejilla fija `k / fps`. Ningún script abre el vídeo con OpenCV.

## Pasos

| Paso | Script | Entrada → salida | Coste (vídeo de 25 min, RTX 4050) |
|---|---|---|---|
| 1. Escaneo | `scan.py vídeo t0 t1 scan.jsonl [fps=15]` | vídeo → por fotograma: balones (YOLO11m, COCO) y personas con pose (YOLO11m-pose) y fracciones de color de torso y pantalón | ~35 min GPU; reanudable |
| 2. Anclaje de cámara | `register_scan.py vídeo scan.jsonl ref.png regs.jsonl [fps=5]` | homografía de cada fotograma al de referencia (ORB + RANSAC con las personas enmascaradas) | ~8 min CPU; reanudable |
| 3. Calibración | `calibrate.py` | fotograma de referencia + semillas de líneas → `cam_ref*.json` | segundos; ver [configuración asistida](06-configuracion-asistida.md) |
| 4. Marcador | `scoreboard2.py` | vídeo + cajas de los dígitos por set → `score2.json` | ~1 min CPU |
| 5. Revisión del marcador | `score_sheet.py` | hoja con el marcador tras cada cambio → correcciones en `score_fix.json` (duplicados y puntos perdidos) | 1 imagen por set |
| 6. Puntos | `build_points.py` | marcador corregido → `points.json` (ventana de 16 s antes del cambio de marcador, ganador, tanteo) | instantáneo |
| 7. Balón propio (opcional) | `ball_pass.py vídeo points.json models/ball_auto_yolo11s.pt balls.jsonl` | detecciones de balón con el detector propio en cada punto (ver abajo) | ~5 min GPU; reanudable |
| 8. Partido | `build_match.py points scan regs cam players meta salida [balls.jsonl] [spike_balls.jsonl]` | todo lo anterior → `match.json` (ver abajo) | ~20 s CPU |
| 9. Balón tras el remate (opcional) | `spike_pass.py vídeo match.json models/ball_auto_yolo11s.pt spike_balls.jsonl` | detector propio a 60 fps de −0,1 a +0,8 s de cada contacto de remate de `match.json`; después se repite el paso 8 con este archivo para medir la velocidad | ~40 s GPU |
| 10. App | `server.py carpeta [puerto]` | `match.json` + vídeo → `http://127.0.0.1:8770`; ver [04-app.md](04-app.md) | — |

Antes del paso 8, los jugadores seguidos se eligen en la app (vista *Jugadores*, [04-app.md](04-app.md)): `setup_frames.py carpeta vídeo` saca 12 fotogramas con las personas y su firma de color, y la app escribe `players.json`.

`whistles.py` (silbatos por el tono de 2,5–4,8 kHz) queda como herramienta: los silbatos existen pero no siempre se detectan los dos (saque y final), así que no delimitan los puntos.

Análisis fino de un punto concreto, hecho a mano para la primera prueba (trayectoria 3D del balón, colocación, velocidad del remate, vídeo con los datos incrustados): `ballscan.py` (balón a 60 fps en la ventana) → `rallies.py` → `fit3d.py`, `hand_net.py`, `spike.py`, `render_overlay.py`. Ver [07-estado.md](07-estado.md). Lo que se usa en todo el partido (rastro, altura de contacto y velocidad del remate) lo hace `build_match.py` con `ball_flight.py` (punto 9 de abajo).

## Qué hace `build_match.py`

1. **Lado de cada equipo por set**: dónde están los jugadores seguidos según su firma inicial. Un set sin jugadores reconocidos toma el lado contrario al del set anterior (los equipos cambian de campo en cada set); sin ningún jugador seguido, vuestro equipo empieza en el campo cercano del set 1 y lo indica `our_side`.
2. **Seguimiento**: en cada punto, las personas se enlazan entre fotogramas por solapamiento de cajas (`identity.tracks`).
3. **Identidad** ([ADR 0004](adr/0004-identidad-por-seguimiento.md)): con el color medio de cada pista de nuestro lado se aprenden 8 grupos de color (k-medias sembrado con las firmas de `players.json`); los grupos a menos de 0,33 se funden, porque una misma persona se reparte entre dos grupos según la postura. Cada jugador se queda con el grupo de su firma; una pista es suya si su grupo más cercano es el suyo, y si dos pistas simultáneas compiten, gana la más cercana. En el instante de cada acción se comprueba el color de ±4 fotogramas de esa pista, para no heredar una identidad tras un cruce de jugadores.
4. **Acciones por pose** (`pose_actions.py`), sostenidas al menos 2 fotogramas a 15 fps y solo con el torso erguido:

   | Acción | Regla |
   |---|---|
   | Saque | un brazo arriba y extendido, en el fondo de la pista (`|Y| > 7,3 m`), **con el balón encima del sacador** (en al menos 2 fotogramas de ±0,8 s, por encima de su cadera y no más allá de media caja a los lados) |
   | Bloqueo | los dos brazos arriba y extendidos, en el aire, a menos de 1,5 m de la red |
   | Colocación | las dos manos altas y juntas, codos abiertos, a menos de 6 m de la red |
   | Remate | un brazo arriba y extendido, en el aire, a menos de 4,5 m de la red |

   «Arriba» es muñeca por encima de la cabeza y codo por encima del hombro; «en el aire», los tobillos subidos al menos 0,3 veces el torso respecto a la mediana de ±1 s, medidos en la imagen de referencia para no confundir un movimiento de cámara con un salto. La posición en el campo es la mediana de los pies de ±8 fotogramas **en los que la persona está en el suelo** (tobillos a menos de 0,15 torsos de esa mediana): con los pies en el aire, la proyección al suelo cae más lejos de la cámara, y un bloqueador pegado a la red salía 1–2 m dentro del campo contrario, fuera del límite de 1,5 m del bloqueo. El equipo es el lado de la red donde pasa la mayor parte de la pista.

   **Doble bloqueo**: un remate a menos de 1,5 m de la red a la vez (±0,5 s) que un bloqueo del mismo equipo es otro bloqueador; un equipo no remata y bloquea en el mismo instante. En la hoja de revisión, 9 de 10 de esos «remates» eran bloqueos y el que no, un remate a 3,5 m, que se queda. El balón en el saque es necesario porque levantar un brazo para pedir el balón o hacer una señal en el fondo de la pista tiene la misma pose: en una hoja de los 13 saques detectados, los 2 falsos (un jugador de pie haciendo un gesto) no tenían ningún balón cerca y los 11 buenos tenían entre 4 y 19 fotogramas con él. Precisión medida en una hoja de revisión de 12 acciones de los jugadores seguidos: 12 de 12 correctas en tipo y en jugador. El recall es bajo a propósito (unas 6–7 acciones por jugador en ~30 puntos): se prefiere no inventar.

    **Bloqueo frente al remate**: un remate a menos de 1,5 m de la red que llega entre 0 y 0,35 s después de un remate del otro equipo es el bloqueo a ese remate; el bloqueador salta un instante después del rematador y con los dos brazos arriba se confunde con él. En la hoja de revisión, 8–9 de 9 de esos cambios eran bloqueos. Con una ventana de 0,5 s, un remate encadenado del rival pasaba a bloqueo.
5. **Inicio del punto por el saque**: se analizan hasta 30 s antes del cambio de marcador (sin pisar el punto anterior) y el punto empieza 1 s antes del **último** saque detectado que deje al menos 3 s de jugada (`start: "saque"`). Es el último y no el primero porque antes del saque bueno el sacador recoge el balón o lo bota con el brazo arriba; lo detectado antes del saque (gente con las manos en la cabeza junto a la red, pases entre puntos) se descarta, y un punto tiene como mucho un saque. Nunca empieza antes de que acabe el anterior (1 s después de su cambio de marcador), para que el montaje «Sin vacíos» no repita segundos. Si no se ve ningún saque, el inicio sale de la **quietud antes del saque** (`stillness.py`): mientras esperan el saque, los jugadores grandes en imagen casi no se mueven (mediana del desplazamiento de sus pies entre fotogramas, suavizada ±0,5 s, por debajo del 1,2 % de su altura durante al menos 2,5 s; si no hay ningún tramo así, con el 1,5 %); cuando la quietud se rompe, el saque acaba de salir. El punto empieza 2 s antes de ese momento (`start: "quietud"`). En los 11 puntos con saque visto, la quietud se rompe entre 0 y 1,1 s después del saque. Si tampoco hay quietud, se queda la ventana fija de 16 s (`start: "fijo"`). El umbral del saque es 7,3 m y no la línea de fondo (9 m) porque en el campo cercano el sacador queda con los pies fuera del encuadre y su posición se estima en el borde inferior de la imagen (~7,8 m).
6. **Toques por el balón** (`touches.py`): con las detecciones de balón (las de `balls.jsonl` si se pasan, si no las del escaneo), sin zapatillas ni objetos estáticos, se buscan los tramos de vuelo y los puntos donde el balón deja de bajar y vuelve a subir. En ese instante, y solo si el balón se aleja de allí al menos un torso en los 10 fotogramas siguientes (si no, es alguien que recoge el balón con las manos):
    - alguien con los antebrazos juntos y el balón a menos de 0,8 torsos de sus manos, por debajo de los hombros, da un toque de antebrazos: **recepción** si es el primer toque del punto tras el saque (y no del equipo que sacó) y si no, **defensa**;
    - alguien con las dos manos juntas por encima de los hombros (al menos 0,3 torsos) y el balón también por encima da un toque de dedos: **colocación**, o **recepción** si es el primer toque tras el saque.

    Todos llevan `"by": "balón"` y no se añaden si la pose ya dio un remate o bloqueo de esa persona en ±0,7 s. Una primera versión de la colocación por el balón, sin exigir las manos juntas, confundía bloqueos junto a la red con colocaciones; con las manos juntas, de 7 toques de dedos revisados en hoja, 6 eran claros. Con el balón en vuelo en ~1 de cada 3 fotogramas de juego salen pocos (en el partido de prueba, 4 colocaciones y 3 recepciones más), pero los revisados son reales.
7. **Salto y alcance** de los remates y bloqueos de los jugadores seguidos: yemas contra el plano del jugador, menos su alcance de pie.
8. **Punto**: ganado o no, jugadores seguidos que tocan (`players`), jugadores vistos en pista (`seen`), quién cierra el punto (`closer`: el autor del último remate o bloqueo de un punto ganado; el saque no cuenta, porque que no se detecte nada después no demuestra que fuera un ace) y nivel de highlight (3 cierra un jugador seguido, 2 remata o bloquea, 1 toca).

    **Quién saca** (`serving`): el equipo que ganó el punto anterior del mismo set, si el tanteo es consecutivo; en el primer punto de cada set, el del saque detectado si lo hay. En los 11 puntos con saque visto coincide siempre con el equipo del sacador. También decide qué equipo recibe cuando no se ha visto el saque.

9. **Rastro del balón y remates** (`ball_flight.py`):
    - **Tramos de vuelo**: con las mismas detecciones del punto 6 (sin zapatillas ni objetos estáticos, enlazadas y solo los trozos que encajan en una parábola), cada tramo seguido se parte donde deja de ser una parábola en la imagen (error medio de más de 2,5 px en x o en y): ahí hubo un toque. Solo se guardan los tramos de al menos 6 detecciones seguidas (0,4 s). Cada tramo va a `ball` del punto como la parábola ajustada en píxeles del fotograma, muestreada a 30 Hz: es lo que dibuja la capa de la app. En el partido de prueba salen 361 tramos y cubren unos 190 s de los 740 s de juego.
    - **Contacto del remate**: para cada remate detectado por la pose, se busca el principio o el final de un tramo de vuelo a menos de 0,6 s de la acción y a menos de 1,2 torsos de la mano más alta del rematador (seguido por solapamiento de cajas de −0,8 a +0,8 s). Si sale de allí un tramo se prefiere a uno que llega. La **altura de contacto** es el rayo de la cámara por ese píxel cortado con el plano del rematador (la `Y` de la acción), como en el alcance: a esa distancia, un error de 1 m en la profundidad cambia la altura unos 7 cm. Se descarta fuera de 2,2–4,0 m: un remate se golpea por encima de la red, y por debajo de 2,2 m era una colocación o un balón que pasaba junto a la red. Sale en 29 de los 67 remates (`hit`: instante, píxel y altura); en una hoja de 12 contactos, en casi todos el aro cae sobre el balón junto a la mano del rematador.
    - **Velocidad del remate** (necesita `spike_balls.jsonl`, paso 9 de la tabla): a 15 fps el balón rematado casi nunca se detecta (sale movido y cruza el campo en 3–6 fotogramas), así que `spike_pass.py` vuelve a pasar el detector propio a 60 fps solo en el segundo siguiente a cada contacto. Desde el píxel del contacto se persigue el balón fotograma a fotograma (predicción con la velocidad aparente, sin saltos de más de 0,15 s) y se ajusta una parábola 3D que **sale del punto de contacto** (posición fija; solo se buscan los 3 componentes de la velocidad, lo que sí está determinado con una cámara). La velocidad es la distancia recorrida en 3D entre el tiempo, sobre lo que se ve del balón (hasta 0,4 s). Solo se da si el ajuste es bueno (≤ 3 px), el balón va **hacia el otro campo y bajando**, y queda entre 30 y 140 km/h. Sale en 4 de los 29 contactos (36–110 km/h); el resto eran toques suaves, colocaciones junto a la red o balones que no se ven salir. Pedir la defensa del rival (como en la prueba de un punto) no sirve en el partido completo: casi nunca se ve el balón llegar a ella.

## Formato de `match.json`

```json
{
  "meta": {"home": "…", "away": "…", "us": "home", "video": "partido.mp4", "sets": [{"n": 1, "home": 25, "away": 23}]},
  "players": {"ana": {"nombre": "Ana", "rol": "receptora", "estatura_m": 1.74, "alcance_parado_m": 2.25, "color": "#5b9bff"}},
  "our_side": {"1": 1, "2": -1},
  "points": [{
    "id": 1, "set": 1, "t_score": 846.5, "t0": 830.5, "t1": 847.5, "winner": "away", "home": 0, "away": 1, "inferred": false,
    "start": "saque", "serving": "them", "won": false, "players": ["ana"], "seen": ["ana"], "closer": null, "highlight": {"level": 2},
    "events": [{"t": 837.8, "type": "spike", "frames": 4, "by": "pose", "player": "ana", "team": "us", "box": [1120, 337, 1228, 540], "X": 1.2, "Y": 3.6, "reach": 2.95, "jump": 0.7,
                "hit": {"t": 837.93, "x": 1180, "y": 322, "h": 2.87, "kmh": 49, "out": [[837.95, 1171, 330], [837.967, 1160, 339]]}}],
    "ball": [[835.2, [612, 488, 619, 470, 626, 455]]]
  }]
}
```

Los tiempos son segundos del vídeo; `X` (a lo largo de la red) e `Y` (hacia el fondo, positivo en el campo de la cámara) son metros sobre el campo con origen en el centro de la red; `box` son píxeles del fotograma en ese instante. `ball` es la lista de tramos de vuelo del punto: instante inicial y píxeles `x, y` seguidos a 30 Hz. `hit` (solo en remates con contacto visto) da el instante y el píxel del contacto, la altura del balón `h` en metros y, si se midió, `kmh` y la salida del balón `out` (instante y píxel a 60 fps). Los dos campos son opcionales: un partido sin ellos se ve igual, sin capa.

## Detector de balón propio (experimental)

`ball_autolabel.py vídeo scan.jsonl match.json carpeta [primer-punto-de-validación] [paso]` crea un dataset YOLO a partir del propio partido, sin etiquetar a mano:

1. Las detecciones de balón del escaneo (YOLO COCO) se enlazan en tramos dentro de cada punto; las que no se mueven (cesto de balones, logotipo del poste) se descartan y su zona se difumina en la imagen, para no enseñar al modelo que un balón quieto es fondo.
2. Los huecos de hasta 3 fotogramas de cada tramo se rellenan con la trayectoria.
3. Se guardan solo los fotogramas con algún balón etiquetado (los puntos a partir del 40 quedan para validar).

Las zapatillas de colores vivos que se mueven entran como «balón» en el dataset y el modelo también las aprende: se quitan después, al usar sus detecciones (`ball_autolabel.not_shoes`: lo que cae en los tobillos de alguien), igual que los objetos estáticos, que se miden en coordenadas de la imagen de referencia para que un movimiento de cámara no los haga parecer en movimiento.

Con ese dataset se ajustó YOLO11s a 1280 px (25 épocas, ~50 min en una RTX 4050; pesos en `models/ball_auto_yolo11s.pt`, fuera de git). Medido en 22 puntos que no se usaron para entrenar, contando solo tramos de vuelo (5 detecciones seguidas que encajan en una parábola con la gravedad hacia abajo): el balón en vuelo se sigue en el **23,1 %** de los fotogramas de juego frente al **16,6 %** del detector COCO (31,4 % frente a 22,3 % desde que los puntos empiezan en el saque o en la quietud previa, con menos tiempo muerto en la ventana), y en una hoja de 18 detecciones que el COCO no tenía, 16 eran el balón.

Lecciones del experimento:

- Quitar ya al etiquetar las zapatillas y los objetos estáticos medidos en la imagen de referencia dio un modelo mucho peor (1–7 % de fotogramas con el balón en vuelo frente al 23 %). No está claro por qué; la receta buena es la de arriba.
- Etiquetar solo los tramos de vuelo perfectos deja tan pocos positivos (y tantos balones sin etiquetar) que el modelo aprende a no detectar casi nada.
- **Segundo ciclo de autoetiquetado** (las detecciones del propio modelo como maestro en lugar de las del COCO, misma receta y 25 épocas, ~100 min): 26,2 % de fotogramas con el balón en vuelo frente al 23,1 % del primero en los mismos puntos de validación. En la práctica apenas cambia los toques detectados (uno real nuevo, uno real perdido y uno dudoso), así que el motor sigue usando el primero; los pesos quedan en `models/ball_auto2_yolo11s.pt` (fuera de git) para cuando el detector de toques aproveche mejor el balón.
- **Inferencia a 1920 px** (`ball_eval.py … conf imgsz`) con el modelo entrenado a 1280: 32,2 % frente a 31,4 % en los puntos 40–61 con los inicios de punto actuales (el COCO, 22,3 %). No compensa el coste.
- La medida que sirve es `ball_eval.py`: fracción de fotogramas de juego con el balón en un tramo de vuelo (5 detecciones seguidas que encajan en una parábola con la gravedad hacia abajo), sin zapatillas ni objetos estáticos, comparada con el detector COCO en puntos que no se usaron para entrenar. El mAP contra las propias etiquetas no dice nada, porque las etiquetas están incompletas.

## Revisión barata con imágenes

`review_sheet.py vídeo items.json hoja.jpg [columnas]` monta una hoja de recortes (cada item: `t`, `x`, `y`, `label` y, opcional, `box`, que encuadra a la persona). Es la forma de comprobar identidad y acciones mirando 15–20 recortes, nunca el vídeo entero.

## Lecciones (no repetir)

- **Nunca leer el vídeo saltando con OpenCV** (`CAP_PROP_POS_FRAMES` / `POS_MSEC`): los tiempos se desfasaban del vídeo real (+0,35 s en la primera mitad del partido de prueba y −1,9 s en la segunda, tras reanudar el escaneo), las cajas de acción caían sobre otra persona y la identidad parecía fallar. Ver [ADR 0003](adr/0003-lectura-exacta-del-video.md).
- **El modelo de acciones de VolleyVision no sirve en este tipo de vídeo** (cámara lateral alta, pista cubierta amateur): en una hoja de revisión, 1 de cada 10 «remates» lo era; marcaba gente de pie. Se retiró del motor (ahorra ~10 min de GPU por partido). Las reglas de pose aciertan mucho más en remate, bloqueo y colocación.
- **Recepción y defensa no se detectan por pose**: los antebrazos juntos con codos rectos también aparecen en la posición de espera, con las manos en las rodillas o al recoger el balón (1 de cada 7 acertaba). Hace falta el balón: detector propio entrenado con los tramos balísticos buenos o con el dataset de VolleyVision.
- **La cercanía de una detección de balón a las manos no confirma un toque**: hay balones parados en el suelo junto a los jugadores.
- **El balón con YOLO COCO no basta para el partido entero.** A 15 fps lo ve en vuelo en ~13 % de los fotogramas de algunos rallies; TrackNetV3 ajustado a vóley playa lo ve en el 15 % en pista cubierta. Las zapatillas de colores vivos y los balones de reserva dan falsos positivos.
- **Los límites del rally no salen de la actividad del balón** (entre puntos el balón se pasa y bota). Salen del marcador (fiable) y, de forma aproximada, de una ventana fija antes del cambio.
- **El contacto se asigna al jugador del lado de la red que diga la trayectoria**, nunca forzando el ajuste hacia el jugador que esperamos.
- **Alcances hasta las yemas, contra el plano del jugador**: con la cámara a ~3,1 m, las alturas de 2,5–3 m apenas dependen de la profundidad.
- **La calibración usa X de 0 a 9 m** (de un poste al otro), no centrada: `build_match.ground_of` la centra restando 4,5 m. Un límite `|X| < 6` sobre la X sin centrar descartaba un tercio de la pista, justo la zona del opuesto, y dejaba sin acciones a ese jugador.
- **La recepción no sale de la pose sola**: con el momento del saque estimado y el equipo que recibe (el que perdió el punto anterior), buscar en los 0,6–3 s siguientes a alguien de ese campo con las muñecas juntas y los codos estirados dio 1–2 recepciones de verdad en una hoja de 18: en una imagen 2D, los brazos colgando o las manos juntas en la cadera tienen la misma forma que un antebrazo de recepción. Hace falta el balón.
- **El balón no separa al rematador de los amagos**: cuando dos o tres jugadores del mismo equipo saltan a rematar en menos de 0,8 s (6 casos en el partido), contar detecciones de balón sobre cada uno (±0,4 s) da valores parecidos para todos; la zona alrededor de la red casi siempre tiene balón cerca. Siguen saliendo como remates separados.
- **Remate o bloqueo por mayoría de fotogramas no funciona**: elegir «bloqueo» cuando en el salto hay más fotogramas con los dos brazos arriba que con uno acertó en unos 11 de 19 cambios revisados, pero convirtió en bloqueos remates claros (el rematador también sube los dos brazos al despegar). Se queda la regla de la tabla y el doble bloqueo.
- **La identidad por fotograma suelto con una firma fija no funciona**: ver [ADR 0004](adr/0004-identidad-por-seguimiento.md).
