# Fase 7 · Sistema en microservicios sobre Kubernetes con observabilidad

Demo oficial: martes 8 de diciembre de 2026. Rúbrica: sistema funcionando en Kubernetes con
observabilidad (25 puntos) y escalabilidad/resiliencia demostradas en vivo (15 puntos).

## 1. Arquitectura final

```mermaid
flowchart TB
    U[Usuarios] -->|HTTP 80 / HTTPS 443| LB[Balanceador de carga de Google]

    subgraph VPC["VPC blog-vpc · subred privada 10.10.0.0/20 · northamerica-south1"]
      subgraph GKE["Clúster GKE blog-gke · nodos privados en 2 zonas · autoescalado 2–4"]
        subgraph NSB["namespace blog"]
          GW["gateway ×2–4<br/>nginx + frontend"]
          AUTH["auth ×2–5"]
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

**Monitor externo.** UptimeRobot cada 5 minutos sobre la IP pública (primer SLI real).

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

PENDIENTE: llenar durante el ensayo de la demo (ver [guion-demo.md](guion-demo.md)).

| Prueba | Tiempo de recuperación | Peticiones fallidas | Evidencia |
|---|---|---|---|
| Eliminar un pod de posts | PENDIENTE | PENDIENTE | `evidencias/F7_pod.png` |
| Eliminar el primario de PostgreSQL | PENDIENTE | PENDIENTE | `evidencias/F7_db.png` |
| Vaciar un nodo | PENDIENTE | PENDIENTE | `evidencias/F7_nodo.png` |
| Prueba de carga con autoescalado | PENDIENTE | PENDIENTE | `evidencias/F7_k6.png` |

## 6. Reproducibilidad

Todo el sistema se crea con dos comandos (`terraform apply` y `scripts/gke-deploy.sh`) y se
destruye con uno (`terraform destroy`). Pasos exactos en el [README](../README.md).
