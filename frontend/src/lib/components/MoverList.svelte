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
          <i style:width="{(Math.abs(value) / largest) * 100}%"></i>
          <span class="name">{ticker.name} <small class="num">{ticker.symbol}</small></span>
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
    position: relative;
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 10px 20px;
  }

  a:hover {
    background: var(--hover);
  }

  i {
    position: absolute;
    inset: 3px auto 3px 0;
    background: linear-gradient(90deg, transparent, currentColor);
    opacity: 0.2;
    border-right: 2px solid;
  }

  .name {
    position: relative;
    flex: 1;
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
    position: relative;
    font-size: 13px;
  }

  .price {
    color: var(--muted);
  }

  .change {
    min-width: 78px;
    text-align: right;
    font-weight: 600;
  }
</style>
