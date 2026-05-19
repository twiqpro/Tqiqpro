"use client";

import { TIMEFRAMES, type ChartInterval } from "@/lib/config";

type Props = {
  selected: ChartInterval;
  onChange: (tf: ChartInterval) => void;
  disabled?: boolean;
};

export function TimeframeSelector({ selected, onChange, disabled }: Props) {
  return (
    <div className="flex flex-wrap gap-2">
      {TIMEFRAMES.map((tf) => (
        <button
          key={tf}
          type="button"
          disabled={disabled}
          onClick={() => onChange(tf)}
          className={`min-h-11 min-w-11 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
            selected === tf
              ? "bg-emerald-600 text-white"
              : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
          } ${disabled ? "opacity-50" : ""}`}
        >
          {tf}
        </button>
      ))}
    </div>
  );
}
