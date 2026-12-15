# Evidencias del proyecto: despliegue en GKE

Capturas del sistema funcionando en Google Cloud (GKE, `northamerica-south1`), en el orden del
guion de la demo. Proyecto `blog-cms-7cv1-vec70rr`, creado con `terraform apply` y destruido
con `terraform destroy` al terminar.

- **Capturas de consola y del navegador** (`*.png` sin `.txt`): tomadas del navegador.
- **Capturas de terminal** (`*.png` con un `.txt` del mismo nombre): el `.txt` es la salida
  real y completa de los comandos; el `.png` la muestra tal cual, con cada comando precedido
  de `$`.

## F3 · Partición y replicación

| Archivo | Qué muestra |
|---|---|
| `F3_stats_particiones_replica.png` | `/api/posts/stats` en la IP pública: filas por partición, escritura en el primario (`in_recovery: false`) y lectura en la réplica (`true`) |
| `F3_kubectl_db_replica.png` | Clúster `blog-db` sano, primario y réplica en nodos de zonas distintas |

## F4 · Balanceo y elasticidad

| Archivo | Qué muestra |
|---|---|
| `F4_gke_balanceador.png` | Service `gateway` tipo balanceador externo (puertos 80 y 443) y Services internos |
| `F4_kubectl_hpa_pdb.png` | HPA y PodDisruptionBudget de cada servicio; node pool con autoescalado en dos zonas |
| `F4_k6_prueba1.png` · `F4_k6_prueba1_completo.txt` | Prueba de carga 1: umbrales (SLOs) cumplidos y métricas |
| `F4_hpa_pico_carga.png` | Pico de la prueba 1: HPA al máximo y CPU de los nodos al 93–103 % |
| `F4_hpa_watch_prueba1.txt` | Réplicas y nodos cada 15 s durante la prueba 1 |
| `F4_k6_prueba2.png` · `F4_k6_prueba2_completo.txt` | Prueba de carga 2, tras ajustar auth |
| `F4_autoescalado_prueba2.png` · `F4_hpa_watch_prueba2.txt` | HPA durante la prueba 2 y eventos `TriggeredScaleUp` del autoescalador de nodos |
| `F4_gke_nodos_autoescalados.png` | Consola de GKE con los nodos agregados por el autoescalador |

## F5 · Seguridad

| Archivo | Qué muestra |
|---|---|
| `F5_iam_proyecto.png` | IAM del proyecto: solo el dueño y la cuenta mínima de los nodos (ya sin el rol Editor de la cuenta por defecto) |
| `F5_iam_cuentas_servicio.png` | Cuentas de servicio `blog-gke-nodes` y `blog-media` |
| `F5_workload_identity.png` | Workload Identity de media, permisos del bucket, 0 llaves descargadas, lectura anónima → 403 |
| `F5_bucket_permisos.png` | Bucket «No público» con prevención de acceso público y acceso uniforme |
| `F5_vpc.png` · `F5_cloud_nat.png` | VPC propia con subred y rangos secundarios; Cloud NAT |
| `F5_red_nodos_privados.png` | Nodos sin IP pública, clúster privado, Dataplane V2, reglas de firewall (sin la red `default`) |
| `F5_networkpolicy_prueba.png` | Conexiones permitidas y rechazadas por NetworkPolicy |
| `F5_https_cifrado.png` | TLS 1.3 en el balanceador, cabeceras de seguridad, contraseñas en bcrypt |
| `F5_secret_manager.png` | Secreto `blog-jwt-secret` en Secret Manager |

## F6 · API

| Archivo | Qué muestra |
|---|---|
| `F6_swagger_auth.png` · `F6_swagger_posts.png` · `F6_swagger_media.png` | Swagger UI (OpenAPI 3.1) de los tres servicios servida por la IP pública |
| `F6_artifact_registry.png` | Imágenes de los cuatro servicios en Artifact Registry |

## F7 · Microservicios, observabilidad y resiliencia

| Archivo | Qué muestra |
|---|---|
| `F7_terraform_apply.png` · `.txt` | 26 recursos creados con Terraform |
| `F7_kubectl_nodos_pods.png` | Nodos en dos zonas, 2 réplicas de cada servicio repartidas, Services |
| `F7_gke_nodos.png` · `F7_gke_cargas.png` | Consola de GKE: nodos y cargas de trabajo en estado OK |
| `F7_blog_inicio.png` | Blog en la IP pública con publicaciones de varios autores |
| `F7_blog_editor.png` · `F7_blog_publicacion.png` | Publicar desde el navegador con imagen de portada y comentar |
| `F7_bucket_objetos.png` | Las portadas guardadas en el bucket de Cloud Storage |
| `F7_prometheus_trafico_latencia.png` · `F7_prometheus_replicas_errores.png` | Prometheus durante la prueba 1: tráfico, p95 por servicio, réplicas vivas, 0 errores 5xx |
| `F7_prometheus_*_prueba2.png` | Lo mismo durante la prueba 2 (Prometheus perdió el historial anterior al moverse de nodo) |
| `F7_failover_pod.png` | Matar un pod de posts: 0 fallas, réplica repuesta en 9.4 s |
| `F7_failover_db.png` | Matar el primario de PostgreSQL: réplica promovida en 2.6 s, 1 escritura fallida |
| `F7_failover_nodo.png` | Vaciar un nodo: 1 lectura fallida; GKE crea un nodo nuevo |
| `F7_failover_*_kubectl.txt` · `F7_failover_*_sonda.txt` | Salida de kubectl y de la sonda (una línea por petición) de cada failover |
| `F7_terraform_destroy.png` · `.txt` | 26 recursos destruidos y comprobación de que no queda nada que cobre |

## Costos

| Archivo | Qué muestra |
|---|---|
| `costos_gke_northamerica-south1.csv` · `.png` | Costo mensual con precios oficiales de México por SKU (Cloud Billing Catalog API) |
| `costos_facturacion_reporte.png` | Reporte de facturación y crédito de prueba al cerrar la sesión (los cargos tardan hasta 24 h en aparecer) |
