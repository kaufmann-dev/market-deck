"""ORM models for the Alembic-managed production schema."""
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'demo')", name="auth_sessions_role_check"),
        CheckConstraint(
            "(role = 'admin' AND subject IS NOT NULL AND id_token IS NOT NULL) OR "
            "(role = 'demo' AND subject IS NULL AND display_name IS NULL AND id_token IS NULL)",
            name="auth_sessions_identity_check",
        ),
        Index("idx_auth_sessions_last_seen_at", "last_seen_at"),
        Index("idx_auth_sessions_absolute_expires_at", "absolute_expires_at"),
    )

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    subject: Mapped[str | None] = mapped_column(Text)
    display_name: Mapped[str | None] = mapped_column(Text)
    id_token: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    absolute_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


class Watchlist(Base):
    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    short_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False, server_default="Other")
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    currency: Mapped[str] = mapped_column(Text, nullable=False, server_default="USD")
    show_tag: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    tickers: Mapped[list[Ticker]] = relationship(
        back_populates="watchlist",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Ticker.sort_order",
    )
    tags: Mapped[list[WatchlistTag]] = relationship(
        back_populates="watchlist",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="(WatchlistTag.sort_order, WatchlistTag.tag)",
    )


class Ticker(Base):
    __tablename__ = "tickers"
    __table_args__ = (Index("idx_tickers_watchlist_id", "watchlist_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False
    )
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    tag: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    currency: Mapped[str] = mapped_column(Text, nullable=False, server_default="USD")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    watchlist: Mapped[Watchlist] = relationship(back_populates="tickers")


class WatchlistTag(Base):
    __tablename__ = "watchlist_tags"
    __table_args__ = (
        UniqueConstraint("watchlist_id", "tag", name="watchlist_tags_watchlist_id_tag_key"),
        Index("idx_watchlist_tags_watchlist_id", "watchlist_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False
    )
    tag: Mapped[str] = mapped_column(Text, nullable=False)
    bg: Mapped[str] = mapped_column(Text, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    border: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")

    watchlist: Mapped[Watchlist] = relationship(back_populates="tags")


class PriceCache(Base):
    __tablename__ = "price_cache"
    __table_args__ = (Index("idx_price_cache_cached_at", "cached_at"),)

    account_key: Mapped[str] = mapped_column(Text, primary_key=True)
    ticker: Mapped[str] = mapped_column(Text, primary_key=True)
    data: Mapped[list] = mapped_column(JSONB, nullable=False)
    cached_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class YahooCache(Base):
    __tablename__ = "yahoo_cache"
    __table_args__ = (Index("idx_yahoo_cache_cached_at", "cached_at"),)

    cache_key: Mapped[str] = mapped_column(Text, primary_key=True)
    data: Mapped[dict | list] = mapped_column(JSONB, nullable=False)
    cached_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OAuthClient(Base):
    """An MCP client registered through OAuth Dynamic Client Registration. ``client_info``
    holds the SDK's ``OAuthClientInformationFull`` exactly as registered."""

    __tablename__ = "oauth_clients"

    client_id: Mapped[str] = mapped_column(Text, primary_key=True)
    client_info: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OAuthConsent(Base):
    """A signed-in user's approval of an MCP client and the scopes it was granted."""

    __tablename__ = "oauth_consents"

    subject: Mapped[str] = mapped_column(Text, primary_key=True)
    client_id: Mapped[str] = mapped_column(
        Text, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), primary_key=True
    )
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OAuthAuthorizationCode(Base):
    """A single-use authorization code, stored only as a SHA-256 hash."""

    __tablename__ = "oauth_authorization_codes"
    __table_args__ = (Index("idx_oauth_authorization_codes_grant", "subject", "client_id"),)

    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(
        Text, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False
    )
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    code_challenge: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uri: Mapped[str] = mapped_column(Text, nullable=False)
    redirect_uri_provided_explicitly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OAuthRefreshToken(Base):
    """A rotating refresh token, stored only as a SHA-256 hash."""

    __tablename__ = "oauth_refresh_tokens"
    __table_args__ = (
        Index("idx_oauth_refresh_tokens_grant", "subject", "client_id"),
        Index("idx_oauth_refresh_tokens_expires_at", "expires_at"),
    )

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(
        Text, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False
    )
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OAuthAccessToken(Base):
    """A short-lived opaque access token for the MCP resource, stored only as a SHA-256 hash."""

    __tablename__ = "oauth_access_tokens"
    __table_args__ = (
        Index("idx_oauth_access_tokens_grant", "subject", "client_id"),
        Index("idx_oauth_access_tokens_expires_at", "expires_at"),
    )

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(
        Text, ForeignKey("oauth_clients.client_id", ondelete="CASCADE"), nullable=False
    )
    subject: Mapped[str] = mapped_column(Text, nullable=False)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    resource: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token_hash: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("oauth_refresh_tokens.token_hash", ondelete="CASCADE"), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
