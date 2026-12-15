#!/usr/bin/env python3
"""Latencia HTTP a extremos regionales: 1 petición de calentamiento + N sobre la misma conexión TLS; reporta la mediana.
Uso: python3 latencia.py [N]   (solo biblioteca estándar)"""
import http.client, statistics, sys, time

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
EXTREMOS = [  # (proveedor, región, host, ruta)
    ("GCP", "northamerica-south1 (Querétaro)", "lat-mx-1015491712335.northamerica-south1.run.app", "/"),
    ("GCP", "us-east4 (Virginia)", "lat-va-1015491712335.us-east4.run.app", "/"),
    ("OCI", "mx-queretaro-1 (Querétaro)", "objectstorage.mx-queretaro-1.oraclecloud.com", "/"),
    ("OCI", "us-ashburn-1 (Virginia)", "objectstorage.us-ashburn-1.oraclecloud.com", "/"),
    ("AWS", "mx-central-1 (Querétaro)", "dynamodb.mx-central-1.amazonaws.com", "/ping"),
    ("AWS", "us-east-1 (Virginia)", "dynamodb.us-east-1.amazonaws.com", "/ping"),
]


def medir(host, ruta):
    c = http.client.HTTPSConnection(host, timeout=10)
    c.request("GET", ruta); c.getresponse().read()  # calentamiento: DNS + TCP + TLS
    tiempos = []
    for _ in range(N):
        t = time.perf_counter(); c.request("GET", ruta); c.getresponse().read()
        tiempos.append((time.perf_counter() - t) * 1000)
    c.close()
    return statistics.median(tiempos), min(tiempos)


if __name__ == "__main__":
    print(f"{'Proveedor':9} {'Región':34} {'mediana':>9} {'mínimo':>8}   (N={N})")
    for prov, reg, host, ruta in EXTREMOS:
        try:
            med, mn = medir(host, ruta)
            print(f"{prov:9} {reg:34} {med:7.1f} ms {mn:6.1f} ms")
        except Exception as e:
            print(f"{prov:9} {reg:34} error: {e}")
