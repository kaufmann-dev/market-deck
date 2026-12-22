<script lang="ts">
  /** A scale from low to high with a marker, and an optional second mark. */
  let {
    low,
    high,
    value,
    mark = null,
    format,
    label,
  }: {
    low: number;
    high: number;
    value: number;
    mark?: number | null;
    format: (value: number) => string;
    label: string;
  } = $props();

  const from = $derived(Math.min(low, value));
  const to = $derived(Math.max(high, value));
  const place = (at: number) => `${((at - from) / (to - from || 1)) * 100}%`;
</script>

<div class="range" role="img" aria-label="{label}: {format(value)} between {format(low)} and {format(high)}">
  <div class="track">
    <div class="span" style:left={place(low)} style:right="calc(100% - {place(high)})"></div>
    {#if mark !== null}<i class="mark" style:left={place(mark)}></i>{/if}
    <i class="value" style:left={place(value)}></i>
  </div>
  <div class="ends num"><span>{format(low)}</span><span>{format(high)}</span></div>
</div>

<style>
  .track {
    position: relative;
    height: 8px;
    margin: 12px 5px 9px;
    background: rgb(140 214 203 / 0.08);
  }

  .span {
    position: absolute;
    inset-block: 0;
    background: linear-gradient(90deg, #7c3a36, #26343a 50%, #12806e);
  }

  .track i {
    position: absolute;
    top: 50%;
    translate: -50% -50%;
  }

  .value {
    width: 10px;
    height: 20px;
    background: var(--ink);
  }

  .mark {
    width: 2px;
    height: 18px;
    background: var(--mint);
  }

  .ends {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: var(--muted);
  }
</style>
