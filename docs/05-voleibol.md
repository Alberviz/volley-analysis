# Voleibol: vocabulario, acciones y estadística

Referencia del dominio para Volley Analysis. Todo el etiquetado, las métricas y la interfaz usan estos términos. Si el código y este documento discrepan, manda este documento.

## 1. El campo y las medidas

| Elemento | Medida |
|---|---|
| Campo | 18 × 9 m (dos mitades de 9 × 9 m) |
| Línea de ataque (de 3 m) | a 3 m de la red en cada campo |
| Altura de la red (masculino) | 2,43 m (femenino 2,24 m) |
| Ancho de la red | 1 m; la **cinta** superior mide 7 cm |
| Antenas | sobresalen 80 cm por encima de la cinta, en la vertical de las líneas laterales |
| Balón | 65–67 cm de circunferencia (≈ 21 cm de diámetro), 260–280 g |

Estas medidas son las referencias de calibración de la cámara (ver `docs/` de calibración cuando exista).

### Zonas (numeración estándar)

Vistas desde el propio campo, mirando a la red:

```
         RED
  4  |  3  |  2      ← zona delantera (0–3 m)
  5  |  6  |  1      ← zona zaguera (3–9 m)
```

- **Zona 1**: saque y posición del zaguero derecho. **Zona 2**: delantero derecho (opuesto / colocador cuando está delante). **Zona 3**: central. **Zona 4**: delantero izquierdo (receptor-atacante, «punta»). **Zona 5** y **6**: zagueros izquierdo y central.
- DataVolley subdivide cada zona en 4 subzonas (A, B, C, D) para afinar origen y destino.
- Zonas extra de ataque de segunda línea: **pipe** (desde zona 6), ataque desde zona 1 y desde zona 5.

## 2. Fundamentos (acciones)

Siguen el orden del código DataVolley (una letra por acción):

| Código | Acción | Qué es |
|---|---|---|
| S | Saque | Pone el balón en juego. Tipos: flotante (sin rotación), en salto potente, flotante en salto, de abajo. |
| R | Recepción | Primer toque tras el saque rival, normalmente de antebrazos. Su calidad decide qué opciones tiene el colocador. |
| E | Colocación | Segundo toque, normalmente de dedos, para dejar el balón al atacante. En el código DataVolley es la E de *set*. |
| A | Ataque / remate | Tercer toque, intenta que el balón toque el suelo rival. |
| B | Bloqueo | Uno a tres jugadores saltan junto a la red para interceptar el ataque rival. |
| D | Defensa | Cualquier toque que recupera un ataque rival (no el saque). |
| F | Bola libre | Balón fácil enviado sin atacar (*freeball*). |

### Calidad de cada acción (símbolos DataVolley)

| Símbolo | Significado general |
|---|---|
| `#` | Perfecto / punto directo (ace, remate ganador, bloqueo punto, recepción perfecta) |
| `+` | Positivo (recepción buena con opciones, ataque que deja al rival en apuros) |
| `!` | Regular (recepción que obliga a colocar alto; ataque que rebota en el bloqueo y vuelve) |
| `-` | Negativo (recepción mala, ataque que el rival defiende con facilidad) |
| `/` | Muy negativo (recepción que pasa al otro campo; ataque bloqueado; bloqueo que da punto al rival) |
| `=` | Error / punto para el rival (saque fallado, recepción que cae, remate fuera) |

## 3. Tipos de remate

| Término | Definición |
|---|---|
| **Diagonal** | Remate cruzado, hacia el lado contrario del campo respecto a la posición del atacante. Desde zona 4 va hacia la zona 5 rival. |
| **Línea** | Remate paralelo a la línea lateral más cercana al atacante. Desde zona 4 va hacia la zona 1 rival. Hace falta que el bloqueo deje libre el pasillo junto a la antena. |
| **Filtrada** | Diagonal muy cerrada y corta que pasa entre el bloqueo y la red, o entre dos bloqueadores (*cut shot*). |
| **Finta** | El atacante hace el amago de rematar fuerte y en el último momento deja el balón corto, suave, por encima o al lado del bloqueo, normalmente detrás del colocador rival o en el hueco de la zona 3–2 que nadie cubre (*tip*). |
| **Toque de habilidad / rebote** | El atacante empuja el balón suave contra el bloqueo para recuperarlo y volver a atacar. |
| **Blocaout** | El atacante golpea a propósito las manos del bloqueo para que el balón salga fuera (*tool*). Cuenta como punto del atacante. |
| **Ataque de segunda línea** | Remate saltando por detrás de la línea de 3 m (pipe, zona 1, zona 5). |

## 4. Tipos de colocación

| Término | Descripción | Altura típica sobre la red | Tiempo de vuelo |
|---|---|---|---|
| **Bola alta** (4.ª, «bola de seguridad») | Alta y lenta a zona 4 o 2 | 2–3 m por encima | 1,2–1,6 s |
| **Bola media / tensa** | Más baja y rápida a las puntas | 1–2 m | 0,8–1,2 s |
| **Rápida (1.ª tiempo)** | Al central, que ya está saltando cuando el colocador toca | < 1 m | 0,3–0,5 s |
| **Segunda tiempo / «7», «corta»** | Variantes rápidas cerca del colocador | ≈ 1 m | 0,5–0,8 s |
| **Atrás** | Colocación de espaldas a zona 2 | variable | variable |

Variables útiles de una colocación:

- **Velocidad de salida** y **ángulo** al salir de las manos del colocador.
- **Ápice**: altura máxima que alcanza el balón.
- **Tiempo de vuelo**: desde la mano del colocador hasta el contacto del atacante.
- **Separación de la red** («interior / exterior»): distancia horizontal entre el balón y la red en el momento del contacto. Pegada a la red (< 0,5 m) da ángulos pero facilita el bloqueo; muy separada (> 1,5 m) obliga a pegar desde atrás.
- **Distancia a la antena**: cuánto se acerca a la línea lateral. Una bola abierta, cerca de la antena, abre la línea; una bola cerrada, hacia el centro, la cierra.

## 4 bis. Tempos de ataque

El **tempo** dice cuándo empieza el atacante su carrera respecto al toque del colocador. Desde la cámara lo medimos con el **tiempo de vuelo** de la colocación (de la mano del colocador al contacto del remate) y con la **altura del ápice**.

| Tempo | Qué hace el atacante cuando el colocador toca | Tiempo de vuelo | Ápice sobre el suelo (red 2,43 m) | Uso típico |
|---|---|---|---|---|
| **1.er tiempo (rápida)** | Ya está en el aire o saltando | 0,3–0,6 s | < 3,4 m | Central, rápidas por delante y por detrás |
| **2.º tiempo (media / tensa)** | Está dando los pasos de la carrera | 0,7–1,1 s | 3,4–4,2 m | Puntas y opuesto con bola tensa, pipe |
| **3.er tiempo (alta / lenta)** | Empieza la carrera cuando la bola ya ha salido | 1,1–1,7 s | 4,2–5,4 m | Bola de seguridad tras mala recepción, contraataques |

En voley amateur casi todo es 2.º y 3.er tiempo; la herramienta clasifica cada colocación en uno de los tres y lo enseña junto a su tiempo de vuelo.

## 4 ter. ¿La colocación fue buena? Evaluación colocación × remate

El caso de uso típico son atacantes que no colocan: por ejemplo, un **opuesto** (ataca por zona 2 y zona 1) y un **receptor-atacante** (recibe y ataca por zona 4). Las colocaciones se analizan porque son las bolas que ellos reciben para atacar. Lo que quieren saber de cada ataque es **de quién es el mérito o el fallo**: ¿la colocación era buena y el atacante debía aprovecharla, o la colocación era mala y hay que corregir al colocador?

### Calidad de la colocación

Se compara cada colocación con la **franja ideal de su tempo y zona**:

| Variable | Franja ideal (puntas, zona 4 / 2) | Fuera de franja significa |
|---|---|---|
| Tiempo de vuelo | la del tempo (tabla anterior) | tempo «ni rápido ni alto», descoordina la carrera |
| Ápice | la del tempo | demasiado baja: no da tiempo a saltar; demasiado alta: cae vertical, difícil de medir |
| Separación de la red al contacto | 0,5–1,0 m | < 0,3 m: pegada, facilita el bloqueo e invadir; > 1,5 m: separada, obliga a pegar desde atrás |
| Distancia a la antena | 0,5–1,0 m hacia dentro | > 2 m: cerrada, la línea desaparece y el bloqueo se junta; < 0,3 m: riesgo de fuera |
| Alcanzable | el balón pasa por la altura de contacto máxima del atacante | por debajo: el atacante tiene que pegar bajo o encogido |

Veredicto: **buena** (todo en franja), **mejorable** (una variable fuera), **mala** (dos o más fuera, o no alcanzable).

### Uso del remate

- **Altura de contacto** respecto al mejor contacto del atacante en el partido (≥ 95 % = saltó y contactó arriba).
- **Elección**: si había pasillo para la línea o hueco detrás del bloqueo, ¿se usó?
- **Resultado**: punto, sigue la jugada, defendido, bloqueado o error.

Veredicto: **aprovechada** o **desaprovechada**.

### Matriz colocación × remate

| | Remate aprovechado | Remate desaprovechado |
|---|---|---|
| **Colocación buena** | Todo bien | **Corrige el atacante** |
| **Colocación mala** | **Bien salvada** por el atacante | **Corrige la colocación** |

Esta matriz es el resumen principal de colocaciones en la herramienta y el veredicto que aparece en cada jugada.

## 5. Bloqueo

- **Bloqueo simple / doble / triple**: número de bloqueadores que saltan juntos.
- **Bloqueo punto**: el balón cae en el campo del atacante.
- **Toque de bloqueo (amortigua)**: el bloqueo frena el balón y su equipo puede defenderlo.
- **Bloqueo invadido / red**: falta del bloqueador.
- **Línea cerrada o abierta**: el bloqueador exterior se coloca para tapar o no el pasillo de la línea. Es la base para decidir si «era bola para línea».

## 6. Faltas y conceptos de reglamento útiles

- **Cinta / red**: tocar la cinta (la banda superior de la red) con el cuerpo durante la jugada es falta. Un saque que toca la cinta y pasa sigue en juego.
- **Cinta en el sentido de la bola**: también se llama «cinta» al balón que toca la red y cae, cambiando de trayectoria. Volley Analysis registra los dos casos por separado: `toque_red_jugador` (falta) y `balon_toca_cinta` (evento de trayectoria).
- **Invasión**: pisar completamente el campo rival por debajo de la red.
- **Dobles / retención**: dos toques seguidos del mismo jugador o balón acompañado.
- **Cuatro toques**: un equipo toca el balón más de tres veces (el bloqueo no cuenta como toque).
- **Rotación**: tras recuperar el saque, el equipo rota en el sentido de las agujas del reloj.

## 7. Estadística de referencia (formato federación / DataVolley)

Columnas que publica la RFEVB (ejemplo: https://rfevb-web.dataproject.com/MatchStatistics.aspx?mID=14361&ID=166):

| Bloque | Columnas | Cálculo |
|---|---|---|
| Puntos | Tot, BP (puntos en saque propio), G-P (ganados − perdidos) | |
| Saque | Tot, Err, Punto directo (ace) | |
| Recepción | Tot, Err, **Pos%**, **Exc%** | Pos% = (`#` + `+`) / Tot. Exc% = `#` / Tot |
| Ataque | Tot, Err, Blo (bloqueados), Pts, **Pts%** | Pts% = Pts / Tot. **Eficacia** = (Pts − Err − Blo) / Tot |
| Bloqueo | Pts, Toques | |

Métricas propias de Volley Analysis (estimadas con una cámara, se muestran siempre como estimación):

- **Altura de contacto** del remate (m) y **salto** estimado (alcance de las yemas en el contacto menos el alcance de pie de cada jugador, que se configura con su estatura en `players.json`).
- **Velocidad del remate** (km/h) en los primeros metros tras el contacto.
- **Dirección del remate**: diagonal, línea, filtrada, finta, blocaout, ataque al cuerpo.
- **Eficacia según número de bloqueadores** (0, 1, 2, 3).
- **«¿Era bola para línea?»**: con la posición del balón al contacto, la del bloqueador exterior y la antena, ¿había pasillo para la línea?
- **Colocación**: velocidad, ángulo, ápice, tiempo de vuelo, separación de la red y de la antena, tipo (alta, media, rápida).

Con un solo set (≈ 50 puntos) los porcentajes son orientativos. La herramienta acumula partidos para que con el tiempo sí tengan valor estadístico.

## 8. Glosario rápido español ↔ inglés ↔ código

| Español | Inglés | DataVolley |
|---|---|---|
| Saque | Serve | S |
| Recepción | Reception / pass | R |
| Colocación | Set | E |
| Remate / ataque | Attack / spike | A |
| Bloqueo | Block | B |
| Defensa | Dig | D |
| Bola libre | Freeball | F |
| Finta | Tip | — |
| Filtrada | Cut shot | — |
| Blocaout | Tool / wipe | — |
| Punta (receptor-atacante) | Outside hitter | — |
| Opuesto | Opposite | — |
| Central | Middle blocker | — |
| Líbero | Libero | L |
