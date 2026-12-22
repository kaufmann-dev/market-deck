"""Watchlist, ticker, and tag CRUD endpoints."""
import re
from itertools import count

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Ticker, Watchlist, WatchlistTag
from ..schemas import CurrentUser, TagUpdate, TickerCreate, TickerUpdate, WatchlistCreate, WatchlistUpdate
from ..security import require_admin
from ..services import yahoo
from ..services.tags import normalize_category, normalize_tag, tag_color_defaults

router = APIRouter(prefix="/api")


def _get_watchlist(session: Session, slug: str) -> Watchlist:
    watchlist = session.scalars(select(Watchlist).where(Watchlist.slug == slug)).first()
    if not watchlist:
        raise HTTPException(404, "List not found")
    return watchlist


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


@router.post("/lists")
def create_list(
    body: WatchlistCreate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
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
    return {"slug": watchlist.slug}


@router.put("/lists/{slug}")
def update_list(
    slug: str,
    body: WatchlistUpdate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    watchlist = _get_watchlist(session, slug)

    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "No fields to update")
    if "category" in updates:
        updates["category"] = normalize_category(updates["category"])

    for key, value in updates.items():
        setattr(watchlist, key, value)
    session.commit()
    return {"ok": True}


@router.delete("/lists/{slug}")
def delete_list(
    slug: str,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    watchlist = _get_watchlist(session, slug)
    session.delete(watchlist)
    session.commit()
    return {"ok": True}


@router.post("/lists/{slug}/tickers")
def add_ticker(
    slug: str,
    body: TickerCreate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Add a symbol. Its name and currency come from Yahoo: a wrong currency would
    silently distort every converted price."""
    watchlist = _get_watchlist(session, slug)
    symbol = "".join(body.symbol.split()).upper()
    exists = select(Ticker.id).where(Ticker.watchlist_id == watchlist.id, Ticker.symbol == symbol)
    if session.scalars(exists).first():
        raise HTTPException(409, f"{symbol} is already in this list")
    try:
        listing = yahoo.lookup_symbol(symbol)
    except yahoo.YahooUnavailable:
        raise HTTPException(502, "Yahoo Finance did not answer. Try again in a moment.") from None
    if not listing:
        raise HTTPException(404, f"Yahoo Finance does not know the symbol {symbol}")

    max_order = session.scalar(
        select(func.coalesce(func.max(Ticker.sort_order), -1)).where(Ticker.watchlist_id == watchlist.id)
    )
    ticker = Ticker(
        watchlist_id=watchlist.id,
        symbol=symbol,
        name=listing["name"],
        tag=_ensure_tag(session, watchlist.id, body.tag),
        currency=listing["currency"],
        sort_order=max_order + 1,
    )
    session.add(ticker)
    session.commit()
    return {"id": ticker.id}


@router.put("/tickers/{ticker_id}")
def update_ticker(
    ticker_id: int,
    body: TickerUpdate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    ticker = session.get(Ticker, ticker_id)
    if not ticker:
        raise HTTPException(404, "Ticker not found")

    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "No fields to update")
    if "tag" in updates:
        updates["tag"] = _ensure_tag(session, ticker.watchlist_id, updates["tag"])

    for key, value in updates.items():
        setattr(ticker, key, value)
    session.commit()
    return {"ok": True}


@router.delete("/tickers/{ticker_id}")
def delete_ticker(
    ticker_id: int,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    ticker = session.get(Ticker, ticker_id)
    if not ticker:
        raise HTTPException(404, "Ticker not found")
    session.delete(ticker)
    session.commit()
    return {"ok": True}


@router.put("/lists/{slug}/tags/{tag}")
def update_list_tag(
    slug: str,
    tag: str,
    body: TagUpdate,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    normalized_tag = normalize_tag(tag)
    watchlist = _get_watchlist(session, slug)
    tag_row = session.scalars(
        select(WatchlistTag).where(
            WatchlistTag.watchlist_id == watchlist.id, WatchlistTag.tag == normalized_tag
        )
    ).first()
    if not tag_row:
        raise HTTPException(404, "Tag not found")
    tag_row.bg = body.bg
    tag_row.text = body.text
    tag_row.border = body.border
    session.commit()
    return {"ok": True}


@router.delete("/lists/{slug}/tags/{tag}")
def delete_list_tag(
    slug: str,
    tag: str,
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Delete a tag and leave the tickers that used it untagged."""
    name = normalize_tag(tag)
    watchlist = _get_watchlist(session, slug)
    result = session.execute(
        delete(WatchlistTag).where(WatchlistTag.watchlist_id == watchlist.id, WatchlistTag.tag == name)
    )
    if result.rowcount == 0:
        raise HTTPException(404, "Tag not found")
    session.execute(
        update(Ticker).where(Ticker.watchlist_id == watchlist.id, Ticker.tag == name).values(tag="")
    )
    session.commit()
    return {"ok": True}
