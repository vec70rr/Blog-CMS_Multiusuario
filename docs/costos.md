# Costos estimados y reales

> La sección 0 usa la calculadora oficial. La sección 1 usa los **precios oficiales de lista de
> `northamerica-south1`** obtenidos del catálogo de facturación de Google Cloud (Cloud Billing
> Catalog API, la misma fuente de la calculadora); tabla completa con el nombre de cada SKU en
> `evidencias/proyecto/costos_gke_northamerica-south1.csv` y `.png`.

## 0. Arquitectura inicial (Fases 1 y 2), con la calculadora oficial

Estimación para northamerica-south1; detalle, enlaces y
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
enciende para probar y para la demo. La cuenta es de **prueba gratuita** (crédito de bienvenida
de 5 344 MXN): Google no cobra nada durante la prueba y, si el crédito se acaba, detiene los
recursos en lugar de cobrar, salvo que alguien actualice la cuenta a pago (no se hizo).

## 1. Arquitectura final en GKE encendida 24/7 (30 días, precios oficiales de México)

| Recurso | SKU oficial | Precio (USD) | Cantidad/mes | USD/mes |
|---|---|---|---|---|
| Nodos e2-standard-2 · vCPU | E2 Instance Core running in Mexico | 0.02377 / vCPU-h | 2 nodos × 2 × 730 h | 69.42 |
| Nodos e2-standard-2 · RAM | E2 Instance Ram running in Mexico | 0.00319 / GiB-h | 2 nodos × 8 GiB × 730 h | 37.22 |
| Cuota de gestión de GKE (zonal) | Zonal Kubernetes Clusters | 0.10 / h | 730 h | 0.00 (la cubre el crédito mensual de 74.40 USD de GKE) |
| Discos de nodos (pd-standard) | Storage PD Capacity in Mexico | 0.0436 / GiB-mes | 60 GiB (30 sin costo) | 1.31 |
| Discos de PostgreSQL (pd-balanced) | Balanced PD Capacity in Mexico | 0.109 / GiB-mes | 10 GiB | 1.09 |
| Balanceador (regla de reenvío) | Cloud Load Balancer Forwarding Rule Minimum for Mexico | 0.02725 / h | 730 h | 19.89 |
| IP externas (balanceador y NAT) | External IP Charge on a Standard VM | 0.005 / IP-h | 2 × 730 h | 7.30 |
| Cloud NAT | Cloud Nat Gateway Uptime + Data Processing | 0.0014 / VM-h + 0.045 / GiB | 2 VM, 2 GiB | 2.13 |
| Cloud Storage (imágenes) | Standard Storage Mexico | 0.026 / GiB-mes | 5 GiB | 0.13 |
| Artifact Registry | Artifact Registry Storage | 0.10 / GiB-mes (0.5 GiB gratis) | ≈ 1 GiB | 0.05 |
| Secret Manager | Secret version replica storage | 6 versiones gratis | 1 | 0.00 |
| Salida a internet | Internet Data Transfer Out from Mexico to Americas | 0.12 / GiB | 10 GiB | 1.20 |
| **Total** | | | | **≈ 139.75 USD/mes** |

Con el autoescalado al máximo (4 nodos) el cómputo se duplica: **≈ 246 USD/mes**. Un nodo
cuesta 0.073 USD/h; el sistema completo con 2 nodos, **≈ 0.19 USD por hora encendido**.
Frente a la aproximación anterior con precios de us-central1 (≈ 131 USD/mes), México resulta
≈ 7 % más caro: el cómputo y el balanceador tienen precios regionales más altos.

## 2. Lo que realmente se gastó

El clúster no queda encendido: se crea con `terraform apply`, se prueba y se destruye.

| Uso | Horas de clúster | Nodos | Costo de lista aproximado |
|---|---|---|---|
| Despliegue, siembra de datos, capturas y comprobaciones de seguridad | ≈ 0.6 h | 2 | ≈ 0.13 USD |
| Prueba de carga 1, ajuste de auth, tres failover y prueba de carga 2 | ≈ 0.4 h | 3–4 | ≈ 0.15 USD |
| Salida a internet de las dos pruebas de carga | — | — | ≈ 0.1 USD (≈ 0.75 GB) |
| **Total de la sesión completa** | **≈ 1 h** | | **≈ 0.4 USD (≈ 7 MXN) del crédito** |
| **Gasto fuera del crédito** | | | **0 MXN** |

El reporte de facturación tarda horas en reflejar el consumo: al destruir la infraestructura
mostraba 0.00 MXN y el crédito completo (`evidencias/proyecto/costos_facturacion_reporte.png`).
Después de `terraform destroy` se verificó que no quedara ninguna VM, disco, IP, regla de
balanceo, clúster, red ni bucket (`evidencias/proyecto/F7_terraform_destroy.png`).

## 3. Qué sigue cobrando aunque «no se use»

- Los **nodos**, haya o no peticiones (por eso se destruye el clúster).
- El **balanceador** y sus **IPs**, por hora.
- Los **discos** de PostgreSQL, aunque los pods estén apagados.
- Los **objetos** del bucket y las imágenes del registro, por GB-mes.

## 4. Controles de gasto (obligatorios desde la Práctica 1)

- Presupuesto mensual de 5 USD con alertas al 50 %, 90 % y 100 % y pronóstico, con
  «Promotions and others» desmarcado para que mida el consumo del crédito.
  Evidencia: `evidencias/P01/P01_A2_*` (vec70rr) — PENDIENTE: capturas de
  Another_Player y 3nd3r-64.
- Cuenta de prueba gratuita sin actualizar a pago: no puede generar cargos reales.
- Autoescalado de nodos con tope de 2 por zona (`nodes_per_zone_max`).
- `terraform destroy` al terminar cada sesión; verificación en *Billing → Reports*.

## 5. Costos reales vs. estimados

| Concepto | Estimado | Real |
|---|---|---|
| Uso planeado (≈ 230 h de clúster) | ≈ 44 USD a 0.19 USD/h | Se usó ≈ 1 h: ≈ 0.4 USD del crédito |
| Gasto fuera del crédito | 0 | 0 |

La diferencia es operativa: con todo automatizado (Terraform + `gke-deploy.sh`), una sola
sesión de ≈ 1 h bastó para desplegar, medir y destruir; no hizo falta tener el clúster
encendido días. Lo que más pesa por hora es el cómputo (≈ 76 %), seguido del balanceador
(≈ 14 %); el almacenamiento de objetos es prácticamente cero. Para el desglose por servicio
de la facturación, exportar *Billing → Reports* agrupado por SKU cuando aparezcan los cargos
(tardan hasta 24 h).
