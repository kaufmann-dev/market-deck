"""Watchlists, their tickers, and their tags."""
import re
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from itertools import count

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, selectinload

from ..models import Ticker, Watchlist, WatchlistTag
from ..schemas import TickerCreate, TickerUpdate, WatchlistCreate, WatchlistUpdate
from . import yahoo
from .errors import ServiceError
from .tags import normalize_category, normalize_tag, tag_color_defaults, tag_colors

LOOKUP_WORKERS = 8


def all_watchlists(session: Session) -> list[Watchlist]:
    query = (
        select(Watchlist)
        .options(selectinload(Watchlist.tags), selectinload(Watchlist.tickers))
        .order_by(Watchlist.id)
    )
    return list(session.scalars(query))


def get_watchlist(session: Session, slug: str) -> Watchlist:
    watchlist = session.scalars(select(Watchlist).where(Watchlist.slug == slug)).first()
    if not watchlist:
        raise ServiceError(404, "List not found")
    return watchlist


def normalize_symbol(symbol: str) -> str:
    return "".join(symbol.split()).upper()


def _ensure_tag(session: Session, watchlist_id: int, tag: str) -> str:
    """Normalize a tag and create it for the list on first use. Empty means untagged."""
    name = normalize_tag(tag)
    if name:
        next_order = select(func.coalesce(func.max(WatchlistTag.sort_order), -1) + 1).where(
            WatchlistTag.watchlist_id == watchlist_id
        )
        session.execute(
            pg_insert(WatchlistTag)
            .values(
                watchlist_id=watchlist_id,
                tag=name,
                sort_order=next_order.scalar_subquery(),
                **tag_color_defaults(name),
            )
            .on_conflict_do_nothing(index_elements=["watchlist_id", "tag"])
        )
    return name


def _free_slug(session: Session, short_name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", short_name.lower()).strip("-") or "list"
    taken = set(session.scalars(select(Watchlist.slug).where(Watchlist.slug.startswith(base))))
    if base not in taken:
        return base
    return next(slug for n in count(2) if (slug := f"{base}-{n}") not in taken)


def create_list(session: Session, body: WatchlistCreate) -> Watchlist:
    watchlist = Watchlist(
        slug=_free_slug(session, body.short_name),
        name=body.name,
        short_name=body.short_name,
        category=normalize_category(body.category),
        description=body.description,
        show_tag=body.show_tag,
    )
    session.add(watchlist)
    session.commit()
    return watchlist


def update_list(session: Session, slug: str, body: WatchlistUpdate) -> Watchlist:
    watchlist = get_watchlist(session, slug)
    updates = body.model_dump(exclude_none=True)
    if not updates:
        raise ServiceError(400, "No fields to update")
    if "category" in updates:
        updates["category"] = normalize_category(updates["category"])
    for key, value in updates.items():
        setattr(watchlist, key, value)
    session.commit()
    return watchlist


def delete_list(session: Session, slug: str) -> Watchlist:
    watchlist = get_watchlist(session, slug)
    session.delete(watchlist)
    session.commit()
    return watchlist


def _look_up(symbol: str) -> dict | ServiceError:
    try:
        listing = yahoo.lookup_symbol(symbol)
    except yahoo.YahooUnavailable:
        return ServiceError(502, "Yahoo Finance did not answer. Try again in a moment.")
    return listing or ServiceError(404, f"Yahoo Finance does not know the symbol {symbol}")


def add_tickers(
    session: Session, slug: str, bodies: Iterable[TickerCreate]
) -> tuple[list[Ticker], dict[str, ServiceError]]:
    """Add symbols, and return the new tickers and why each other symbol was not added.

    Names and currencies come from Yahoo: a wrong currency would silently distort every
    converted price.
    """
    watchlist = get_watchlist(session, slug)
    present = set(session.scalars(select(Ticker.symbol).where(Ticker.watchlist_id == watchlist.id)))
    failed: dict[str, ServiceError] = {}
    tags: dict[str, str] = {}
    for body in bodies:
        symbol = normalize_symbol(body.symbol)
        if symbol in present:
            failed[symbol] = ServiceError(409, f"{symbol} is already in this list")
        else:
            tags.setdefault(symbol, body.tag)

    with ThreadPoolExecutor(LOOKUP_WORKERS) as pool:
        listings = dict(zip(tags, pool.map(_look_up, tags), strict=True))

    next_order = session.scalar(
        select(func.coalesce(func.max(Ticker.sort_order), -1) + 1).where(
            Ticker.watchlist_id == watchlist.id
        )
    )
    added = []
    for symbol, listing in listings.items():
        if isinstance(listing, ServiceError):
            failed[symbol] = listing
            continue
        added.append(
            Ticker(
                watchlist_id=watchlist.id,
                symbol=symbol,
                name=listing["name"],
                tag=_ensure_tag(session, watchlist.id, tags[symbol]),
                currency=listing["currency"],
                sort_order=next_order + len(added),
            )
        )
    session.add_all(added)
    session.commit()
    return added, failed


def get_ticker(session: Session, ticker_id: int) -> Ticker:
    ticker = session.get(Ticker, ticker_id)
    if not ticker:
        raise ServiceError(404, "Ticker not found")
    return ticker


def find_tickers(session: Session, slug: str, symbols: Iterable[str]) -> dict[str, Ticker]:
    """The named tickers of a list by symbol. Fails if any is missing, so that a change to
    several tickers happens completely or not at all."""
    watchlist = get_watchlist(session, slug)
    wanted = list(dict.fromkeys(normalize_symbol(symbol) for symbol in symbols))
    query = select(Ticker).where(Ticker.watchlist_id == watchlist.id, Ticker.symbol.in_(wanted))
    found = {ticker.symbol: ticker for ticker in session.scalars(query)}
    if missing := [symbol for symbol in wanted if symbol not in found]:
        raise ServiceError(404, f"Not in this list: {', '.join(missing)}. Nothing was changed.")
    return found


def update_tickers(session: Session, changes: Iterable[tuple[Ticker, TickerUpdate]]) -> None:
    for ticker, body in changes:
        updates = body.model_dump(include={"name", "tag"}, exclude_none=True)
        if not updates:
            raise ServiceError(400, "No fields to update")
        if "tag" in updates:
            updates["tag"] = _ensure_tag(session, ticker.watchlist_id, updates["tag"])
        for key, value in updates.items():
            setattr(ticker, key, value)
    session.commit()


def delete_tickers(session: Session, tickers: Iterable[Ticker]) -> None:
    for ticker in tickers:
        session.delete(ticker)
    session.commit()


def set_tag_color(session: Session, slug: str, tag: str, color: str) -> None:
    watchlist = get_watchlist(session, slug)
    result = session.execute(
        update(WatchlistTag)
        .where(WatchlistTag.watchlist_id == watchlist.id, WatchlistTag.tag == normalize_tag(tag))
        .values(**tag_colors(color))
    )
    if result.rowcount == 0:
        raise ServiceError(404, "Tag not found")
    session.commit()


def delete_tag(session: Session, slug: str, tag: str) -> int:
    """Delete a tag, leave the tickers that used it untagged, and return how many did."""
    name = normalize_tag(tag)
    watchlist = get_watchlist(session, slug)
    result = session.execute(
        delete(WatchlistTag).where(WatchlistTag.watchlist_id == watchlist.id, WatchlistTag.tag == name)
    )
    if result.rowcount == 0:
        raise ServiceError(404, "Tag not found")
    untagged = session.execute(
        update(Ticker).where(Ticker.watchlist_id == watchlist.id, Ticker.tag == name).values(tag="")
    )
    session.commit()
    return untagged.rowcount
