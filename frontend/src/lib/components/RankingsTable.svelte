<script lang="ts">
  import { ArrowDown } from "@lucide/svelte";
  import { PERIODS, type ListInfo } from "../api/types";
  import { tagColor } from "../color";
  import { isoDate, money, percent, tagLabel } from "../format";
  import { returnOf, trendPeriod, trendStart, type Ranked } from "../market";
  import { deck } from "../stores/deck.svelte";
  import { stockPath } from "../stores/router.svelte";
  import { tip } from "../tooltip";
  import Sparkline from "./Sparkline.svelte";

  let { list, tickers, axis }: { list: ListInfo; tickers: Ranked[]; axis: string[] } = $props();

  const start = $derived(trendStart(axis, deck.period));
  const largest = $derived(
    Math.max(...tickers.map((ticker) => Math.abs(returnOf(ticker, deck.period) ?? 0)), 0.01),
  );
</script>

<div class="scroll panel">
  <table>
    <caption class="sr-only">Returns per period, ranked by {deck.period}</caption>
    <thead>
      <tr>
        <th class="rank">#</th>
        <th class="name">Name</th>
        {#if list.showTag}<th class="tag-column">Tag</th>{/if}
        <th class="right price">Price</th>
        {#each PERIODS as period (period)}
          <th class="right period" aria-sort={deck.period === period ? "descending" : undefined}>
            <button onclick={() => (deck.period = period)} {...tip(`Rank by ${period} return`)}>
              {#if deck.period === period}<ArrowDown class="icon" aria-hidden="true" />{/if}{period}
            </button>
          </th>
        {/each}
        <th class="trend">{trendPeriod(deck.period)} trend</th>
      </tr>
    </thead>
    <tbody>
      {#each tickers as ticker (ticker.id)}
        <tr>
          <td class="rank num">{ticker.rank ?? "–"}</td>
          <th scope="row" class="name">
            <a href={stockPath(ticker.symbol)}>
              <span>{ticker.name}</span>
              <small class="num">{ticker.symbol}</small>
              <small class="num inline-price">{money(ticker.currentPrice, deck.baseCurrency)}</small>
            </a>
          </th>
          {#if list.showTag}
            <td class="tag-column">
              {#if ticker.tag}
                <span class="tag" style:--tag={tagColor(list, ticker.tag)}>{tagLabel(ticker.tag)}</span>
              {/if}
            </td>
          {/if}
          <td class="right num price">{money(ticker.currentPrice, deck.baseCurrency)}</td>
          {#each PERIODS as period (period)}
            {const { ret, basePrice, baseDate } = $derived(ticker.returns[period])}
            <td
              class={["right num", ret === null ? "muted" : ret < 0 ? "down" : "up", { active: period === deck.period }]}
              {...tip(baseDate ? `From ${money(basePrice, deck.baseCurrency)} on ${isoDate(baseDate)}` : undefined)}
            >
              {#if period === deck.period && ret !== null}
                <i style:width="{(Math.abs(ret) / largest) * 100}%"></i>
              {/if}
              <span>{percent(ret, 1)}</span>
            </td>
          {/each}
          <td class="trend"><Sparkline values={ticker.trend.slice(start)} width={110} height={28} /></td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .scroll {
    overflow-x: auto;
    background: var(--table);
  }

  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 13px;
  }

  th,
  td {
    padding: 9px;
    text-align: left;
    white-space: nowrap;
    border-bottom: 1px solid var(--line);
  }

  tbody tr:last-child > * {
    border-bottom: 0;
  }

  thead th {
    font-size: 12px;
    font-weight: 500;
    color: var(--muted);
    background-color: var(--table-head);
  }

  tr {
    background-color: var(--table);
  }

  tbody tr:hover {
    background-color: var(--table-hover);
  }

  .right {
    text-align: right;
  }

  .rank {
    width: 1%;
    padding-left: 20px;
    color: var(--faint);
  }

  thead .name {
    background-color: var(--table-head);
  }

  .name {
    position: sticky;
    left: 0;
    z-index: 1;
    background-color: inherit;
  }

  .name a {
    display: grid;
    min-width: 150px;
    max-width: 220px;
  }

  .name a span {
    overflow: hidden;
    text-overflow: ellipsis;
    font-weight: 550;
  }

  .name a:hover span {
    color: var(--mint);
  }

  .name small {
    font-size: 11px;
    font-weight: 400;
    color: var(--faint);
  }

  .inline-price {
    display: none;
  }

  .period {
    padding: 0;
  }

  .period button {
    display: inline-flex;
    align-items: center;
    justify-content: flex-end;
    gap: 4px;
    width: 100%;
    min-height: 38px;
    padding: 0 9px;
    color: inherit;
  }

  .period button:hover,
  .period[aria-sort] {
    color: var(--ink);
  }

  .period[aria-sort] {
    box-shadow: inset 0 -2px var(--mint);
  }

  .active {
    position: relative;
    min-width: 96px;
    font-weight: 650;
    background: rgb(140 214 203 / 0.045);
  }

  .active i {
    position: absolute;
    inset: 5px 0 5px auto;
    max-width: 100%;
    background: linear-gradient(270deg, currentColor, transparent);
    opacity: 0.24;
  }

  .active span {
    position: relative;
  }

  .trend {
    width: 108px;
    min-width: 108px;
  }

  @media (max-width: 760px) {
    .rank,
    .tag-column,
    .price {
      display: none;
    }

    .name small.inline-price {
      display: block;
    }

    td,
    .period button {
      padding-inline: 7px;
    }

    .active {
      min-width: 84px;
    }

    .name a {
      min-width: 0;
      max-width: 148px;
    }
  }
</style>
