"""Acceso a PostgreSQL: pool de conexiones y creación del esquema al arrancar."""
import logging
import os
import time

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

log = logging.getLogger("db")


def make_pool(url: str, timeout: float = 10.0) -> ConnectionPool:
    """Crea un pool (aún cerrado). Cada conexión se verifica antes de usarse,
    así una conexión rota por un failover de la base se descarta sola."""
    return ConnectionPool(
        url,
        min_size=1,
        max_size=int(os.getenv("DB_POOL_MAX", "5")),
        timeout=timeout,
        kwargs={"row_factory": dict_row},
        check=ConnectionPool.check_connection,
        open=False,
    )


def run_migrations(pool: ConnectionPool, ddl: str, lock_id: int, attempts: int = 30) -> None:
    """Ejecuta el DDL idempotente. El candado evita que dos réplicas del
    servicio creen las tablas al mismo tiempo; se reintenta si la base aún no está lista."""
    for attempt in range(1, attempts + 1):
        try:
            with pool.connection() as conn:
                conn.execute("SELECT pg_advisory_xact_lock(%s)", (lock_id,))
                conn.execute(ddl)
            return
        except Exception as exc:  # la base puede tardar en aceptar conexiones
            log.warning("base de datos no lista (intento %s/%s): %s", attempt, attempts, exc)
            time.sleep(2)
    raise RuntimeError("no fue posible preparar el esquema de la base de datos")
