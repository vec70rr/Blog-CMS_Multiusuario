# Práctica 1 — Modelos de servicio y despliegue: consolas, calculadoras de costos y alertas de presupuesto

**Sistemas Distribuidos · 7CV1 · Semestre 27/1 · ESCOM-IPN**
**Integrante:** Hernández Ramírez Lizandro (`vec70rr`) · **Proveedores:** Google Cloud y Azure for Students
**Fecha de las evidencias:** 5 y 6 de noviembre y 1 de diciembre de 2026 (las capturas muestran esas fechas; ver «Nota sobre fechas» al final)

> Las capturas anotadas están en `evidencias/P01/` y las estimaciones en `evidencias/P01/costos/`. Ninguna captura contiene contraseñas, llaves, tokens ni datos de tarjeta.

---

## 1. Tabla 1. Cuentas (parte de `vec70rr`)

| Integrante | Proveedor | Identificador de cuenta | Unidad de facturación | Región México | Créditos y vencimiento | Correo de alertas |
|---|---|---|---|---|---|---|
| vec70rr | Google Cloud | Proyecto `project-f2034120-f243-47a1-841` (My First Project) | Cuenta de facturación `0158AE-A05AB9-FB119D` ("Mi cuenta de facturación", prueba gratuita) vinculada al proyecto | Sí — `northamerica-south1` (Querétaro), zonas A, B y C | MXN 5,344 (≈ 300 USD) sin usar; vence 25/01/2027 (80 días al 05/11/2026) | lizan.2001@gmail.com (administrador de facturación) |
| vec70rr | Azure | Suscripción "Azure for Students" `a1816194-bc67-4c49-9f43-0d16a27ed21c` (directorio IPN) | Suscripción | Sí — Mexico Central (zonas 1-3) | 100 de 100 USD; vence 05/11/2027 (365 días) | lizan.2001@gmail.com |

Evidencias A1: `P01_A1_gcp_vec70rr_1..3.png`, `P01_A1_azure_vec70rr_1..3.png`.

![A1 GCP](../../evidencias/P01/P01_A1_gcp_vec70rr_1.png)
![A1 GCP región](../../evidencias/P01/P01_A1_gcp_vec70rr_2.png)
![A1 GCP facturación](../../evidencias/P01/P01_A1_gcp_vec70rr_3.png)
![A1 Azure suscripción](../../evidencias/P01/P01_A1_azure_vec70rr_1.png)
![A1 Azure región](../../evidencias/P01/P01_A1_azure_vec70rr_2.png)
![A1 Azure créditos](../../evidencias/P01/P01_A1_azure_vec70rr_3.png)

## 2. Alertas de presupuesto (A2)

| Proveedor | Nombre | Monto | Periodo | Umbrales | Destinatario | Estado al 05/11, 06/11 y 01/12/2026 |
|---|---|---|---|---|---|---|
| Google Cloud | `P1-vec70rr-gcp` | **89 MXN ≈ 5 USD** (la cuenta factura en MXN; tipo de cambio implícito de Google 5,344 MXN / 300 USD = 17.81) | Mensual, todos los proyectos y servicios | 50 %, 90 %, 100 % real y 100 % previsto | Administradores de facturación (lizan.2001@gmail.com) | Gasto $0.00 / $89.00 |
| Azure | `P1-vec70rr-azure` | 5 USD | Mensual, 01/11/2026 – 31/12/2026, ámbito: suscripción | 50 %, 80 %, 100 % real y 100 % previsto | lizan.2001@gmail.com | Gasto 0 (0.00 %), sin alertas disparadas |

- En Google Cloud se **desmarcó "Otros ahorros"** (antes "Promociones y otros") para que el presupuesto mida el consumo del crédito de prueba (`P01_A2_gcp_vec70rr_1b.png`).
- Detalle de umbrales: `P01_A2_gcp_vec70rr_1c.png`, `P01_A2_azure_vec70rr_1b.png` (monto y expiración), `P01_A2_azure_vec70rr_1c.png` (umbrales y destinatario), `P01_A2_azure_vec70rr_1d.png` (Cost alerts vacío).
- **Segunda fecha (06/11/2026):** ambos presupuestos siguen activos con gasto 0.00 y sin alertas disparadas (`P01_A2_gcp_vec70rr_2.png`, `P01_A2_azure_vec70rr_2.png`).
- **Tercera fecha, día de la entrega (01/12/2026):** ambos siguen activos con gasto 0.00 (`P01_A2_gcp_vec70rr_3.png`, `P01_A2_azure_vec70rr_3.png`).

![A2 GCP](../../evidencias/P01/P01_A2_gcp_vec70rr_1.png)
![A2 GCP umbrales](../../evidencias/P01/P01_A2_gcp_vec70rr_1c.png)
![A2 Azure](../../evidencias/P01/P01_A2_azure_vec70rr_1.png)
![A2 Azure umbrales](../../evidencias/P01/P01_A2_azure_vec70rr_1c.png)
![A2 GCP 06/11](../../evidencias/P01/P01_A2_gcp_vec70rr_2.png)
![A2 Azure 06/11](../../evidencias/P01/P01_A2_azure_vec70rr_2.png)
![A2 GCP 01/12](../../evidencias/P01/P01_A2_gcp_vec70rr_3.png)
![A2 Azure 01/12](../../evidencias/P01/P01_A2_azure_vec70rr_3.png)

## 3. Tabla 2. Estimación de la arquitectura de referencia (A3)

Arquitectura: 1 VM Linux 2 vCPU / 4 GB 730 h + 30 GB SSD; BD relacional gestionada mínima + 20 GB; 50 GB de objetos + 100 000 solicitudes/mes; 1 balanceador de aplicación; 100 GB de salida a internet.
**Supuestos propios:** las 100 000 solicitudes se repartieron 50 % escritura / 50 % lectura; balanceador regional con 110 GB procesados. Calculadoras consultadas el 05/11/2026.

### 3.1 Google Cloud (us-central1 Iowa vs northamerica-south1 Querétaro)

| Recurso | Unidad de cobro | Cantidad | Subtotal México (USD/mes) | Subtotal EE. UU. (USD/mes) | ¿Capa gratuita? |
|---|---|---|---|---|---|
| VM E2 personalizada 2 vCPU / 4 GB + 30 GiB SSD PD | vCPU-hora + GB-hora; GB-mes de disco | 730 h, 30 GiB | 46.22 + 5.56 = **51.78** | 42.40 + 5.10 = **47.50** | No (solo e2-micro en regiones de EE. UU.) |
| Cloud SQL MySQL Enterprise `db-standard-1` (1 vCPU, 3.75 GB) + 20 GiB SSD | instancia-hora + GB-mes | 730 h, 20 GiB | **57.36** | **52.71** | No (solo créditos) |
| Cloud Storage Standard | GB-mes + operaciones A/B | 50 GiB, 0.05 M A + 0.05 M B | **1.53** | **1.13** | 5 GB y 5 k/50 k ops solo en us-west1/us-central1/us-east1 |
| Cloud Load Balancing regional (1 regla + 1 proxy) | regla de reenvío-hora + proxy-hora + GB procesado | 730 h, 110 GiB | **39.98** | **38.26** | No |
| Salida a internet (Premium, a Norteamérica) | GB | 100 GiB | **11.88** \* | **11.88** | No |
| **Total mensual / anual** | | | **162.52 / 1,950.28** | **151.48 / 1,817.73** | México **+7.29 %** |

\* La calculadora no ofrece `northamerica-south1` como origen de transferencia; se usó us-central1 (misma tarifa de origen Norteamérica).
Enlaces: [EE. UU.](https://cloud.google.com/products/calculator/estimate-preview/CiRiMTEyMGI4NS0wMjViLTQ2ZWEtYjczYS01OTE1Y2MxZGY0ZjcQAQ%3D%3D) · [México](https://cloud.google.com/products/calculator/estimate-preview/CiRhYWZmZjA2Ny1jMTE3LTQ2ZTYtYjAxNi0xZWZkNTM3NzlmYTYQAQ%3D%3D) · CSV y capturas `costos/P01_A3_gcp_*.csv|png`.

### 3.2 Azure (East US vs Mexico Central)

| Recurso | Unidad de cobro | Cantidad | Subtotal México (USD/mes) | Subtotal EE. UU. (USD/mes) | ¿Capa gratuita? |
|---|---|---|---|---|---|
| VM B2s Linux (2 núcleos, 4 GB) + Premium SSD P4 32 GiB | VM-hora + disco-mes | 730 h, 1 disco | 33.58 + 5.66 = **39.24** | 30.37 + 5.28 = **35.65** | No (lo gratuito es 750 h de B1s) |
| Azure Database for MySQL Flexible, Burstable B1MS (1 vCore, 2 GiB) + 20 GiB | vCore-hora + GB-mes | 730 h, 20 GiB | **16.18** | **14.71** | La calculadora anuncia montos gratis de MySQL Flexible 12 meses para cuentas gratuitas (no verificado para Azure for Students) |
| Blob Storage Hot LRS | GB-mes + 10 k operaciones | 50 GB, 5×10 k escrituras + 5×10 k lecturas | **1.44** | **1.31** | 5 GB LRS (Education Hub) |
| Application Gateway Basic V2 | hora fija de gateway + unidad de capacidad-hora | 730 h, 1 CU | **23.38** | **22.27** | No |
| Salida a internet | GB | 100 GB | **0.00** | **0.00** | Sí: los primeros 100 GB/mes son gratis |
| **Total mensual / anual** | | | **80.24 / 962.90** | **73.93 / 887.19** | México **+8.53 %** |

Exportaciones: `costos/P01_A3_azure_eastus.xlsx` y `costos/P01_A3_azure_mexicocentral.xlsx` (la calculadora de Azure solo genera enlace compartible con sesión iniciada), más capturas `costos/P01_A3_azure_*.png` (resumen + módulo de VM con la región visible).

### 3.3 Estimación preliminar del proyecto

Proyecto del equipo: **Blog/CMS multiusuario en Google Cloud** (proveedor candidato), según el *Documento de Arquitectura Inicial (Fases 1 y 2)*: Cloud Load Balancing (entrada global) → Cloud Run (API del CMS en contenedores) → Cloud SQL PostgreSQL (`db-f1-micro`) + Cloud Storage (multimedia). Región `northamerica-south1` (Querétaro).
**Supuestos de la Fase 1 (tráfico bajo):** 5 000 solicitudes/día (152 083/mes), 400 ms por solicitud, 20 solicitudes concurrentes por instancia, mínimo 0 instancias, 1 vCPU / 512 MiB; BD 730 h con 10 GiB SSD sin alta disponibilidad; 5 GiB de multimedia; 1 regla de reenvío global; 10 GiB/mes de salida a internet. Calculadora consultada el 05/11/2026.

| Recurso | Unidad de cobro | Cantidad | Costo calculadora (USD/mes) | ¿Capa gratuita? | Costo real estimado (USD/mes) |
|---|---|---|---|---|---|
| Cloud Run (servicio, cobro por solicitud) | vCPU-s + GiB-s + solicitudes | 60 833 vCPU-s, 30 417 GiB-s, 152 083 solicitudes | 1.54 | **Sí:** 180 000 vCPU-s, 360 000 GiB-s y 2 M solicitudes al mes | **0.00** |
| Cloud SQL PostgreSQL Enterprise `db-f1-micro` (núcleo compartido) | instancia-hora + GB-mes | 730 h, 10 GiB SSD | 8.32 + 1.85 = **10.18** | No (solo créditos) | 10.18 |
| Cloud Load Balancing global (aplicación externo) | regla de reenvío-hora + GB procesado | 1 regla, 11 GiB | 18.25 + 0.10 = **18.35** | No | 18.35 |
| Salida a internet (Premium, a Norteamérica) | GB | 10 GiB | **1.11** \* | No | 1.11 |
| Cloud Storage Standard | GB-mes | 5 GiB | **0.13** | 5 GB gratis solo en us-west1/us-central1/us-east1, **no** en México | 0.13 |
| **Total mensual / anual** | | | **31.30 / 375.55** | | **29.76 / 357.12** |

\* Igual que en 3.1, la calculadora no acepta `northamerica-south1` como origen de transferencia; se usó us-central1.
Enlace: [estimación del proyecto](https://cloud.google.com/products/calculator/estimate-preview/CiQzZjFmNTJkZC1iMWU4LTQ5NDEtYmJmMi0xYjAzODA4ZjQxMTAQAQ%3D%3D) · `costos/P01_A3_gcp_proyecto_preliminar.csv` y capturas `costos/P01_A3_gcp_proyecto_preliminar*.png`.

**Lectura y decisión del equipo (06/11/2026):** con la arquitectura original, el presupuesto de 5 USD del documento de arquitectura se rebasaba aunque nadie usara el blog, porque el 91 % del costo era fijo: la regla de reenvío del balanceador (18.25) y la instancia de Cloud SQL (10.18). Para economizar los créditos, el equipo decidió:
- **Quitar el balanceador en la Fase 1.** Cloud Run ya da una URL HTTPS, reparte las peticiones entre instancias y escala; el balanceador solo haría falta para un dominio propio, CDN, Cloud Armor o varias regiones. La estimación baja a **12.95 USD/mes** (≈ 11.41 con capa gratuita), es decir, −59 %. Captura: `costos/P01_A3_gcp_proyecto_fase1_sin_balanceador.png` · [enlace](https://cloud.google.com/products/calculator/estimate-preview/CiRkMzE2MGU3MS04MjNjLTRiY2YtYmE1Yi1mMWNhMzhiYjI0YjAQAQ%3D%3D).
- **Mantener `db-f1-micro` sin alta disponibilidad.** La opción más barata con SLA (db-lightweight-1 en HA) cuesta 111.29 USD/mes, casi 11 veces más. Las instancias de núcleo compartido no tienen SLA, y el equipo acepta ese riesgo.
- **Ajustar el presupuesto del proyecto a 214 MXN ≈ 12 USD/mes** (`CMS-fase1-gcp`, solo para el proyecto del blog). `P1-vec70rr-gcp` se queda en 5 USD porque esta práctica lo exige.

Así la Fase 1 consume alrededor del 4 % de los 300 USD de crédito al mes.

## 4. Tabla 3. Modelos de servicio identificados (B1)

| Proveedor | Servicio | Modelo | Administra el proveedor | Administras tú | Unidad de cobro | Capa gratuita | En México |
|---|---|---|---|---|---|---|---|
| Google Cloud | Compute Engine | IaaS | Hardware, virtualización, red física | SO, runtime, app, datos, red lógica | vCPU/GB-hora (por segundo) + GB-mes de disco; e2-medium ≈ 27.75 USD/mes en MX vs 25.46 en Iowa | e2-micro solo en regiones de EE. UU. | Sí |
| Google Cloud | Cloud Run | PaaS | SO, runtime, escalado, parches | Código/contenedor y datos | vCPU-s 0.000024, GiB-s 0.0000025, 0.40/M solicitudes | 180 k vCPU-s, 360 k GiB-s, 2 M solicitudes/mes | Sí (mismo precio nivel 1) |
| Google Cloud | Cloud Run functions | FaaS | Ejecución, escalado a cero | Solo la función | Invocación (0.40/M) + vCPU-s + GiB-s; Build y Artifact Registry aparte | 2 M invocaciones (free tier de Cloud Run) | Sí |
| Google Cloud | GKE | Contenedores | Plano de control | Imágenes, manifiestos, nodos | 0.10 USD/clúster-hora + nodos | 74.40 USD/mes = 1 clúster zonal o Autopilot | Sí (zonas de Compute Engine en MX; no verificado en consola) |
| Google Cloud | Cloud SQL | BD gestionada | Instalación, parches, respaldos | Esquema y datos | vCPU-hora + GiB-hora + GB-mes (MX 0.045017/vCPU-h vs 0.0413 Iowa) | No | Sí |
| Google Cloud | Cloud Storage | Objetos | Durabilidad y replicación | Objetos y permisos | GB-mes + operaciones + salida (MX 0.026 vs Iowa 0.020 USD/GB-mes) | 5 GB, 5 k ops A, 50 k ops B (solo EE. UU.) | Sí |
| Google Cloud | Vertex AI (Gemini Enterprise Agent Platform) | IA gestionada | Modelo, GPU, inferencia | Prompts y datos | USD por 1 M tokens (p. ej. Gemini 3.8 Flash 0.75/3.75 hasta 31/12/2026) | No (créditos) | Sin extremo regional en MX; solo extremo global o multirregión us/eu |
| Azure | Virtual Machines | IaaS | Hardware, virtualización | SO, runtime, app | VM-hora; D2s_v3: 77.38 USD/mes MX vs 70.08 East US | 750 h B1s | Sí, pero D2s_v3 = *NotAvailableForSubscription* para Azure for Students |
| Azure | App Service (Linux) | PaaS | SO, runtime, parches | App y datos | Instancia-mes del plan (B1 13.651 USD/mes en MX) | F1 / 10 apps (Education Hub) | Sí |
| Azure | Functions (Flex Consumption) | FaaS | Ejecución, escalado | Función | 0.40/M ejecuciones + 0.000037/GB-s | 250 k ejecuciones + 100 k GB-s (solo suscripciones de pago) | Sí |
| Azure | AKS | Contenedores | Plano de control | Nodos y cargas | Gratis (sin SLA) o 73 USD/clúster-mes (Standard) + VMs | Nivel Gratis del plano de control | Sí |
| Azure | Azure SQL Database (Hiperescala sin servidor) | BD gestionada | Motor, parches, respaldos | Esquema y datos | 0.0001155 USD/vCore-s + 0.28 USD/GB-mes | No verificado | Sí |
| Azure | Blob Storage | Objetos | Durabilidad | Objetos | GB-mes (Hot LRS 0.0229 en MX) + operaciones | 5 GB LRS | Sí (Archive N/D en MX) |
| Azure | Azure OpenAI (AI Foundry) | IA gestionada | Modelo e inferencia | Prompts y datos | USD por 1 M tokens (GPT-6.1 Terra Global 1/5) | No | Modelos más recientes: "precios no disponibles en la región" |
| — | GitHub (Team/Enterprise) | SaaS | Toda la pila | Uso y configuración | 4 / 21 USD por usuario/mes | Plan Free | N/A |

**SaaS:** no aparece en las consolas de IaaS porque no se despliega en la cuenta del cliente: se contrata por usuario y el proveedor opera toda la pila.

## 5. Las cinco características esenciales del NIST (B2, Google Cloud)

| Característica | Evidencia | Explicación |
|---|---|---|
| Autoservicio bajo demanda | `P01_B2_gcp_vec70rr_1.png` | El asistente de VM permite elegir región, tipo y disco y lanzar con un clic (**Crear**, no se pulsó), sin intervención de nadie del proveedor. |
| Amplio acceso a la red | `P01_B2_gcp_vec70rr_2.png` | Desde Cloud Shell (otro cliente, terminal en el navegador) `gcloud config list` muestra la misma cuenta y proyecto. |
| Agrupación de recursos | `P01_B2_gcp_vec70rr_3.png` | `northamerica-south1` ofrece tres zonas (A, B, C) compartidas por todos los clientes; el cliente no elige el hardware físico. |
| Elasticidad rápida | `P01_B2_gcp_vec70rr_4.png` | El selector de series va de 0.25 a 384 vCPU; cambiar de tamaño es elegir otra opción. |
| Servicio medido | `P01_B2_gcp_vec70rr_5.png` | El informe de facturación desglosa el costo por servicio (MXN 0.00 del 1 al 5 de noviembre) y el crédito restante. |

## 6. Inventario, cero gasto y credenciales (B3)

| Proveedor | Inventario | Gasto del mes | Presupuesto |
|---|---|---|---|
| Google Cloud | Cloud Shell, 05/11/2026 22:42 UTC: 0 VMs, 0 discos, 0 IPs, 0 reglas de reenvío, 0 buckets (`P01_B3_gcp_vec70rr_1.png`) | MXN 0.00; crédito MXN 5,344.19 (`_2`) | Vivo, $0.00/$89.00 (`_3`) |
| Azure | Todos los recursos: 0 de 0 (`P01_B3_azure_vec70rr_1.png`) | 0.00 USD; 100 de 100 USD de crédito (`_2`) | Vivo, 0 (0.00 %) (`_3`) |

Única acción con efecto en la cuenta además de los presupuestos: se **habilitó la API de Compute Engine** en Google Cloud (gratis; crea la red `default` sin costo) para poder abrir el asistente de VM. Cloud Shell se autorizó para usar las credenciales del propio usuario.

### Lista de verificación de seguridad y costos

- [x] Presupuesto con al menos 3 umbrales + pronóstico en cada cuenta (GCP y Azure)
- [x] Correo de alertas anotado (lizan.2001@gmail.com)
- [x] Ningún recurso de cómputo, red ni almacenamiento creado (inventario en 0)
- [x] Gasto del mes 0.00 en ambas cuentas
- [x] Región México identificada en ambos proveedores
- [x] Capturas sin contraseñas, tokens, llaves ni datos de tarjeta
- [x] Segunda captura del presupuesto (06/11/2026, ambos vivos en 0.00)
- [x] Tercera captura del presupuesto (01/12/2026, día de la entrega; ambos vivos en 0.00)
- [ ] Sin archivos `.env`, `.pem` ni JSON de credenciales en el repositorio y GitHub Actions en verde (se verifica al subir al repo)

## 7. Preguntas de análisis

**1. ¿Cuenta compartida del equipo o una por integrante?** Cada proveedor factura a una unidad distinta: en Google Cloud la cuenta de facturación `0158AE-…` paga y el proyecto agrupa recursos; en Azure la suscripción es a la vez frontera de facturación y de permisos. Una cuenta compartida concentra los créditos (300 USD + 100 USD de una sola persona) y simplifica la red del proyecto, pero el dueño carga con todo el riesgo financiero: si alguien deja una VM encendida, el cargo y la alerta llegan solo a esa persona, y compartir el acceso tienta a compartir contraseñas. Lo más seguro es **una cuenta por integrante con sus propias alertas** para pruebas, y un único proyecto o suscripción "de producción" del dueño, al que los demás entran con usuarios IAM propios (rol Editor o Colaborador, nunca la cuenta del dueño). Así se respeta la regla del curso de no prestar cuentas.

**2. ¿Cuánto más cara es México?** Con mis estimaciones, México resultó **+7.29 % en Google Cloud** (162.52 vs 151.48 USD/mes) y **+8.53 % en Azure** (80.24 vs 73.93). La mayor diferencia absoluta en GCP está en Cloud SQL (+4.65 USD) y la relativa en Cloud Storage (+35 %: 0.026 vs 0.020 USD/GB-mes); en Azure, en la VM (+3.59 USD, +10 %). Elegiría México de todos modos cuando la latencia hacia usuarios mexicanos importa (Querétaro está a pocos milisegundos del centro del país, contra decenas de ms hacia Iowa o Virginia), cuando hay datos personales sujetos a la LFPDPPP o requisitos contractuales de residencia de datos, o para un servicio con usuarios exclusivamente nacionales. Ojo: no todo existe en México. Vertex AI no tiene extremo regional allí, Azure OpenAI no publica precios en Mexico Central para los modelos recientes y Azure for Students bloquea algunos tamaños de VM en esa región.

**3. ¿Qué sigue cobrando con la VM apagada?** El disco SSD de 30 GB (GB-mes: 5.10–5.66 USD), la base de datos gestionada (instancia-hora + GB-mes: ≈ 53–57 USD en GCP y 15–16 en Azure), el almacenamiento de objetos (GB-mes + solicitudes), el balanceador (en GCP la regla de reenvío y el proxy cobran por hora: ≈ 36.5 USD; en Azure las horas fijas del Application Gateway: 16.43–17.25 USD) y cualquier IP pública reservada (por hora). La salida a internet solo cobra si hay tráfico.

**4. Modelo de servicio para el cómputo del proyecto.** El proyecto es un Blog/CMS multiusuario con tráfico bajo e irregular en la Fase 1, así que conviene **serverless de contenedores (Cloud Run)**, que es lo que eligió el equipo: cobra por vCPU-segundo, GiB-segundo y solicitudes, escala a cero y existe en `northamerica-south1`. En la estimación preliminar (sección 3.3), 152 083 solicitudes al mes consumen 60 833 vCPU-s y 30 417 GiB-s, muy por debajo de la capa gratuita (180 000 vCPU-s, 360 000 GiB-s, 2 M solicitudes), así que el cómputo cuesta 0 USD reales, mientras que una VM cobra 730 h aunque nadie entre (≈ 47.50 USD en la estimación de referencia). La consola confirma el reparto de responsabilidades: en Cloud Run solo administramos la imagen del contenedor, las variables y los límites (`max-instances=2`); el proveedor administra servidores, SO y escalado. Lo caro del proyecto no es el cómputo sino lo que cobra por hora aunque no haya tráfico: la regla de reenvío del balanceador (18.25 USD) y la base de datos gestionada (PaaS, instancia-hora, 10.18 USD). Por eso el equipo quitó el balanceador de la Fase 1: Cloud Run ya publica el servicio por HTTPS. Con eso el proyecto queda en ≈ 11.41 USD/mes, casi todo de Cloud SQL.

**5. Mecanismos para detener el gasto.** En la consola de Google Cloud apareció, al crear el presupuesto, la opción **"Aplicación del límite de inversión"**: un presupuesto con límite pausa los servicios compatibles al superarlo y se restablece cada mes. Para el resto de servicios, el patrón documentado es conectar el presupuesto a un **tema de Pub/Sub** (la casilla existe en el paso "Acciones") y una función que, al recibir la alerta del 100 %, desvincula la cuenta de facturación del proyecto o apaga recursos. En Azure, las condiciones del presupuesto admiten un **grupo de acciones** (columna "Grupo de acciones") que puede disparar un runbook de Automation o una función para detener VMs. Yo lo configuraría así: presupuesto → Pub/Sub → función con una cuenta de servicio de rol mínimo (Project Billing Manager) que desvincula la facturación → correo de confirmación.

**6. Depender de capas gratuitas.** Las condiciones cambian sin aviso (Oracle recortó su Ampere A1; AWS cierra la cuenta a los 6 meses) y en mis cuentas ya hay fechas límite: la prueba de Google Cloud termina el **25/01/2027** y los créditos de Azure el **05/11/2027**. Además, Azure for Students restringe tamaños de VM en México (*NotAvailableForSubscription*). El equipo debería tener el despliegue en código (Terraform o scripts) para recrearlo en otra nube, preferir servicios que escalan a cero, calendarizar los vencimientos de créditos antes de la demo final y mantener al menos dos proveedores con cuenta y alertas activas.

## 8. Conclusiones

Configurar las alertas fue rápido, pero obligó a entender cada unidad de facturación: la cuenta de Google factura en MXN, así que el presupuesto de 5 USD se expresó como 89 MXN, y había que desmarcar los créditos promocionales para que la alerta midiera algo real. Las calculadoras mostraron que la misma arquitectura cuesta el doble en Google Cloud (151 USD) que en Azure (74 USD), sobre todo por la base de datos (db-standard-1 frente a una B1MS ampliable) y el balanceador, y que México es de 7 a 9 % más caro en ambas nubes. El dato más útil para el proyecto fue que la disponibilidad en México no es uniforme: IaaS, PaaS, BD y objetos sí están, pero la IA gestionada no tiene región mexicana y la suscripción de estudiante limita tamaños.

## 9. Referencias

- Google Cloud. (2026). *Cloud Run pricing*. https://cloud.google.com/run/pricing
- Google Cloud. (2026). *Google Kubernetes Engine pricing*. https://cloud.google.com/kubernetes-engine/pricing
- Google Cloud. (2026). *Cloud SQL pricing*. https://cloud.google.com/sql/pricing
- Google Cloud. (2026). *Cloud Storage pricing*. https://cloud.google.com/storage/pricing
- Google Cloud. (2026). *Agent Platform (Vertex AI) generative AI pricing*. https://cloud.google.com/vertex-ai/generative-ai/pricing
- Google Cloud. (2026). *Pricing Calculator*. https://cloud.google.com/products/calculator
- Google Cloud. (2026). *Create, edit, or delete budgets and budget alerts*. https://cloud.google.com/billing/docs/how-to/budgets
- Microsoft. (2026). *Precios de App Service, Functions, AKS, Azure SQL Database, Blob Storage y Azure OpenAI*. https://azure.microsoft.com/es-mx/pricing/
- Microsoft. (2026). *Calculadora de precios de Azure*. https://azure.microsoft.com/es-mx/pricing/calculator/
- Microsoft Learn. (2026). *Tutorial: Create and manage budgets*. https://learn.microsoft.com/azure/cost-management-billing/costs/tutorial-acm-create-budgets
- GitHub. (2026). *Pricing*. https://github.com/pricing
- Mell, P. y Grance, T. (2011). *The NIST Definition of Cloud Computing* (SP 800-145). https://doi.org/10.6028/NIST.SP.800-145

## 10. Uso de IA

| Herramienta | Para qué |
|---|---|
| Claude | Consulta e investigación sobre las herramientas y servicios usados. |

## 11. Contribución

| Integrante | Qué hizo |
|---|---|
| vec70rr (Hernández Ramírez Lizandro) | A1, A2 y B3 en Google Cloud y Azure; estimaciones A3 en ambos proveedores y estimación preliminar del proyecto en Google Cloud; B1 (14 servicios + SaaS); B2 (NIST en Google Cloud); respuestas 1-6 |
| Another_Player (González Tetuán Héctor David) | *(por completar)* |
| 3nd3r-64 (Hernández Vargas Uriel Yair) | *(por completar)* |

## Nota sobre fechas

Las sesiones del curso fueron el 1 y 8 de septiembre de 2026; las evidencias de este integrante se tomaron el **5 de noviembre de 2026** (la segunda captura de presupuestos, el **6 de noviembre**, y la tercera, el día de la entrega, el **1 de diciembre**) y así aparecen en las capturas. B3 se hizo el mismo día que A1/A2, por lo que el presupuesto de B3 es la misma captura del día de creación.
