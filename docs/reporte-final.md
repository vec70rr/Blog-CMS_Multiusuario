# Reporte final · Blog/CMS multiusuario con imágenes en almacenamiento de objetos

**Proyecto integrador en la nube · Sistemas Distribuidos · Grupo 7CV1 · Semestre 27/1**
Ingeniería en Sistemas Computacionales · ESCOM-IPN
Equipo: Hernández Ramírez Lizandro (`vec70rr`) · González Tetuán Héctor David (`Another_Player`) · Hernández Vargas Uriel Yair (`3nd3r-64`)
Repositorio: https://github.com/vec70rr/Blog-CMS_Multiusuario

> Todas las mediciones de este reporte se obtuvieron desplegando el sistema en Google Cloud
> (GKE, `northamerica-south1`) con Terraform y `scripts/gke-deploy.sh`. Las capturas y la
> salida completa de cada comando están en `evidencias/proyecto/` (ver su `README.md`).

---

## 1. Problema y usuarios

Los grupos estudiantiles y academias publican avisos, tutoriales y reseñas en redes sociales
o en documentos sueltos: el contenido se dispersa, no tiene autoría clara y depende de
plataformas ajenas. La alternativa habitual —un blog en un solo servidor— tiene tres
debilidades de sistema distribuido: un único punto de falla, ninguna capacidad de absorber un
pico de visitas y las imágenes atadas al disco de esa máquina.

Construimos un **blog/CMS multiusuario**: cada autor se registra, publica textos con imagen de
portada y recibe comentarios. El valor del proyecto no está en las funciones del blog, que son
deliberadamente sencillas, sino en **cómo opera**: sigue disponible si se apaga una instancia,
crece cuando sube la carga, separa datos de imágenes y se despliega completo desde código.

| Usuario | Qué hace | Qué espera |
|---|---|---|
| Lector anónimo | Lee publicaciones y comentarios | Rapidez y disponibilidad |
| Autor registrado | Publica, edita y borra lo suyo; sube imágenes; comenta | No perder contenido; que nadie más lo altere |
| Administrador | Modera cualquier publicación o imagen | Control por roles |
| Equipo operador | Despliega, observa y recupera | Métricas, alertas, reproducibilidad |

Alcance: registro e inicio de sesión, publicaciones, comentarios, imágenes en almacenamiento
de objetos, roles autor/administrador, API REST documentada y frontend web. Fuera de alcance:
editor enriquecido, búsqueda, correo, CDN y dominio propio.

## 2. Arquitectura final

```mermaid
flowchart TB
    U[Usuarios] -->|HTTP / HTTPS| LB[Balanceador de carga de Google]
    subgraph GKE["GKE · nodos privados en 2 zonas · northamerica-south1"]
      GW["gateway ×2–4"] --> AUTH["auth ×2–8"] & POSTS["posts ×2–6"] & MEDIA["media ×2–4"]
      AUTH --> PG1[("PostgreSQL primario")]
      POSTS -->|escribe| PG1
      POSTS -->|lee| PG2[("PostgreSQL réplica")]
      PG1 -. replicación .-> PG2
      PROM[Prometheus] -. métricas .-> AUTH & POSTS & MEDIA
      GRAF[Grafana] --> PROM
    end
    LB --> GW
    MEDIA -->|Workload Identity| GCS[("Cloud Storage · bucket privado")]
```

El sistema son cuatro microservicios en contenedores sobre **Google Kubernetes Engine**:

- **gateway** (nginx): única puerta de entrada. Enruta `/api/*`, limita peticiones, termina
  TLS y sirve el frontend.
- **auth** (FastAPI): usuarios, contraseñas con bcrypt y emisión de tokens JWT.
- **posts** (FastAPI): publicaciones y comentarios sobre PostgreSQL particionado; escribe en
  el primario y lee de la réplica.
- **media** (FastAPI): valida y guarda imágenes en un bucket privado de Cloud Storage.

Los servicios no guardan estado en memoria y no se llaman entre sí: posts y media validan el
token localmente. Eso permite escalar cada uno por separado y aísla las fallas (si auth cae,
quien ya tiene sesión sigue trabajando; si falla el almacenamiento de objetos, el texto del
blog sigue disponible).

### Decisiones por fase

| Fase | Decisión | Justificación | Alternativa descartada |
|---|---|---|---|
| **F1** Modelo de servicio y despliegue | Nube pública, Google Cloud, región de México. Diseño inicial: Cloud Run + Cloud SQL `db-f1-micro` + Cloud Storage, sin balanceador (≈ 11–13 USD/mes). Al llegar a F3–F7 el cómputo pasó a GKE y la base a PostgreSQL replicado dentro del clúster | Cloud Run escala a cero y dejaba el cómputo en la capa gratuita; pero F7 exige Kubernetes, F3 exige réplica (Cloud SQL con alta disponibilidad cuesta 111 USD/mes) y F4 exige balanceador con autoescalado | VM (cobra 730 h sin tráfico); balanceador global en la etapa inicial (18 USD/mes fijos); Azure (crédito tres veces menor) |
| **F2** SLA/SLOs | Disponibilidad 99.5 %, 95 % de peticiones < 500 ms, 99 % de publicaciones exitosas; SLA externo 99.0 % | El compuesto de los SLA del proveedor da 99.88 %; se deja margen para fallas propias | 99.9 % o más: imposible de sostener con almacenamiento regional de 99.9 % |
| **F3** Partición y elasticidad | `posts` particionada por hash del autor en 4; primario + réplica con CloudNativePG; lecturas a la réplica; HPA por CPU | El hash reparte parejo y poda por autor; el operador automatiza la promoción de la réplica | Partición por fecha (punto caliente de escritura); réplica manual |
| **F4** Balanceo | Balanceador de Google → gateway → Services internos; sondas de disponibilidad; réplicas repartidas en nodos y zonas | Tres niveles de balanceo sin componentes que administrar a mano | Balanceador propio en una VM (punto único de falla) |
| **F5** Seguridad | Workload Identity, cuentas de servicio mínimas, nodos privados, NetworkPolicy con denegación por defecto, Secret Manager, contenedores sin root | Menor privilegio en nube, red y contenedor; ningún secreto en Git | Llaves JSON de cuentas de servicio; red plana |
| **F6** API | REST con FastAPI; OpenAPI generado del código; un contenedor por servicio | La documentación no se desfasa de la implementación | Especificación escrita a mano |
| **F7** Microservicios | Kustomize (mismos manifiestos en local y GKE), PodDisruptionBudget, Prometheus + Grafana con las cuatro señales doradas, Terraform | Reproducible de principio a fin; observabilidad ligada a los SLOs | Monolito en un solo Deployment |

Detalle de cada fase en `docs/fase1-…md` a `docs/fase7-…md`.

## 3. Datos: partición y replicación

**Partición.** La tabla `posts.posts` usa partición declarativa de PostgreSQL por
`HASH (author_id)` con cuatro particiones. Las consultas por autor tocan una sola partición;
el listado general y la búsqueda por identificador recorren las cuatro, costo que aceptamos.
Es partición lógica dentro de un mismo servidor, no *sharding* entre máquinas; lo declaramos
como límite. Hay además partición funcional: cada servicio es dueño de su esquema y las
imágenes viven fuera de la base.

**Replicación.** El operador CloudNativePG mantiene un primario y una réplica por
*streaming*, en nodos distintos, y expone `blog-db-rw` (primario) y `blog-db-ro` (réplica).
posts-service envía ahí escrituras y lecturas respectivamente. La replicación es asíncrona
(consistencia eventual, del orden de milisegundos); las operaciones que necesitan leer lo
recién escrito usan el primario. Si la réplica no responde, las lecturas caen al primario
mediante un cortacircuitos de 15 segundos. Las imágenes las replica Cloud Storage entre zonas.

En la prueba local con 12 autores las filas se repartieron 2 / 1 / 7 / 2 entre las cuatro
particiones (con pocos autores el reparto por hash es desigual; se empareja al crecer). En GKE,
con los 3 autores de la demo, quedaron 3 / 3 en dos particiones, y `/api/posts/stats` confirmó
que posts escribe en el primario (`in_recovery: false`) y lee de la réplica
(`in_recovery: true`), cada uno en un nodo de distinta zona
(`F3_stats_particiones_replica.png`, `F3_kubectl_db_replica.png`).

## 4. SLOs y su cumplimiento medido

Disponibilidad compuesta que acota los objetivos (región de México):
balanceador 99.99 % × cómputo en dos zonas 99.99 % × almacenamiento de objetos 99.9 % =
**99.88 %** (51.8 min/mes). Con un solo nodo sería 99.79 % (90.7 min/mes). Cifras de los SLA vigentes ([Práctica 2](../practicas/P02/README.md)).

| SLO | SLI | Objetivo | Presupuesto de error (30 d) | Medido | ¿Cumple? |
|---|---|---|---|---|---|
| Disponibilidad | Peticiones a `/api` sin 5xx ÷ peticiones válidas | 99.5 % | 216 min | 99.99 % en carga; ≥ 99.6 % durante los failover | Sí |
| Latencia | Peticiones en < 500 ms ÷ peticiones válidas | 95 % | 5 % de peticiones | p95 = 202 ms y 460 ms | Sí |
| Publicaciones | `POST /api/posts` con 201 ÷ (201 + 5xx) | 99 % | 1 % | 100 % en carga; 87 de 88 durante el failover de la base | Sí |

Cómo se mide: Prometheus calcula los tres indicadores a partir de `http_requests_total` y
`http_request_duration_seconds`; Grafana los muestra contra su objetivo; los umbrales de la
prueba de carga k6 son los mismos SLOs, y k6 y la sonda de failover corrieron desde fuera de
Google Cloud, así que miden lo que vería un usuario (incluido el balanceador). El monitor
sintético externo permanente quedó fuera de alcance.

Política del presupuesto de error: al agotarse se congelan las funciones nuevas hasta
recuperar el 25 %. El SLA que ofreceríamos a un cliente (99.0 % mensual, con créditos de 10 %
y 25 %) es menos exigente que el SLO interno para tener margen de reacción.

El periodo medido es la sesión de pruebas (≈ 1 h de clúster), no una ventana de 30 días: el
clúster se destruye al terminar para no gastar crédito. En ella, los 24 errores de las pruebas
de carga consumieron el 2 % del presupuesto de error; el incidente más costoso fue el
failover del primario de PostgreSQL (una escritura perdida en ~3 s). Definición completa y
tabla de cumplimiento en `docs/slo.md`.

## 5. Seguridad aplicada

| Capa | Control | Evidencia |
|---|---|---|
| Identidad (IAM) | Cuenta `blog-media` con permiso solo sobre el bucket de imágenes; cuenta mínima para los nodos; integrantes con rol de desarrollador, no de dueño; **Workload Identity**, sin llaves descargadas (0 llaves); se quitó el rol Editor a la cuenta por defecto de Compute Engine | `F5_iam_proyecto.png`, `F5_iam_cuentas_servicio.png`, `F5_workload_identity.png` |
| Red en la nube | VPC propia, nodos sin IP pública, salida por Cloud NAT, entrada única por el balanceador, API de Kubernetes limitada a la IP del equipo; se borró la red `default` (SSH y RDP abiertos a internet) | `F5_vpc.png`, `F5_cloud_nat.png`, `F5_red_nodos_privados.png` |
| Red en el clúster | NetworkPolicy: denegar todo y abrir solo internet → gateway → servicios → base de datos. Comprobado: gateway → base de datos y pod ajeno → posts terminan en *timeout* | `F5_networkpolicy_prueba.png` |
| Cifrado | HTTPS (TLS 1.3) en el gateway; cifrado en reposo por defecto en discos y Cloud Storage; contraseñas con bcrypt (`$2b$12$`); JWT firmado con vigencia de 1 hora | `F5_https_cifrado.png` |
| Secretos | Clave JWT en Secret Manager; credenciales de la base generadas por el operador; nada en Git ni en el estado de Terraform; bucket con acceso público prohibido (lectura anónima → 403) | `F5_secret_manager.png`, `F5_bucket_permisos.png` |
| Contenedores | Sin root, sistema de archivos de solo lectura, sin capacidades, seccomp, límites de recursos | `k8s/base/*.yaml` |
| Aplicación | Validación de entradas, SQL parametrizado, verificación del tipo real de imagen y tamaño, autorización por dueño o rol, límite de peticiones en login | Código de los servicios |

Riesgos que quedan y su mejora: certificado autofirmado (falta dominio), usuario de base de
datos compartido entre servicios, JWT con secreto simétrico, tráfico entre pods sin mTLS.
Detalle y comandos de comprobación en `docs/fase5-seguridad.md`.

## 6. Resultados de la prueba de carga y de failover

**Prueba de carga.** k6 desde fuera de Google Cloud, 8 minutos, rampa hasta 120 usuarios
virtuales (`PEAK_VUS=120`); 80 % lecturas, 15 % publicaciones, 5 % inicios de sesión
(`loadtest/blog.js`). Se corrió dos veces: antes y después de ajustar auth.

| Métrica | Prueba 1 | Prueba 2 | Umbral |
|---|---|---|---|
| Peticiones totales y por segundo | 81 438 · 169/s | 102 902 · 214/s | — |
| Peticiones fallidas | 0.01 % | 0.01 % | < 0.5 % |
| Latencia p95 | 202 ms | 460 ms | < 500 ms |
| Publicaciones exitosas | 100 % | 100 % | > 99 % |
| Inicios de sesión exitosos | 99.4 % (máx. 30 s) | 100 % (máx. 4.4 s) | — |
| Réplicas de auth / posts: inicio → pico | 2→5 / 2→6 | 4→8 / 4→6 | — |
| Nodos: inicio → pico | 2 → 2 | 2 → 4 (al aplicar el ajuste) | — |

**Failover.** Con una sonda externa haciendo una lectura cada 0.5 s y una escritura cada 1 s:

| Falla provocada | Tiempo hasta recuperar | Peticiones fallidas | Observación |
|---|---|---|---|
| Eliminar un pod de posts | 9.4 s hasta tener otra vez 6 réplicas | 0 de 179 | El Service dejó de enviar tráfico al pod muerto de inmediato |
| Eliminar el primario de PostgreSQL | 2.6 s hasta promover la réplica; 23.6 s hasta volver a 2 instancias | 1 escritura de 88; 0 lecturas | Las lecturas siguieron (cortacircuitos al primario) |
| Vaciar un nodo completo | 34 s el *drain*; ~2.5 min hasta que el autoescalador creó un nodo nuevo para los pods pendientes | 1 lectura de 268 | Réplicas en dos zonas y PDB evitaron la caída |

**Lo que se observó y se ajustó.** En la prueba 1 el HPA llevó auth y posts a su máximo, pero
los nodos llegaron al 100 % de CPU sin que GKE agregara ninguno: los pods pedían 100m de CPU
y en papel «cabían». Prometheus mostró el cuello de botella en auth (bcrypt): su p95 subió a
~28 s y 12 inicios de sesión agotaron el tiempo de espera. Se subió el `request` de auth a
250m y su máximo a 8 réplicas; al aplicarlo, GKE agregó dos nodos y en la prueba 2 todos los
inicios de sesión respondieron, con 27 % más throughput. Ambas pruebas cumplieron los tres
SLOs y consumieron el 2 % del presupuesto de error. Segundo hallazgo: Prometheus no tiene
volumen persistente y perdió su historial cuando su nodo se vació. Capturas en
`evidencias/proyecto/F4_*` y `F7_*`.

## 7. Costos reales vs. estimados

| Concepto | Estimado | Real |
|---|---|---|
| Arquitectura inicial (Cloud Run + Cloud SQL, sin balanceador), por mes | 12.95 USD en la calculadora oficial; ≈ 11.41 con capa gratuita | No se desplegó |
| Arquitectura final en GKE encendida 24/7 durante un mes | ≈ 139.75 USD (precios oficiales de `northamerica-south1`; ≈ 246 con 4 nodos) | No se dejó encendida |
| Uso planeado (≈ 230 h de clúster) | ≈ 44 USD | ≈ 1 h de clúster: ≈ 0.4 USD del crédito de prueba |
| Gasto fuera del crédito | 0 USD | 0 USD (cuenta de prueba gratuita) |

El costo lo domina el cómputo (dos nodos ≈ 75 %), seguido del balanceador y las direcciones
IP; el almacenamiento de objetos, razón de ser del tema, es prácticamente gratuito a esta
escala. La decisión que más ahorra es operativa: crear el clúster con Terraform para probar y
destruirlo al terminar: desplegar, medir y destruir tomó una sola sesión de ≈ 1 h. El
reporte de facturación tarda hasta 24 h en reflejar los cargos; al destruir mostraba 0.00 MXN.
Desglose en `docs/costos.md`.

## 8. Conclusiones

- **La confiabilidad se diseña y se mide.** Fijar los SLOs antes de construir obligó a calcular
  la disponibilidad compuesta y mostró que el techo lo ponía un servicio (almacenamiento
  regional) y no nuestro código.
- **Separar el estado es lo que permite escalar.** Con la sesión en el token, los datos en
  PostgreSQL y las imágenes en objetos, agregar o perder una réplica no tiene consecuencias.
- **Cada garantía tiene un costo.** La réplica de lectura introduce consistencia eventual; la
  región de México baja latencia y cumple residencia, pero cuesta más y promete menos
  disponibilidad; la base dentro del clúster ahorra crédito a cambio de operarla nosotros.
- **La seguridad por capas se entiende mejor quitando permisos.** Empezar con «denegar todo»
  en la red y con cuentas sin permisos reveló qué necesitaba realmente cada componente.
- **Infraestructura como código cambia la forma de trabajar.** Poder destruir y recrear todo
  hizo viable el presupuesto y convirtió el despliegue en algo repetible por cualquiera.

- **El autoescalado depende de pedir bien los recursos.** El HPA reaccionó, pero el
  autoescalador de nodos no lo hizo mientras los `requests` de CPU subestimaban el consumo
  real de bcrypt; con un valor realista GKE agregó nodos y desapareció el cuello de botella.
- **El failover funcionó con pérdidas medibles y pequeñas.** Matar un pod fue invisible,
  perder el primario costó una escritura en ~3 s y vaciar un nodo, una lectura: las cifras
  cuadran con la tabla de impacto esperado que se escribió antes de probar.
- **La observabilidad también necesita resiliencia.** Prometheus sin disco persistente perdió
  su historial al moverse de nodo justo durante las pruebas; es la siguiente mejora.

Trabajo futuro: volumen persistente para Prometheus, más capacidad para posts (fue el
siguiente límite en la prueba 2), monitor sintético externo, dominio con certificado administrado, un rol de base de datos por servicio,
respaldos de PostgreSQL a Cloud Storage, CI/CD con GitHub Actions y trazas distribuidas.

## 9. Uso de IA

Se usó Claude Code (Anthropic) para generar la primera versión del código, los manifiestos, la
infraestructura y los borradores de la documentación a partir de la convocatoria y las
prácticas. El equipo desplegó, midió, verificó cifras de SLA y de costos y es responsable de
poder explicar y modificar cada parte. Declaración completa en `docs/uso-de-ia.md`.

## 10. Contribución individual

Se llena con lo que cada quien hizo realmente; debe coincidir con el historial de commits.

| Integrante | Área principal | Trabajo realizado | Commits (enlace) |
|---|---|---|---|
| Hernández Ramírez Lizandro (`vec70rr`) | Despliegue en Google Cloud, pruebas y evidencias | Cuenta y alertas de presupuesto (P01); correcciones de seguridad, Terraform y lectura del primario; prueba en Docker Compose y kind; `terraform apply` y despliegue en GKE; hardening (red `default`, rol Editor); comprobaciones de IAM, red, NetworkPolicy y cifrado; dos pruebas de carga y ajuste de auth; tres failover medidos; costos con precios oficiales; `terraform destroy`; llenado de fases, SLOs, costos y este reporte | [commits](https://github.com/vec70rr/Blog-CMS_Multiusuario/commits?author=vec70rr) |
| González Tetuán Héctor David (`Another_Player`) | PENDIENTE | PENDIENTE | PENDIENTE |
| Hernández Vargas Uriel Yair (`3nd3r-64`) | Servicios, manifiestos y documentación base | Primera versión de los servicios, manifiestos de Kubernetes, Terraform, guion k6 y documentación de las fases; adaptación a la arquitectura inicial; Práctica 2 (SLA) y Práctica 3 | [commits](https://github.com/vec70rr/Blog-CMS_Multiusuario/commits?author=3nd3r-64) |

## Referencias

- Beyer, B., Jones, C., Petoff, J. y Murphy, N. (2016). *Site Reliability Engineering*. O'Reilly. https://sre.google/sre-book/service-level-objectives/
- CloudNativePG. (2026). *Documentation*. https://cloudnative-pg.io/documentation/
- Google Cloud. (2025, 4 de marzo). *Compute Engine Service Level Agreement*. https://cloud.google.com/compute/sla
- Google Cloud. (2026). *Cloud Storage Service Level Agreement*. https://cloud.google.com/storage/sla
- Google Cloud. (2026). *GKE documentation: Workload Identity Federation for GKE*. https://cloud.google.com/kubernetes-engine/docs
- Google Cloud. (2026). *Pricing Calculator*. https://cloud.google.com/products/calculator
- Kubernetes. (2026). *Documentation*. https://kubernetes.io/docs/
- Mell, P. y Grance, T. (2011). *The NIST Definition of Cloud Computing (SP 800-145)*. NIST. https://doi.org/10.6028/NIST.SP.800-145
- PostgreSQL Global Development Group. (2026). *Table Partitioning*. https://www.postgresql.org/docs/current/ddl-partitioning.html
- Ramírez, S. (2026). *FastAPI documentation*. https://fastapi.tiangolo.com/
- Google Cloud. (2026). *Cloud Billing Catalog API*. https://cloud.google.com/billing/docs/how-to/get-pricing-information-api
