<script lang="ts">
  import { flip } from "svelte/animate";
  import { prefersReducedMotion } from "svelte/motion";
  import type { Period, TickerMetrics } from "../api/types";
  import { css, inkOn, returnColor } from "../color";
  import { isoDate, money, percent } from "../format";
  import { breadth, rank, returnOf, returnScale } from "../market";
  import { stockPath } from "../stores/router.svelte";

  interface Group {
    key: string;
    label: string;
    href?: string;
    tickers: TickerMetrics[];
  }

  /** One tile per ticker, best first, colored by its return over the period. */
  let { groups, period, currency }: { groups: Group[]; period: Period; currency: string } = $props();

  const scale = $derived(
    returnScale(groups.flatMap((group) => group.tickers.map((ticker) => returnOf(ticker, period)))),
  );

  function details(ticker: TickerMetrics): string {
    const { baseDate, basePrice } = ticker.returns[period];
    const now = `${ticker.name} (${ticker.symbol}): ${money(ticker.currentPrice, currency)}`;
    return baseDate ? `${now}, from ${money(basePrice, currency)} on ${isoDate(baseDate)}` : now;
  }
</script>

<div class="map">
  {#each groups as group (group.key)}
    {const average = $derived(breadth(group.tickers, period).average)}
    <section style:flex-grow={group.tickers.length} style:--count={group.tickers.length}>
      {#if group.label}
        <h3>
          {#if group.href}<a href={group.href}>{group.label}</a>{:else}{group.label}{/if}
          <span class={["num", (average ?? 0) < 0 ? "down" : "up"]}>{percent(average, 1)}</span>
        </h3>
      {/if}
      <ul>
        {#each rank(group.tickers, period) as ticker (ticker.id)}
          {const value = $derived(returnOf(ticker, period))}
          {const color = $derived(returnColor(value, scale))}
          <li animate:flip={{ duration: prefersReducedMotion.current ? 0 : 260 }}>
            <a
              href={stockPath(ticker.symbol)}
              title={details(ticker)}
              style:background={css(color)}
              style:color={inkOn(color)}
            >
              <span>{ticker.name}</span>
              <b class="num">{percent(value, 1)}</b>
            </a>
          </li>
        {/each}
      </ul>
    </section>
  {/each}
</div>

<div class="legend num" aria-hidden="true">
  <span>{percent(-scale, 0)}</span>
  <i
    style:background="linear-gradient(90deg, {[-1, -0.66, -0.33, 0, 0.33, 0.66, 1]
      .map((step) => css(returnColor(step * scale, scale)))
      .join(', ')})"
  ></i>
  <span>{percent(scale, 0)}</span>
</div>

<style>
  .map {
    display: flex;
    flex-wrap: wrap;
    gap: 18px 14px;
  }

  /* Small groups share a row, large ones take a row of their own. */
  section {
    flex-basis: min(100%, calc(var(--count) * 13px + 130px));
    min-width: 0;
  }

  h3 {
    display: flex;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 7px;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0;
    white-space: nowrap;
  }

  h3 a:hover {
    color: var(--mint);
  }

  h3 .num {
    font-size: 12px;
  }

  ul {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(86px, 1fr));
    gap: 2px;
    list-style: none;
  }

  li a {
    display: block;
    padding: 5px 7px 6px;
    font-size: 11.5px;
    line-height: 1.35;
  }

  li a:hover,
  li a:focus-visible {
    outline: 2px solid var(--ink);
    outline-offset: 0;
    position: relative;
    z-index: 1;
  }

  li span {
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  li b {
    font-size: 12.5px;
    font-weight: 650;
  }

  .legend {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 14px;
    font-size: 11px;
    color: var(--muted);
  }

  .legend i {
    width: 120px;
    height: 6px;
  }
</style>
