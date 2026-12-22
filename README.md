# Market Deck

[Features](#features) · [Access](#access) · [Coolify Deployment](#coolify-deployment) ·
[Troubleshooting](#troubleshooting) · [Development](#development)

A dashboard for watchlists of stocks, funds, and commodities: every price and return in one
currency, plus a detail page for every ticker. Market data comes from Yahoo Finance.

![Overview with a map of all tickers, colored by return](frontend/public/preview.png)

## Features

| Feature     | What you get                                                               |
| ----------- | -------------------------------------------------------------------------- |
| Market map  | Every ticker as a colored tile, best to worst, grouped by list or tag      |
| Rankings    | Returns from 1 day to 12 months side by side; click a period to rank by it |
| Performance | The leaders of a list charted against its average                          |
| Heatmap     | Returns per calendar month                                                 |
| Currencies  | Everything converted into one of eight base currencies                     |
| Stock pages | Chart, momentum, analyst targets, earnings, financial statements, and news |
| Search      | `Ctrl`/`⌘` `K` or `/` finds your lists and tickers, and any Yahoo symbol   |
| Sharing     | Every list and stock has its own link, such as `/stock/AAPL`               |

## Access

| Sign-in           | What you can do                                                               |
| ----------------- | ----------------------------------------------------------------------------- |
| **Open the demo** | Look at everything; no account needed                                         |
| **Admin sign-in** | Also edit lists, tickers, and tags, set the base currency, and refresh prices |

Sessions end after 24 hours without activity, and after 7 days at the latest.

## Coolify Deployment

Create a PostgreSQL resource, an OIDC client, and an application in the same Coolify project. The
first start creates the tables and adds sample watchlists; later deploys keep your data.

| Setting                  | Value                  |
| ------------------------ | ---------------------- |
| Build Pack               | Railpack               |
| Base Directory           | `/`                    |
| Static site              | Off                    |
| Ports Exposes            | `8000`                 |
| Start Command            | Leave blank            |
| Health Check Path        | `/api/auth/demo-info`  |
| Replicas                 | `1`                    |
| OIDC Public Client       | Off                    |
| OIDC Callback URL        | `/api/auth/callback`   |
| OIDC Logout Callback URL | `/api/auth/logged-out` |

Variables are needed at runtime only. Everyone your identity provider lets in becomes an admin.

| Variable                                    | Required | Purpose                                                  |
| ------------------------------------------- | -------- | -------------------------------------------------------- |
| `DATABASE_URL`                              | Yes      | Internal URL of the PostgreSQL resource, not `localhost` |
| `MARKETDECK_PUBLIC_URL`                     | Yes      | Public HTTPS address without a path                      |
| `MARKETDECK_OIDC_ISSUER_URL`                | Yes      | Issuer URL of the identity provider (HTTPS)              |
| `MARKETDECK_OIDC_CLIENT_ID`                 | Yes      | Client ID                                                |
| `MARKETDECK_OIDC_CLIENT_SECRET`             | Yes      | Client secret                                            |
| `MARKETDECK_OIDC_STATE_SECRET`              | Yes      | At least 32 characters (`openssl rand -hex 32`)          |
| `MARKETDECK_PRICE_CACHE_TTL_SECONDS`        | No       | Price cache (default `3600`)                             |
| `MARKETDECK_STOCK_CHART_CACHE_TTL_SECONDS`  | No       | Chart cache (default `900`)                              |
| `MARKETDECK_FUNDAMENTALS_CACHE_TTL_SECONDS` | No       | Fundamentals cache (default `21600`)                     |
| `MARKETDECK_NEWS_CACHE_TTL_SECONDS`         | No       | News cache (default `900`)                               |
| `MARKETDECK_SEARCH_CACHE_TTL_SECONDS`       | No       | Search cache (default `3600`)                            |
| `MARKETDECK_DB_CONNECT_RETRIES`             | No       | Database connection attempts at startup (default `30`)   |
| `MARKETDECK_DB_CONNECT_RETRY_DELAY`         | No       | Seconds between attempts (default `2`)                   |
| `MARKETDECK_STATIC_DIR`                     | No       | Built frontend (default `frontend/dist`)                 |
| `PORT`                                      | No       | Set by Coolify (default `8000`)                          |

## Troubleshooting

| Problem                  | Fix                                                                                     |
| ------------------------ | --------------------------------------------------------------------------------------- |
| App restarts or exits    | Check the logs for missing variables or database errors                                 |
| Cannot reach PostgreSQL  | Use the internal URL and the same Coolify project; check that the database is running   |
| Health check fails       | It also tests the database, so check the app logs first                                 |
| Sign-in fails            | The callback URL must match `MARKETDECK_PUBLIC_URL` exactly; check client ID and secret |
| Logout fails             | Register the logout callback; the provider needs an `end_session_endpoint`              |
| Fundamentals are missing | Yahoo refused the request; charts and news still work                                   |

## Development

Local setup, checks, API, and architecture are in [AGENTS.md](AGENTS.md).
