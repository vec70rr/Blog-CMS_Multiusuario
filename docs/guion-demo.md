# Guion de la demo final en vivo (≈ 10 minutos)

Se evalúan 40 puntos aquí: sistema en Kubernetes
con observabilidad (25) y escalabilidad/resiliencia en vivo (15).

## Antes de entrar (30 minutos antes)

1. Clúster creado desde el día anterior (`terraform apply` + `./scripts/gke-deploy.sh`).
2. Comprobar: `kubectl -n blog get pods -o wide` → todo `Running`, réplicas en nodos distintos.
3. Sembrar contenido: `python3 scripts/sembrar_demo.py http://EXTERNAL-IP` (3 autores, 5
   publicaciones con portada y comentarios), y publicar una más en vivo desde el navegador.
4. Abrir y dejar listas **cuatro ventanas**:
   - **A.** Navegador con el blog (`http://EXTERNAL-IP`).
   - **B.** Grafana (`kubectl -n observability port-forward svc/grafana 3000:3000`), tablero
     «Blog CMS», rango 15 min, refresco 10 s.
   - **C.** Terminal con `./scripts/demo-failover.sh watch http://EXTERNAL-IP`.
     Para medir (lecturas y escrituras con tiempos): `python3 scripts/sonda_failover.py http://EXTERNAL-IP 120`.
   - **D.** Terminal libre para los comandos.
5. Plan B si falla la red del salón: el mismo sistema en kind (`./scripts/local-kind.sh` o
   `.\scripts\local-kind.ps1`) en una laptop, y las capturas del ensayo completo en GKE en
   `evidencias/proyecto/` (ver su README: cada paso del guion tiene su captura).

## Guion

| Min | Quién | Qué se muestra | Comando / acción | Qué decir |
|---|---|---|---|---|
| 0–1 | Integrante 1 | El producto | Ventana A: entrar, publicar con imagen, comentar | «Blog multiusuario; la imagen se guarda en Cloud Storage, no en el servidor» |
| 1–3 | Integrante 1 | Microservicios en Kubernetes | `kubectl -n blog get pods -o wide` · `kubectl -n blog get svc,hpa` · `kubectl get nodes -L topology.kubernetes.io/zone` | Cuatro servicios, dos réplicas cada uno, en nodos de dos zonas |
| 3–4 | Integrante 2 | Datos particionados y replicados | Navegador: `/api/posts/stats` · `kubectl -n blog get cluster blog-db` | Filas por partición; `in_recovery: true` es la réplica |
| 4–5 | Integrante 2 | Observabilidad | Ventana B | Las cuatro señales doradas y los dos SLOs en verde |
| 5–7 | Integrante 3 | **Elasticidad** | Lanzar k6 (abajo) y `kubectl -n blog get hpa -w` | Sube la CPU, el HPA agrega réplicas; se ve en Grafana |
| 7–9 | Integrante 3 | **Failover** | `./scripts/demo-failover.sh pod` y luego `db` | Ventana C sigue respondiendo 200; el primario cambia de instancia |
| 9–10 | Integrante 1 | Seguridad en una línea y cierre | `kubectl -n blog get networkpolicy` · consola: bucket privado | Menor privilegio, red segmentada, secretos fuera de Git |

Carga para el minuto 5 (versión corta, 3 minutos). En el ensayo, con 120 usuarios virtuales
el HPA llevó auth a 8 réplicas y posts a 6 y GKE pasó de 2 a 4 nodos; con 80 el efecto es
menor pero visible:

```bash
docker run --rm -i -e BASE_URL=http://EXTERNAL-IP -e PEAK_VUS=80 grafana/k6 run \
  --stage 30s:20,2m:80,30s:0 - < loadtest/blog.js
```

Si sobra tiempo: `./scripts/demo-failover.sh node` (vaciar un nodo completo) y después
`kubectl uncordon <nodo>`.

## Preguntas probables y dónde está la respuesta

| Pregunta | Respuesta corta | Dónde verlo |
|---|---|---|
| ¿Por qué Google Cloud y no AWS? | GKE con crédito que cubre la gestión, región en México, Workload Identity | `docs/fase1-...md` |
| ¿Qué pasa si se cae auth? | Los tokens ya emitidos siguen sirviendo; no se puede iniciar sesión | `docs/fase7-...md` §2 |
| ¿Cómo particionaron y por qué por autor? | Hash en 4 particiones; reparte parejo y poda por autor | `services/posts/app/main.py` (DDL) |
| ¿La réplica puede devolver datos viejos? | Sí, milisegundos; las operaciones que lo requieren leen del primario | función `read()` |
| ¿De dónde sale el 99.5 %? | Compuesto de SLAs = 99.88 % menos margen para fallas propias | `docs/slo.md` §0 |
| ¿Dónde están las contraseñas? | Secret Manager y Secrets de Kubernetes; hash bcrypt para usuarios | `docs/fase5-seguridad.md` |
| ¿Cómo sabe media que puede escribir en el bucket? | Workload Identity, sin llaves | `infra/terraform/main.tf` |
| Cambien algo en vivo | Subir `maxReplicas`, o cambiar el título en `index.html`, y redeplegar | `kubectl apply -k` / `gke-deploy.sh` |

## Después de la demo

1. Guardar capturas y la salida de k6 en `evidencias/`.
2. Exportar el costo real (*Billing → Reports*) para el reporte.
3. `terraform destroy` y verificar que no quedan recursos ni discos huérfanos.
