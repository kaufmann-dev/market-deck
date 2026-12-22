"""Global JSON cache for Yahoo-backed stock endpoints."""
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from ..config import STALE_CACHE_SECONDS
from ..models import YahooCache


def cached_or_fetch(
    session: Session, key: str, ttl: int, fetch: Callable[[], dict | None]
) -> dict | None:
    """Return the cached payload while it is fresh, otherwise fetch and store it.

    `fetch` returns None when Yahoo fails or has nothing. That is never cached; an
    expired payload is served instead if there is one.
    """
    now = datetime.now(UTC)
    session.execute(
        delete(YahooCache).where(YahooCache.cached_at < now - timedelta(seconds=STALE_CACHE_SECONDS))
    )
    row = session.execute(
        select(YahooCache.data, YahooCache.cached_at).where(YahooCache.cache_key == key)
    ).first()
    session.commit()
    if row and row.cached_at >= now - timedelta(seconds=ttl):
        return row.data

    data = fetch()
    if data is None:
        return row.data if row else None

    stmt = pg_insert(YahooCache).values(cache_key=key, data=data, cached_at=now)
    session.execute(
        stmt.on_conflict_do_update(
            index_elements=["cache_key"],
            set_={"data": stmt.excluded.data, "cached_at": stmt.excluded.cached_at},
        )
    )
    session.commit()
    return data
