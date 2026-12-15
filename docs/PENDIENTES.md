# Pendientes del equipo

Lo que ya está en el repositorio y lo que **solo ustedes pueden hacer** (cuentas, capturas
de sus cuentas, commits).

## Estado

| Parte | Estado |
|---|---|
| Código de auth, posts y media | Probado contra PostgreSQL 16, en Docker Compose, en kind y en GKE |
| Frontend y gateway (nginx) | Probado en contenedor y en GKE (HTTP y HTTPS) |
| Dockerfiles y docker-compose | Construidos y ejecutados |
| Manifiestos de Kubernetes y observabilidad | Aplicados en kind y en GKE; auth ajustado tras la prueba de carga |
| Terraform | `apply` (26 recursos) y `destroy` ejecutados sin errores |
| Mediciones | Dos pruebas de carga, tres failover, comprobaciones de seguridad y costos con precios oficiales |
| Documentación de las 7 fases y reporte | Llena con lo medido; faltan las filas y capturas de los integrantes |

Evidencias en [`evidencias/proyecto/`](../evidencias/proyecto/README.md). La infraestructura
está **destruida**; para la demo en vivo se recrea con `terraform apply` +
`./scripts/gke-deploy.sh` (≈ 20 min) y se destruye al terminar.

## Para la demo en vivo

1. Recrear: README, sección 3 (en `terraform.tfvars`, `admin_cidrs` debe ser la IP **IPv4**
   pública de quien ejecute `kubectl`: `curl -4 -s ifconfig.me`).
2. Sembrar contenido y ensayar con `docs/guion-demo.md`.
3. Grafana: `kubectl -n observability get secret grafana-admin -o jsonpath='{.data.password}' | base64 -d`
   y capturar el tablero «Blog CMS» durante la carga (PENDIENTE: no se capturó en el ensayo;
   hay capturas equivalentes de Prometheus).
4. Destruir con `terraform destroy` y verificar *Billing → Reports* al día siguiente
   (PENDIENTE: captura del reporte con los cargos ya reflejados).

## Lo que se necesita de cada integrante

| Qué | Para qué | Quién |
|---|---|---|
| Documento de Arquitectura Inicial (Fases 1 y 2) entregado al docente | Subirlo a `docs/` y cotejar `docs/fase1-...md` y `docs/slo.md` con él | Quien lo tenga |
| Su fila en la tabla de contribución | `docs/reporte-final.md` §10 | Another_Player |
| Correo de la cuenta de Google que usará | Darle permisos mínimos en el proyecto (`team_developers`) | Los 2 que no son dueños del proyecto |
| Captura de su alerta de presupuesto | Requisito obligatorio del curso desde la Práctica 1 | Cada quien que tenga cuenta de nube |
| Completar su fila de la Práctica 1 (cuenta, alerta, capturas) | `practicas/P01/README.md`, sección 11 | Another_Player y 3nd3r-64 |
| Un SLA oficial verificado con URL y fecha: cómputo, almacenamiento de objetos, balanceador | Tabla de `docs/slo.md` §0 (regla de la Práctica 2) | Uno por servicio |
| Sus commits con su parte del trabajo | La rúbrica revisa el historial; un solo autor vale 0 en repositorio y bitácora | Los 3 |
| Poder explicar su parte en vivo | Preguntas individuales de la exposición | Los 3 |
| Otras entregas previas (propuesta, P02) | Mantener coherencia con lo ya entregado al profesor | Quien las tenga |
| P02: SLA de Cloud SQL con su captura y su commit (la fila de Compute Engine ya es de vec70rr) | `practicas/P02/README.md`, tabla 1 | Quien tome Cloud SQL |
| P03 es individual: cada quien entrega su propio reporte (el de vec70rr está en `practicas/P03/vec70rr/`) | `practicas/P03/` | Another_Player y 3nd3r-64 |
| P04: sus filas en la tabla de contribución | `practicas/P04/README.md` | Another_Player y 3nd3r-64 |
| P05 actividad 1 (VM en VirtualBox: snapshots, RAM, exportar OVA) | `practicas/P05/README.md`; requiere instalar VirtualBox | vec70rr |
| P06 (VMs en Oracle Cloud): en pausa | El manual exige una cuenta de OCI | vec70rr decide |

## Repositorio y commits

El historial debe reflejar **quién hizo qué de verdad**. Reparto sugerido: cada integrante
sube el área que va a estudiar, desplegar y defender, y sus correcciones posteriores.

| Integrante | Área | Carpetas | En la demo |
|---|---|---|---|
| 1 | Servicios y API | `services/`, `docker-compose.yml`, `docs/fase6-api.md`, `docs/openapi/` | Producto y microservicios |
| 2 | Infraestructura y seguridad | `infra/terraform/`, `scripts/gke-*.sh`, `docs/fase1…`, `docs/fase5…`, `docs/costos.md` | Datos, IAM, red |
| 3 | Kubernetes, observabilidad y pruebas | `k8s/`, `loadtest/`, `scripts/demo-failover.sh`, `docs/slo.md`, `docs/fase3-4…`, `docs/fase7…` | Carga y failover |

```bash
git clone <URL-del-repositorio>
# copiar dentro el contenido de la carpeta blog-cms
git add services docker-compose.yml env.example .gitignore .gitattributes
git commit -m "Servicios auth, posts, media y gateway"
git push
```

No usen la cuenta de otra persona para hacer commits a su nombre ni cambien fechas de
commits: el docente revisa el historial y puede pedir que expliquen cualquier línea.

## Bitácora

`bitacora/` sigue el formato de las entradas existentes. Escriban una entrada por
cada día de trabajo real (despliegue, pruebas, correcciones), el mismo día.

## Evidencias a capturar (`evidencias/`)

- [ ] Alerta de presupuesto de Another_Player y 3nd3r-64 (lista y detalle).
- [x] Precios oficiales para México (`evidencias/proyecto/costos_gke_northamerica-south1.*`).
- [x] `kubectl get nodes,pods -o wide`, `get hpa`, `get networkpolicy`, `get cluster blog-db`.
- [x] Blog funcionando en la IP pública, con una imagen subida; bucket con el objeto.
- [x] Swagger UI de los tres servicios.
- [x] `/api/posts/stats` mostrando particiones y réplica.
- [x] IAM: permisos de `blog-media` y de los nodos; bucket sin acceso público.
- [x] Conexión rechazada por NetworkPolicy.
- [x] Salida completa de k6 y gráficas de Prometheus durante la carga.
- [ ] Tablero de Grafana durante la carga.
- [x] Antes y después de cada failover, con tiempos.
- [ ] Reporte de facturación con los cargos reflejados (tarda hasta 24 h).
- [x] Captura de `terraform destroy` y de que no quedan recursos.

Revisen que ninguna captura muestre tokens, contraseñas ni datos de tarjeta.
