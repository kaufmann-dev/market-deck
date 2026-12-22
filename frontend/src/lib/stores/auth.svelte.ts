import { apiJson, setUnauthorizedHandler } from "../api/client";
import type { CurrentUser } from "../api/types";
import { deck } from "./deck.svelte";

class AuthStore {
  currentUser = $state<CurrentUser | null>(null);
  /** true while the cookie-backed session is being restored on startup */
  restoring = $state(true);

  get isAdmin(): boolean {
    return this.currentUser?.role === "admin";
  }

  get isDemo(): boolean {
    return this.currentUser?.role === "demo";
  }

  get sessionLabel(): string {
    if (this.isDemo) return "Demo";
    return this.currentUser?.displayName || "Admin";
  }

  /** Restore the cookie-backed session on app start. */
  async restore(): Promise<void> {
    try {
      this.#enter(await apiJson<CurrentUser>("/api/auth/me"));
    } catch {
      this.currentUser = null;
    } finally {
      this.restoring = false;
    }
  }

  async loginAsDemo(): Promise<void> {
    this.#enter(await apiJson<CurrentUser>("/api/auth/demo-login", { method: "POST" }));
  }

  #enter(user: CurrentUser): void {
    this.currentUser = user;
    void deck.init();
  }

  expire(): void {
    this.currentUser = null;
  }
}

export const auth = new AuthStore();

setUnauthorizedHandler(() => auth.expire());
