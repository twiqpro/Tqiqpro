import { API_BASE } from "./config";
import type { ChartInterval } from "./config";
import { toChartTimeUtc } from "./chartTime";

const FETCH_TIMEOUT_MS = 25_000;

async function fetchWithTimeout(
  url: string,
  init?: RequestInit,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (e) {
    if (e instanceof Error && e.name === "AbortError") {
      throw new Error(`Request timed out after ${FETCH_TIMEOUT_MS / 1000}s: ${url}`);
    }
    throw e;
  } finally {
    clearTimeout(timer);
  }
}
import type {
  ChartCandle,
  HistoricalResponse,
  NiftyConfig,
  NiftyEMAResponse,
  NiftyOILevelsResponse,
  NiftyOIProfileResponse,
} from "./types";

export async function checkBackendHealth(): Promise<{
  ok: boolean;
  status?: number;
  body?: unknown;
}> {
  try {
    const res = await fetchWithTimeout(`${API_BASE}/health`, { cache: "no-store" });
    const body = await res.json();
    return { ok: res.ok, status: res.status, body };
  } catch {
    return { ok: false };
  }
}

export async function fetchNiftyConfig(): Promise<NiftyConfig> {
  const res = await fetchWithTimeout(`${API_BASE}/api/nifty/config`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`NIFTY config failed: ${res.status}`);
  }
  return res.json();
}

export function toChartCandles(
  data: HistoricalResponse,
  interval: ChartInterval,
): ChartCandle[] {
  return data.candles.map((c) => ({
    time: toChartTimeUtc(c.timestamp, interval),
    open: c.open,
    high: c.high,
    low: c.low,
    close: c.close,
    volume: c.volume ?? 0,
  }));
}

export async function fetchNiftyHistorical(
  interval: ChartInterval,
  limit = 200,
): Promise<ChartCandle[]> {
  const params = new URLSearchParams({
    interval,
    limit: String(limit),
  });
  const res = await fetchWithTimeout(`${API_BASE}/api/nifty/historical?${params}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`Historical fetch failed (${res.status}): ${err.slice(0, 200)}`);
  }
  const data: HistoricalResponse = await res.json();
  return toChartCandles(data, interval);
}

export async function fetchNiftyEMA(
  interval: ChartInterval,
  limit = 200,
): Promise<NiftyEMAResponse> {
  const params = new URLSearchParams({
    interval,
    limit: String(limit),
  });
  const res = await fetchWithTimeout(`${API_BASE}/api/nifty/ema?${params}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`EMA fetch failed (${res.status}): ${err.slice(0, 200)}`);
  }
  return res.json();
}

export async function fetchNiftyOILevels(
  interval: ChartInterval,
  limit = 200,
): Promise<NiftyOILevelsResponse> {
  const params = new URLSearchParams({
    interval,
    limit: String(limit),
  });
  const res = await fetchWithTimeout(`${API_BASE}/api/nifty/oi-levels?${params}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    return { symbol: "NIFTY", levels: [] };
  }
  return res.json();
}

export async function fetchNiftyOIProfile(
  step = 50,
  rangeStrikes = 8,
): Promise<NiftyOIProfileResponse> {
  const params = new URLSearchParams({
    step: String(step),
    range_strikes: String(rangeStrikes),
  });
  const res = await fetchWithTimeout(`${API_BASE}/api/nifty/oi-profile?${params}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    return { symbol: "NIFTY", strikes: [] };
  }
  return res.json();
}
