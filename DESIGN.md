---
version: alpha
name: Market Deck
description: A dark, dense market dashboard. Color belongs to the data, and the mint-to-teal brand gradient marks what is selected.
colors:
  primary: "#77e29f"
  secondary: "#0ab6ae"
  on-primary: "#03130f"
  background: "#05090b"
  surface: "#0a1316"
  surface-raised: "#0d171b"
  surface-hover: "#10201f"
  on-surface: "#eef7f5"
  on-surface-variant: "#9fb0b1"
  on-surface-faint: "#74878a"
  outline: "rgba(140, 214, 203, 0.13)"
  outline-strong: "rgba(140, 214, 203, 0.3)"
  positive: "#45dba0"
  negative: "#ff7a68"
  warning: "#f2b84b"
  map-neutral: "#28353a"
  map-positive-strong: "#4ed69c"
  map-negative-strong: "#f87464"
  series-1: "#12b88f"
  series-2: "#d98a1f"
  series-3: "#5b8def"
  series-4: "#d65db1"
  series-5: "#8f9f2f"
typography:
  display:
    fontFamily: Inter
    fontSize: 38px
    fontWeight: 700
    lineHeight: 1
    letterSpacing: -0.045em
  headline-lg:
    fontFamily: Inter
    fontSize: 30px
    fontWeight: 650
    lineHeight: 1.12
    letterSpacing: -0.025em
  title-md:
    fontFamily: Inter
    fontSize: 17px
    fontWeight: 650
    lineHeight: 1.12
    letterSpacing: -0.01em
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.5
  label-sm:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.09em
  data-md:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: 0px
  md: 0px
  lg: 0px
spacing:
  xs: 2px
  sm: 8px
  md: 14px
  lg: 20px
  xl: 28px
motion:
  page: 180ms
  reorder: 260ms
components:
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    padding: 20px
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    height: 36px
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
    height: 36px
  segment-active:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    height: 34px
  input:
    backgroundColor: "{colors.background}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    height: 38px
  table-row-hover:
    backgroundColor: "{colors.surface-hover}"
    textColor: "{colors.on-surface}"
---

## Overview

Market Deck should impress by how much it shows clearly, not by effects. The first screen answers
three questions without a click: how the market did, what moved, and in which list.

Everything on the screen is data, a control, or a label. A visual that hides names or values, or
needs hovering before it says anything, does not belong here, however good it looks. That rules out
3D scenes, moving tickers, and glowing numbers.

## Colors

- **Brand:** the logo gradient from `{colors.primary}` to `{colors.secondary}` fills the one
  selected or primary control in a group. It never fills surfaces.
- **Surfaces:** blue-green near-black. A faint violet and teal wash in two corners of the page keeps
  `{colors.background}` from looking flat.
- **Gains and losses:** `{colors.positive}` and `{colors.negative}`, always with a plus or minus sign,
  because color alone does not reach everyone.
- **Map and heatmap:** a diverging ramp from `{colors.map-negative-strong}` through
  `{colors.map-neutral}` to `{colors.map-positive-strong}`. The 90th percentile of the shown returns
  gets the full color, so one outlier does not fade the rest. Text on it is dark or light, whichever
  contrasts more. A legend states the scale.
- **Compared series:** `{colors.series-1}` to `{colors.series-5}` in this order. They are checked for
  color blindness on the dark surface; averages and benchmarks are dashed and gray.

## Typography

Inter for text and large figures, JetBrains Mono with tabular digits for numbers that line up in
columns. `{typography.display}` is for the one number that sums up a page. `{typography.label-sm}` in
capitals labels single values; headings and controls use sentence case.

## Layout & Spacing

- Sidebar of 232px with every list, its average return, and its share of rising tickers; top bar of
  56px with search, base currency, and session. Content is at most 1680px wide.
- Order content by usefulness: summary, map or leaders, then the full table.
- Below 900px the sidebar becomes a drawer. Wide tables scroll inside their panel with the name
  column fixed, and the ranked column stays visible without scrolling.

## Elevation & Depth

No shadows or glows. Panels separate through `{colors.outline}` and a slightly lighter surface. Only
dialogs lie above the page, over a dimmed and blurred background.

## Shapes

Square corners everywhere, following the blocks of the logo. The three small blocks before a section
title and in the loading indicator repeat that motif.

## Motion & Micro-interaction

Motion shows what changed: tiles move to their new rank in `{motion.reorder}`, and pages cross-fade in
`{motion.page}`. The loading indicator is the only repeating animation. Reduced motion turns all of
it off.

## Components

- **Market map:** one tile per ticker with name and return, best first, grouped by list or tag. Tiles
  have equal size so that every name stays readable. Each is a link; the title adds price and dates.
- **Segments:** joined buttons for a choice of one, with the pressed state exposed to assistive
  technology.
- **Rankings table:** all periods side by side. The period header ranks the table; its column shows a
  bar for the size of the return.
- **Charts:** quiet grid, one axis, a legend for two or more series, and exact values under the
  crosshair.
- **Editing:** a side panel that saves each change and confirms it in place. Deleting asks once more
  where the button was.
- **States:** say what is loading, what failed and how to retry, and what is missing. Never show a
  guessed or unconverted number.

## Do's and Don'ts

- Do print the value next to its color.
- Do keep focus outlines in `{colors.primary}`.
- Don't add decoration that competes with the data.
- Don't use color for text that is neither a gain, a loss, nor a link.
