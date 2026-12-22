"""Give the seeded Global 99 list company names and sectors.

It was seeded with U.S. companies named after their symbol, one shared GLOBAL tag, and
Roche's delisted symbol ROG.SW. Rows edited since then are left alone. Startup creates
the missing sector tags with their default colors.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-22
"""
import sqlalchemy as sa

from alembic import op
from app.seed_data import SEED_TICKERS, SEED_WATCHLISTS

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

OLD_DESCRIPTIONS = {
    "us-sectors": "S&P 500 sector ETF data with price, return, and tag views.",
    "eu-sectors": "European STOXX 600 supersector ETF data with price, return, and tag views.",
    "country-etfs": "iShares MSCI country ETF data with price, return, and region tags.",
    "commodities": "Commodity ETF, ETC, and futures-linked data with price, return, and tag views.",
    "global-99": "Global equity data with price, return, and tag views.",
}
NEW_DESCRIPTIONS = {seed["slug"]: seed["description"] for seed in SEED_WATCHLISTS}
GLOBAL_99 = "watchlist_id = (SELECT id FROM watchlists WHERE slug = 'global-99')"


def _run(sql: str, **params) -> None:
    op.get_bind().execute(sa.text(sql), params)


def _replace_descriptions(old: dict[str, str], new: dict[str, str]) -> None:
    for slug, description in old.items():
        _run(
            "UPDATE watchlists SET description = :new WHERE slug = :slug AND description = :old",
            slug=slug, old=description, new=new[slug],
        )


def upgrade() -> None:
    _replace_descriptions(OLD_DESCRIPTIONS, NEW_DESCRIPTIONS)
    _run(f"UPDATE tickers SET symbol = 'ROP.SW' WHERE {GLOBAL_99} AND symbol = 'ROG.SW'")
    for symbol, name, tag, _currency in SEED_TICKERS["global-99"]:
        _run(
            f"UPDATE tickers SET tag = :tag WHERE {GLOBAL_99} AND symbol = :symbol AND tag = 'GLOBAL'",
            symbol=symbol, tag=tag.upper(),
        )
        _run(
            f"UPDATE tickers SET name = :name WHERE {GLOBAL_99} AND symbol = :symbol AND name = :symbol",
            symbol=symbol, name=name,
        )
    _run(
        f"DELETE FROM watchlist_tags WHERE {GLOBAL_99} AND tag = 'GLOBAL' "
        f"AND NOT EXISTS (SELECT 1 FROM tickers WHERE {GLOBAL_99} AND tag = 'GLOBAL')"
    )


def downgrade() -> None:
    _replace_descriptions(NEW_DESCRIPTIONS, OLD_DESCRIPTIONS)
    for symbol, name, tag, _currency in SEED_TICKERS["global-99"]:
        _run(
            f"UPDATE tickers SET tag = 'GLOBAL' WHERE {GLOBAL_99} AND symbol = :symbol AND tag = :tag",
            symbol=symbol, tag=tag.upper(),
        )
        if "." in symbol or symbol == "BRK-A":
            continue  # these had a name from the start
        _run(
            f"UPDATE tickers SET name = symbol WHERE {GLOBAL_99} AND symbol = :symbol AND name = :name",
            symbol=symbol, name=name,
        )
    _run(f"UPDATE tickers SET symbol = 'ROG.SW' WHERE {GLOBAL_99} AND symbol = 'ROP.SW'")
