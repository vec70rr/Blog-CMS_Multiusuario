# Reporte final · Blog/CMS multiusuario con imágenes en almacenamiento de objetos

**Proyecto integrador en la nube · Sistemas Distribuidos · Grupo 7CV1 · Semestre 27/1**
Ingeniería en Sistemas Computacionales · ESCOM-IPN
Equipo: Hernández Ramírez Lizandro (`vec70rr`) · González Tetuán Héctor David (`Another_Player`) · Hernández Vargas Uriel Yair (`3nd3r-64`)
Entrega oficial: jueves 10 de diciembre de 2026 (entregado con la prórroga autorizada por el docente)
Repositorio: https://github.com/vec70rr/Blog-CMS_Multiusuario

> Los campos **PENDIENTE** son mediciones y evidencias que el equipo obtiene al desplegar
> en su cuenta; se dejan visibles a propósito en lugar de rellenarlos con valores supuestos.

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
      GW["gateway ×2–4"] --> AUTH["auth ×2–5"] & POSTS["posts ×2–6"] & MEDIA["media ×2–4"]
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
particiones (con pocos autores el reparto por hash es desigual; se empareja al crecer).
PENDIENTE: reparto y captura en GKE tras la prueba de carga.

## 4. SLOs y su cumplimiento medido

Disponibilidad compuesta que acota los objetivos (región de México):
balanceador 99.99 % × cómputo en dos zonas 99.99 % × almacenamiento de objetos 99.9 % =
**99.88 %** (51.8 min/mes). Con un solo nodo sería 99.79 % (90.7 min/mes). Cifras de los SLA vigentes, consultados el 14 de diciembre de 2026 ([Práctica 2](../practicas/P02/README.md)).

| SLO | SLI | Objetivo | Presupuesto de error (30 d) | Medido | ¿Cumple? |
|---|---|---|---|---|---|
| Disponibilidad | Peticiones a `/api` sin 5xx ÷ peticiones válidas | 99.5 % | 216 min | PENDIENTE | PENDIENTE |
| Latencia | Peticiones en < 500 ms ÷ peticiones válidas | 95 % | 5 % de peticiones | PENDIENTE | PENDIENTE |
| Publicaciones | `POST /api/posts` con 201 ÷ (201 + 5xx) | 99 % | 1 % | PENDIENTE | PENDIENTE |

Cómo se mide: Prometheus calcula los tres indicadores a partir de `http_requests_total` y
`http_request_duration_seconds`; Grafana los muestra contra su objetivo; un monitor sintético
externo (UptimeRobot, cada 5 minutos) cubre lo que el clúster no puede ver de sí mismo; los
umbrales de la prueba de carga k6 son los mismos SLOs.

Política del presupuesto de error: al agotarse se congelan las funciones nuevas hasta
recuperar el 25 %. El SLA que ofreceríamos a un cliente (99.0 % mensual, con créditos de 10 %
y 25 %) es menos exigente que el SLO interno para tener margen de reacción.

PENDIENTE (dos o tres líneas): periodo medido, porcentaje del monitor externo, presupuesto
consumido y qué incidente lo consumió. Definición completa en `docs/slo.md`.

## 5. Seguridad aplicada

| Capa | Control | Evidencia |
|---|---|---|
| Identidad (IAM) | Cuenta `blog-media` con permiso solo sobre el bucket de imágenes; cuenta mínima para los nodos; integrantes con rol de desarrollador, no de dueño; **Workload Identity**, sin llaves descargadas | PENDIENTE `evidencias/F5_iam.png` |
| Red en la nube | VPC propia, nodos sin IP pública, salida por Cloud NAT, entrada única por el balanceador | PENDIENTE `evidencias/F5_vpc.png` |
| Red en el clúster | NetworkPolicy: denegar todo y abrir solo internet → gateway → servicios → base de datos | PENDIENTE prueba de conexión rechazada |
| Cifrado | HTTPS en el gateway; cifrado en reposo por defecto en discos y Cloud Storage; contraseñas con bcrypt; JWT firmado con vigencia de 1 hora | PENDIENTE `evidencias/F5_https.png` |
| Secretos | Clave JWT en Secret Manager; credenciales de la base generadas por el operador; nada en Git ni en el estado de Terraform | `scripts/gke-secrets.sh`, `.gitignore` |
| Contenedores | Sin root, sistema de archivos de solo lectura, sin capacidades, seccomp, límites de recursos | `k8s/base/*.yaml` |
| Aplicación | Validación de entradas, SQL parametrizado, verificación del tipo real de imagen y tamaño, autorización por dueño o rol, límite de peticiones en login | Código de los servicios |

Riesgos que quedan y su mejora: certificado autofirmado (falta dominio), usuario de base de
datos compartido entre servicios, JWT con secreto simétrico, tráfico entre pods sin mTLS.
Detalle y comandos de comprobación en `docs/fase5-seguridad.md`.

## 6. Resultados de la prueba de carga y de failover

**Prueba de carga.** k6, 8 minutos, rampa de 10 a 60 usuarios virtuales; 80 % lecturas, 15 %
publicaciones, 5 % inicios de sesión (`loadtest/blog.js`).

| Métrica | Resultado | Umbral |
|---|---|---|
| Peticiones totales y por segundo | PENDIENTE | — |
| Peticiones fallidas | PENDIENTE | < 0.5 % |
| Latencia p95 | PENDIENTE | < 500 ms |
| Publicaciones exitosas | PENDIENTE | > 99 % |
| Réplicas de auth / posts: inicio → pico | PENDIENTE | — |
| Nodos: inicio → pico | PENDIENTE | — |

**Failover.** Con un sondeo de una petición por segundo corriendo:

| Falla provocada | Tiempo hasta recuperar | Peticiones fallidas | Observación |
|---|---|---|---|
| Eliminar un pod de posts | PENDIENTE | PENDIENTE | PENDIENTE |
| Eliminar el primario de PostgreSQL | PENDIENTE | PENDIENTE | PENDIENTE |
| Vaciar un nodo completo | PENDIENTE | PENDIENTE | PENDIENTE |

PENDIENTE (un párrafo): qué se observó en Grafana, cuánto presupuesto de error consumieron
las pruebas y qué se ajustó después (por ejemplo, límites de CPU o número mínimo de réplicas).

## 7. Costos reales vs. estimados

| Concepto | Estimado | Real |
|---|---|---|
| Arquitectura inicial (Cloud Run + Cloud SQL, sin balanceador), por mes | 12.95 USD en la calculadora oficial; ≈ 11.41 con capa gratuita | No se desplegó |
| Arquitectura final en GKE encendida 24/7 durante un mes | ≈ 131 USD (precios de lista aproximados de us-central1; PENDIENTE: calculadora oficial para México) | — |
| Uso planeado del semestre (≈ 230 h de clúster) | ≈ 42 USD | PENDIENTE |
| Gasto fuera del crédito | 0 USD | PENDIENTE |

El costo lo domina el cómputo (dos nodos ≈ 75 %), seguido del balanceador y las direcciones
IP; el almacenamiento de objetos, razón de ser del tema, es prácticamente gratuito a esta
escala. La decisión que más ahorra es operativa: crear el clúster con Terraform para probar y
destruirlo al terminar. PENDIENTE: explicar las diferencias con el reporte de facturación.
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

PENDIENTE: dos o tres conclusiones propias del equipo a partir de lo que falló y de lo medido.

Trabajo futuro: dominio con certificado administrado, un rol de base de datos por servicio,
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
| Hernández Ramírez Lizandro (`vec70rr`) | PENDIENTE | PENDIENTE | PENDIENTE |
| González Tetuán Héctor David (`Another_Player`) | PENDIENTE | PENDIENTE | PENDIENTE |
| Hernández Vargas Uriel Yair (`3nd3r-64`) | PENDIENTE | PENDIENTE | PENDIENTE |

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

PENDIENTE: agregar fecha de consulta a cada página de SLA y precios.
