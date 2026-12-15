# Propuesta de proyecto · Blog/CMS multiusuario con imágenes en almacenamiento de objetos

Sistemas Distribuidos 7CV1 · Tema sugerido 8 · Entrega oficial: lunes 14 de septiembre de 2026
Equipo: Hernández Ramírez Lizandro, González Tetuán Héctor David, Hernández Vargas Uriel Yair

## Problema

Los grupos estudiantiles, academias y clubes de la escuela publican avisos, tutoriales y
reseñas en redes sociales o en documentos sueltos: el contenido se pierde, no tiene autor
claro y depende de plataformas que no controlan. Montar un blog propio en un solo servidor
tampoco resuelve el problema: si el servidor se cae o un artículo se vuelve popular, el
sitio deja de responder, y las imágenes guardadas en el disco del servidor se pierden con él.

Proponemos un **blog/CMS multiusuario** en el que cada autor se registra, publica textos
con imagen de portada y recibe comentarios, diseñado desde el inicio como sistema
distribuido: tolera la caída de una instancia, escala cuando sube el tráfico y separa el
almacenamiento de imágenes (objetos) del de datos (base relacional).

## Usuarios

| Usuario | Qué hace | Qué necesita del sistema |
|---|---|---|
| Lector (anónimo) | Lee publicaciones y comentarios | Que cargue rápido y esté disponible |
| Autor (registrado) | Publica, edita y borra sus textos; sube imágenes; comenta | No perder su contenido; que nadie más lo modifique |
| Administrador | Modera: puede borrar cualquier publicación o imagen | Control por roles |
| Equipo operador (nosotros) | Despliega, observa y recupera el sistema | Métricas, alertas y despliegue reproducible |

## Alcance

**Incluye**

- Registro e inicio de sesión con contraseña cifrada (bcrypt) y sesiones por token JWT.
- Publicaciones (crear, listar, ver, editar, borrar) y comentarios.
- Carga de imágenes (JPEG, PNG, GIF, WebP, hasta 5 MB) guardadas en almacenamiento de objetos.
- Roles autor y administrador.
- API REST documentada con OpenAPI y un frontend web sencillo.
- Operación: microservicios en Kubernetes, balanceador, autoescalado, base de datos
  particionada y replicada, métricas y tablero.

**No incluye** (fuera del semestre): editor de texto enriquecido, búsqueda de texto completo,
notificaciones por correo, recuperación de contraseña, CDN, dominio propio, multilenguaje.

## Cómo se construye durante el semestre

| Fase | Qué agrega al sistema |
|---|---|
| F1–F2 | Elección de proveedor y modelos de servicio; SLOs medibles |
| F3–F4 | Datos particionados y replicados; balanceador y autoescalado; prueba de carga |
| F5 | IAM de menor privilegio, red segmentada, cifrado y secretos gestionados |
| F6 | API REST con OpenAPI en contenedores |
| F7 | Microservicios en Kubernetes con observabilidad y demo de failover |

Proveedor candidato: **Google Cloud** (GKE + Cloud Storage), región de México
(northamerica-south1, Querétaro). Repositorio del equipo: _(URL)_.
