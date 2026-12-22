"""Watchlist, ticker, and tag endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_session
from ..schemas import TagUpdate, TickerCreate, TickerUpdate, WatchlistCreate, WatchlistUpdate
from ..security import require_admin
from ..services import lists

router = APIRouter(prefix="/api", dependencies=[Depends(require_admin)])


@router.post("/lists")
def create_list(body: WatchlistCreate, session: Session = Depends(get_session)):
    return {"slug": lists.create_list(session, body).slug}


@router.put("/lists/{slug}")
def update_list(slug: str, body: WatchlistUpdate, session: Session = Depends(get_session)):
    lists.update_list(session, slug, body)
    return {"ok": True}


@router.delete("/lists/{slug}")
def delete_list(slug: str, session: Session = Depends(get_session)):
    lists.delete_list(session, slug)
    return {"ok": True}


@router.post("/lists/{slug}/tickers")
def add_ticker(slug: str, body: TickerCreate, session: Session = Depends(get_session)):
    added, failed = lists.add_tickers(session, slug, [body])
    for error in failed.values():
        raise error
    return {"id": added[0].id}


@router.put("/tickers/{ticker_id}")
def update_ticker(ticker_id: int, body: TickerUpdate, session: Session = Depends(get_session)):
    lists.update_tickers(session, [(lists.get_ticker(session, ticker_id), body)])
    return {"ok": True}


@router.delete("/tickers/{ticker_id}")
def delete_ticker(ticker_id: int, session: Session = Depends(get_session)):
    lists.delete_tickers(session, [lists.get_ticker(session, ticker_id)])
    return {"ok": True}


@router.put("/lists/{slug}/tags/{tag}")
def update_list_tag(slug: str, tag: str, body: TagUpdate, session: Session = Depends(get_session)):
    lists.set_tag_color(session, slug, tag, body.color)
    return {"ok": True}


@router.delete("/lists/{slug}/tags/{tag}")
def delete_list_tag(slug: str, tag: str, session: Session = Depends(get_session)):
    lists.delete_tag(session, slug, tag)
    return {"ok": True}
