# 0006. Revisiones con el agente del propio usuario a través de ACP

- Estado: Propuesta
- Fecha: 2026-12-09

## Contexto

El motor es determinista salvo en dos revisiones donde mirar unas pocas imágenes ahorra mucho trabajo: la hoja del marcador de cada set (detectar cambios duplicados o perdidos) y la hoja de los puntos dudosos (por ejemplo, dos pistas compitiendo por el mismo jugador). La IA solo mira esas hojas y escribe correcciones en JSON (`score_fix.json`). El usuario ya tiene su agente (Claude Code, Codex, Gemini CLI / Antigravity) y su suscripción; la app no debe pedir claves de API ni gastar por su cuenta.

## Decisión (propuesta)

La app actúa como cliente del **Agent Client Protocol (ACP)**: arranca el agente que el usuario elija como proceso por stdio, le pasa la hoja de imágenes y el esquema JSON de la corrección, y recibe la respuesta estructurada. Las peticiones de permiso del agente se resuelven por protocolo: solo lectura de la hoja y escritura del único archivo de corrección; todo lo demás se deniega.

Datos conocidos a 2026-12-09, por verificar antes de implementar: Antigravity arranca un servidor ACP con `agy acp` (comprobado en Glosa el 5 dic); Claude Code y Codex se conectan con adaptadores ACP (los de Zed); Gemini CLI tiene modo ACP. El mismo planteamiento está en Glosa (`docs/diseno-v0.3-motores-modelos-y-uso.md`, §7).

## Alternativas consideradas

- **Llamar a la API de un proveedor con clave propia**: obliga al usuario a tener otra cuenta y a pagar por uso.
- **Lanzar cada CLI con su formato (`claude -p`, `codex exec`, `agy -p`)**: funciona, pero hay un adaptador por agente y los permisos dependen de banderas de cada uno.
- **Sin IA**: siempre disponible como camino manual: la app enseña la hoja y el usuario corrige con clics. Es el modo por defecto si no hay agente.

## Consecuencias

- Coste mínimo: una imagen por set y una por punto dudoso, del orden de miles de tokens por partido.
- La revisión manual y la del agente escriben el mismo JSON, así que el resto del motor no cambia.
- Hay que verificar los adaptadores ACP de cada agente y fijar un conjunto de pruebas con hojas reales antes de recomendar uno.
