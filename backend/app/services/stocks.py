"""Everything the app knows about one stock, and the symbol search.

Percentages follow one rule: returns are percentages (4.2 means 4.2%), while ratios
such as margins and the dividend yield are fractions (0.042), as Yahoo sends them.
"""
from typing import Literal

from sqlalchemy.orm import Session

from ..config import get_settings
from . import stock_cache, yahoo
from .errors import ServiceError
from .statements import YAHOO_TYPES, build_statements
from .technicals import compute_technicals

SUMMARY_MODULES = [
    "price",
    "summaryProfile",
    "summaryDetail",
    "defaultKeyStatistics",
    "financialData",
    "calendarEvents",
    "recommendationTrend",
    "earnings",
]

ChartRange = Literal["1d", "5d", "2y", "5y", "max"]
CHART_INTERVALS: dict[str, str] = {"1d": "5m", "5d": "30m", "2y": "1d", "5y": "1wk", "max": "1mo"}


def _clean(value: str) -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise ServiceError(400, "Enter a symbol or name")
    return cleaned


def _cached_chart(session: Session, symbol: str, range_: str) -> dict | None:
    interval = CHART_INTERVALS[range_]
    return stock_cache.cached_or_fetch(
        session,
        f"ohlc:{symbol}:{range_}",
        get_settings().stock_chart_cache_ttl_seconds,
        lambda: yahoo.download_ohlc(symbol, range_, interval),
    )


def _cached_summary(session: Session, symbol: str) -> dict | None:
    return stock_cache.cached_or_fetch(
        session,
        f"summary:{symbol}",
        get_settings().fundamentals_cache_ttl_seconds,
        lambda: yahoo.fetch_quote_summary(symbol, SUMMARY_MODULES),
    )


def _quote(symbol: str, chart: dict, summary: dict) -> dict:
    """Price facts. The price and its change come from the chart, which refreshes far
    more often than the fundamentals and works without them."""
    meta = chart["meta"]
    points = chart["points"]
    price = summary.get("price") or {}
    details = summary.get("summaryDetail") or {}

    current = meta["price"] if meta["price"] is not None else points[-1]["close"]
    previous = points[-2]["close"]
    return {
        "symbol": symbol,
        "name": price.get("longName") or meta["name"] or symbol,
        "exchange": meta["exchange"],
        "type": meta["instrumentType"],
        "currency": meta["currency"],
        "price": current,
        "time": meta["time"],
        "previousClose": previous,
        "dayChange": current - previous,
        "dayChangePercent": (current / previous - 1) * 100 if previous else None,
        "open": points[-1]["open"],
        "dayHigh": meta["dayHigh"],
        "dayLow": meta["dayLow"],
        "fiftyTwoWeekHigh": meta["fiftyTwoWeekHigh"],
        "fiftyTwoWeekLow": meta["fiftyTwoWeekLow"],
        "volume": meta["volume"],
        "averageVolume": details.get("averageVolume"),
        "marketCap": price.get("marketCap"),
        "marketCapCurrency": price.get("currency"),
    }


def _profile(summary: dict) -> dict | None:
    profile = summary.get("summaryProfile") or {}
    if not profile.get("longBusinessSummary") and not profile.get("sector"):
        return None
    return {
        "summary": profile.get("longBusinessSummary"),
        "sector": profile.get("sector"),
        "industry": profile.get("industry"),
        "employees": profile.get("fullTimeEmployees"),
        "country": profile.get("country"),
        "website": profile.get("website"),
    }


def _stats(summary: dict) -> dict:
    details = summary.get("summaryDetail") or {}
    key_stats = summary.get("defaultKeyStatistics") or {}
    financial = summary.get("financialData") or {}
    return {
        "trailingPE": details.get("trailingPE"),
        "forwardPE": key_stats.get("forwardPE"),
        "priceToBook": key_stats.get("priceToBook"),
        "eps": key_stats.get("trailingEps"),
        "dividendYield": details.get("dividendYield"),
        "beta": key_stats.get("beta"),
        "grossMargin": financial.get("grossMargins"),
        "operatingMargin": financial.get("operatingMargins"),
        "profitMargin": financial.get("profitMargins"),
        "returnOnEquity": financial.get("returnOnEquity"),
        "revenueGrowth": financial.get("revenueGrowth"),
        "sharesOutstanding": key_stats.get("sharesOutstanding"),
        "shortPercentOfFloat": key_stats.get("shortPercentOfFloat"),
    }


def _analysts(summary: dict) -> dict | None:
    financial = summary.get("financialData") or {}
    trend = ((summary.get("recommendationTrend") or {}).get("trend") or [{}])[0]
    ratings = {
        key: trend.get(key) or 0 for key in ("strongBuy", "buy", "hold", "sell", "strongSell")
    }
    if financial.get("targetMeanPrice") is None and not any(ratings.values()):
        return None
    return {
        "targetLow": financial.get("targetLowPrice"),
        "targetMean": financial.get("targetMeanPrice"),
        "targetHigh": financial.get("targetHighPrice"),
        "ratings": ratings,
    }


def _earnings(summary: dict) -> dict | None:
    calendar = (summary.get("calendarEvents") or {}).get("earnings") or {}
    next_dates = calendar.get("earningsDate") or []
    quarterly = ((summary.get("earnings") or {}).get("earningsChart") or {}).get("quarterly") or []
    history = [
        {"quarter": item["date"], "actual": item["actual"], "estimate": item["estimate"]}
        for item in quarterly
        if item.get("actual") is not None and item.get("estimate") is not None
    ]
    if not next_dates and not history:
        return None
    return {
        "nextDate": next_dates[0] if next_dates else None,
        "nextIsEstimate": bool(calendar.get("isEarningsDateEstimate")),
        "history": history,
    }


def search(session: Session, q: str) -> dict:
    query = _clean(q)
    failed = False

    def fetch() -> dict | None:
        nonlocal failed
        found = yahoo.search_symbols(query)
        failed = found is None
        return found if found and found["quotes"] else None

    data = stock_cache.cached_or_fetch(
        session, f"search:{query.lower()}", get_settings().search_cache_ttl_seconds, fetch
    )
    if data is None and failed:
        raise ServiceError(502, "Yahoo Finance did not answer. Try again in a moment.")
    return data or {"quotes": []}


def overview(session: Session, symbol: str) -> dict:
    normalized = _clean(symbol).upper()
    chart = _cached_chart(session, normalized, "2y")
    if not chart:
        raise ServiceError(
            404, f"No prices for {normalized}: Yahoo Finance does not know the symbol or did not answer."
        )

    summary = _cached_summary(session, normalized)
    available = summary is not None
    summary = summary or {}
    return {
        "quote": _quote(normalized, chart, summary),
        "profile": _profile(summary),
        "stats": _stats(summary),
        "analysts": _analysts(summary),
        "earnings": _earnings(summary),
        "technicals": compute_technicals(chart["points"]),
        "fundamentalsAvailable": available,
    }


def chart(session: Session, symbol: str, range_: ChartRange) -> dict:
    data = _cached_chart(session, _clean(symbol).upper(), range_)
    if not data:
        raise ServiceError(404, "No chart data for this range")
    return {"points": data["points"], "timezone": data["meta"]["timezone"]}


def news(session: Session, symbol: str) -> dict:
    normalized = _clean(symbol).upper()

    def fetch() -> dict | None:
        found = yahoo.fetch_news(normalized)
        if found is None and (chart := _cached_chart(session, normalized, "2y")):
            # Yahoo files most news under the U.S. symbol, so SAP.DE only finds it by name.
            found = yahoo.fetch_news(chart["meta"]["name"] or normalized)
        return found

    data = stock_cache.cached_or_fetch(
        session, f"news:{normalized}", get_settings().news_cache_ttl_seconds, fetch
    )
    return data or {"news": []}


def financials(session: Session, symbol: str) -> dict:
    normalized = _clean(symbol).upper()

    def fetch() -> dict | None:
        timeseries = yahoo.fetch_fundamentals_timeseries(normalized, YAHOO_TYPES)
        return build_statements(timeseries) if timeseries else None

    return {
        "statements": stock_cache.cached_or_fetch(
            session, f"statements:{normalized}", get_settings().fundamentals_cache_ttl_seconds, fetch
        )
    }
