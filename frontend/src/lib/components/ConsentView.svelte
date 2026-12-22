<script lang="ts">
  import { Check } from "@lucide/svelte";
  import { postJson } from "../api/client";
  import type { AuthorizationRequest } from "../api/types";
  import { auth } from "../stores/auth.svelte";
  import { resource } from "../stores/resource.svelte";
  import Logo from "./Logo.svelte";

  /** Shown when an AI app asks for access; the server signs the request it refers to. */
  const request = new URLSearchParams(location.search).get("request") ?? "";
  const pending = resource<AuthorizationRequest>(`/api/oauth/authorization?request=${encodeURIComponent(request)}`);

  let deciding = $state(false);
  let error = $state("");

  async function decide(accept: boolean) {
    deciding = true;
    error = "";
    try {
      const { redirectUrl } = await postJson<{ redirectUrl: string }>("/api/oauth/authorization", {
        request,
        accept,
      });
      location.assign(redirectUrl);
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      deciding = false;
    }
  }
</script>

<svelte:head><title>Allow access · Market Deck</title></svelte:head>

<main>
  <div class="brand"><Logo size={26} /> Market Deck</div>
  <section class="panel">
    {#if pending.data}
      <h1>Allow {pending.data.name} to use Market Deck?</h1>
      <p>It will be able to:</p>
      <ul>
        {#each pending.data.access as access (access)}
          <li><Check class="icon" aria-hidden="true" /> {access}</li>
        {/each}
      </ul>
      <dl>
        <div><dt>Signed in as</dt><dd>{auth.sessionLabel}</dd></div>
        <div><dt>Returns to</dt><dd class="num">{pending.data.redirectTarget}</dd></div>
      </dl>
      {#if error}<p class="notice" role="alert">{error}</p>{/if}
      <div class="actions">
        <button class="button" onclick={() => decide(false)} disabled={deciding}>Deny</button>
        <button class="button primary" onclick={() => decide(true)} disabled={deciding}>Allow</button>
      </div>
      <p class="hint">Only allow apps you started connecting yourself. You can revoke access under Connected apps in the account menu.</p>
    {:else if pending.error}
      <h1>This request can't be completed</h1>
      <p>{pending.error.message}</p>
      <div class="actions">
        <a class="button" href="/">Open Market Deck</a>
        <button class="button" onclick={pending.load}>Try again</button>
      </div>
    {:else}
      <span class="loading">Loading the request</span>
    {/if}
  </section>
</main>

<style>
  main {
    display: grid;
    align-content: center;
    justify-content: center;
    grid-template-columns: minmax(0, 480px);
    gap: 20px;
    min-height: 100svh;
    padding: 24px 16px;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 16px;
    font-weight: 650;
  }

  section {
    display: grid;
    gap: 16px;
    padding: 28px;
  }

  h1 {
    font-size: 24px;
    overflow-wrap: anywhere;
  }

  p,
  dt {
    color: var(--muted);
  }

  ul {
    display: grid;
    gap: 10px;
    list-style: none;
  }

  li {
    display: flex;
    gap: 10px;
  }

  li > :global(.icon) {
    margin-top: 3px;
    color: var(--mint);
  }

  dl {
    display: grid;
    gap: 6px;
    padding: 14px 0;
    font-size: 13px;
    border-block: 1px solid var(--line);
  }

  dl div {
    display: grid;
    grid-template-columns: 110px minmax(0, 1fr);
  }

  dd {
    overflow-wrap: anywhere;
  }

  .actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }

  .actions .button {
    min-height: 44px;
  }

  .hint {
    font-size: 12.5px;
  }
</style>
