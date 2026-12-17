from typing import Any

import pytest

from src.application.ports.message_broker import MessageBroker
from src.application.services.outbox_relay import OutboxRelay
from src.tracing import get_trace_id
from tests.conftest import FakeMessageBroker, FakeUnitOfWork


class RaisingBroker(MessageBroker):
    def __init__(self) -> None:
        self.attempts: list[str] = []

    async def send(self, payload: dict[str, Any], trace_id: str) -> None:
        self.attempts.append(trace_id)
        raise RuntimeError("kafka unavailable")


@pytest.mark.asyncio
async def test_relay_sends_and_marks_published(
    fake_uow: FakeUnitOfWork, fake_broker: FakeMessageBroker
) -> None:
    await fake_uow.outbox.add("ad.created", {"ad_id": 1}, trace_id="trace-1")
    await fake_uow.outbox.add("ad.updated", {"ad_id": 1}, trace_id="trace-2")

    relay = OutboxRelay(uow_factory=lambda: fake_uow, broker=fake_broker)
    processed = await relay._process_batch()

    assert processed == 2
    assert fake_broker.sent == [
        {"event": "ad.created", "payload": {"ad_id": 1}},
        {"event": "ad.updated", "payload": {"ad_id": 1}},
    ]
    assert fake_broker.trace_ids == ["trace-1", "trace-2"]
    assert fake_uow.committed
    assert fake_uow.outbox.messages == []


@pytest.mark.asyncio
async def test_relay_noop_when_outbox_empty(
    fake_uow: FakeUnitOfWork, fake_broker: FakeMessageBroker
) -> None:
    relay = OutboxRelay(uow_factory=lambda: fake_uow, broker=fake_broker)
    processed = await relay._process_batch()

    assert processed == 0
    assert fake_broker.sent == []
    assert not fake_uow.committed


@pytest.mark.asyncio
async def test_relay_rolls_back_and_leaves_messages_on_broker_failure(
    fake_uow: FakeUnitOfWork,
) -> None:
    await fake_uow.outbox.add("ad.created", {"ad_id": 1}, trace_id="trace-1")

    relay = OutboxRelay(uow_factory=lambda: fake_uow, broker=RaisingBroker())

    with pytest.raises(RuntimeError):
        await relay._process_batch()

    assert not fake_uow.committed
    assert fake_uow.rolled_back
    assert len(fake_uow.outbox.messages) == 1
    assert fake_uow.outbox.messages[0].trace_id == "trace-1"
    assert get_trace_id() is None


@pytest.mark.asyncio
async def test_relay_generates_trace_id_for_legacy_message(
    fake_uow: FakeUnitOfWork,
    fake_broker: FakeMessageBroker,
) -> None:
    await fake_uow.outbox.add("ad.created", {"ad_id": 1}, trace_id=None)

    relay = OutboxRelay(uow_factory=lambda: fake_uow, broker=fake_broker)
    processed = await relay._process_batch()

    assert processed == 1
    generated = fake_broker.trace_ids[0]
    assert len(generated) == 32
    int(generated, 16)
    assert fake_uow.outbox.published[0].trace_id == generated
    assert get_trace_id() is None


@pytest.mark.asyncio
async def test_relay_keeps_generated_trace_id_on_failure(
    fake_uow: FakeUnitOfWork,
) -> None:
    await fake_uow.outbox.add("ad.created", {"ad_id": 1}, trace_id=None)
    broker = RaisingBroker()
    relay = OutboxRelay(uow_factory=lambda: fake_uow, broker=broker)

    with pytest.raises(RuntimeError):
        await relay._process_batch()

    assert len(broker.attempts) == 1
    trace_id = broker.attempts[0]
    assert len(trace_id) == 32
    assert fake_uow.outbox.messages[0].trace_id == trace_id
    assert not fake_uow.committed
    assert get_trace_id() is None
