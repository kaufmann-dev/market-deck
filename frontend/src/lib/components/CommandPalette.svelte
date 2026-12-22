<script lang="ts">
  import { LayoutGrid, Search } from "@lucide/svelte";
  import { apiJson } from "../api/client";
  import type { SearchQuote } from "../api/types";
  import { percent } from "../format";
  import { deck } from "../stores/deck.svelte";
  import { listPath, router, stockPath } from "../stores/router.svelte";
  import Dialog from "./Dialog.svelte";

  let { onclose }: { onclose: () => void } = $props();

  interface Result {
    path: string;
    title: string;
    detail: string;
    change?: number | null;
    list?: boolean;
  }

  let query = $state("");
  let active = $state(0);
  let remote = $state.raw<{ term: string; quotes: SearchQuote[]; error: string }>({
    term: "",
    quotes: [],
    error: "",
  });

  const term = $derived(query.trim().toLowerCase());
  const searching = $derived(term.length >= 2 && remote.term !== term);

  /** Your own lists and stocks answer instantly; Yahoo fills in the rest. */
  const local = $derived.by((): Result[] => {
    const lists = Object.entries(deck.lists)
      .filter(([, list]) => `${list.name} ${list.shortName}`.toLowerCase().includes(term))
      .map(([slug, list]) => ({
        path: listPath(slug),
        title: list.name,
        detail: `List, ${list.items.length} tickers`,
        list: true,
      }));
    if (!term) return lists;

    const position = (text: string) => (text.toLowerCase().startsWith(term) ? 0 : 1);
    const stocks = deck.tickers
      .filter((t) => `${t.symbol} ${t.name}`.toLowerCase().includes(term))
      .sort((a, b) => position(a.symbol) - position(b.symbol) || position(a.name) - position(b.name))
      .slice(0, 6)
      .map((t) => ({
        path: stockPath(t.symbol),
        title: t.name,
        detail: t.symbol,
        change: t.returns["1D"].ret,
      }));
    return [...lists.slice(0, 3), ...stocks];
  });

  const results = $derived.by((): Result[] => {
    const known = new Set(local.map((result) => result.path));
    const found = remote.quotes
      .map((quote) => ({
        path: stockPath(quote.symbol),
        title: quote.name,
        detail: [quote.symbol, quote.type, quote.exchange].filter(Boolean).join(" · "),
      }))
      .filter((result) => !known.has(result.path));
    return term.length >= 2 ? [...local, ...found] : local;
  });

  let timer: ReturnType<typeof setTimeout>;

  function handleInput() {
    active = 0;
    clearTimeout(timer);
    const wanted = term;
    if (wanted.length < 2) return;
    timer = setTimeout(async () => {
      let next = { term: wanted, quotes: [] as SearchQuote[], error: "" };
      try {
        const url = `/api/search?q=${encodeURIComponent(wanted)}`;
        next.quotes = (await apiJson<{ quotes: SearchQuote[] }>(url)).quotes;
      } catch (error) {
        next.error = error instanceof Error ? error.message : String(error);
      }
      if (wanted === term) remote = next;
    }, 180);
  }

  function open(result: Result | undefined) {
    if (!result) return;
    onclose();
    router.navigate(result.path);
  }

  function handleKeydown(event: KeyboardEvent) {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if (step && results.length) {
      active = (active + step + results.length) % results.length;
      document.getElementById(`result-${active}`)?.scrollIntoView({ block: "nearest" });
    } else if (event.key === "Enter") {
      open(results[active]);
    } else {
      return;
    }
    event.preventDefault();
  }
</script>

<Dialog title="Search" variant="palette" {onclose}>
  <div class="query">
    <Search class="icon" aria-hidden="true" />
    <!-- svelte-ignore a11y_autofocus -->
    <input
      autofocus
      bind:value={query}
      oninput={handleInput}
      onkeydown={handleKeydown}
      placeholder="Company, symbol, or list"
      aria-label="Search"
      role="combobox"
      aria-expanded="true"
      aria-controls="results"
      aria-activedescendant={results.length ? `result-${active}` : undefined}
      autocomplete="off"
      spellcheck="false"
    />
  </div>
  <div class="results" id="results" role="listbox" aria-label="Results">
    {#each results as result, index (result.path)}
      <!-- The input keeps the focus and handles the keyboard. -->
      <!-- svelte-ignore a11y_click_events_have_key_events -->
      <div
        id="result-{index}"
        role="option"
        tabindex="-1"
        aria-selected={index === active}
        onpointermove={() => (active = index)}
        onclick={() => open(result)}
      >
        {#if result.list}<LayoutGrid class="icon" aria-hidden="true" />{/if}
        <span class="title">{result.title}</span>
        <span class="detail">{result.detail}</span>
        {#if result.change != null}
          <span class={["num", result.change < 0 ? "down" : "up"]}>{percent(result.change)}</span>
        {/if}
      </div>
    {/each}
  </div>
  <div class="status" role="status">
    {#if remote.error && !searching}
      Yahoo search failed: {remote.error}
    {:else if searching}
      Searching Yahoo Finance…
    {:else if term && !results.length}
      {term.length < 2 ? "Type one more letter to search Yahoo Finance." : `Nothing found for “${query.trim()}”.`}
    {:else}
      ↑ ↓ to choose, Enter to open, Esc to close
    {/if}
  </div>
</Dialog>

<style>
  .query {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 0 20px;
    font-size: 18px;
    border-bottom: 1px solid var(--line);
  }

  input {
    flex: 1;
    min-width: 0;
    height: 62px;
    background: none;
    border: 0;
    outline: 0;
  }

  input::placeholder {
    color: var(--faint);
  }

  .results {
    max-height: min(52dvh, 460px);
    overflow-y: auto;
  }

  [role="option"] {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 11px 20px;
    cursor: pointer;
  }

  [aria-selected="true"] {
    background: linear-gradient(90deg, rgb(10 182 174 / 0.28), rgb(10 182 174 / 0.06));
    box-shadow: inset 2px 0 var(--mint);
  }

  .title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 550;
  }

  .detail {
    margin-right: auto;
    color: var(--muted);
    font-size: 12.5px;
    white-space: nowrap;
  }

  .status {
    padding: 10px 20px;
    font-size: 12.5px;
    color: var(--muted);
    border-top: 1px solid var(--line);
  }
</style>
