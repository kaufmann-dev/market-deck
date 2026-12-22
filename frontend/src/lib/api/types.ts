export const PERIODS = ["1D", "1W", "1M", "3M", "6M", "YTD", "12M"] as const;
export type Period = (typeof PERIODS)[number];

export interface TagInfo {
  tag: string;
  bg: string;
  text: string;
  border: string;
  sortOrder: number;
}

export interface TickerItem {
  id: number;
  ticker: string;
  name: string;
  tag: string;
  currency: string;
}

export interface ListInfo {
  id: number;
  name: string;
  shortName: string;
  category: string;
  description: string;
  showTag: boolean;
  tags: TagInfo[];
  items: TickerItem[];
}

export interface InitResponse {
  settings: Record<string, string>;
  lists: Record<string, ListInfo>;
}

export interface PeriodReturn {
  ret: number | null;
  basePrice: number | null;
  baseDate: string | null;
}

export interface TickerMetrics {
  id: number;
  symbol: string;
  name: string;
  tag: string;
  currency: string;
  /** Why there are no metrics, or null when all is well. */
  problem: string | null;
  currentPrice: number | null;
  returns: Record<Period, PeriodReturn>;
  monthly: { label: string; ret: number | null }[];
  /** Closes in the base currency on the dates of `MetricsResponse.axis`. */
  trend: (number | null)[];
}

export interface MetricsResponse {
  baseCurrency: string;
  pricesAt: string;
  axis: string[];
  tickers: TickerMetrics[];
}

export interface CurrentUser {
  role: "admin" | "demo";
  displayName?: string;
}

export interface ConnectedApp {
  clientId: string;
  name: string;
  uri: string | null;
  access: string[];
  authorizedAt: string;
}

export interface ConnectedApps {
  mcpUrl: string;
  apps: ConnectedApp[];
}

/** An app's pending request for access. */
export interface AuthorizationRequest {
  name: string;
  uri: string | null;
  redirectTarget: string;
  access: string[];
}

export interface SearchQuote {
  symbol: string;
  name: string;
  exchange: string | null;
  type: string | null;
}

export interface NewsItem {
  title: string;
  publisher: string;
  link: string;
  publishedAt: number | null;
  thumbnail: string | null;
}

/** Returns are percentages (4.2 = 4.2%); ratios such as margins are fractions (0.042). */
export interface StockOverview {
  quote: {
    symbol: string;
    name: string;
    exchange: string | null;
    type: string | null;
    currency: string;
    price: number;
    time: number | null;
    previousClose: number;
    dayChange: number;
    dayChangePercent: number | null;
    open: number;
    dayHigh: number | null;
    dayLow: number | null;
    fiftyTwoWeekHigh: number | null;
    fiftyTwoWeekLow: number | null;
    volume: number | null;
    averageVolume: number | null;
    marketCap: number | null;
    marketCapCurrency: string | null;
  };
  profile: {
    summary: string | null;
    sector: string | null;
    industry: string | null;
    employees: number | null;
    country: string | null;
    website: string | null;
  } | null;
  stats: Record<
    | "trailingPE"
    | "forwardPE"
    | "priceToBook"
    | "eps"
    | "dividendYield"
    | "beta"
    | "grossMargin"
    | "operatingMargin"
    | "profitMargin"
    | "returnOnEquity"
    | "revenueGrowth"
    | "sharesOutstanding"
    | "shortPercentOfFloat",
    number | null
  >;
  analysts: {
    targetLow: number | null;
    targetMean: number | null;
    targetHigh: number | null;
    ratings: Record<"strongBuy" | "buy" | "hold" | "sell" | "strongSell", number>;
  } | null;
  earnings: {
    nextDate: number | null;
    nextIsEstimate: boolean;
    history: { quarter: string; actual: number; estimate: number }[];
  } | null;
  technicals: {
    sma20: number | null;
    sma50: number | null;
    sma200: number | null;
    rsi14: number | null;
    macd: { macd: number | null; signal: number | null; histogram: number | null };
    percentFromHigh: number | null;
    avgVolume20: number | null;
    annualizedVolatility: number | null;
  };
  fundamentalsAvailable: boolean;
}

export interface ChartPoint {
  /** ISO date, or a Unix timestamp for intraday ranges. */
  time: string | number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface ChartResponse {
  points: ChartPoint[];
  timezone: string | null;
}

export interface StatementLine {
  key: string;
  label: string;
  values: (number | null)[];
}

export interface StatementPeriods {
  dates: string[];
  income: StatementLine[];
  balance: StatementLine[];
  cashflow: StatementLine[];
}

export interface FinancialsResponse {
  statements: {
    currency: string | null;
    annual: StatementPeriods;
    quarterly: StatementPeriods;
  } | null;
}
