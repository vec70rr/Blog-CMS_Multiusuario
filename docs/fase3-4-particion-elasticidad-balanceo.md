# Fases 3 y 4 · Partición, replicación, elasticidad y balanceo

Entrega oficial: martes 3 de noviembre de 2026 (cierre del 2o parcial).

## 1. Datos particionados (Fase 3)

**Qué se particiona.** La tabla de publicaciones `posts.posts`, la que más crece.

**Cómo.** Partición declarativa de PostgreSQL **por hash del autor** en 4 particiones
(`services/posts/app/main.py`, constante `DDL`):

```sql
CREATE TABLE posts.posts ( ... PRIMARY KEY (id, author_id) ) PARTITION BY HASH (author_id);
CREATE TABLE posts.posts_p0 PARTITION OF posts.posts FOR VALUES WITH (MODULUS 4, REMAINDER 0);
-- ... p1, p2, p3
```

**Por qué hash y por autor.**

| Estrategia | Ventaja | Por qué no (o sí) |
|---|---|---|
| Rango por fecha | Fácil archivar lo viejo | Toda la escritura cae en la partición más nueva (punto caliente) |
| Lista por categoría | Simple | El blog no tiene categorías fijas |
| **Hash por autor** | Reparte parejo; «publicaciones de un autor» toca una sola partición | **Elegida** |

- La consulta `GET /api/posts?author_id=...` usa *partition pruning*: PostgreSQL revisa solo
  la partición de ese autor.
- La consulta por `id` o el listado general recorren las 4 particiones; es el costo aceptado.
- Límite honesto: las 4 particiones viven en el **mismo** servidor. Es partición lógica, no
  *sharding* entre máquinas. El siguiente paso sería mover particiones a nodos distintos
  (por ejemplo con Citus), que no cabe en el presupuesto del semestre.

Además hay **partición funcional**: cada microservicio es dueño de su propio esquema
(`auth`, `posts`) y las imágenes viven fuera de la base, en almacenamiento de objetos.

**Evidencia.** `GET /api/posts/stats` devuelve las filas por partición. Resultado de la
prueba local con 12 autores (PostgreSQL 16):

```json
{"partitions": [{"partition": "posts.posts_p0", "rows": 2}, {"partition": "posts.posts_p1", "rows": 1},
                {"partition": "posts.posts_p2", "rows": 7}, {"partition": "posts.posts_p3", "rows": 2}]}
```

PENDIENTE: captura del mismo endpoint en GKE después de la prueba de carga
(`evidencias/F3_particiones.png`).

## 2. Datos replicados (Fase 3)

- PostgreSQL corre con el operador **CloudNativePG**: `instances: 2` = 1 primario + 1 réplica
  por *streaming replication*, en nodos (y zonas) distintos (`k8s/base/db.yaml`).
- El operador publica dos servicios: `blog-db-rw` (siempre el primario) y `blog-db-ro` (réplicas).
- **posts-service separa lecturas y escrituras:** `DB_WRITE_URL → blog-db-rw`,
  `DB_READ_URL → blog-db-ro`. Listar y leer publicaciones va a la réplica; crear, editar y
  borrar va al primario.
- **Consistencia:** la replicación es asíncrona, así que una lectura puede ir milisegundos
  atrás de la escritura (consistencia eventual). Donde importa «leer lo que acabo de
  escribir» (editar/borrar, y mostrar el comentario recién creado) se usa el primario o la
  respuesta del propio `POST`.
- **Failover:** si el primario muere, el operador promueve la réplica y `blog-db-rw` apunta
  al nuevo primario. Mientras la réplica no está, las lecturas caen al primario (función
  `read()` con cortacircuitos de 15 s).
- Las imágenes las replica el proveedor: Cloud Storage guarda cada objeto en varias zonas
  de la región.

**Evidencia.** `GET /api/posts/stats` muestra `write_db.in_recovery = false` (primario) y
`read_db.in_recovery = true` (réplica). PENDIENTE: captura en GKE y captura de
`kubectl -n blog get cluster blog-db` antes y después de matar el primario.

## 3. Balanceo de carga (Fase 4)

Hay tres niveles de balanceo:

| Nivel | Quién balancea | Entre qué |
|---|---|---|
| Externo | Balanceador de red de Google (Service tipo `LoadBalancer`) | Nodos del clúster, con verificación de salud |
| Entrada | Service `gateway` de Kubernetes | Réplicas de nginx |
| Interno | Services `auth`, `posts`, `media` (kube-proxy / Dataplane V2) | Réplicas de cada microservicio |

- Solo reciben tráfico los pods que pasan su `readinessProbe` (`/readyz` comprueba la base).
- Si una réplica falla a media petición, nginx reintenta en otra (`proxy_next_upstream`).
- Las réplicas se reparten en nodos distintos (`topologySpreadConstraints`) y los
  `PodDisruptionBudget` impiden que un mantenimiento deje un servicio sin réplicas.

## 4. Elasticidad: autoescalado (Fases 3–4)

| Qué escala | Mecanismo | Mínimo–máximo | Señal |
|---|---|---|---|
| Pods de cada servicio | HorizontalPodAutoscaler (`k8s/base/autoscaling.yaml`) | auth 2–5, posts 2–6, media 2–4, gateway 2–4 | CPU promedio > 60 % del *request* |
| Nodos del clúster | Autoescalador de nodos de GKE (Terraform) | 1–2 por zona (2–4 en total) | Pods que no caben |

Los servicios no guardan estado en memoria (la sesión va en el JWT, los datos en PostgreSQL
y las imágenes en Cloud Storage); por eso se pueden agregar o quitar réplicas sin perder nada.

## 5. Prueba de carga

Herramienta: **k6**, guion `loadtest/blog.js`: 80 % lecturas, 15 % publicaciones, 5 % inicios
de sesión; rampa de 10 a 60 usuarios virtuales en 8 minutos. Los umbrales del guion son los
SLOs: fallas < 0.5 %, p95 < 500 ms, publicaciones exitosas > 99 %.

```bash
docker run --rm -i -e BASE_URL=http://EXTERNAL-IP grafana/k6 run - < loadtest/blog.js
kubectl -n blog get hpa -w        # en otra terminal
```

### Resultados

PENDIENTE: ejecutar en GKE y llenar con el resumen que imprime k6.

| Métrica | Resultado | SLO | ¿Cumple? |
|---|---|---|---|
| Peticiones totales / por segundo | PENDIENTE | — | — |
| Peticiones fallidas (`http_req_failed`) | PENDIENTE | < 0.5 % | PENDIENTE |
| Latencia p95 (`http_req_duration`) | PENDIENTE | < 500 ms | PENDIENTE |
| Publicaciones exitosas | PENDIENTE | > 99 % | PENDIENTE |
| Réplicas al inicio → en el pico (auth / posts) | PENDIENTE | — | — |
| Nodos al inicio → en el pico | PENDIENTE | — | — |

Evidencias a guardar en `evidencias/`: salida de k6, captura de `kubectl get hpa` en el pico,
captura del tablero de Grafana durante la prueba.
