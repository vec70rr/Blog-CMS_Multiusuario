#!/usr/bin/env bash
# Construye las imágenes, las sube a Artifact Registry y despliega todo en GKE.
# Uso (Cloud Shell, después de terraform apply):  ./scripts/gke-deploy.sh [etiqueta]
set -euo pipefail
cd "$(dirname "$0")/.."

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-northamerica-south1}"
ZONE="${ZONE:-${REGION}-a}"
TAG="${1:-$(date +%Y%m%d-%H%M)}"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/blog"
BUCKET="${PROJECT_ID}-blog-media"

echo "== Proyecto: $PROJECT_ID | Región: $REGION | Etiqueta: $TAG"
gcloud container clusters get-credentials blog-gke --zone "$ZONE" --project "$PROJECT_ID"
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

echo "== 1/5 Construir y subir imágenes"
for svc in auth posts media gateway; do
  docker build -t "${REGISTRY}/blog-${svc}:${TAG}" "services/${svc}"
  docker push "${REGISTRY}/blog-${svc}:${TAG}"
done

echo "== 2/5 Operador de PostgreSQL (CloudNativePG)"
helm repo add cnpg https://cloudnative-pg.github.io/charts >/dev/null 2>&1 || true
helm repo update >/dev/null
helm upgrade --install cnpg cnpg/cloudnative-pg --namespace cnpg-system --create-namespace --wait

echo "== 3/5 Secretos"
./scripts/gke-secrets.sh

echo "== 4/5 Aplicación"
kubectl kustomize k8s/overlays/gke \
  | sed -e "s|__PROJECT_ID__|${PROJECT_ID}|g" \
        -e "s|__BUCKET__|${BUCKET}|g" \
        -e "s|image: blog-\([a-z]*\):dev|image: ${REGISTRY}/blog-\1:${TAG}|g" \
  | kubectl apply -f -

echo "== 5/5 Observabilidad"
kubectl apply -k k8s/observability

echo "== Esperando a que todo esté listo..."
kubectl -n blog wait --for=condition=Ready cluster/blog-db --timeout=300s
for d in auth posts media gateway; do
  kubectl -n blog rollout status "deployment/$d" --timeout=300s
done

echo "== Dirección pública (puede tardar 1-2 minutos en aparecer):"
kubectl -n blog get service gateway
