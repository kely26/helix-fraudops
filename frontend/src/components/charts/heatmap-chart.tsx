import type { DailyTransactionHeatmapCell } from "@/types";

import { EmptyState } from "@/components/shared/empty-state";

function intensityClass(value: number, maxValue: number) {
  const ratio = maxValue === 0 ? 0 : value / maxValue;
  if (ratio >= 0.85) {
    return "bg-rose-500/70 text-white";
  }
  if (ratio >= 0.6) {
    return "bg-helix-gold/60 text-slate-950";
  }
  if (ratio >= 0.3) {
    return "bg-helix-teal/45 text-white";
  }
  if (ratio > 0) {
    return "bg-white/10 text-slate-200";
  }
  return "bg-white/[0.03] text-slate-500";
}

export function HeatmapChart({ cells }: { cells: DailyTransactionHeatmapCell[] }) {
  if (cells.length === 0) {
    return (
      <EmptyState
        title="No heatmap activity"
        description="Hourly transaction activity will appear here when the selected filters return data."
      />
    );
  }

  const maxValue = Math.max(...cells.map((cell) => cell.transaction_count), 0);

  return (
    <div className="grid grid-cols-4 gap-2.5 sm:grid-cols-6 xl:grid-cols-8">
      {cells.map((cell) => (
        <div
          key={`${cell.date}-${cell.hour}`}
          className={`rounded-[1.35rem] border border-white/5 px-3 py-3.5 text-center shadow-[inset_0_1px_0_rgba(255,255,255,0.05)] transition hover:-translate-y-0.5 ${intensityClass(
            cell.transaction_count,
            maxValue
          )}`}
        >
          <p className="text-[10px] font-semibold uppercase tracking-[0.18em]">
            {cell.hour.toString().padStart(2, "0")}:00
          </p>
          <p className="mt-2 text-xl font-semibold tracking-[-0.03em]">{cell.transaction_count}</p>
          <p className="mt-1 text-[10px] opacity-75">{cell.date}</p>
        </div>
      ))}
    </div>
  );
}
