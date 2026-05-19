export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export function getWsBase(): string {
  const explicit = process.env.NEXT_PUBLIC_WS_URL?.replace(/\/$/, "");
  if (explicit) return explicit;
  return API_BASE.replace(/^http/, "ws");
}

export const NIFTY_SYMBOL = "NIFTY";

export const TIMEFRAMES = ["1M", "5M", "15M", "1H", "1D"] as const;
export type ChartInterval = (typeof TIMEFRAMES)[number];

/** Default candle interval for Nifty 50 chart */
export const DEFAULT_CHART_INTERVAL: ChartInterval = "5M";
