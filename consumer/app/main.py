import json
import logging
import os

import pika

from common.rabbit import connect
from common.topology import DLQ, WORK_QUEUE, declare_topology

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logging.getLogger("pika").setLevel(logging.WARNING)
log = logging.getLogger("consumer")

AMQP_URL = os.getenv("AMQP_URL", "amqp://app:app_password@rabbitmq:5672/%2F")


class TaskError(ValueError):
    pass


def calculate(op, a, b):
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        raise TaskError("a and b must be numbers")

    if op == "add":
        result = a + b
    elif op == "sub":
        result = a - b
    elif op == "mul":
        result = a * b
    elif op == "div":
        if b == 0:
            raise TaskError("division by zero")
        result = round(a / b, 10)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
    else:
        raise TaskError(f"unknown operation: {op}")

    return result


def handle(channel, method, properties, body) -> None:
    task_id = "?"
    try:
        task = json.loads(body)
        task_id = str(task.get("task_id", "?"))
        op = task["op"]
        a = task["a"]
        b = task["b"]
        result = calculate(op, a, b)
    except Exception as exc:
        log.error(
            "task_id=%s routing_key=%s failed: %s; rejected to DLQ %s",
            task_id, method.routing_key, exc, DLQ,
        )
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return

    log.info(
        "task_id=%s routing_key=%s op=%s a=%s b=%s result=%s",
        task_id, method.routing_key, op, a, b, result,
    )
    channel.basic_ack(delivery_tag=method.delivery_tag)


def main() -> None:
    connection = connect(AMQP_URL)
    channel = connection.channel()
    declare_topology(channel)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue=WORK_QUEUE, on_message_callback=handle, auto_ack=False)
    log.info("consumer started: queue=%s", WORK_QUEUE)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        channel.stop_consuming()
    finally:
        if connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
