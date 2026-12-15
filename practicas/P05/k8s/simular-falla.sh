#!/bin/bash
# Borra un pod de mi-app y mide cuánto tarda el Deployment en volver a tener 2 réplicas listas.
export LC_NUMERIC=C
V=$(kubectl get pods -l app=mi-app -o jsonpath='{.items[0].metadata.name}')
echo "Antes:"; kubectl get pods -l app=mi-app --no-headers | awk '{print "  "$1, $2, $3}'
t0=$(date +%s.%N); kubectl delete pod "$V" --wait=false
sleep 0.3
until [ "$(kubectl get deploy mi-app -o jsonpath='{.status.readyReplicas}')" = 2 ] && \
      ! kubectl get pods -l app=mi-app -o name | grep -q "$V"; do sleep 0.2; done
t1=$(date +%s.%N)
echo "Después:"; kubectl get pods -l app=mi-app --no-headers | awk '{print "  "$1, $2, $3, "edad " $5}'
printf "Pod borrado: %s · 2/2 réplicas listas de nuevo en %.1f s\n" "$V" "$(echo "$t1 - $t0" | bc)"
