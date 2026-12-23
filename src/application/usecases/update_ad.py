from src.application.exceptions import AdBlockedError, AdNotFoundError, ForbiddenError
from src.application.ports.uow import UnitOfWork
from src.application.ports.usecases import UpdateAdPort
from src.domain.entities import Ad, AdStatus
from src.domain.exceptions import AdBlockedError as DomainAdBlockedError
from src.tracing import new_trace_id


class UpdateAd(UpdateAdPort):
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        ad_id: int,
        user_id: int,
        title: str | None,
        description: str | None,
        price: int | None,
        category: str | None,
        city: str | None,
        trace_id: str | None = None,
    ) -> Ad:
        resolved_trace_id = trace_id or new_trace_id()
        async with self._uow as uow:
            ad = await uow.ads.get_by_id(ad_id=ad_id)
            if not ad or ad.status == AdStatus.ARCHIVED:
                raise AdNotFoundError
            if ad.user_id != user_id:
                raise ForbiddenError
            if ad.status == AdStatus.BLOCKED:
                raise AdBlockedError
            try:
                ad.edit(
                    title=title or ad.title,
                    description=description or ad.description,
                    price=price or ad.price,
                    category=category or ad.category,
                    city=city or ad.city,
                )
            except DomainAdBlockedError as exc:
                raise AdBlockedError from exc
            await uow.ads.save(ad=ad)
            await uow.outbox.add(
                event_type="ad.updated",
                payload={"ad_id": ad.id},
                trace_id=resolved_trace_id,
            )
            await uow.commit()
        return ad
