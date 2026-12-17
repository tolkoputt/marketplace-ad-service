import json
import typing

from aiokafka import AIOKafkaProducer

from src.application.ports.message_broker import MessageBroker
from src.tracing import TRACE_HEADER


class KafkaMessageBroker(MessageBroker):
    def __init__(self, producer: AIOKafkaProducer, topic: str) -> None:
        self._producer = producer
        self._topic = topic

    async def send(
        self,
        payload: dict[str, typing.Any],
        trace_id: str,
    ) -> None:
        await self._producer.send_and_wait(
            self._topic,
            payload,
            headers=[(TRACE_HEADER, trace_id.encode("ascii"))],
        )


def serialize(value: dict[str, typing.Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")
