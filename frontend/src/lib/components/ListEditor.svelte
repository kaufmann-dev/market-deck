<script lang="ts">
  import { Plus, Trash2 } from "@lucide/svelte";
  import { apiJson, del, postJson, putJson } from "../api/client";
  import type { SearchQuote, TickerItem } from "../api/types";
  import { tagColors } from "../color";
  import { deck } from "../stores/deck.svelte";
  import { listPath, router } from "../stores/router.svelte";
  import ConfirmButton from "./ConfirmButton.svelte";
  import Dialog from "./Dialog.svelte";

  /** Without a slug, the dialog creates a new list. */
  let { slug, onclose }: { slug?: string; onclose: () => void } = $props();

  const id = $props.id();
  const list = $derived(slug ? deck.lists[slug] : undefined);
  const base = $derived(`/api/lists/${encodeURIComponent(slug ?? "")}`);
  const categories = $derived([...new Set(Object.values(deck.lists).map((other) => other.category))]);

  // The form starts from the stored values and is saved as a whole.
  // svelte-ignore state_referenced_locally
  let form = $state({
    name: list?.name ?? "",
    short_name: list?.shortName ?? "",
    category: list?.category ?? "",
    description: list?.description ?? "",
    show_tag: list?.showTag ?? true,
  });

  let busy = $state(false);
  let error = $state("");
  let done = $state("");

  /** Run one change, reload the list, and say what happened. */
  async function change(action: () => Promise<unknown>, message: string): Promise<boolean> {
    busy = true;
    error = done = "";
    try {
      await action();
      await deck.reload(slug);
      done = message;
      return true;
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      return false;
    } finally {
      busy = false;
    }
  }

  async function saveDetails(event: SubmitEvent) {
    event.preventDefault();
    if (slug) {
      await change(() => putJson(base, form), "Details saved.");
      return;
    }
    let created = "";
    const ok = await change(async () => {
      created = (await postJson<{ slug: string }>("/api/lists", form)).slug;
    }, "");
    if (ok) {
      onclose();
      router.navigate(listPath(created));
    }
  }

  async function deleteList() {
    const path = base;
    busy = true;
    try {
      await del(path);
      onclose();
      router.navigate("/");
      await deck.reload();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
      busy = false;
    }
  }

  let query = $state("");
  let newTag = $state("");
  let quotes = $state.raw<SearchQuote[]>([]);
  let searched = $state("");
  let timer: ReturnType<typeof setTimeout>;

  const present = $derived(new Set(list?.items.map((item) => item.ticker)));

  function search() {
    clearTimeout(timer);
    const term = query.trim();
    if (term.length < 2) {
      quotes = [];
      searched = "";
      return;
    }
    timer = setTimeout(async () => {
      try {
        const url = `/api/search?q=${encodeURIComponent(term)}`;
        const result = await apiJson<{ quotes: SearchQuote[] }>(url);
        if (term !== query.trim()) return;
        quotes = result.quotes;
        searched = term;
      } catch (e) {
        error = `Search failed: ${e instanceof Error ? e.message : e}`;
      }
    }, 250);
  }

  async function add(quote: SearchQuote) {
    await change(
      () => postJson(`${base}/tickers`, { symbol: quote.symbol, tag: newTag }),
      `${quote.name} added.`,
    );
  }

  function saveTicker(item: TickerItem, field: "name" | "tag", input: HTMLInputElement) {
    const value = input.value.trim();
    if (value === item[field]) return;
    if (field === "name" && !value) {
      input.value = item.name;
      return;
    }
    void change(() => putJson(`/api/tickers/${item.id}`, { [field]: value }), `${item.ticker} saved.`);
  }

  const tickerCount = (count: number) => `${count} ticker${count === 1 ? "" : "s"}`;
  const tagUrl = (tag: string) => `${base}/tags/${encodeURIComponent(tag)}`;
  const usedBy = (tag: string) => list?.items.filter((item) => item.tag === tag).length ?? 0;
</script>

<Dialog title={list ? `Edit ${list.name}` : "New list"} variant="side" {onclose}>
  <div class={["feedback", { quiet: !error && !busy && !done }]} role="status">
    {#if error}<span class="down">{error}</span>{:else if busy}Saving…{:else}{done}{/if}
  </div>

  <form onsubmit={saveDetails}>
    <label class="field">
      Name
      <input class="input" bind:value={form.name} required />
    </label>
    <label class="field">
      Short name, for the navigation
      <input class="input" bind:value={form.short_name} required />
    </label>
    <label class="field">
      Category
      <input class="input" bind:value={form.category} list="{id}-categories" placeholder="Other" />
      <datalist id="{id}-categories">
        {#each categories as category (category)}<option value={category}></option>{/each}
      </datalist>
    </label>
    <label class="field wide">
      Description
      <textarea class="input" rows="2" bind:value={form.description}></textarea>
    </label>
    <label class="check">
      <input type="checkbox" bind:checked={form.show_tag} /> Group and filter by tag
    </label>
    <button class="button primary" disabled={busy}>{list ? "Save details" : "Create list"}</button>
  </form>

  {#if list}
    <section>
      <h3 class="section-title">Tickers</h3>
      <div class="add">
        <label class="field">
          Search Yahoo Finance to add one
          <input
            class="input"
            bind:value={query}
            oninput={search}
            placeholder="Company or symbol"
            autocomplete="off"
          />
        </label>
        <label class="field">
          Tag for it
          <input class="input" bind:value={newTag} list="{id}-tags" placeholder="None" />
        </label>
      </div>
      <datalist id="{id}-tags">
        {#each list.tags as { tag } (tag)}<option value={tag}></option>{/each}
      </datalist>
      {#if searched}
        <ul class="found">
          {#each quotes as quote (quote.symbol)}
            <li>
              <span>
                {quote.name}
                <small class="muted">{quote.symbol}{quote.exchange ? ` · ${quote.exchange}` : ""}</small>
              </span>
              {#if present.has(quote.symbol)}
                <span class="muted">In the list</span>
              {:else}
                <button class="button" onclick={() => add(quote)} disabled={busy}>
                  <Plus class="icon" aria-hidden="true" /> Add
                </button>
              {/if}
            </li>
          {:else}
            <li class="muted">Nothing found for “{searched}”.</li>
          {/each}
        </ul>
      {/if}

      <ul class="tickers">
        {#each list.items as item (item.id)}
          <li>
            <span class="num symbol">{item.ticker}</span>
            <input
              class="input"
              value={item.name}
              aria-label="Name of {item.ticker}"
              onchange={(event) => saveTicker(item, "name", event.currentTarget)}
            />
            <input
              class="input"
              value={item.tag}
              list="{id}-tags"
              placeholder="No tag"
              aria-label="Tag of {item.ticker}"
              onchange={(event) => saveTicker(item, "tag", event.currentTarget)}
            />
            <ConfirmButton
              question="Remove?"
              label="Remove {item.ticker}"
              onconfirm={() => change(() => del(`/api/tickers/${item.id}`), `${item.ticker} removed.`)}
            >
              <Trash2 class="icon" aria-hidden="true" />
            </ConfirmButton>
          </li>
        {/each}
      </ul>
    </section>

    {#if list.tags.length}
      <section>
        <h3 class="section-title">Tags</h3>
        <ul class="tickers">
          {#each list.tags as tag (tag.tag)}
            <li class="tag-row">
              <input
                type="color"
                value={tag.text.startsWith("#") ? tag.text : "#77e29f"}
                aria-label="Color of {tag.tag}"
                onchange={(event) => {
                  const colors = tagColors(event.currentTarget.value);
                  void change(() => putJson(tagUrl(tag.tag), colors), `Color of ${tag.tag} saved.`);
                }}
              />
              <span>{tag.tag}</span>
              <span class="muted">{tickerCount(usedBy(tag.tag))}</span>
              <ConfirmButton
                question={usedBy(tag.tag) ? "Its tickers lose the tag." : "Delete?"}
                label="Delete tag {tag.tag}"
                onconfirm={() => change(() => del(tagUrl(tag.tag)), `Tag ${tag.tag} deleted.`)}
              >
                <Trash2 class="icon" aria-hidden="true" />
              </ConfirmButton>
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    <section class="end">
      <ConfirmButton
        question="Delete this list and its {tickerCount(list.items.length)} for good?"
        onconfirm={deleteList}
      >
        <Trash2 class="icon" aria-hidden="true" /> Delete list
      </ConfirmButton>
    </section>
  {/if}
</Dialog>

<style>
  .feedback {
    position: sticky;
    top: -22px;
    z-index: 2;
    min-height: 32px;
    padding: 4px 0;
    color: var(--mint);
    background: var(--panel-raised);
  }

  .quiet {
    background: none;
  }

  .field,
  .check {
    font-size: 13px;
    color: var(--muted);
  }

  .field .input {
    font-size: 14px;
    color: var(--ink);
  }

  form {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 190px), 1fr));
    gap: 16px;
  }

  .wide {
    grid-column: 1 / -1;
  }

  textarea {
    resize: vertical;
  }

  .check {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .check input {
    width: 18px;
    height: 18px;
    accent-color: var(--teal);
  }

  form .button {
    justify-self: end;
    grid-column: -2 / -1;
  }

  section {
    margin-top: 32px;
  }

  .add {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: 12px;
    margin: 16px 0;
  }

  ul {
    display: grid;
    gap: 6px;
    list-style: none;
  }

  .found {
    margin-bottom: 20px;
    border: 1px solid var(--line-strong);
  }

  .found li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    min-height: 48px;
    padding: 6px 12px;
  }

  .found small {
    display: block;
  }

  .tickers li {
    display: grid;
    grid-template-columns: 92px minmax(0, 1.6fr) minmax(0, 1fr) auto;
    align-items: center;
    gap: 8px;
  }

  .tickers .tag-row {
    grid-template-columns: 40px minmax(0, 1fr) auto auto;
    margin-top: 6px;
  }

  .symbol {
    overflow: hidden;
    text-overflow: ellipsis;
    font-size: 12.5px;
  }

  input[type="color"] {
    width: 36px;
    height: 32px;
    padding: 2px;
    background: none;
    border: 1px solid var(--line-strong);
    cursor: pointer;
  }

  .end {
    display: flex;
    justify-content: flex-end;
    padding-top: 20px;
    border-top: 1px solid var(--line);
  }

  @media (max-width: 620px) {
    .tickers li:not(.tag-row) {
      grid-template-columns: minmax(0, 1fr) auto;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--line);
    }

    .tickers li:not(.tag-row) .input {
      grid-column: 1 / -1;
    }

    .tickers li:not(.tag-row) .symbol {
      order: -2;
    }

    .tickers li:not(.tag-row) :global(.danger),
    .tickers li:not(.tag-row) :global(.confirm) {
      order: -1;
    }
  }
</style>
