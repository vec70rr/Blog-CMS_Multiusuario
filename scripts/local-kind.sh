#!/usr/bin/env bash
# Levanta TODO el sistema en un clúster Kubernetes local (kind) en Linux o macOS.
# Equivale a scripts/local-kind.ps1. Requisitos: docker, kind, kubectl y helm.
# Uso:  ./scripts/local-kind.sh      ->  http://localhost:8080
set -euo pipefail
cd "$(dirname "$0")/.."

if ! kind get clusters | grep -qx blog; then
  echo "== Crear clúster kind de 3 nodos"
  kind create cluster --name blog --config k8s/overlays/local/kind-config.yaml
fi

for svc in auth posts media gateway; do
  echo "== Construir y cargar blog-$svc"
  docker build -t "blog-${svc}:dev" "services/${svc}"
  kind load docker-image "blog-${svc}:dev" --name blog
done

echo "== metrics-server (necesario para el autoescalado)"
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
# kind usa certificados propios en el kubelet: metrics-server debe aceptarlos.
if ! kubectl -n kube-system get deployment metrics-server -o jsonpath='{.spec.template.spec.containers[0].args}' | grep -q kubelet-insecure-tls; then
  kubectl -n kube-system patch deployment metrics-server --type=json \
    -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
fi

echo "== Operador de PostgreSQL (CloudNativePG)"
helm repo add cnpg https://cloudnative-pg.github.io/charts --force-update >/dev/null
helm repo update >/dev/null
helm upgrade --install cnpg cnpg/cloudnative-pg --namespace cnpg-system --create-namespace --wait

kubectl create namespace blog --dry-run=client -o yaml | kubectl apply -f -
kubectl create namespace observability --dry-run=client -o yaml | kubectl apply -f -

# Secretos aleatorios solo para el entorno local (no se guardan en ningún archivo).
secret() { # namespace nombre clave bytes
  kubectl -n "$1" get secret "$2" >/dev/null 2>&1 ||
    kubectl -n "$1" create secret generic "$2" --from-literal="$3=$(openssl rand -hex "$4")"
}
secret blog blog-secrets JWT_SECRET 32
secret blog blog-admin password 16
secret observability grafana-admin password 12

echo "== Aplicación y observabilidad"
kubectl apply -k k8s/overlays/local
kubectl apply -k k8s/observability

echo "== Esperando a que todo esté listo..."
kubectl -n blog wait --for=condition=Ready cluster/blog-db --timeout=300s
for d in auth posts media gateway; do
  kubectl -n blog rollout status "deployment/$d" --timeout=300s
done
echo "Listo: http://localhost:8080   (API: http://localhost:8080/api/posts/docs)"
echo "Contraseña para registrar al usuario 'admin':"
echo "  kubectl -n blog get secret blog-admin -o jsonpath='{.data.password}' | base64 -d"
