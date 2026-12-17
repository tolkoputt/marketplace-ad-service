import pytest

from src.application.usecases.create_ad import CreateAd
from src.application.usecases.delete_ad import DeleteAd
from src.application.usecases.get_ad import GetAd
from src.application.usecases.list_ads import ListAds
from src.application.usecases.update_ad import UpdateAd
from tests.conftest import FakeUnitOfWork, FakeUserProfileService


@pytest.mark.asyncio
async def test_create_ad_stores_trace_id_in_outbox(fake_uow: FakeUnitOfWork) -> None:
    await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
        trace_id="req-create",
    )

    assert fake_uow.outbox.messages[0].trace_id == "req-create"


@pytest.mark.asyncio
async def test_create_ad_generates_trace_id_without_request(
    fake_uow: FakeUnitOfWork,
) -> None:
    await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
    )

    trace_id = fake_uow.outbox.messages[0].trace_id
    assert trace_id is not None
    assert len(trace_id) == 32
    int(trace_id, 16)


@pytest.mark.asyncio
async def test_update_and_delete_keep_trace_id(fake_uow: FakeUnitOfWork) -> None:
    created = await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
        trace_id="req-create",
    )
    await UpdateAd(fake_uow).execute(
        ad_id=created.id,
        user_id=1,
        title="New",
        description=None,
        price=None,
        category=None,
        city=None,
        trace_id="req-update",
    )
    await DeleteAd(fake_uow).execute(
        ad_id=created.id,
        user_id=1,
        trace_id="req-delete",
    )

    by_event = {
        message.event_type: message.trace_id for message in fake_uow.outbox.messages
    }
    assert by_event == {
        "ad.created": "req-create",
        "ad.updated": "req-update",
        "ad.deleted": "req-delete",
    }


@pytest.mark.asyncio
async def test_get_ad_forwards_trace_id_to_auth(
    fake_uow: FakeUnitOfWork,
    fake_user_profile: FakeUserProfileService,
) -> None:
    created = await CreateAd(fake_uow).execute(
        user_id=1,
        title="T",
        description="d",
        price=100,
        category="c",
        city="x",
    )

    await GetAd(fake_uow, fake_user_profile).execute(
        created.id,
        trace_id="req-get",
    )

    assert fake_user_profile.trace_ids == ["req-get"]


@pytest.mark.asyncio
async def test_list_ads_forwards_same_trace_id_to_all_profiles(
    fake_uow: FakeUnitOfWork,
    fake_user_profile: FakeUserProfileService,
) -> None:
    create = CreateAd(fake_uow)
    for user_id in (1, 2):
        await create.execute(
            user_id=user_id,
            title="T",
            description="d",
            price=100,
            category="c",
            city="x",
        )

    await ListAds(fake_uow, fake_user_profile).execute(
        user_id=None,
        limit=20,
        offset=0,
        trace_id="req-list",
    )

    assert fake_user_profile.trace_ids == ["req-list", "req-list"]
