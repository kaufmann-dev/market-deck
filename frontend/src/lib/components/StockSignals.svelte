<script lang="ts">
  import type { StockOverview } from "../api/types";
  import { compact, money, number, percent, ratio, unixDate } from "../format";
  import RangeBar from "./RangeBar.svelte";

  let { stock }: { stock: StockOverview } = $props();

  const quote = $derived(stock.quote);
  const technicals = $derived(stock.technicals);
  const price = (value: number) => money(value, quote.currency);

  const rsiNote = $derived.by(() => {
    const rsi = technicals.rsi14;
    if (rsi === null) return "";
    return rsi >= 70 ? "Overbought" : rsi <= 30 ? "Oversold" : "Neutral";
  });

  const averages = $derived(
    ([["20-day", technicals.sma20], ["50-day", technicals.sma50], ["200-day", technicals.sma200]] as const).flatMap(
      ([label, value]) => (value === null ? [] : [{ label, value, distance: (quote.price / value - 1) * 100 }]),
    ),
  );

  const RATINGS = [
    ["strongBuy", "Strong buy", "#45dba0"],
    ["buy", "Buy", "#1f8f74"],
    ["hold", "Hold", "#5c6d70"],
    ["sell", "Sell", "#b34a43"],
    ["strongSell", "Strong sell", "#ff7a68"],
  ] as const;

  const analysts = $derived(stock.analysts);
  const ratingTotal = $derived(
    analysts ? Object.values(analysts.ratings).reduce((sum, count) => sum + count, 0) : 0,
  );
  const upside = $derived(
    analysts?.targetMean ? (analysts.targetMean / quote.price - 1) * 100 : null,
  );

  const earnings = $derived(stock.earnings);
  const earningsSpan = $derived.by(() => {
    const values = earnings?.history.flatMap(({ actual, estimate }) => [actual, estimate]) ?? [];
    const low = Math.min(...values);
    const high = Math.max(...values);
    const room = (high - low) * 0.15 || 1;
    return { low: low - room, high: high + room };
  });
  const level = (value: number) =>
    `${((value - earningsSpan.low) / (earningsSpan.high - earningsSpan.low)) * 100}%`;

  const facts = $derived(
    (
      [
        ["Market cap", quote.marketCap && compact(quote.marketCap, quote.marketCapCurrency)],
        ["P/E, last 12 months", stock.stats.trailingPE && number(stock.stats.trailingPE, 1)],
        ["P/E, forward", stock.stats.forwardPE && number(stock.stats.forwardPE, 1)],
        ["Price to book", stock.stats.priceToBook && number(stock.stats.priceToBook, 1)],
        ["Earnings per share", stock.stats.eps !== null && number(stock.stats.eps)],
        ["Dividend yield", stock.stats.dividendYield && ratio(stock.stats.dividendYield)],
        ["Beta", stock.stats.beta !== null && number(stock.stats.beta)],
        ["Gross margin", stock.stats.grossMargin && ratio(stock.stats.grossMargin)],
        ["Operating margin", stock.stats.operatingMargin && ratio(stock.stats.operatingMargin)],
        ["Profit margin", stock.stats.profitMargin && ratio(stock.stats.profitMargin)],
        ["Return on equity", stock.stats.returnOnEquity && ratio(stock.stats.returnOnEquity)],
        ["Revenue growth", stock.stats.revenueGrowth && percent(stock.stats.revenueGrowth * 100, 1)],
        ["Shares outstanding", stock.stats.sharesOutstanding && compact(stock.stats.sharesOutstanding)],
        ["Sold short", stock.stats.shortPercentOfFloat && ratio(stock.stats.shortPercentOfFloat)],
        ["Volume", quote.volume && compact(quote.volume)],
        ["Average volume", quote.averageVolume && compact(quote.averageVolume)],
      ] as [string, string | number | null | false][]
    ).filter(([, value]) => value),
  );
</script>

<div class="grid">
  {#if technicals.rsi14 !== null}
    <section class="panel">
      <h2 class="section-title">Momentum</h2>
      <div class="rsi">
        <span class="big num">{number(technicals.rsi14, 0)}</span>
        <span>RSI, 14 days<br /><b>{rsiNote}</b></span>
      </div>
      <div class="scale" aria-hidden="true">
        <i style:left="{technicals.rsi14}%"></i>
      </div>
      <div class="zones" aria-hidden="true"><span>Oversold, 30</span><span>70, overbought</span></div>
      <dl>
        {#each averages as { label, value, distance } (label)}
          <div>
            <dt>{label} average</dt>
            <dd class="num">
              {price(value)}
              <span class={distance < 0 ? "down" : "up"}>{percent(distance, 1)}</span>
            </dd>
          </div>
        {/each}
        {#if technicals.macd.histogram !== null}
          <div>
            <dt>MACD against signal</dt>
            <dd class={["num", technicals.macd.histogram < 0 ? "down" : "up"]}>
              {technicals.macd.histogram < 0 ? "Below" : "Above"}
            </dd>
          </div>
        {/if}
        {#if technicals.annualizedVolatility !== null}
          <div>
            <dt>Volatility, yearly</dt>
            <dd class="num">{number(technicals.annualizedVolatility, 0)}%</dd>
          </div>
        {/if}
      </dl>
    </section>
  {/if}

  {#if analysts && (ratingTotal || analysts.targetMean)}
    <section class="panel">
      <h2 class="section-title">Analysts</h2>
      {#if analysts.targetLow !== null && analysts.targetHigh !== null && analysts.targetMean !== null}
        <div class="target">
          <span class={["big num", (upside ?? 0) < 0 ? "down" : "up"]}>{percent(upside, 0)}</span>
          <span>to the average target of<br /><b class="num">{price(analysts.targetMean)}</b></span>
        </div>
        <RangeBar
          low={analysts.targetLow}
          high={analysts.targetHigh}
          value={quote.price}
          mark={analysts.targetMean}
          format={price}
          label="Current price in the range of price targets"
        />
      {/if}
      {#if ratingTotal}
        <div class="ratings" aria-hidden="true">
          {#each RATINGS as [key, , color] (key)}
            {#if analysts.ratings[key]}
              <i style:flex={analysts.ratings[key]} style:background={color}></i>
            {/if}
          {/each}
        </div>
        <ul>
          {#each RATINGS as [key, label, color] (key)}
            <li>
              <span class="tag" style:--tag={color}>{label}</span>
              <span class="num">{analysts.ratings[key]}</span>
            </li>
          {/each}
        </ul>
      {/if}
    </section>
  {/if}

  {#if earnings && (earnings.history.length || earnings.nextDate)}
    <section class="panel">
      <h2 class="section-title">Earnings per share</h2>
      {#if earnings.nextDate}
        <p class="muted">
          Next report {unixDate(earnings.nextDate)}{earnings.nextIsEstimate ? " (estimated)" : ""}
        </p>
      {/if}
      {#if earnings.history.length}
        <div class="earnings">
          {#each earnings.history as { quarter, actual, estimate } (quarter)}
            {const beat = $derived(actual >= estimate)}
            <div class="quarter">
              <div class="plot" aria-hidden="true">
                <i class="estimate" style:bottom={level(estimate)}></i>
                <i class={["actual", beat ? "up" : "down"]} style:bottom={level(actual)}></i>
              </div>
              <b class="num">{number(actual)}</b>
              <span class="num muted">est. {number(estimate)}</span>
              <span class={beat ? "up" : "down"}>{actual === estimate ? "Met" : beat ? "Beat" : "Missed"}</span>
              <span class="muted">{quarter}</span>
            </div>
          {/each}
        </div>
      {/if}
    </section>
  {/if}
</div>

{#if facts.length}
  <section class="panel facts">
    <h2 class="section-title">Key figures</h2>
    <dl>
      {#each facts as [label, value] (label)}
        <div><dt>{label}</dt><dd class="num">{value}</dd></div>
      {/each}
    </dl>
  </section>
{/if}

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 330px), 1fr));
    gap: 20px;
  }

  section {
    display: flex;
    flex-direction: column;
    gap: 14px;
    padding: 20px;
  }

  .rsi,
  .target {
    display: flex;
    align-items: center;
    gap: 16px;
    color: var(--muted);
  }

  .rsi b,
  .target b {
    color: var(--ink);
  }

  .big:not(.up, .down) {
    color: var(--ink);
  }

  .big {
    font-family: var(--sans);
    font-size: 46px;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.06em;
  }

  .scale {
    position: relative;
    height: 8px;
    background: linear-gradient(
      90deg,
      #12806e 30%,
      #26343a 30% 70%,
      #7c3a36 70%
    );
  }

  .scale i {
    position: absolute;
    top: 50%;
    width: 10px;
    height: 20px;
    translate: -50% -50%;
    background: var(--ink);
  }

  .zones {
    display: flex;
    justify-content: space-between;
    padding: 0 17%;
    margin-top: -6px;
    font-size: 11.5px;
    color: var(--faint);
  }

  dl {
    display: grid;
    gap: 8px;
    font-size: 13px;
  }

  dl div {
    display: flex;
    justify-content: space-between;
    gap: 12px;
  }

  dt {
    color: var(--muted);
  }

  dd span {
    display: inline-block;
    min-width: 64px;
    text-align: right;
  }

  .ratings {
    display: flex;
    gap: 2px;
    height: 14px;
    margin-top: 6px;
  }

  ul {
    display: grid;
    gap: 5px;
    list-style: none;
    font-size: 13px;
  }

  li {
    display: flex;
    justify-content: space-between;
  }

  .earnings {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(0, 1fr));
    flex: 1;
    gap: 10px;
    text-align: center;
    font-size: 12px;
  }

  .quarter {
    display: grid;
    grid-template-rows: 1fr;
    gap: 2px;
  }

  .plot {
    position: relative;
    min-height: 120px;
    margin-bottom: 6px;
    background: linear-gradient(var(--line), var(--line)) 50% / 1px 100% no-repeat;
  }

  .plot i {
    position: absolute;
    left: 50%;
    width: 18px;
    height: 18px;
    translate: -50% 50%;
  }

  .estimate {
    border: 2px solid var(--faint);
    background: var(--bg);
  }

  .actual {
    background: currentColor;
    box-shadow: 0 0 0 2px var(--bg);
  }

  .quarter b {
    font-size: 15px;
  }

  .facts dl {
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 250px), 1fr));
    gap: 0 36px;
  }

  .facts dl div {
    padding: 8px 0;
    border-bottom: 1px solid var(--line);
  }
</style>
