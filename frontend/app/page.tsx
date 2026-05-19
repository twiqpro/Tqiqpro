import { NiftyChart } from "@/components/Chart/NiftyChart";

export default function Home() {
  return (
    <div className="min-h-full bg-zinc-950">
      <header className="border-b border-zinc-800 px-4 py-3 sm:px-6">
        <p className="text-xs font-medium uppercase tracking-widest text-emerald-500">
          Market Structure Engine
        </p>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        <NiftyChart />
      </main>
    </div>
  );
}
