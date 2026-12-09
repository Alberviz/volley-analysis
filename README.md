# Volley Analysis

**Análisis local de vídeos de voleibol grabados con una sola cámara.** Separa el partido en puntos leyendo el marcador, reconoce remates, bloqueos, colocaciones y saques con la pose de cada jugador, sigue a los jugadores que tú eliges por el color de su ropa y mide sus saltos y alcances. Todo se ve en una app con el vídeo, una línea de tiempo que salta los tiempos muertos y una vista de datos.

El vídeo no sale de tu ordenador: el análisis lo hace tu GPU con modelos abiertos y, cuando hace falta criterio (comprobar el marcador, revisar un punto dudoso), tu propio agente de IA mira hojas pequeñas de recortes, nunca el partido entero.

> Estado: prototipo funcional, probado de punta a punta sobre un partido real de pista cubierta. Qué es fiable y qué no: [docs/07-estado.md](docs/07-estado.md).

*Local, single-camera volleyball video analysis: points from the scoreboard, pose-based actions, player identity by clothing, jumps and reaches, and a video app that skips dead time. Your video never leaves your machine.*

## Qué hace

- **Puntos**: lee el marcador sobreimpreso y crea un punto por cada cambio, con ganador, tanteo y quién saca; el inicio sale del saque o del momento en que los jugadores dejan de esperarlo.
- **Acciones**: remate, bloqueo, colocación y saque a partir de la pose (YOLO11-pose) y la posición en el campo calibrado; recepción y defensa cuando se ve el balón (detector propio entrenado con el mismo partido). Prefiere callar a inventar.
- **Tus jugadores**: los eliges pulsando sobre ellos en la app; el análisis los sigue a lo largo de cada punto y los reconoce por la ropa. Los demás quedan sin nombre, de tu equipo o del rival.
- **Saltos y alcances**: altura de las yemas en el contacto contra el plano del jugador, menos su alcance de pie.
- **App**: vídeo con modos de reproducción (sin tiempos muertos, solo los toques de un jugador, highlights, recibiendo o sacando) que se pueden descargar como MP4, panel del punto, vista de datos con la comparativa entre jugadores y el tanteo set a set, y vista para elegir a tus jugadores pulsando sobre ellos en fotogramas del partido.

## Empezar

Requisitos: Python 3.12, [uv](https://docs.astral.sh/uv/), ffmpeg y una GPU NVIDIA (funciona en CPU, mucho más lento).

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv/bin/python -e .
cp players.example.json work/players.json   # o elígelos después en la app, vista Jugadores
```

El análisis paso a paso está en [docs/03-motor.md](docs/03-motor.md). Con la carpeta del partido lista, la app se abre con:

```bash
.venv/bin/python engine/server.py work 8770   # http://127.0.0.1:8770
```

### Probar la app sin un partido

`scripts/demo.py` inventa un partido completo (61 puntos con acciones, saltos y dos jugadoras de `players.example.json`) y un vídeo de ejemplo que solo muestra el número de punto y el tanteo. Basta con Python y ffmpeg, sin GPU ni modelos:

```bash
python3 scripts/demo.py demo
python3 engine/server.py demo 8771   # http://127.0.0.1:8771
```

## Documentación

| Documento | Contenido |
|---|---|
| [01-vision.md](docs/01-vision.md) | Para quién es, qué problema resuelve y principios |
| [02-arquitectura.md](docs/02-arquitectura.md) | Modelo de datos y preparación para varias cámaras |
| [03-motor.md](docs/03-motor.md) | Pasos del análisis, formato de `match.json` y lecciones |
| [04-app.md](docs/04-app.md) | La app: vistas, modos de reproducción, atajos |
| [05-voleibol.md](docs/05-voleibol.md) | Dominio: tempos, evaluación de colocaciones, códigos DataVolley |
| [06-configuracion-asistida.md](docs/06-configuracion-asistida.md) | Diseño del flujo «elige tus jugadores» y de la calibración guiada |
| [07-estado.md](docs/07-estado.md) | Qué funciona, qué no y con qué precisión |
| [08-open-source.md](docs/08-open-source.md) | Proyectos usados y evaluados |
| [09-diseno-vista-datos.md](docs/09-diseno-vista-datos.md) | Direcciones de diseño de la vista Datos y por qué ganó la elegida |
| [adr/](docs/adr/README.md) | Decisiones de arquitectura |

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Si trabajas con un agente de IA, [AGENTS.md](AGENTS.md) tiene las reglas del repositorio.

## Licencia

[AGPL-3.0](LICENSE), por Ultralytics YOLO ([ADR 0002](docs/adr/0002-licencia-agpl.md)). Las fuentes Barlow van bajo SIL Open Font License.
