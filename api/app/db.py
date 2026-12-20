import logging
import os
import time

import psycopg
from psycopg.rows import dict_row

log = logging.getLogger(__name__)

DEFAULT_DATABASE_URL = "postgresql://app:app_password@db:5432/appdb"


def database_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


def connection() -> psycopg.Connection:
    return psycopg.connect(
        database_url(),
        connect_timeout=3,
        row_factory=dict_row,
    )


def wait_until_ready(attempts: int = 30, delay: float = 1.0) -> bool:
    for attempt in range(1, attempts + 1):
        try:
            with connection() as conn:
                conn.execute("SELECT 1")
            log.info("database is ready after %s attempt(s)", attempt)
            return True
        except psycopg.OperationalError as exc:
            log.warning("database not ready (attempt %s/%s): %s", attempt, attempts, exc)
            time.sleep(delay)

    log.error("database is unreachable; API starts and reports 503 until it recovers")
    return False
