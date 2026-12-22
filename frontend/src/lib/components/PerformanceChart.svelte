<script lang="ts">
  import { LineSeries, LineStyle, type ISeriesApi } from "lightweight-charts";
  import type { MetricsResponse } from "../api/types";
  import { CHART, createDeckChart } from "../chart";
  import { SERIES } from "../color";
  import { isoDate, percent } from "../format";
  import { averageTrend, toPercentChange, trendPeriod, trendStart, type Ranked } from "../market";
  import { deck } from "../stores/deck.svelte";
  import { stockPath } from "../stores/router.svelte";

  let { metrics, leaders }: { metrics: MetricsResponse; leaders: Ranked[] } = $props();

  /** Position under the crosshair; the last date when there is none. */
  let hovered = $state<number | null>(null);

  const start = $derived(trendStart(metrics.axis, deck.period));
  const dates = $derived(metrics.axis.slice(start));
  const lines = $derived([
    ...leaders.map((ticker, i) => ({
      name: ticker.name,
      symbol: ticker.symbol as string | null,
      color: SERIES[i],
      values: toPercentChange(ticker.trend.slice(start)),
    })),
    {
      name: "Average",
      symbol: null,
      color: CHART.muted,
      values: averageTrend(metrics, deck.period) as (number | null)[],
    },
  ]);
  const at = $derived(Math.min(hovered ?? dates.length - 1, dates.length - 1));

  function draw(element: HTMLElement) {
    const chart = createDeckChart(element);
    const format = { type: "custom" as const, formatter: (value: number) => percent(value, 1), minMove: 0.01 };
    let first: ISeriesApi<"Line"> | undefined;
    for (const { color, values, symbol } of lines) {
      const series = chart.addSeries(LineSeries, {
        color,
        lineWidth: 2,
        lineStyle: symbol ? LineStyle.Solid : LineStyle.Dashed,
        priceFormat: format,
        priceLineVisible: false,
      });
      series.setData(
        values.flatMap((value, i) => (value === null ? [] : [{ time: dates[i], value }])),
      );
      first ??= series;
    }
    first?.createPriceLine({ price: 0, color: "rgba(140, 214, 203, 0.4)", lineWidth: 1, axisLabelVisible: false });
    chart.timeScale().fitContent();
    chart.subscribeCrosshairMove(({ time }) => {
      hovered = time ? dates.indexOf(String(time)) : null;
    });
    return () => chart.remove();
  }
</script>

<section class="panel">
  <header>
    <h2 class="section-title">Leaders against the list, {trendPeriod(deck.period)}</h2>
    <span class="num muted">{dates[at] ? isoDate(dates[at]) : ""}</span>
  </header>
  <ul>
    {#each lines as line (line.name)}
      <li>
        <i class={{ dashed: !line.symbol }} style:color={line.color}></i>
        {#if line.symbol}<a href={stockPath(line.symbol)}>{line.name}</a>{:else}{line.name}{/if}
        <span class="num">{percent(line.values[at], 1)}</span>
      </li>
    {/each}
  </ul>
  <div class="chart" {@attach draw}></div>
</section>

<style>
  section {
    padding: 20px;
  }

  header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 8px 16px;
  }

  ul {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 24px;
    margin: 14px 0;
    list-style: none;
    font-size: 13px;
  }

  li {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  li i {
    width: 16px;
    border-top: 3px solid;
  }

  li i.dashed {
    border-top-style: dashed;
  }

  li .num {
    min-width: 62px;
    font-weight: 600;
  }

  a:hover {
    color: var(--mint);
  }

  .chart {
    height: clamp(300px, 48svh, 520px);
  }
</style>
