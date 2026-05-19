const ITEMS = [
  { label: "EMA 9", color: "#ef5350" },
  { label: "EMA 20", color: "#e4e4e7" },
] as const;

export function EMALegend() {
  return (
    <div className="flex flex-wrap gap-4 text-xs text-zinc-400">
      {ITEMS.map(({ label, color }) => (
        <span key={label} className="inline-flex items-center gap-1.5">
          <span
            className="h-0.5 w-4 rounded-full"
            style={{ backgroundColor: color }}
          />
          {label}
        </span>
      ))}
      <span className="inline-flex items-center gap-1.5">
        <span className="h-2 w-2 rounded-sm bg-[#ef5350]/80" />
        Call OI
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span className="h-2 w-2 rounded-sm bg-[#26a69a]/80" />
        Put OI
      </span>
    </div>
  );
}
