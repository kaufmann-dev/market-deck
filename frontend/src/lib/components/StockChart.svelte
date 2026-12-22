<script lang="ts">
  import {
    AreaSeries,
    CandlestickSeries,
    HistogramSeries,
    LineSeries,
    LineStyle,
    type Time,
    type UTCTimestamp,
  } from "lightweight-charts";
  import type { ChartPoint, ChartResponse, StockOverview } from "../api/types";
  import { CHART, createDeckChart } from "../chart";
  import { compact, isoDate, money, percent } from "../format";
  import { resource } from "../stores/resource.svelte";

  let { symbol, quote }: { symbol: string; quote: StockOverview["quote"] } = $props();

  /** `months` shows the end of a longer daily series, so the moving averages are complete. */
  const RANGES: { label: string; range: string; months?: number }[] = [
    { label: "1D", range: "1d" },
    { label: "5D", range: "5d" },
    { label: "1M", range: "2y", months: 1 },
    { label: "3M", range: "2y", months: 3 },
    { label: "6M", range: "2y", months: 6 },
    { label: "1Y", range: "2y", months: 12 },
    { label: "5Y", range: "5y" },
    { label: "Max", range: "max" },
  ];
  const AVERAGES = [
    { days: 50, color: "#d98a1f" },
    { days: 200, color: "#5b8def" },
  ];

  let selected = $state("6M");
  let style = $state<"candles" | "area">("candles");
  let averages = $state(true);
  let hovered = $state.raw<ChartPoint | null>(null);

  const choice = $derived(RANGES.find(({ label }) => label === selected) ?? RANGES[4]);
  const chart = $derived(
    resource<ChartResponse>(`/api/stocks/${encodeURIComponent(symbol)}/chart?range=${choice.range}`),
  );
  const points = $derived(chart.data?.points ?? []);
  const intraday = $derived(typeof points[0]?.time === "number");
  const daily = $derived(choice.range === "2y");

  /** Index of the first point the range shows. */
  const start = $derived.by(() => {
    const last = points.at(-1)?.time;
    if (!choice.months || typeof last !== "string") return 0;
    const from = new Date(`${last}T00:00:00Z`);
    const day = from.getUTCDate();
    from.setUTCMonth(from.getUTCMonth() - choice.months);
    if (from.getUTCDate() !== day) from.setUTCDate(0);
    const iso = from.toISOString().slice(0, 10);
    return Math.max(points.findIndex(({ time }) => (time as string) >= iso), 0);
  });

  /** Change over the range; a day is measured from the previous close. */
  const change = $derived.by(() => {
    const base = selected === "1D" ? quote.previousClose : points[start]?.close;
    const last = points.at(-1)?.close;
    return base && last ? (last / base - 1) * 100 : null;
  });

  function movingAverage(days: number) {
    let sum = 0;
    return points.flatMap(({ time, close }, i) => {
      sum += close - (i >= days ? points[i - days].close : 0);
      return i >= days - 1 ? [{ time: time as Time, value: sum / days }] : [];
    });
  }

  function exchangeTime(seconds: number, options: Intl.DateTimeFormatOptions): string {
    return new Date(seconds * 1000).toLocaleString("en-US", {
      timeZone: chart.data?.timezone ?? "UTC",
      hour12: false,
      ...options,
    });
  }

  const pointLabel = ({ time }: ChartPoint) =>
    typeof time === "string"
      ? isoDate(time)
      : exchangeTime(time, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });

  function draw(element: HTMLElement) {
    const view = createDeckChart(element);
    if (intraday) {
      const clock: Intl.DateTimeFormatOptions = { hour: "2-digit", minute: "2-digit" };
      const day: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" };
      view.applyOptions({
        localization: {
          timeFormatter: (time: Time) => exchangeTime(time as number, { ...day, ...clock }),
        },
        timeScale: {
          timeVisible: true,
          tickMarkFormatter: (time: Time) =>
            exchangeTime(time as number, selected === "1D" ? clock : { ...day, hour: "2-digit" }),
        },
      });
    }

    const decimals = quote.price < 1 ? 5 : quote.price < 10 ? 3 : 2;
    const priceFormat = { type: "price" as const, precision: decimals, minMove: 10 ** -decimals };
    const rising = (change ?? 0) >= 0;
    const color = rising ? CHART.up : CHART.down;

    const price =
      style === "candles"
        ? view.addSeries(CandlestickSeries, {
            upColor: CHART.up,
            wickUpColor: CHART.up,
            downColor: CHART.down,
            wickDownColor: CHART.down,
            borderVisible: false,
            priceFormat,
          })
        : view.addSeries(AreaSeries, {
            lineColor: color,
            lineWidth: 2,
            topColor: `${color}66`,
            bottomColor: `${color}00`,
            priceFormat,
          });
    price.setData(points.map((point) => ({ ...point, time: point.time as UTCTimestamp, value: point.close })));
    price.priceScale().applyOptions({ scaleMargins: { top: 0.08, bottom: 0.24 } });

    if (selected === "1D") {
      price.createPriceLine({
        price: quote.previousClose,
        color: CHART.muted,
        lineWidth: 1,
        lineStyle: LineStyle.Dotted,
        title: "Previous close",
      });
    }

    if (points.some(({ volume }) => volume)) {
      const volume = view.addSeries(HistogramSeries, {
        priceFormat: { type: "volume" },
        priceScaleId: "volume",
        lastValueVisible: false,
        priceLineVisible: false,
      });
      volume.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
      volume.setData(
        points.map((point) => ({
          time: point.time as UTCTimestamp,
          value: point.volume,
          color: `${point.close >= point.open ? CHART.up : CHART.down}55`,
        })),
      );
    }

    if (averages && daily) {
      for (const { days, color: line } of AVERAGES) {
        view
          .addSeries(LineSeries, {
            color: line,
            lineWidth: 2,
            lastValueVisible: false,
            priceLineVisible: false,
            crosshairMarkerVisible: false,
          })
          .setData(movingAverage(days));
      }
    }

    view.timeScale().setVisibleLogicalRange({ from: start - 0.5, to: points.length + 0.5 });
    const byTime = new Map(points.map((point) => [point.time, point]));
    view.subscribeCrosshairMove(({ time }) => {
      hovered = time ? (byTime.get(time as string | number) ?? null) : null;
    });
    return () => view.remove();
  }
</script>

<section class="panel" aria-label="Price chart">
  <div class="tools">
    <div class="segments" role="group" aria-label="Chart range">
      {#each RANGES as { label } (label)}
        <button aria-pressed={selected === label} onclick={() => (selected = label)}>{label}</button>
      {/each}
    </div>
    <span class={["num change", (change ?? 0) < 0 ? "down" : "up"]}>{percent(change)}</span>
    <div class="options">
      <div class="segments" role="group" aria-label="Chart style">
        <button aria-pressed={style === "candles"} onclick={() => (style = "candles")}>Candles</button>
        <button aria-pressed={style === "area"} onclick={() => (style = "area")}>Area</button>
      </div>
      {#if daily}
        <button class="averages" aria-pressed={averages} onclick={() => (averages = !averages)}>
          {#each AVERAGES as { days, color } (days)}
            <span><i style:background={averages ? color : "var(--faint)"}></i>{days}-day average</span>
          {/each}
        </button>
      {/if}
    </div>
  </div>

  <div class="readout num" aria-hidden="true">
    {#if hovered}
      <span>{pointLabel(hovered)}</span>
      <span>O {money(hovered.open, quote.currency)}</span>
      <span>H {money(hovered.high, quote.currency)}</span>
      <span>L {money(hovered.low, quote.currency)}</span>
      <span>C {money(hovered.close, quote.currency)}</span>
      {#if hovered.volume}<span>Vol {compact(hovered.volume)}</span>{/if}
    {/if}
  </div>

  <div class="chart">
    {#if points.length > 1}
      <div class="canvas" {@attach draw}></div>
    {:else if chart.error}
      <div class="notice" role="alert">
        The chart could not be loaded: {chart.error.message}
        <button class="button" onclick={chart.load}>Try again</button>
      </div>
    {:else if chart.data}
      <p class="muted">Yahoo Finance has no prices for this range.</p>
    {:else}
      <span class="loading">Loading prices</span>
    {/if}
  </div>
</section>

<style>
  section {
    padding: 18px 18px 8px;
  }

  .tools,
  .options {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px 18px;
  }

  .options {
    margin-left: auto;
  }

  .change {
    font-size: 17px;
    font-weight: 650;
  }

  .averages {
    display: flex;
    align-items: center;
    gap: 14px;
    min-height: 34px;
    font-size: 12.5px;
    color: var(--muted);
  }

  .averages:hover {
    color: var(--ink);
  }

  .averages[aria-pressed="false"] {
    text-decoration: line-through;
  }

  .averages i {
    display: inline-block;
    width: 14px;
    height: 3px;
    margin-right: 7px;
    vertical-align: middle;
  }

  .readout {
    display: flex;
    gap: 16px;
    height: 20px;
    margin: 12px 0 4px;
    overflow: hidden;
    font-size: 12px;
    white-space: nowrap;
    color: var(--muted);
  }

  .chart {
    display: grid;
    place-items: center;
    height: clamp(340px, 54svh, 600px);
  }

  .canvas {
    width: 100%;
    height: 100%;
  }

  @media (max-width: 760px) {
    section {
      padding: 14px 12px 6px;
    }

    .tools > .segments {
      width: 100%;
    }

    .tools > .segments button {
      padding: 0;
    }

    .options {
      margin-left: 0;
    }

    .readout {
      gap: 10px;
      font-size: 10.5px;
    }
  }
</style>
