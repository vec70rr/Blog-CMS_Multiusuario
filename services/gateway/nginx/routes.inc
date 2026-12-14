# Rutas compartidas por el servidor HTTP (8080) y el HTTPS (8443, solo en GKE).
server_tokens off;
client_max_body_size 6m;

add_header X-Content-Type-Options "nosniff" always;
add_header X-Frame-Options "DENY" always;
add_header Referrer-Policy "no-referrer" always;

proxy_set_header Host $host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_connect_timeout 3s;
proxy_read_timeout 30s;
# Si una réplica no responde, nginx reintenta en otra (solo métodos idempotentes).
proxy_next_upstream error timeout http_502 http_503;

location = /healthz {
    access_log off;
    default_type text/plain;
    return 200 "ok\n";
}

location /api/auth/ {
    limit_req zone=auth_limit burst=20 nodelay;
    proxy_pass http://auth:8000;
}

location /api/posts {
    proxy_pass http://posts:8000;
}

location /api/media {
    proxy_pass http://media:8000;
}

location / {
    root /usr/share/nginx/html;
    try_files $uri /index.html;
    # Un add_header dentro de location reemplaza a los del servidor, por eso se repiten.
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "no-referrer" always;
    # El frontend solo carga recursos propios (la política no aplica a /api/*/docs).
    add_header Content-Security-Policy "default-src 'self'; img-src 'self' data:" always;
}
