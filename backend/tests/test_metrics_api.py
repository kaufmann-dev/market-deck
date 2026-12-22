"""Metrics endpoint tests with Yahoo mocked via respx."""
import re
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from sqlalchemy import text

from app.db import session_factory
from app.models import Ticker, Watchlist

CHART_URL = re.compile(r"https://query1\.finance\.yahoo\.com/v8/finance/chart/(?P<symbol>[^?]+)")


def chart_payload(pairs):
    timestamps = [
        int(datetime.fromisoformat(f"{day}T12:00:00+00:00").timestamp()) for day, _ in pairs
    ]
    closes = [close for _, close in pairs]
    return {
        "chart": {
            "result": [
                {
                    "meta": {"exchangeTimezoneName": "UTC"},
                    "timestamp": timestamps,
                    "indicators": {"adjclose": [{"adjclose": closes}]},
                }
            ],
            "error": None,
        }
    }


def days_ago(days):
    return (datetime.now(UTC).date() - timedelta(days=days)).isoformat()


AAPL_SERIES = [(days_ago(400), 100.0), (days_ago(1), 200.0), (days_ago(0), 220.0)]
FX_SERIES = [(days_ago(400), 0.5), (days_ago(60), 0.00125)]

SYMBOL_PAYLOADS = {
    "AAPL": chart_payload(AAPL_SERIES),
    "EURUSD%3DX": chart_payload(FX_SERIES),
}


def yahoo_responder(request, symbol):
    payload = SYMBOL_PAYLOADS.get(symbol)
    if payload is None:
        return httpx.Response(404, json={"chart": {"result": None, "error": {"code": "Not Found"}}})
    return httpx.Response(200, json=payload)


@pytest.fixture
def yahoo_mock():
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route(url__regex=CHART_URL)
        route.side_effect = yahoo_responder
        yield route


@pytest.fixture
def metrics_list(client):
    with session_factory()() as session:
        session.add(
            Watchlist(
                slug="metrics-list",
                name="Metrics",
                short_name="Met",
                tickers=[
                    Ticker(symbol=symbol, name=symbol, currency="USD", sort_order=order)
                    for order, symbol in enumerate(("AAPL", "BAD"))
                ],
            )
        )
        session.commit()
    return "metrics-list"


def test_metrics_shape_and_conversion(client, admin_headers, yahoo_mock, metrics_list):
    response = client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["baseCurrency"] == "EUR"
    aapl, bad = body["tickers"]
    assert aapl["symbol"] == "AAPL"
    assert aapl["problem"] is None
    assert aapl["currentPrice"] == 220.0 / 0.00125  # latest rate, not rounded away
    assert aapl["returns"]["1D"]["ret"] == 10.0
    assert len(aapl["monthly"]) == 12
    assert len(aapl["trend"]) == len(body["axis"])
    assert bad["problem"] == "No price history"
    assert bad["currentPrice"] is None


def test_expired_prices_are_served_while_yahoo_is_down(client, admin_headers, yahoo_mock, metrics_list):
    client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    with session_factory()() as session:
        session.execute(text("UPDATE price_cache SET cached_at = cached_at - interval '1 day'"))
        session.commit()
    yahoo_mock.side_effect = httpx.ConnectError("down")

    body = client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers).json()
    assert body["tickers"][0]["currentPrice"] == 220.0 / 0.00125
    assert datetime.now(UTC) - datetime.fromisoformat(body["pricesAt"]) > timedelta(hours=23)


def test_second_call_hits_cache(client, admin_headers, yahoo_mock, metrics_list):
    client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    calls_after_first = yahoo_mock.call_count
    assert calls_after_first == 3  # AAPL + EURUSD=X + BAD

    response = client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    assert response.status_code == 200
    # AAPL/FX cached; BAD held back by the failure cooldown -> zero new requests
    assert yahoo_mock.call_count == calls_after_first
    assert response.json()["tickers"][1]["problem"] == "No price history"


def test_base_override_skips_fx(client, admin_headers, yahoo_mock, metrics_list):
    response = client.get(f"/api/lists/{metrics_list}/metrics?base=USD", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["baseCurrency"] == "USD"
    assert body["tickers"][0]["currentPrice"] == 220.0  # unconverted
    requested = {str(call.request.url) for call in yahoo_mock.calls}
    assert not any("EURUSD" in url for url in requested)


def test_metrics_yahoo_chart_uses_relative_range(client, admin_headers, yahoo_mock, metrics_list):
    response = client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    assert response.status_code == 200

    for call in yahoo_mock.calls:
        params = call.request.url.params
        assert params.get("range") == "2y"
        assert "period1" not in params
        assert "period2" not in params


def test_cache_is_separate_for_admin_and_demo(
    client, admin_headers, demo_headers, yahoo_mock, metrics_list
):
    client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    admin_calls = yahoo_mock.call_count

    client.get(f"/api/lists/{metrics_list}/metrics", headers=demo_headers)
    # demo has its own cache key -> refetches non-cooldown symbols
    assert yahoo_mock.call_count > admin_calls


def test_clear_cache_forces_refetch(client, admin_headers, yahoo_mock, metrics_list):
    client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    calls_after_first = yahoo_mock.call_count

    cleared = client.delete("/api/prices/cache", headers=admin_headers)
    assert cleared.status_code == 200
    assert cleared.json()["deleted"] == 2  # AAPL + FX series were cached

    client.get(f"/api/lists/{metrics_list}/metrics", headers=admin_headers)
    assert yahoo_mock.call_count > calls_after_first


def test_metrics_missing_list(client, admin_headers, yahoo_mock):
    assert client.get("/api/lists/nope/metrics", headers=admin_headers).status_code == 404


def test_metrics_requires_auth(client, yahoo_mock, metrics_list):
    assert client.get(f"/api/lists/{metrics_list}/metrics").status_code == 401
