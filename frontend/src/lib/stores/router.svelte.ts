import { tick } from "svelte";
import { prefersReducedMotion } from "svelte/motion";

export type Route =
  | { name: "home" }
  | { name: "list"; slug: string }
  | { name: "stock"; symbol: string }
  | { name: "apps" }
  | { name: "consent" }
  | { name: "notFound" };

export const listPath = (slug: string) => `/list/${encodeURIComponent(slug)}`;
export const stockPath = (symbol: string) => `/stock/${encodeURIComponent(symbol)}`;

function decodePart(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}

function parsePath(pathname: string): Route {
  const [section, value, ...rest] = pathname.split("/").filter(Boolean);
  if (!section) return { name: "home" };
  if (pathname === "/apps") return { name: "apps" };
  if (pathname === "/oauth/consent") return { name: "consent" };
  if (value && !rest.length) {
    if (section === "list") return { name: "list", slug: decodePart(value) };
    if (section === "stock") return { name: "stock", symbol: decodePart(value).toUpperCase() };
  }
  return { name: "notFound" };
}

class Router {
  route = $state.raw<Route>(parsePath(location.pathname));

  constructor() {
    addEventListener("popstate", () => this.#show());
  }

  navigate(path: string): void {
    if (location.pathname !== path) history.pushState({}, "", path);
    this.#show(() => scrollTo(0, 0));
  }

  #show(shown = () => {}): void {
    const update = async () => {
      this.route = parsePath(location.pathname);
      await tick();
      shown();
    };
    if (document.startViewTransition && !prefersReducedMotion.current) {
      document.startViewTransition(update);
    } else {
      void update();
    }
  }

  /** Window click handler that turns plain clicks on internal links into client navigation. */
  handleLinkClick = (event: MouseEvent): void => {
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    const link = (event.target as Element).closest?.<HTMLAnchorElement>('a[href^="/"]:not([href^="/api/"])');
    if (!link || link.target) return;
    event.preventDefault();
    this.navigate(link.pathname);
  };
}

export const router = new Router();
