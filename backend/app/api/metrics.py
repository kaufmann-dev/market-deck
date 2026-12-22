"""Metrics of a list, and the price cache behind them."""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from ..db import get_session
from ..ratelimit import limiter
from ..schemas import CurrentUser
from ..security import get_current_user, require_admin
from ..services import price_cache
from ..services.list_metrics import list_metrics

router = APIRouter(prefix="/api")


@router.get("/lists/{slug}/metrics")
@limiter.limit("120/minute")
def get_list_metrics(
    request: Request,
    slug: str,
    base: str | None = Query(default=None, max_length=8),
    current_user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    return list_metrics(session, price_cache.account_cache_key(current_user), slug, base)


@router.delete("/prices/cache")
def clear_price_cache(
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    deleted = price_cache.clear_cache(session)
    return {"ok": True, "deleted": deleted}
