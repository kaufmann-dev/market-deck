import type { ListInfo } from "./api/types";

export type Rgb = [number, number, number];

/** Diverging ramp: slate around zero, stronger green or red with the size of the move.
 * Every step is dark enough for the light text of the app. */
const FLAT: Rgb = [40, 53, 58];
const UP: Rgb[] = [FLAT, [17, 82, 68], [18, 130, 94]];
const DOWN: Rgb[] = [FLAT, [104, 42, 45], [190, 58, 54]];
const UNKNOWN: Rgb = [28, 36, 41];

/** Line colors for compared tickers; validated for color blindness on the dark surface. */
export const SERIES = ["#12b88f", "#d98a1f", "#5b8def", "#d65db1", "#8f9f2f"];

/** Color of a return, where `scale` is the return that gets the full color. */
export function returnColor(value: number | null, scale: number): Rgb {
  if (value === null) return UNKNOWN;
  const stops = value >= 0 ? UP : DOWN;
  const position = Math.min(Math.abs(value) / scale, 1) * (stops.length - 1);
  const index = Math.min(Math.floor(position), stops.length - 2);
  const mix = position - index;
  return stops[index].map((from, i) => from + (stops[index + 1][i] - from) * mix) as Rgb;
}

export const css = (rgb: Rgb): string => `rgb(${rgb.map(Math.round).join(" ")})`;

export function tagColor(list: ListInfo, tag: string): string {
  return list.tags.find((item) => item.tag === tag)?.text ?? "#93a5a6";
}
