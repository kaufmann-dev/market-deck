import pytest

from app.services import yahoo

NEW_LIST = {"name": "Test List", "short_name": "Test List"}


@pytest.fixture(autouse=True)
def listings(monkeypatch):
    known = {
        "AAPL": {"name": "Apple Inc.", "currency": "USD"},
        "MSFT": {"name": "Microsoft", "currency": "USD"},
        "HSBA.L": {"name": "HSBC Holdings plc", "currency": "GBp"},
    }
    monkeypatch.setattr(yahoo, "lookup_symbol", known.get)


def _add(client, admin_headers, **body):
    return client.post("/api/lists/test-list/tickers", headers=admin_headers, json=body)


def _list(client, admin_headers, slug="test-list"):
    return client.get("/api/init", headers=admin_headers).json()["lists"][slug]


def _create_list(client, admin_headers, **overrides):
    response = client.post("/api/lists", headers=admin_headers, json={**NEW_LIST, **overrides})
    assert response.status_code == 200, response.text
    return response.json()


def test_create_list(client, admin_headers):
    body = _create_list(client, admin_headers)
    assert body["slug"] == "test-list"
    lists = client.get("/api/init", headers=admin_headers).json()["lists"]
    created = lists["test-list"]
    assert created["name"] == "Test List"
    assert created["category"] == "OTHER"
    assert created["showTag"] is True


def test_lists_with_the_same_short_name_get_their_own_address(client, admin_headers):
    _create_list(client, admin_headers)
    assert _create_list(client, admin_headers)["slug"] == "test-list-2"
    assert _create_list(client, admin_headers)["slug"] == "test-list-3"


def test_update_list_normalizes_category(client, admin_headers):
    _create_list(client, admin_headers)
    response = client.put(
        "/api/lists/test-list",
        headers=admin_headers,
        json={"category": "  fancy   etfs "},
    )
    assert response.status_code == 200
    lists = client.get("/api/init", headers=admin_headers).json()["lists"]
    assert lists["test-list"]["category"] == "FANCY ETFS"


def test_update_list_no_fields(client, admin_headers):
    _create_list(client, admin_headers)
    response = client.put("/api/lists/test-list", headers=admin_headers, json={})
    assert response.status_code == 400


def test_update_missing_list(client, admin_headers):
    response = client.put("/api/lists/nope", headers=admin_headers, json={"name": "X"})
    assert response.status_code == 404


def test_delete_list_cascades(client, admin_headers):
    _create_list(client, admin_headers)
    _add(client, admin_headers, symbol="AAPL", tag="TECH")
    response = client.delete("/api/lists/test-list", headers=admin_headers)
    assert response.status_code == 200
    lists = client.get("/api/init", headers=admin_headers).json()["lists"]
    assert "test-list" not in lists


def test_delete_missing_list(client, admin_headers):
    assert client.delete("/api/lists/nope", headers=admin_headers).status_code == 404


def test_add_ticker_takes_name_and_currency_from_yahoo(client, admin_headers):
    _create_list(client, admin_headers)
    assert _add(client, admin_headers, symbol=" aapl ", tag="tech").status_code == 200
    assert _add(client, admin_headers, symbol="HSBA.L").status_code == 200

    created = _list(client, admin_headers)
    assert [(i["ticker"], i["name"], i["tag"], i["currency"]) for i in created["items"]] == [
        ("AAPL", "Apple Inc.", "TECH", "USD"),
        ("HSBA.L", "HSBC Holdings plc", "", "GBp"),
    ]
    assert [tag["tag"] for tag in created["tags"]] == ["TECH"]  # created on first use


def test_add_ticker_rejects_duplicates_and_unknown_symbols(client, admin_headers):
    _create_list(client, admin_headers)
    _add(client, admin_headers, symbol="AAPL")
    assert _add(client, admin_headers, symbol="aapl").status_code == 409
    assert _add(client, admin_headers, symbol="NOPE").status_code == 404


def test_add_ticker_while_yahoo_is_down(client, admin_headers, monkeypatch):
    def down(symbol):
        raise yahoo.YahooUnavailable

    monkeypatch.setattr(yahoo, "lookup_symbol", down)
    _create_list(client, admin_headers)
    assert _add(client, admin_headers, symbol="AAPL").status_code == 502


def test_update_ticker(client, admin_headers):
    _create_list(client, admin_headers)
    ticker_id = _add(client, admin_headers, symbol="AAPL").json()["id"]
    response = client.put(
        f"/api/tickers/{ticker_id}", headers=admin_headers, json={"name": "Apple", "tag": "big  tech"}
    )
    assert response.status_code == 200
    item = _list(client, admin_headers)["items"][0]
    assert (item["name"], item["tag"]) == ("Apple", "BIG TECH")


def test_update_missing_ticker(client, admin_headers):
    response = client.put("/api/tickers/999999", headers=admin_headers, json={"name": "X"})
    assert response.status_code == 404


def test_delete_ticker(client, admin_headers):
    _create_list(client, admin_headers)
    ticker_id = _add(client, admin_headers, symbol="AAPL").json()["id"]

    assert client.delete(f"/api/tickers/{ticker_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/tickers/{ticker_id}", headers=admin_headers).status_code == 404


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("post", "/api/lists", NEW_LIST),
        ("put", "/api/lists/us-sectors", {"name": "X"}),
        ("delete", "/api/lists/us-sectors", None),
        ("post", "/api/lists/us-sectors/tickers", {"symbol": "A"}),
        ("put", "/api/tickers/1", {"name": "X"}),
        ("delete", "/api/tickers/1", None),
    ],
)
def test_writes_forbidden_for_demo(client, demo_headers, method, path, payload):
    kwargs = {"headers": demo_headers}
    if payload is not None:
        kwargs["json"] = payload
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == 403
