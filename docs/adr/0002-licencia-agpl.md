# 0002. Licencia AGPL-3.0

- Estado: Aceptada
- Fecha: 2026-12-09

## Contexto

El motor usa Ultralytics YOLO y el modelo de acciones de VolleyVision, ambos con licencia AGPL-3.0. Cualquier distribución del motor, también como servicio en red, tiene que respetarla.

## Decisión

Todo el proyecto se publica con AGPL-3.0-or-later. Las fuentes Barlow y Barlow Condensed que van en `app/fonts/` y `assets/fonts/` conservan su licencia SIL Open Font License 1.1.

## Alternativas consideradas

- MIT o Apache para la app y AGPL solo para el motor: complica la distribución conjunta y no aporta nada mientras ambos viajen juntos.
- Sustituir YOLO por un detector con licencia permisiva: posible en el futuro, pero hoy no hay uno equivalente en pose y seguimiento.

## Consecuencias

Quien modifique el proyecto y lo ofrezca como servicio tiene que publicar sus cambios. El uso local, que es el previsto, no tiene ninguna restricción práctica.
