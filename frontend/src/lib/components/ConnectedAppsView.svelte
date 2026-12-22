<script lang="ts">
  import { Check, Copy } from "@lucide/svelte";
  import { del } from "../api/client";
  import type { ConnectedApp, ConnectedApps } from "../api/types";
  import { isoDate } from "../format";
  import { resource } from "../stores/resource.svelte";
  import ConfirmButton from "./ConfirmButton.svelte";

  const connected = resource<ConnectedApps>("/api/oauth/apps");
  // An app may have been approved in another tab since the last visit.
  void connected.load();

  let copied = $state(false);
  let error = $state("");
  let revoking = $state<string | null>(null);

  async function copy(url: string) {
    error = "";
    try {
      await navigator.clipboard.writeText(url);
      copied = true;
      setTimeout(() => (copied = false), 2000);
    } catch {
      error = "The browser did not allow copying. Select the address and copy it yourself.";
    }
  }

  async function revoke(app: ConnectedApp) {
    revoking = app.clientId;
    error = "";
    try {
      await del(`/api/oauth/apps/${encodeURIComponent(app.clientId)}`);
    } catch (e) {
      error = `${app.name} could not be disconnected: ${e instanceof Error ? e.message : e}`;
    }
    await connected.load();
    revoking = null;
  }
</script>

<svelte:head><title>Connected apps · Market Deck</title></svelte:head>

<header>
  <h1>Connected apps</h1>
  <p class="muted">Let an AI app read your watchlists and edit them for you.</p>
</header>

{#if error}<p class="notice" role="alert">{error}</p>{/if}

{#if connected.data}
  {const { mcpUrl, apps } = $derived(connected.data)}
  <section class="panel">
    <h2 class="section-title">MCP server</h2>
    <p>
      Add this URL as a remote MCP server (Streamable HTTP). The app opens a browser window where you sign in
      with Pocket ID and approve its access. No API key is needed.
    </p>
    <div class="copy">
      <!-- svelte-ignore a11y_no_noninteractive_tabindex (scrolls sideways on small screens) -->
      <code tabindex="0" aria-label="MCP server URL">{mcpUrl}</code>
      <button class="button" onclick={() => copy(mcpUrl)}>
        {#if copied}<Check class="icon" aria-hidden="true" />{:else}<Copy class="icon" aria-hidden="true" />{/if}
        <span role="status">{copied ? "Copied" : "Copy"}</span>
      </button>
    </div>
  </section>

  <section class="panel">
    <h2 class="section-title">Apps with access</h2>
    {#if apps.length}
      <p>Revoking stops an app at its next request. It can only come back if you approve it again.</p>
      <div class="scroll">
        <table>
          <thead>
            <tr><th>App</th><th>Access</th><th>Authorized</th><th><span class="sr-only">Revoke</span></th></tr>
          </thead>
          <tbody>
            {#each apps as app (app.clientId)}
              <tr>
                <th scope="row">
                  {#if app.uri?.startsWith("http")}
                    <a href={app.uri} target="_blank" rel="noopener noreferrer">{app.name}</a>
                  {:else}{app.name}{/if}
                </th>
                <td>{#each app.access as access (access)}<div>{access}</div>{/each}</td>
                <td class="date">{isoDate(app.authorizedAt.slice(0, 10))}</td>
                <td class="action">
                  {#if revoking === app.clientId}
                    Revoking…
                  {:else}
                    <ConfirmButton
                      question="{app.name} loses access at once."
                      confirm="Revoke"
                      onconfirm={() => revoke(app)}
                    >
                      Revoke
                    </ConfirmButton>
                  {/if}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else}
      <p>No app is connected yet. Add the URL above to one, and it appears here once you approve it.</p>
    {/if}
  </section>
{:else if connected.error}
  <div class="notice" role="alert">
    Connected apps could not be loaded: {connected.error.message}
    <button class="button" onclick={connected.load}>Try again</button>
  </div>
{:else}
  <span class="loading">Loading connected apps</span>
{/if}

<style>
  header,
  .notice {
    margin-bottom: 20px;
  }

  header p {
    margin-top: 8px;
  }

  section {
    max-width: 1240px;
    margin-bottom: 20px;
    padding: 20px;
  }

  section p {
    max-width: 78ch;
    margin-top: 12px;
    color: var(--muted);
  }

  .copy {
    display: flex;
    gap: 8px;
    margin-top: 16px;
  }

  code {
    flex: 1;
    min-width: 0;
    padding: 0 12px;
    overflow-x: auto;
    font: 13px/34px var(--mono);
    white-space: nowrap;
    user-select: all;
    background: var(--bg);
    border: 1px solid var(--line-strong);
  }

  .copy .button {
    min-width: 100px;
  }

  .scroll {
    margin-top: 16px;
    overflow-x: auto;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }

  th,
  td {
    padding: 12px 20px 12px 0;
    text-align: left;
    vertical-align: top;
    border-bottom: 1px solid var(--line);
  }

  tbody tr:last-child > * {
    padding-bottom: 0;
    border-bottom: 0;
  }

  thead th {
    padding-block: 8px;
    font-size: 12px;
    font-weight: 500;
    color: var(--muted);
  }

  tbody th {
    min-width: 150px;
    font-weight: 600;
  }

  a:hover {
    color: var(--mint);
  }

  td {
    min-width: 170px;
    color: var(--muted);
  }

  .date {
    min-width: 0;
    white-space: nowrap;
  }

  .action {
    padding-right: 0;
    text-align: right;
  }

  .action :global(.confirm) {
    flex-wrap: nowrap;
  }
</style>
