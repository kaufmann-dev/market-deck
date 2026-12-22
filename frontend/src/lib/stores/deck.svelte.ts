import { SvelteMap } from "svelte/reactivity";
import { apiJson, del, putJson } from "../api/client";
import type { InitResponse, ListInfo, MetricsResponse, Period, TickerMetrics } from "../api/types";
import { auth } from "./auth.svelte";
import { router } from "./router.svelte";

export const CURRENCIES = ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "CNY"];

interface MetricsState {
  data: MetricsResponse | null;
  loading: boolean;
  error: string | null;
}

const EMPTY: MetricsState = { data: null, loading: false, error: null };

/** All watchlists with their metrics, and the view settings shared by every screen. */
class Deck {
  lists = $state.raw<Record<string, ListInfo>>({});
  /** True once the lists are known, so an unknown address can be told from a pending one. */
  ready = $state(false);
  error = $state<string | null>(null);
  period = $state<Period>("3M");
  /** How many of the best tickers a list page puts on the podium. */
  topN = $state(3);
  baseCurrency = $state("EUR");

  #metrics = new SvelteMap<string, MetricsState>();
  #pending = new Map<string, Promise<void>>();
  /** Incremented when loaded metrics become invalid, so late responses are dropped. */
  #generation = 0;

  /** Every ticker with metrics, once per symbol, whatever lists it is in. */
  tickers = $derived.by(() => {
    const bySymbol = new Map<string, TickerMetrics>();
    for (const slug of Object.keys(this.lists)) {
      for (const ticker of this.#metrics.get(slug)?.data?.tickers ?? []) {
        if (!ticker.problem && !bySymbol.has(ticker.symbol)) bySymbol.set(ticker.symbol, ticker);
      }
    }
    return [...bySymbol.values()];
  });

  metrics(slug: string): MetricsState {
    return this.#metrics.get(slug) ?? EMPTY;
  }

  listsWith(symbol: string): [string, ListInfo][] {
    return Object.entries(this.lists).filter(([, list]) =>
      list.items.some((item) => item.ticker === symbol),
    );
  }

  init = async (): Promise<void> => {
    this.error = null;
    try {
      const { lists, settings } = await apiJson<InitResponse>("/api/init");
      this.lists = lists;
      this.baseCurrency = settings.GLOBAL_BASE_CURRENCY ?? this.baseCurrency;
      this.ready = true;
      void this.#loadAll();
    } catch (error) {
      this.error = error instanceof Error ? error.message : String(error);
    }
  };

  /** Load every list, the open one first. One at a time, because each may need a
   * hundred requests to Yahoo. */
  async #loadAll(): Promise<void> {
    const generation = this.#generation;
    const open = router.route.name === "list" ? router.route.slug : null;
    const slugs = Object.keys(this.lists).sort((a, b) => Number(b === open) - Number(a === open));
    for (const slug of slugs) {
      if (generation !== this.#generation) return;
      await this.load(slug);
    }
  }

  load(slug: string, { force = false } = {}): Promise<void> {
    const pending = this.#pending.get(slug);
    if (pending) return pending;
    if (this.metrics(slug).data && !force) return Promise.resolve();

    const generation = this.#generation;
    const request = this.#fetch(slug, generation).finally(() => {
      if (this.#pending.get(slug) === request) this.#pending.delete(slug);
    });
    this.#pending.set(slug, request);
    return request;
  }

  async #fetch(slug: string, generation: number): Promise<void> {
    const previous = this.metrics(slug).data;
    this.#metrics.set(slug, { data: previous, loading: true, error: null });
    let next: MetricsState;
    try {
      const url = `/api/lists/${encodeURIComponent(slug)}/metrics?base=${this.baseCurrency}`;
      next = { data: await apiJson<MetricsResponse>(url), loading: false, error: null };
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      next = { data: previous, loading: false, error: message };
    }
    if (generation === this.#generation) this.#metrics.set(slug, next);
  }

  /** Reload the lists after an edit, and the metrics of the list that changed. */
  async reload(changed?: string): Promise<void> {
    const { lists } = await apiJson<InitResponse>("/api/init");
    this.lists = lists;
    if (changed && lists[changed]) await this.load(changed, { force: true });
  }

  /** Admins set the currency for everyone; a demo session only changes its own view. */
  async setBaseCurrency(value: string): Promise<void> {
    if (auth.isAdmin) await putJson("/api/settings/GLOBAL_BASE_CURRENCY", { value });
    this.baseCurrency = value;
    this.#restart();
  }

  async refreshPrices(): Promise<void> {
    await del("/api/prices/cache");
    this.#restart();
  }

  #restart(): void {
    this.#generation += 1;
    this.#pending.clear();
    this.#metrics.clear();
    void this.#loadAll();
  }
}

export const deck = new Deck();
