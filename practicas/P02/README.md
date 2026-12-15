# Práctica 2 — Acuerdo de nivel de servicio: análisis de un SLA real y diseño de los SLOs del proyecto

**Sistemas Distribuidos · 7CV1 · Semestre 27/1 · ESCOM-IPN**
**Integrante:** Hernández Vargas Uriel Yair (`3nd3r-64`) · **Proveedor:** Google Cloud · **Servicio analizado:** Cloud Storage
**Fecha de las evidencias:** 14 de diciembre de 2026 (ver «Nota sobre fechas» al final)

> Las capturas están en `evidencias/P02/`. Todas las cifras de SLA se tomaron de la página
> oficial del contrato vigente, con URL y fecha de consulta. El documento de SLOs del proyecto
> es [`docs/slo.md`](../../docs/slo.md), enlazado desde [`docs/fase2.md`](../../docs/fase2.md).

---

## 1. Tabla 1. Anatomía del SLA (una fila por servicio e integrante)

| Integrante | Servicio y URL (fecha) | Compromiso por configuración | Definición de inactividad | Exclusiones | Créditos | Reclamación | Min/mes permitidos |
|---|---|---|---|---|---|---|---|
| 3nd3r-64 | **Cloud Storage** · <https://cloud.google.com/storage/sla> · última modificación 14/10/2026 · consultado 14/12/2026 | Standard multirregión o birregión ≥ 99.95 % · **Standard regional ≥ 99.9 %** (el del proyecto) · Nearline/Coldline/Archive regional ≥ 99.0 %. Solo Estocolmo tiene cifras menores (regional 99.5 %) | No mide minutos caídos sino **tasa de error**: *Monthly Uptime Percentage* = 100 % − promedio de las tasas de error de cada periodo de **5 minutos** del mes. Tasa de error = peticiones válidas con respuesta HTTP 5xx ÷ peticiones válidas. Las peticiones repetidas solo cuentan si respetan la espera exponencial (de 1 s a 32 s) | (a) Funciones en vista previa; (b) funciones excluidas en la documentación; (c) errores por causas fuera del control razonable de Google; software o hardware del cliente o de terceros; abusos que violen el contrato; cuotas de la consola | Para Standard regional: 99.0 % a < 99.9 % → **10 %**; 95.0 % a < 99.0 % → **25 %**; < 95.0 % → **50 %** de la factura mensual del servicio afectado. Tope: 50 %. Se abonan a facturas futuras | Avisar a soporte técnico dentro de **30 días** desde que se tiene derecho; si no, se pierde. El crédito se aplica en un plazo de 60 días. Es el **remedio único y exclusivo** | 99.95 % → 21.6 · **99.9 % → 43.2** · 99.0 % → 432 |
| vec70rr | **Compute Engine** (cómputo y balanceo) · <https://cloud.google.com/compute/sla> · última modificación 14/10/2026 · consultado 15/12/2026 | Nivel Premium, todas las regiones salvo Estocolmo (incluye México): instancias en varias zonas ≥ 99.99 % · instancia individual de la familia optimizada para memoria ≥ 99.95 % · **instancia individual de las demás familias ≥ 99.9 %** · balanceo ≥ 99.99 %. Nivel Standard: multizona y balanceo ≥ 99.9 % | *Downtime*: pérdida de conectividad externa o de acceso al disco persistente de la instancia (en multizona, de **todas** las instancias en ejecución); en balanceo, pérdida de conectividad externa con todos los backends sanos por falla de Google. Cuenta solo en periodos de **uno o más minutos consecutivos**; los cortes de menos de un minuto no cuentan. Medición: mes calendario por proyecto y región, o por instancia | (a) Funciones en vista previa; (b) funciones excluidas en la documentación; (c) errores (i) fuera del control razonable de Google, (ii) por software o hardware del cliente o de terceros, (iii) por abusos que violen el contrato, (iv) por cuotas del sistema o de la consola. Una caída de VPN administrada no cuenta (tiene su propio SLA) | Multizona y balanceo (Premium): 99.00 % a < 99.99 % → **10 %**; 95 % a < 99 % → **25 %**; < 95 % → **100 %**. Instancia individual: 95 % a < 99.9 % → 10 %; 90 % a < 95 % → 25 %; < 90 % → 100 %. Tope: lo facturado por el servicio ese mes; crédito para facturas futuras | Avisar a soporte técnico en **60 días** y entregar **registros con fecha y hora de cada periodo de inactividad**; si no, se pierde el derecho. Se aplica en 60 días. **Remedio único y exclusivo** | 99.99 % → 4.3 · 99.95 % → 21.6 · **99.9 % → 43.2** |
| *(por asignar)* | **Cloud SQL** (base de datos gestionada, arquitectura inicial) · <https://cloud.google.com/sql/sla> · última modificación 03/10/2025 | Enterprise Plus con alta disponibilidad ≥ 99.99 % · Enterprise con alta disponibilidad ≥ 99.95 % · **sin alta disponibilidad: no hay compromiso** | Todas las peticiones válidas a una instancia con alta disponibilidad fallan durante un minuto consecutivo; el mantenimiento programado no cuenta en Enterprise | Las mismas, más funciones obsoletas y reinicios hechos por el cliente | Enterprise Plus: 99.0 % a < 99.99 % → 10 %; 95 % a < 99 % → 25 %; < 95 % → 100 % | Avisar en **30 días**. Remedio único | 99.99 % → 4.3 · 99.95 % → 21.6 |

La fila de Cloud SQL sigue «por asignar»: la verificó 3nd3r-64 para la tabla 2, y su dueño debe tomar su captura (`P02_B1_<servicio>_<usuario>.png`) y subirla con su propio commit.

**Cálculos de mi servicio (Cloud Storage Standard regional, 99.9 %):**

- Inactividad permitida: (1 − 0.999) × 43 200 min = **43.2 min al mes**.
- Crédito con disponibilidad de 99.0 % sobre una factura de 100 USD: 99.0 % cae en el escalón
  «99.0 % a < 99.9 %» → 10 % → **10 USD** de crédito en facturas futuras.
- **Región de México:** el contrato vigente **no distingue a Querétaro**; la única región con
  cifras menores es Estocolmo. El compromiso para `northamerica-south1` es el general: 99.9 %.
- Sin región doble dentro de México: para llegar a 99.95 % habría que usar una ubicación
  multirregión o birregión, y eso saca una copia de los datos del país.

Evidencia: `P02_B1_cloud-storage_3nd3r-64.png` (título y compromisos) y
`P02_B1_cloud-storage_3nd3r-64_fecha.png` (exclusiones y fecha de última modificación).

![SLA de Cloud Storage](../../evidencias/P02/P02_B1_cloud-storage_3nd3r-64.png)
![Fecha de modificación](../../evidencias/P02/P02_B1_cloud-storage_3nd3r-64_fecha.png)

**Cálculos de vec70rr (Compute Engine, contrato del 14/10/2026):**

- Inactividad permitida en un mes de 30 días (43 200 min): multizona y balanceo 99.99 % → **4.3 min**;
  instancia individual optimizada para memoria 99.95 % → **21.6 min**; instancia individual 99.9 % → **43.2 min**.
- Crédito con disponibilidad de 99.0 % sobre una factura de 100 USD: en multizona o balanceo cae en
  «99.00 % a < 99.99 %» → 10 % → **10 USD**; en instancia individual cae en «95 % a < 99.9 %» → 10 % →
  **10 USD**. En los dos casos es crédito para facturas futuras, no un reembolso.
- **Región de México:** la versión vigente solo distingue a **Estocolmo** (multizona y balanceo de 99.95 %).
  Querétaro (`northamerica-south1`) tiene ya los compromisos generales: 99.99 % multizona y 99.99 % en balanceo.
  La versión del 4 de marzo de 2025, que cita el enunciado, sí listaba a México con 99.95 % (ver el hallazgo de abajo).
- Para el proyecto del equipo cuenta la cifra de **multizona**: los nodos de GKE están repartidos en las zonas
  `northamerica-south1-a` y `-b`, así que el cómputo entra en «Instances in Multiple Zones».

Evidencia: `P02_B1_compute-engine_vec70rr.png` (título y compromiso multizona) y
`P02_B1_compute-engine_vec70rr_fecha.png` (exclusiones y fecha de última modificación).

![SLA de Compute Engine](../../evidencias/P02/P02_B1_compute-engine_vec70rr.png)
![Exclusiones y fecha del SLA de Compute Engine](../../evidencias/P02/P02_B1_compute-engine_vec70rr_fecha.png)

**Hallazgo.** El enunciado de la práctica cita la versión del 4 de marzo de 2025 del SLA de
Compute Engine, donde Querétaro tenía un compromiso menor (multizona 99.95 %). En la versión
vigente (14 de octubre de 2026) esa excepción ya solo aplica a Estocolmo: **México tiene
ahora 99.99 % en multizona y en balanceo**. Por eso los cálculos de abajo usan 99.99 %.

## 2. Tabla 2. Disponibilidad compuesta del proyecto

Diagrama de dependencias: [`docs/arquitectura/dependencias.md`](../../docs/arquitectura/dependencias.md).

| Componente | SLA individual | SLA redundante | En serie o paralelo | Costo extra de la redundancia (USD/mes) |
|---|---|---|---|---|
| DNS | No se usa (acceso por IP pública) | — | — | 0 |
| Balanceador (Cloud Load Balancing) | 99.99 % | 99.99 % (ya es redundante) | Serie | 0 |
| Cómputo (nodos de GKE = instancias de Compute Engine) | 99.9 % (una instancia) | 99.99 % (instancias en dos zonas) | Paralelo entre zonas; en serie con lo demás | ≈ 46 (una segunda VM de 2 vCPU / 4 GB en México, calculadora de la Práctica 1) |
| Base de datos (PostgreSQL dentro del clúster) | Sin SLA propio: corre en los mismos nodos | Primario + réplica en zonas distintas | Incluida en el cómputo | 0 (usa los mismos nodos) |
| Objetos (Cloud Storage Standard regional) | 99.9 % | 99.95 % solo en multirregión, fuera de México | Serie, solo para imágenes | No se toma: rompe la residencia de datos |
| **Compuesto sin / con redundancia** | **99.79 %** | **99.88 %** | | |
| **Minutos al mes sin / con redundancia** | **90.7 min** | **51.8 min** | | |

Cálculo (serie = se multiplican las disponibilidades; ventana de 43 200 min):

- Sin redundancia: 0.9999 × 0.999 × 0.999 = 0.99790 → 0.210 % × 43 200 = **90.7 min**.
- Con redundancia: 0.9999 × 0.9999 × 0.999 = 0.99880 → 0.120 % × 43 200 = **51.8 min**.
- Solo lectura de publicaciones (no toca Cloud Storage): 0.9999 × 0.9999 = 99.98 % → 8.6 min.

Arquitectura inicial (Cloud Run + Cloud SQL `db-f1-micro` + Cloud Storage): Cloud Run 99.95 %
× Cloud SQL **sin compromiso** × Cloud Storage 99.9 %. Con la base sin SLA no hay compuesto
que prometer; con Cloud SQL Enterprise en alta disponibilidad sería 0.9995 × 0.9995 × 0.999 =
99.80 % (86.4 min), a un costo de 111.29 USD/mes solo por la base.

**Eslabón débil:** el almacenamiento de objetos regional (99.9 %). Aporta 43.2 de los 51.8
minutos permitidos. Reforzarlo dentro de México no es posible con un solo proveedor; la
alternativa está en la pregunta 3.

El plano de control de GKE zonal (99.5 %, <https://cloud.google.com/kubernetes-engine/sla>,
modificado el 14/10/2026) no está en serie con las peticiones: si falla, la aplicación sigue
atendiendo pero no hay autoescalado ni reprogramación de pods.

## 3. Tabla 3. SLOs del proyecto

| SLO | SLI (buenos ÷ válidos) | Punto de medición | Ventana | Objetivo | Presupuesto (min) | Alertas (50 % / 100 %) | Herramienta |
|---|---|---|---|---|---|---|---|
| Disponibilidad | Peticiones a `/api` sin 5xx ÷ peticiones a `/api` (sin `/healthz`, `/readyz`, `/metrics`) | Cada microservicio + monitor externo | 30 d | 99.5 % | 216 | 108 / 216 min | Prometheus, Grafana, UptimeRobot |
| Latencia p95 | Peticiones en < 500 ms ÷ peticiones válidas (sin la subida de imágenes) | Cada microservicio | 30 d | 95 % | 5 % de las peticiones | 2.5 % / 5 % | Prometheus, Grafana, k6 |
| De dominio | `POST /api/posts` con 201 ÷ (201 + 5xx) | posts-service | 30 d | 99 % | 1 % de las publicaciones | 0.5 % / 1 % | Prometheus |

Comprobaciones: el objetivo de 99.5 % es menor que el compuesto con redundancia (99.88 %) y
que el compuesto sin ella (99.79 %); deja 216 − 51.8 = 164 minutos al mes para nuestras
propias fallas. Definición completa, política y OpenSLO en [`docs/slo.md`](../../docs/slo.md).

## 4. Cláusula de SLA del equipo

> **Compromiso.** El servicio Blog CMS estará disponible al menos el **99.0 %** de cada mes
> calendario. **Indisponibilidad:** periodo de cinco o más minutos consecutivos en que el
> monitor externo no obtiene respuesta correcta de `GET /api/posts`. **Exclusiones:** ventana
> de mantenimiento anunciada (domingos 02:00–04:00, hora del centro de México); fallas de la
> red o del equipo del cliente; uso que exceda los límites de peticiones publicados; fuerza
> mayor y fallas regionales del proveedor de nube. **Créditos:** 10 % de la mensualidad si la
> disponibilidad fue de 95.0 % a menos de 99.0 %; 25 % si fue menor a 95.0 %. **Reclamación:**
> por escrito dentro de los 30 días siguientes al mes afectado, indicando fechas y horas. El
> crédito es la única compensación.

El SLO interno (99.5 %, 216 min) es más exigente que el SLA (99.0 %, 432 min) porque la
diferencia es el margen para detectar y corregir un problema antes de incumplirle al cliente.

## 5. Preguntas de análisis

**1. Una falla que nos deja fuera de servicio y no cuenta para el proveedor.** Un despliegue
con una variable de entorno equivocada (por ejemplo, el nombre del bucket) hace que
media-service responda 503 a cada subida de imagen. Para Google no pasó nada: Cloud Storage
contesta bien a quien le pregunta correctamente, y su SLA solo cuenta errores 5xx **suyos**
sobre peticiones válidas; además excluye de forma expresa los errores causados por el software
del cliente. La falla cae de nuestro lado de la responsabilidad compartida. La detectaría el
SLI de disponibilidad (peticiones a `/api` sin 5xx), que mide en nuestros servicios y no en
los de Google.

**2. Crédito por una caída de 8 horas.** Ocho horas son 480 de 43 200 minutos: disponibilidad
de 98.89 %, que cae en el escalón de 25 %. Con la arquitectura inicial (12.95 USD/mes en la
calculadora), si lo caído fuera Cloud Storage el crédito sería 25 % de su factura de 0.13 USD:
**3 centavos**. Con la arquitectura final, si lo caído fueran los nodos (≈ 98 USD/mes de
cómputo), 25 % son **≈ 24 USD**, y solo si la falla cumple la definición del contrato y la
reclamamos con registros. Del otro lado, un blog con 5 000 peticiones al día pierde en 8 horas
un tercio de las visitas del día, y si la caída coincide con una publicación importante pierde
sobre todo la confianza de autores y lectores, que no tiene precio de lista. El SLA no es un
seguro porque compensa una fracción de lo que pagamos al proveedor, nunca lo que perdimos, y
solo como crédito para seguir comprándole.

**3. 99.99 % y residencia en México.** Con el contrato vigente el cómputo ya no es el
problema: Compute Engine promete 99.99 % en multizona y en balanceo también en Querétaro. El
límite son los datos. Para la base se necesita Cloud SQL Enterprise Plus en alta disponibilidad
(99.99 %); para los objetos, el bucket regional se queda en 99.9 % y no existe una segunda
región de Google en el país para formar una ubicación birregión. La salida es poner los objetos
en paralelo en dos proveedores con región en México (un bucket en Google y otro en Azure
Mexico Central o AWS mx-central-1) y leer del que responda: 1 − (0.001 × 0.001) = 99.9999 %.
Aun así el compuesto en serie sería 0.9999 × 0.9999 × 0.9999 × 0.999999 ≈ 99.97 %: cada
eslabón de 99.99 % en serie baja el total, así que **99.99 % de extremo a extremo exige que
cada capa prometa más que 99.99 %** o duplicar todo el sistema en dos proveedores. Costo
mínimo estimado: base en alta disponibilidad (más de 111 USD/mes, la opción más barata con
SLA que cotizamos en la Práctica 1), segunda VM (≈ 46 USD/mes) y el segundo bucket (centavos
más el tráfico de réplica): del orden de **170 a 200 USD/mes** frente a los 12.95 iniciales.

**4. Por qué el SLO no puede superar el compuesto.** El compuesto es lo máximo que la
infraestructura promete aunque nuestro código fuera perfecto; un SLO mayor sería prometer más
de lo que nos prometen a nosotros. Con 99.88 % de techo, un SLO de 99.9 % se incumpliría en un
mes en que Google cumpliera exactamente su contrato. Dos cambios que suben el techo:
(a) pasar de una instancia a nodos en dos zonas, de 99.79 % a 99.88 %, por ≈ 46 USD/mes (ya
incluido en el diseño final); (b) quitar los objetos de la ruta crítica: servir las imágenes
con caché en el gateway o en una CDN para que una falla de Cloud Storage no afecte a lo ya
publicado; así casi todas las peticiones dependen solo de balanceador y cómputo (99.98 %),
con costo cercano a cero en nginx o de unos dólares al mes con Cloud CDN.

**5. Incidente: Cloudflare, 18 de noviembre de 2025.** Según el informe público, un cambio de
permisos en una base de datos duplicó el tamaño de un archivo de configuración del sistema de
gestión de bots; el archivo superó un límite del software que enruta el tráfico y su red
empezó a devolver errores 5xx hacia las 11:20 UTC. El tráfico principal se recuperó alrededor
de las 14:30 UTC y todo quedó normal a las 17:06 UTC. ¿Lo cubre el SLA? El de Cloudflare solo
compensa a planes de pago y con créditos; el de Google no cubriría nada, porque para Google
sería una falla de un tercero. Nuestro proyecto no usa Cloudflare, pero si estuviera delante
del gateway, el primero en verlo habría sido el **monitor sintético externo** (en menos de 5
minutos), ya que las peticiones ni siquiera llegarían a nuestros servicios y Prometheus no
vería errores. Unos 190 minutos de impacto principal habrían consumido el **88 % del
presupuesto de error** del mes (190 de 216 min).

**6. 80 % del presupuesto consumido en la primera semana.** No se despliega la función el
viernes. La política de `docs/slo.md` congela las funciones nuevas al agotarse el presupuesto,
y con 80 % consumido quedan 43 minutos para tres semanas: un solo despliegue fallido lo agota.
La alerta del 50 % ya debió disparar la revisión. Decide el responsable del SLO: la semana se
dedica a corregir la causa de lo consumido; la función se despliega cuando la ventana móvil
recupere al menos el 25 % del presupuesto, o antes solo si es una corrección de confiabilidad.

## 6. Lista de verificación

- [x] Cifras tomadas del contrato vigente, con URL y fecha de consulta
- [x] Captura del SLA con título, proveedor y fecha de última modificación
- [x] Disponibilidad compuesta con y sin redundancia, con el cálculo a la vista
- [x] SLO menor que el compuesto; SLA del equipo menos exigente que el SLO
- [x] `docs/slo.md` enlazado desde `docs/fase2.md`
- [x] Sin credenciales en capturas ni archivos
- [x] Captura del SLA de Compute Engine (vec70rr)
- [ ] Captura y commit del SLA de Cloud SQL (integrante por asignar)
- [ ] Bonus: monitor sintético con 24 h de datos (se activará cuando el sistema tenga URL pública)

## 7. Conclusiones

Leer el contrato completo cambió dos cifras que dábamos por buenas. La primera: Cloud Storage
no mide «minutos caído» sino tasa de error en ventanas de cinco minutos, y exige reintentos
con espera exponencial para que un error cuente. La segunda: la excepción de México en el SLA
de Compute Engine que cita el enunciado ya no existe en la versión de octubre de 2026, lo que
sube el techo del proyecto de 99.80 % a 99.88 %. También quedó claro que la base de datos
barata de la arquitectura inicial no tenía ningún compromiso, y que el eslabón débil del
diseño final no es nuestro clúster sino el almacenamiento de objetos regional.

## 8. Referencias

- Beyer, B., Jones, C., Petoff, J. y Murphy, N. (2016). *Site Reliability Engineering*, cap. 4. O'Reilly. https://sre.google/sre-book/service-level-objectives/
- Cloudflare. (2025, 18 de noviembre). *Cloudflare outage on November 18, 2025*. https://blog.cloudflare.com/18-november-2025-outage/
- Google Cloud. (2026, 14 de octubre). *Cloud Storage Service Level Agreement (SLA)*. https://cloud.google.com/storage/sla (consultado el 14 de diciembre de 2026)
- Google Cloud. (2026, 14 de octubre). *Compute Engine Service Level Agreement (SLA)*. https://cloud.google.com/compute/sla (consultado el 14 y el 15 de diciembre de 2026)
- Google Cloud. (2026, 14 de octubre). *Google Kubernetes Engine Service Level Agreement (SLA)*. https://cloud.google.com/kubernetes-engine/sla (consultado el 14 de diciembre de 2026)
- Google Cloud. (2026, 14 de octubre). *Cloud Run Service Level Agreement (SLA)*. https://cloud.google.com/run/sla (consultado el 14 de diciembre de 2026)
- Google Cloud. (2025, 3 de octubre). *Cloud SQL Service Level Agreement (SLA)*. https://cloud.google.com/sql/sla (consultado el 14 de diciembre de 2026)
- OpenSLO. (2026). *OpenSLO Specification*. https://openslo.com/

## 9. Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude Code (Anthropic) | Consultar las páginas oficiales de SLA, tomar las capturas, hacer los cálculos y redactar el borrador de este reporte y de `docs/slo.md`. Las cifras se cotejaron contra el texto del contrato. |
| Claude (vec70rr) | Consulta e investigación sobre las herramientas y servicios usados . |

## 10. Contribución

| Integrante | Qué hizo |
|---|---|
| 3nd3r-64 (Hernández Vargas Uriel Yair) | SLA de Cloud Storage (tabla 1 y capturas); tablas 2 y 3; cláusula de SLA; respuestas 1–6; `docs/slo.md` y `docs/fase2.md` |
| vec70rr (Hernández Ramírez Lizandro) | SLA de Compute Engine (fila de la tabla 1, cálculos y capturas `P02_B1_compute-engine_vec70rr*.png`) |
| Another_Player (González Tetuán Héctor David) | *(por completar: su SLA y su captura)* |

## Nota sobre fechas

La sesión del curso fue el 15 de septiembre de 2026 y la entrega el 21 de septiembre; este
trabajo se hizo el **14 de diciembre de 2026** con la prórroga del docente, y así aparece en
las fechas de consulta y en la bitácora.
