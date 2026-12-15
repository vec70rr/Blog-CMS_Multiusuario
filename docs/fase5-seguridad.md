# Fase 5 · Seguridad

Checkpoint oficial: jueves 19 de noviembre de 2026. Rúbrica: IAM de menor privilegio, red
segmentada, cifrado y secretos gestionados, con evidencia de hardening (15 puntos).

Cada control indica **dónde está en el repositorio** y **cómo se comprueba**. Las capturas
van en `evidencias/F5_*.png` (PENDIENTE hasta desplegar).

## 1. IAM de menor privilegio

| Identidad | Tipo | Permisos | Por qué solo esos | Dónde |
|---|---|---|---|---|
| `blog-media` | Cuenta de servicio de Google | `roles/storage.objectAdmin` **solo sobre el bucket de imágenes** | Es el único componente que toca Cloud Storage | `infra/terraform/main.tf` |
| `blog-gke-nodes` | Cuenta de servicio de los nodos | Escribir logs y métricas, leer imágenes del registro | Sustituye a la cuenta por defecto de Compute Engine, que es Editor del proyecto | `infra/terraform/main.tf` |
| Integrantes no dueños | Usuarios | `container.developer`, `artifactregistry.writer`, visores de logs y métricas | Pueden desplegar y observar, no borrar el clúster ni tocar la facturación | variable `team_developers` |
| `auth`, `posts`, `media`, `gateway` | ServiceAccount de Kubernetes | Ninguno; sin token montado (`automountServiceAccountToken: false`) | Los pods no necesitan hablar con la API de Kubernetes | `k8s/base/*.yaml` |
| `prometheus` | ServiceAccount de Kubernetes | `get/list/watch` de pods **solo en el namespace blog** | Descubrir qué pods medir | `k8s/observability/prometheus.yaml` |

**Sin llaves descargadas.** media-service se autentica con **Workload Identity**: la
ServiceAccount `blog/media` de Kubernetes se enlaza con `blog-media` de Google. No existe
ningún archivo JSON de credenciales que se pueda filtrar al repositorio.

Comprobación:

```bash
gcloud storage buckets get-iam-policy gs://$PROJECT_ID-blog-media      # solo blog-media
gcloud projects get-iam-policy $PROJECT_ID --flatten="bindings[].members" \
  --filter="bindings.members:blog-gke-nodes" --format="table(bindings.role)"
gcloud iam service-accounts keys list --iam-account=blog-media@$PROJECT_ID.iam.gserviceaccount.com   # sin llaves de usuario
gcloud storage ls gs://$PROJECT_ID-blog-media --project $PROJECT_ID     # desde una cuenta de desarrollador: acceso denegado
```

## 2. Red segmentada

**En la nube (VPC, Terraform):**

- VPC propia `blog-vpc` con una subred para nodos y rangos separados para pods y servicios.
- **Nodos privados:** ninguna VM tiene IP pública; no hay regla de SSH desde internet.
- Salida a internet solo por **Cloud NAT** (descargar imágenes); nada entra por ahí.
- Único punto de entrada: el balanceador, hacia el gateway.
- El acceso a `kubectl` se puede limitar a las IPs del equipo (`admin_cidrs`).

**Dentro del clúster (NetworkPolicy, `k8s/base/networkpolicies.yaml`):**

```mermaid
flowchart LR
    I[Internet] -->|8080 / 8443| GW[gateway]
    GW -->|8000| B[auth · posts · media]
    B -->|5432| DB[(PostgreSQL)]
    PR[Prometheus] -. 8000 .-> B
    I x--x B
    I x--x DB
    GW x--x DB
```

- Regla base **denegar todo** el tráfico de entrada del namespace.
- gateway: acepta de cualquier origen. Microservicios: solo del gateway y de Prometheus.
- PostgreSQL: solo de pods con etiqueta `db-access` (auth y posts), de su réplica y del operador.
- GKE con **Dataplane V2** hace cumplir estas políticas.

Comprobación (deben fallar por tiempo de espera):

```bash
# El gateway NO puede hablar con la base de datos:
kubectl -n blog exec deploy/gateway -- sh -c "nc -zv -w 3 blog-db-rw 5432"
# Un pod cualquiera NO puede saltarse al gateway:
kubectl -n blog run prueba --rm -it --restart=Never --image=busybox -- wget -qO- -T 3 http://posts:8000/api/posts
```

## 3. Cifrado

| Dónde | Cómo |
|---|---|
| En tránsito, usuario → sistema | HTTPS en el gateway (TLS 1.2/1.3). Certificado autofirmado por no tener dominio; con dominio se sustituye por uno administrado |
| En tránsito, servicios → Cloud Storage y Secret Manager | TLS (lo imponen las APIs de Google) |
| En reposo, imágenes | Cloud Storage cifra todos los objetos por defecto (AES-256) |
| En reposo, base de datos y nodos | Los discos persistentes de Google se cifran por defecto |
| Contraseñas de usuarios | Hash **bcrypt** con sal; nunca se guardan ni se registran en claro |
| Sesiones | JWT firmado HS256, vigencia de 1 hora |

Límite reconocido: el tráfico **entre pods** dentro del clúster va sin TLS (viaja por la red
privada y está restringido por las NetworkPolicy). El paso siguiente sería una malla de
servicios con mTLS.

## 4. Secretos gestionados

| Secreto | Dónde vive | Cómo llega al pod |
|---|---|---|
| Clave de firma JWT | **Google Secret Manager** (`blog-jwt-secret`), generada con `openssl rand` | `scripts/gke-secrets.sh` la copia a un Secret de Kubernetes; el pod la recibe como variable de entorno |
| Usuario y contraseña de PostgreSQL | Secret `blog-db-app`, generado por el operador | Variables de entorno desde el Secret |
| Certificado TLS | Secret `gateway-tls` | Volumen de solo lectura |
| Contraseña de Grafana | Secret `grafana-admin`, aleatoria | Variable de entorno |
| Contraseña inicial del admin del blog | Secret `blog-admin`, aleatoria. El nombre `admin` solo se puede registrar con ella (403 en otro caso) | Variable de entorno |

- **Ningún secreto está en Git:** `.gitignore` bloquea `.env`, `terraform.tfvars`, `*.pem`,
  `*.key` y JSON de credenciales; el valor del JWT tampoco queda en el estado de Terraform.
- Rotación del JWT: agregar una versión nueva en Secret Manager, volver a ejecutar
  `gke-secrets.sh` y reiniciar los despliegues (`kubectl -n blog rollout restart deploy`).

## 5. Hardening de contenedores y de la aplicación

| Control | Evidencia |
|---|---|
| Contenedores sin root (`runAsNonRoot`, UID 10001 / 101) | `kubectl -n blog exec deploy/auth -- id` |
| Sistema de archivos de solo lectura, sin capacidades de Linux, sin escalada de privilegios | `securityContext` en `k8s/base/*.yaml` |
| Perfil seccomp `RuntimeDefault`; namespace con Pod Security Standards | `k8s/base/namespace.yaml` |
| Límites de CPU y memoria en todos los contenedores | `resources` en los manifiestos |
| Nodos con arranque seguro (Shielded VMs) y reparación automática | `infra/terraform/main.tf` |
| Bucket privado: acceso público **prohibido** y acceso uniforme | `public_access_prevention = "enforced"` |
| Validación de entradas (longitudes, patrones, UUID) | Modelos Pydantic de cada servicio |
| Imágenes: se verifica el tipo real por sus primeros bytes y el tamaño máximo (5 MB) | `detect_image_type()` en media-service |
| Consultas SQL parametrizadas (sin concatenar texto del usuario) | `%s` en todas las consultas |
| Autorización por dueño o rol admin al editar y borrar | `get_post_for_update()` |
| Límite de peticiones por IP en login y registro (10/s) | `limit_req` en `services/gateway/nginx` |
| Cabeceras de seguridad y política de contenido en el frontend; el frontend no usa `innerHTML` | `routes.inc`, `app.js` |

## 6. Riesgos conocidos y mejoras

- El certificado es autofirmado → con dominio: certificado administrado.
- Los tres servicios comparten el usuario de PostgreSQL → un rol por servicio con permisos
  solo sobre su esquema.
- El JWT usa un secreto compartido (HS256) → firma asimétrica (RS256) para que solo auth pueda emitir.
- El token se guarda en `localStorage` → cookie `HttpOnly` para reducir el impacto de un XSS.
- Sin escaneo automático de vulnerabilidades en las imágenes → activar el análisis de Artifact Registry.
