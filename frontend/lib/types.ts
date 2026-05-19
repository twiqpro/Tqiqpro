export type CandleData = {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
};

export type ChartCandle = {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
};

export type OILevel = {
  level: number;
  type: "support" | "resistance";
  oi_concentration: number;
  zone: [number, number];
};

export type NiftyOILevelsResponse = {
  symbol: string;
  levels: OILevel[];
  current_price?: number;
  futures_symbol?: string;
  message?: string;
};

export type OIProfileStrike = {
  strike: number;
  call_oi: number;
  put_oi: number;
  total_oi: number;
};

export type OIProfileLevel = {
  level: number;
  type: string;
  call_oi: number;
  put_oi: number;
  total_oi: number;
};

export type NiftyOIProfileResponse = {
  symbol: string;
  expiry?: string;
  spot?: number;
  step?: number;
  strikes: OIProfileStrike[];
  resistance?: OIProfileLevel | null;
  support?: OIProfileLevel | null;
  message?: string;
};

export type NiftyConfig = {
  symbol: string;
  security_id: string;
  exchange_segment: string;
  instrument: string;
  display_name: string;
  default_interval?: string;
  websocket_url: string;
  /** Previous session daily close from Dhan historical (not live LTP). */
  prev_close?: number | null;
};

export type HistoricalResponse = {
  symbol: string;
  security_id: string;
  exchange_segment: string;
  interval: string;
  candles: Array<{
    timestamp: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume?: number;
  }>;
  count: number;
};

export type EMAPoint = { time: number; value: number };

export type NiftyEMAResponse = {
  symbol: string;
  interval: string;
  periods: number[];
  series: {
    ema_9?: EMAPoint[];
    ema_20?: EMAPoint[];
  };
};

export type WsCandleMessage = {
  type: "candle_update" | "candle_complete" | "status" | "error";
  symbol: string;
  candle?: ChartCandle;
  ltp?: number;
  message?: string;
  security_id?: string;
  exchange_segment?: string;
  timeframe?: string;
};
