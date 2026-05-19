"use client";

import { useEffect, useState } from "react";
import { checkBackendHealth } from "@/lib/api";

type HealthState = "loading" | "online" | "offline";

export function StatusPanel() {
  const [health, setHealth] = useState<HealthState>("loading");
  const [detail, setDetail] = useState<string>("");

  useEffect(() => {
    let cancelled = false;

    (async () => {
      const result = await checkBackendHealth();
      if (cancelled) return;

      if (result.ok) {
        setHealth("online");
        setDetail(
          typeof result.body === "object" && result.body !== null
            ? JSON.stringify(result.body)
            : "Backend reachable",
        );
      } else {
        setHealth("offline");
        setDetail(
          "Start the FastAPI server: ./scripts/dev-backend.sh (port 8000)",
        );
      }
    })();

    return () => {
      cancelled = true;
    };
  }, []);

  const dot =
    health === "loading"
      ? "bg-amber-400"
      : health === "online"
        ? "bg-emerald-500"
        : "bg-red-500";

  const label =
    health === "loading"
      ? "Checking backend…"
      : health === "online"
        ? "Backend online"
        : "Backend offline";

  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-center gap-2 text-sm font-medium text-zinc-900 dark:text-zinc-100">
        <span className={`h-2.5 w-2.5 rounded-full ${dot}`} aria-hidden />
        {label}
      </div>
      <p className="mt-2 font-mono text-xs text-zinc-500 dark:text-zinc-400">
        {detail}
      </p>
    </div>
  );
}
