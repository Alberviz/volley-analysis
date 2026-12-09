# Guía para agentes

Lee primero, en este orden: [docs/03-motor.md](docs/03-motor.md) (sistema y lecciones), [docs/07-estado.md](docs/07-estado.md) (qué funciona y qué no), [docs/04-app.md](docs/04-app.md) (la app) y [docs/adr/](docs/adr/README.md) (decisiones tomadas).

- **Sin comentarios explicativos en el código.** La documentación es la fuente de verdad y se actualiza en el mismo cambio que el código. Lo comprueba `tests/test_no_comments.py` (solo admite comentarios que apunten a `docs/`).
- **La IA revisa recortes, no vídeos.** Para comprobar identidad o acciones usa `engine/review_sheet.py` con 15–20 recortes; nunca recorras el partido fotograma a fotograma con imágenes.
- **Todo lo que lee el vídeo pasa por `engine/video_io.py`** ([ADR 0003](docs/adr/0003-lectura-exacta-del-video.md)). Abrir el vídeo con OpenCV desfasa los tiempos.
- **Ningún dato real entra en git**: ni vídeos, ni fotogramas, ni nombres o firmas de color de jugadores reales. Los partidos viven en `work/` o `projects/` (ignorados); los ejemplos usan `players.example.json`.
- **Precisión antes que cantidad.** Una acción o una identidad dudosa se deja sin asignar; la app lo muestra como estado vacío honesto.
- **Verifica ejecutando lo real**: el script sobre un punto conocido, la app en un navegador con captura. «Compila» no basta.
- Respuestas y documentación en español; código y términos técnicos en su forma original.
