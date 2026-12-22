import assert from "node:assert/strict";
import { test } from "node:test";
import type { MetricsResponse, Period, TickerMetrics } from "../src/lib/api/types.ts";
import { averageTrend, breadth, rank, returnScale, trendStart } from "../src/lib/market.ts";
import { money, percent, tagLabel } from "../src/lib/format.ts";

function ticker(symbol: string, ret: number | null, trend: (number | null)[] = []): TickerMetrics {
  return { symbol, returns: { "3M": { ret }, "12M": { ret } }, trend } as unknown as TickerMetrics;
}

test("ranks by return and leaves tickers without one unranked at the end", () => {
  const ranked = rank([ticker("A", -1), ticker("B", null), ticker("C", 5), ticker("D", null)], "3M");
  assert.deepEqual(ranked.map((t) => [t.symbol, t.rank]), [["C", 1], ["A", 2], ["B", null], ["D", null]]);
});

test("breadth ignores tickers without a return", () => {
  const result = breadth([ticker("A", -2), ticker("B", null), ticker("C", 5), ticker("D", 0)], "3M");
  assert.equal(result.up, 1);
  assert.equal(result.down, 1);
  assert.equal(result.total, 3);
  assert.equal(result.average, 1);
  assert.equal(result.best?.symbol, "C");
  assert.equal(result.worst?.symbol, "A");
  assert.equal(breadth([], "3M").average, null);
});

test("a trend starts at the first date inside its period", () => {
  const axis = ["2025-05-30", "2025-12-30", "2025-12-31", "2026-02-27", "2026-03-02", "2026-04-29", "2026-05-29"];
  const start = (period: Period) => axis[trendStart(axis, period)];
  assert.equal(start("12M"), "2025-05-30");
  assert.equal(start("YTD"), "2025-12-31");
  assert.equal(start("3M"), "2026-03-02"); // Feb 29 does not exist, so from Feb 28
  assert.equal(start("1M"), "2026-04-29");
  assert.equal(start("1D"), "2026-04-29"); // shown as one month
});

test("the average trend weighs tickers equally and skips partial histories", () => {
  const metrics = {
    axis: ["2026-01-01", "2026-01-02"],
    tickers: [ticker("A", 0, [10, 11]), ticker("B", 0, [1000, 1300]), ticker("C", 0, [null, 5])],
  } as unknown as MetricsResponse;
  assert.deepEqual(averageTrend(metrics, "12M").map(Math.round), [0, 20]);
});

test("one outlier does not set the scale", () => {
  assert.equal(returnScale([1, -2, 3, 4, 5, -6, 7, 8, 9, 10, 900]), 10);
  assert.equal(returnScale([null]), 0.5);
});

test("tags read as words, abbreviations stay", () => {
  assert.equal(tagLabel("MIDDLE EAST"), "Middle East");
  assert.equal(tagLabel("US HEALTH-CARE"), "US Health-Care");
});

test("formats pence and cents as such", () => {
  assert.equal(money(1435.5, "GBp"), "1,435.5p");
  assert.equal(money(280.25, "USX"), "280.25¢");
  assert.equal(money(134.79, "USD"), "$134.79");
  assert.equal(money(0.000748, "USD"), "$0.000748");
  assert.equal(percent(-4.567), "−4.57%");
  assert.equal(percent(-0.001), "0.00%");
});
