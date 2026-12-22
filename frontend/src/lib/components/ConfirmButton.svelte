<script lang="ts">
  import type { Snippet } from "svelte";

  /** A destructive action that asks once more in place. */
  let {
    question,
    confirm = "Delete",
    onconfirm,
    children,
    label,
  }: { question: string; confirm?: string; onconfirm: () => void; children: Snippet; label?: string } = $props();

  let asking = $state(false);
</script>

{#if asking}
  <span class="confirm">
    <span>{question}</span>
    <button class="button" onclick={() => (asking = false)}>Keep</button>
    <button
      class="button danger"
      onclick={() => {
        asking = false;
        onconfirm();
      }}
    >
      {confirm}
    </button>
  </span>
{:else}
  <button
    class={["button danger", { "icon-only": label }]}
    onclick={() => (asking = true)}
    aria-label={label}
    data-tip={label}
  >
    {@render children()}
  </button>
{/if}

<style>
  .confirm {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    font-size: 13px;
  }
</style>
