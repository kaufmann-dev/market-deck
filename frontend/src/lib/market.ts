import type { MetricsResponse, Period, TickerMetrics } from "./api/types";

export interface Ranked extends TickerMetrics {
  /** Position by return over the period; null when there is no return to rank by. */
  rank: number | null;
}

export function returnOf(ticker: TickerMetrics, period: Period): number | null {
  return ticker.returns[period].ret;
}

/** Best return first; tickers without one follow in their original order. */
export function rank(tickers: TickerMetrics[], period: Period): Ranked[] {
  return [...tickers]
    .sort((a, b) => (returnOf(b, period) ?? -Infinity) - (returnOf(a, period) ?? -Infinity) || 0)
    .map((ticker, index) => ({
      ...ticker,
      rank: returnOf(ticker, period) === null ? null : index + 1,
    }));
}

export interface Breadth {
  up: number;
  down: number;
  /** Tickers with a return, including unchanged ones. */
  total: number;
  /** Equal-weighted average return. */
  average: number | null;
  best: TickerMetrics | null;
  worst: TickerMetrics | null;
}

export function breadth(tickers: TickerMetrics[], period: Period): Breadth {
  const ranked = rank(tickers, period).filter((ticker) => ticker.rank !== null);
  const returns = ranked.map((ticker) => returnOf(ticker, period) as number);
  return {
    up: returns.filter((value) => value > 0).length,
    down: returns.filter((value) => value < 0).length,
    total: returns.length,
    average: returns.length ? returns.reduce((sum, value) => sum + value, 0) / returns.length : null,
    best: ranked[0] ?? null,
    worst: ranked.at(-1) ?? null,
  };
}

/** The period a trend line shows: a day or a week is too short for one. */
export function trendPeriod(period: Period): Period {
  return period === "1D" || period === "1W" ? "1M" : period;
}

const TREND_MONTHS: Partial<Record<Period, number>> = { "1M": 1, "3M": 3, "6M": 6 };

/** Index of the first axis date inside the trend period. */
export function trendStart(axis: string[], period: Period): number {
  const last = axis.at(-1);
  const shown = trendPeriod(period);
  if (!last || shown === "12M") return 0;

  const [year, month, day] = last.split("-").map(Number);
  let start: string;
  if (shown === "YTD") {
    start = `${year - 1}-12-31`;
  } else {
    const months = TREND_MONTHS[shown] as number;
    const lastDayOfMonth = new Date(Date.UTC(year, month - months, 0)).getUTCDate();
    const target = new Date(Date.UTC(year, month - 1 - months, Math.min(day, lastDayOfMonth)));
    start = target.toISOString().slice(0, 10);
  }
  return Math.max(axis.findIndex((date) => date >= start), 0);
}

/** Percentage change since the first value; null before a price exists. */
export function toPercentChange(values: (number | null)[]): (number | null)[] {
  const base = values.find((value) => value !== null);
  if (!base) return values;
  return values.map((value) => (value === null ? null : (value / base - 1) * 100));
}

/** Equal-weighted average change of all tickers whose history covers the whole period. */
export function averageTrend(metrics: MetricsResponse, period: Period): number[] {
  const start = trendStart(metrics.axis, period);
  const lines = metrics.tickers
    .filter((ticker) => ticker.trend[start] != null)
    .map((ticker) => toPercentChange(ticker.trend.slice(start)) as number[]);
  if (!lines.length) return [];
  return lines[0].map((_, i) => lines.reduce((sum, line) => sum + line[i], 0) / lines.length);
}

/** The return that maps to full color: large enough that single outliers
 * do not flatten everything else. */
export function returnScale(values: (number | null)[]): number {
  const sizes = values
    .filter((value) => value !== null)
    .map(Math.abs)
    .sort((a, b) => a - b);
  return Math.max(sizes[Math.floor((sizes.length - 1) * 0.9)] ?? 0, 0.5);
}
