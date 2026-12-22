"""Server-computed list metrics: returns, monthly returns, and trends in one base currency."""
import logging
import time
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_session
from ..models import Setting, Watchlist
from ..ratelimit import limiter
from ..schemas import CurrentUser
from ..security import get_current_user, require_admin
from ..services import price_cache, yahoo
from ..services.metrics import compute_ticker_metrics, parse_points, required_fx_symbols, trend_axis

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

DEFAULT_BASE_CURRENCY = "EUR"


def _load_series(
    session: Session, account_key: str, symbols: list[str]
) -> tuple[dict[str, yahoo.Series], datetime]:
    """Load price series, fetching what is missing or expired from Yahoo in parallel.

    Returns the series and the time of the oldest one, which is in the past while
    cached prices are in use.
    """
    cached = price_cache.get_cached_prices(session, account_key, symbols)
    wanted = [symbol for symbol in symbols if symbol not in cached or not cached[symbol].fresh]
    recent_failures = set(price_cache.recent_failed_tickers(wanted))
    need_fetch = [symbol for symbol in wanted if symbol not in recent_failures]

    fetched = yahoo.download_prices(need_fetch)
    price_cache.record_fetch_results(fetched)
    price_cache.set_cached_prices(session, account_key, fetched)

    result = {symbol: series for symbol, series in fetched.items() if series}
    prices_at = datetime.now(UTC)
    for symbol, entry in cached.items():
        if symbol not in result:
            result[symbol] = entry.series
            prices_at = min(prices_at, entry.cached_at)

    logger.info(
        "price load requested=%d cached=%d recent_failures=%d yahoo_chart_fetch=%d",
        len(symbols), len(symbols) - len(wanted), len(recent_failures), len(need_fetch),
    )
    return result, prices_at


@router.get("/lists/{slug}/metrics")
@limiter.limit("120/minute")
def list_metrics(
    request: Request,
    slug: str,
    base: str | None = Query(default=None, max_length=8),
    current_user: CurrentUser = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    started_at = time.monotonic()
    watchlist = session.scalars(
        select(Watchlist).options(selectinload(Watchlist.tickers)).where(Watchlist.slug == slug)
    ).first()
    if not watchlist:
        raise HTTPException(404, "List not found")

    if base:
        base_currency = base.strip()
    else:
        setting = session.get(Setting, "GLOBAL_BASE_CURRENCY")
        base_currency = setting.value if setting else DEFAULT_BASE_CURRENCY

    stock_symbols = price_cache.unique_symbols([t.symbol for t in watchlist.tickers])
    fx_symbols = required_fx_symbols([t.currency for t in watchlist.tickers], base_currency)

    account_key = price_cache.account_cache_key(current_user)
    series, prices_at = _load_series(session, account_key, stock_symbols + fx_symbols)

    today = datetime.now(UTC).date()
    axis = trend_axis(today)
    usd_rates = {symbol.removesuffix("USD=X"): parse_points(series.get(symbol)) for symbol in fx_symbols}
    tickers = [
        {
            "id": ticker.id,
            "symbol": ticker.symbol,
            "name": ticker.name,
            "tag": ticker.tag,
            "currency": ticker.currency,
            **compute_ticker_metrics(
                series.get(ticker.symbol),
                ticker.currency,
                base_currency,
                usd_rates,
                today,
                axis,
            ),
        }
        for ticker in watchlist.tickers
    ]

    logger.info(
        "metrics list=%s base=%s tickers=%d failed=%d elapsed=%.2fs",
        slug, base_currency, len(tickers), sum(t["problem"] is not None for t in tickers),
        time.monotonic() - started_at,
    )
    return {
        "baseCurrency": base_currency,
        "pricesAt": prices_at.isoformat(),
        "axis": [day.isoformat() for day in axis],
        "tickers": tickers,
    }


@router.delete("/prices/cache")
def clear_price_cache(
    current_user: CurrentUser = Depends(require_admin),
    session: Session = Depends(get_session),
):
    deleted = price_cache.clear_cache(session)
    return {"ok": True, "deleted": deleted}
