"""Minimal RabbitMQ helpers (sync pika)."""
from __future__ import annotations

import json

import pika

from app.config import get_settings

# Queue names used by the service.
PAYMENT_EVENTS_QUEUE = "payment.events"
SEND_JOBS_QUEUE = "send.jobs"

def _connection() -> pika.BlockingConnection:
    # Create a blocking connection using the configured AMQP URL.
    return pika.BlockingConnection(pika.URLParameters(get_settings().queue_url))

def publish(queue: str, payload: dict) -> None:
    # Publish a JSON message to a durable queue; messages are marked persistent.
    connection = _connection()
    try:
        channel = connection.channel()
        # Ensure the target queue exists before publishing.
        channel.queue_declare(queue=queue, durable=True)
        channel.basic_publish(
            exchange="",
            routing_key=queue,
            body=json.dumps(payload),
            properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
        )
    finally:
        # Always close the connection to avoid leaking sockets/channels.
        connection.close()

def consume(queue: str, handler, *, prefetch: int = 10) -> None:
    # Consume messages from a durable queue and dispatch each payload to `handler`.
    connection = _connection()
    channel = connection.channel()
    channel.queue_declare(queue=queue, durable=True)
    channel.basic_consume(prefetch_count=prefetch)

    def _callback(ch, method, _props, body):
        try:
            # Decode JSON payload and hand off to the caller-provided handler.
            handler(json.loads(body))
            # Ack on success so the broker can discard the message.
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception:
            # Ack (without requeue) on failure to prevent poison-message loops.
            ch.basic_ack(delivery_tag=method.delivery_tag, requeue=False)

    channel.basic_consume(queue=queue, on_message_callback=_callback)
    # Blocks the current thread and processes messages until interrupted.
    channel.start_consuming()