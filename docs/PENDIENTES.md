# Pendientes del equipo

Lo que ya está en el repositorio y lo que **solo ustedes pueden hacer** (cuentas, mediciones,
capturas, commits). Estado al 14 de diciembre de 2026.

## Estado

| Parte | Estado |
|---|---|
| Código de auth, posts y media | Escrito y **probado** contra PostgreSQL 16 real y un emulador de Cloud Storage |
| Frontend y gateway (nginx) | Escrito; **sin probar en contenedor** (la máquina no tiene Docker) |
| Dockerfiles y docker-compose | Escritos; **sin construir ni ejecutar** |
| Manifiestos de Kubernetes y observabilidad | Escritos y validados de sintaxis; **sin aplicar a un clúster** |
| Terraform | Escrito; **sin `terraform plan/apply`** |
| Documentación de las 7 fases y reporte | Redactada; faltan mediciones, capturas y nombres |

Lo no probado puede necesitar ajustes en el primer despliegue. Es normal: anoten cada
corrección en la bitácora, cuenta como trabajo propio.

## Orden recomendado

1. **Cuenta y crédito**: resuelto. El proyecto se despliega en la cuenta de `vec70rr` (≈ 300 USD de crédito, vence el 25/01/2027). Antes del primer despliegue hay que subir el presupuesto del proyecto (ver `docs/costos.md`).
2. **Instalar** en una laptop: Git, Docker Desktop (y, para Kubernetes local: kind, kubectl, helm).
3. **Subir el código** al repositorio del equipo (abajo, «Repositorio y commits»).
4. **Probar en local**: `docker compose up --build` → <http://localhost:8080>.
5. **Desplegar en GKE** desde Cloud Shell (README, sección 3).
6. **Medir**: prueba de carga, failover, monitor externo; guardar capturas en `evidencias/`.
7. **Llenar** cada `PENDIENTE` de `docs/` con los datos reales.
8. **Ensayar** la demo con `docs/guion-demo.md` y la exposición con `docs/exposicion.md`.
9. **Destruir** la infraestructura al terminar.

## Lo que se necesita de cada integrante

| Qué | Para qué | Quién |
|---|---|---|
| Documento de Arquitectura Inicial (Fases 1 y 2) entregado al docente | Subirlo a `docs/` y cotejar `docs/fase1-...md` y `docs/slo.md` con él | Quien lo tenga |
| Correo de la cuenta de Google que usará | Darle permisos mínimos en el proyecto (`team_developers`) | Los 2 que no son dueños del proyecto |
| Captura de su alerta de presupuesto | Requisito obligatorio del curso desde la Práctica 1 | Cada quien que tenga cuenta de nube |
| Completar su fila de la Práctica 1 (cuenta, alerta, capturas) | `practicas/P01/README.md`, sección 11 | Another_Player y 3nd3r-64 |
| Un SLA oficial verificado con URL y fecha: cómputo, almacenamiento de objetos, balanceador | Tabla de `docs/slo.md` §0 (regla de la Práctica 2) | Uno por servicio |
| Sus commits con su parte del trabajo | La rúbrica revisa el historial; un solo autor vale 0 en repositorio y bitácora | Los 3 |
| Poder explicar su parte en vivo | Preguntas individuales de la exposición | Los 3 |
| ID del proyecto de Google Cloud donde se desplegará | `terraform.tfvars` | vec70rr |
| Otras entregas previas (propuesta, P02) | Mantener coherencia con lo ya entregado al profesor | Quien las tenga |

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

- [ ] Alerta de presupuesto de cada integrante (lista y detalle).
- [ ] Calculadora oficial con la estimación para México (exportada).
- [ ] Páginas oficiales de SLA con fecha visible.
- [ ] `kubectl get nodes,pods -o wide`, `get hpa`, `get networkpolicy`, `get cluster blog-db`.
- [ ] Blog funcionando en la IP pública, con una imagen subida; bucket con el objeto.
- [ ] Swagger UI de los tres servicios.
- [ ] `/api/posts/stats` mostrando particiones y réplica.
- [ ] IAM: permisos de `blog-media` y de los nodos; bucket sin acceso público.
- [ ] Conexión rechazada por NetworkPolicy.
- [ ] Salida completa de k6 y Grafana durante la carga.
- [ ] Antes y después de cada failover, con tiempos.
- [ ] Monitor externo con al menos 24 h de datos.
- [ ] Reporte de facturación final y captura de `terraform destroy`.

Revisen que ninguna captura muestre tokens, contraseñas ni datos de tarjeta.
