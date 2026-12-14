# Fase 1 · Modelo de servicio y de despliegue

Entrega oficial: martes 29 de septiembre de 2026 (cierre del 1er parcial).

Este documento resume la decisión entregada en el *Documento de Arquitectura Inicial
(Fases 1 y 2)* y explica cómo y por qué cambió la arquitectura al llegar a las fases 3 a 7.
Las cifras de costo vienen de la calculadora oficial consultada el 5 y 6 de noviembre de 2026
([Práctica 1](../practicas/P01/README.md), sección 3.3).

## 1. Decisión inicial (Fases 1 y 2)

| Decisión | Elección | Alternativas descartadas |
|---|---|---|
| Proveedor | **Google Cloud** | Azure for Students, AWS, Oracle Cloud |
| Región | **northamerica-south1 (Querétaro)** | us-central1 (≈ 7 % más barata, mayor latencia) |
| Modelo de despliegue | **Nube pública** | Privada, híbrida, multi-nube |
| Cómputo | **Contenedores sin servidor (PaaS): Cloud Run** | VM (IaaS), GKE (contenedores), funciones (FaaS) |
| Datos | **Base de datos gestionada: Cloud SQL PostgreSQL `db-f1-micro`** | VM con PostgreSQL, instancia con alta disponibilidad |
| Imágenes | **Almacenamiento de objetos: Cloud Storage** | Disco del servidor, base de datos |
| Entrada | **URL HTTPS de Cloud Run, sin balanceador** | Balanceador global de aplicación |

```mermaid
flowchart LR
    U[Navegador] -->|HTTPS| CR["Cloud Run<br/>API del CMS (0–2 instancias)"]
    CR --> SQL[("Cloud SQL PostgreSQL<br/>db-f1-micro")]
    CR --> GCS[("Cloud Storage<br/>imágenes")]
```

### Por qué Cloud Run para empezar

- Tráfico bajo e irregular: cobra por vCPU-segundo, GiB-segundo y solicitud, y **escala a cero**.
  Con 5 000 solicitudes al día el cómputo cabe en la capa gratuita (0 USD reales); una VM
  cobra 730 h aunque nadie entre.
- Solo administramos la imagen del contenedor, las variables y los límites; Google administra
  servidores, sistema operativo y escalado.
- Ya publica el servicio por HTTPS y reparte las peticiones entre instancias.

### Por qué se quitó el balanceador y se aceptó `db-f1-micro`

| Variante | Costo en calculadora (USD/mes) | Con capa gratuita |
|---|---|---|
| Cloud Run + Cloud SQL + Cloud Storage + balanceador global | 31.30 | ≈ 29.76 |
| **Sin balanceador (decisión del 6 de noviembre)** | **12.95** | **≈ 11.41** |

El 91 % del costo original era fijo: la regla de reenvío del balanceador (18.25) y la
instancia de Cloud SQL (10.18). La opción de Cloud SQL más barata con alta disponibilidad
cuesta 111.29 USD/mes, casi once veces más; las instancias de núcleo compartido no tienen SLA
y el equipo aceptó ese riesgo para la primera etapa.

## 2. Por qué Google Cloud

| Criterio | Google Cloud | Azure for Students |
|---|---|---|
| Crédito disponible | ≈ 300 USD (5 344 MXN), vence el 25/01/2027 | 100 USD, vence el 05/11/2027 |
| Región en México | Sí, tres zonas | Sí, pero con tamaños de VM bloqueados para la suscripción de estudiante |
| Contenedores sin servidor | Cloud Run con capa gratuita mensual | Container Apps |
| Kubernetes gestionado | GKE: cuota de 0.10 USD/h cubierta por un crédito mensual de 74.40 USD para un clúster zonal | AKS: plano de control gratis sin SLA |
| Costo de la arquitectura de referencia de la Práctica 1 | 162.52 USD/mes en México | 80.24 USD/mes en México |

Azure resultó más barato en la arquitectura de referencia (sobre todo por la base de datos y
el balanceador). Se eligió Google Cloud por el crédito tres veces mayor, porque Cloud Run
deja el cómputo inicial en cero y porque todos los tamaños de máquina están disponibles en
México. La región de México da menor latencia a los usuarios y mantiene los datos personales
(usuario y correo) en territorio nacional.

## 3. Modelo de despliegue: nube pública

- No hay centro de datos propio ni datos regulados que obliguen a nube privada o híbrida.
- Multi-nube duplicaría la operación para un equipo de tres personas. La portabilidad se
  cuida de otra forma: todo corre en contenedores estándar y el único código específico de
  Google es el cliente de Cloud Storage.

## 4. Evolución: de Cloud Run a Kubernetes (Fases 3 a 7)

La arquitectura inicial era correcta para arrancar barato, pero tres requisitos de la
convocatoria no se pueden cumplir con ella:

| Requisito | Límite de la arquitectura inicial | Cambio |
|---|---|---|
| F7: «sistema sobre Kubernetes» con microservicios | Cloud Run no es Kubernetes y había una sola API | Cómputo en **GKE**; la API se dividió en auth, posts, media y gateway |
| F3: datos replicados y failover demostrable | `db-f1-micro` no tiene réplica ni SLA; con alta disponibilidad cuesta 111.29 USD/mes | **PostgreSQL dentro del clúster** con el operador CloudNativePG: primario + réplica |
| F4: servicio detrás de un balanceador con autoescalado | Se había quitado el balanceador | **Balanceador de red** creado por el Service de Kubernetes + HPA |

| Necesidad | Fases 1–2 | Fases 3–7 |
|---|---|---|
| Cómputo | Cloud Run (PaaS, escala a cero) | GKE (contenedores gestionados), 2–4 nodos en dos zonas |
| Datos | Cloud SQL `db-f1-micro` (gestionada, sin réplica) | PostgreSQL autogestionado, primario + réplica |
| Imágenes | Cloud Storage | Cloud Storage (sin cambio) |
| Entrada | URL HTTPS de Cloud Run | Balanceador de Google → gateway nginx |
| Costo encendido 24/7 | ≈ 11–13 USD/mes | ≈ 131 USD/mes (≈ 0.18 USD/h) |

Lo que se gana: failover visible de pods, base de datos y nodos; control del balanceo y del
autoescalado; red segmentada entre servicios. Lo que se pierde: el escalado a cero y la
operación gestionada de la base (respaldos, parches). El costo por hora se multiplica por
diez, así que el clúster **no queda encendido**: se crea con Terraform para probar y para la
demo y se destruye al terminar (uso previsto ≈ 42 USD del crédito; ver [costos](costos.md)).

Los mismos contenedores sirven en ambos modelos: una imagen de FastAPI corre igual en Cloud
Run que en un pod. Eso es lo que hizo barata la migración.

Arquitectura final detallada: [fase7-microservicios.md](fase7-microservicios.md).

## 5. Tabla de costos

Ver [costos.md](costos.md).

## Pendiente del equipo

- Agregar al repositorio el *Documento de Arquitectura Inicial (Fases 1 y 2)* entregado al
  docente (`docs/arquitectura-inicial.pdf`) y revisar que este resumen coincide con él.
