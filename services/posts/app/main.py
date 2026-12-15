"""posts-service: publicaciones y comentarios del blog.

Fase 3 (partición y replicación):
- La tabla posts.posts está PARTICIONADA por hash del autor en 4 particiones.
- Las escrituras van al primario (DB_WRITE_URL) y las lecturas a la réplica
  (DB_READ_URL). Si la réplica no responde, la lectura cae al primario.
"""
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, Field

from .db import make_pool, run_migrations
from .security import current_user

DDL = """
CREATE SCHEMA IF NOT EXISTS posts;
CREATE TABLE IF NOT EXISTS posts.posts (
    id             uuid NOT NULL,
    author_id      uuid NOT NULL,
    author_name    text NOT NULL,
    title          text NOT NULL,
    body           text NOT NULL,
    cover_media_id uuid,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (id, author_id)
) PARTITION BY HASH (author_id);
CREATE TABLE IF NOT EXISTS posts.posts_p0 PARTITION OF posts.posts FOR VALUES WITH (MODULUS 4, REMAINDER 0);
CREATE TABLE IF NOT EXISTS posts.posts_p1 PARTITION OF posts.posts FOR VALUES WITH (MODULUS 4, REMAINDER 1);
CREATE TABLE IF NOT EXISTS posts.posts_p2 PARTITION OF posts.posts FOR VALUES WITH (MODULUS 4, REMAINDER 2);
CREATE TABLE IF NOT EXISTS posts.posts_p3 PARTITION OF posts.posts FOR VALUES WITH (MODULUS 4, REMAINDER 3);
CREATE INDEX IF NOT EXISTS posts_created_idx ON posts.posts (created_at DESC);
CREATE TABLE IF NOT EXISTS posts.comments (
    id          uuid PRIMARY KEY,
    post_id     uuid NOT NULL,
    author_id   uuid NOT NULL,
    author_name text NOT NULL,
    body        text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS comments_post_idx ON posts.comments (post_id, created_at);
"""

WRITE_URL = os.environ["DB_WRITE_URL"]
READ_URL = os.getenv("DB_READ_URL", WRITE_URL)

write_pool = make_pool(WRITE_URL)
# Tiempo de espera corto en la réplica para caer rápido al primario si no está.
read_pool = write_pool if READ_URL == WRITE_URL else make_pool(READ_URL, timeout=2.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    write_pool.open()
    if read_pool is not write_pool:
        read_pool.open()
    run_migrations(write_pool, DDL, lock_id=1002)
    yield
    write_pool.close()
    if read_pool is not write_pool:
        read_pool.close()


app = FastAPI(
    title="Blog CMS · posts-service",
    version="1.0.0",
    description="Publicaciones y comentarios. Lecturas en réplica, escrituras en primario.",
    docs_url="/api/posts/docs",
    openapi_url="/api/posts/openapi.json",
    lifespan=lifespan,
)
Instrumentator(excluded_handlers=["/metrics", "/healthz", "/readyz"]).instrument(app).expose(
    app, include_in_schema=False
)


@app.exception_handler(psycopg.OperationalError)
@app.exception_handler(PoolTimeout)
async def db_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Base de datos no disponible"})


# Si la réplica falla se deja de intentar durante este tiempo (cortacircuitos simple):
# así solo la primera petición paga la espera y las demás van directo al primario.
REPLICA_RETRY_SECONDS = 15
replica_down_until = 0.0


def read(sql: str, params: tuple = ()) -> list[dict]:
    """Consulta de solo lectura: primero la réplica; si falla, el primario."""
    global replica_down_until
    if read_pool is not write_pool and time.monotonic() >= replica_down_until:
        try:
            with read_pool.connection() as conn:
                return conn.execute(sql, params).fetchall()
        except (psycopg.OperationalError, PoolTimeout):
            replica_down_until = time.monotonic() + REPLICA_RETRY_SECONDS
    with write_pool.connection() as conn:
        return conn.execute(sql, params).fetchall()


class PostIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    cover_media_id: UUID | None = None


class PostOut(BaseModel):
    id: UUID
    author_id: UUID
    author_name: str
    title: str
    body: str
    cover_media_id: UUID | None
    created_at: datetime
    updated_at: datetime


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class CommentOut(BaseModel):
    id: UUID
    post_id: UUID
    author_id: UUID
    author_name: str
    body: str
    created_at: datetime


POST_COLUMNS = "id, author_id, author_name, title, body, cover_media_id, created_at, updated_at"


def get_post_for_update(conn, post_id: UUID, user: dict) -> dict:
    """Lee la publicación en el primario y verifica que el usuario pueda modificarla."""
    post = conn.execute(f"SELECT {POST_COLUMNS} FROM posts.posts WHERE id = %s", (post_id,)).fetchone()
    if post is None:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    if str(post["author_id"]) != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo el autor o un admin pueden modificarla")
    return post


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}


@app.get("/readyz", include_in_schema=False)
def readyz():
    with write_pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.get("/api/posts/stats", tags=["operación"])
def stats():
    """Evidencia de la Fase 3: filas por partición y rol de cada conexión
    (in_recovery = true significa que esa conexión es una réplica)."""
    partitions = read(
        "SELECT tableoid::regclass::text AS partition, count(*) AS rows "
        "FROM posts.posts GROUP BY 1 ORDER BY 1"
    )
    role_sql = "SELECT pg_is_in_recovery() AS in_recovery, host(inet_server_addr()) AS server"
    with write_pool.connection() as conn:
        write_db = conn.execute(role_sql).fetchone()
    read_db = None  # None = réplica no disponible: las lecturas están cayendo al primario
    if time.monotonic() >= replica_down_until:
        try:
            with read_pool.connection() as conn:
                read_db = conn.execute(role_sql).fetchone()
        except (psycopg.OperationalError, PoolTimeout):
            pass
    return {"partitions": partitions, "write_db": write_db, "read_db": read_db}


@app.get("/api/posts", response_model=list[PostOut], tags=["posts"])
def list_posts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    author_id: UUID | None = None,
):
    """Lista publicaciones, de la más reciente a la más antigua (lee de la réplica)."""
    if author_id:
        # Con author_id PostgreSQL consulta una sola partición (partition pruning).
        return read(
            f"SELECT {POST_COLUMNS} FROM posts.posts WHERE author_id = %s "
            "ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (author_id, limit, offset),
        )
    return read(
        f"SELECT {POST_COLUMNS} FROM posts.posts ORDER BY created_at DESC LIMIT %s OFFSET %s",
        (limit, offset),
    )


@app.post("/api/posts", response_model=PostOut, status_code=201, tags=["posts"])
def create_post(data: PostIn, user: dict = Depends(current_user)):
    with write_pool.connection() as conn:
        return conn.execute(
            "INSERT INTO posts.posts (id, author_id, author_name, title, body, cover_media_id) "
            f"VALUES (%s, %s, %s, %s, %s, %s) RETURNING {POST_COLUMNS}",
            (uuid.uuid4(), user["id"], user["username"], data.title, data.body, data.cover_media_id),
        ).fetchone()


@app.get("/api/posts/{post_id}", response_model=PostOut, tags=["posts"])
def get_post(post_id: UUID):
    sql = f"SELECT {POST_COLUMNS} FROM posts.posts WHERE id = %s"
    rows = read(sql, (post_id,))
    if not rows and read_pool is not write_pool:
        # Recién creada, la réplica puede ir atrasada: se confirma en el primario.
        with write_pool.connection() as conn:
            rows = conn.execute(sql, (post_id,)).fetchall()
    if not rows:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    return rows[0]


@app.put("/api/posts/{post_id}", response_model=PostOut, tags=["posts"])
def update_post(post_id: UUID, data: PostIn, user: dict = Depends(current_user)):
    with write_pool.connection() as conn:
        get_post_for_update(conn, post_id, user)
        return conn.execute(
            "UPDATE posts.posts SET title = %s, body = %s, cover_media_id = %s, updated_at = now() "
            f"WHERE id = %s RETURNING {POST_COLUMNS}",
            (data.title, data.body, data.cover_media_id, post_id),
        ).fetchone()


@app.delete("/api/posts/{post_id}", status_code=204, tags=["posts"])
def delete_post(post_id: UUID, user: dict = Depends(current_user)):
    with write_pool.connection() as conn:
        get_post_for_update(conn, post_id, user)
        conn.execute("DELETE FROM posts.comments WHERE post_id = %s", (post_id,))
        conn.execute("DELETE FROM posts.posts WHERE id = %s", (post_id,))


@app.get("/api/posts/{post_id}/comments", response_model=list[CommentOut], tags=["comentarios"])
def list_comments(post_id: UUID):
    return read(
        "SELECT id, post_id, author_id, author_name, body, created_at "
        "FROM posts.comments WHERE post_id = %s ORDER BY created_at",
        (post_id,),
    )


@app.post("/api/posts/{post_id}/comments", response_model=CommentOut, status_code=201, tags=["comentarios"])
def create_comment(post_id: UUID, data: CommentIn, user: dict = Depends(current_user)):
    with write_pool.connection() as conn:
        if conn.execute("SELECT 1 FROM posts.posts WHERE id = %s", (post_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Publicación no encontrada")
        return conn.execute(
            "INSERT INTO posts.comments (id, post_id, author_id, author_name, body) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id, post_id, author_id, author_name, body, created_at",
            (uuid.uuid4(), post_id, user["id"], user["username"], data.body),
        ).fetchone()
