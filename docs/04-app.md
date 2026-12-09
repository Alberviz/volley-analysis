# La app

`python engine/server.py <carpeta-del-partido> [puerto]` sirve la app en `http://127.0.0.1:8770`. La carpeta tiene que contener `match.json` (salida de `build_match.py`) y el vídeo con el nombre que diga `meta.video` (un enlace simbólico vale: `ln -s /ruta/al/partido.mp4 work/partido.mp4`). El servidor da:

| Ruta | Qué |
|---|---|
| `/` | La app (`app/`, HTML, CSS y JS sin dependencias ni compilación) |
| `/api/match` | `match.json` |
| `/api/video` | El vídeo, con peticiones por rangos para poder saltar |

El estado (vista, modo y punto) vive en la URL (`#vista=video&modo=points&punto=22`): recargar o compartir el enlace vuelve al mismo sitio.

## Vista Vídeo

- **Modos de reproducción** (botón junto al tiempo): *Vídeo completo* (sin saltos), *Sin vacíos* (por defecto: solo las ventanas de los puntos, una tras otra), *Highlights* (puntos con `highlight.level ≥ 2`: remate o bloqueo de un jugador seguido, o punto con su último ataque), *Toques de* cada jugador seguido, *De cualquiera* y *De los dos*. En los modos de jugador, la ventana empieza 4 s antes de su primer toque. Los modos sin puntos aparecen desactivados con «Ninguno detectado todavía».
- **Tiempo**: en los modos con saltos, el contador es el del montaje (posición dentro de la suma de ventanas), no el del vídeo.
- **Línea de tiempo**: una barra por punto (verde ganado, gris perdido; tapa amarilla si es highlight; puntos de color debajo por cada jugador seguido que toca). En *Sin vacíos* las barras van juntas, con un hueco entre sets; en *Vídeo completo* se colocan en su tiempo real (se ven los tiempos muertos) y un clic en cualquier sitio salta a ese instante. Las barras que no entran en el modo se atenúan; pulsarlas reproduce ese punto y después sigue el modo.
- **Panel del punto**: tanteo, set, ganado o perdido, una frase con lo que hicieron los jugadores seguidos (solo con eventos que existen en `match.json`) y, si se midió, alcance y salto. Acordeones exclusivos: *Jugada* (todas las acciones detectadas, con equipo y jugador; un clic salta 1,5 s antes), *Salto y alcance* y *Cómo se ha medido* (ventana aproximada, tanteo deducido). Sin dato no se inventa nada: se dice que no se detectó o no se midió.
- **Teclado**: espacio (reproducir), ← → (punto anterior o siguiente del modo), `,` `.` (fotograma a fotograma), M (sonido), F (pantalla completa).

## Rendimiento

Sin librerías: el primer pintado solo necesita `index.html`, `app.css`, dos fuentes precargadas y `match.json` (~40 kB). El vídeo carga solo metadatos hasta que se reproduce. Las fuentes (Barlow y Barlow Condensed, licencia OFL) van en `app/fonts/`.
