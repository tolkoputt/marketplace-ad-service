from src.application.exceptions import AdNotBlockableError, AdNotFoundError
from src.application.ports.uow import UnitOfWork
from src.application.ports.usecases import BlockAdPort
from src.domain.entities import Ad, AdStatus
from src.domain.exceptions import AdNotBlockableError as DomainAdNotBlockableError
from src.tracing import new_trace_id


class BlockAd(BlockAdPort):
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        ad_id: int,
        reason: str,
        trace_id: str | None = None,
    ) -> Ad:
        resolved_trace_id = trace_id or new_trace_id()
        async with self._uow as uow:
            ad = await uow.ads.get_by_id(ad_id=ad_id)
            if not ad:
                raise AdNotFoundError
            if ad.status == AdStatus.BLOCKED:
                return ad
            if ad.status == AdStatus.ARCHIVED:
                raise AdNotBlockableError
            try:
                ad.block(reason)
            except DomainAdNotBlockableError as exc:
                raise AdNotBlockableError from exc
            await uow.ads.save(ad=ad)
            await uow.outbox.add(
                event_type="ad.blocked",
                payload={"ad_id": ad.id},
                trace_id=resolved_trace_id,
            )
            await uow.commit()
        return ad
