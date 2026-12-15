# Cadena de dependencias del Blog CMS

Diagrama de la actividad B2 de la [Práctica 2](../../practicas/P02/README.md). Los porcentajes
son los compromisos de los SLA oficiales de Google Cloud (consultados el 14/12/2026).

## Arquitectura final (GKE)

```mermaid
flowchart LR
    U[Usuario] --> LB["Balanceador<br/>99.99 %"]
    LB --> C
    subgraph C["Cómputo en PARALELO: 99.99 % (una sola instancia: 99.9 %)"]
        direction TB
        Z1["Nodo zona A<br/>gateway · auth · posts · media<br/>PostgreSQL primario"]
        Z2["Nodo zona B<br/>gateway · auth · posts · media<br/>PostgreSQL réplica"]
    end
    C -->|solo imágenes| GCS[("Cloud Storage regional<br/>99.9 %")]
```

- **En serie** (si uno falla, falla la petición): balanceador → cómputo → objetos (este
  último solo para subir o ver imágenes).
- **En paralelo** (basta con que uno funcione): los nodos de las dos zonas; dentro de ellos,
  las réplicas de cada microservicio y el par primario/réplica de PostgreSQL.
- **Fuera de la ruta de las peticiones:** el plano de control de GKE (99.5 %), Secret Manager
  y Artifact Registry solo se usan al desplegar o escalar.
- **DNS:** no se usa; el acceso es por la IP pública del balanceador.
- **Servicios externos** (pagos, correo, IA): ninguno.

| Ruta | Cálculo | Compuesto | Minutos al mes |
|---|---|---|---|
| Un solo nodo | 0.9999 × 0.999 × 0.999 | 99.79 % | 90.7 |
| Nodos en dos zonas | 0.9999 × 0.9999 × 0.999 | 99.88 % | 51.8 |
| Solo lectura de texto (sin imágenes) | 0.9999 × 0.9999 | 99.98 % | 8.6 |

## Arquitectura inicial (Fases 1 y 2)

```mermaid
flowchart LR
    U[Usuario] --> CR["Cloud Run<br/>99.95 %"]
    CR --> SQL[("Cloud SQL db-f1-micro<br/>sin SLA")]
    CR --> GCS[("Cloud Storage regional<br/>99.9 %")]
```

Todo en serie. La base de datos de núcleo compartido y sin alta disponibilidad no tiene
compromiso de SLA, así que no se podía prometer ningún compuesto; con Cloud SQL Enterprise en
alta disponibilidad (99.95 %) sería 0.9995 × 0.9995 × 0.999 = 99.80 % (86.4 min al mes).
