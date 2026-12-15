# Costos estimados y reales

> **Importante.** La sección 0 usa la calculadora oficial. En la sección 1 (arquitectura final)
> la columna «Estimado» usa precios de lista aproximados de us-central1 para tener un orden de
> magnitud: hay que repetirla en <https://cloud.google.com/products/calculator> para
> northamerica-south1, exportarla a `evidencias/costos/` y sustituir estas cifras.
> La columna «Real» se llena con el reporte de facturación después de la demo.

## 0. Arquitectura inicial (Fases 1 y 2), con la calculadora oficial

Estimación del 5 y 6 de noviembre de 2026 para northamerica-south1; detalle, enlaces y
capturas en la [Práctica 1](../practicas/P01/README.md) y en `evidencias/P01/costos/`.

| Recurso | Costo calculadora (USD/mes) | Costo real estimado con capa gratuita |
|---|---|---|
| Cloud Run (152 083 solicitudes/mes) | 1.54 | 0.00 |
| Cloud SQL PostgreSQL `db-f1-micro` + 10 GiB | 10.18 | 10.18 |
| Balanceador global de aplicación | 18.35 | 18.35 |
| Salida a internet (10 GiB) | 1.11 | 1.11 |
| Cloud Storage (5 GiB) | 0.13 | 0.13 |
| **Total con balanceador** | **31.30** | **29.76** |
| **Total sin balanceador (decisión del equipo)** | **12.95** | **≈ 11.41** |

Presupuesto del proyecto en esa etapa: `CMS-fase1-gcp`, 214 MXN ≈ 12 USD/mes.

Al pasar a Kubernetes (ver [Fase 1, sección 4](fase1-modelo-servicio-despliegue.md)) el costo
por hora sube unas diez veces, y por eso cambia la forma de gastar: el clúster solo se
enciende para probar y para la demo. **Hay que subir el presupuesto del proyecto** antes del
primer despliegue (sugerido: 900 MXN ≈ 50 USD para diciembre–enero), manteniendo las alertas.
El crédito de prueba (5 344 MXN) **vence el 25 de enero de 2027**.

## 1. Arquitectura final en GKE encendida 24/7 (30 días)

| Recurso | Unidad de cobro | Cantidad | Estimado us-central1 (USD/mes) | Calculadora México (USD/mes) | Real (USD) |
|---|---|---|---|---|---|
| Nodos GKE e2-standard-2 (2 vCPU, 8 GB) | nodo-hora (~0.067) | 2 × 730 h | 97.8 | PENDIENTE | PENDIENTE |
| Cuota de gestión de GKE | 0.10 USD/h por clúster | 730 h | 73.0 − 74.4 de crédito mensual = 0 | PENDIENTE | PENDIENTE |
| Discos de nodos y de PostgreSQL | GB-mes (~0.04) | 2×30 + 2×5 GB | 2.8 | PENDIENTE | PENDIENTE |
| Balanceador de carga (1 regla) | regla-hora (~0.025) | 730 h | 18.3 | PENDIENTE | PENDIENTE |
| IPs públicas (balanceador y NAT) | IP-hora (~0.005) | 2 × 730 h | 7.3 | PENDIENTE | PENDIENTE |
| Cloud NAT | VM-hora + GB procesado | 2 VMs | ≈ 3 | PENDIENTE | PENDIENTE |
| Cloud Storage (imágenes) | GB-mes (~0.02) + operaciones | 5 GB | ≈ 0.2 | PENDIENTE | PENDIENTE |
| Artifact Registry | GB-mes (0.5 GB gratis) | ≈ 1 GB | ≈ 0.1 | PENDIENTE | PENDIENTE |
| Secret Manager | versión-mes | 1 | ≈ 0.1 | PENDIENTE | PENDIENTE |
| Salida a internet | GB (~0.12) | 10 GB | ≈ 1.2 | PENDIENTE | PENDIENTE |
| **Total** | | | **≈ 131 USD/mes** | PENDIENTE | PENDIENTE |

Con autoescalado al máximo (4 nodos) el cómputo se duplica: ≈ 229 USD/mes.

## 2. Lo que realmente planeamos gastar

El clúster no queda encendido todo el semestre: se crea con `terraform apply` para probar y
para la demo, y se destruye al terminar.

| Uso | Horas | Costo aproximado |
|---|---|---|
| Ensayos de despliegue (4 sesiones de 4 h) | 16 | ≈ 3 USD |
| Prueba de carga y medición de SLOs (2 días encendido) | 48 | ≈ 9 USD |
| Semana de la demo y exposición encendido | 168 | ≈ 30 USD |
| **Total previsto** | | **≈ 42 USD** de los 300 USD de crédito |

Cálculo: 131 USD/mes ÷ 730 h ≈ 0.18 USD por hora de clúster encendido.

## 3. Qué sigue cobrando aunque «no se use»

- Los **nodos**, haya o no peticiones (por eso se destruye el clúster).
- El **balanceador** y sus **IPs**, por hora.
- Los **discos** de PostgreSQL, aunque los pods estén apagados.
- Los **objetos** del bucket y las imágenes del registro, por GB-mes.

## 4. Controles de gasto (obligatorios desde la Práctica 1)

- Presupuesto mensual de 5 USD con alertas al 50 %, 90 % y 100 % y pronóstico, con
  «Promotions and others» desmarcado para que mida el consumo del crédito.
  Evidencia: `evidencias/P01/P01_A2_*` (vec70rr, hecho) — **PENDIENTE: capturas de
  Another_Player y 3nd3r-64.**
- Autoescalado de nodos con tope de 2 por zona (`nodes_per_zone_max`).
- `terraform destroy` al terminar cada sesión; verificación en *Billing → Reports*.

## 5. Costos reales vs. estimados

PENDIENTE: después de la demo, exportar *Billing → Reports* agrupado por servicio y explicar
las diferencias (lo esperable: el cómputo domina; NAT y balanceador pesan más de lo que
parece; el almacenamiento de objetos es casi cero).
