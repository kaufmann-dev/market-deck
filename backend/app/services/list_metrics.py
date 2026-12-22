"""Returns, monthly returns, and trends of a whole list in one base currency."""
import logging
import time
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Watchlist
from . import price_cache, yahoo
from .errors import ServiceError
from .metrics import compute_ticker_metrics, parse_points, required_fx_symbols, trend_axis
from .settings import get_base_currency

logger = logging.getLogger(__name__)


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


def list_metrics(session: Session, account_key: str, slug: str, base: str | None = None) -> dict:
    """Metrics of every ticker in a list, in the shared base currency unless another is given."""
    started_at = time.monotonic()
    watchlist = session.scalars(
        select(Watchlist).options(selectinload(Watchlist.tickers)).where(Watchlist.slug == slug)
    ).first()
    if not watchlist:
        raise ServiceError(404, "List not found")

    base_currency = base.strip() if base else get_base_currency(session)
    stock_symbols = price_cache.unique_symbols([t.symbol for t in watchlist.tickers])
    fx_symbols = required_fx_symbols([t.currency for t in watchlist.tickers], base_currency)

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
