# Fase 5 · Seguridad

Rúbrica: IAM de menor privilegio, red segmentada, cifrado y secretos gestionados, con
evidencia de hardening (15 puntos).

Cada control indica **dónde está en el repositorio** y **cómo se comprueba**. Las capturas
del despliegue en GKE están en `evidencias/proyecto/F5_*.png`; junto a cada captura de terminal
hay un `.txt` con la salida completa del comando.

## 0. Resultado de las comprobaciones en GKE

| Control | Resultado observado | Evidencia |
|---|---|---|
| IAM del proyecto | Solo el dueño y `blog-gke-nodes` (5 roles de escritura de logs/métricas y lectura de imágenes) | `F5_iam_proyecto.png`, `F5_iam_cuentas_servicio.png` |
| Workload Identity | La ServiceAccount `blog/media` está anotada con `blog-media@…`; la única vinculación de esa cuenta es `workloadIdentityUser` para `[blog/media]`; **0 llaves** de usuario | `F5_workload_identity.png` |
| Bucket privado | `public_access_prevention: enforced`, acceso uniforme, versiones activas; lectura anónima directa de un objeto → **HTTP 403** | `F5_workload_identity.png`, `F5_bucket_permisos.png` |
| Nodos privados | Las VMs del clúster solo tienen IP interna (10.10.0.x), `enablePrivateNodes: true`, acceso a la API limitado a la IP del equipo (`masterAuthorizedNetworksConfig`) | `F5_red_nodos_privados.png`, `F5_vpc.png` |
| Salida a internet | Solo por Cloud NAT `blog-nat` | `F5_cloud_nat.png` |
| NetworkPolicy | gateway → posts:8000 **abierto**; posts → PostgreSQL **abierto**; gateway → PostgreSQL **timeout**; pod ajeno → posts **timeout** | `F5_networkpolicy_prueba.png` |
| Pod Security | Al crear el pod de prueba sin `securityContext`, el namespace avisa que viola el perfil `restricted` | `F5_networkpolicy_prueba.png` |
| HTTPS | TLS 1.3 (`TLS_AES_256_GCM_SHA384`) en el puerto 443 del balanceador; cabeceras `nosniff`, `DENY`, `no-referrer` y CSP | `F5_https_cifrado.png` |
| Contraseñas | En la base solo hay hashes `$2b$12$…` (bcrypt, costo 12) | `F5_https_cifrado.png` |
| Secretos | `blog-jwt-secret` en Secret Manager; ningún valor en Git ni en Terraform | `F5_secret_manager.png` |

**Hardening aplicado durante el despliegue** (hallazgos al revisar la consola):

1. Al habilitar Compute Engine, Google crea la red `default` con reglas que abren **SSH (22)
   y RDP (3389) a 0.0.0.0/0**. Nada del proyecto la usa, así que se borraron las cuatro reglas
   y la red:
   ```bash
   for r in default-allow-icmp default-allow-internal default-allow-rdp default-allow-ssh; do
     gcloud compute firewall-rules delete $r -q; done
   gcloud compute networks delete default -q
   ```
2. La cuenta por defecto de Compute Engine (`…-compute@developer.gserviceaccount.com`) recibe
   el rol **Editor** del proyecto. Los nodos usan `blog-gke-nodes`, así que se le quitó:
   ```bash
   gcloud projects remove-iam-policy-binding $PROJECT_ID \
     --member=serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com --role=roles/editor
   ```
   Tras ambos cambios, `F5_iam_proyecto.png` y `F5_red_nodos_privados.png` muestran solo lo
   necesario.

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

Comprobación (las dos primeras deben fallar por tiempo de espera; resultado en
`evidencias/proyecto/F5_networkpolicy_prueba.png`):

```bash
# El gateway NO puede hablar con la base de datos:
kubectl -n blog exec deploy/gateway -- nc -zv -w 3 blog-db-rw 5432
# Un pod cualquiera NO puede saltarse al gateway:
kubectl -n blog run intruso --rm -i --restart=Never --image=busybox:1.36 -- nc -zv -w 3 posts 8000
# Lo permitido sí funciona:
kubectl -n blog exec deploy/gateway -- nc -zv -w 3 posts 8000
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
