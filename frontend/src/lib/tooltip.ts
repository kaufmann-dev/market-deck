/** Attributes that give an element a hover text: `<a {...tip("…")}>`. Tooltip.svelte shows it.
 * The first of several lines is the heading. */
export function tip(text: string | undefined) {
  return { "data-tip": text, "aria-description": text?.replaceAll("\n", ": ") };
}
