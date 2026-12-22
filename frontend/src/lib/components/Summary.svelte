<script lang="ts">
  import { isoDate, percent } from "../format";
  import { breadth, returnOf } from "../market";
  import type { TickerMetrics } from "../api/types";
  import { deck } from "../stores/deck.svelte";
  import { stockPath } from "../stores/router.svelte";
  import PeriodSwitch from "./PeriodSwitch.svelte";

  /** How a set of tickers did over the selected period, next to the period switch. */
  let { tickers }: { tickers: TickerMetrics[] } = $props();

  const stats = $derived(breadth(tickers, deck.period));
  const baseDate = $derived(stats.best?.returns[deck.period].baseDate);
</script>

<div class="summary">
  <dl>
    <div>
      <dt class="label">Average return</dt>
      <dd class={["figure", (stats.average ?? 0) < 0 ? "down" : "up"]}>{percent(stats.average, 1)}</dd>
    </div>
    <div>
      <dt class="label">Up and down</dt>
      <dd>
        <span class="num">{stats.up} / {stats.down}</span>
        <span class="bar" aria-hidden="true">
          <i style:flex={stats.up}></i><b style:flex={stats.down}></b>
        </span>
      </dd>
    </div>
    {#each [["Best", stats.best], ["Worst", stats.worst]] as const as [label, ticker] (label)}
      {#if ticker}
        {const value = $derived(returnOf(ticker, deck.period))}
        <div>
          <dt class="label">{label}</dt>
          <dd>
            <a href={stockPath(ticker.symbol)} title={ticker.symbol}>{ticker.name}</a>
            <span class={["num", (value ?? 0) < 0 ? "down" : "up"]}>{percent(value, 1)}</span>
          </dd>
        </div>
      {/if}
    {/each}
  </dl>
  <div class="period">
    <PeriodSwitch />
    <span class="muted">
      In {deck.baseCurrency}{baseDate ? `, since ${isoDate(baseDate)}` : ""}
    </span>
  </div>
</div>

<style>
  .summary {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    justify-content: space-between;
    gap: 18px 32px;
    margin-bottom: 20px;
  }

  dl {
    display: flex;
    flex-wrap: wrap;
    align-items: end;
    gap: 14px 36px;
  }

  dd {
    display: flex;
    align-items: center;
    gap: 9px;
    min-height: 28px;
    font-size: 15px;
    font-weight: 550;
  }

  .figure {
    font-size: 38px;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.045em;
  }

  dd a:hover {
    color: var(--mint);
  }

  .bar {
    display: flex;
    gap: 2px;
    width: 88px;
    height: 6px;
  }

  .bar i {
    background: var(--up);
  }

  .bar b {
    background: var(--down);
  }

  .period {
    display: grid;
    justify-items: end;
    gap: 6px;
    font-size: 12px;
  }

  @media (max-width: 760px) {
    .period {
      width: 100%;
      justify-items: start;
    }

    dl {
      gap: 14px 28px;
    }
  }
</style>
