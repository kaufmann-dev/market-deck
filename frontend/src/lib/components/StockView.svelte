<script lang="ts">
  import { ChevronDown, Plus } from "@lucide/svelte";
  import { postJson } from "../api/client";
  import type { StockOverview } from "../api/types";
  import { compact, money, percent, timestamp } from "../format";
  import { auth } from "../stores/auth.svelte";
  import { deck } from "../stores/deck.svelte";
  import { resource } from "../stores/resource.svelte";
  import { listPath } from "../stores/router.svelte";
  import Financials from "./Financials.svelte";
  import News from "./News.svelte";
  import NotFoundView from "./NotFoundView.svelte";
  import RangeBar from "./RangeBar.svelte";
  import StockChart from "./StockChart.svelte";
  import StockSignals from "./StockSignals.svelte";

  let { symbol }: { symbol: string } = $props();

  const stock = $derived(resource<StockOverview>(`/api/stocks/${encodeURIComponent(symbol)}`));
  const quote = $derived(stock.data?.quote);
  const profile = $derived(stock.data?.profile);
  const memberships = $derived(deck.listsWith(symbol));
  const otherLists = $derived(
    Object.entries(deck.lists).filter(([slug]) => !memberships.some(([member]) => member === slug)),
  );

  let adding = $state(false);
  let addError = $state("");

  async function addTo(event: Event) {
    const select = event.currentTarget as HTMLSelectElement;
    const slug = select.value;
    adding = true;
    addError = "";
    try {
      await postJson(`/api/lists/${encodeURIComponent(slug)}/tickers`, { symbol });
      await deck.reload(slug);
    } catch (error) {
      addError = error instanceof Error ? error.message : String(error);
    } finally {
      adding = false;
      select.value = "";
    }
  }
</script>

<svelte:head>
  <title>{quote ? `${quote.name} ${money(quote.price, quote.currency)}` : symbol} · Market Deck</title>
</svelte:head>

{#if quote && stock.data}
  <header>
    <div class="who">
      <h1>{quote.name}</h1>
      <p class="muted">
        {[quote.symbol, quote.exchange, profile?.sector, profile?.industry].filter(Boolean).join(" · ")}
      </p>
      <div class="lists">
        {#each memberships as [slug, list] (slug)}
          <a href={listPath(slug)}>{list.shortName}</a>
        {/each}
        {#if auth.isAdmin && otherLists.length}
          <label>
            <Plus class="icon" aria-hidden="true" />
            <span class="sr-only">Add to a list</span>
            <select onchange={addTo} disabled={adding}>
              <option value="">{adding ? "Adding…" : "Add to list"}</option>
              {#each otherLists as [slug, list] (slug)}
                <option value={slug}>{list.shortName}</option>
              {/each}
            </select>
            <ChevronDown class="icon" aria-hidden="true" />
          </label>
        {/if}
      </div>
      {#if addError}<p class="down" role="alert">{addError}</p>{/if}
    </div>

    <div class="price">
      <span class="figure">{money(quote.price, quote.currency)}</span>
      <span class={["num change", quote.dayChange < 0 ? "down" : "up"]}>
        {quote.dayChange < 0 ? "−" : "+"}{money(Math.abs(quote.dayChange), quote.currency)}
        ({percent(quote.dayChangePercent)}) today
      </span>
      {#if quote.time}
        <span class="muted when">{timestamp(new Date(quote.time * 1000))}, may be delayed</span>
      {/if}
    </div>

    <dl>
      {#if quote.fiftyTwoWeekLow !== null && quote.fiftyTwoWeekHigh !== null}
        <div class="year">
          <dt class="label">52-week range</dt>
          <dd>
            <RangeBar
              low={quote.fiftyTwoWeekLow}
              high={quote.fiftyTwoWeekHigh}
              value={quote.price}
              format={(value) => money(value, quote.currency)}
              label="Price in the 52-week range"
            />
          </dd>
        </div>
      {/if}
      <div>
        <dt class="label">Open</dt>
        <dd class="num">{money(quote.open, quote.currency)}</dd>
      </div>
      <div>
        <dt class="label">Previous close</dt>
        <dd class="num">{money(quote.previousClose, quote.currency)}</dd>
      </div>
      <div>
        <dt class="label">Day range</dt>
        <dd class="num">{money(quote.dayLow, quote.currency)} – {money(quote.dayHigh, quote.currency)}</dd>
      </div>
      {#if quote.marketCap}
        <div>
          <dt class="label">Market cap</dt>
          <dd class="num">{compact(quote.marketCap, quote.marketCapCurrency)}</dd>
        </div>
      {/if}
    </dl>
  </header>

  <div class="stack">
    <StockChart {symbol} {quote} />
    {#if !stock.data.fundamentalsAvailable}
      <p class="notice">Yahoo Finance did not return company figures, so only price data is shown.</p>
    {/if}
    <StockSignals stock={stock.data} />
    <Financials {symbol} />
    {#if profile?.summary}
      <section class="panel about">
        <h2 class="section-title">About {quote.name}</h2>
        <p>{profile.summary}</p>
        <p class="muted">
          {[profile.country, profile.employees && `${profile.employees.toLocaleString("en-US")} employees`]
            .filter(Boolean)
            .join(" · ")}
          {#if profile.website?.startsWith("http")}
            <a href={profile.website} target="_blank" rel="noopener noreferrer">
              {new URL(profile.website).hostname.replace("www.", "")}
            </a>
          {/if}
        </p>
      </section>
    {/if}
    <News {symbol} />
  </div>
{:else if stock.error?.notFound}
  <NotFoundView
    title="No prices for {symbol}"
    message="Yahoo Finance does not know this symbol. Search for the company name instead; symbols outside the U.S. have a suffix, such as SAP.DE."
  />
{:else if stock.error}
  <div class="notice" role="alert">
    {symbol} could not be loaded: {stock.error.message}
    <button class="button" onclick={stock.load}>Try again</button>
  </div>
{:else}
  <div class="waiting loading">Loading {symbol}</div>
{/if}

<style>
  header {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 20px 40px;
    margin-bottom: 24px;
  }

  .who p {
    margin-top: 8px;
  }

  .lists {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 14px;
    font-size: 12.5px;
  }

  .lists a,
  .lists label {
    display: flex;
    align-items: center;
    gap: 4px;
    min-height: 28px;
    padding: 0 10px;
    border: 1px solid var(--line-strong);
  }

  .lists a:hover,
  .lists label:hover {
    border-color: var(--teal);
    background: var(--hover);
  }

  .lists label:focus-within {
    outline: 2px solid var(--mint);
    outline-offset: 2px;
  }

  .lists label {
    position: relative;
  }

  /* As wide as "Add to list", not as the longest list name. */
  .lists select {
    width: 88px;
    margin-right: -20px;
    padding-right: 20px;
    appearance: none;
    background: transparent;
    border: 0;
    outline: 0;
    cursor: pointer;
  }

  .lists label > :global(.icon) {
    pointer-events: none;
  }

  .lists option {
    background: var(--panel-raised);
  }

  .price {
    display: grid;
    justify-items: end;
    align-content: start;
    gap: 6px;
  }

  .figure {
    font-size: clamp(34px, 3.4vw, 46px);
    font-weight: 700;
    line-height: 0.95;
    letter-spacing: -0.045em;
  }

  .change {
    font-size: 17px;
    font-weight: 600;
  }

  .when {
    font-size: 12px;
  }

  dl {
    grid-column: 1 / -1;
    display: flex;
    flex-wrap: wrap;
    gap: 18px 44px;
    padding-top: 18px;
    border-top: 1px solid var(--line);
  }

  dd {
    margin-top: 4px;
    font-size: 15px;
  }

  .year {
    flex: 1 1 280px;
    max-width: 440px;
  }

  .stack {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 20px;
  }

  .about {
    display: grid;
    gap: 14px;
    padding: 20px;
  }

  .about p {
    columns: 2 60ch;
    column-gap: 48px;
    color: #c3d2d1;
    line-height: 1.65;
  }

  .about a {
    margin-left: 12px;
    color: var(--mint);
    text-decoration: underline;
    text-underline-offset: 3px;
  }

  .waiting {
    min-height: 50svh;
    justify-content: center;
  }

  @media (max-width: 760px) {
    header {
      grid-template-columns: minmax(0, 1fr);
    }

    .price {
      justify-items: start;
    }

    dl {
      gap: 16px 28px;
    }

    .year {
      flex-basis: 100%;
    }
  }
</style>
