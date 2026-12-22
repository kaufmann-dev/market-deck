"""Golden tests for the financial math (hand-computed expectations)."""
from datetime import date

from app.services.metrics import (
    NO_HISTORY,
    PERIODS,
    Point,
    compute_ticker_metrics,
    convert_currency,
    month_start_back,
    monthly_returns,
    period_return,
    required_fx_symbols,
    round2,
    shift_months,
    trend,
    trend_axis,
)

TODAY = date(2026, 7, 4)


def pts(*pairs):
    return [Point(date.fromisoformat(d), c) for d, c in pairs]


def series(*pairs):
    return [{"date": d, "close": c} for d, c in pairs]


class TestRound2:
    def test_half_away_from_zero(self):
        assert round2(3.126) == 3.13
        assert round2(3.124) == 3.12
        assert round2(-3.126) == -3.13
        assert round2(10.0) == 10.0


class TestShiftMonths:
    def test_clamps_to_the_end_of_shorter_months(self):
        assert shift_months(date(2026, 5, 31), 1) == date(2026, 4, 30)
        assert shift_months(date(2026, 5, 31), 3) == date(2026, 2, 28)

    def test_plain_shift(self):
        assert shift_months(TODAY, 1) == date(2026, 6, 4)
        assert shift_months(TODAY, 12) == date(2025, 7, 4)

    def test_year_wrap(self):
        assert shift_months(date(2026, 1, 15), 2) == date(2025, 11, 15)

    def test_month_start_back(self):
        assert month_start_back(TODAY, 1) == date(2026, 6, 1)
        assert month_start_back(TODAY, 12) == date(2025, 7, 1)


class TestPeriodReturn:
    SERIES = pts(
        ("2025-06-20", 100.0),
        ("2026-06-01", 100.0),
        ("2026-06-10", 110.0),
        ("2026-07-03", 121.0),
    )

    def test_one_month(self):
        result = period_return(self.SERIES, TODAY, "1M")
        # target 2026-06-04 -> first point on/after is 2026-06-10 @ 110
        assert result == {"ret": 10.0, "basePrice": 110.0, "baseDate": "2026-06-10"}

    def test_twelve_months(self):
        result = period_return(self.SERIES, TODAY, "12M")
        # target 2025-07-04 -> first point on/after is 2026-06-01 @ 100
        assert result == {"ret": 21.0, "basePrice": 100.0, "baseDate": "2026-06-01"}

    def test_base_equals_current_is_null(self):
        stale = pts(("2025-01-02", 100.0), ("2025-02-01", 110.0))
        result = period_return(stale, TODAY, "1M")
        assert result == {"ret": None, "basePrice": None, "baseDate": None}


    def test_one_day_compares_the_last_two_closes(self):
        assert period_return(self.SERIES, TODAY, "1D")["ret"] == 10.0  # 121 / 110

    def test_one_day_is_null_when_trading_stopped(self):
        stale = pts(("2026-05-02", 100.0), ("2026-05-03", 110.0))
        assert period_return(stale, TODAY, "1D")["ret"] is None

    def test_year_to_date_starts_at_the_last_close_of_the_previous_year(self):
        points = pts(("2025-12-30", 90.0), ("2025-12-31", 100.0), ("2026-07-03", 130.0))
        result = period_return(points, TODAY, "YTD")
        assert result == {"ret": 30.0, "basePrice": 100.0, "baseDate": "2025-12-31"}

    def test_history_shorter_than_the_period_is_null(self):
        # Listed in May: its two months of trading must not pass for a 12M return.
        young = pts(("2026-05-04", 50.0), ("2026-06-04", 80.0), ("2026-07-03", 100.0))
        assert period_return(young, TODAY, "12M")["ret"] is None
        assert period_return(young, TODAY, "YTD")["ret"] is None
        assert period_return(young, TODAY, "1M")["ret"] == 25.0


class TestTrend:
    def test_carries_closes_over_gaps_on_shared_weekdays(self):
        axis = trend_axis(date(2026, 7, 5))  # a Sunday
        assert axis[0] == date(2025, 7, 7)  # 2025-07-05 is a Saturday
        assert axis[-1] == date(2026, 7, 3)
        assert trend(pts(("2026-07-01", 10.0), ("2026-07-03", 12.0)), axis)[-4:] == [None, 10.0, 10.0, 12.0]


class TestMonthlyReturns:
    def test_twelve_cells_with_gaps(self):
        points = pts(("2026-05-05", 100.0), ("2026-05-20", 105.0), ("2026-06-15", 126.0))
        months = monthly_returns(points, TODAY)
        assert len(months) == 12
        assert months[0] == {"label": "Jul 25", "ret": None}
        by_label = {m["label"]: m["ret"] for m in months}
        assert by_label["May 26"] is None  # April (previous month) has no data
        assert by_label["Jun 26"] == 20.0  # 126 / 105 - 1
        assert by_label["Apr 26"] is None


class TestCurrencyConversion:
    def test_same_currency_untouched(self):
        points = pts(("2026-01-05", 100.0))
        assert convert_currency(points, "EUR", "EUR", []) == points

    def test_us_cents(self):
        points = pts(("2026-01-05", 250.0))
        assert convert_currency(points, "USX", "USD", {})[0].close == 2.5
        rates = {"EUR": pts(("2026-01-01", 1.25))}
        assert convert_currency(points, "USX", "EUR", rates)[0].close == 2.0

    def test_pence_through_the_dollar(self):
        rates = {"GBP": pts(("2026-01-01", 1.3)), "EUR": pts(("2026-01-01", 1.04))}
        converted = convert_currency(pts(("2026-02-01", 200.0)), "GBp", "EUR", rates)
        assert round(converted[0].close, 6) == 2.5

    def test_uses_the_latest_rate_known_on_each_date(self):
        points = pts(
            ("2026-01-05", 10.0),  # before the first rate -> first rate
            ("2026-01-10", 10.0),
            ("2026-01-19", 10.0),
            ("2026-01-20", 10.0),
            ("2026-02-01", 10.0),
        )
        rates = {"EUR": pts(("2026-01-10", 2.0), ("2026-01-20", 4.0))}
        closes = [p.close for p in convert_currency(points, "EUR", "USD", rates)]
        assert closes == [20.0, 20.0, 20.0, 40.0, 40.0]


def test_required_fx_symbols():
    assert required_fx_symbols(["USD", "EUR", "GBp", "GBP", "USX"], "EUR") == ["EURUSD=X", "GBPUSD=X"]
    assert required_fx_symbols(["USX", "USD"], "USD") == []
    assert required_fx_symbols(["TWD"], "USD") == ["TWDUSD=X"]
    assert required_fx_symbols(["EUR"], "EUR") == []


class TestComputeTickerMetrics:
    RAW = series(
        ("2025-06-20", 100.0),
        ("2026-06-01", 100.0),
        ("2026-06-10", 110.0),
        ("2026-07-03", 121.0),
    )

    def test_without_history(self):
        result = compute_ticker_metrics(None, "USD", "EUR", {}, TODAY, trend_axis(TODAY))
        assert result["problem"] == NO_HISTORY
        assert result["currentPrice"] is None
        assert set(result["returns"]) == set(PERIODS)

    def test_without_exchange_rate_shows_no_price_instead_of_a_wrong_one(self):
        result = compute_ticker_metrics(self.RAW, "USD", "EUR", {"EUR": []}, TODAY, trend_axis(TODAY))
        assert result["problem"] == "No exchange rate for EUR"
        assert result["currentPrice"] is None

    def test_full_computation(self):
        rates = {"EUR": pts(("2025-01-01", 0.5))}
        axis = trend_axis(TODAY)
        result = compute_ticker_metrics(self.RAW, "USD", "EUR", rates, TODAY, axis)
        assert result["problem"] is None
        assert result["currentPrice"] == 242.0
        # conversion with a constant rate leaves returns unchanged
        assert result["returns"]["1M"] == {"ret": 10.0, "basePrice": 220.0, "baseDate": "2026-06-10"}
        assert result["returns"]["12M"]["ret"] == 21.0
        assert len(result["monthly"]) == 12
        assert len(result["trend"]) == len(axis)
        assert result["trend"][-1] == 242.0
