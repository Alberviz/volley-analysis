# Diseño de la vista Datos

Rediseño de la pestaña Datos sobre `match.json` real (2026-12-09). Parte del lenguaje aprobado del mockup (tema oscuro «sala de vídeo», Barlow y Barlow Condensed, primer jugador #5b9bff, segundo #ff5d52, balón #ffd84a) y lo aplica a los datos que de verdad existen: acciones por jugador y tipo, puntos que cierra cada uno, alcances y saltos medidos, presencia en pista, tanteo punto a punto por set.

## Preguntas del usuario, en orden

1. ¿Quién de los dos ha hecho más y qué? (comparativa, lo primero que se mira)
2. ¿Qué tipo de acciones ha hecho cada uno?
3. ¿Cómo fue el partido y cuándo participamos? (por set)
4. Detalles: saltos y alcances medidos, puntos decisivos, fiabilidad.

## Cuatro direcciones

| | Concepto | Pieza protagonista | A favor | En contra |
|---|---|---|---|---|
| **A. Carrera** | El partido como una carrera de marcador | Gráfico de diferencia de tanteo por set (gusano), con los toques de cada jugador encima | Usa el dato más fiable (marcador revisado); cuenta la historia del partido | La pregunta 1 queda en segundo plano; es un dato del equipo, no de ellos dos |
| **B. Cara a cara** | Ficha de *scouting* enfrentada: un jugador a cada lado de una espina central | Cifras grandes espejadas (acciones, puntos, alcance, salto) con barras que crecen hacia fuera | Responde la pregunta 1 en dos segundos; la simetría hace la comparación sin leer | Si un dato falta, el hueco se ve (hay que tratarlo como estado vacío honesto) |
| **C. Pista** | Mapa: dónde pasa cada cosa | Vista cenital del campo con cada acción situada (X, Y en metros) | Visual y propio del deporte | Las posiciones son aproximadas (pies proyectados con una cámara) y con pocos eventos por jugador el mapa queda vacío; prometería más precisión de la que hay |
| **D. Acta** | Hoja estadística tipo federación / DataVolley | Tabla densa: filas jugadores, columnas fundamentos | Familiar para quien juega en liga | No se lee en dos segundos; sin calidades (#, +, −) las columnas clave quedan vacías |

## Elección: B. Cara a cara, con el gusano de A como pieza secundaria

Criterio: gana la dirección que responde la primera pregunta del usuario en dos segundos usando solo datos que existen. B lo hace; A se queda como tarjeta «Set a set» porque aporta el contexto fiable del marcador y dice *cuándo* participó cada uno sin repetir las cifras de la cabecera. C se descarta porque presentaría posiciones aproximadas como si fueran exactas; D porque es densa y sus columnas más valiosas (calidad de cada acción) no existen todavía.

## Estructura (sin scroll)

- **Columna izquierda**
  - *Cara a cara*: nombre, rol y estatura de cada jugador a su lado; debajo de cada nombre, en cuántos puntos se le ha visto en pista. Espina central con cuatro filas: acciones detectadas, puntos que cierra (su último ataque y punto nuestro), mejor alcance y salto máximo. La cifra que va por delante en cada fila se pinta en tinta plena y la otra atenuada. Sin medida: «—» y «sin medir», nunca un cero inventado.
  - *Qué hace cada uno*: una fila por tipo de acción con barras espejadas. Solo los tipos que aparecen en el partido.
- **Columna derecha**
  - *Set a set*: por set, la diferencia de tanteo punto a punto y, debajo, una tira por jugador con una marca en cada punto en el que toca. Cada marca lleva a ese punto en el vídeo.
  - Acordeones exclusivos: *Saltos y alcances* (cada medida, con enlace al punto), *Puntos que cierran* y *Qué fiabilidad tienen estos datos*.

Sustracciones respecto al mockup: fuera el filtro «Ambos / jugador A / jugador B» de la cabecera (la vista ya enseña a los dos enfrentados y el vídeo tiene sus propios modos por jugador); fuera la matriz colocación × remate y el mapa de remates, porque el motor todavía no mide calidad de colocación ni dirección del remate. Volverán cuando existan esos datos.

## Interacción

Todo lo que es un punto concreto (marca del set, fila de salto, punto que cierra) es un botón que abre la vista Vídeo en ese punto. El nombre de cada jugador abre el vídeo en el modo *Toques de* ese jugador.
