# Proyectos open source que usamos o evaluamos

Regla del proyecto: si algo ya está hecho en open source y funciona, se usa en lugar de reescribirlo.

| Proyecto | Licencia | Qué aporta | Decisión |
|---|---|---|---|
| [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics) | AGPL-3.0 | Detección de personas, pose (cuerpo y muñecas), seguimiento ByteTrack/BoT-SORT integrado | **Usado**: detección y seguimiento de jugadores, pose para el instante de contacto y el salto |
| [shukkkur/VolleyVision](https://github.com/shukkkur/VolleyVision) | AGPL-3.0 | Modelo YOLOv8m entrenado con ~14k imágenes de voleibol para 5 acciones (bloqueo, defensa, saque, colocación, remate). Modelo de balón YOLOv7-tiny y dataset de 25k imágenes | **Probado y retirado**: su modelo de acciones no acierta en este tipo de vídeo (ver lecciones de [03-motor.md](03-motor.md)). El de balón requiere el repo de YOLOv7; su dataset queda como opción para reentrenar un detector de balón con YOLO11 |
| [qaz812345/TrackNetV3](https://github.com/qaz812345/TrackNetV3) | MIT | Seguimiento de objetos pequeños y rápidos por mapas de calor con varios fotogramas; muy superior a YOLO en balón | **Plan B del balón** si YOLO + filtro de movimiento no da recall suficiente. Hay un ajuste para vóley playa en Hugging Face (`deadfast/beach-volley-vision-models`, MIT) que se puede reajustar a pista cubierta con nuestras propias etiquetas |
| [openvolley](https://openvolley.org) (`datavolley`, `ovscout2`, `ovml`) | MIT / varias | Ecosistema R de análisis de voleibol: lector del formato DataVolley (`.dvw`), app de scouting por clics con calibración del campo por esquinas, modelos YOLO de balón | **Formato de intercambio**: exportaremos los partidos a `.dvw` para poder corregirlos en `ovscout2` y analizarlos con todo el ecosistema openvolley y con DataVolley. La calibración por esquinas de `ovscout2` es el mismo método que usamos |
| [mguti97/PnLCalib](https://github.com/mguti97/PnLCalib) | — | Calibración automática de cámara en campos deportivos (fútbol) | Evaluado, no usado: no hay plantilla de voleibol. Calibramos con las líneas del campo de voleibol y la red |
| [Volleyball dataset (Ibrahim et al.)](https://github.com/mostafa-saad/deep-activity-rec) | — | 4.830 fotogramas anotados con acciones individuales y de equipo | Reserva para reentrenar el clasificador de acciones si hiciera falta |

## Licencias

Ultralytics y VolleyVision son AGPL-3.0: este proyecto es de uso personal y no se distribuye como servicio, así que no hay conflicto. Si algún día se publicara, el motor tendría que publicarse también con AGPL.

## Publicación del repositorio

El repositorio público se genera con `scripts/publish.sh <lista-prohibida> <carpeta>`: exporta el último commit, quita `mockup/` y las notas internas (`docs/relevo-*`, `docs/encargo-*`) y se niega a seguir si encuentra alguna palabra de la lista (nombres reales de jugadores, equipo, pabellón; la lista vive fuera de git) o algún vídeo, imagen, peso de modelo o `.jsonl`. La carpeta resultante se publica como historia nueva de un solo commit.
