import type { ListInfo } from "./api/types";

export type Rgb = [number, number, number];

/** Diverging ramp: slate around zero, stronger green or red with the size of the move. */
const FLAT: Rgb = [40, 53, 58];
const UP: Rgb[] = [FLAT, [20, 84, 70], [24, 124, 92], [78, 214, 156]];
const DOWN: Rgb[] = [FLAT, [98, 44, 47], [168, 54, 52], [248, 116, 100]];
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

/** Dark or light text, whichever contrasts more with a return color. */
export function inkOn(color: Rgb): string {
  const [r, g, b] = color.map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 ? "#04110d" : "#f6fbfa";
}

export function tagColor(list: ListInfo, tag: string): string {
  return list.tags.find((item) => item.tag === tag)?.text ?? "#93a5a6";
}

/** The color set the API stores for a tag, from one hex color. */
export function tagColors(hex: string): { bg: string; text: string; border: string } {
  const rgb = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(", ");
  return { bg: `rgba(${rgb}, 0.1)`, text: hex, border: `rgba(${rgb}, 0.3)` };
}
