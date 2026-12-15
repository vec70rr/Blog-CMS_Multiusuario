# Fase 2 · SLIs, SLOs y presupuesto de error del Blog CMS

Entrega oficial: martes 29 de septiembre de 2026. Ventana de todos los SLOs: **30 días móviles**
(43 200 min). Responsables: _(un integrante por SLO)_ · Revisión: cada cierre de parcial.

## 0. De dónde sale el techo: disponibilidad compuesta

Compromisos tomados de los SLA oficiales vigentes de Google Cloud. El análisis completo, con capturas, está en la
[Práctica 2](../practicas/P02/README.md); el diagrama, en
[arquitectura/dependencias.md](arquitectura/dependencias.md).

| Componente | SLA individual | SLA redundante | Serie / paralelo | Fuente oficial (última modificación) |
|---|---|---|---|---|
| DNS | No se usa (acceso por IP) | — | — | — |
| Balanceador (Cloud Load Balancing) | 99.99 % | 99.99 % | Serie | <https://cloud.google.com/compute/sla> (14/10/2026) |
| Cómputo (nodos de GKE = Compute Engine) | 99.9 % una instancia | 99.99 % instancias en varias zonas | Paralelo entre zonas | <https://cloud.google.com/compute/sla> (14/10/2026) |
| Base de datos (PostgreSQL en el clúster) | Sin SLA propio: corre en los mismos nodos | Primario + réplica en zonas distintas | Incluida en el cómputo | — |
| Objetos (Cloud Storage Standard regional) | 99.9 % | 99.95 % solo en multirregión (fuera de México) | Serie solo para imágenes | <https://cloud.google.com/storage/sla> (14/10/2026) |

La versión vigente del SLA de Compute Engine ya no trata a Querétaro como excepción (solo a
Estocolmo): México tiene 99.99 % en multizona y en balanceo.

Cálculo (serie: se multiplican disponibilidades; ventana de 43 200 min):

- **Sin redundancia** (un solo nodo): 0.9999 × 0.999 × 0.999 = 0.99790 → **99.79 %** → **90.7 min/mes**.
- **Con redundancia** (nodos en dos zonas): 0.9999 × 0.9999 × 0.999 = 0.99880 → **99.88 %** → **51.8 min/mes**.
- Solo lectura de publicaciones (no toca Cloud Storage): 0.9999 × 0.9999 = **99.98 %** → 8.6 min/mes.

El eslabón débil es el almacenamiento de objetos regional (99.9 %): aporta 43.2 de los 51.8
minutos. Subirlo a multirregión (99.95 %) sacaría los datos de México, así que se acepta. El
plano de control de GKE zonal (99.5 %, <https://cloud.google.com/kubernetes-engine/sla>)
**no está en serie** con las peticiones: si falla, la aplicación sigue atendiendo, pero no
hay autoescalado ni reprogramación de pods mientras dure.

Arquitectura inicial (Fases 1–2): Cloud Run 99.95 % × Cloud SQL `db-f1-micro` **sin
compromiso** × Cloud Storage 99.9 %. Las instancias de Cloud SQL sin alta disponibilidad no
están cubiertas por el SLA; con alta disponibilidad (99.95 %) el compuesto sería 99.80 %.

Además del proveedor, nuestras propias fallas (despliegues, errores de configuración, bugs)
gastan disponibilidad. Por eso los objetivos quedan **por debajo** del 99.88 %.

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
- **Verificación externa:** prevista con un monitor sintético sobre
  `GET http://IP/api/posts?limit=1` para detectar lo que Prometheus no ve (caída del
  balanceador o del clúster completo). No se dejó activo; en las mediciones esa función la
  cumplieron k6 y la sonda de failover, que corrieron desde fuera de Google Cloud.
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
| Disponibilidad | sin 5xx ÷ peticiones a /api | Microservicios (Prometheus) + sonda externa | 30 d | 99.5 % | 216 min | 108 / 216 min | Prometheus, Grafana, k6 |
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

El sistema no estuvo encendido 30 días (el clúster se crea para probar y se destruye), así
que la ventana de 30 d no se pudo medir completa. Lo que sí se midió en GKE, durante las dos
pruebas de carga y los tres failover, con los mismos SLI:

| SLO | Objetivo | Medido | ¿Cumple? | Fuente |
|---|---|---|---|---|
| Disponibilidad | 99.5 % | 99.99 % en ambas pruebas de carga (12 fallas de 81 438 y 12 de 102 902); 99.6 % y 99.6 % durante los failover de base y de nodo (1 falla en ~250 peticiones cada uno); 100 % al matar un pod | Sí | k6, sonda externa |
| Latencia | 95 % < 500 ms | p95 = 202 ms (prueba 1) y 460 ms (prueba 2) | Sí | k6 |
| Publicaciones | 99 % | 100 % en ambas pruebas; 1 publicación fallida de 88 durante el failover del primario | Sí | k6, sonda externa |

Presupuesto de error: los 24 errores de las pruebas de carga equivalen al 0.01 % de las
peticiones, el 2 % del presupuesto de 0.5 %. El evento que más presupuesto consumió fue el
failover de la base (una escritura perdida en una ventana de ~3 s). Detalle y capturas en
[fase3-4](fase3-4-particion-elasticidad-balanceo.md) y [fase7](fase7-microservicios.md).
