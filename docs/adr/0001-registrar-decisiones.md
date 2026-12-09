# 0001. Registrar las decisiones de arquitectura

- Estado: Aceptada
- Fecha: 2026-12-09

## Contexto

El proyecto lo desarrollan personas y agentes de IA en sesiones cortas. Sin un registro, cada sesión vuelve a discutir lo ya decidido o deshace decisiones sin saber por qué se tomaron.

## Decisión

Las decisiones de arquitectura se escriben como ADR en `docs/adr/`, numeradas, con contexto, decisión, alternativas y consecuencias.

## Alternativas consideradas

- Decisiones en el historial de git o en issues: se pierden y no se leen antes de cambiar algo.

## Consecuencias

Antes de cambiar una pieza estructural hay que leer su ADR; para cambiarla se escribe otro que la sustituye.
