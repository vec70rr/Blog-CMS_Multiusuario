# Uso de IA generativa

La convocatoria permite el uso de IA si se declara. Regla de oro del curso: *si no puedes
explicarlo y modificarlo en vivo, no lo despliegues.*

## Herramientas y para qué se usaron

| Herramienta | Para qué | Alcance |
|---|---|---|
| Claude Code (Anthropic), modelo Claude Fable 5.2 | Generar la primera versión del código de los microservicios, los manifiestos de Kubernetes, Terraform, el guion de carga y los borradores de la documentación, a partir de la convocatoria y las prácticas del curso | Amplio: la base del repositorio se generó con esta herramienta el 12 de diciembre de 2026 |
| _(otras que use el equipo: ChatGPT, Copilot, etc.)_ | _(para qué)_ | _(alcance)_ |

## Qué hizo el equipo sobre lo generado

_(Llenar con lo que realmente se haga; ejemplos de lo que debe poder afirmarse antes de la demo.)_

- [ ] Leímos y entendimos cada archivo; cada integrante puede explicar los suyos (ver reparto en `PENDIENTES.md`).
- [ ] Desplegamos nosotros mismos en nuestra cuenta de Google Cloud y corregimos lo que falló.
- [ ] Verificamos las cifras de SLA en las páginas oficiales y las de costo en la calculadora.
- [ ] Ejecutamos la prueba de carga y el failover y registramos los resultados reales.
- [ ] Cambios hechos a mano por el equipo: _(lista con enlaces a commits)_.

## Lo que NO generó la IA

- Las mediciones (prueba de carga, tiempos de recuperación, costos reales): son datos
  obtenidos por el equipo en su propio despliegue.
- Las capturas de evidencia y las alertas de presupuesto de cada cuenta.
- Las decisiones finales: el equipo eligió tema, proveedor (Google Cloud) y lenguaje (Python/FastAPI).
