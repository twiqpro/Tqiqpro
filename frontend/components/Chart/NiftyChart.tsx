"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  CandlestickSeries,
  ColorType,
  HistogramSeries,
  LineSeries,
  LineStyle,
  createChart,
  createSeriesMarkers,
  type CandlestickData,
  type HistogramData,
  type IChartApi,
  type IPriceLine,
  type ISeriesApi,
  type ISeriesMarkersPluginApi,
  type LineData,
  type SeriesMarker,
  type Time,
} from "lightweight-charts";
import { TimeframeSelector } from "./TimeframeSelector";
import { EMALegend } from "./EMALegend";
import { OIProfileOverlay } from "./OIProfileOverlay";
import {
  fetchNiftyConfig,
  fetchNiftyEMA,
  fetchNiftyHistorical,
  fetchNiftyOIProfile,
} from "@/lib/api";
import { calculateEMAs } from "@/lib/ema";
import { findSwingPoints } from "@/lib/swingPoints";
import { DEFAULT_CHART_INTERVAL, type ChartInterval } from "@/lib/config";
import { toChartTimeUtc } from "@/lib/chartTime";
import type {
  ChartCandle,
  EMAPoint,
  NiftyOIProfileResponse,
  OIProfileStrike,
  WsCandleMessage,
} from "@/lib/types";
import { useWebSocket } from "@/hooks/useWebSocket";

const CHART_BG = "#121212";
const EMA_STYLES = {
  ema_9: { color: "#ef5350", lineWidth: 2 as const },
  ema_20: { color: "#e4e4e7", lineWidth: 2 as const },
};
const EMA_PERIODS = [9, 20] as const;
/** Hide dashed horizontal lines on the right price scale (last price, EMA levels). */
const HIDE_SCALE_PRICE_LINES = {
  lastValueVisible: false,
  priceLineVisible: false,
} as const;

function toLw(c: ChartCandle): CandlestickData<Time> {
  return {
    time: c.time as Time,
    open: c.open,
    high: c.high,
    low: c.low,
    close: c.close,
  };
}

function toVolume(candles: ChartCandle[]): HistogramData<Time>[] {
  return candles.map((c) => ({
    time: c.time as Time,
    value: c.volume ?? 0,
    color: c.close >= c.open ? "#26a69a" : "#ef5350",
  }));
}

function toLine(points: EMAPoint[]): LineData<Time>[] {
  return points.map((p) => ({ time: p.time as Time, value: p.value }));
}

function swingMarkers(candles: ChartCandle[]): SeriesMarker<Time>[] {
  return findSwingPoints(candles).map((p) => ({
    time: p.time as Time,
    position: p.kind === "high" ? "atPriceTop" : "atPriceBottom",
    shape: "circle",
    color: "#ffffff",
    price: p.price,
    text: p.price.toFixed(2),
    size: 0.6,
  }));
}

export function NiftyChart() {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const emaSeriesRef = useRef<Record<string, ISeriesApi<"Line"> | null>>({});
  const markersRef = useRef<ISeriesMarkersPluginApi<Time> | null>(null);
  const oiLinesRef = useRef<IPriceLine[]>([]);
  const oiProfileRef = useRef<NiftyOIProfileResponse | null>(null);
  const candlesRef = useRef<ChartCandle[]>([]);

  const [interval, setInterval] = useState<ChartInterval>(DEFAULT_CHART_INTERVAL);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [ltp, setLtp] = useState<number | null>(null);
  const [prevClose, setPrevClose] = useState<number | null>(null);
  const [displayName, setDisplayName] = useState("Nifty 50 Index");
  const [oiProfile, setOiProfile] = useState<OIProfileStrike[]>([]);
  const [oiResistanceLevel, setOiResistanceLevel] = useState<number | null>(null);
  const [oiExpiry, setOiExpiry] = useState<string | null>(null);
  const [oiWarning, setOiWarning] = useState<string | null>(null);
  const [overlayTick, setOverlayTick] = useState(0);
  const [reloadKey, setReloadKey] = useState(0);

  const clearOILines = useCallback(() => {
    const series = candleSeriesRef.current;
    if (!series) return;
    for (const line of oiLinesRef.current) {
      series.removePriceLine(line);
    }
    oiLinesRef.current = [];
  }, []);

  const applyOiStructureLines = useCallback(
    (profile: NiftyOIProfileResponse) => {
      const series = candleSeriesRef.current;
      if (!series) return;
      clearOILines();

      if (profile.support?.level != null) {
        const line = series.createPriceLine({
          price: profile.support.level,
          color: "#26a69a",
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          axisLabelVisible: false,
          title: "",
        });
        oiLinesRef.current.push(line);
      }
    },
    [clearOILines],
  );

  const applyMarkers = useCallback((candles: ChartCandle[]) => {
    markersRef.current?.setMarkers(swingMarkers(candles));
  }, []);

  const applyVolume = useCallback((candles: ChartCandle[]) => {
    volumeSeriesRef.current?.setData(toVolume(candles));
  }, []);

  const applyEmaToChart = useCallback((candles: ChartCandle[]) => {
    if (!candles.length) return;
    const closes = candles.map((c) => c.close);
    const times = candles.map((c) => c.time);
    const emas = calculateEMAs(closes, [...EMA_PERIODS]);

    for (const key of Object.keys(EMA_STYLES) as Array<keyof typeof EMA_STYLES>) {
      const series = emaSeriesRef.current[key];
      const values = emas[key];
      if (!series || !values) continue;

      const points: LineData<Time>[] = [];
      for (let i = 0; i < values.length; i++) {
        const v = values[i];
        if (v != null) {
          points.push({ time: times[i] as Time, value: v });
        }
      }
      series.setData(points);
    }
  }, []);

  const setCandles = useCallback(
    (candles: ChartCandle[]) => {
      candlesRef.current = candles;
      candleSeriesRef.current?.setData(candles.map(toLw));
      applyVolume(candles);
      applyEmaToChart(candles);
      applyMarkers(candles);
      chartRef.current?.timeScale().fitContent();
      setOverlayTick((t) => t + 1);
    },
    [applyEmaToChart, applyMarkers, applyVolume],
  );

  const applyOiProfile = useCallback(
    (profile: NiftyOIProfileResponse) => {
      oiProfileRef.current = profile;
      setOiProfile(profile.strikes ?? []);
      setOiResistanceLevel(profile.resistance?.level ?? null);
      setOiExpiry(profile.expiry ?? null);
      setOiWarning(
        profile.strikes?.length
          ? null
          : profile.message ?? "No OI strikes in option chain",
      );
      applyOiStructureLines(profile);
      setOverlayTick((t) => t + 1);
    },
    [applyOiStructureLines],
  );

  const loadChartData = useCallback(async () => {
    setLoading(true);
    setError(null);
    setOiWarning(null);
    clearOILines();
    setOiResistanceLevel(null);
    setOiProfile([]);
    oiProfileRef.current = null;
    try {
      const config = await fetchNiftyConfig();
      setDisplayName(config.display_name || "Nifty 50 Index");

      const [histResult, emaResult, oiResult, dailyResult] =
        await Promise.allSettled([
          fetchNiftyHistorical(interval),
          fetchNiftyEMA(interval),
          fetchNiftyOIProfile(),
          fetchNiftyHistorical("1D", 3),
        ]);

      if (histResult.status === "rejected") {
        throw histResult.reason;
      }
      if (emaResult.status === "rejected") {
        throw emaResult.reason;
      }

      const candles = histResult.value;
      const emaData = emaResult.value;
      setCandles(candles);

      for (const key of Object.keys(EMA_STYLES)) {
        const series = emaSeriesRef.current[key];
        const points = emaData.series[key as keyof typeof emaData.series];
        if (series && points?.length) {
          series.setData(
            points.map((p) => ({
              time: toChartTimeUtc(p.time, interval) as Time,
              value: p.value,
            })),
          );
        }
      }

      if (oiResult.status === "fulfilled") {
        applyOiProfile(oiResult.value);
      } else {
        const msg =
          oiResult.reason instanceof Error
            ? oiResult.reason.message
            : "OI profile failed to load";
        setOiWarning(msg);
        setOiProfile([]);
        setOiResistanceLevel(null);
        setOiExpiry(null);
      }

      if (dailyResult.status === "fulfilled") {
        const dailyCandles = dailyResult.value;
        if (dailyCandles.length >= 2) {
          setPrevClose(dailyCandles[dailyCandles.length - 2].close);
        } else if (dailyCandles.length > 0) {
          setPrevClose(dailyCandles[dailyCandles.length - 1].close);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load chart");
    } finally {
      setLoading(false);
    }
  }, [interval, setCandles, clearOILines, applyOiProfile]);

  const handleWsMessage = useCallback(
    (msg: WsCandleMessage) => {
      const series = candleSeriesRef.current;
      if (!series) return;

      if (msg.type === "error") {
        setError(msg.message ?? "Live feed error");
        return;
      }

      if (msg.ltp != null) setLtp(msg.ltp);

      if (msg.candle && (msg.type === "candle_update" || msg.type === "candle_complete")) {
        const raw = msg.candle;
        const c: ChartCandle = {
          ...raw,
          time: toChartTimeUtc(raw.time, interval),
        };
        const list = candlesRef.current;
        const last = list[list.length - 1];

        if (last && last.time === c.time) {
          list[list.length - 1] = { ...c, volume: c.volume ?? raw.volume ?? 0 };
        } else if (!last || c.time > last.time) {
          list.push({ ...c, volume: c.volume ?? 0 });
        }

        const updated = list[list.length - 1];
        series.update(toLw(updated));
        volumeSeriesRef.current?.update({
          time: updated.time as Time,
          value: updated.volume ?? 0,
          color: updated.close >= updated.open ? "#26a69a" : "#ef5350",
        });
        applyEmaToChart(list);
        if (msg.type === "candle_complete") {
          applyMarkers(list);
        }
        setOverlayTick((t) => t + 1);
      }
    },
    [applyEmaToChart, applyMarkers, interval],
  );

  const { connected } = useWebSocket({
    interval,
    enabled: !loading && !error,
    onMessage: handleWsMessage,
  });

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: CHART_BG },
        textColor: "#9ca3af",
        attributionLogo: false,
      },
      grid: {
        vertLines: { color: "#1f2937" },
        horzLines: { visible: false },
      },
      width: containerRef.current.clientWidth,
      height: 560,
      timeScale: {
        timeVisible: true,
        secondsVisible: interval === "1M",
      },
      localization: {
        locale: "en-IN",
        timeFormatter: (time: Time) => {
          const t = typeof time === "number" ? time : 0;
          if (!t) return "";
          const d = new Date(t * 1000);
          return d.toLocaleString("en-IN", {
            timeZone: "UTC",
            hour: "2-digit",
            minute: "2-digit",
            hour12: false,
          });
        },
      },
      rightPriceScale: {
        borderColor: "#374151",
        minimumWidth: 72,
      },
      crosshair: {
        vertLine: { color: "#6b7280", style: LineStyle.Dashed, width: 1 },
        horzLine: { visible: false },
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
      ...HIDE_SCALE_PRICE_LINES,
    });

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceScaleId: "volume",
      priceFormat: { type: "volume" },
      ...HIDE_SCALE_PRICE_LINES,
    });

    chart.priceScale("right").applyOptions({
      scaleMargins: { top: 0.06, bottom: 0.26 },
    });
    chart.priceScale("volume").applyOptions({
      scaleMargins: { top: 0.8, bottom: 0.02 },
    });

    const emaLines: Record<string, ISeriesApi<"Line">> = {};
    for (const [key, style] of Object.entries(EMA_STYLES)) {
      emaLines[key] = chart.addSeries(LineSeries, {
        ...style,
        ...HIDE_SCALE_PRICE_LINES,
      });
    }

    const markers = createSeriesMarkers(candleSeries);

    chartRef.current = chart;
    candleSeriesRef.current = candleSeries;
    volumeSeriesRef.current = volumeSeries;
    emaSeriesRef.current = emaLines;
    markersRef.current = markers;

    // Apply candles if load finished before chart init (avoids empty chart after reload)
    const cached = candlesRef.current;
    if (cached.length > 0) {
      candleSeries.setData(cached.map(toLw));
      volumeSeries.setData(toVolume(cached));
      applyEmaToChart(cached);
      applyMarkers(cached);
      chart.timeScale().fitContent();
    }
    if (oiProfileRef.current) {
      applyOiStructureLines(oiProfileRef.current);
    }
    setOverlayTick((t) => t + 1);

    const onResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
        setOverlayTick((t) => t + 1);
      }
    };
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      clearOILines();
      chart.remove();
      chartRef.current = null;
      candleSeriesRef.current = null;
      volumeSeriesRef.current = null;
      emaSeriesRef.current = {};
      markersRef.current = null;
    };
  }, [interval, clearOILines, applyEmaToChart, applyMarkers, applyVolume, applyOiStructureLines]);

  useEffect(() => {
    loadChartData();
  }, [interval, reloadKey, loadChartData]);

  return (
    <div className="flex w-full flex-col gap-3">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-lg font-semibold text-zinc-100">{displayName}</h1>
          <p className="text-xs text-zinc-500">
            Market structure · Times IST
            {oiExpiry && <span className="ml-2">· OI expiry {oiExpiry}</span>}
            {ltp != null && (
              <span className="ml-2 font-mono text-teal-400" title="Live last traded price">
                LTP {ltp.toLocaleString("en-IN", { maximumFractionDigits: 2 })}
              </span>
            )}
            {prevClose != null && (
              <span
                className="ml-2 font-mono text-zinc-400"
                title="Previous session official daily close (Dhan)"
              >
                Prev close{" "}
                {prevClose.toLocaleString("en-IN", { maximumFractionDigits: 2 })}
              </span>
            )}
          </p>
          <div className="mt-2">
            <EMALegend />
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium ${
              connected
                ? "bg-emerald-950 text-emerald-400"
                : "bg-zinc-800 text-zinc-400"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${connected ? "bg-emerald-500 animate-pulse" : "bg-zinc-500"}`}
            />
            {connected ? "Live" : loading ? "Connecting…" : "Offline"}
          </span>
          <TimeframeSelector
            selected={interval}
            onChange={setInterval}
            disabled={loading}
          />
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-900/50 bg-red-950/30 px-4 py-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {oiWarning && !error && (
        <div className="rounded-lg border border-amber-900/50 bg-amber-950/30 px-4 py-3 text-sm text-amber-200">
          {oiWarning}
        </div>
      )}

      <div className="nifty-chart-wrap relative w-full overflow-hidden rounded-lg border border-zinc-800 bg-[#121212]">
        {loading && (
          <div className="absolute inset-0 z-20 flex items-center justify-center bg-[#121212]/90 text-sm text-zinc-400">
            Loading chart…
          </div>
        )}
        <div ref={containerRef} className="w-full" style={{ minHeight: 560 }} />
        <OIProfileOverlay
          chartRef={chartRef}
          seriesRef={candleSeriesRef}
          strikes={oiProfile}
          resistanceLevel={oiResistanceLevel}
          tick={overlayTick}
        />
        <button
          type="button"
          onClick={() => setReloadKey((k) => k + 1)}
          disabled={loading}
          className="absolute bottom-14 left-1/2 z-10 flex h-9 w-9 -translate-x-1/2 items-center justify-center rounded-full border border-zinc-700 bg-zinc-900/90 text-zinc-300 shadow-lg transition hover:bg-zinc-800 disabled:opacity-40"
          title="Refresh chart"
          aria-label="Refresh chart"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            className="h-4 w-4"
          >
            <path d="M21 12a9 9 0 1 1-2.64-6.36" />
            <path d="M21 3v6h-6" />
          </svg>
        </button>
      </div>
    </div>
  );
}
