"""Yahoo Finance chart/search/summary fetching.

Fetches daily adjusted closes directly from the chart endpoint in parallel;
docs/bugs/slow-global-ticker-loading.md explains why not through yfinance.
"""
import logging
import math
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx

from ..config import (
    PRICE_FETCH_MAX_WORKERS,
    PRICE_FETCH_TIMEOUT_SECONDS,
    PRICE_FETCH_TOTAL_TIMEOUT_SECONDS,
    YAHOO_CHART_BASE_URL,
    YAHOO_FUNDAMENTALS_TIMESERIES_URL,
    YAHOO_QUOTE_SUMMARY_URL,
    YAHOO_SEARCH_URL,
)
from . import yahoo_auth

logger = logging.getLogger(__name__)

# Keep this minimal: Yahoo rate-limits requests that carry full browser headers.
_HEADERS = {"User-Agent": "Mozilla/5.0"}

Series = list[dict]  # [{"date": "YYYY-MM-DD", "close": float}, ...]


class PriceDownloadResult(dict):
    def __init__(self, *args, permanent_failures: set[str] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.permanent_failures = permanent_failures or set()


def is_valid_series(data) -> bool:
    return isinstance(data, list) and len(data) >= 2


def _chart_timezone(meta):
    timezone_name = (meta or {}).get("exchangeTimezoneName") or (meta or {}).get("timezone")
    if not timezone_name:
        return UTC
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        return UTC


def _chart_closes(indicators):
    if not isinstance(indicators, dict):
        return []

    adjclose = indicators.get("adjclose") or []
    if adjclose:
        closes = adjclose[0].get("adjclose") if isinstance(adjclose[0], dict) else None
        if closes and any(close is not None for close in closes):
            return closes

    quote_data = indicators.get("quote") or []
    if quote_data:
        closes = quote_data[0].get("close") if isinstance(quote_data[0], dict) else None
        if closes and any(close is not None for close in closes):
            return closes
    return []


def parse_chart_payload(payload) -> Series | None:
    chart = payload.get("chart") if isinstance(payload, dict) else None
    if not isinstance(chart, dict) or chart.get("error"):
        return None

    results = chart.get("result") or []
    if not results or not isinstance(results[0], dict):
        return None

    result = results[0]
    timestamps = result.get("timestamp") or []
    closes = _chart_closes(result.get("indicators"))
    if not timestamps or not closes:
        return None

    tz = _chart_timezone(result.get("meta"))
    points = []
    for timestamp, close in zip(timestamps, closes, strict=False):
        if close is None:
            continue
        try:
            close_value = float(close)
            timestamp_value = int(timestamp)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(close_value):
            continue
        date = datetime.fromtimestamp(timestamp_value, tz).date().isoformat()
        # Significant digits, not decimals: a won is worth about 0.0007 dollars.
        points.append({"date": date, "close": float(f"{close_value:.8g}")})
    return points if len(points) >= 2 else None


def chart_url(ticker: str) -> str:
    encoded_ticker = quote(ticker, safe="")
    return (
        f"{YAHOO_CHART_BASE_URL}/{encoded_ticker}"
        "?range=2y"
        "&interval=1d&events=history&includeAdjustedClose=true"
    )


def _chart_endpoint(symbol: str) -> str:
    return f"{YAHOO_CHART_BASE_URL}/{quote(symbol, safe='')}"


def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _int_value(value) -> int | None:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number


def normalize_chart_meta(meta) -> dict:
    meta = meta or {}
    return {
        "name": meta.get("longName") or meta.get("shortName") or meta.get("symbol"),
        "currency": meta.get("currency"),
        "exchange": meta.get("fullExchangeName") or meta.get("exchangeName"),
        "instrumentType": meta.get("instrumentType"),
        "timezone": meta.get("exchangeTimezoneName"),
        "price": _number(meta.get("regularMarketPrice")),
        "time": _int_value(meta.get("regularMarketTime")),
        "dayHigh": _number(meta.get("regularMarketDayHigh")),
        "dayLow": _number(meta.get("regularMarketDayLow")),
        "fiftyTwoWeekHigh": _number(meta.get("fiftyTwoWeekHigh")),
        "fiftyTwoWeekLow": _number(meta.get("fiftyTwoWeekLow")),
        "volume": _int_value(meta.get("regularMarketVolume")),
    }


def parse_chart_ohlc_payload(payload, *, intraday: bool = False) -> dict | None:
    """OHLCV points with `time` as an exchange-local ISO date, or as a Unix
    timestamp for intraday charts, where a date would not tell the points apart."""
    chart = payload.get("chart") if isinstance(payload, dict) else None
    if not isinstance(chart, dict) or chart.get("error"):
        return None

    results = chart.get("result") or []
    if not results or not isinstance(results[0], dict):
        return None

    result = results[0]
    quote_data = ((result.get("indicators") or {}).get("quote") or [{}])[0]
    fields = {
        name: quote_data.get(name) or [] for name in ("open", "high", "low", "close", "volume")
    }
    tz = _chart_timezone(result.get("meta"))

    points: dict[str | int, dict] = {}
    for i, timestamp in enumerate(result.get("timestamp") or []):
        values = {
            name: _number(column[i] if i < len(column) else None)
            for name, column in fields.items()
        }
        close = values["close"]
        if close is None:
            continue
        time = timestamp if intraday else datetime.fromtimestamp(timestamp, tz).date().isoformat()
        # Yahoo may append the live quote to a period that already has a point; the last one wins.
        points[time] = {
            "time": time,
            "open": values["open"] if values["open"] is not None else close,
            "high": values["high"] if values["high"] is not None else close,
            "low": values["low"] if values["low"] is not None else close,
            "close": close,
            "volume": values["volume"] or 0,
        }

    if len(points) < 2:
        return None
    return {"points": list(points.values()), "meta": normalize_chart_meta(result.get("meta"))}


def _simplify_yahoo_value(value):
    if isinstance(value, dict):
        if "raw" in value:
            return value["raw"]
        if "fmt" in value and len(value) <= 2:
            return value["fmt"]
        return {key: _simplify_yahoo_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_simplify_yahoo_value(item) for item in value]
    return value


def _normalize_quote(item: dict) -> dict:
    symbol = str(item.get("symbol") or "").strip().upper()
    return {
        "symbol": symbol,
        "name": item.get("longname") or item.get("shortname") or symbol,
        "exchange": item.get("exchDisp") or item.get("exchange"),
        "type": item.get("typeDisp") or item.get("quoteType"),
    }


def _normalize_news(item: dict) -> dict:
    resolutions = (item.get("thumbnail") or {}).get("resolutions") or []
    # The first one is the original photo, which can be over ten megabytes.
    smallest = min(resolutions, key=lambda size: size.get("width") or 0, default={})
    return {
        "title": item.get("title") or "",
        "publisher": item.get("publisher") or "",
        "link": item.get("link") or "",
        "publishedAt": _int_value(item.get("providerPublishTime")),
        "thumbnail": smallest.get("url"),
    }


def _fetch_one(client: httpx.Client, ticker: str) -> Series | None:
    response = client.get(chart_url(ticker))
    response.raise_for_status()
    return parse_chart_payload(response.json())


def _permanent_chart_failure(exc: Exception) -> bool:
    return isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 404


def download_ohlc(symbol: str, range_: str, interval: str) -> dict | None:
    params = {"range": range_, "interval": interval, "events": "history"}
    try:
        with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
            response = client.get(_chart_endpoint(symbol), params=params)
            response.raise_for_status()
            return parse_chart_ohlc_payload(response.json(), intraday=interval.endswith("m"))
    except Exception as exc:
        logger.warning("Yahoo OHLC fetch failed for %s: %s", symbol, type(exc).__name__)
        return None


class YahooUnavailable(Exception):
    """Yahoo did not answer, so nothing can be said about the symbol."""


def lookup_symbol(symbol: str) -> dict | None:
    """Name and trading currency of a symbol, or None if Yahoo does not know it."""
    try:
        with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
            response = client.get(_chart_endpoint(symbol), params={"range": "5d", "interval": "1d"})
            if response.status_code == 404:
                return None
            response.raise_for_status()
            meta = response.json()["chart"]["result"][0]["meta"]
    except Exception as exc:
        logger.warning("Yahoo symbol lookup failed for %s: %s", symbol, type(exc).__name__)
        raise YahooUnavailable from exc
    normalized = normalize_chart_meta(meta)
    if not normalized["currency"]:
        return None
    return {"name": normalized["name"], "currency": normalized["currency"]}


def _search(params: dict[str, Any]) -> dict | None:
    try:
        with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
            response = client.get(YAHOO_SEARCH_URL, params=params)
            response.raise_for_status()
            return response.json()
    except Exception as exc:
        logger.warning("Yahoo search failed for %s: %s", params["q"], type(exc).__name__)
        return None


def search_symbols(query: str) -> dict | None:
    """Matching symbols, or None if Yahoo did not answer."""
    payload = _search({"q": query, "quotesCount": 8, "newsCount": 0, "enableFuzzyQuery": "false"})
    if payload is None:
        return None
    quotes = [_normalize_quote(item) for item in payload.get("quotes") or []]
    return {"quotes": [item for item in quotes if item["symbol"]]}


def fetch_news(query: str) -> dict | None:
    payload = _search({"q": query, "quotesCount": 0, "newsCount": 12})
    news = [_normalize_news(item) for item in (payload or {}).get("news") or []]
    news = [item for item in news if item["title"] and item["link"].startswith("https://")]
    return {"news": news} if news else None


def fetch_quote_summary(symbol: str, modules: list[str]) -> dict | None:
    if not modules:
        return {}
    url = f"{YAHOO_QUOTE_SUMMARY_URL}/{quote(symbol, safe='')}"
    params: dict[str, Any] = {"modules": ",".join(modules), "formatted": "false"}
    with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
        response = yahoo_auth.authed_get(client, url, params=params)
    if response is None:
        return None
    if response.status_code >= 400:
        logger.info("Yahoo quoteSummary unavailable for %s: status=%d", symbol, response.status_code)
        return None

    try:
        payload = response.json()
    except ValueError:
        return None
    quote_summary = payload.get("quoteSummary") if isinstance(payload, dict) else None
    if not isinstance(quote_summary, dict) or quote_summary.get("error"):
        return None
    result = quote_summary.get("result") or []
    if not result or not isinstance(result[0], dict):
        return None
    return _simplify_yahoo_value(result[0])


# Yahoo only serves fundamentals from roughly 1985 onward; this epoch is a safe floor.
_FUNDAMENTALS_PERIOD1 = 493590046


def fetch_fundamentals_timeseries(
    symbol: str, types: list[str]
) -> dict[str, list[dict]] | None:
    """Fetch statement line items from Yahoo's fundamentals-timeseries endpoint.

    Returns a mapping of Yahoo type name (e.g. ``annualTotalRevenue``) to a list
    of ``{"date": "YYYY-MM-DD", "value": float | None, "currency": str | None}``
    points, or ``None`` when the request fails. Types without data map to an empty
    list. The quoteSummary ``*History`` modules no longer populate detailed line
    items, so this endpoint is the source for full statements.
    """
    if not types:
        return {}
    url = f"{YAHOO_FUNDAMENTALS_TIMESERIES_URL}/{quote(symbol, safe='')}"
    params: dict[str, Any] = {
        "symbol": symbol,
        "type": ",".join(types),
        "period1": _FUNDAMENTALS_PERIOD1,
        "period2": int(datetime.now(UTC).timestamp()),
        "merge": "false",
    }
    with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
        response = yahoo_auth.authed_get(client, url, params=params)
    if response is None:
        return None
    if response.status_code >= 400:
        logger.info(
            "Yahoo fundamentals-timeseries unavailable for %s: status=%d",
            symbol,
            response.status_code,
        )
        return None

    try:
        payload = response.json()
    except ValueError:
        return None
    timeseries = payload.get("timeseries") if isinstance(payload, dict) else None
    if not isinstance(timeseries, dict) or timeseries.get("error"):
        return None

    out: dict[str, list[dict]] = {}
    for block in timeseries.get("result") or []:
        if not isinstance(block, dict):
            continue
        type_name = ((block.get("meta") or {}).get("type") or [None])[0]
        if not type_name:
            continue
        points = []
        for point in block.get(type_name) or []:
            if not isinstance(point, dict):
                continue
            reported = point.get("reportedValue")
            value = reported.get("raw") if isinstance(reported, dict) else reported
            points.append(
                {
                    "date": point.get("asOfDate"),
                    "value": value,
                    "currency": point.get("currencyCode"),
                }
            )
        out[type_name] = points
    return out


def download_prices(tickers: list[str]) -> PriceDownloadResult:
    if not tickers:
        return PriceDownloadResult()

    result = PriceDownloadResult({ticker: None for ticker in tickers})
    permanent_failures: set[str] = set()

    executor = ThreadPoolExecutor(max_workers=min(PRICE_FETCH_MAX_WORKERS, len(tickers)))
    with httpx.Client(headers=_HEADERS, timeout=PRICE_FETCH_TIMEOUT_SECONDS) as client:
        futures = {
            executor.submit(_fetch_one, client, ticker): ticker
            for ticker in tickers
        }
        try:
            done, not_done = wait(futures, timeout=PRICE_FETCH_TOTAL_TIMEOUT_SECONDS)
            for future in not_done:
                future.cancel()

            failures = []
            for future in done:
                ticker = futures[future]
                try:
                    result[ticker] = future.result()
                except Exception as exc:
                    if _permanent_chart_failure(exc):
                        permanent_failures.add(ticker)
                    detail = type(exc).__name__
                    if isinstance(exc, httpx.HTTPStatusError):
                        detail = f"{detail}:{exc.response.status_code}"
                    failures.append(f"{ticker}: {detail}")
                    result[ticker] = None
            if failures:
                logger.warning("Yahoo chart failures (%d): %s", len(failures), ", ".join(failures[:8]))
            if not_done:
                logger.warning("Yahoo chart timed out for %d tickers", len(not_done))
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    result.permanent_failures = permanent_failures
    return result
