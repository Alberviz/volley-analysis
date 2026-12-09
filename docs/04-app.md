# La app

`python engine/server.py <carpeta-del-partido> [puerto]` sirve la app en `http://127.0.0.1:8770`. La carpeta tiene que contener `match.json` (salida de `build_match.py`) y el vídeo con el nombre que diga `meta.video` (un enlace simbólico vale: `ln -s /ruta/al/partido.mp4 work/partido.mp4`). El servidor da:

| Ruta | Qué |
|---|---|
| `/` | La app (`app/`, HTML, CSS y JS sin dependencias ni compilación) |
| `/api/match` | `match.json` |
| `/api/video` | El vídeo, con peticiones por rangos para poder saltar |

Para trabajar en la app sin un partido real, `python3 scripts/demo.py demo` genera en `demo/` (ignorada por git) un `match.json` inventado con la misma forma que el del motor, `players.json` copiado de `players.example.json` y un vídeo de ejemplo con el número de punto y el tanteo en pantalla, de modo que se ve si la app salta al sitio correcto. El partido es siempre el mismo (semilla fija) y `tests/test_demo.py` comprueba que es coherente (tanteos, saque, tiempos).

El estado (vista, modo y punto) vive en la URL (`#vista=video&modo=points&punto=22`): recargar o compartir el enlace vuelve al mismo sitio.

## Vista Vídeo

- **Modos de reproducción** (botón junto al tiempo): *Vídeo completo* (sin saltos), *Sin vacíos* (por defecto: solo las ventanas de los puntos, una tras otra), *Highlights* (puntos con `highlight.level ≥ 2`: remate o bloqueo de un jugador seguido, o punto con su último ataque), *Recibiendo* y *Sacando* (puntos con saque del rival o vuestro, para repasar la recepción o el saque), *Toques de* cada jugador seguido, *De cualquiera* y *De los dos*. En los modos de jugador, la ventana empieza 4 s antes de su primer toque. Los modos sin puntos aparecen desactivados con «Ninguno detectado todavía».
- **Descargar el montaje**: el icono junto al modo prepara un MP4 con lo que reproduce ese modo (por ejemplo, los toques de un jugador) para guardarlo o compartirlo. Tarda unos 20 s por cada 2 minutos de vídeo; mientras, el icono gira y un aviso sobre el vídeo dice qué se prepara. En *Vídeo completo* está desactivado. El mismo icono junto al número del punto, en el panel lateral, descarga solo ese punto (un par de segundos); los dos comparten estado, así que no se lanzan dos descargas a la vez.
- **Tiempo**: en los modos con saltos, el contador es el del montaje (posición dentro de la suma de ventanas), no el del vídeo.
- **Línea de tiempo**: una barra por punto (verde ganado, gris perdido; tapa amarilla si es highlight; puntos de color debajo por cada jugador seguido que toca). En *Sin vacíos* las barras van juntas, con un hueco entre sets; en *Vídeo completo* se colocan en su tiempo real (se ven los tiempos muertos) y un clic en cualquier sitio salta a ese instante. Las barras que no entran en el modo se atenúan; pulsarlas reproduce ese punto y después sigue el modo. Al pasar por encima, un aviso da el punto, el tanteo, si se ganó sacando o recibiendo y quién de los seguidos tocó.
- **Panel del punto**: tanteo, set, ganado o perdido y quién saca, una frase con lo que hicieron los jugadores seguidos (solo con eventos que existen en `match.json`) y, si se midió, alcance y salto. Acordeones exclusivos: *Jugada* (las acciones detectadas en orden, agrupadas como la jugada misma: cada acción vuestra en su fila, con un punto del color del jugador si se le identifica —varios jugadores sin identificar que saltan a la vez a lo mismo (el rematador y los amagos) van en una fila, «3 remates a la vez», porque el análisis no sabe cuál toca el balón—, y cada posesión del rival resumida en una sola fila atenuada y sangrada, «Rival · 2 remates y colocación»; un cambio de posesión deja un respiro entre filas; un clic salta 1,5 s antes de la acción o de la primera de la fila del rival), *Salto y alcance* (de los jugadores seguidos y, debajo, «Balón en el remate»: altura de contacto y velocidad de cada remate medido del punto, también los del rival) y *Cómo se ha medido* (si el punto empieza en el saque o es una ventana fija, tanteo deducido, reglas de las acciones). Sin dato no se inventa nada: se dice que no se detectó o no se midió.
- **Capa sobre el vídeo** (`overlay.js`, botón con el arco junto al sonido o tecla D; se recuerda entre sesiones): un lienzo encima del vídeo, sin tocar el vídeo, que se redibuja en cada fotograma con el tiempo del reproductor. Dibuja:
  - el **rastro del balón** de los tramos de vuelo (`ball`): los últimos 0,9 s, de transparente a amarillo pleno en la posición actual, y se apaga en 0,35 s al acabar el tramo. No hay círculo siguiendo al balón: iba un poco por detrás y descuadraba;
  - el **contacto del remate** (`hit`): un aro blanco fijo donde se golpea el balón, que aparece con un pequeño rebote, y la salida del balón tras el remate si se midió la velocidad;
  - una **etiqueta** junto al contacto o sobre el jugador: «REMATE · ANA / contacto 2,87 m · ≈49 km/h · salto 75 cm», «REMATE RIVAL / contacto 2,73 m», «BLOQUEO · EVA / manos 2,92 m · salto 71 cm». Va con la barra del color del jugador, dura 2,2 s y se aparta si choca con otra.

  Solo se dibuja lo que el motor da por fiable ([03-motor.md](03-motor.md), punto 9): donde no se ha seguido bien el balón no hay rastro. Las coordenadas son píxeles del vídeo y se escalan al tamaño del reproductor (también a pantalla completa).
- **Teclado**: espacio (reproducir), ← → (punto anterior o siguiente del modo), `,` `.` (fotograma a fotograma), M (sonido), F (pantalla completa), D (capa sobre el vídeo).

## Vista Datos

Diseño y alternativas descartadas en [09-diseno-vista-datos.md](09-diseno-vista-datos.md). De arriba abajo y de izquierda a derecha:

- **Cara a cara**: los dos jugadores seguidos enfrentados (nombre, rol, estatura, en cuántos puntos se les ve) y cuatro filas espejo: acciones detectadas, puntos que cierra, mejor alcance y salto máximo. La cifra que va por delante en tinta plena; la otra, atenuada. Sin medida, «—» y «sin medir». El nombre abre en el vídeo el modo *Toques de* ese jugador.
- **Qué hace cada uno**: barras espejo por tipo de acción (saque, colocación, remate, bloqueo); solo aparecen los tipos con algún dato.
- **Set a set**: el tanteo punto a punto como una línea (verde por encima: vais por delante) con el resultado al final, junto al título los puntos ganados recibiendo y sacando («Recibiendo 17 de 23 · Sacando 8 de 24», del campo `serving`), y debajo una tira por jugador con los puntos en los que toca. Pasar por encima muestra el punto; un clic lo abre en el vídeo. Un set que el vídeo no termina se marca «Incompleto en el vídeo».
- **Acordeones**: *Saltos y alcances* (tabla ordenada por alcance; cada fila abre su punto), *Desde dónde atacan* (vuestro campo visto desde arriba con la red arriba: dónde pisaba cada jugador justo antes de rematar —relleno— o bloquear —anillo—, en coordenadas del propio jugador, así que izquierda es zona 4 en los dos campos; el resumen dice la zona de la que más remata cada uno y cada punto abre su jugada), *Puntos que cierran* y *Qué fiabilidad tienen estos datos*.

El cara a cara es para dos jugadores seguidos. Con uno o con más de dos, pasa a una tabla de jugadores (acciones, puntos que cierra, mejor alcance y salto máximo) y *Qué hace cada uno* a una matriz de acciones por jugador; sin jugadores seguidos, la columna lo dice y lleva a la vista *Jugadores*.

La vista ocupa la pantalla sin scroll a partir de 1100 px de ancho (la vista Vídeo también: por debajo pasa a una columna con el vídeo, la línea de tiempo y el panel del punto, en ese orden); los tamaños de las cifras se adaptan a la altura (de 720 a 1080 px). Por debajo de 1100 px pasa a una columna con scroll.

## Vista Jugadores

Paso 1 de la [configuración asistida](06-configuracion-asistida.md): elegir a quién sigue el análisis.

Si la carpeta todavía no tiene `match.json`, la app abre directamente esta vista: la cabecera dice «Partido sin analizar», las pestañas Vídeo y Datos no aparecen y los jugadores guardados se aplican cuando se analiza el partido. El botón de recalcular solo aparece con un partido analizado y al menos un jugador.

- La primera vez, «Preparar fotogramas» llama a `POST /api/setup`, que ejecuta `engine/setup_frames.py` en la carpeta del partido: 12 fotogramas (a mitad de 12 puntos si ya hay `match.json`; si no, repartidos por el vídeo) con las personas detectadas por pose y la firma de color de cada una (`setup/frames.json` y `setup/f00.jpg…`, unos segundos con GPU).
- Fotograma grande con las personas como zonas pulsables y una tira con los 12 fotogramas debajo (← → cambian de fotograma). Se eligió un fotograma grande y no un mosaico de 12 porque en el mosaico las personas del campo lejano medían 20 px y no se podían pulsar con precisión.
- Pulsar una persona abre la ficha en el panel: recorte de la persona, su ropa en palabras («Camiseta roja, pantalón negro»), nombre, rol, estatura, alcance de pie (si falta, se indica la estimación 1,33 × estatura) y color en la app. «¿Es también esta persona?» propone las tres personas más parecidas de otros fotogramas; cada sí añade una muestra y la firma pasa a ser la media de las muestras. Pulsar más personas en otros fotogramas también añade muestras; pulsar un recorte lo quita.
- Las muestras de cada jugador se marcan con su color en el fotograma y con un punto en la tira; un jugador sin muestras en el fotograma actual aparece con borde discontinuo y «?» si alguien se parece mucho a su firma.
- Si en algún fotograma hay dos personas con una ropa casi igual a la del jugador (la misma distancia de color que usa la sugerencia de muestras), el formulario avisa: «Hay otra persona con ropa casi igual en 3 fotogramas: el análisis puede confundirlos».
- Guardar escribe `players.json` en la carpeta del partido (`PUT /api/players`, validado en el servidor: identificador, nombre, medidas en rango y firma completa). «Recalcular el partido con estos jugadores» ejecuta `build_match.py` en la carpeta (`POST /api/analyze`, unos 20 s en CPU) con los nombres de archivo de [03-motor.md](03-motor.md) —`points.json`, `scan.jsonl`, `regs.jsonl`, un único `cam_ref*.json`, `players.json`, `meta.json` y, si está, `balls.jsonl`—, sustituye `match.json` solo si termina bien y recarga la app. Si falta algún archivo, dice cuál.

| Ruta | Qué |
|---|---|
| `GET /api/setup` · `POST /api/setup` | Fotogramas de configuración (leer · preparar) |
| `GET /api/setup/fNN.jpg` | Cada fotograma |
| `GET /api/players` · `PUT /api/players` | `players.json` de la carpeta del partido |
| `POST /api/analyze` | Vuelve a ejecutar `build_match.py` con los jugadores guardados |
| `POST /api/export` · `GET /api/exports/<nombre>.mp4` | Monta en un MP4 los tramos del modo de reproducción actual (cortes exactos con ffmpeg, H.264 + AAC) en `exports/` de la carpeta del partido y lo descarga |

## Rendimiento

Sin librerías: el primer pintado solo necesita `index.html`, `app.css`, dos fuentes precargadas y `match.json` (~40 kB). El vídeo carga solo metadatos hasta que se reproduce. Las fuentes (Barlow y Barlow Condensed, licencia OFL) van en `app/fonts/`.
