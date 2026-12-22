"""Single-stock search, overview, chart, news, and fundamentals endpoints."""
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from ..db import get_session
from ..ratelimit import limiter
from ..security import get_current_user
from ..services import stocks

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])


@router.get("/search")
@limiter.limit("120/minute")
def search(
    request: Request,
    q: str = Query(min_length=1, max_length=80),
    session: Session = Depends(get_session),
):
    return stocks.search(session, q)


@router.get("/stocks/{symbol}")
@limiter.limit("120/minute")
def stock_overview(request: Request, symbol: str, session: Session = Depends(get_session)):
    return stocks.overview(session, symbol)


@router.get("/stocks/{symbol}/chart")
@limiter.limit("120/minute")
def stock_chart(
    request: Request,
    symbol: str,
    range_: stocks.ChartRange = Query(default="2y", alias="range"),
    session: Session = Depends(get_session),
):
    return stocks.chart(session, symbol, range_)


@router.get("/stocks/{symbol}/news")
@limiter.limit("120/minute")
def stock_news(request: Request, symbol: str, session: Session = Depends(get_session)):
    return stocks.news(session, symbol)


@router.get("/stocks/{symbol}/financials")
@limiter.limit("120/minute")
def stock_financials(request: Request, symbol: str, session: Session = Depends(get_session)):
    return stocks.financials(session, symbol)
