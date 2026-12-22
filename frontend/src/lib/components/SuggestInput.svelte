<script lang="ts">
  import type { HTMLInputAttributes } from "svelte/elements";

  /** A text input that suggests existing values but accepts any other. */
  let {
    value = $bindable(""),
    suggestions,
    ...rest
  }: { value?: string; suggestions: string[] } & Omit<HTMLInputAttributes, "value"> = $props();

  const id = $props.id();
  let input: HTMLInputElement;
  let open = $state(false);
  let active = $state(-1);
  /** Only typed text filters, so that opening a filled input still shows every choice. */
  let filter = $state("");

  const matches = $derived(
    suggestions.filter((item) => item.toLowerCase().includes(filter.trim().toLowerCase())),
  );
  const expanded = $derived(open && matches.length > 0);

  function show(text: string) {
    filter = text;
    active = -1;
    open = true;
  }

  function choose(item: string) {
    open = false;
    value = input.value = item;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!expanded) return show("");
      const step = event.key === "ArrowDown" ? 1 : -1;
      active = active < 0 && step < 0 ? matches.length - 1 : (active + step + matches.length) % matches.length;
    } else if (event.key === "Enter" && expanded && active >= 0) {
      event.preventDefault();
      choose(matches[active]);
    } else if (event.key === "Escape" && expanded) {
      // Closes the suggestions only, not the dialog around them.
      event.preventDefault();
      open = false;
    }
  }
</script>

<div style:anchor-name="--{id}">
  <input
    {...rest}
    class="input"
    bind:this={input}
    bind:value
    role="combobox"
    aria-autocomplete="list"
    aria-expanded={expanded}
    aria-controls="{id}-list"
    aria-activedescendant={expanded && active >= 0 ? `${id}-${active}` : undefined}
    autocomplete="off"
    oninput={() => show(input.value)}
    onclick={() => show("")}
    onblur={() => (open = false)}
    {onkeydown}
  />
  {#if expanded}
    <ul
      id="{id}-list"
      class="popup"
      role="listbox"
      popover="manual"
      style:position-anchor="--{id}"
      {@attach (list) => list.showPopover()}
    >
      {#each matches as item, index (item)}
        <!-- The input keeps the focus and handles the keyboard. -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <li
          id="{id}-{index}"
          role="option"
          aria-selected={index === active}
          onpointerdown={(event) => event.preventDefault()}
          onclick={() => choose(item)}
          {@attach (option) => {
            if (index === active) option.scrollIntoView({ block: "nearest" });
          }}
        >
          {item}
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  div {
    min-width: 0;
  }

  ul {
    inset: auto;
    width: anchor-size(width);
    max-height: 240px;
    margin: 6px 0;
    overflow-y: auto;
    position-area: bottom;
    position-try-fallbacks: flip-block;
    list-style: none;
  }

  li {
    display: flex;
    align-items: center;
    min-height: 32px;
    padding: 4px 10px;
    font-size: 13px;
    overflow-wrap: anywhere;
    cursor: pointer;
  }

  li:hover,
  li[aria-selected="true"] {
    background: rgb(119 226 192 / 0.14);
  }
</style>
