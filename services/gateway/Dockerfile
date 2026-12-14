# Imagen de nginx que no corre como root y escucha en 8080.
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY nginx/routes.inc /etc/nginx/routes.inc
COPY web /usr/share/nginx/html

EXPOSE 8080
