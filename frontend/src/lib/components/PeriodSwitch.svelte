<script lang="ts">
  import { PERIODS } from "../api/types";
  import { deck } from "../stores/deck.svelte";
</script>

<div class="segments" role="group" aria-label="Period">
  {#each PERIODS as period (period)}
    <button aria-pressed={deck.period === period} onclick={() => (deck.period = period)}>{period}</button>
  {/each}
</div>

<style>
  @media (max-width: 480px) {
    .segments {
      width: 100%;
    }

    button {
      padding: 0 4px;
    }
  }
</style>
