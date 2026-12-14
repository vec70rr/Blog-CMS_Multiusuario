"""media-service: imágenes del blog guardadas en almacenamiento de objetos.

En la nube usa un bucket PRIVADO de Google Cloud Storage y se autentica con
Workload Identity (sin llaves). En local usa el emulador fake-gcs-server
(variable STORAGE_EMULATOR_HOST). El código es el mismo en ambos casos.
"""
import os
import uuid
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Response, UploadFile
from fastapi.responses import JSONResponse
from google.api_core.exceptions import Conflict, GoogleAPIError
from google.auth.credentials import AnonymousCredentials
from google.cloud import storage
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel

from .security import current_user

BUCKET_NAME = os.environ["MEDIA_BUCKET"]
MAX_BYTES = int(os.getenv("MEDIA_MAX_BYTES", str(5 * 1024 * 1024)))  # 5 MB

_bucket = None


def get_bucket():
    """Cliente perezoso: se crea en la primera petición y se reutiliza."""
    global _bucket
    if _bucket is None:
        if os.getenv("STORAGE_EMULATOR_HOST"):
            client = storage.Client(project="local", credentials=AnonymousCredentials())
            bucket = client.bucket(BUCKET_NAME)
            try:
                client.create_bucket(bucket)  # el emulador arranca vacío
            except Conflict:
                pass
        else:
            bucket = storage.Client().bucket(BUCKET_NAME)
        _bucket = bucket
    return _bucket


def detect_image_type(data: bytes) -> str | None:
    """Identifica el tipo por los primeros bytes; no se confía en lo que diga el cliente."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


app = FastAPI(
    title="Blog CMS · media-service",
    version="1.0.0",
    description="Carga y entrega de imágenes en almacenamiento de objetos.",
    docs_url="/api/media/docs",
    openapi_url="/api/media/openapi.json",
)
Instrumentator(excluded_handlers=["/metrics", "/healthz", "/readyz"]).instrument(app).expose(
    app, include_in_schema=False
)


@app.exception_handler(GoogleAPIError)
async def storage_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Almacenamiento de objetos no disponible"})


class MediaOut(BaseModel):
    id: UUID
    url: str
    content_type: str
    size: int


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}


@app.get("/readyz", include_in_schema=False)
def readyz():
    get_bucket()
    return {"status": "ready"}


@app.post("/api/media", response_model=MediaOut, status_code=201, tags=["media"])
def upload(file: UploadFile, user: dict = Depends(current_user)):
    """Sube una imagen (JPEG, PNG, GIF o WebP, máximo 5 MB)."""
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="La imagen supera el tamaño máximo")
    content_type = detect_image_type(data)
    if content_type is None:
        raise HTTPException(status_code=415, detail="Solo se aceptan imágenes JPEG, PNG, GIF o WebP")
    media_id = uuid.uuid4()
    blob = get_bucket().blob(str(media_id))
    blob.metadata = {"owner": user["id"]}
    blob.upload_from_string(data, content_type=content_type)
    return MediaOut(id=media_id, url=f"/api/media/{media_id}", content_type=content_type, size=len(data))


@app.get("/api/media/{media_id}", tags=["media"])
def download(media_id: UUID):
    """Entrega la imagen. El bucket es privado: solo este servicio lo lee."""
    blob = get_bucket().get_blob(str(media_id))
    if blob is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    return Response(
        content=blob.download_as_bytes(),
        media_type=blob.content_type,
        headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"},
    )


@app.delete("/api/media/{media_id}", status_code=204, tags=["media"])
def delete(media_id: UUID, user: dict = Depends(current_user)):
    blob = get_bucket().get_blob(str(media_id))
    if blob is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    owner = (blob.metadata or {}).get("owner")
    if owner != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Solo quien la subió o un admin pueden borrarla")
    blob.delete()
