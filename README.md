# Blog CMS multiusuario con imágenes en almacenamiento de objetos

Proyecto integrador · Sistemas Distribuidos 7CV1 · ESCOM-IPN · Semestre 27/1 · Tema 8

Blog donde varios autores se registran, publican textos con imagen de portada y comentan.
El sistema corre como **microservicios sobre Kubernetes (GKE, Google Cloud)**, guarda las
imágenes en **Cloud Storage** y los datos en **PostgreSQL particionado y replicado**.

| Integrante | Usuario de GitHub | Responsable de |
|---|---|---|
| Hernández Ramírez Lizandro | `vec70rr` | _(por acordar; reparto sugerido en docs/PENDIENTES.md)_ |
| González Tetuán Héctor David | `Another_Player` | |
| Hernández Vargas Uriel Yair | `3nd3r-64` | |

## Arquitectura en una mirada

```mermaid
flowchart LR
    U[Usuario] -->|HTTPS| LB[Balanceador de carga de Google]
    subgraph GKE["Clúster GKE · nodos privados en 2 zonas"]
        LB --> GW[gateway<br/>nginx + frontend]
        GW --> AUTH[auth-service]
        GW --> POSTS[posts-service]
        GW --> MEDIA[media-service]
        AUTH --> RW[(PostgreSQL primario)]
        POSTS -->|escrituras| RW
        POSTS -->|lecturas| RO[(PostgreSQL réplica)]
        RW -. replicación .-> RO
        PROM[Prometheus] -. métricas .-> AUTH & POSTS & MEDIA
        GRAF[Grafana] --> PROM
    end
    MEDIA -->|Workload Identity| GCS[(Cloud Storage<br/>bucket privado)]
```

| Componente | Tecnología | Carpeta |
|---|---|---|
| auth-service | Python 3.12 + FastAPI, JWT, bcrypt | `services/auth` |
| posts-service | Python 3.12 + FastAPI, PostgreSQL particionado | `services/posts` |
| media-service | Python 3.12 + FastAPI, Cloud Storage | `services/media` |
| gateway | nginx (enrutamiento, límites, TLS) + frontend HTML/JS | `services/gateway` |
| Base de datos | PostgreSQL 16+ con operador CloudNativePG (primario + réplica) | `k8s/base/db.yaml` |
| Orquestación | Kubernetes: Deployments, HPA, PDB, NetworkPolicy | `k8s/` |
| Observabilidad | Prometheus + Grafana | `k8s/observability` |
| Infraestructura | Terraform (VPC, GKE, bucket, IAM, Secret Manager) | `infra/terraform` |
| Prueba de carga | k6 | `loadtest/` |

Documentación por fase en [`docs/`](docs/README.md) · bitácora en [`bitacora/`](bitacora/) ·
evidencias del despliegue en GKE en [`evidencias/proyecto/`](evidencias/proyecto/README.md).

## Resultados medidos en GKE

| Prueba | Resultado |
|---|---|
| Carga k6, 8 min, hasta 120 usuarios virtuales | 102 902 peticiones (214/s), 0.01 % de fallas, p95 460 ms: cumple los tres SLOs |
| Autoescalado | HPA: auth 2→8, posts 2→6, gateway 2→4 réplicas; nodos 2→4 |
| Matar un pod de posts | 0 peticiones fallidas; réplica repuesta en 9.4 s |
| Matar el primario de PostgreSQL | Réplica promovida en 2.6 s; 1 escritura fallida en ~3 s |
| Vaciar un nodo | 1 lectura fallida de 268; GKE creó un nodo nuevo |
| Costo de la sesión completa (≈ 1 h de clúster) | ≈ 0.4 USD del crédito de prueba; 0 MXN reales |

Detalle en [`docs/reporte-final.md`](docs/reporte-final.md).

## 1. Ejecutar en tu computadora (Docker Compose)

Requisito: Docker Desktop.

```powershell
copy env.example .env      # edita .env y cambia las contraseñas (en Linux/macOS: cp env.example .env)
docker compose up --build
```

El usuario `admin` solo se puede registrar con la contraseña `ADMIN_PASSWORD` de `.env`.

Abre <http://localhost:8080>. Documentación interactiva de la API (OpenAPI/Swagger):
`/api/auth/docs`, `/api/posts/docs`, `/api/media/docs`.

Para apagar y borrar datos: `docker compose down -v`.

## 2. Ejecutar en Kubernetes local (kind)

Requisitos: Docker Desktop, [kind](https://kind.sigs.k8s.io/), kubectl y helm
(`winget install Kubernetes.kind Kubernetes.kubectl Helm.Helm`).

```powershell
.\scripts\local-kind.ps1     # Windows
```

```bash
./scripts/local-kind.sh      # Linux o macOS
```

El script crea un clúster de 3 nodos, construye las imágenes, instala el operador de
PostgreSQL, metrics-server, la aplicación y la observabilidad. Al terminar: <http://localhost:8080>.

```powershell
kubectl -n blog get pods -o wide                                   # ver réplicas y en qué nodo están
kubectl -n blog get hpa                                            # autoescalado
kubectl -n observability port-forward svc/grafana 3000:3000        # tablero: http://localhost:3000
kind delete cluster --name blog                                    # borrar todo
```

## 3. Desplegar en Google Cloud (GKE)

Todo se hace desde **Cloud Shell** (ya trae gcloud, terraform, docker, kubectl y helm).
Antes: cuenta con crédito y alerta de presupuesto activa ([guía](docs/guia-cuenta-gcp.md)).

```bash
git clone <URL-del-repositorio> && cd <carpeta>
gcloud config set project TU_ID_DE_PROYECTO

# 3.1 Infraestructura (≈ 10-15 min)
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars    # edita project_id, team_developers y admin_cidrs (tu IPv4: curl -4 -s ifconfig.me)
terraform init
terraform apply
cd ../..

# 3.2 Aplicación (≈ 10 min)
./scripts/gke-deploy.sh

# 3.3 Dirección pública
kubectl -n blog get service gateway             # columna EXTERNAL-IP
```

Abre `http://EXTERNAL-IP` o `https://EXTERNAL-IP` (certificado autofirmado: el navegador avisa).

### Prueba de carga y failover

```bash
# Terminal 1: carga (8 min). Los umbrales son los SLOs de docs/slo.md.
# Las mediciones del reporte usaron PEAK_VUS=120 (por defecto: 60).
docker run --rm -i -e BASE_URL=http://EXTERNAL-IP -e PEAK_VUS=120 grafana/k6 run - < loadtest/blog.js

# Terminal 2: ver el autoescalado mientras corre la carga
kubectl -n blog get hpa -w

# Failover (ver docs/guion-demo.md)
./scripts/demo-failover.sh watch http://EXTERNAL-IP    # sondeo continuo
./scripts/demo-failover.sh pod                         # matar un pod
./scripts/demo-failover.sh db                          # matar el primario de PostgreSQL
./scripts/demo-failover.sh node                        # vaciar un nodo
```

### Apagar para no gastar crédito

```bash
kubectl delete namespace blog observability cnpg-system   # libera el balanceador y los discos
cd infra/terraform && terraform destroy
```

El clúster cuesta dinero mientras exista aunque nadie lo use (nodos, balanceador, NAT).
Créalo para probar y para la demo, y destrúyelo al terminar. Ver [costos](docs/costos.md).

## Seguridad: reglas del repositorio

- Nunca se suben `.env`, `terraform.tfvars`, llaves `.pem/.key` ni JSON de credenciales (`.gitignore` los bloquea).
- No se usan llaves de cuentas de servicio: media-service se autentica con Workload Identity.
- Las capturas de pantalla no deben mostrar tokens, contraseñas ni datos de tarjeta.

## Uso de IA

Declarado en [docs/uso-de-ia.md](docs/uso-de-ia.md).
