<script lang="ts">
  import type { FinancialsResponse, StatementLine } from "../api/types";
  import { compact, isoDate } from "../format";
  import { resource } from "../stores/resource.svelte";

  let { symbol }: { symbol: string } = $props();

  const STATEMENTS = {
    income: { label: "Income", bars: ["revenue", "netIncome"] },
    balance: { label: "Balance sheet", bars: ["totalAssets", "totalLiabilities"] },
    cashflow: { label: "Cash flow", bars: ["operatingCashFlow", "freeCashFlow"] },
  };
  const COLORS = ["#12b88f", "#5b8def"];

  let statement = $state<keyof typeof STATEMENTS>("income");
  let frequency = $state<"annual" | "quarterly">("annual");

  const financials = $derived(
    resource<FinancialsResponse>(`/api/stocks/${encodeURIComponent(symbol)}/financials`),
  );
  const statements = $derived(financials.data?.statements);
  const periods = $derived(statements?.[frequency]);
  const lines = $derived(periods?.[statement] ?? []);
  const bars = $derived(
    STATEMENTS[statement].bars
      .map((key) => lines.find((line) => line.key === key))
      .filter((line): line is StatementLine => line !== undefined),
  );

  /** The bars share one scale that always includes zero. */
  const span = $derived.by(() => {
    const values = bars.flatMap((line) => line.values.map((value) => value ?? 0));
    const low = Math.min(0, ...values);
    const high = Math.max(0, ...values);
    return { low, size: high - low || 1 };
  });
  const share = (value: number) => `${(Math.abs(value) / span.size) * 100}%`;
  const bottom = (value: number) => `${((Math.min(value, 0) - span.low) / span.size) * 100}%`;

  const month = (date: string) => isoDate(date, { month: "short", year: "numeric" });
</script>

{#if statements && periods}
  <section class="panel">
    <header>
      <h2 class="section-title">Financials</h2>
      {#if statements.currency}<span class="muted">Reported in {statements.currency}</span>{/if}
      <div class="segments" role="group" aria-label="Statement">
        {#each Object.entries(STATEMENTS) as [key, { label }] (key)}
          <button aria-pressed={statement === key} onclick={() => (statement = key as typeof statement)}>
            {label}
          </button>
        {/each}
      </div>
      <div class="segments" role="group" aria-label="Frequency">
        <button aria-pressed={frequency === "annual"} onclick={() => (frequency = "annual")}>Yearly</button>
        <button aria-pressed={frequency === "quarterly"} onclick={() => (frequency = "quarterly")}>
          Quarterly
        </button>
      </div>
    </header>

    <div class="scroll">
      <table>
        <thead>
          <tr class="bars" aria-hidden="true">
            <td>
              {#each bars as line, i (line.key)}
                <span class="tag" style:--tag={COLORS[i]}>{line.label}</span>
              {/each}
            </td>
            {#each periods.dates as date, column (date)}
              <td>
                <div class="plot">
                  {#each bars as line, i (line.key)}
                    {const value = $derived(line.values[column])}
                    <div>
                      {#if value !== null}
                        <i
                          style:height={share(value)}
                          style:bottom={bottom(value)}
                          style:background={COLORS[i]}
                          data-tip="{line.label}: {compact(value)}"
                        ></i>
                      {/if}
                    </div>
                  {/each}
                </div>
              </td>
            {/each}
          </tr>
          <tr>
            <th class="line">Period ending</th>
            {#each periods.dates as date (date)}<th>{month(date)}</th>{/each}
          </tr>
        </thead>
        <tbody>
          {#each lines as line (line.key)}
            <tr>
              <th scope="row" class="line">{line.label}</th>
              {#each line.values as value, i (periods.dates[i])}
                <td class={["num", { down: value !== null && value < 0 }]}>
                  {compact(value).replace("-", "−")}
                </td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
{:else if financials.error}
  <div class="notice" role="alert">
    The financial statements could not be loaded: {financials.error.message}
    <button class="button" onclick={financials.load}>Try again</button>
  </div>
{:else if financials.loading}
  <section class="panel"><span class="loading">Loading financial statements</span></section>
{/if}

<style>
  section {
    padding: 20px;
    background: var(--table);
  }

  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 12px 18px;
  }

  header .segments:first-of-type {
    margin-left: auto;
  }

  .scroll {
    overflow-x: auto;
    margin-top: 18px;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }

  th,
  td {
    padding: 9px 12px;
    text-align: right;
    white-space: nowrap;
    border-bottom: 1px solid var(--line);
  }

  tbody tr:last-child > * {
    border-bottom: 0;
  }

  tbody tr:hover > * {
    background-color: var(--table-hover);
  }

  thead th {
    font-size: 12px;
    font-weight: 500;
    color: var(--muted);
  }

  .line {
    position: sticky;
    left: 0;
    padding-left: 0;
    text-align: left;
    font-weight: 500;
    background-color: var(--table);
  }

  .bars td {
    vertical-align: bottom;
  }

  .bars td:first-child {
    padding-left: 0;
    text-align: left;
  }

  .bars .tag {
    display: flex;
    margin-top: 6px;
  }

  .plot {
    display: flex;
    justify-content: flex-end;
    gap: 2px;
    height: 150px;
  }

  .plot div {
    position: relative;
    width: 26px;
  }

  .plot i {
    position: absolute;
    inset-inline: 0;
    min-height: 1px;
  }

  @media (max-width: 760px) {
    header .segments:first-of-type {
      margin-left: 0;
    }

    .plot div {
      width: 18px;
    }
  }
</style>
