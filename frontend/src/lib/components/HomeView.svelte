<script lang="ts">
  import { percent, timestamp } from "../format";
  import { averageTrend, breadth, rank, trendPeriod } from "../market";
  import { deck } from "../stores/deck.svelte";
  import { listPath, stockPath } from "../stores/router.svelte";
  import MarketMap from "./MarketMap.svelte";
  import MoverList from "./MoverList.svelte";
  import Sparkline from "./Sparkline.svelte";
  import Summary from "./Summary.svelte";

  const lists = $derived(
    Object.entries(deck.lists).map(([slug, list]) => {
      const metrics = deck.metrics(slug);
      return {
        slug,
        list,
        metrics,
        stats: breadth(metrics.data?.tickers ?? [], deck.period),
        trend: metrics.data ? averageTrend(metrics.data, deck.period) : [],
      };
    }),
  );

  const groups = $derived(
    lists
      .filter(({ metrics }) => metrics.data)
      .map(({ slug, list, metrics }) => ({
        key: slug,
        label: list.shortName,
        href: listPath(slug),
        tickers: (metrics.data?.tickers ?? []).filter((ticker) => !ticker.problem),
      }))
      .filter(({ tickers }) => tickers.length),
  );

  const ranked = $derived(rank(deck.tickers, deck.period).filter((ticker) => ticker.rank !== null));
  const loaded = $derived(lists.filter(({ metrics }) => metrics.data || metrics.error).length);

  const pricesAt = $derived(
    lists
      .flatMap(({ metrics }) => (metrics.data ? [metrics.data.pricesAt] : []))
      .sort()
      .at(0),
  );
</script>

<svelte:head><title>Overview · Market Deck</title></svelte:head>

<header>
  <h1>Overview</h1>
  <div class="status" role="status">
    {#if deck.ready && loaded < lists.length}
      <span class="loading">Loading prices, list {loaded + 1} of {lists.length}</span>
    {:else if pricesAt}
      Prices as of {timestamp(new Date(pricesAt))}
    {/if}
  </div>
</header>

{#if groups.length}
  <Summary tickers={deck.tickers} />
  <section class="map panel" aria-label="All tickers by {deck.period} return">
    <MarketMap {groups} period={deck.period} currency={deck.baseCurrency} />
  </section>
{/if}

{#if ranked.length}
  <div class="movers">
    <MoverList title="Biggest gains" tickers={ranked.slice(0, 6)} />
    <MoverList title="Biggest losses" tickers={ranked.slice(-6).reverse()} />
  </div>
{/if}

{#if deck.ready && !lists.length}
  <p class="notice">There are no watchlists yet.</p>
{/if}

<div class="lists">
  {#each lists as { slug, list, metrics, stats, trend } (slug)}
    <article class="panel">
      <header>
        <h2><a href={listPath(slug)}>{list.name}</a></h2>
        {#if stats.average !== null}
          <span class={["num average", stats.average < 0 ? "down" : "up"]}>{percent(stats.average, 1)}</span>
        {/if}
      </header>
      <p class="muted">{list.description}</p>
      <div class="chart" title="Average of all tickers, {trendPeriod(deck.period)}">
        <Sparkline values={trend} width={360} height={84} fill />
      </div>
      {#if metrics.error}
        <p class="down">{metrics.error}</p>
      {:else if stats.best && stats.worst}
        <dl>
          <div>
            <dt>Best</dt>
            <dd>
              <a href={stockPath(stats.best.symbol)}>{stats.best.name}</a>
              <span class="num">{percent(stats.best.returns[deck.period].ret, 1)}</span>
            </dd>
          </div>
          <div>
            <dt>Worst</dt>
            <dd>
              <a href={stockPath(stats.worst.symbol)}>{stats.worst.name}</a>
              <span class="num">{percent(stats.worst.returns[deck.period].ret, 1)}</span>
            </dd>
          </div>
        </dl>
      {:else if metrics.data || !list.items.length}
        <p>{list.items.length ? "No prices available." : "This list is empty."}</p>
      {:else}
        <span class="loading">Loading prices</span>
      {/if}
    </article>
  {/each}
</div>

<style>
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 6px 24px;
    margin-bottom: 18px;
  }

  h1 {
    font-size: 30px;
  }

  .status {
    font-size: 13px;
    color: var(--muted);
  }

  .map {
    padding: 18px;
  }

  .movers,
  .lists {
    display: flex;
    flex-wrap: wrap;
    gap: 20px;
    margin-top: 20px;
  }

  .movers > :global(*) {
    flex: 1 1 400px;
  }

  .lists > * {
    flex: 1 1 340px;
  }

  article {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 20px;
  }

  article:hover {
    border-color: var(--line-strong);
  }

  article header {
    flex-wrap: nowrap;
    margin: 0;
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 16px;
  }

  article h2 {
    font-size: 19px;
  }

  /* The whole card opens the list; the links inside stay above it. */
  article h2 a::after {
    content: "";
    position: absolute;
    inset: 0;
  }

  .average {
    font-size: 21px;
    font-weight: 650;
    letter-spacing: -0.03em;
  }

  article p {
    display: -webkit-box;
    overflow: hidden;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    min-height: 3em;
  }

  .chart {
    margin: auto -20px 0;
    min-height: 84px;
  }

  dl {
    display: grid;
    gap: 6px;
    font-size: 13px;
  }

  dl div {
    display: grid;
    grid-template-columns: 48px minmax(0, 1fr);
  }

  dt {
    color: var(--faint);
  }

  dd {
    display: flex;
    justify-content: space-between;
    gap: 12px;
  }

  dd a {
    position: relative;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  dd a:hover {
    color: var(--mint);
  }

  @media (max-width: 760px) {
    .map {
      padding: 12px;
    }
  }
</style>
