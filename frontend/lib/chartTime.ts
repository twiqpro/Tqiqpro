import type { ChartInterval } from "./config";

/** IST offset: Lightweight Charts labels timestamps as UTC; add this to show NSE wall-clock. */
const IST_SHIFT_SEC = (5 * 60 + 30) * 60;

const INTRADAY_INTERVALS = new Set<ChartInterval>(["1M", "5M", "15M", "1H"]);

/** Convert API unix (real UTC) → chart time so axis shows IST hours (e.g. 15:30 not 10:00). */
export function toChartTimeUtc(utcUnixSec: number, interval: ChartInterval): number {
  if (!INTRADAY_INTERVALS.has(interval)) {
    return utcUnixSec;
  }
  return utcUnixSec + IST_SHIFT_SEC;
}

export function formatIST(unixSec: number, withDate = false): string {
  const opts: Intl.DateTimeFormatOptions = {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    ...(withDate
      ? { day: "2-digit", month: "short", year: "2-digit" }
      : {}),
  };
  return new Intl.DateTimeFormat("en-IN", opts).format(new Date(unixSec * 1000));
}
