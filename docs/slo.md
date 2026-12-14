# Fase 2 · SLIs, SLOs y presupuesto de error del Blog CMS

Entrega oficial: martes 29 de septiembre de 2026. Ventana de todos los SLOs: **30 días móviles**
(43 200 min). Responsables: _(un integrante por SLO)_ · Revisión: cada cierre de parcial.

## 0. De dónde sale el techo: disponibilidad compuesta

Compromisos de los SLA del proveedor para la región de México.
**PENDIENTE (regla de la Práctica 2): cada integrante debe abrir la página oficial de su
servicio, confirmar la cifra vigente y anotar URL y fecha de consulta; sin eso la cifra no vale.**

| Componente | SLA individual | SLA redundante | Serie / paralelo | Fuente oficial | Consultado |
|---|---|---|---|---|---|
| DNS | No se usa (acceso por IP) | — | — | — | — |
| Balanceador (Cloud Load Balancing) | 99.95 % | 99.95 % | Serie | cloud.google.com/compute/sla | PENDIENTE |
| Cómputo (nodos de GKE = Compute Engine) | 99.9 % una instancia | 99.95 % varias zonas (Querétaro) | Paralelo entre zonas | cloud.google.com/compute/sla | PENDIENTE |
| Base de datos (PostgreSQL en el clúster) | Sin SLA propio: depende del cómputo | Primario + réplica en zonas distintas | Paralelo | — | — |
| Objetos (Cloud Storage regional) | 99.9 % | 99.95 % (multirregión, no usado) | Serie solo para imágenes | cloud.google.com/storage/sla | PENDIENTE |

Cálculo (serie: se multiplican disponibilidades):

- **Sin redundancia** (un solo nodo): 0.9995 × 0.999 × 0.999 = 0.99750 → **99.75 %** → 0.25 % × 43 200 = **108 min/mes**.
- **Con redundancia** (nodos en dos zonas): 0.9995 × 0.9995 × 0.999 = 0.99800 → **99.80 %** → **86 min/mes**.
- Solo lectura de publicaciones (no toca Cloud Storage): 0.9995 × 0.9995 = **99.90 %** → 43 min/mes.

El eslabón débil es el almacenamiento de objetos regional (99.9 %). Subirlo a multirregión
(99.95 %) sacaría los datos de México, así que se acepta. El plano de control de GKE zonal
(99.5 %) **no está en serie** con las peticiones: si falla, la aplicación sigue atendiendo,
pero no hay autoescalado ni reprogramación de pods mientras dure.

Además del proveedor, nuestras propias fallas (despliegues, errores de configuración, bugs)
gastan disponibilidad. Por eso los objetivos quedan **por debajo** del 99.80 %.

---

## SLO 1 — Disponibilidad de la API

- **Servicio:** API pública del blog detrás del balanceador (`/api/auth`, `/api/posts`, `/api/media`).
- **SLI (definición):** proporción de peticiones válidas respondidas sin error 5xx.
  - *Evento válido:* toda petición a `/api/*`. Se excluyen `/healthz`, `/readyz` y `/metrics`.
  - *Evento bueno:* respuesta 2xx, 3xx o 4xx (un 4xx es error del cliente, no del servicio).
- **SLI (implementación):**
  `1 − sum(rate(http_requests_total{status="5xx"}[30d])) / sum(rate(http_requests_total[30d]))`
  medido en cada microservicio con Prometheus (regla `blog:availability:ratio_5m` para la vista corta).
- **Objetivo (SLO):** **99.5 %**.
- **Presupuesto de error:** 0.5 % × 43 200 min = **216 min** por ventana.
- **Alertas:** aviso al consumir 50 % (108 min); crítica al 100 % (216 min). En Prometheus:
  `DisponibilidadBajoSLO` (disponibilidad de 5 min < 99.5 % durante 5 min).
- **Verificación externa:** monitor sintético gratuito (UptimeRobot, cada 5 min) sobre
  `GET http://IP/api/posts?limit=1`. Detecta lo que Prometheus no ve: caída del balanceador
  o del clúster completo.
- **Política:** al agotarse el presupuesto se congelan los despliegues de funciones nuevas
  hasta recuperar el 25 %; solo se despliegan correcciones de confiabilidad. Decide el
  responsable del SLO.

## SLO 2 — Latencia de la API

- **SLI (definición):** proporción de peticiones válidas respondidas en menos de 500 ms.
  - *Evento válido:* igual que en el SLO 1, excluyendo `POST /api/media` (subir una imagen de
    5 MB depende de la red del usuario).
  - *Evento bueno:* duración medida en el servidor < 0.5 s.
- **SLI (implementación):**
  `sum(rate(http_request_duration_seconds_bucket{le="0.5",handler!="/api/media"}[30d])) / sum(rate(http_request_duration_seconds_count{handler!="/api/media"}[30d]))`
  (el `handler="/api/media"` es solo la subida; la descarga es `/api/media/{media_id}` y sí cuenta).
- **Objetivo (SLO):** **95 %** de las peticiones en < 500 ms (equivale a p95 < 500 ms).
- **Presupuesto de error:** 5 % de las peticiones de la ventana pueden ser lentas.
- **Alertas:** `LatenciaBajoSLO` (menos del 95 % bajo 500 ms durante 5 min); aviso al 50 %
  del presupuesto, crítica al 100 %.
- **Verificación:** umbral `http_req_duration: p(95)<500` de la prueba de carga k6.
- **Política:** si se agota, la siguiente iteración se dedica a rendimiento (índices, réplicas,
  límites de CPU) antes que a funciones.

## SLO 3 — Publicaciones creadas con éxito (SLI de dominio)

- **SLI (definición):** proporción de intentos válidos de publicar que terminan guardados.
  - *Evento válido:* `POST /api/posts` con token válido y datos correctos (se excluyen 401 y 422).
  - *Evento bueno:* respuesta 201.
- **SLI (implementación):**
  `sum(rate(http_requests_total{handler="/api/posts",method="POST",status="2xx"}[30d])) / sum(rate(http_requests_total{handler="/api/posts",method="POST",status=~"2xx|5xx"}[30d]))`
- **Objetivo (SLO):** **99 %**.
- **Presupuesto de error:** 1 de cada 100 publicaciones puede fallar (por ejemplo, durante
  los segundos que tarda en promoverse la réplica de la base).
- **Alertas:** aviso al 50 % y crítica al 100 % del presupuesto.
- **Política:** una publicación perdida es peor que una lectura lenta; si se agota, se revisa
  primero la base de datos (failover, conexiones) antes de cualquier otro trabajo.

## Tabla resumen (Tabla 3 de la Práctica 2)

| SLO | SLI (buenos ÷ válidos) | Punto de medición | Ventana | Objetivo | Presupuesto | Alertas 50 % / 100 % | Herramienta |
|---|---|---|---|---|---|---|---|
| Disponibilidad | sin 5xx ÷ peticiones a /api | Microservicios (Prometheus) + monitor externo | 30 d | 99.5 % | 216 min | 108 / 216 min | Prometheus, Grafana, UptimeRobot |
| Latencia p95 | < 500 ms ÷ peticiones a /api | Microservicios (Prometheus) | 30 d | 95 % | 5 % de peticiones | 2.5 % / 5 % | Prometheus, Grafana, k6 |
| De dominio | POST /api/posts 201 ÷ (201 + 5xx) | posts-service | 30 d | 99 % | 1 % de publicaciones | 0.5 % / 1 % | Prometheus |

## SLO 1 en formato OpenSLO (extra)

```yaml
apiVersion: openslo/v1
kind: SLO
metadata:
  name: blog-api-disponibilidad
  displayName: Disponibilidad de la API del blog
spec:
  description: Peticiones válidas a /api respondidas sin error 5xx
  service: blog-cms
  indicator:
    metadata:
      name: peticiones-sin-5xx
    spec:
      ratioMetric:
        counter: true
        good:
          metricSource:
            type: Prometheus
            spec:
              query: sum(http_requests_total{status!="5xx"})
        total:
          metricSource:
            type: Prometheus
            spec:
              query: sum(http_requests_total)
  timeWindow:
    - duration: 30d
      isRolling: true
  budgetingMethod: Occurrences
  objectives:
    - displayName: Objetivo mensual
      target: 0.995
```

## Cláusula de SLA que ofreceríamos a un cliente

> **Compromiso.** El servicio Blog CMS estará disponible al menos el **99.0 %** de cada mes
> calendario. **Indisponibilidad:** periodo de cinco o más minutos consecutivos en que el
> monitor externo no obtiene respuesta correcta de `GET /api/posts`. **Exclusiones:** ventana
> de mantenimiento anunciada (domingos 02:00–04:00, hora del centro de México); fallas de la
> red o del equipo del cliente; uso que exceda los límites de peticiones publicados; fuerza
> mayor y fallas regionales del proveedor de nube. **Créditos:** 10 % de la mensualidad si la
> disponibilidad fue de 95.0 % a menos de 99.0 %; 25 % si fue menor a 95.0 %. **Reclamación:**
> por escrito dentro de los 30 días siguientes al mes afectado, indicando fechas y horas. El
> crédito es la única compensación.

El SLO interno (99.5 %, 216 min) es más exigente que el SLA (99.0 %, 432 min): la diferencia
es el margen para detectar y corregir un problema antes de incumplirle al cliente.

## Cumplimiento medido

PENDIENTE: se llena con los datos reales de Prometheus, del monitor externo y de k6 después
de desplegar (ver [reporte-final.md](reporte-final.md), sección 4).
