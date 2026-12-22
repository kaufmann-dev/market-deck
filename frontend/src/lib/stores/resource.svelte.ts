import { ApiError, apiJson } from "../api/client";

/** One GET endpoint's data with its loading and error state. */
export class Resource<T> {
  data = $state.raw<T | null>(null);
  error = $state.raw<{ message: string; notFound: boolean } | null>(null);
  loading = $state(false);
  #url: string;

  constructor(url: string) {
    this.#url = url;
  }

  load = async (): Promise<void> => {
    if (this.loading) return;
    this.loading = true;
    this.error = null;
    try {
      this.data = await apiJson<T>(this.#url);
    } catch (error) {
      this.error = {
        message: error instanceof Error ? error.message : String(error),
        notFound: error instanceof ApiError && error.status === 404,
      };
    } finally {
      this.loading = false;
    }
  };
}

const MAX_AGE_MS = 10 * 60 * 1000;
const cache = new Map<string, { resource: Resource<unknown>; since: number }>();

/** The shared resource for a URL, loaded on first use and again once it is old. */
export function resource<T>(url: string): Resource<T> {
  let entry = cache.get(url);
  if (!entry) {
    entry = { resource: new Resource<unknown>(url), since: -Infinity };
    cache.set(url, entry);
  }
  if (entry.resource.error || performance.now() - entry.since > MAX_AGE_MS) {
    entry.since = performance.now();
    void entry.resource.load();
  }
  return entry.resource as Resource<T>;
}
