"""JWT compartido entre microservicios (HS256). El secreto llega por variable de
entorno desde un Secret de Kubernetes; nunca se escribe en el código ni en Git."""
import os
import time

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = os.environ["JWT_SECRET"]
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET debe tener al menos 32 caracteres")
JWT_TTL_SECONDS = int(os.getenv("JWT_TTL_SECONDS", "3600"))

bearer = HTTPBearer(auto_error=False)


def create_token(user_id: str, username: str, role: str) -> str:
    now = int(time.time())
    claims = {"sub": user_id, "username": username, "role": role, "iat": now, "exp": now + JWT_TTL_SECONDS}
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    """Dependencia de FastAPI: valida el token y devuelve {id, username, role}."""
    if creds is None:
        raise HTTPException(status_code=401, detail="Falta el token (Authorization: Bearer ...)")
    try:
        claims = jwt.decode(creds.credentials, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")
    return {"id": claims["sub"], "username": claims["username"], "role": claims["role"]}
