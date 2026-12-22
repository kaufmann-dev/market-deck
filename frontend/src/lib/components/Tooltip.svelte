<script lang="ts">
  import { tick } from "svelte";

  /** The one tooltip of the app, for the element with `data-tip` under the pointer or keyboard focus. */
  let popup: HTMLElement;
  let text = $state("");
  let current: HTMLElement | null = null;
  /** Used by click or key: stays without tooltip until the pointer or focus has left it. */
  let dismissed: HTMLElement | null = null;

  async function show(target: EventTarget | null) {
    const element = target instanceof Element ? target.closest<HTMLElement>("[data-tip]") : null;
    if (element === current) return;
    hide();
    if (element && element === dismissed) return;
    dismissed = null;
    if (!element) return;

    current = element;
    element.style.setProperty("anchor-name", "--tip");
    text = element.dataset.tip ?? "";
    await tick();
    if (current === element) popup.showPopover();
  }

  function hide() {
    current?.style.removeProperty("anchor-name");
    current = null;
    popup.hidePopover();
  }

  function dismiss() {
    if (!current) return;
    dismissed = current;
    hide();
  }
</script>

<svelte:document
  onpointerover={(event) => {
    if (event.pointerType !== "touch") void show(event.target);
  }}
  onpointerout={(event) => {
    if (!event.relatedTarget) hide();
  }}
  onfocusin={(event) => {
    if ((event.target as Element).matches(":focus-visible")) void show(event.target);
  }}
  onfocusout={hide}
  onpointerdown={dismiss}
  onkeydown={dismiss}
/>

<!-- Screen readers get the text from the element itself. -->
<div bind:this={popup} class={["popup", { lines: text.includes("\n") }]} popover="manual" aria-hidden="true">
  {text}
</div>

<style>
  div {
    inset: auto;
    max-width: min(320px, 100vw - 16px);
    margin: 6px 8px;
    padding: 6px 10px;
    font-size: 12.5px;
    line-height: 1.45;
    white-space: pre-line;
    overflow-wrap: anywhere;
    pointer-events: none;
    position-anchor: --tip;
    position-area: top;
    position-try-fallbacks: flip-block;
    position-visibility: anchors-visible;
  }

  .lines {
    color: var(--muted);
  }

  .lines::first-line {
    font-weight: 600;
    color: var(--ink);
  }
</style>
