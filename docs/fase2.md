# Fase 2 · SLA y SLOs del sistema

Entrega oficial: martes 29 de septiembre de 2026 (cierre del 1er parcial).

El entregable central de esta fase es **[slo.md](slo.md)**: los tres SLOs del Blog CMS con su
SLI, ventana, objetivo, presupuesto de error, alertas y política.

| Qué | Dónde |
|---|---|
| SLIs, SLOs, presupuesto de error, política, OpenSLO y cláusula de SLA | [slo.md](slo.md) |
| Análisis de los SLA reales del proveedor, disponibilidad compuesta y preguntas | [Práctica 2](../practicas/P02/README.md) |
| Cadena de dependencias (qué va en serie y qué en paralelo) | [arquitectura/dependencias.md](arquitectura/dependencias.md) |
| Cómo se miden: reglas y alertas de Prometheus | [`k8s/observability/prometheus.yaml`](../k8s/observability/prometheus.yaml) |
| Umbrales de la prueba de carga (los mismos SLOs) | [`loadtest/blog.js`](../loadtest/blog.js) |

## Resumen

| SLO | Objetivo (30 días) | Presupuesto de error |
|---|---|---|
| Disponibilidad de la API | 99.5 % de las peticiones sin error 5xx | 216 min |
| Latencia de la API | 95 % de las peticiones en menos de 500 ms | 5 % de las peticiones |
| Publicaciones creadas con éxito | 99 % | 1 % de las publicaciones |

- Techo de la infraestructura (SLA de Google Cloud, consultados el 14/12/2026): **99.88 %** con
  nodos en dos zonas, 99.79 % con un solo nodo.
- SLA que ofreceríamos a un cliente: **99.0 %** mensual, menos exigente que el SLO interno.
- Cumplimiento medido: pendiente del despliegue; se reporta en [reporte-final.md](reporte-final.md).
