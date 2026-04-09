import type { BreakdownEntry } from "@/types";

import { EmptyState } from "@/components/shared/empty-state";
import { titleCase } from "@/lib/format";

export function BarDistributionChart({ items }: { items: BreakdownEntry[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No distribution data"
        description="The monitoring backend has not returned any matching breakdown entries."
      />
    );
  }

  const maxCount = Math.max(...items.map((item) => item.count), 1);

  return (
    <div className="space-y-4">
      {items.map((item) => (
        <div
          key={item.key}
          className="rounded-[1.35rem] border border-white/8 bg-white/[0.03] px-4 py-4"
        >
          <div className="mb-3 flex items-center justify-between text-sm">
            <span className="font-medium text-slate-200">{titleCase(item.key)}</span>
            <span className="rounded-full border border-white/10 bg-white/[0.045] px-2.5 py-1 text-xs font-semibold text-white">
              {item.count}
            </span>
          </div>
          <div className="h-2.5 rounded-full bg-white/5">
            <div
              className="h-2.5 rounded-full bg-gradient-to-r from-helix-teal via-sky-400 to-helix-gold shadow-[0_0_18px_rgba(52,215,195,0.22)]"
              style={{ width: `${Math.max(12, (item.count / maxCount) * 100)}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
