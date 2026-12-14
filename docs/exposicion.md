# Exposición final (12 minutos + preguntas individuales)

Fecha oficial: jueves 10 de diciembre de 2026. Vale 10 puntos y las preguntas individuales
pueden ajustar la calificación de cada integrante: los tres deben poder responder de todo,
no solo de su parte.

## Estructura sugerida (≈ 10 diapositivas)

| # | Min | Diapositiva | Quién | Idea que debe quedar |
|---|---|---|---|---|
| 1 | 0:30 | Título, equipo, tema 8 | 1 | — |
| 2 | 1:00 | Problema y usuarios | 1 | Un blog en un servidor es un punto único de falla |
| 3 | 1:30 | Arquitectura final (diagrama) | 1 | 4 microservicios, GKE, PostgreSQL replicado, Cloud Storage |
| 4 | 1:30 | F1: por qué Google Cloud y cada modelo de servicio | 2 | CaaS para cómputo, objetos para imágenes; lo que descartamos y por qué |
| 5 | 1:30 | F2: SLOs y de dónde salen | 3 | Compuesto 99.88 % → SLO 99.5 % → SLA 99.0 %; presupuesto de 216 min |
| 6 | 1:30 | F3–F4: partición, réplica, balanceo, autoescalado | 3 | Hash por autor; leer de la réplica; HPA |
| 7 | 1:30 | F5: seguridad por capas | 2 | Menor privilegio, red segmentada, sin secretos en Git |
| 8 | 1:30 | Resultados medidos: carga y failover | 3 | Números reales contra los SLOs |
| 9 | 1:00 | Costos reales vs. estimados | 2 | El cómputo domina; destruir el clúster es el mayor ahorro |
| 10 | 0:30 | Conclusiones, uso de IA y contribución | 1 | Qué aprendimos y qué haríamos distinto |

Consejos: una idea por diapositiva; números medidos, no adjetivos; el diagrama de
arquitectura debe estar visible al contestar preguntas.

## Preguntas individuales: lo que cada quien debe dominar

**Todos**
- Explicar el recorrido de una petición: navegador → balanceador → gateway → servicio → base u objetos.
- Diferencia entre SLI, SLO y SLA, y qué es el presupuesto de error.
- Qué pasa si muere un pod, el primario de la base o un nodo.
- Qué modelo de servicio es cada pieza (CaaS, almacenamiento de objetos, etc.).

**Servicios y API**
- Cómo se valida el JWT y por qué posts no llama a auth.
- Por qué bcrypt y no guardar la contraseña cifrada o con SHA-256.
- Cómo se evita subir un archivo que no es imagen.
- Qué devuelve la API ante cada error (401, 403, 404, 422, 503).

**Infraestructura y seguridad**
- Qué crea cada recurso de Terraform y qué pasa con `terraform destroy`.
- Qué es Workload Identity y qué riesgo evita.
- Por qué los nodos no tienen IP pública y cómo salen a internet.
- Qué bloquea cada NetworkPolicy.

**Kubernetes, observabilidad y pruebas**
- Diferencia entre Deployment, Service, HPA y PodDisruptionBudget.
- Diferencia entre las sondas startup, readiness y liveness.
- Cómo decide el HPA cuándo escalar (60 % de qué).
- Cómo se calcula cada panel de Grafana y cada umbral de k6.

## «Modifíquenlo en vivo»: cambios pequeños para ensayar

| Cambio | Dónde | Cómo aplicarlo |
|---|---|---|
| Subir el máximo de réplicas de posts | `k8s/base/autoscaling.yaml` | `kubectl apply -k k8s/overlays/gke` (con el `sed` del script) o `kubectl -n blog patch hpa posts ...` |
| Escalar a mano | — | `kubectl -n blog scale deploy/media --replicas=3` |
| Cambiar el tamaño máximo de imagen | agregar `MEDIA_MAX_BYTES` (en bytes) al ConfigMap `blog-config` | `kubectl -n blog edit configmap blog-config` y `rollout restart deploy/media` |
| Cambiar la vigencia del token | `JWT_TTL_SECONDS` en el ConfigMap | igual, reiniciando auth |
| Agregar un campo o endpoint | `services/posts/app/main.py` | reconstruir con `./scripts/gke-deploy.sh` |
| Cambiar el texto del frontend | `services/gateway/web/index.html` | reconstruir gateway |

## Coevaluación

Preparar con honestidad qué hizo cada quien; debe coincidir con la tabla de contribución del
reporte y con el historial de commits.
