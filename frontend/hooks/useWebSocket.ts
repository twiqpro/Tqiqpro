"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { getWsBase } from "@/lib/config";
import type { WsCandleMessage } from "@/lib/types";

type UseWebSocketOptions = {
  interval: string;
  enabled?: boolean;
  onMessage: (data: WsCandleMessage) => void;
};

export function useWebSocket({
  interval,
  enabled = true,
  onMessage,
}: UseWebSocketOptions) {
  const [connected, setConnected] = useState(false);
  const [lastError, setLastError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const onMessageRef = useRef(onMessage);
  onMessageRef.current = onMessage;

  const connect = useCallback(() => {
    if (!enabled) return;

    const url = `${getWsBase()}/ws/nifty?interval=${encodeURIComponent(interval)}`;
    const ws = new WebSocket(url);

    ws.onopen = () => {
      setConnected(true);
      setLastError(null);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as WsCandleMessage;
        onMessageRef.current(data);
      } catch {
        /* ignore malformed */
      }
    };

    ws.onerror = () => {
      setLastError("WebSocket error");
    };

    ws.onclose = () => {
      setConnected(false);
    };

    wsRef.current = ws;
  }, [enabled, interval]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [connect]);

  return { connected, lastError, reconnect: connect };
}
