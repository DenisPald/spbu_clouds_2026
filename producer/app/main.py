import json
import logging
import os
import random
import signal
import time
import uuid

import pika

from common.rabbit import connect
from common.topology import EXCHANGE, declare_topology, routing_key

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logging.getLogger("pika").setLevel(logging.WARNING)
log = logging.getLogger("producer")

AMQP_URL = os.getenv("AMQP_URL", "amqp://app:app_password@rabbitmq:5672/%2F")
INTERVAL = float(os.getenv("INTERVAL_SECONDS", "2"))

# Каждый пятый запрос — деление на ноль: он должен попасть в DLQ.
TASKS = (
    ("add", lambda: (random.randint(1, 100), random.randint(1, 100))),
    ("sub", lambda: (random.randint(1, 100), random.randint(1, 100))),
    ("mul", lambda: (random.randint(1, 20), random.randint(1, 20))),
    ("div", lambda: (random.randint(1, 100), random.randint(1, 20))),
    ("div", lambda: (random.randint(1, 100), 0)),
)


def open_channel(connection: pika.BlockingConnection):
    channel = connection.channel()
    declare_topology(channel)
    return channel


def main() -> None:
    stop = False

    def handle_stop(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, handle_stop)
    signal.signal(signal.SIGINT, handle_stop)

    connection = connect(AMQP_URL)
    channel = open_channel(connection)
    log.info("producer started: exchange=%s interval=%ss", EXCHANGE, INTERVAL)

    index = 0
    while not stop:
        operation, make_operands = TASKS[index % len(TASKS)]
        a, b = make_operands()
        task_id = uuid.uuid4().hex[:8]
        key = routing_key(operation)
        task = {"task_id": task_id, "op": operation, "a": a, "b": b}

        try:
            channel.basic_publish(
                exchange=EXCHANGE,
                routing_key=key,
                body=json.dumps(task),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=2,
                    message_id=task_id,
                ),
            )
            log.info(
                "published task_id=%s op=%s a=%s b=%s routing_key=%s",
                task_id, operation, a, b, key,
            )
            index += 1
        except (pika.exceptions.AMQPConnectionError, pika.exceptions.StreamLostError) as exc:
            log.warning("publish failed: %s; reconnecting", exc)
            time.sleep(INTERVAL)
            connection = connect(AMQP_URL)
            channel = open_channel(connection)
            continue

        time.sleep(INTERVAL)

    connection.close()
    log.info("producer stopped")


if __name__ == "__main__":
    main()
