export const NONE = "—";

type Maybe = number | null | undefined;

const missing = (value: Maybe): value is null | undefined =>
  value === null || value === undefined || !Number.isFinite(value);

/** Currencies quoted in hundredths. Intl would read GBp as GBP and show pence as pounds. */
const MINOR_SUFFIX: Record<string, string> = { GBp: "p", USX: "¢", ZAc: "c", ILA: " ag." };

/** Signed percentage from a value that is already in percent. */
export function percent(value: Maybe, digits = 2): string {
  if (missing(value)) return NONE;
  const text = Math.abs(value).toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  const zero = Number(value.toFixed(digits)) === 0;
  return `${zero ? "" : value > 0 ? "+" : "−"}${text}%`;
}

/** Unsigned percentage from a fraction such as a margin. */
export function ratio(value: Maybe): string {
  if (missing(value)) return NONE;
  return value.toLocaleString("en-US", { style: "percent", maximumFractionDigits: 1 });
}

export function number(value: Maybe, digits = 2): string {
  if (missing(value)) return NONE;
  return value.toLocaleString("en-US", { maximumFractionDigits: digits });
}

export function compact(value: Maybe, currency?: string | null): string {
  if (missing(value)) return NONE;
  return value.toLocaleString("en-US", {
    notation: "compact",
    maximumFractionDigits: 2,
    ...(currency ? { style: "currency", currency } : {}),
  });
}

export function money(value: Maybe, currency: string): string {
  if (missing(value)) return NONE;
  const small = Math.abs(value) < 1 && value !== 0;
  const digits = small ? { maximumSignificantDigits: 4 } : { maximumFractionDigits: 2 };
  if (currency in MINOR_SUFFIX) {
    return value.toLocaleString("en-US", digits) + MINOR_SUFFIX[currency];
  }
  return value.toLocaleString("en-US", { style: "currency", currency, ...digits });
}

const DATE: Intl.DateTimeFormatOptions = { month: "short", day: "numeric", year: "numeric" };

/** An ISO date such as 2026-07-04, without shifting it across time zones. */
export function isoDate(value: string, options = DATE): string {
  return new Date(`${value}T00:00:00Z`).toLocaleDateString("en-US", { ...options, timeZone: "UTC" });
}

export function unixDate(seconds: number): string {
  return new Date(seconds * 1000).toLocaleDateString("en-US", DATE);
}

/** Time for today, otherwise the date and time. */
export function timestamp(value: Date): string {
  const time = value.toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit", hour12: false });
  if (value.toDateString() === new Date().toDateString()) return time;
  return `${value.toLocaleDateString("en-US", { month: "short", day: "numeric" })}, ${time}`;
}

/** Tags and categories are stored in capitals; short ones such as US stay that way. */
export function tagLabel(tag: string): string {
  return tag
    .replace(/\p{L}{4,}/gu, (word) => word[0] + word.slice(1).toLowerCase())
    .replace("Etfs", "ETFs");
}

export function timeAgo(seconds: number): string {
  const minutes = Math.max(Math.round((Date.now() / 1000 - seconds) / 60), 0);
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 24 * 60) return `${Math.round(minutes / 60)} h ago`;
  return unixDate(seconds);
}
