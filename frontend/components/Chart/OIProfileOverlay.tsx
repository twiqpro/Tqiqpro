"use client";

import { useCallback, useEffect, useRef } from "react";
import type { IChartApi, ISeriesApi } from "lightweight-charts";
import type { OIProfileStrike } from "@/lib/types";

const CALL_COLOR = "#ef5350";
const PUT_COLOR = "#26a69a";
const OI_RESISTANCE_COLOR = "#f48fb1";
const CHART_BG = "#121212";
const OI_STRIP_PADDING = 6;
const BAR_HEIGHT = 6;
const BAR_GAP = 2;
const MIN_STRIP_WIDTH = 56;
const MAX_STRIP_WIDTH = 88;

type Props = {
  chartRef: React.RefObject<IChartApi | null>;
  seriesRef: React.RefObject<ISeriesApi<"Candlestick"> | null>;
  strikes: OIProfileStrike[];
  resistanceLevel?: number | null;
  tick?: number;
};

function roundRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number,
) {
  const radius = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + w - radius, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + radius);
  ctx.lineTo(x + w, y + h - radius);
  ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
  ctx.lineTo(x + radius, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
}

export function OIProfileOverlay({
  chartRef,
  seriesRef,
  strikes,
  resistanceLevel,
  tick = 0,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const canvasSizeRef = useRef({ w: 0, h: 0, dpr: 1 });
  const syncKeyRef = useRef("");
  const drawRef = useRef<() => void>(() => {});

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    const chart = chartRef.current;
    const series = seriesRef.current;
    if (!canvas || !chart || !series || !strikes.length) return;

    const parent = canvas.parentElement;
    if (!parent) return;

    const w = parent.clientWidth;
    const h = parent.clientHeight;
    const dpr = window.devicePixelRatio || 1;

    const size = canvasSizeRef.current;
    if (size.w !== w || size.h !== h || size.dpr !== dpr) {
      canvasSizeRef.current = { w, h, dpr };
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
    }

    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const priceScaleW = chart.priceScale("right").width() || 72;
    const stripWidth = Math.min(
      MAX_STRIP_WIDTH,
      Math.max(MIN_STRIP_WIDTH, priceScaleW + 16),
    );
    const stripRight = w - priceScaleW - OI_STRIP_PADDING;
    const stripLeft = stripRight - stripWidth;

    const mainPaneH = chart.paneSize(0)?.height ?? h;

    if (mainPaneH < h) {
      ctx.fillStyle = CHART_BG;
      ctx.fillRect(stripLeft, mainPaneH, w - stripLeft, h - mainPaneH);
    }

    const maxOi = Math.max(...strikes.flatMap((s) => [s.call_oi, s.put_oi]), 1);

    for (const row of strikes) {
      const y = series.priceToCoordinate(row.strike);
      if (y === null || y < -20 || y > mainPaneH + 20) continue;

      const callW = (row.call_oi / maxOi) * stripWidth;
      const putW = (row.put_oi / maxOi) * stripWidth;

      ctx.fillStyle = CALL_COLOR;
      ctx.fillRect(
        stripRight - callW,
        y - BAR_HEIGHT - BAR_GAP,
        callW,
        BAR_HEIGHT,
      );

      ctx.fillStyle = PUT_COLOR;
      ctx.fillRect(stripRight - putW, y + BAR_GAP, putW, BAR_HEIGHT);
    }

    if (resistanceLevel != null) {
      const y = series.priceToCoordinate(resistanceLevel);
      if (y !== null && y >= -20 && y <= mainPaneH + 20) {
        ctx.save();
        ctx.strokeStyle = OI_RESISTANCE_COLOR;
        ctx.lineWidth = 1;
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
        ctx.setLineDash([]);

        const label = "OI Resistance";
        ctx.font = "600 11px system-ui, -apple-system, sans-serif";
        const textW = ctx.measureText(label).width;
        const padX = 8;
        const boxW = textW + padX * 2;
        const boxH = 20;
        const boxX = 10;
        const boxY = y - boxH / 2;

        ctx.fillStyle = CHART_BG;
        roundRect(ctx, boxX, boxY, boxW, boxH, 4);
        ctx.fill();
        ctx.strokeStyle = "rgba(244, 143, 177, 0.35)";
        ctx.lineWidth = 1;
        ctx.stroke();

        ctx.fillStyle = OI_RESISTANCE_COLOR;
        ctx.textBaseline = "middle";
        ctx.fillText(label, boxX + padX, y);
        ctx.restore();
      }
    }
  }, [chartRef, seriesRef, strikes, resistanceLevel]);

  drawRef.current = draw;

  const buildSyncKey = useCallback(() => {
    const chart = chartRef.current;
    const series = seriesRef.current;
    if (!chart || !series || !strikes.length) return "";

    const logical = chart.timeScale().getVisibleLogicalRange();
    const priceRange = chart.priceScale("right").getVisibleRange();
    const mainPaneH = chart.paneSize(0)?.height ?? 0;
    const scaleW = chart.priceScale("right").width();

    const ySamples = strikes
      .filter((_, i) => i % 2 === 0)
      .map((s) => series.priceToCoordinate(s.strike))
      .join(",");

    const resY =
      resistanceLevel != null
        ? series.priceToCoordinate(resistanceLevel)
        : null;

    return [
      logical?.from,
      logical?.to,
      priceRange?.from,
      priceRange?.to,
      mainPaneH,
      scaleW,
      ySamples,
      resY,
    ].join("|");
  }, [chartRef, seriesRef, strikes, resistanceLevel]);

  useEffect(() => {
    draw();
  }, [draw, tick]);

  useEffect(() => {
    const chart = chartRef.current;
    const parent = canvasRef.current?.parentElement;
    if (!chart || !parent || !strikes.length) return;

    let rafId = 0;
    let running = true;

    const runDraw = () => {
      drawRef.current();
    };

    const checkSync = () => {
      if (!running) return;
      const key = buildSyncKey();
      if (key !== syncKeyRef.current) {
        syncKeyRef.current = key;
        runDraw();
      }
      rafId = requestAnimationFrame(checkSync);
    };

    const onChartChange = () => {
      const key = buildSyncKey();
      if (key !== syncKeyRef.current) {
        syncKeyRef.current = key;
        runDraw();
      }
    };

    syncKeyRef.current = buildSyncKey();
    runDraw();
    rafId = requestAnimationFrame(checkSync);

    const ts = chart.timeScale();
    ts.subscribeVisibleLogicalRangeChange(onChartChange);
    ts.subscribeVisibleTimeRangeChange(onChartChange);
    ts.subscribeSizeChange(onChartChange);
    chart.subscribeCrosshairMove(onChartChange);

    const onWheel = () => onChartChange();
    parent.addEventListener("wheel", onWheel, { passive: true });
    parent.addEventListener("pointermove", onWheel, { passive: true });
    parent.addEventListener("pointerup", onWheel, { passive: true });

    const chartRoot = parent.querySelector(".tv-lightweight-charts");
    chartRoot?.addEventListener("wheel", onWheel, { passive: true });

    const ro = new ResizeObserver(onChartChange);
    ro.observe(parent);

    const onVisible = () => {
      if (document.visibilityState === "visible") {
        syncKeyRef.current = "";
        onChartChange();
      }
    };
    document.addEventListener("visibilitychange", onVisible);

    return () => {
      running = false;
      cancelAnimationFrame(rafId);
      ts.unsubscribeVisibleLogicalRangeChange(onChartChange);
      ts.unsubscribeVisibleTimeRangeChange(onChartChange);
      ts.unsubscribeSizeChange(onChartChange);
      chart.unsubscribeCrosshairMove(onChartChange);
      parent.removeEventListener("wheel", onWheel);
      parent.removeEventListener("pointermove", onWheel);
      parent.removeEventListener("pointerup", onWheel);
      chartRoot?.removeEventListener("wheel", onWheel);
      ro.disconnect();
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [chartRef, buildSyncKey, strikes.length, tick]);

  if (!strikes.length) return null;

  return (
    <canvas
      ref={canvasRef}
      className="pointer-events-none absolute inset-0 z-[15]"
      aria-hidden
    />
  );
}
