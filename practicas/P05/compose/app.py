import os

import psycopg
from flask import Flask

app = Flask(__name__)
DSN = os.environ["DATABASE_URL"]


def init():
    with psycopg.connect(DSN) as c:
        c.execute("CREATE TABLE IF NOT EXISTS visitas (id serial PRIMARY KEY, ts timestamptz DEFAULT now())")


@app.route("/")
def index():
    with psycopg.connect(DSN) as c:
        c.execute("INSERT INTO visitas DEFAULT VALUES")
        total, ultima = c.execute("SELECT count(*), max(ts) FROM visitas").fetchone()
        version = c.execute("SELECT version()").fetchone()[0].split(",")[0]
    return (f"<h1>Contador de visitas</h1><p>Visitas guardadas en PostgreSQL: <b>{total}</b></p>"
            f"<p>Última: {ultima:%Y-%m-%d %H:%M:%S}</p><p>Servidor de base de datos: {version} "
            f"(host <code>db</code>, resuelto por el DNS interno de Docker)</p>")


init()
