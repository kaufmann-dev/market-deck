<script lang="ts">
  import type { TickerMetrics } from "../api/types";
  import { money, percent } from "../format";
  import { returnOf } from "../market";
  import { deck } from "../stores/deck.svelte";
  import { stockPath } from "../stores/router.svelte";

  let { title, tickers }: { title: string; tickers: TickerMetrics[] } = $props();

  const largest = $derived(
    Math.max(...tickers.map((ticker) => Math.abs(returnOf(ticker, deck.period) ?? 0)), 0.01),
  );
</script>

<section class="panel">
  <h2 class="section-title">{title}</h2>
  <ol>
    {#each tickers as ticker (ticker.symbol)}
      {const value = $derived(returnOf(ticker, deck.period) ?? 0)}
      <li>
        <a href={stockPath(ticker.symbol)} class={value < 0 ? "down" : "up"}>
          <span class="name">{ticker.name} <small class="num">{ticker.symbol}</small></span>
          <span class="bar" aria-hidden="true"><i style:width="{(Math.abs(value) / largest) * 100}%"></i></span>
          <span class="num price">{money(ticker.currentPrice, deck.baseCurrency)}</span>
          <span class="num change">{percent(value)}</span>
        </a>
      </li>
    {/each}
  </ol>
</section>

<style>
  section {
    padding: 20px 0 8px;
  }

  h2 {
    padding: 0 20px 12px;
  }

  ol {
    list-style: none;
  }

  a {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) 92px 72px;
    align-items: center;
    gap: 14px;
    padding: 10px 20px;
  }

  a:hover {
    background: var(--hover);
  }

  .bar i {
    display: block;
    height: 8px;
    background: linear-gradient(90deg, rgb(from currentColor r g b / 0.25), currentColor);
  }

  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 550;
    color: var(--ink);
  }

  small {
    margin-left: 6px;
    font-size: 11px;
    font-weight: 400;
    color: var(--faint);
  }

  .price,
  .change {
    text-align: right;
    font-size: 13px;
  }

  .price {
    color: var(--muted);
  }

  .change {
    font-weight: 600;
  }

  @media (max-width: 560px) {
    a {
      grid-template-columns: minmax(0, 1fr) auto 72px;
    }

    .bar {
      display: none;
    }
  }
</style>
