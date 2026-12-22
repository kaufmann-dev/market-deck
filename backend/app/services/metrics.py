"""Return, trend, and currency math over daily close series.

Pure functions; `today` is always passed in so results are deterministic.
Returns are percentages rounded to two decimals, measured in the base currency.
"""
from bisect import bisect_left, bisect_right
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from math import isfinite

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

PERIODS = ("1D", "1W", "1M", "3M", "6M", "YTD", "12M")

# Exchanges close for up to about ten days around some holidays.
MAX_QUOTE_AGE = timedelta(days=12)
# How much later than the period start a price history may begin and still cover it.
MAX_START_GAP = timedelta(days=7)

# Currencies Yahoo quotes in hundredths of the main unit.
MINOR_UNITS = {"GBp": "GBP", "USX": "USD", "ZAc": "ZAR", "ILA": "ILS"}

NO_HISTORY = "No price history"


@dataclass(frozen=True)
class Point:
    date: date
    close: float


def round2(value: float) -> float:
    """Round half away from zero; Python's round() rounds half to even."""
    return float(Decimal(repr(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def percent_change(current: float, base: float) -> float:
    return round2((current / base - 1) * 100)


def parse_points(series) -> list[Point]:
    """Convert a cached [{'date': iso, 'close': float}] series into Points."""
    return [
        Point(date.fromisoformat(entry["date"]), float(entry["close"]))
        for entry in series or []
        if entry.get("close") is not None and isfinite(entry["close"]) and entry["close"] > 0
    ]


def shift_months(today: date, months_back: int) -> date:
    """The same day `months_back` months ago, or that month's last day if it is shorter."""
    year_delta, month_index = divmod(today.month - 1 - months_back, 12)
    year, month = today.year + year_delta, month_index + 1
    return date(year, month, min(today.day, monthrange(year, month)[1]))


def month_start_back(today: date, months_back: int) -> date:
    return shift_months(today.replace(day=1), months_back)


def main_currency(currency: str) -> str:
    return MINOR_UNITS.get(currency, currency)


def usd_rate_symbol(currency: str) -> str:
    return f"{currency}USD=X"


def required_fx_symbols(currencies: list[str], base_currency: str) -> list[str]:
    """Yahoo symbols of the rates needed to convert into the base currency.

    Everything converts through USD: Yahoo has a long history for every currency
    against the dollar, but none for pairs such as TWD/EUR.
    """
    foreign = {main_currency(currency) for currency in currencies} - {base_currency}
    if not foreign:
        return []
    return [usd_rate_symbol(currency) for currency in sorted(foreign | {base_currency}) if currency != "USD"]


def _latest(points: list[Point], dates: list[date], day: date) -> float:
    """The close known on a day; days before the first point use the first one."""
    return points[max(bisect_right(dates, day) - 1, 0)].close


def convert_currency(
    points: list[Point], currency: str, base_currency: str, usd_rates: dict[str, list[Point]]
) -> list[Point]:
    """Convert closes into the base currency with the latest rates known on each date.

    `usd_rates` maps a currency to its value in USD and must cover both currencies.
    """
    scale = 0.01 if currency in MINOR_UNITS else 1.0
    main = main_currency(currency)
    if main == base_currency:
        return [Point(p.date, p.close * scale) for p in points] if scale != 1.0 else points

    one = [Point(date.min, 1.0)]
    source = one if main == "USD" else usd_rates[main]
    target = one if base_currency == "USD" else usd_rates[base_currency]
    source_dates = [p.date for p in source]
    target_dates = [p.date for p in target]
    return [
        Point(
            p.date,
            p.close * scale * _latest(source, source_dates, p.date) / _latest(target, target_dates, p.date),
        )
        for p in points
    ]


def _base_point(points: list[Point], today: date, period: str) -> Point | None:
    """The point a period's return is measured from, or None if history does not cover it."""
    dates = [p.date for p in points]
    if period == "1D":
        return points[-2] if today - points[-1].date <= MAX_QUOTE_AGE else None
    if period == "YTD":
        # Convention: measured from the last close of the previous year.
        index = bisect_left(dates, date(today.year, 1, 1)) - 1
        return points[index] if 0 <= index < len(points) - 1 else None

    if period == "1W":
        target = today - timedelta(days=7)
    else:
        target = shift_months(today, int(period.removesuffix("M")))
    if points[0].date > target + MAX_START_GAP:
        return None
    index = bisect_left(dates, target)
    return points[index] if index < len(points) - 1 else None


def period_return(points: list[Point], today: date, period: str) -> dict:
    """Return over a period, plus the price and date it is measured from."""
    base = _base_point(points, today, period)
    if base is None:
        return {"ret": None, "basePrice": None, "baseDate": None}
    return {
        "ret": percent_change(points[-1].close, base.close),
        "basePrice": base.close,
        "baseDate": base.date.isoformat(),
    }


def monthly_returns(points: list[Point], today: date) -> list[dict]:
    """The last 12 full calendar months, oldest first. A month without data, or
    whose previous month has none, yields ret=None."""
    last_close = {(p.date.year, p.date.month): p.close for p in points}
    months = []
    for months_back in range(12, 0, -1):
        start = month_start_back(today, months_back)
        previous = month_start_back(today, months_back + 1)
        close = last_close.get((start.year, start.month))
        base = last_close.get((previous.year, previous.month))
        months.append(
            {
                "label": f"{MONTH_LABELS[start.month - 1]} {str(start.year)[2:]}",
                "ret": percent_change(close, base) if close and base else None,
            }
        )
    return months


def trend_axis(today: date) -> list[date]:
    """Shared dates for all trend lines: every weekday of the last 12 months."""
    start = shift_months(today, 12)
    days = (start + timedelta(days=offset) for offset in range((today - start).days + 1))
    return [day for day in days if day.weekday() < 5]


def trend(points: list[Point], axis: list[date]) -> list[float | None]:
    """Closes sampled on the shared axis, carrying the last close over gaps.

    Five significant digits are plenty for a line and keep the payload small.
    """
    dates = [p.date for p in points]
    indexes = (bisect_right(dates, day) - 1 for day in axis)
    return [float(f"{points[index].close:.5g}") if index >= 0 else None for index in indexes]


def _failed(problem: str) -> dict:
    return {
        "problem": problem,
        "currentPrice": None,
        "returns": {
            period: {"ret": None, "basePrice": None, "baseDate": None} for period in PERIODS
        },
        "monthly": [],
        "trend": [],
    }


def compute_ticker_metrics(
    series,
    currency: str,
    base_currency: str,
    usd_rates: dict[str, list[Point]],
    today: date,
    axis: list[date],
) -> dict:
    """Full metrics payload for one ticker from its raw cached series.

    `problem` names why a ticker has no metrics; it is None when all is well.
    """
    points = parse_points(series)
    if len(points) < 2:
        return _failed(NO_HISTORY)

    main = main_currency(currency)
    if main != base_currency:
        for needed in (main, base_currency):
            if needed != "USD" and not usd_rates.get(needed):
                return _failed(f"No exchange rate for {needed}")

    converted = convert_currency(points, currency, base_currency, usd_rates)
    return {
        "problem": None,
        "currentPrice": converted[-1].close,
        "returns": {period: period_return(converted, today, period) for period in PERIODS},
        "monthly": monthly_returns(converted, today),
        "trend": trend(converted, axis),
    }
