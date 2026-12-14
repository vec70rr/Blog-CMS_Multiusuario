# Fase 6 · Servicio web / API REST

Checkpoint oficial: martes 24 de noviembre de 2026. Requisito: API REST documentada con
OpenAPI y desplegada en contenedor.

## 1. Diseño

- Tres servicios REST en **FastAPI** (Python 3.12), cada uno en su propio contenedor.
- FastAPI genera la especificación **OpenAPI 3.1** a partir del código: la documentación
  nunca queda desfasada respecto a la implementación.
- JSON en peticiones y respuestas; errores con el formato `{"detail": "..."}`.
- Autenticación con `Authorization: Bearer <JWT>` (se obtiene en `/api/auth/login`).

| Servicio | Documentación interactiva (Swagger UI) | Especificación en el repositorio |
|---|---|---|
| auth | `/api/auth/docs` | [openapi/auth.openapi.json](openapi/auth.openapi.json) |
| posts | `/api/posts/docs` | [openapi/posts.openapi.json](openapi/posts.openapi.json) |
| media | `/api/media/docs` | [openapi/media.openapi.json](openapi/media.openapi.json) |

## 2. Recursos y operaciones

| Método y ruta | Qué hace | Token | Respuestas |
|---|---|---|---|
| `POST /api/auth/register` | Crea un usuario | No | 201, 409 (ya existe), 422 |
| `POST /api/auth/login` | Devuelve un JWT | No | 200, 401 |
| `GET /api/auth/me` | Perfil del dueño del token | Sí | 200, 401 |
| `GET /api/posts?limit&offset&author_id` | Lista publicaciones (réplica) | No | 200 |
| `POST /api/posts` | Crea una publicación | Sí | 201, 401, 422 |
| `GET /api/posts/{id}` | Lee una publicación | No | 200, 404 |
| `PUT /api/posts/{id}` | Edita (autor o admin) | Sí | 200, 401, 403, 404 |
| `DELETE /api/posts/{id}` | Borra con sus comentarios (autor o admin) | Sí | 204, 401, 403, 404 |
| `GET /api/posts/{id}/comments` | Lista comentarios | No | 200 |
| `POST /api/posts/{id}/comments` | Comenta | Sí | 201, 401, 404 |
| `GET /api/posts/stats` | Filas por partición y rol de cada base | No | 200 |
| `POST /api/media` | Sube una imagen (multipart, campo `file`) | Sí | 201, 401, 413, 415 |
| `GET /api/media/{id}` | Entrega la imagen | No | 200, 404 |
| `DELETE /api/media/{id}` | Borra la imagen (quien la subió o admin) | Sí | 204, 401, 403, 404 |

Además cada servicio expone `/healthz` (vivo), `/readyz` (listo para recibir tráfico) y
`/metrics` (Prometheus); el gateway **no** publica estas tres rutas hacia internet.

Códigos de estado: 2xx éxito; 401 sin token o token inválido; 403 autenticado pero sin
permiso; 404 no existe; 409 conflicto; 413 archivo demasiado grande; 415 tipo no permitido;
422 datos inválidos; 503 la base o el almacenamiento no responden (cuenta contra el SLO).

## 3. Ejemplo de uso con curl

```bash
BASE=http://localhost:8080

curl -s -X POST $BASE/api/auth/register -H 'Content-Type: application/json' \
  -d '{"username":"ana","email":"ana@example.com","password":"una-clave-larga"}'

TOKEN=$(curl -s -X POST $BASE/api/auth/login -H 'Content-Type: application/json' \
  -d '{"username":"ana","password":"una-clave-larga"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

MEDIA=$(curl -s -X POST $BASE/api/media -H "Authorization: Bearer $TOKEN" -F file=@foto.png \
  | python -c "import sys,json; print(json.load(sys.stdin)['id'])")

curl -s -X POST $BASE/api/posts -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d "{\"title\":\"Mi primer post\",\"body\":\"Hola mundo\",\"cover_media_id\":\"$MEDIA\"}"

curl -s "$BASE/api/posts?limit=5"
```

## 4. Contenedores

- Un `Dockerfile` por servicio sobre `python:3.12-slim`; el proceso corre como usuario sin privilegios.
- El gateway usa `nginxinc/nginx-unprivileged`.
- `docker compose up --build` levanta todo en local; en GKE las imágenes se publican en
  Artifact Registry (`scripts/gke-deploy.sh`).

## 5. Pruebas realizadas

Las tres API se probaron de extremo a extremo con el cliente de pruebas de FastAPI contra un
PostgreSQL 16 real y un emulador de Cloud Storage (12 de diciembre de 2026):

| Servicio | Casos comprobados | Resultado |
|---|---|---|
| auth | registro, duplicado (409), validaciones (422), rol admin, login correcto e incorrecto (401), perfil con y sin token | Pasa |
| posts | crear, listar, filtrar por autor, editar y borrar con permisos (403), comentarios, 404, estadísticas de particiones, lectura con la réplica caída | Pasa |
| media | subir, tipo no permitido (415), tamaño excedido (413), descargar, borrar con permisos (403), 404, métricas | Pasa |

PENDIENTE: las imágenes Docker y el despliegue en GKE todavía no se han construido ni
ejecutado (la máquina de trabajo no tiene Docker). Capturas a agregar: Swagger UI de los
tres servicios funcionando en la IP pública (`evidencias/F6_swagger_*.png`).
