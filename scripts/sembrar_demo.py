#!/usr/bin/env python3
"""Siembra contenido de demostración (3 autores, 5 publicaciones con portada, comentarios) vía la API.
Uso: python3 scripts/sembrar_demo.py http://IP   (requiere Pillow: pip install pillow)"""
import io, json, sys, urllib.request, uuid
from PIL import Image, ImageDraw

B = sys.argv[1]

def req(method, path, body=None, token=None, ctype="application/json"):
    data = json.dumps(body).encode() if ctype == "application/json" and body is not None else body
    r = urllib.request.Request(B + path, data=data, method=method)
    if body is not None:
        r.add_header("Content-Type", ctype)
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(r) as resp:
        return json.loads(resp.read() or b"null")

def cover(text, c1, c2):
    im = Image.new("RGB", (960, 400))
    d = ImageDraw.Draw(im)
    for y in range(400):
        t = y / 400
        d.line([(0, y), (960, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
    d.text((40, 340), text, fill="white", font_size=36)
    buf = io.BytesIO(); im.save(buf, "PNG"); return buf.getvalue()

def upload(token, png):
    bnd = uuid.uuid4().hex
    body = (f"--{bnd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"portada.png\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + png + f"\r\n--{bnd}--\r\n".encode()
    return req("POST", "/api/media", body, token, f"multipart/form-data; boundary={bnd}")["id"]

users = {}
for u in ["mariana", "jorge", "sofia"]:
    try:
        req("POST", "/api/auth/register", {"username": u, "password": "Demo-12345", "email": f"{u}@example.com"})
    except urllib.error.HTTPError as e:
        assert e.code == 409, e
    users[u] = req("POST", "/api/auth/login", {"username": u, "password": "Demo-12345"})["access_token"]

posts = [
    ("mariana", "Bienvenidos al blog del equipo", "Este blog corre como microservicios en Kubernetes. Las portadas se guardan en Cloud Storage.", ((30, 60, 140), (90, 170, 220))),
    ("jorge", "Cómo particionamos las publicaciones", "Las publicaciones se reparten por hash del autor en cuatro particiones de PostgreSQL.", ((120, 40, 90), (230, 120, 90))),
    ("sofia", "Réplica de lectura y failover", "Las lecturas van a la réplica; si el primario cae, el operador promueve la réplica.", ((20, 110, 80), (140, 210, 120))),
    ("mariana", "Autoescalado con HPA", "Cuando sube la CPU, el HPA agrega réplicas y el autoescalador de GKE agrega nodos.", ((70, 40, 130), (180, 110, 220))),
    ("jorge", "Seguridad por capas", "NetworkPolicy, Workload Identity, bucket privado y secretos fuera de Git.", ((150, 90, 20), (240, 200, 80))),
]
ids = []
for author, title, body, colors in posts:
    mid = upload(users[author], cover(title, *colors))
    ids.append(req("POST", "/api/posts", {"title": title, "body": body, "cover_media_id": mid}, users[author])["id"])
req("POST", f"/api/posts/{ids[0]}/comments", {"body": "¡Qué buen inicio!"}, users["jorge"])
req("POST", f"/api/posts/{ids[0]}/comments", {"body": "La imagen carga rapidísimo."}, users["sofia"])
req("POST", f"/api/posts/{ids[2]}/comments", {"body": "Lo probamos en vivo en la demo."}, users["mariana"])
print(len(ids), "publicaciones; primera:", ids[0])
