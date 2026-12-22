<script lang="ts">
  let {
    values,
    width = 96,
    height = 28,
    fill = false,
  }: { values: (number | null)[]; width?: number; height?: number; fill?: boolean } = $props();

  const id = $props.id();

  const shape = $derived.by(() => {
    const known = values.flatMap((value, i) => (value === null ? [] : [[i, value] as const]));
    if (known.length < 2) return null;
    const numbers = known.map(([, value]) => value);
    const low = Math.min(...numbers);
    const spread = Math.max(...numbers) - low || 1;
    const points = known.map(([i, value]) => {
      const x = (i / (values.length - 1)) * width;
      const y = height - 2 - ((value - low) / spread) * (height - 4);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    const line = `M${points.join("L")}`;
    const startX = points[0].split(",")[0];
    return {
      line,
      area: `${line}L${width},${height}L${startX},${height}Z`,
      up: numbers[numbers.length - 1] >= numbers[0],
    };
  });
</script>

<svg
  class={shape?.up ? "up" : "down"}
  viewBox="0 0 {width} {height}"
  style:aspect-ratio="{width} / {height}"
  preserveAspectRatio="none"
  aria-hidden="true"
>
  {#if shape}
    {#if fill}
      <linearGradient {id} x1="0" y1="0" x2="0" y2="1">
        <stop stop-color="currentColor" stop-opacity="0.4" />
        <stop offset="1" stop-color="currentColor" stop-opacity="0" />
      </linearGradient>
      <path d={shape.area} fill="url(#{id})" />
    {/if}
    <path d={shape.line} fill="none" stroke="currentColor" vector-effect="non-scaling-stroke" />
  {/if}
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    stroke-width: 1.6;
    stroke-linejoin: round;
  }
</style>
