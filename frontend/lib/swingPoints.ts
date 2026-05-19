import type { ChartCandle } from "./types";

export type SwingPoint = {
  time: number;
  price: number;
  kind: "high" | "low";
};

/** Local extrema for high/low callout markers (reference chart style). */
export function findSwingPoints(
  candles: ChartCandle[],
  window = 3,
  maxEach = 2,
): SwingPoint[] {
  if (candles.length < window * 2 + 1) return [];

  const highs: SwingPoint[] = [];
  const lows: SwingPoint[] = [];

  for (let i = window; i < candles.length - window; i++) {
    const c = candles[i];
    let isHigh = true;
    let isLow = true;
    for (let j = i - window; j <= i + window; j++) {
      if (j === i) continue;
      if (candles[j].high >= c.high) isHigh = false;
      if (candles[j].low <= c.low) isLow = false;
    }
    if (isHigh) highs.push({ time: c.time, price: c.high, kind: "high" });
    if (isLow) lows.push({ time: c.time, price: c.low, kind: "low" });
  }

  const tail = (arr: SwingPoint[]) =>
    arr.slice(-maxEach).sort((a, b) => b.time - a.time);

  return [...tail(highs), ...tail(lows)];
}
