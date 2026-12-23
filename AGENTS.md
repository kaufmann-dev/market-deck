# AGENTS.md — Market Deck

Compact notes for AI agents working in this repo.

## Project shape
- **Backend** (`backend/`): packaged FastAPI app (`app/`) on SQLAlchemy 2 + Alembic, PostgreSQL. Layered into thin `api/` routers and `mcp_server/` tools over shared `services/`, `models.py`, `schemas.py`, `security.py`, `config.py` (pydantic-settings), `db.py`, `seed.py`, `migrate.py`.
- **Frontend** (`frontend/`): Svelte 5 + Vite + TypeScript SPA. State in `src/lib/stores/*.svelte.ts` (runes), typed API client in `src/lib/api/`, components in `src/lib/components/`, pure return math in `src/lib/market.ts`, number and date formatting in `src/lib/format.ts`. Built to `frontend/dist/`, which the backend serves (SPA fallback + path-traversal guard in `app/main.py`).
- Deployed as a single container via Coolify/Railpack. `.python-version` = 3.15, `.nvmrc` = 26; keep `packages.node` in `railpack.json` on the same major as `.nvmrc`.

## Local development
Two terminals. Backend (needs PostgreSQL running):
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt   # runtime + pytest/ruff/respx/testcontainers
export DATABASE_URL="postgresql://user:password@localhost:5432/marketdeck"
export MARKETDECK_PUBLIC_URL="http://localhost:5173"
export MARKETDECK_OIDC_ISSUER_URL="https://identity.example.com/application/o/market-deck"
export MARKETDECK_OIDC_CLIENT_ID="market-deck-local"
export MARKETDECK_OIDC_CLIENT_SECRET="set-locally"
export MARKETDECK_OIDC_STATE_SECRET="$(openssl rand -hex 32)"
cd backend && python -m app.migrate && uvicorn app.main:app --reload
```
Frontend (Vite dev server proxies `/api`, `/mcp`, and the OAuth paths → `localhost:8000`):
```bash
cd frontend && npm install && npm run dev
```
Register `http://localhost:5173/api/auth/callback` and `http://localhost:5173/api/auth/logged-out` with the development OIDC client.
For a production-like run, `npm run build`, change `MARKETDECK_PUBLIC_URL` and both registered URLs to `http://localhost:8000`, then open the uvicorn port (8000) directly.

## Agent tooling
- Project-local skills installed under `.agents/skills/`: `svelte-code-writer`, `svelte-core-bestpractices`, and `postgresql-table-design`.
- Project-local MCP configs provide `svelte`, `context7`, and `playwright`. Codex/OpenCode also include a disabled optional `postgres` MCP entry that uses `DATABASE_URL`.
- For Svelte component/module work, use the Svelte MCP server before writing, reviewing, or refactoring Svelte code: call `list-sections`, fetch relevant sections with `get-documentation`, then run `svelte-autofixer` after edits until it has no issues or suggestions.
- For library/framework/API usage, use `context7` for version-specific docs. Prefer official docs and existing repo patterns over generic examples.
- For browser interaction and UI testing, use the Playwright MCP server when explicitly requested or genuinely necessary. Do not use the Playwright CLI as a substitute.

## Environment variables
Required: `DATABASE_URL`, `MARKETDECK_PUBLIC_URL`, `MARKETDECK_OIDC_ISSUER_URL`, `MARKETDECK_OIDC_CLIENT_ID`, `MARKETDECK_OIDC_CLIENT_SECRET`, `MARKETDECK_OIDC_STATE_SECRET` (pydantic-settings raises on startup if missing).
Optional: `MARKETDECK_DB_CONNECT_RETRIES` (30), `MARKETDECK_DB_CONNECT_RETRY_DELAY` (2), `MARKETDECK_PRICE_CACHE_TTL_SECONDS` (3600), `MARKETDECK_STOCK_CHART_CACHE_TTL_SECONDS` (900), `MARKETDECK_FUNDAMENTALS_CACHE_TTL_SECONDS` (21600), `MARKETDECK_NEWS_CACHE_TTL_SECONDS` (900), `MARKETDECK_SEARCH_CACHE_TTL_SECONDS` (3600), `MARKETDECK_STATIC_DIR` (defaults to `frontend/dist`), `PORT` (8000).
`DATABASE_URL` accepts `postgres://` / `postgresql://` and is normalized to `postgresql+psycopg2://` in `config.py`.

`MARKETDECK_PUBLIC_URL` is an origin without a path. It and the issuer URL must use HTTPS except on `localhost`, `127.0.0.1`, or `::1`.

## Auth & API access
- Admins sign in through OIDC Authorization Code + PKCE S256; the provider's access policy is the only admission control. `POST /api/auth/demo-login` starts an anonymous read-only session; write endpoints return `403` for it.
- Sessions are opaque and server-side in the HttpOnly `marketdeck_session` cookie, with a 24-hour sliding idle timeout and a seven-day absolute lifetime. State-changing requests require `Origin` to equal `MARKETDECK_PUBLIC_URL`.
- Keep these access levels when adding routes:

| Access        | Routes                                                                                                                                                             |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Public        | `/api/auth/demo-info` (health check), `/login`, `/callback`, `/demo-login`, `/logged-out`; `/authorize`, `/token`, `/register`, `/revoke`, `/.well-known/oauth-*`  |
| MCP token     | `/mcp`; a session cookie does not count                                                                                                                            |
| Admin or demo | `/api/auth/me`, `/api/auth/logout`, `/api/init`, metrics, search, and stock data                                                                                   |
| Admin only    | Changing settings, lists, tickers, and tags; `DELETE /api/prices/cache` (clears the price cache and failure cooldown); `/api/oauth/*` (consent and connected apps) |

## MCP server
- `/mcp` is a stateless Streamable HTTP endpoint of the `mcp` SDK (2.x), and the app is its OAuth authorization server. Humans sign in through OIDC; `/api/auth/login?return_to=` brings them back, and accepts only the consent page.
- Tools (`app/mcp_server/tools.py`) are thin adapters over `app/services/`. Put rules in the service, raise `ServiceError(status, message)`, and both the web API and the tools report it.
- Declare a tool with `@tool(title, scope, ...)`. Its scope decides who sees it and is enforced on every call; `deck:read` and `deck:write` are described in `scopes.py`.
- Access tokens (15 minutes) and refresh tokens (rotating, 30 days) are random strings of which only hashes are stored. Revoking deletes them, so access ends with the next request.
- Clients register themselves. `_check_redirect_uri` rejects schemes that would run code, because the consent page navigates to the redirect URI.
- Changes made through MCP appear in open pages after a reload.

## Database & migrations
- **Alembic** owns the schema (`backend/alembic/versions/`). `app/migrate.py` runs on startup: upgrades if already Alembic-managed; **stamps `0001` then upgrades** a legacy pre-Alembic DB (detected by an existing `watchlists` table with no `alembic_version`); runs all migrations on a fresh DB.
- New schema change: edit `app/models.py`, then `cd backend && alembic revision --autogenerate -m "..."`, review the generated file, commit it.
- Seeding (`app/seed.py`, runs after migrations in the lifespan): watchlist/ticker/tag data seeds **only when `watchlists` is empty**. Authentication records are never seeded; OIDC identities stay provider-owned and demo sessions are created on demand. Editing `seed_data.py` does not re-seed an existing DB.

## Lists and tickers
- `POST /api/lists/{slug}/tickers` takes only a symbol and an optional tag; name and currency come from Yahoo. Slugs are generated by the server. A tag is created on first use, and deleting it untags its tickers.
- Tags and categories are stored in capitals; show them with `tagLabel`. A tag color is set as one `#rrggbb` value (`PUT /api/lists/{slug}/tags/{tag}`), from which the server derives the stored set.

## Metrics / business logic
- All FX conversion and return math lives server-side in `app/services/metrics.py` (pure functions, injectable `today`). `GET /api/lists/{slug}/metrics?base=CUR` returns, per ticker, the returns for `1D 1W 1M 3M 6M YTD 12M`, twelve calendar months, and a `trend` of closes on the shared `axis` dates. The frontend only ranks, averages, and renders.
- Currencies convert through USD, because Yahoo has long histories against the dollar but not for pairs such as TWD/EUR. Quotes in hundredths (`GBp`, `USX`, `ZAc`, `ILA`) are listed in `MINOR_UNITS`; never uppercase a currency code.
- Never show an unconverted or guessed number: a missing history or exchange rate sets `problem`, and a history shorter than the period gives a null return.
- Prices (`app/services/price_cache.py`) are cached in PostgreSQL per access mode (all admins share one cache, all demo sessions another). Expired rows are kept for 7 days and served when Yahoo fails. Permanently unresolved tickers enter a short in-process cooldown; transient errors do not. `slowapi` limits the metrics, search, and stock endpoints to `120/minute`. Cooldown and rate limits are per-process: run a single instance, or move both to a shared backend.
- Stock data uses `GET /api/search`, `GET /api/stocks/{symbol}`, `/chart`, `/news`, and `/financials`. Chart, search, and news need no authentication; the profile, statistics, analysts, and earnings come from crumb-gated quoteSummary (`app/services/yahoo_auth.py`) and degrade to `fundamentalsAvailable: false`. `/financials` is built by `app/services/statements.py` from the crumb-gated `fundamentals-timeseries` endpoint and is `null` when Yahoo has none.
- Fetch prices from Yahoo's chart endpoint directly, not through `yfinance`, which took about six times as long for a full list. Send only the minimal headers in `yahoo.py`; Yahoo rate-limits requests with full browser headers.
- Yahoo returns fractions where you may expect percentages, and empty blocks for fields it dropped (`TotalRevenue`, `EBITDA`). Check a live response before changing a mapping; the test fixtures only repeat assumptions.
- Stock payloads cache in `yahoo_cache` through `cached_or_fetch` in `app/services/stock_cache.py`, which serves an expired payload when Yahoo fails. This cache is shared by all accounts.
- `app/services/technicals.py` is pure indicator math and always uses the two-year daily series, independent of the chart range.

## Frontend notes
- No manual cache-busting; Vite emits hashed asset filenames.
- Icons are bundled via `@lucide/svelte` (no CDN). Charts are bundled via `lightweight-charts` (no CDN). Fonts are bundled via `@fontsource-variable/inter` and `@fontsource-variable/jetbrains-mono` (no CDN).
- Navigate with plain `<a href>`; a window click handler in `router.svelte.ts` turns internal links into client navigation. Use `router.navigate` only where there is no link.
- `deck.svelte.ts` holds the lists, their metrics, and the shared period and base currency. Everything else that is only fetched uses `resource(url)` from `resource.svelte.ts`.
- Hover texts use `{...tip("…")}` from `tooltip.ts`, shown by the one `Tooltip.svelte`; never use the `title` attribute.
- `src/app.css` holds tokens, base styles, and shared primitives (`.panel`, `.button`, `.segments`, `.input`, `.tag`); everything else is scoped in its component. DESIGN.md is the source of truth for visual rules.
- Return colors come from `returnColor`, dark enough for light text at every step; never write a gain or loss without its sign.
- `public/og.png` (1200×630) is the link preview, a screenshot of the overview as demo. Retake it when the overview changes visibly. Keep screenshots out of the README and the sign-in page.
- The top bar and `main` share `.page`, which keeps their edges aligned.

## Svelte implementation patterns
- Treat this as a Svelte 5 project. Use runes, snippets, and fine-grained reactivity.
- Use `$props()` for component inputs and treat props as changeable.
- Use `$state` only for values that must update the template, a derived value, or an effect. Use `$state.raw` for large objects, API responses, or arrays that are reassigned whole rather than deeply mutated.
- Use `$derived` for computed state. Use `$derived.by` only when the computation needs a multi-line function.
- Avoid `$effect` unless syncing with an external non-Svelte API such as chart/canvas libraries. Prefer event-boundary updates, function bindings, `$derived`, `<svelte:window>`, `<svelte:document>`, or `createSubscriber` where appropriate.
- Use modern Svelte syntax in new code: `onclick={...}`, snippets with `{@render ...}`, `<DynamicComponent>`, `{@attach ...}`, classes with `$state` fields for shared reactive logic, and keyed `{#each}` blocks with stable object identifiers.
- Avoid legacy Svelte syntax in new/refactored code: `export let`, `$$props`, `$$restProps`, `$:` reactive blocks, `<slot>`, `$$slots`, `<svelte:component>`, `<svelte:self>`, `use:action`, `class:` directives, and `on:` event attributes.
- Use CSS custom properties for parent-to-child styling boundaries, and reuse the existing tokens and primitives before adding new visual patterns.

## Verification
```bash
cd backend && ruff check app tests && pytest      # pytest uses a Postgres testcontainer (podman/docker socket) or TEST_DATABASE_URL
cd frontend && npm run check && npm test && npm run build   # svelte-check, node:test, production build
```
Tests need a container runtime for testcontainers; set `TEST_DATABASE_URL` to point at an existing Postgres if none is available.

## Deployment
- `railpack.json`: Railpack detects Python from `requirements.txt`; `packages.node` adds Node for the build step, which runs the frontend build; start runs `app.migrate` then uvicorn.
- Keep sign-in settings, environment variables, and Coolify settings together in the single `## Coolify Deployment` README section. Keep the README short and user-facing; implementation details belong in this file.
- Coolify: port 8000, health check `/api/auth/demo-info`. Migrations run automatically on start. Do not point `DATABASE_URL` at `localhost` inside Coolify — use the internal PostgreSQL service hostname.
