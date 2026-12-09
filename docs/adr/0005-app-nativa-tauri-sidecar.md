# 0005. App de escritorio con Tauri 2 y el motor Python como proceso aparte

- Estado: Propuesta
- Fecha: 2026-12-09

## Contexto

Hoy la app es web local: `engine/server.py` sirve `app/` (HTML, CSS y JS sin compilación) y el vídeo por rangos, y el análisis se lanza desde la terminal. Para que cualquiera la use hace falta una app instalable que configure el partido, lance el análisis en su GPU y muestre el resultado. El motor depende de PyTorch con CUDA (o ROCm, o Metal en Mac), que ocupa varios gigabytes y cambia según la tarjeta.

## Decisión (propuesta)

Una app de escritorio con **Tauri 2** que reutiliza tal cual la interfaz web de `app/` y lanza el motor Python como **proceso aparte** (*sidecar*), no congelado en un binario:

1. En el primer arranque, la app instala un entorno con `uv` (binario pequeño que se puede incluir) y elige la variante de PyTorch según la GPU detectada.
2. Cada paso del motor es un comando que escribe progreso en JSON por su salida estándar; la app lo muestra y permite pausar y reanudar (los pasos ya son reanudables).
3. El servidor de `server.py` desaparece en la app de escritorio: Tauri sirve `app/` y el vídeo con su protocolo propio.

## Alternativas consideradas

- **Seguir como web local**: no requiere nada nuevo y funciona ya; es el camino mientras no haya instalador, pero exige terminal y Python.
- **Motor congelado con PyInstaller dentro del instalador**: un binario por plataforma y por variante de GPU de 3–4 GB, frágil con CUDA y lento de publicar.
- **Electron**: la interfaz ya es web, pero el instalador pesa más y no aporta nada frente a Tauri para un proceso Python externo.
- **Reescribir el motor en Rust con ONNX Runtime**: elimina Python, pero obliga a reescribir el escaneo, la calibración y el ajuste 3D; solo tendría sentido cuando el motor esté estable.

## Consecuencias

- La interfaz web sigue siendo una sola para la versión local y la de escritorio.
- El primer arranque descarga PyTorch (2–3 GB): hay que avisar del tamaño y permitir elegir carpeta.
- Hay que definir el contrato de progreso de cada paso (JSON por línea) antes de empezar la app.
- Mismo enfoque que Glosa (Tauri 2), lo que permite compartir experiencia y piezas.
