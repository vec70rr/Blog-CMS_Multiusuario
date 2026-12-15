"""auth-service: registro, inicio de sesión y perfil de los usuarios del blog."""
import hmac
import os
import uuid
from contextlib import asynccontextmanager

import bcrypt
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, Field

from .db import make_pool, run_migrations
from .security import create_token, current_user

DDL = """
CREATE SCHEMA IF NOT EXISTS auth;
CREATE TABLE IF NOT EXISTS auth.users (
    id            uuid PRIMARY KEY,
    username      text NOT NULL UNIQUE,
    email         text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    role          text NOT NULL DEFAULT 'author',
    created_at    timestamptz NOT NULL DEFAULT now()
);
"""

# Usuarios que reciben rol admin al registrarse (lista separada por comas).
ADMIN_USERS = {u.strip() for u in os.getenv("ADMIN_USERS", "").split(",") if u.strip()}
# Esos nombres solo se pueden registrar con esta contraseña inicial (llega de un Secret).
# Sin ella nadie puede registrarlos: así un extraño no se vuelve admin por llegar primero.
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

pool = make_pool(os.environ["DB_WRITE_URL"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    run_migrations(pool, DDL, lock_id=1001)
    yield
    pool.close()


app = FastAPI(
    title="Blog CMS · auth-service",
    version="1.0.0",
    description="Registro, login (JWT) y perfil de usuarios.",
    docs_url="/api/auth/docs",
    openapi_url="/api/auth/openapi.json",
    lifespan=lifespan,
)
Instrumentator(excluded_handlers=["/metrics", "/healthz", "/readyz"]).instrument(app).expose(
    app, include_in_schema=False
)


@app.exception_handler(psycopg.OperationalError)
@app.exception_handler(PoolTimeout)
async def db_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Base de datos no disponible"})


class RegisterIn(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,30}$")
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    username: str
    password: str = Field(max_length=72)


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}


@app.get("/readyz", include_in_schema=False)
def readyz():
    with pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ready"}


@app.post("/api/auth/register", response_model=UserOut, status_code=201, tags=["auth"])
def register(data: RegisterIn):
    """Crea un usuario. La contraseña se guarda como hash bcrypt, nunca en claro."""
    if data.username in ADMIN_USERS and not (
        ADMIN_PASSWORD and hmac.compare_digest(data.password.encode(), ADMIN_PASSWORD.encode())
    ):
        raise HTTPException(status_code=403, detail="Nombre de usuario reservado")
    password_hash = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    role = "admin" if data.username in ADMIN_USERS else "author"
    user_id = str(uuid.uuid4())
    try:
        with pool.connection() as conn:
            conn.execute(
                "INSERT INTO auth.users (id, username, email, password_hash, role) VALUES (%s, %s, %s, %s, %s)",
                (user_id, data.username, data.email.lower(), password_hash, role),
            )
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="El usuario o el correo ya existen")
    return UserOut(id=user_id, username=data.username, email=data.email.lower(), role=role)


@app.post("/api/auth/login", response_model=TokenOut, tags=["auth"])
def login(data: LoginIn):
    """Verifica credenciales y devuelve un JWT con vigencia limitada."""
    with pool.connection() as conn:
        user = conn.execute(
            "SELECT id, username, password_hash, role FROM auth.users WHERE username = %s",
            (data.username,),
        ).fetchone()
    if user is None or not bcrypt.checkpw(data.password.encode(), user["password_hash"].encode()):
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
    return TokenOut(access_token=create_token(str(user["id"]), user["username"], user["role"]))


@app.get("/api/auth/me", response_model=UserOut, tags=["auth"])
def me(user: dict = Depends(current_user)):
    """Perfil del usuario dueño del token."""
    with pool.connection() as conn:
        row = conn.execute(
            "SELECT id, username, email, role FROM auth.users WHERE id = %s", (user["id"],)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="El usuario ya no existe")
    return UserOut(id=str(row["id"]), username=row["username"], email=row["email"], role=row["role"])
