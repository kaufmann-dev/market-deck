import pytest

from app.services import yahoo

COLOR = {"color": "#3366ff"}


@pytest.fixture
def tagged_list(client, admin_headers, monkeypatch):
    """A list whose only ticker is tagged TECH."""
    monkeypatch.setattr(yahoo, "lookup_symbol", lambda symbol: {"name": symbol, "currency": "USD"})
    client.post(
        "/api/lists", headers=admin_headers, json={"name": "Tag List", "short_name": "Tag List"}
    )
    client.post(
        "/api/lists/tag-list/tickers", headers=admin_headers, json={"symbol": "AAPL", "tag": "TECH"}
    )

    return lambda: client.get("/api/init", headers=admin_headers).json()["lists"]["tag-list"]


def test_update_tag_colors(client, admin_headers, tagged_list):
    response = client.put("/api/lists/tag-list/tags/tech", headers=admin_headers, json=COLOR)
    assert response.status_code == 200
    assert tagged_list()["tags"] == [
        {"tag": "TECH", "bg": "rgba(51, 102, 255, 0.1)", "text": "#3366ff",
         "border": "rgba(51, 102, 255, 0.3)", "sortOrder": 0}
    ]
    path = "/api/lists/tag-list/tags/tech"
    assert client.put(path, headers=admin_headers, json={"color": "red"}).status_code == 422


def test_delete_tag_leaves_its_tickers_untagged(client, admin_headers, tagged_list):
    assert client.delete("/api/lists/tag-list/tags/TECH", headers=admin_headers).status_code == 200
    assert tagged_list()["tags"] == []
    assert [item["tag"] for item in tagged_list()["items"]] == [""]


def test_missing_tag(client, admin_headers, tagged_list):
    path = "/api/lists/tag-list/tags/NOPE"
    assert client.put(path, headers=admin_headers, json=COLOR).status_code == 404
    assert client.delete(path, headers=admin_headers).status_code == 404


def test_tag_writes_forbidden_for_demo(client, demo_headers):
    path = "/api/lists/us-sectors/tags/CYCLICAL"
    assert client.put(path, headers=demo_headers, json=COLOR).status_code == 403
    assert client.delete(path, headers=demo_headers).status_code == 403
