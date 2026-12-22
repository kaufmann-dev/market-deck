"""Initial dashboard data seeding for an empty watchlist database."""
import logging

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from .models import Setting, Ticker, Watchlist, WatchlistTag
from .seed_data import SEED_SETTINGS, SEED_TICKERS, SEED_WATCHLISTS
from .services.tags import normalize_category, normalize_tag, tag_color_defaults

logger = logging.getLogger(__name__)


def seed_initial_data(session: Session) -> None:
    if session.scalar(select(func.count()).select_from(Watchlist)) > 0:
        return

    for key, value in SEED_SETTINGS.items():
        session.execute(
            pg_insert(Setting).values(key=key, value=value).on_conflict_do_nothing(index_elements=["key"])
        )

    for seed in SEED_WATCHLISTS:
        session.add(
            Watchlist(
                **{**seed, "category": normalize_category(seed["category"])},
                tickers=[
                    Ticker(
                        symbol=symbol,
                        name=name,
                        tag=normalize_tag(tag),
                        currency=currency,
                        sort_order=sort_order,
                    )
                    for sort_order, (symbol, name, tag, currency) in enumerate(SEED_TICKERS[seed["slug"]])
                ],
            )
        )
    session.commit()
    logger.info("seed complete: initial Market Deck data inserted")


def sync_watchlist_tags(session: Session) -> None:
    """Ensure every tag used by a ticker has a watchlist_tags row (with default colors)."""
    session.execute(
        text(r"UPDATE tickers SET tag = UPPER(REGEXP_REPLACE(BTRIM(tag), '\s+', ' ', 'g'))")
    )
    for watchlist_id in session.scalars(select(Watchlist.id).order_by(Watchlist.id)):
        rows = session.execute(
            select(
                Ticker.tag,
                func.min(Ticker.sort_order).label("first_sort"),
                func.min(Ticker.id).label("first_id"),
            )
            .where(Ticker.watchlist_id == watchlist_id, func.btrim(Ticker.tag) != "")
            .group_by(Ticker.tag)
            .order_by("first_sort", "first_id")
        ).all()
        for sort_order, row in enumerate(rows):
            tag = normalize_tag(row.tag)
            colors = tag_color_defaults(tag)
            session.execute(
                pg_insert(WatchlistTag)
                .values(
                    watchlist_id=watchlist_id,
                    tag=tag,
                    bg=colors["bg"],
                    text=colors["text"],
                    border=colors["border"],
                    sort_order=sort_order,
                )
                .on_conflict_do_nothing(index_elements=["watchlist_id", "tag"])
            )
    session.commit()


def run_seed(session: Session) -> None:
    seed_initial_data(session)
    sync_watchlist_tags(session)
