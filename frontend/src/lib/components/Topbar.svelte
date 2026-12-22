<script lang="ts">
  import { ChevronDown, CircleUserRound, LogOut, Menu, Plug, Search } from "@lucide/svelte";
  import { auth } from "../stores/auth.svelte";
  import { CURRENCIES, deck } from "../stores/deck.svelte";
  import { tip } from "../tooltip";
  import Logo from "./Logo.svelte";

  let { onsearch, onmenu }: { onsearch: () => void; onmenu: () => void } = $props();

  let error = $state("");
  const isMac = /Mac|iPhone|iPad/.test(navigator.userAgent);

  async function changeCurrency(event: Event) {
    const select = event.currentTarget as HTMLSelectElement;
    error = "";
    try {
      await deck.setBaseCurrency(select.value);
    } catch (e) {
      select.value = deck.baseCurrency;
      error = `Currency not saved: ${e instanceof Error ? e.message : e}`;
    }
  }
</script>

<header>
  <div class="page">
    <button class="button icon-only menu" onclick={onmenu} aria-label="Open navigation">
      <Menu class="icon" aria-hidden="true" />
    </button>
    <a class="home" href="/" aria-label="Market Deck, overview"><Logo /></a>

    <button class="button search" onclick={onsearch} aria-keyshortcuts="Control+K Meta+K /">
      <Search class="icon" aria-hidden="true" />
      <span>Search any stock, fund, or list</span>
      <kbd>{isMac ? "⌘" : "Ctrl"} K</kbd>
    </button>

    {#if error}<span class="error" role="alert">{error}</span>{/if}

    <label class="button currency" {...tip("All list prices and returns are converted into this currency")}>
      <span>Currency</span>
      <select value={deck.baseCurrency} onchange={changeCurrency}>
        {#each CURRENCIES as currency (currency)}
          <option>{currency}</option>
        {/each}
      </select>
      <ChevronDown class="icon" aria-hidden="true" />
    </label>

    <button class="button account" popovertarget="account-menu" aria-label="Account: {auth.sessionLabel}">
      <CircleUserRound class="icon" aria-hidden="true" />
      <span>{auth.sessionLabel}</span>
      <ChevronDown class="icon" aria-hidden="true" />
    </button>
    <div id="account-menu" class="popup" popover>
      <p>
        <b>{auth.sessionLabel}</b>
        {auth.isAdmin ? "Can edit lists and settings" : "Can look at everything, but not edit"}
      </p>
      {#if auth.isAdmin}
        <a href="/apps" onclick={() => document.getElementById("account-menu")?.hidePopover()}>
          <Plug class="icon" aria-hidden="true" /> Connected apps
        </a>
      {/if}
      <form method="POST" action="/api/auth/logout">
        <button><LogOut class="icon" aria-hidden="true" /> Sign out</button>
      </form>
    </div>
  </div>
</header>

<style>
  header {
    position: sticky;
    top: 0;
    z-index: 20;
    background: rgb(5 9 11 / 0.82);
    border-bottom: 1px solid var(--line);
    backdrop-filter: blur(18px);
  }

  .page {
    display: flex;
    align-items: center;
    gap: 10px;
    height: calc(var(--topbar) - 1px);
  }

  .menu,
  .home {
    display: none;
  }

  .button {
    font-weight: 500;
  }

  .search {
    flex: 0 1 480px;
    justify-content: flex-start;
    min-width: 0;
    margin-right: auto;
    padding: 0 8px 0 12px;
    font-weight: 400;
    color: var(--muted);
  }

  .search span,
  .account span {
    overflow: hidden;
    text-overflow: ellipsis;
  }

  kbd {
    margin-left: auto;
    padding: 0 6px;
    font: 500 11px/20px var(--mono);
    color: var(--muted);
    background: rgb(140 214 203 / 0.08);
  }

  .currency {
    position: relative;
    padding: 0;
    anchor-name: --currency;
  }

  .currency span {
    padding-left: 12px;
    font-weight: 400;
    color: var(--muted);
  }

  .currency select {
    height: 34px;
    padding: 0 34px 0 0;
    outline: 0;
  }

  /* The select covers the label up to its right edge, so the whole control opens it.
   * A list drawn by the browser would be indented by the same width. */
  @supports (appearance: base-select) {
    @media (hover: hover) and (pointer: fine) {
      .currency select {
        margin-left: -76px;
        padding-left: 76px;
      }

      .currency select::picker(select) {
        position-anchor: --currency;
      }
    }
  }

  .currency:focus-within {
    outline: 2px solid var(--mint);
    outline-offset: 2px;
  }

  .currency > :global(.icon) {
    position: absolute;
    right: 11px;
    color: var(--muted);
    pointer-events: none;
  }

  .account {
    max-width: 260px;
    padding: 0 11px;
    anchor-name: --account;
  }

  .account > :global(.icon) {
    color: var(--muted);
  }

  #account-menu {
    inset: auto;
    width: 250px;
    margin: 6px 0;
    position-anchor: --account;
    position-area: bottom span-left;
  }

  #account-menu p {
    margin-bottom: 6px;
    padding: 8px 10px 12px;
    font-size: 12px;
    color: var(--muted);
    border-bottom: 1px solid var(--line);
  }

  #account-menu b {
    display: block;
    font-size: 13px;
    font-weight: 550;
    color: var(--ink);
    overflow-wrap: anywhere;
  }

  #account-menu a,
  form button {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    min-height: 36px;
    padding: 0 10px;
    font-size: 13px;
  }

  #account-menu a:hover,
  form button:hover {
    background: var(--hover);
  }

  .error {
    color: var(--down);
    font-size: 13px;
  }

  @media (max-width: 900px) {
    .page {
      gap: 8px;
    }

    .menu {
      display: inline-flex;
    }

    .home {
      display: block;
    }

    kbd,
    .currency span,
    .account span,
    .account > :global(.icon:last-child) {
      display: none;
    }

    .search {
      flex: 1;
    }

    .currency select {
      margin-left: 0;
      padding: 0 32px 0 12px;
    }

    .account {
      width: 36px;
      flex: none;
      padding: 0;
    }
  }
</style>
