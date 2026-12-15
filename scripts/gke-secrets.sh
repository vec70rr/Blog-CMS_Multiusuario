#!/usr/bin/env bash
# Crea los secretos del sistema SIN escribirlos en Git (Fase 5: secretos gestionados).
#  - JWT: se genera una sola vez y se guarda en Google Secret Manager; de ahí se copia
#    al Secret de Kubernetes blog-secrets.
#  - TLS: certificado autofirmado para el HTTPS del gateway.
#  - Grafana: contraseña aleatoria del usuario admin.
#  - Blog: contraseña inicial con la que se registra el usuario admin.
# Uso (Cloud Shell, con kubectl ya apuntando al clúster):  ./scripts/gke-secrets.sh
set -euo pipefail

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
SECRET_NAME="blog-jwt-secret"

kubectl create namespace blog --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace observability --dry-run=client -o yaml | kubectl apply -f -

# 1) JWT en Secret Manager (solo si aún no tiene ninguna versión).
if ! gcloud secrets versions describe latest --secret="$SECRET_NAME" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "Generando secreto JWT en Secret Manager..."
  openssl rand -base64 48 | tr -d '\n' | gcloud secrets versions add "$SECRET_NAME" --data-file=- --project="$PROJECT_ID"
fi
kubectl -n blog create secret generic blog-secrets \
  --from-literal=JWT_SECRET="$(gcloud secrets versions access latest --secret="$SECRET_NAME" --project="$PROJECT_ID")" \
  --dry-run=client -o yaml | kubectl apply -f -

# 2) Certificado autofirmado (válido 90 días) para el gateway.
if ! kubectl -n blog get secret gateway-tls >/dev/null 2>&1; then
  TMP="$(mktemp -d)"
  openssl req -x509 -nodes -newkey rsa:2048 -days 90 \
    -keyout "$TMP/tls.key" -out "$TMP/tls.crt" -subj "/CN=blog-cms.local" >/dev/null 2>&1
  kubectl -n blog create secret tls gateway-tls --cert="$TMP/tls.crt" --key="$TMP/tls.key"
  rm -rf "$TMP"
fi

# 3) Contraseña de Grafana.
if ! kubectl -n observability get secret grafana-admin >/dev/null 2>&1; then
  kubectl -n observability create secret generic grafana-admin \
    --from-literal=password="$(openssl rand -base64 18)"
fi

# 4) Contraseña inicial del usuario admin del blog.
if ! kubectl -n blog get secret blog-admin >/dev/null 2>&1; then
  kubectl -n blog create secret generic blog-admin \
    --from-literal=password="$(openssl rand -hex 16)"
fi

echo "Secretos listos. Regístrate en el blog como 'admin' con esta contraseña:"
echo "  kubectl -n blog get secret blog-admin -o jsonpath='{.data.password}' | base64 -d"
echo "Contraseña de Grafana:"
echo "  kubectl -n observability get secret grafana-admin -o jsonpath='{.data.password}' | base64 -d"
