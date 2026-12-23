from fastapi import APIRouter, HTTPException, status

from src.application.exceptions import (
    AdNotBlockableError,
    AdNotFoundError,
)
from src.presentation.api.dependencies import (
    BlockAdDep,
    GetAdInternalDep,
    TraceIdDep,
)
from src.presentation.api.schemas import AdResponse, BlockAdRequest

router = APIRouter(prefix="/internal", tags=["internal"])


@router.get("/ads/{ad_id}")
async def get_ad_internal(
    ad_id: int,
    usecase: GetAdInternalDep,
) -> AdResponse:
    try:
        ad = await usecase.execute(ad_id)
    except AdNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ad not found",
        )
    return AdResponse.from_entity(ad)


@router.post("/ads/{ad_id}/block")
async def block_ad(
    ad_id: int,
    body: BlockAdRequest,
    trace_id: TraceIdDep,
    usecase: BlockAdDep,
) -> AdResponse:
    try:
        ad = await usecase.execute(
            ad_id=ad_id,
            reason=body.reason,
            trace_id=trace_id,
        )
    except AdNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ad not found",
        )
    except AdNotBlockableError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ad cannot be blocked in its current state",
        )
    return AdResponse.from_entity(ad)
