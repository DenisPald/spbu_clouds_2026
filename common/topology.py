import pika

EXCHANGE = "calc.tasks"
EXCHANGE_TYPE = "topic"
WORK_QUEUE = "calc.jobs"
DLX = "calc.dlx"
DLQ = "calc.dlq"
FAILED_ROUTING_KEY = "failed"
OPERATIONS = ("add", "sub", "mul", "div")


def routing_key(operation: str) -> str:
    return f"calc.{operation}"


def declare_topology(channel: pika.adapters.blocking_connection.BlockingChannel) -> None:
    channel.exchange_declare(exchange=EXCHANGE, exchange_type=EXCHANGE_TYPE, durable=True)
    channel.exchange_declare(exchange=DLX, exchange_type="direct", durable=True)

    channel.queue_declare(queue=DLQ, durable=True, arguments={"x-queue-type": "quorum"})
    channel.queue_bind(queue=DLQ, exchange=DLX, routing_key=FAILED_ROUTING_KEY)

    channel.queue_declare(
        queue=WORK_QUEUE,
        durable=True,
        arguments={
            "x-queue-type": "quorum",
            "x-dead-letter-exchange": DLX,
            "x-dead-letter-routing-key": FAILED_ROUTING_KEY,
        },
    )
    for operation in OPERATIONS:
        channel.queue_bind(
            queue=WORK_QUEUE,
            exchange=EXCHANGE,
            routing_key=routing_key(operation),
        )
