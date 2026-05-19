/** Client-side EMA (matches backend) for live candle updates */

export function calculateEMA(
  closes: number[],
  period: number,
): (number | null)[] {
  const n = closes.length;
  const result: (number | null)[] = Array(n).fill(null);
  if (n < period) return result;

  let prev = closes.slice(0, period).reduce((a, b) => a + b, 0) / period;
  result[period - 1] = prev;
  const k = 2 / (period + 1);

  for (let i = period; i < n; i++) {
    prev = (closes[i] - prev) * k + prev;
    result[i] = prev;
  }
  return result;
}

export function calculateEMAs(
  closes: number[],
  periods: number[],
): Record<string, (number | null)[]> {
  const out: Record<string, (number | null)[]> = {};
  for (const p of periods) {
    out[`ema_${p}`] = calculateEMA(closes, p);
  }
  return out;
}
