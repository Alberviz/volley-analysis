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
- **Panel del punto**: tanteo, set, ganado o perdido, una frase con lo que hicieron los jugadores seguidos (solo con eventos que existen en `match.json`) y, si se midió, alcance y salto. Acordeones exclusivos: *Jugada* (las acciones detectadas en orden, agrupadas como la jugada misma: cada acción vuestra en su fila, con un punto del color del jugador si se le identifica, y cada posesión del rival resumida en una sola fila atenuada y sangrada, «Rival · 2 remates y colocación»; un cambio de posesión deja un respiro entre filas; un clic salta 1,5 s antes de la acción o de la primera de la fila del rival), *Salto y alcance* y *Cómo se ha medido* (si el punto empieza en el saque o es una ventana fija, tanteo deducido, reglas de las acciones). Sin dato no se inventa nada: se dice que no se detectó o no se midió.
- **Teclado**: espacio (reproducir), ← → (punto anterior o siguiente del modo), `,` `.` (fotograma a fotograma), M (sonido), F (pantalla completa).

## Vista Datos

Diseño y alternativas descartadas en [09-diseno-vista-datos.md](09-diseno-vista-datos.md). De arriba abajo y de izquierda a derecha:

- **Cara a cara**: los dos jugadores seguidos enfrentados (nombre, rol, estatura, en cuántos puntos se les ve) y cuatro filas espejo: acciones detectadas, puntos que cierra, mejor alcance y salto máximo. La cifra que va por delante en tinta plena; la otra, atenuada. Sin medida, «—» y «sin medir». El nombre abre en el vídeo el modo *Toques de* ese jugador.
- **Qué hace cada uno**: barras espejo por tipo de acción (saque, colocación, remate, bloqueo); solo aparecen los tipos con algún dato.
- **Set a set**: el tanteo punto a punto como una línea (verde por encima: vais por delante) con el resultado al final, y debajo una tira por jugador con los puntos en los que toca. Pasar por encima muestra el punto; un clic lo abre en el vídeo. Un set que el vídeo no termina se marca «Incompleto en el vídeo».
- **Acordeones**: *Saltos y alcances* (tabla ordenada por alcance; cada fila abre su punto), *Puntos que cierran* y *Qué fiabilidad tienen estos datos*.

La vista ocupa la pantalla sin scroll a partir de 1100 px de ancho (la vista Vídeo también: por debajo pasa a una columna con el vídeo, la línea de tiempo y el panel del punto, en ese orden); los tamaños de las cifras se adaptan a la altura (de 720 a 1080 px). Por debajo de 1100 px pasa a una columna con scroll.

## Rendimiento

Sin librerías: el primer pintado solo necesita `index.html`, `app.css`, dos fuentes precargadas y `match.json` (~40 kB). El vídeo carga solo metadatos hasta que se reproduce. Las fuentes (Barlow y Barlow Condensed, licencia OFL) van en `app/fonts/`.
