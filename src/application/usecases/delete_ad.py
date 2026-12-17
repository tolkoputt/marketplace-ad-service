from src.application.exceptions import AdNotFoundError, ForbiddenError
from src.application.ports.uow import UnitOfWork
from src.application.ports.usecases import DeleteAdPort
from src.domain.entities import AdStatus
from src.tracing import new_trace_id


class DeleteAd(DeleteAdPort):
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        ad_id: int,
        user_id: int,
        trace_id: str | None = None,
    ) -> None:
        resolved_trace_id = trace_id or new_trace_id()
        async with self._uow as uow:
            ad = await uow.ads.get_by_id(ad_id=ad_id)
            if not ad or ad.status == AdStatus.ARCHIVED:
                raise AdNotFoundError
            if ad.user_id != user_id:
                raise ForbiddenError
            ad.archive()
            await uow.ads.save(ad=ad)
            await uow.outbox.add(
                event_type="ad.deleted",
                payload={"ad_id": ad.id},
                trace_id=resolved_trace_id,
            )
            await uow.commit()
