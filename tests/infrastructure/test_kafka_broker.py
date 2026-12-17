from typing import Any

import pytest

from src.infrastructure.messaging.kafka_broker import KafkaMessageBroker, serialize
from src.tracing import TRACE_HEADER


class FakeProducer:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any], Any]] = []

    async def send_and_wait(
        self,
        topic: str,
        payload: dict[str, Any],
        headers: Any = None,
    ) -> None:
        self.calls.append((topic, payload, headers))


@pytest.mark.asyncio
async def test_broker_sends_trace_id_header() -> None:
    producer = FakeProducer()
    broker = KafkaMessageBroker(producer, topic="ads")

    await broker.send({"event": "ad.created"}, trace_id="trace-123")

    assert producer.calls == [
        (
            "ads",
            {"event": "ad.created"},
            [(TRACE_HEADER, b"trace-123")],
        )
    ]


def test_serialize_keeps_payload_unchanged() -> None:
    assert (
        serialize({"event": "ad.created", "payload": {"ad_id": 1}})
        == b'{"event": "ad.created", "payload": {"ad_id": 1}}'
    )
