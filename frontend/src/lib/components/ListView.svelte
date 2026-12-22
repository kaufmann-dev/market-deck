<script lang="ts">
  import { RefreshCw, Settings2 } from "@lucide/svelte";
  import { tagColor } from "../color";
  import { percent, tagLabel, timestamp } from "../format";
  import { rank, returnOf } from "../market";
  import { auth } from "../stores/auth.svelte";
  import { deck } from "../stores/deck.svelte";
  import { stockPath } from "../stores/router.svelte";
  import Heatmap from "./Heatmap.svelte";
  import ListEditor from "./ListEditor.svelte";
  import MarketMap from "./MarketMap.svelte";
  import PerformanceChart from "./PerformanceChart.svelte";
  import RankingsTable from "./RankingsTable.svelte";
  import Summary from "./Summary.svelte";

  let { slug }: { slug: string } = $props();

  const VIEWS = { rankings: "Rankings", map: "Map", performance: "Performance", heatmap: "Monthly heatmap" };

  let view = $state<keyof typeof VIEWS>("rankings");
  let tag = $state<string | null>(null);
  let editing = $state(false);
  let refreshError = $state("");

  const list = $derived(deck.lists[slug]);
  const metrics = $derived(deck.metrics(slug));
  const all = $derived(metrics.data?.tickers ?? []);

  /** Tags in use, in the list's own order. */
  const tags = $derived.by(() => {
    if (!list.showTag) return [];
    const used = new Set(list.items.map((item) => item.tag).filter(Boolean));
    const order = (name: string) => list.tags.find((item) => item.tag === name)?.sortOrder ?? 999;
    return [...used].sort((a, b) => order(a) - order(b));
  });

  const activeTag = $derived(tag && tags.includes(tag) ? tag : null);
  const shown = $derived(activeTag ? all.filter((ticker) => ticker.tag === activeTag) : all);
  const ranked = $derived(rank(shown, deck.period));
  const podium = $derived(ranked.filter((ticker) => ticker.rank).slice(0, deck.topN));
  const problems = $derived(shown.filter((ticker) => ticker.problem));

  const groups = $derived.by(() => {
    const usable = shown.filter((ticker) => !ticker.problem);
    const split = activeTag ? [activeTag] : tags;
    const byTag = split.map((name) => ({
      key: name,
      label: tagLabel(name),
      tickers: usable.filter((ticker) => ticker.tag === name),
    }));
    const rest = usable.filter((ticker) => !split.includes(ticker.tag));
    return [...byTag, { key: "", label: "", tickers: rest }].filter((group) => group.tickers.length);
  });

  async function refresh() {
    refreshError = "";
    try {
      await deck.refreshPrices();
    } catch (error) {
      refreshError = `Prices not refreshed: ${error instanceof Error ? error.message : error}`;
    }
  }
</script>

<svelte:head><title>{list.name} · Market Deck</title></svelte:head>

<header class="top">
  <div>
    <h1>{list.name}</h1>
    <p class="muted">{list.description}</p>
  </div>
  {#if auth.isAdmin}
    <div class="actions">
      <button class="button" onclick={refresh} disabled={metrics.loading}>
        <RefreshCw class="icon" aria-hidden="true" /> Refresh prices
      </button>
      <button class="button" onclick={() => (editing = true)}>
        <Settings2 class="icon" aria-hidden="true" /> Edit list
      </button>
    </div>
  {/if}
</header>

{#if refreshError}<p class="notice" role="alert">{refreshError}</p>{/if}

{#if metrics.error}
  <div class="notice" role="alert">
    Prices could not be loaded: {metrics.error}
    <button class="button" onclick={() => deck.load(slug, { force: true })}>Try again</button>
  </div>
{/if}

{#if !list.items.length}
  <p class="notice">
    This list is empty.{auth.isAdmin ? " Choose “Edit list” to add its first ticker." : ""}
  </p>
{:else}
  {#if metrics.data}
    <Summary tickers={shown} />
  {:else if !metrics.error}
    <span class="loading">Loading {list.items.length} price histories</span>
  {/if}

  {#if tags.length > 1}
    <div class="tags" role="group" aria-label="Filter by tag">
      <button aria-pressed={!activeTag} onclick={() => (tag = null)}>
        All <span class="num">{list.items.length}</span>
      </button>
      {#each tags as name (name)}
        <button aria-pressed={activeTag === name} onclick={() => (tag = activeTag === name ? null : name)}>
          <span class="tag" style:--tag={tagColor(list, name)}>{tagLabel(name)}</span>
          <span class="num">{list.items.filter((item) => item.tag === name).length}</span>
        </button>
      {/each}
    </div>
  {/if}

  {#if podium.length}
    <section aria-labelledby="podium-title">
      <div class="bar">
        <h2 class="section-title" id="podium-title">Leaders</h2>
        <div class="segments" role="group" aria-label="Number of leaders">
          {#each [1, 2, 3, 4, 5] as count (count)}
            <button aria-pressed={deck.topN === count} onclick={() => (deck.topN = count)}>{count}</button>
          {/each}
        </div>
      </div>
      <ol class="podium">
        {#each podium as ticker (ticker.id)}
          <li>
            <a class="panel" href={stockPath(ticker.symbol)}>
              <span class="place num" aria-label="Rank {ticker.rank}">{ticker.rank}</span>
              <b>{ticker.name}</b>
              <span class="muted">{ticker.symbol}{ticker.tag ? ` · ${tagLabel(ticker.tag)}` : ""}</span>
              <span class={["num gain", (returnOf(ticker, deck.period) ?? 0) < 0 ? "down" : "up"]}>
                {percent(returnOf(ticker, deck.period))}
              </span>
            </a>
          </li>
        {/each}
      </ol>
    </section>
  {/if}

  {#if metrics.data}
    <div class="bar">
      <div class="segments" role="group" aria-label="View">
        {#each Object.entries(VIEWS) as [key, label] (key)}
          <button aria-pressed={view === key} onclick={() => (view = key as typeof view)}>{label}</button>
        {/each}
      </div>
      <span class="status" role="status">
        {metrics.loading ? "Refreshing…" : `Prices as of ${timestamp(new Date(metrics.data.pricesAt))}`}
      </span>
    </div>

    {#if view === "rankings"}
      <RankingsTable {list} tickers={ranked} axis={metrics.data.axis} />
    {:else if view === "map"}
      <section class="map panel" aria-label="Map by {deck.period} return">
        <MarketMap {groups} period={deck.period} currency={deck.baseCurrency} />
      </section>
    {:else if view === "performance"}
      <PerformanceChart metrics={{ ...metrics.data, tickers: shown }} leaders={podium} />
    {:else}
      <Heatmap tickers={ranked} />
    {/if}

    {#if problems.length}
      <p class="notice">
        Not ranked:
        {#each problems as ticker (ticker.id)}
          <span><b>{ticker.name}</b> ({ticker.problem})</span>
        {/each}
      </p>
    {/if}
  {/if}
{/if}

{#if editing}
  <ListEditor {slug} onclose={() => (editing = false)} />
{/if}

<style>
  .top {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    justify-content: space-between;
    gap: 16px 32px;
    margin-bottom: 20px;
  }

  h1 {
    font-size: clamp(28px, 2.8vw, 38px);
  }

  .top p {
    max-width: 78ch;
    margin-top: 8px;
  }

  .actions {
    display: flex;
    gap: 10px;
  }

  .notice {
    margin: 0 0 20px;
  }

  .status {
    font-size: 13px;
    color: var(--muted);
  }

  .map {
    padding: 18px;
  }

  .tags {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 16px;
  }

  .tags button {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 32px;
    padding: 0 12px;
    font-size: 12.5px;
    color: var(--muted);
    border: 1px solid var(--line);
    background: var(--panel);
  }

  .tags button:hover {
    border-color: var(--teal);
  }

  .tags button[aria-pressed="true"],
  .tags button[aria-pressed="true"] .tag {
    color: var(--ink);
  }

  .tags button[aria-pressed="true"] {
    border-color: var(--mint);
    background: rgb(10 182 174 / 0.2);
  }

  .tags .num {
    font-size: 11px;
    color: var(--faint);
  }

  .bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin: 28px 0 14px;
  }

  .podium {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px;
    list-style: none;
  }

  .podium a {
    display: grid;
    gap: 2px;
    height: 100%;
    padding: 18px 20px;
    overflow: hidden;
  }

  .podium a:hover {
    border-color: var(--line-strong);
  }

  .podium b {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: calc(100% - 56px);
    font-size: 16px;
    font-weight: 600;
  }

  .podium .muted {
    font-size: 12.5px;
  }

  .place {
    position: absolute;
    top: 0;
    right: 10px;
    font-size: 74px;
    font-weight: 800;
    line-height: 1;
    letter-spacing: -0.08em;
    color: transparent;
    background: linear-gradient(160deg, rgb(119 226 159 / 0.55), rgb(10 182 174 / 0.05));
    background-clip: text;
  }

  .gain {
    margin-top: 10px;
    font-size: 26px;
    font-weight: 650;
    letter-spacing: -0.04em;
  }

  @media (max-width: 760px) {
    .podium {
      grid-template-columns: 1fr;
      gap: 10px;
    }

    .podium a {
      padding: 12px 18px;
    }

    .place {
      font-size: 64px;
    }

    .gain {
      margin-top: 2px;
      font-size: 22px;
    }
  }
</style>
