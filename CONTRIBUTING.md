# Contribuir

Gracias por querer mejorar Volley Analysis. El proyecto es pequeño y las reglas son pocas.

## Antes de empezar

1. Lee [docs/03-motor.md](docs/03-motor.md) y [docs/07-estado.md](docs/07-estado.md): ahí están el sistema, sus límites y las lecciones que no hay que repetir.
2. Si el cambio toma una decisión de arquitectura (formato de datos, dependencia nueva, forma de leer el vídeo), propón un ADR en `docs/adr/` con la [plantilla](docs/adr/template.md).

## Cómo trabajar

- **Sin comentarios explicativos en el código.** Si algo necesita explicación, va a la documentación, que se actualiza en el mismo cambio. Los tests fallan si aparece uno (`tests/test_no_comments.py`).
- **Arregla la causa, no el síntoma.** Nada de reintentos, esperas o umbrales mágicos para tapar un fallo que no se entiende.
- **Tests**: `pytest` (los ejecuta la CI en cada push). Las reglas deterministas del motor (lectura del vídeo, poses, seguimiento, coordenadas del campo) llevan test; si cambias una, cambia o añade su test. Para la app no hace falta un partido: `python3 scripts/demo.py demo` crea uno inventado (ver [docs/04-app.md](docs/04-app.md)); si cambias la forma de `match.json`, cámbiala también en `scripts/demo.py`.
- **Demuestra que funciona**: para el motor, una hoja de `engine/review_sheet.py` sobre puntos conocidos con la precisión medida; para la app, capturas de la vista afectada.
- **Nunca subas datos reales**: ni vídeos, ni fotogramas, ni nombres o colores de jugadores reales. Usa datos ficticios como `players.example.json`.

## Estilo

- Python 3.12, funciones pequeñas, sin clases cuando una función basta. Formato con `ruff format`.
- La app es HTML, CSS y JavaScript sin dependencias ni paso de compilación. Todo elemento nuevo sale del lenguaje visual existente (tokens de `app/app.css`).
- Documentación en español con ortografía correcta.

## Licencia

Al contribuir aceptas que tu aportación se publique bajo [AGPL-3.0](LICENSE).
