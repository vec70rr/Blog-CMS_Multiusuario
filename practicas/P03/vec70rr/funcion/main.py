"""Función HTTP (Cloud Run functions, Python): recibe ?nombre= y responde un JSON de bienvenida."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import functions_framework


@functions_framework.http
def bienvenida(request):
    nombre = (request.args.get("nombre") or "alumno").strip()[:60]
    cuerpo = {
        "nombre": nombre,
        "fecha_hora": datetime.now(ZoneInfo("America/Mexico_City")).isoformat(timespec="seconds"),
        "proveedor": "Google Cloud — Cloud Run functions (northamerica-south1, Querétaro)",
        "mensaje": f"¡Bienvenido, {nombre}! Esta respuesta la generó una función serverless.",
    }
    # ensure_ascii=False para que los acentos se vean tal cual en el navegador
    return json.dumps(cuerpo, ensure_ascii=False, indent=2), 200, {"Content-Type": "application/json; charset=utf-8"}
