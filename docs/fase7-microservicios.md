# Fase 7 · Sistema en microservicios sobre Kubernetes con observabilidad

Rúbrica: sistema funcionando en Kubernetes con
observabilidad (25 puntos) y escalabilidad/resiliencia demostradas en vivo (15 puntos).

## 1. Arquitectura final

```mermaid
flowchart TB
    U[Usuarios] -->|HTTP 80 / HTTPS 443| LB[Balanceador de carga de Google]

    subgraph VPC["VPC blog-vpc · subred privada 10.10.0.0/20 · northamerica-south1"]
      subgraph GKE["Clúster GKE blog-gke · nodos privados en 2 zonas · autoescalado 2–4"]
        subgraph NSB["namespace blog"]
          GW["gateway ×2–4<br/>nginx + frontend"]
          AUTH["auth ×2–8"]
          POSTS["posts ×2–6"]
          MEDIA["media ×2–4"]
          PG1[("PostgreSQL primario")]
          PG2[("PostgreSQL réplica")]
        end
        subgraph NSO["namespace observability"]
          PROM[Prometheus]
          GRAF[Grafana]
        end
        OP["operador CloudNativePG"]
      end
      NAT[Cloud NAT]
    end

    LB --> GW
    GW --> AUTH & POSTS & MEDIA
    AUTH --> PG1
    POSTS -->|escribe| PG1
    POSTS -->|lee| PG2
    PG1 -. replicación .-> PG2
    OP -. vigila y promueve .-> PG1 & PG2
    PROM -. /metrics .-> AUTH & POSTS & MEDIA
    GRAF --> PROM
    MEDIA -->|Workload Identity| GCS[("Cloud Storage<br/>bucket privado")]
    SM[Secret Manager] -. clave JWT .-> NSB
    AR[Artifact Registry] -. imágenes .-> GKE
```

## 2. Microservicios

| Servicio | Responsabilidad única | Datos propios | Depende de |
|---|---|---|---|
| gateway | Entrada: enruta, limita peticiones, TLS, sirve el frontend | — | auth, posts, media |
| auth | Identidad: usuarios, contraseñas, emitir JWT | esquema `auth` | PostgreSQL |
| posts | Contenido: publicaciones y comentarios | esquema `posts` (particionado) | PostgreSQL |
| media | Imágenes | objetos del bucket | Cloud Storage |

Decisiones de diseño:

- **Los servicios no se llaman entre sí.** posts y media validan el JWT localmente con la
  clave compartida, sin preguntarle a auth. Si auth se cae, quien ya inició sesión puede
  seguir leyendo y publicando hasta que venza su token (aislamiento de fallas).
- **Sin estado en memoria**: cualquier réplica atiende cualquier petición.
- **Cada servicio falla por separado**: si media o Cloud Storage fallan, el blog se sigue
  leyendo (solo no cargan las imágenes).
- El nombre del autor se copia en cada publicación para no consultar a auth al listar.

## 3. Objetos de Kubernetes

| Objeto | Para qué | Archivo |
|---|---|---|
| Deployment + Service (×4) | Réplicas y descubrimiento por nombre DNS | `k8s/base/{auth,posts,media,gateway}.yaml` |
| Cluster (CloudNativePG) | PostgreSQL primario + réplica con failover | `k8s/base/db.yaml` |
| HorizontalPodAutoscaler (×4) | Elasticidad por CPU | `k8s/base/autoscaling.yaml` |
| PodDisruptionBudget (×4) | Siempre queda una réplica en mantenimientos | `k8s/base/autoscaling.yaml` |
| NetworkPolicy (×4) | Segmentación de red | `k8s/base/networkpolicies.yaml` |
| ConfigMap / Secret | Configuración y secretos fuera de la imagen | `namespace.yaml`, `scripts/gke-secrets.sh` |
| Sondas startup / readiness / liveness | Reinicio automático y tráfico solo a pods listos | cada Deployment |
| Kustomize base + overlays | Mismos manifiestos en local (kind) y en GKE | `k8s/overlays/` |

## 4. Observabilidad

**Métricas.** Cada servicio expone `/metrics` (biblioteca `prometheus-fastapi-instrumentator`):
contador `http_requests_total{handler,method,status}` e histograma
`http_request_duration_seconds`. Prometheus descubre los pods por anotación.

**Tablero de Grafana** (`k8s/observability/dashboards/blog.json`), organizado por las cuatro
señales doradas:

| Señal | Panel |
|---|---|
| Errores | Disponibilidad contra el SLO de 99.5 %; 5xx por segundo por servicio |
| Latencia | p95 global y por servicio; % de peticiones < 500 ms contra el SLO de 95 % |
| Tráfico | Peticiones por segundo por servicio |
| Saturación | Réplicas vivas por servicio (se ve el autoescalado y la caída de un pod) |

**Alertas** (reglas de Prometheus): `DisponibilidadBajoSLO`, `LatenciaBajoSLO`,
`ServicioSinReplicas`.

**Registros.** Los contenedores escriben a la salida estándar; en GKE llegan a Cloud Logging
(`kubectl -n blog logs deploy/posts` o *Logs Explorer*).

**Monitor externo.** No se implementó: la verificación desde fuera del clúster se hizo con k6
y con la sonda de failover, ambas lanzadas desde fuera de Google Cloud contra la IP pública.

**Lo observado.** Prometheus raspó las 13 réplicas de los servicios (`job="blog"`); en las
gráficas se ven el tráfico subir hasta ~300 peticiones/s en posts, el p95 de auth saturarse en
la prueba 1 y bajar tras el ajuste, y las réplicas vivas pasar de 2 a 5–6 por servicio
(`evidencias/proyecto/F7_prometheus_*.png`). Hallazgo: Prometheus no tiene volumen
persistente; al vaciar su nodo se reprogramó y **perdió el historial** anterior. Mejora:
montarle un PVC o enviar las métricas a Google Cloud Managed Service for Prometheus.

```bash
kubectl -n observability port-forward svc/grafana 3000:3000       # http://localhost:3000 (usuario admin)
kubectl -n observability port-forward svc/prometheus 9090:9090    # http://localhost:9090/alerts
```

## 5. Resiliencia: qué pasa cuando algo falla

| Falla | Qué hace el sistema | Impacto esperado |
|---|---|---|
| Muere un pod de un servicio | El Service deja de enviarle tráfico; el Deployment crea otro | Ninguno o algunos errores durante 1–2 s |
| Muere el primario de PostgreSQL | El operador promueve la réplica; las lecturas siguen | Escrituras fallan unos segundos (503) |
| Muere la réplica de PostgreSQL | Las lecturas caen al primario | Una lectura lenta (≤ 2 s), luego normal |
| Se apaga un nodo | Los pods se recrean en los otros nodos; GKE repone el nodo | Capacidad reducida durante 1–3 min |
| Sube el tráfico | HPA agrega pods; el clúster agrega nodos | Latencia más alta mientras escala |
| Falla Cloud Storage | Solo fallan las imágenes (503) | El texto del blog sigue disponible |

### Resultados medidos

Medición en GKE: mientras se provocaba cada falla, una sonda externa hacía una lectura
(`GET /api/posts`) cada 0.5 s y una escritura (`POST /api/posts`) cada 1 s con tiempo de
espera de 3 s. La salida de la sonda, línea por línea, está en `F7_failover_*_sonda.txt`.

| Prueba | Tiempo de recuperación | Peticiones fallidas | Evidencia (`evidencias/proyecto/`) |
|---|---|---|---|
| Eliminar un pod de posts | Réplica nueva lista en 9.4 s | **0 de 179** | `F7_failover_pod.png` |
| Eliminar el primario de PostgreSQL | Réplica promovida a primario en 2.6 s; la instancia anterior volvió como réplica a los 23.6 s | **1 escritura de 88** (ventana de ~3 s); 0 lecturas de 157 | `F7_failover_db.png` |
| Vaciar un nodo (`kubectl drain`) | Drain en 34 s; pods pendientes hasta que el autoescalador creó un nodo nuevo en la misma zona (~2.5 min en total) | **1 lectura de 148**; 0 escrituras de 120 | `F7_failover_nodo.png` |
| Prueba de carga con autoescalado | HPA de 2 a 5–8 réplicas; nodos de 2 a 4 tras el ajuste de auth | 12 de 81 438 y 12 de 102 902 (0.01 %) | `F4_k6_prueba1.png`, `F4_k6_prueba2.png` |

Los resultados coinciden con el impacto esperado de la tabla anterior: la falla de un pod es
invisible para el usuario, el failover de la base solo afecta a las escrituras unos segundos
y la pérdida de un nodo se absorbe con las réplicas repartidas en dos zonas y los PDB.

## 6. Reproducibilidad

Todo el sistema se crea con dos comandos (`terraform apply` y `scripts/gke-deploy.sh`) y se
destruye con uno (`terraform destroy`). Pasos exactos en el [README](../README.md).
