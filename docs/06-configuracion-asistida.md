# Configuración asistida de un partido

Diseño del flujo para preparar un partido antes de analizarlo. Hoy estos pasos se hacen a mano (semillas de calibración, cajas del marcador, firmas en `players.json`); este documento fija cómo los hará la app. Estado: **el paso 1 (elegir jugadores) está en la app** (vista *Jugadores*, ver [04-app.md](04-app.md)), con el botón que recalcula el partido con los jugadores guardados (el último tramo del paso 4); la app abre directamente en ese paso si la carpeta aún no tiene partido analizado. Los pasos 2–4 siguen siendo diseño.

## Objetivo

Que alguien sin conocimientos técnicos pase de «tengo un vídeo» a «está analizando» en menos de cinco minutos, con decisiones que solo él puede tomar (quiénes son sus jugadores) y comprobaciones rápidas de lo que la app deduce sola (campo y marcador).

## Archivo del proyecto

Cada partido vive en su carpeta (`projects/<partido>/`, fuera de git) con un `project.json`:

```json
{
  "video": "partido.mp4",
  "us": "home",
  "players": {
    "ana": {"nombre": "Ana", "rol": "receptora", "estatura_m": 1.74, "alcance_parado_m": 2.25, "color": "#5b9bff",
            "firma": {"torso": [0, 0.7, 0, 0, 0.4, 0, 0.1], "shorts": [0, 0.6, 0.4, 0, 0.1, 0, 0]},
            "muestras": [{"t": 912.4, "box": [812, 402, 930, 688]}]}
  },
  "calibration": {"t": 1318.0, "lines": "…", "error_px": 1.6},
  "scoreboard": [{"set": 1, "t0": 830, "t1": 2050, "boxes": {"home": [0, 0, 0, 0], "away": [0, 0, 0, 0]}}]
}
```

`players.example.json` en la raíz del repositorio enseña el formato con datos ficticios.

## Paso 1. Elige tus jugadores

1. La app extrae 12 fotogramas repartidos por el vídeo y detecta personas con pose en cada uno (segundos en GPU).
2. Mosaico de fotogramas: al pasar el ratón por una persona se resalta su silueta; **un clic la elige**.
3. Ficha del jugador junto a la imagen: nombre, color en la app (paleta con suficiente contraste entre jugadores), rol, estatura y alcance de pie. Si no sabe el alcance, se propone 1,33 × estatura y se marca como estimado.
4. La firma de color (fracciones de rojo, marino, azul, blanco, negro, amarillo y gris en torso y pantalón) se calcula de esa caja. La app busca a la misma persona en los demás fotogramas por firma y enseña los tres candidatos más parecidos: «¿Es también este?». Cada confirmación se añade a `muestras` y la firma pasa a ser la media; cada rechazo se guarda como contraejemplo.
5. De la posición del jugador elegido sale en qué lado de la red está su equipo en ese set.

Estados: ninguna persona detectada en un fotograma (se puede pedir otro), jugador con ropa demasiado parecida a otra persona (aviso implementado: «Hay otra persona con ropa casi igual en 3 fotogramas: el análisis puede confundirlos»), sin jugadores elegidos (el análisis funciona, pero sin estadísticas personales).

## Paso 2. Campo (calibración)

1. La app elige como referencia el fotograma con el encuadre más repetido.
2. Propone las líneas del campo (segmentación por color de las líneas y transformada de Hough) y la cinta de la red, y dibuja encima el campo reglamentario de 18 × 9 m ajustado.
3. El usuario solo corrige si algo no encaja: arrastra una esquina o elige otra línea. Se muestra el error medio en píxeles y se acepta por debajo de 3 px.
4. Si la cámara se mueve, el anclaje (`register_scan.py`) lleva cada fotograma a la referencia; si pierde el ancla en un tramo largo, la app pide otra referencia para ese tramo.

## Paso 3. Marcador

1. La app busca regiones estables con dígitos en la parte superior del vídeo y propone una caja por equipo.
2. El usuario confirma o dibuja las cajas; si la superposición cambia de posición entre sets, se repite por set.
3. Tras leer el marcador, la hoja de revisión de cada set (una imagen) la revisa el agente del usuario vía ACP o el propio usuario con clics ([ADR 0006](adr/0006-agente-del-usuario-por-acp.md)).

## Paso 4. Análisis

Barra por paso con tiempo estimado (escaneo, anclaje, marcador, acciones, partido), reanudable si se cierra la app. Al terminar, abre la vista Vídeo en modo *Sin vacíos*.
