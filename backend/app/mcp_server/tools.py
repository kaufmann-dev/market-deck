"""The MCP tools: thin adapters over the services behind the web interface.

`TOOLS` and `TOOL_SCOPES` are filled by the `tool` decorator, so a tool cannot exist
without a scope.
"""
import logging
from collections.abc import Callable
from functools import wraps
from typing import Annotated, Any, Literal

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.tools import Tool
from mcp.types import ToolAnnotations
from pydantic import Field

from ..config import get_settings
from ..db import session_factory
from ..models import Watchlist
from ..schemas import (
    CurrentUser,
    HexColor,
    Name,
    Symbol,
    TickerCreate,
    TickerUpdate,
    WatchlistCreate,
    WatchlistUpdate,
)
from ..services import lists, price_cache, stocks
from ..services.errors import ServiceError
from ..services.list_metrics import list_metrics
from ..services.settings import BASE_CURRENCY, get_base_currency, save_setting
from .scopes import READ, WRITE

logger = logging.getLogger(__name__)

TOOLS: list[Tool] = []
TOOL_SCOPES: dict[str, str] = {}

MAX_TICKERS = 50

Slug = Annotated[str, Field(description="The list's slug from list_watchlists, such as us-sectors")]
Period = Literal["1D", "1W", "1M", "3M", "6M", "YTD", "12M"]
Currency = Literal["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "CNY"]
Category = Annotated[str, Field(description="Heading in the navigation, such as ETFs or Stocks")]
ShortName = Annotated[Name, Field(description="Label in the navigation; keep it under 20 characters")]
ShowTag = Annotated[bool, Field(description="Whether the page groups and filters the tickers by tag")]
NewTickers = Annotated[list[TickerCreate], Field(max_length=MAX_TICKERS)]


class TickerChange(TickerUpdate):
    symbol: Symbol
    tag: str | None = Field(default=None, description="New tag; an empty string removes it")


def tool(
    title: str,
    scope: str,
    *,
    destructive: bool = False,
    idempotent: bool = True,
    open_world: bool = False,
) -> Callable:
    """Register a function as a tool, and turn failures the caller can act on into tool errors."""

    def register(fn: Callable) -> Callable:
        @wraps(fn)
        def call(*args, **kwargs):
            if scope == WRITE and (token := get_access_token()):
                logger.info("mcp write tool=%s client=%s", fn.__name__, token.client_id)
            try:
                return fn(*args, **kwargs)
            except ServiceError as error:
                raise ToolError(error.message) from None

        TOOL_SCOPES[fn.__name__] = scope
        TOOLS.append(
            Tool.from_function(
                call,
                title=title,
                annotations=ToolAnnotations(
                    read_only_hint=scope == READ,
                    destructive_hint=destructive,
                    idempotent_hint=idempotent,
                    open_world_hint=open_world,
                ),
                structured_output=False,
            )
        )
        return fn

    return register


def _summary(watchlist: Watchlist) -> dict[str, Any]:
    return {
        "slug": watchlist.slug,
        "name": watchlist.name,
        "short_name": watchlist.short_name,
        "category": watchlist.category,
        "description": watchlist.description,
        "show_tag": watchlist.show_tag,
        "url": f"{get_settings().public_url}/list/{watchlist.slug}",
    }


def _add(session, slug: str, tickers: list[TickerCreate]) -> dict[str, Any]:
    added, failed = lists.add_tickers(session, slug, tickers)
    return {
        "added": [
            {"symbol": t.symbol, "name": t.name, "tag": t.tag, "currency": t.currency} for t in added
        ],
        "not_added": [{"symbol": symbol, "reason": error.message} for symbol, error in failed.items()],
    }


@tool("List watchlists", READ)
def list_watchlists() -> dict[str, Any]:
    """All watchlists with their slug, texts, tags, and number of tickers, and the site's base
    currency. Start here."""
    with session_factory()() as session:
        return {
            "base_currency": get_base_currency(session),
            "watchlists": [
                {
                    **_summary(watchlist),
                    "ticker_count": len(watchlist.tickers),
                    "tags": [tag.tag for tag in watchlist.tags],
                }
                for watchlist in lists.all_watchlists(session)
            ],
        }


@tool("Get a watchlist", READ)
def get_watchlist(slug: Slug) -> dict[str, Any]:
    """One watchlist with all its tickers and tags, without prices."""
    with session_factory()() as session:
        watchlist = lists.get_watchlist(session, slug)
        return {
            **_summary(watchlist),
            "tags": [{"tag": tag.tag, "color": tag.text} for tag in watchlist.tags],
            "tickers": [
                {"symbol": t.symbol, "name": t.name, "tag": t.tag, "currency": t.currency}
                for t in watchlist.tickers
            ],
        }


@tool("Get the returns of a watchlist", READ, open_world=True)
def get_watchlist_performance(
    slug: Slug,
    period: Annotated[Period, Field(description="The period to rank by")] = "3M",
    base_currency: Annotated[
        Currency | None, Field(description="Defaults to the site's base currency")
    ] = None,
    limit: Annotated[int, Field(ge=1, le=100)] = 25,
    offset: Annotated[int, Field(ge=0)] = 0,
) -> dict[str, Any]:
    """The tickers of a watchlist ranked by return, best first, with their price and their returns
    for every period. Prices and returns are converted into the base currency; returns are in
    percent. A null return means that the price history is too short. `not_ranked` names tickers
    without usable prices."""
    account_key = price_cache.account_cache_key(CurrentUser(role="admin"))
    with session_factory()() as session:
        metrics = list_metrics(session, account_key, slug, base_currency)

    rows = [
        {
            "symbol": t["symbol"],
            "name": t["name"],
            "tag": t["tag"],
            "price": t["currentPrice"],
            "returns": {name: value["ret"] if value else None for name, value in t["returns"].items()},
        }
        for t in metrics["tickers"]
        if not t["problem"]
    ]
    known = [row["returns"][period] for row in rows if row["returns"][period] is not None]
    rows.sort(key=lambda row: (row["returns"][period] is None, -(row["returns"][period] or 0)))
    end = offset + limit
    return {
        "base_currency": metrics["baseCurrency"],
        "prices_at": metrics["pricesAt"],
        "ranked_by": period,
        "average_return": round(sum(known) / len(known), 2) if known else None,
        "total": len(rows),
        "tickers": rows[offset:end],
        "next_offset": end if end < len(rows) else None,
        "not_ranked": [
            {"symbol": t["symbol"], "reason": t["problem"]} for t in metrics["tickers"] if t["problem"]
        ],
    }


@tool("Search symbols", READ, open_world=True)
def search_symbols(
    query: Annotated[str, Field(min_length=1, max_length=80, description="Company name or symbol")],
) -> dict[str, Any]:
    """Find Yahoo Finance symbols of stocks, funds, futures, currencies, and indexes. Symbols
    outside the U.S. have a suffix, such as SAP.DE; check the exchange before adding one."""
    with session_factory()() as session:
        return stocks.search(session, query)


@tool("Get a stock", READ, open_world=True)
def get_stock(symbol: Symbol) -> dict[str, Any]:
    """Price, company profile, key figures, analyst targets, earnings, and momentum of one symbol,
    in its own currency. It need not be in a watchlist. Figures under `quote` and `technicals` are
    in percent where named so; margins, growth, and the dividend yield are fractions."""
    with session_factory()() as session:
        return stocks.overview(session, symbol)


@tool("Create a watchlist", WRITE, idempotent=False, open_world=True)
def create_watchlist(
    name: Annotated[Name, Field(description="Title of the list's page")],
    short_name: ShortName,
    category: Category = "Other",
    description: Annotated[str, Field(description="One sentence below the title")] = "",
    show_tag: ShowTag = True,
    tickers: NewTickers | None = None,
) -> dict[str, Any]:
    """Create a watchlist, with up to 50 tickers at once. Check `not_added` in the result."""
    with session_factory()() as session:
        body = WatchlistCreate(
            name=name, short_name=short_name, category=category, description=description, show_tag=show_tag
        )
        watchlist = lists.create_list(session, body)
        return {**_summary(watchlist), **_add(session, watchlist.slug, tickers or [])}


@tool("Edit a watchlist", WRITE)
def update_watchlist(
    slug: Slug,
    name: Name | None = None,
    short_name: ShortName | None = None,
    category: Category | None = None,
    description: str | None = None,
    show_tag: ShowTag | None = None,
) -> dict[str, Any]:
    """Change the texts or the grouping of a watchlist. Fields left out stay as they are, and so
    does the slug."""
    with session_factory()() as session:
        body = WatchlistUpdate(
            name=name, short_name=short_name, category=category, description=description, show_tag=show_tag
        )
        return _summary(lists.update_list(session, slug, body))


@tool("Delete a watchlist", WRITE, destructive=True)
def delete_watchlist(slug: Slug) -> dict[str, Any]:
    """Delete a watchlist with its tickers and tags. This cannot be undone, so ask the user first
    unless they named the list to delete."""
    with session_factory()() as session:
        return {"deleted": lists.delete_list(session, slug).name}


@tool("Add tickers", WRITE, open_world=True)
def add_tickers(slug: Slug, tickers: NewTickers) -> dict[str, Any]:
    """Add up to 50 symbols to a watchlist. Name and currency come from Yahoo Finance. Symbols that
    are unknown or already in the list are skipped and named in `not_added`."""
    with session_factory()() as session:
        return _add(session, slug, tickers)


@tool("Edit tickers", WRITE)
def update_tickers(
    slug: Slug, changes: Annotated[list[TickerChange], Field(min_length=1)]
) -> dict[str, Any]:
    """Rename or retag tickers of a watchlist. A new tag is created on first use. If one symbol is
    not in the list, nothing is changed."""
    with session_factory()() as session:
        found = lists.find_tickers(session, slug, [change.symbol for change in changes])
        lists.update_tickers(
            session, [(found[lists.normalize_symbol(change.symbol)], change) for change in changes]
        )
        return {
            "updated": [{"symbol": t.symbol, "name": t.name, "tag": t.tag} for t in found.values()]
        }


@tool("Remove tickers", WRITE, destructive=True)
def remove_tickers(
    slug: Slug, symbols: Annotated[list[Symbol], Field(min_length=1)]
) -> dict[str, Any]:
    """Remove tickers from a watchlist. If one symbol is not in the list, nothing is removed."""
    with session_factory()() as session:
        found = lists.find_tickers(session, slug, symbols)
        lists.delete_tickers(session, found.values())
        return {"removed": list(found)}


@tool("Set a tag's color", WRITE)
def set_tag_color(
    slug: Slug,
    tag: str,
    color: Annotated[HexColor, Field(description="#rrggbb; bright enough for a dark background")],
) -> dict[str, Any]:
    """Change the color of a tag in one watchlist."""
    with session_factory()() as session:
        lists.set_tag_color(session, slug, tag, color)
        return {"tag": lists.normalize_tag(tag), "color": color}


@tool("Delete a tag", WRITE, destructive=True)
def delete_tag(slug: Slug, tag: str) -> dict[str, Any]:
    """Delete a tag from a watchlist. Its tickers stay in the list without a tag."""
    with session_factory()() as session:
        untagged = lists.delete_tag(session, slug, tag)
        return {"deleted": lists.normalize_tag(tag), "tickers_untagged": untagged}


@tool("Set the base currency", WRITE)
def set_base_currency(currency: Currency) -> dict[str, Any]:
    """Set the currency that all prices and returns on the site are converted into, for everyone."""
    with session_factory()() as session:
        save_setting(session, BASE_CURRENCY, currency)
        return {"base_currency": currency}
