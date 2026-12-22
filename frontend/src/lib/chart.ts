import { ColorType, createChart, type DeepPartial, type ChartOptions, type IChartApi } from "lightweight-charts";

export const CHART = { up: "#45dba0", down: "#ff7a68", ink: "#eef7f5", muted: "#9fb0b1" };

/** A lightweight-charts instance in the look of the app. */
export function createDeckChart(element: HTMLElement, options: DeepPartial<ChartOptions> = {}): IChartApi {
  const chart = createChart(element, {
    autoSize: true,
    layout: {
      background: { type: ColorType.Solid, color: "transparent" },
      textColor: CHART.muted,
      fontFamily: '"JetBrains Mono Variable", monospace',
      fontSize: 11,
    },
    grid: {
      vertLines: { color: "rgba(140, 214, 203, 0.05)" },
      horzLines: { color: "rgba(140, 214, 203, 0.08)" },
    },
    rightPriceScale: { borderVisible: false },
    timeScale: { borderColor: "rgba(140, 214, 203, 0.16)" },
    crosshair: {
      vertLine: { color: "rgba(119, 226, 192, 0.5)", labelBackgroundColor: "#0b6f6a" },
      horzLine: { color: "rgba(119, 226, 192, 0.5)", labelBackgroundColor: "#0b6f6a" },
    },
    // The page scrolls with the wheel; the chart zooms by dragging its axes or pinching.
    handleScroll: { mouseWheel: false, vertTouchDrag: false },
    handleScale: { mouseWheel: false },
  });
  chart.applyOptions(options);
  return chart;
}
