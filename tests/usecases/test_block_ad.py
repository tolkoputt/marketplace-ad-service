import pytest

from src.application.exceptions import AdNotBlockableError, AdNotFoundError
from src.application.usecases.block_ad import BlockAd
from src.application.usecases.create_ad import CreateAd
from src.application.usecases.delete_ad import DeleteAd
from src.domain.entities import AdStatus
from tests.conftest import FakeUnitOfWork


@pytest.mark.asyncio
async def test_block_ad_sets_reason_and_writes_outbox(fake_uow: FakeUnitOfWork) -> None:
    created = await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
    )

    blocked = await BlockAd(fake_uow).execute(
        ad_id=created.id,
        reason="Объявление заблокировано: обнаружены признаки мошенничества.",
    )

    assert blocked.status == AdStatus.BLOCKED
    assert (
        blocked.reason == "Объявление заблокировано: обнаружены признаки мошенничества."
    )
    events = [m for m in fake_uow.outbox.messages if m.event_type == "ad.blocked"]
    assert len(events) == 1
    assert events[0].payload == {"ad_id": created.id}


@pytest.mark.asyncio
async def test_block_ad_is_idempotent_without_extra_event(
    fake_uow: FakeUnitOfWork,
) -> None:
    created = await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
    )
    block = BlockAd(fake_uow)
    await block.execute(ad_id=created.id, reason="reason-1")
    await block.execute(ad_id=created.id, reason="reason-2")

    ad = await fake_uow.ads.get_by_id(created.id)
    assert ad is not None
    assert ad.reason == "reason-1"
    assert (
        len([m for m in fake_uow.outbox.messages if m.event_type == "ad.blocked"]) == 1
    )


@pytest.mark.asyncio
async def test_block_ad_not_found(fake_uow: FakeUnitOfWork) -> None:
    with pytest.raises(AdNotFoundError):
        await BlockAd(fake_uow).execute(ad_id=999, reason="reason")


@pytest.mark.asyncio
async def test_block_ad_archived_rejected(fake_uow: FakeUnitOfWork) -> None:
    created = await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
    )
    await DeleteAd(fake_uow).execute(ad_id=created.id, user_id=1)

    with pytest.raises(AdNotBlockableError):
        await BlockAd(fake_uow).execute(ad_id=created.id, reason="reason")
