<script lang="ts">
  import { LogOut, Menu, Search } from "@lucide/svelte";
  import { auth } from "../stores/auth.svelte";
  import { CURRENCIES, deck } from "../stores/deck.svelte";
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
  <button class="button icon-only menu" onclick={onmenu} aria-label="Open navigation">
    <Menu class="icon" aria-hidden="true" />
  </button>
  <a class="brand" href="/"><Logo /> <span>Market Deck</span></a>

  <button class="search" onclick={onsearch} aria-keyshortcuts="Control+K Meta+K /">
    <Search class="icon" aria-hidden="true" />
    <span>Search any stock, fund, or list</span>
    <kbd>{isMac ? "⌘" : "Ctrl"} K</kbd>
  </button>

  {#if error}<span class="error" role="alert">{error}</span>{/if}

  <select
    class="input currency"
    aria-label="Base currency"
    title="All list prices and returns are converted into this currency"
    value={deck.baseCurrency}
    onchange={changeCurrency}
  >
    {#each CURRENCIES as currency (currency)}
      <option>{currency}</option>
    {/each}
  </select>

  <form method="POST" action="/api/auth/logout">
    <span class="who">{auth.sessionLabel}</span>
    <button class="button icon-only" aria-label="Sign out" title="Sign out">
      <LogOut class="icon" aria-hidden="true" />
    </button>
  </form>
</header>

<style>
  header {
    position: sticky;
    top: 0;
    z-index: 20;
    display: flex;
    align-items: center;
    gap: 12px;
    height: var(--topbar);
    padding: 0 var(--gutter) 0 20px;
    background: rgb(5 9 11 / 0.82);
    border-bottom: 1px solid var(--line);
    backdrop-filter: blur(18px);
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    width: calc(var(--sidebar) - 20px);
    font-size: 15.5px;
    font-weight: 650;
    letter-spacing: -0.015em;
  }

  .search {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: 0 1 460px;
    min-width: 0;
    height: 36px;
    margin-right: auto;
    padding: 0 8px 0 12px;
    color: var(--muted);
    background: rgb(140 214 203 / 0.05);
    border: 1px solid var(--line);
  }

  .search:hover {
    border-color: var(--teal);
    color: var(--ink);
  }

  .search span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  kbd {
    margin-left: auto;
    padding: 1px 7px;
    font: 500 11px/18px var(--mono);
    white-space: nowrap;
    border: 1px solid var(--line-strong);
  }

  .currency {
    width: auto;
    min-height: 36px;
  }

  form {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .who {
    max-width: 180px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--muted);
    font-size: 13px;
  }

  .error {
    color: var(--down);
    font-size: 13px;
  }

  .menu {
    display: none;
  }

  @media (max-width: 900px) {
    header {
      padding: 0 12px;
      gap: 8px;
    }

    .menu {
      display: inline-flex;
    }

    .brand {
      width: auto;
    }

    .brand span,
    kbd,
    .who {
      display: none;
    }

    .search {
      flex: 1;
    }
  }
</style>
