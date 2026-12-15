#!/usr/bin/env bash
# Guion de la demo de resiliencia (Fase 7). Ejecuta UN paso a la vez:
#   ./scripts/demo-failover.sh pod      -> mata un pod de posts
#   ./scripts/demo-failover.sh db       -> mata el primario de PostgreSQL (la réplica se promueve)
#   ./scripts/demo-failover.sh node     -> vacía un nodo completo (simula apagar una instancia)
#   ./scripts/demo-failover.sh watch URL -> sondea la URL cada segundo (déjalo en otra terminal)
set -euo pipefail

case "${1:-}" in
  watch)
    URL="${2:?falta la URL, por ejemplo http://1.2.3.4}"
    while true; do
      code=$(curl -s -o /dev/null -m 3 -w '%{http_code}' "$URL/api/posts?limit=1" || true)
      echo "$(date +%H:%M:%S)  HTTP $code"
      sleep 1
    done
    ;;
  pod)
    POD=$(kubectl -n blog get pods -l app=posts -o jsonpath='{.items[0].metadata.name}')
    echo "Eliminando el pod $POD ..."
    kubectl -n blog delete pod "$POD" --wait=false
    kubectl -n blog get pods -l app=posts -w
    ;;
  db)
    PRIMARY=$(kubectl -n blog get cluster blog-db -o jsonpath='{.status.currentPrimary}')
    echo "Primario actual: $PRIMARY. Eliminándolo ..."
    kubectl -n blog delete pod "$PRIMARY" --wait=false
    echo "Observa cómo cambia el primario (Ctrl+C para salir):"
    kubectl -n blog get cluster blog-db -w
    ;;
  node)
    NODE=$(kubectl -n blog get pods -l app=gateway -o jsonpath='{.items[0].spec.nodeName}')
    echo "Vaciando el nodo $NODE (sus pods se recrean en los otros nodos) ..."
    kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data
    kubectl get nodes
    kubectl -n blog get pods -o wide
    echo "Para regresarlo al servicio:  kubectl uncordon $NODE"
    ;;
  *)
    grep '^#   ' "$0" | sed 's/^#   //'
    exit 1
    ;;
esac
