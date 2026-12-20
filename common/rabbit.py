import logging
import time

import pika

log = logging.getLogger(__name__)


def connect(url: str, attempts: int = 30, delay: float = 2.0) -> pika.BlockingConnection:
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            params = pika.URLParameters(url)
            params.heartbeat = 30
            params.blocked_connection_timeout = 30
            return pika.BlockingConnection(params)
        except pika.exceptions.AMQPConnectionError as exc:
            last_error = exc
            log.warning("RabbitMQ is not ready (attempt %s/%s): %s", attempt, attempts, exc)
            time.sleep(delay)
    raise RuntimeError("RabbitMQ is unreachable") from last_error
