# Fases 3 y 4 · Partición, replicación, elasticidad y balanceo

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

En GKE, con los 3 autores de la demo, las 6 publicaciones
quedaron 3 en `posts_p0` y 3 en `posts_p3`: con pocos autores el hash agrupa; el reparto se empareja
cuando crece el número de autores (`evidencias/proyecto/F3_stats_particiones_replica.png`,
`F3_kubectl_db_replica.png`).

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
`read_db.in_recovery = true` (réplica), con primario y réplica en nodos de zonas distintas
(`evidencias/proyecto/F3_kubectl_db_replica.png`). Antes y después de matar el primario:
`evidencias/proyecto/F7_failover_db.png` (la réplica se promovió en 2.6 s).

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
| Pods de cada servicio | HorizontalPodAutoscaler (`k8s/base/autoscaling.yaml`) | auth 2–8, posts 2–6, media 2–4, gateway 2–4 | CPU promedio > 60 % del *request* |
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

Se corrieron dos pruebas de 8 minutos en GKE con `PEAK_VUS=120` (el doble del valor por
defecto, para forzar el autoescalado), lanzadas desde fuera de Google Cloud con
`docker run grafana/k6` contra la IP pública del balanceador.

| Métrica | Prueba 1 | Prueba 2 (auth ajustado) | SLO | ¿Cumple? |
|---|---|---|---|---|
| Peticiones totales / por segundo | 81 438 / 169 | 102 902 / 214 | — | — |
| Peticiones fallidas (`http_req_failed`) | 0.01 % (12) | 0.01 % (12) | < 0.5 % | Sí / Sí |
| Latencia p95 (`http_req_duration`) | 202 ms | 460 ms | < 500 ms | Sí / Sí |
| Publicaciones exitosas | 100 % | 100 % | > 99 % | Sí / Sí |
| Inicios de sesión exitosos | 99.4 % (12 por timeout de 30 s) | 100 % (máx. 4.4 s) | — | — |
| Réplicas al inicio → en el pico (auth / posts / gateway) | 2→5 / 2→6 / 2→4 | 4→8 / 4→6 / 2→4 | — | — |
| Nodos al inicio → en el pico | 2 → 2 | 4 (escalados antes de la prueba) | — | — |

**Qué se aprendió de la prueba 1.** El HPA escaló auth y posts hasta su máximo, pero los dos
nodos llegaron al 93–103 % de CPU y el autoescalador de nodos **no** agregó ninguno: los pods
pedían solo 100m de CPU, así que «cabían» en papel aunque los nodos estaban saturados. El
cuello de botella era auth (bcrypt cuesta ~0.25 s de CPU por inicio de sesión): su p95 subió
hasta ~28 s y 12 inicios de sesión agotaron el tiempo de espera.

**Ajuste.** auth pasó a `requests.cpu: 250m`, `limits.cpu: 1` y `maxReplicas: 8`
(`k8s/base/auth.yaml`, `k8s/base/autoscaling.yaml`). Al aplicar el cambio, las réplicas nuevas
ya no cabían y **GKE agregó nodos** (2 → 3 de inmediato y luego 4, uno más por zona). En la
prueba 2 todos los inicios de sesión respondieron (máximo 4.4 s) y el sistema atendió 27 % más
peticiones por segundo; el p95 general subió a 460 ms porque con más throughput posts quedó al
límite de sus 6 réplicas: es el siguiente ajuste (más réplicas o más CPU para posts).

Evidencias en `evidencias/proyecto/`: `F4_k6_prueba1.png` y `F4_k6_prueba2.png` (resumen de
k6; salida completa en los `.txt`), `F4_hpa_pico_carga.png` (HPA y CPU de nodos en el pico de
la prueba 1), `F4_autoescalado_prueba2.png` y `F4_hpa_watch_prueba*.txt` (réplicas y nodos cada
15 s), `F4_kubectl_hpa_pdb.png`, `F4_gke_balanceador.png`, `F4_gke_nodos_autoescalados.png` y
las gráficas de Prometheus `F7_prometheus_*.png`.
