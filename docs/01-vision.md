# Visión

## Para quién

Jugadores y entrenadores de voleibol amateur que graban sus partidos con un móvil o una cámara fija y quieren saber qué hicieron: cuántas veces atacaron, cómo saltaron, qué puntos cerraron, y volver a ver solo sus jugadas sin buscar a mano en una hora de vídeo.

## Qué problema resuelve

Las herramientas profesionales (DataVolley, Balltime, Hudl) piden etiquetar a mano, subir el vídeo a la nube o pagar una suscripción. Volley Analysis lo hace en tu ordenador, con modelos abiertos y una sola cámara.

## Principios

1. **Local.** El vídeo y los datos no salen del ordenador. Sin cuentas ni servidores.
2. **Una cámara basta.** El sistema se calibra con las líneas del campo y funciona con cámaras que se mueven un poco. Varias cámaras son una mejora, no un requisito ([02-arquitectura.md](02-arquitectura.md)).
3. **Precisión antes que cantidad.** Un dato que no se puede medir bien no se muestra o se marca como «sin medir». La app nunca rellena huecos inventando.
4. **La IA cuesta poco.** El trabajo pesado lo hace la GPU con reglas deterministas; el agente de IA del usuario solo revisa hojas pequeñas de recortes cuando hace falta criterio ([ADR 0006](adr/0006-agente-del-usuario-por-acp.md)).
5. **Documentado.** Cada decisión de diseño o de arquitectura queda escrita ([adr/](adr/README.md)).
