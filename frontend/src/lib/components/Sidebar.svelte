<script lang="ts">
  import { LayoutGrid, Plus, X } from "@lucide/svelte";
  import type { ListInfo } from "../api/types";
  import { percent, tagLabel } from "../format";
  import { breadth } from "../market";
  import { auth } from "../stores/auth.svelte";
  import { deck } from "../stores/deck.svelte";
  import { listPath, router } from "../stores/router.svelte";
  import LegalLinks from "./LegalLinks.svelte";
  import ListEditor from "./ListEditor.svelte";
  import Logo from "./Logo.svelte";

  let { open = $bindable(false) }: { open?: boolean } = $props();

  let creating = $state(false);

  const groups = $derived.by(() => {
    const byCategory = new Map<string, [string, ListInfo][]>();
    for (const entry of Object.entries(deck.lists)) {
      const { category } = entry[1];
      byCategory.set(category, [...(byCategory.get(category) ?? []), entry]);
    }
    return [...byCategory];
  });

  const current = $derived(router.route.name === "list" ? router.route.slug : null);
</script>

<svelte:window onkeydown={(event) => event.key === "Escape" && (open = false)} />

{#if open}
  <div class="backdrop" role="presentation" onclick={() => (open = false)}></div>
{/if}

<aside class={{ open }}>
  <div class="brand">
    <a href="/"><Logo /> Market Deck</a>
    <button class="button icon-only close" onclick={() => (open = false)} aria-label="Close navigation">
      <X class="icon" aria-hidden="true" />
    </button>
  </div>
  <!-- Following a link closes the drawer; the links themselves handle the keyboard. -->
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
  <nav aria-label="Watchlists" onclick={() => (open = false)}>
    <a href="/" class="link" aria-current={router.route.name === "home" ? "page" : undefined}>
      <LayoutGrid class="icon" aria-hidden="true" /> Overview
    </a>
    {#each groups as [category, lists] (category)}
      <div class="label">{tagLabel(category)}</div>
      {#each lists as [slug, list] (slug)}
        {const stats = $derived(breadth(deck.metrics(slug).data?.tickers ?? [], deck.period))}
        <a href={listPath(slug)} class="link" aria-current={current === slug ? "page" : undefined}>
          <span class="name">{list.shortName}</span>
          <span class={["num", (stats.average ?? 0) < 0 ? "down" : "up"]}>
            {stats.average === null ? "" : percent(stats.average, 1)}
          </span>
          {#if stats.total}
            <span class="breadth" aria-hidden="true">
              <i style:width="{(stats.up / stats.total) * 100}%"></i>
            </span>
          {/if}
        </a>
      {/each}
    {/each}
  </nav>
  {#if auth.isAdmin}
    <button class="link new" onclick={() => (creating = true)}>
      <Plus class="icon" aria-hidden="true" /> New list
    </button>
  {/if}
  <div class="note">Average return, {deck.period}, in {deck.baseCurrency}</div>
  <LegalLinks />
</aside>

{#if creating}
  <ListEditor onclose={() => (creating = false)} />
{/if}

<style>
  aside {
    position: sticky;
    top: 0;
    display: flex;
    flex-direction: column;
    width: var(--sidebar);
    height: 100svh;
    padding-bottom: 20px;
    overflow-y: auto;
    border-right: 1px solid var(--line);
    background: linear-gradient(180deg, rgb(10 24 27 / 0.6), rgb(5 40 40 / 0.35));
  }

  .brand {
    display: flex;
    flex: none;
    align-items: center;
    justify-content: space-between;
    height: var(--topbar);
    margin-bottom: 14px;
    padding: 0 12px 0 20px;
    border-bottom: 1px solid var(--line);
  }

  .brand a {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 15.5px;
    font-weight: 650;
    letter-spacing: -0.015em;
  }

  .label {
    padding: 22px 20px 6px;
  }

  .link {
    position: relative;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 20px 11px;
    color: var(--muted);
  }

  .new {
    margin-top: 12px;
    text-align: left;
  }

  .link:hover {
    color: var(--ink);
    background: var(--hover);
  }

  .link[aria-current] {
    color: var(--ink);
    background: linear-gradient(90deg, rgb(10 182 174 / 0.22), transparent);
    box-shadow: inset 2px 0 var(--mint);
  }

  .name {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .num {
    font-size: 12px;
  }

  .breadth {
    position: absolute;
    inset: auto 20px 5px;
    height: 2px;
    background: rgb(255 122 104 / 0.45);
  }

  .breadth i {
    display: block;
    height: 100%;
    background: var(--up);
    box-shadow: 2px 0 var(--bg);
  }

  .note {
    margin-top: auto;
    padding: 24px 20px 12px;
    font-size: 12px;
    color: var(--faint);
  }

  aside > :global(nav:last-child) {
    padding: 0 20px;
  }

  .close {
    display: none;
  }

  @media (max-width: 900px) {
    .backdrop {
      position: fixed;
      inset: 0;
      z-index: 29;
      background: rgb(2 5 6 / 0.7);
    }

    aside {
      position: fixed;
      inset: 0 auto 0 0;
      z-index: 30;
      width: min(300px, 86vw);
      height: 100dvh;
      background: var(--panel-raised);
      visibility: hidden;
      transform: translateX(-100%);
    }

    aside.open {
      visibility: visible;
      transform: none;
    }

    .close {
      display: inline-flex;
    }
  }
</style>
