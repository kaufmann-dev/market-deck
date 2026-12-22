<script lang="ts">
  import { onMount } from "svelte";
  import { apiFetch } from "./lib/api/client";
  import CommandPalette from "./lib/components/CommandPalette.svelte";
  import ConnectedAppsView from "./lib/components/ConnectedAppsView.svelte";
  import ConsentView from "./lib/components/ConsentView.svelte";
  import HomeView from "./lib/components/HomeView.svelte";
  import ListView from "./lib/components/ListView.svelte";
  import LoginView from "./lib/components/LoginView.svelte";
  import NotFoundView from "./lib/components/NotFoundView.svelte";
  import Sidebar from "./lib/components/Sidebar.svelte";
  import StockView from "./lib/components/StockView.svelte";
  import Tooltip from "./lib/components/Tooltip.svelte";
  import Topbar from "./lib/components/Topbar.svelte";
  import { auth } from "./lib/stores/auth.svelte";
  import { deck } from "./lib/stores/deck.svelte";
  import { router } from "./lib/stores/router.svelte";

  const ACTIVITY_INTERVAL_MS = 5 * 60 * 1000;

  let menuOpen = $state(false);
  let searchOpen = $state(false);
  let lastActivityAt = -Infinity;

  onMount(async () => {
    await auth.restore();
    if (router.route.name === "consent" && !auth.isAdmin) {
      const here = encodeURIComponent(location.pathname + location.search);
      location.replace(`/api/auth/login?return_to=${here}`);
    }
  });

  /** Tells the server that someone is really using the page, which extends the session. */
  function signalActivity(event: Event) {
    if (!auth.currentUser || !event.isTrusted) return;
    if (performance.now() - lastActivityAt < ACTIVITY_INTERVAL_MS) return;
    lastActivityAt = performance.now();
    void apiFetch("/api/auth/activity", {
      method: "POST",
      headers: { "x-marketdeck-user-activity": "1" },
      keepalive: true,
    }).catch(() => {});
  }

  function handleKeydown(event: KeyboardEvent) {
    signalActivity(event);
    if (!auth.currentUser || document.querySelector("dialog[open]")) return;
    const typing = (event.target as Element).matches("input, textarea, select");
    const shortcut = event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey);
    if (shortcut || (event.key === "/" && !typing)) {
      event.preventDefault();
      searchOpen = true;
    }
  }
</script>

<svelte:window
  onpointerdown={signalActivity}
  onkeydown={handleKeydown}
  onclick={router.handleLinkClick}
/>

<Tooltip />

{#if auth.restoring}
  <!-- Stays blank for the moment it takes to restore the session. -->
{:else if router.route.name === "consent"}
  {#if auth.isAdmin}<ConsentView />{/if}
{:else if !auth.currentUser}
  <LoginView />
{:else}
  <div class="shell">
    <Sidebar bind:open={menuOpen} />
    <div class="content">
      <Topbar onsearch={() => (searchOpen = true)} onmenu={() => (menuOpen = true)} />
      <main class="page">
        {#if deck.error}
          <div class="notice" role="alert">
            The watchlists could not be loaded: {deck.error}
            <button class="button" onclick={deck.init}>Try again</button>
          </div>
        {:else if router.route.name === "home"}
          <HomeView />
        {:else if router.route.name === "list"}
          {#if deck.lists[router.route.slug]}
            {#key router.route.slug}
              <ListView slug={router.route.slug} />
            {/key}
          {:else if deck.ready}
            <NotFoundView
              title="List not found"
              message="There is no watchlist at this address. It may have been deleted."
            />
          {/if}
        {:else if router.route.name === "stock"}
          {#key router.route.symbol}
            <StockView symbol={router.route.symbol} />
          {/key}
        {:else if router.route.name === "apps" && auth.isAdmin}
          <ConnectedAppsView />
        {:else}
          <NotFoundView
            title="Page not found"
            message="This page doesn't exist. It may have been moved, or the address has a typo."
          />
        {/if}
      </main>
    </div>
  </div>
  {#if searchOpen}
    <CommandPalette onclose={() => (searchOpen = false)} />
  {/if}
{/if}

<style>
  .shell {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
  }

  .content {
    min-width: 0;
    overflow-x: clip;
  }

  main {
    padding-block: 28px 64px;
  }

  @media (max-width: 900px) {
    .shell {
      grid-template-columns: minmax(0, 1fr);
    }

    main {
      padding-top: 20px;
    }
  }
</style>
