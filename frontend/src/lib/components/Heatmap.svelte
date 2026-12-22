<script lang="ts">
  import { css, returnColor } from "../color";
  import { percent } from "../format";
  import { returnScale, type Ranked } from "../market";
  import { stockPath } from "../stores/router.svelte";

  let { tickers }: { tickers: Ranked[] } = $props();

  const rows = $derived(tickers.filter((ticker) => !ticker.problem));
  const scale = $derived(
    returnScale(rows.flatMap((ticker) => [...ticker.monthly.map((month) => month.ret)])),
  );
  const yearScale = $derived(returnScale(rows.map((ticker) => ticker.returns["12M"].ret)));
</script>

{#snippet cell(value: number | null, full: number, total = false)}
  {const color = $derived(returnColor(value, full))}
  <td class={["num", { total }]} style:background={css(color)}>
    {percent(value, 1)}
  </td>
{/snippet}

<div class="scroll panel">
  <table>
    <caption class="sr-only">Return per calendar month</caption>
    <thead>
      <tr>
        <th class="name">Name</th>
        {#each rows[0]?.monthly ?? [] as month (month.label)}
          <th>{month.label}</th>
        {/each}
        <th class="total">12M</th>
      </tr>
    </thead>
    <tbody>
      {#each rows as ticker (ticker.id)}
        <tr>
          <th scope="row" class="name"><a href={stockPath(ticker.symbol)}>{ticker.name}</a></th>
          {#each ticker.monthly as month (month.label)}
            {@render cell(month.ret, scale)}
          {/each}
          {@render cell(ticker.returns["12M"].ret, yearScale, true)}
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .scroll {
    overflow-x: auto;
    padding: 0 12px 12px 0;
    background: var(--table);
  }

  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 2px;
    font-size: 12px;
  }

  thead th {
    padding: 12px 4px 8px;
    font-weight: 500;
    color: var(--muted);
    white-space: nowrap;
  }

  td {
    min-width: 62px;
    height: 30px;
    text-align: center;
    font-size: 11.5px;
  }

  td:hover {
    outline: 2px solid var(--ink);
  }

  .name {
    position: sticky;
    left: 0;
    z-index: 1;
    padding: 0 14px 0 20px;
    text-align: left;
    background: var(--table);
  }

  .name a {
    display: block;
    max-width: 210px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 13px;
    font-weight: 550;
  }

  .name a:hover {
    color: var(--mint);
  }

  .total {
    font-weight: 700;
    border-left: 8px solid transparent;
    background-clip: padding-box !important;
  }

  @media (max-width: 760px) {
    .name a {
      max-width: 124px;
    }
  }
</style>
