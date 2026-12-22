"""The MCP server: OAuth from registration to revocation, scopes, and the tools."""
import base64
import hashlib
import json
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import update

from app.mcp_server.scopes import OFFLINE_ACCESS, READ, WRITE
from app.mcp_server.tools import TOOL_SCOPES
from app.services import yahoo

from .conftest import PUBLIC_URL

RESOURCE = f"{PUBLIC_URL}/mcp"
REDIRECT_URI = "http://127.0.0.1:33418/callback"
ALL_SCOPES = f"{READ} {WRITE} {OFFLINE_ACCESS}"


def register(client, **overrides):
    body = {"client_name": "Test App", "redirect_uris": [REDIRECT_URI], "token_endpoint_auth_method": "none"}
    return client.post("/register", json={**body, **overrides})


def authorize(client, client_id, challenge="challenge", scope=ALL_SCOPES, **overrides) -> dict:
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": "client-state",
        "resource": RESOURCE,
        "scope": scope,
    }
    response = client.get("/authorize", params={**params, **overrides}, follow_redirects=False)
    assert response.status_code == 302, response.text
    return {key: value[0] for key, value in parse_qs(urlsplit(response.headers["location"]).query).items()}


def decide(client, headers, request, accept=True) -> dict:
    response = client.post(
        "/api/oauth/authorization", headers=headers, json={"request": request, "accept": accept}
    )
    assert response.status_code == 200, response.text
    return {k: v[0] for k, v in parse_qs(urlsplit(response.json()["redirectUrl"]).query).items()}


def connect(client, admin_headers, scope=ALL_SCOPES) -> tuple[str, dict]:
    """Take an app through the whole flow; returns its client ID and tokens."""
    client_id = register(client).json()["client_id"]
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    code = decide(client, admin_headers, authorize(client, client_id, challenge, scope)["request"])["code"]
    exchange = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": client_id,
        "code_verifier": verifier,
    }
    assert client.post("/token", data={**exchange, "code_verifier": "x" * 43}).status_code == 400
    response = client.post("/token", data=exchange)
    assert response.status_code == 200, response.text
    assert client.post("/token", data=exchange).status_code == 400, "codes must be single-use"
    return client_id, response.json()


def refresh(client, client_id, tokens):
    data = {"grant_type": "refresh_token", "client_id": client_id, "refresh_token": tokens["refresh_token"]}
    return client.post("/token", data=data)


def rpc(client, token, method, params=None):
    headers = {"Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    message = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    return client.post("/mcp", headers=headers, json=message)


def call(client, token, tool, **arguments):
    response = rpc(client, token, "tools/call", {"name": tool, "arguments": arguments})
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    text = result["content"][0]["text"]
    return text if result.get("isError") else json.loads(text)


@pytest.fixture
def token(client, admin_headers) -> str:
    return connect(client, admin_headers)[1]["access_token"]


@pytest.fixture
def listings(monkeypatch):
    def lookup(symbol):
        if symbol == "DOWN":
            raise yahoo.YahooUnavailable
        known = {"AAPL": "Apple Inc.", "MSFT": "Microsoft", "SAP.DE": "SAP SE"}
        return {"name": known[symbol], "currency": "USD"} if symbol in known else None

    monkeypatch.setattr(yahoo, "lookup_symbol", lookup)


def test_discovery(client):
    resource = client.get("/.well-known/oauth-protected-resource/mcp").json()
    assert resource["resource"] == RESOURCE
    assert resource["authorization_servers"] == [PUBLIC_URL]
    server = client.get("/.well-known/oauth-authorization-server").json()
    assert server["issuer"] == PUBLIC_URL
    assert server["registration_endpoint"] == f"{PUBLIC_URL}/register"
    assert server["code_challenge_methods_supported"] == ["S256"]
    assert resource["scopes_supported"] == server["scopes_supported"] == ALL_SCOPES.split()
    # The frontend's HTML would confuse a client that probes for other metadata.
    assert client.get("/.well-known/openid-configuration").status_code == 404


@pytest.mark.parametrize("sent", [None, "unknown"])
def test_requests_without_a_valid_token_are_challenged(client, admin_headers, sent):
    response = rpc(client, sent, "tools/list")
    assert response.status_code == 401
    challenge = response.headers["www-authenticate"]
    assert f'resource_metadata="{PUBLIC_URL}/.well-known/oauth-protected-resource/mcp"' in challenge
    assert f'scope="{ALL_SCOPES}"' in challenge
    assert client.post("/mcp", headers=admin_headers, json={}).status_code == 401, "cookies are no tokens"


@pytest.mark.parametrize(
    "change",
    [{"expires_at": datetime.now(UTC) - timedelta(seconds=5)}, {"resource": "https://other.test/mcp"}],
)
def test_expired_and_foreign_tokens_are_rejected(client, token, change):
    from app.db import session_factory
    from app.models import OAuthAccessToken

    with session_factory()() as session:
        session.execute(update(OAuthAccessToken).values(**change))
        session.commit()
    assert rpc(client, token, "tools/list").status_code == 401


def test_the_endpoint_only_takes_posts(client, token):
    for method in ("GET", "DELETE"):
        response = client.request(method, "/mcp", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 405
        assert response.headers["allow"] == "POST"


@pytest.mark.parametrize(
    ("uri", "accepted"),
    [
        ("http://localhost:1234/cb", True),
        ("http://[::1]:1234/cb", True),
        ("https://app.example.com/cb", True),
        ("some-editor://callback", True),
        ("http://app.example.com/cb", False),
        ("javascript:alert(1)", False),
        ("data:text/html,x", False),
    ],
)
def test_redirect_uris(client, uri, accepted):
    assert register(client, redirect_uris=[uri]).status_code == (201 if accepted else 400)


def test_consent_is_for_signed_in_admins(client, admin_headers, demo_headers):
    client_id = register(client).json()["client_id"]
    request = authorize(client, client_id)["request"]
    body = {"request": request, "accept": True}
    foreign = {**admin_headers, "Origin": "https://attacker.test"}
    client.cookies.clear()
    assert client.post("/api/oauth/authorization", json=body).status_code == 401
    assert client.post("/api/oauth/authorization", json=body, headers=demo_headers).status_code == 403
    assert client.post("/api/oauth/authorization", json=body, headers=foreign).status_code == 403

    shown = client.get("/api/oauth/authorization", params={"request": request}, headers=admin_headers).json()
    assert shown["name"] == "Test App"
    assert shown["redirectTarget"] == "127.0.0.1:33418"
    assert len(shown["access"]) == 3

    tampered = client.get(
        "/api/oauth/authorization", params={"request": request[:-3] + "abc"}, headers=admin_headers
    )
    assert tampered.status_code == 400


def test_deny_and_wrong_resource_return_an_error_to_the_app(client, admin_headers):
    client_id = register(client).json()["client_id"]
    denied = decide(client, admin_headers, authorize(client, client_id)["request"], accept=False)
    assert denied == {"error": "access_denied", "state": "client-state"}
    assert client.get("/api/oauth/apps", headers=admin_headers).json()["apps"] == []
    assert authorize(client, client_id, resource="https://other.test/mcp")["error"] == "invalid_target"


def test_tokens_are_stored_hashed_and_refresh_tokens_rotate(client, admin_headers):
    from app.db import session_factory
    from app.models import OAuthAccessToken, OAuthRefreshToken

    client_id, tokens = connect(client, admin_headers)
    assert tokens["expires_in"] == 15 * 60
    with session_factory()() as session:
        assert session.get(OAuthAccessToken, tokens["access_token"]) is None
        assert session.get(OAuthRefreshToken, tokens["refresh_token"]) is None

    rotated = refresh(client, client_id, tokens).json()
    assert rpc(client, rotated["access_token"], "tools/list").status_code == 200
    assert rpc(client, tokens["access_token"], "tools/list").status_code == 401
    assert refresh(client, client_id, tokens).status_code == 400


def test_revoking_an_app_ends_its_access_at_once(client, admin_headers):
    from app.db import session_factory
    from app.security import create_auth_session

    client_id, tokens = connect(client, admin_headers, f"{READ} {OFFLINE_ACCESS}")
    listed = client.get("/api/oauth/apps", headers=admin_headers).json()
    assert listed["mcpUrl"] == RESOURCE
    assert [(app["name"], len(app["access"])) for app in listed["apps"]] == [("Test App", 1)]

    with session_factory()() as session:
        other = create_auth_session(session, role="admin", subject="other", id_token="id")
    other_headers = {"Cookie": f"marketdeck_session={other}", "Origin": PUBLIC_URL}
    path = f"/api/oauth/apps/{client_id}"
    assert client.get("/api/oauth/apps", headers=other_headers).json()["apps"] == []
    assert client.delete(path, headers=other_headers).status_code == 404
    assert rpc(client, tokens["access_token"], "tools/list").status_code == 200

    assert client.delete(path, headers=admin_headers).status_code == 200
    assert rpc(client, tokens["access_token"], "tools/list").status_code == 401
    assert refresh(client, client_id, tokens).status_code == 400
    assert client.get("/api/oauth/apps", headers=admin_headers).json()["apps"] == []


def test_an_app_can_give_up_its_own_access(client, admin_headers):
    client_id, tokens = connect(client, admin_headers)
    data = {"token": tokens["access_token"], "client_id": client_id}
    assert client.post("/revoke", data=data).status_code == 200
    assert rpc(client, tokens["access_token"], "tools/list").status_code == 401
    assert refresh(client, client_id, tokens).status_code == 400


@pytest.mark.parametrize("scope", [READ, WRITE])
def test_apps_see_only_the_tools_they_may_use(client, admin_headers, scope):
    _, tokens = connect(client, admin_headers, scope)
    tools = rpc(client, tokens["access_token"], "tools/list").json()["result"]["tools"]
    expected = {name for name, needed in TOOL_SCOPES.items() if needed == scope}
    assert {tool["name"] for tool in tools} == expected
    assert all(tool["annotations"]["readOnlyHint"] == (scope == READ) for tool in tools)


def test_calls_beyond_the_granted_access_are_refused(client, admin_headers):
    _, tokens = connect(client, admin_headers, READ)
    params = {"name": "delete_watchlist", "arguments": {"slug": "us-sectors"}}
    response = rpc(client, tokens["access_token"], "tools/call", params)
    assert response.status_code == 403
    assert 'error="insufficient_scope"' in response.headers["www-authenticate"]
    assert f'scope="{READ} {WRITE}"' in response.headers["www-authenticate"]

    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.post("/mcp", headers=headers, json=[message]).status_code == 403
    assert "us-sectors" in client.get("/api/init", headers=admin_headers).json()["lists"]


def test_building_a_list(client, admin_headers, token, listings):
    created = call(
        client, token, "create_watchlist",
        name="My Tech", short_name="Tech", category="stocks",
        tickers=[{"symbol": "aapl", "tag": "Hardware"}, {"symbol": "NOPE"}, {"symbol": "DOWN"}],
    )
    assert created["url"] == f"{PUBLIC_URL}/list/tech"
    assert created["added"] == [
        {"symbol": "AAPL", "name": "Apple Inc.", "tag": "HARDWARE", "currency": "USD"}
    ]
    assert {item["symbol"] for item in created["not_added"]} == {"NOPE", "DOWN"}

    added = call(client, token, "add_tickers", slug="tech", tickers=[{"symbol": "AAPL"}, {"symbol": "MSFT"}])
    assert [item["symbol"] for item in added["added"]] == ["MSFT"]
    assert "already" in added["not_added"][0]["reason"]

    changes = [{"symbol": "MSFT", "tag": "Software"}, {"symbol": "AAPL", "name": "Apple"}]
    call(client, token, "update_tickers", slug="tech", changes=changes)
    call(client, token, "update_watchlist", slug="tech", description="Two companies.")
    call(client, token, "set_tag_color", slug="tech", tag="software", color="#3366ff")
    assert call(client, token, "delete_tag", slug="tech", tag="Hardware")["tickers_untagged"] == 1

    stored = client.get("/api/init", headers=admin_headers).json()["lists"]["tech"]
    assert (stored["name"], stored["description"]) == ("My Tech", "Two companies.")
    assert [(item["ticker"], item["name"], item["tag"]) for item in stored["items"]] == [
        ("AAPL", "Apple", ""), ("MSFT", "Microsoft", "SOFTWARE"),
    ]
    assert [(tag["tag"], tag["text"]) for tag in stored["tags"]] == [("SOFTWARE", "#3366ff")]
    assert call(client, token, "get_watchlist", slug="tech")["tickers"][1]["tag"] == "SOFTWARE"

    refused = call(client, token, "remove_tickers", slug="tech", symbols=["AAPL", "SAP.DE"])
    assert "Not in this list: SAP.DE. Nothing was changed." in refused
    assert call(client, token, "remove_tickers", slug="tech", symbols=["AAPL"]) == {"removed": ["AAPL"]}
    assert call(client, token, "delete_watchlist", slug="tech") == {"deleted": "My Tech"}
    slugs = [item["slug"] for item in call(client, token, "list_watchlists")["watchlists"]]
    assert "tech" not in slugs and "us-sectors" in slugs


def test_failures_are_reported_as_tool_errors(client, token, monkeypatch):
    assert "List not found" in call(client, token, "get_watchlist", slug="nope")
    assert "No fields to update" in call(client, token, "update_watchlist", slug="us-sectors")
    assert "currency" in call(client, token, "set_base_currency", currency="XXX")

    monkeypatch.setattr(yahoo, "search_symbols", lambda _query: None)
    assert "Yahoo Finance did not answer" in call(client, token, "search_symbols", query="apple")

    def crash(_query):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(yahoo, "search_symbols", crash)
    assert "secret detail" not in call(client, token, "search_symbols", query="apple")


def test_base_currency(client, admin_headers, token):
    assert call(client, token, "set_base_currency", currency="USD") == {"base_currency": "USD"}
    assert call(client, token, "list_watchlists")["base_currency"] == "USD"


def test_performance_is_ranked_and_paged(client, token, monkeypatch):
    today = datetime.now(UTC).date()
    growth = {"XLK": 1.5, "XLE": 0.8}

    def prices(symbols):
        return {
            symbol: [
                {"date": (today - timedelta(days=days)).isoformat(), "close": close}
                for days, close in ((400, 100.0), (1, 100.0), (0, 100.0 * growth.get(symbol, 1.0)))
            ]
            if symbol != "XLF" else None
            for symbol in symbols
        }

    monkeypatch.setattr(yahoo, "download_prices", lambda symbols: _results(prices(symbols)))
    arguments = {"slug": "us-sectors", "period": "1D", "base_currency": "USD"}
    first = call(client, token, "get_watchlist_performance", **arguments, limit=1)
    assert first["tickers"][0]["symbol"] == "XLK"
    assert first["tickers"][0]["returns"]["1D"] == 50.0
    assert first["next_offset"] == 1
    assert [item["symbol"] for item in first["not_ranked"]] == ["XLF"]
    last = call(client, token, "get_watchlist_performance", **arguments, offset=first["total"] - 1)
    assert last["tickers"][0]["symbol"] == "XLE"
    assert last["next_offset"] is None


def _results(prices):
    return yahoo.PriceDownloadResult(prices)
