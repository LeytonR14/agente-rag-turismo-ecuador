"""Conexión a Postgres (Supabase) y manejo de conversaciones por usuario."""
import logging
import os
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

# autocommit y dict_row son requeridos por PostgresSaver;
# prepare_threshold=0 evita errores con el pooler de Supabase.
logging.basicConfig(level=logging.WARNING)

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=3,
    timeout=20,
    kwargs={
        "autocommit": True,
        "prepare_threshold": 0,
        "row_factory": dict_row,
        "connect_timeout": 10,
    },
    open=False,
)
pool.open(wait=False)


def crear_conversacion(thread_id: str, user_id: str, titulo: str) -> None:
    with pool.connection() as conn:
        conn.execute(
            "insert into conversaciones (thread_id, user_id, titulo) values (%s, %s, %s) "
            "on conflict do nothing",
            (thread_id, user_id, titulo[:60]),
        )


def listar_conversaciones(user_id: str) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(
            "select thread_id::text, titulo from conversaciones "
            "where user_id = %s order by creado_en desc",
            (user_id,),
        ).fetchall()


def es_dueno(thread_id: str, user_id: str) -> bool:
    with pool.connection() as conn:
        fila = conn.execute(
            "select 1 as ok from conversaciones where thread_id = %s and user_id = %s",
            (thread_id, user_id),
        ).fetchone()
    return fila is not None
