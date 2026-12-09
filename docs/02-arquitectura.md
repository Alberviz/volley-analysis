# Arquitectura de Volley Analysis

## Principio: todo vive en coordenadas del campo y en un reloj común

Ningún dato se guarda en píxeles de un vídeo concreto. Cada detección se convierte a **metros sobre el campo** (origen en el centro de la red, eje X a lo largo de la red, eje Y hacia el fondo de cada campo, eje Z hacia arriba) y a **segundos del partido** (reloj común). Así una o varias cámaras alimentan el mismo modelo de datos y la interfaz no sabe ni le importa cuántas hay.

## Modelo de datos

```
partido
├── meta: equipos, fecha, jugadores seguidos (nombre, color, estatura)
├── camaras[]                      ← 1..N grabaciones del mismo partido
│   ├── id, fichero, fps, resolución
│   ├── offset_s                   ← desfase respecto al reloj común (sincronización)
│   └── calibracion[]              ← por tramos: la cámara puede moverse o hacer zoom
│       ├── t_ini, t_fin
│       └── K (intrínsecos), R, t (pose) o, como mínimo, homografía del suelo
├── puntos[]                       ← rallies: inicio, fin, marcador, ganador
├── acciones[]                     ← saque, recepción, colocación, remate, bloqueo, defensa
│   └── jugador, t, zona, calidad (#,+,!,-,/,=), métricas, camara_ref
├── trayectorias[]                 ← balón en 3D (x,y,z,t) por tramo entre toques
└── jugadores_track[]              ← posición en el suelo (x,y,t) por jugador seguido
```

`camara_ref` indica de qué cámara se extrajo cada dato y con qué confianza, para que la interfaz pueda elegir el mejor ángulo de cada jugada.

## Una cámara (situación actual)

- **Calibración por tramos**: la grabación de prueba no es fija (hay cambios de encuadre y zoom), así que la homografía del suelo se recalcula cuando cambian las líneas del campo.
- **Altura del balón**: con una cámara solo hay una recta de visión por balón. Se resuelve con supuestos físicos: entre dos toques el balón sigue una parábola (gravedad conocida) y en el contacto del remate está sobre la vertical del atacante (cuya posición en el suelo sí se conoce). Por eso alturas y velocidades se marcan como **estimadas**.
- **Capa sobre el vídeo en píxeles**: el rastro del balón y el punto de contacto se guardan en píxeles de la cámara que los vio (como las cajas de las acciones), porque con una cámara solo una parte de los tramos tiene un 3D fiable y el rastro en la imagen siempre lo es. Las alturas y velocidades sí van en metros. Con dos cámaras la capa se dibujará desde el 3D.

## Dos o más cámaras (futuro)

1. **Sincronización**: correlación cruzada del audio (silbatos, golpes al balón). Afinado fino con el instante de los toques vistos en ambas cámaras. Resultado: `offset_s` de cada cámara.
2. **Calibración**: cada cámara se calibra por separado con las mismas referencias del campo (esquinas, líneas de 3 m, postes, cinta a 2,43 m). Como el sistema de coordenadas es el mismo, quedan alineadas sin más.
3. **Triangulación**: el balón detectado a la vez en dos cámaras da su posición 3D real. Se ajusta igualmente la parábola, pero ahora con medidas en las tres dimensiones. Alturas de contacto, velocidades y ángulos pasan de estimadas a medidas.
4. **Fusión**: si una cámara pierde el balón (oclusión), la otra lo sigue; las acciones se detectan en la vista donde se ven mejor.
5. **Interfaz**: selector de ángulo en el reproductor y cambio automático al mejor ángulo de cada acción. Las capas (trayectoria, contacto) se reproyectan en cualquier cámara porque se dibujan desde el modelo 3D.

## Motor (`engine/`) y app (`app/`)

El motor está descrito paso a paso en [03-motor.md](03-motor.md) y la app en [04-app.md](04-app.md). Hoy el modelo de datos implementado es el de una cámara: `match.json` guarda puntos y eventos con tiempos del vídeo y posiciones en metros del campo; las trayectorias 3D del balón solo existen para análisis finos de un punto.
