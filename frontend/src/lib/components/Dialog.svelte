<script lang="ts">
  import { X } from "@lucide/svelte";
  import type { Snippet } from "svelte";

  let {
    title,
    onclose,
    children,
    variant = "center",
  }: {
    title: string;
    onclose: () => void;
    children: Snippet;
    variant?: "center" | "side" | "palette";
  } = $props();

  function open(dialog: HTMLDialogElement) {
    dialog.showModal();
  }

  /** Closes on a press that starts on the backdrop, not on a drag that ends there. */
  function handlePointerDown(event: PointerEvent) {
    if (event.target === event.currentTarget) onclose();
  }
</script>

<dialog
  class={variant}
  aria-label={title}
  {@attach open}
  oncancel={(event) => {
    event.preventDefault();
    onclose();
  }}
  onpointerdown={handlePointerDown}
>
  <div class="box panel">
    {#if variant !== "palette"}
      <header>
        <h2>{title}</h2>
        <button class="button icon-only" onclick={onclose} aria-label="Close">
          <X class="icon" aria-hidden="true" />
        </button>
      </header>
    {/if}
    {@render children()}
  </div>
</dialog>

<style>
  dialog {
    margin: auto;
    width: min(520px, calc(100vw - 24px));
    max-width: none;
    max-height: none;
    color: inherit;
    background: none;
    border: 0;
  }

  dialog::backdrop {
    background: rgb(2 5 6 / 0.72);
    backdrop-filter: blur(5px);
  }

  .box {
    max-height: calc(100dvh - 24px);
    overflow-y: auto;
    padding: 22px;
    background-color: var(--panel-raised);
  }

  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 20px;
  }

  h2 {
    font-size: 21px;
  }

  .side {
    margin: 0 0 0 auto;
    width: min(720px, 100vw);
  }

  .side .box {
    height: 100dvh;
    max-height: none;
  }

  .palette {
    margin-top: min(12vh, 110px);
    width: min(640px, calc(100vw - 24px));
  }

  .palette .box {
    padding: 0;
    overflow: hidden;
  }
</style>
