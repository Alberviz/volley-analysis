# 0004. Identidad por seguimiento y firma de color aprendida

- Estado: Aceptada
- Fecha: 2026-12-09

## Contexto

Los jugadores seguidos se reconocían en cada fotograma por separado comparando las fracciones de color de torso y pantalón con una firma fija tomada de un solo fotograma, con un umbral. Con la luz, la distancia y el movimiento la firma real varía mucho: en el partido de prueba un jugador solo se reconocía en el 1 % de sus apariciones y su ropa se repartía entre dos grupos de color (camiseta marino que el detector ve a la vez como marino y negro).

## Decisión

1. En cada punto se siguen las personas entre fotogramas (asociación por solapamiento de cajas) y cada pista se describe con la media de sus fracciones de color.
2. Con todas las pistas de nuestro lado de la red del partido se agrupan los colores (k-medias, 8 grupos sembrados con las firmas iniciales de los jugadores). Cada jugador seguido se asigna al grupo más cercano a su firma (asignación húngara) y ese centro pasa a ser su firma aprendida para ese partido.
3. Una pista es de un jugador si su grupo más cercano es el suyo; si dos pistas simultáneas compiten por el mismo jugador, gana la más cercana.

## Alternativas consideradas

- Umbral más permisivo sobre la firma fija: sube el reconocimiento a costa de confundir compañeros de ropa parecida, porque no modela a los demás.
- Re-identificación con redes de apariencia (OSNet y similares): más robusta, pero añade un modelo pesado; queda como mejora si los grupos de color no bastan (por ejemplo, equipos con uniforme idéntico).

## Consecuencias

El reconocimiento sube de forma drástica sin tocar el escaneo. Funciona mientras los jugadores seguidos se distingan por la ropa de sus compañeros; con uniformes iguales hará falta otra señal (número, estatura, posición). La firma inicial sigue saliendo del flujo «elige tus jugadores» ([06-configuracion-asistida.md](../06-configuracion-asistida.md)).
