"""What a connected app may be allowed to do. Each tool declares the one it needs."""

READ = "deck:read"
WRITE = "deck:write"
OFFLINE_ACCESS = "offline_access"

SCOPE_DESCRIPTIONS = {
    READ: "See your watchlists, their returns, and stock data",
    WRITE: "Create, change, and delete watchlists, tickers, and tags, and set the base currency",
    OFFLINE_ACCESS: "Stay connected without asking you to sign in again",
}
SUPPORTED_SCOPES = list(SCOPE_DESCRIPTIONS)
