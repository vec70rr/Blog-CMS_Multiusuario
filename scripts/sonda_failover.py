#!/usr/bin/env python3
"""Sonda de disponibilidad para failover: cada 0.5 s hace una lectura (GET /api/posts) y cada 1 s
una escritura (POST /api/posts). Imprime una línea por petición con el segundo relativo.
Uso: python3 scripts/sonda_failover.py http://IP SEGUNDOS > sonda.log
Resumen: awk '{print $3, $5}' sonda.log | sort | uniq -c"""
import json, sys, threading, time, urllib.request, urllib.error

B, DUR = sys.argv[1], float(sys.argv[2])
t0 = time.time()
lock = threading.Lock()

def call(method, path, body=None, token=None):
    r = urllib.request.Request(B + path, data=json.dumps(body).encode() if body else None, method=method)
    r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=3) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return 0, str(e).encode()

try:
    call("POST", "/api/auth/register", {"username": "sonda", "password": "Sonda-12345", "email": "sonda@example.com"})
except Exception:
    pass
token = json.loads(call("POST", "/api/auth/login", {"username": "sonda", "password": "Sonda-12345"})[1])["access_token"]

def loop(kind, period):
    n = 0
    while time.time() - t0 < DUR:
        start = time.time()
        if kind == "lectura":
            code, _ = call("GET", "/api/posts?limit=1")
        else:
            n += 1
            code, _ = call("POST", "/api/posts", {"title": f"Sonda failover {n}", "body": "escritura de prueba"}, token)
        ms = (time.time() - start) * 1000
        with lock:
            print(f"t={start - t0:6.1f}s {kind:9} HTTP {code} {ms:6.0f} ms", flush=True)
        time.sleep(max(0, period - (time.time() - start)))

ts = [threading.Thread(target=loop, args=a) for a in (("lectura", 0.5), ("escritura", 1.0))]
[t.start() for t in ts]
[t.join() for t in ts]
