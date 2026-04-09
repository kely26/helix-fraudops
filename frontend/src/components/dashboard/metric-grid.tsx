import { ArrowUpRight } from "lucide-react";

import type { MetricCard } from "@/types";

import { formatCompactNumber } from "@/lib/format";

export function MetricGrid({ metrics }: { metrics: MetricCard[] }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {metrics.map((metric, index) => (
        <article
          key={metric.label}
          className="overflow-hidden rounded-[2rem] border border-white/10 bg-gradient-to-br from-white/10 via-white/5 to-transparent p-5 shadow-panel"
        >
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-[11px] uppercase tracking-[0.22em] text-slate-300">{metric.label}</p>
              <p className="mt-4 text-3xl font-semibold text-white">{formatCompactNumber(metric.value)}</p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-white/5 p-2 text-slate-300">
              <ArrowUpRight className="h-4 w-4" />
            </div>
          </div>
          <div className="mt-6 h-1.5 rounded-full bg-white/5">
            <div
              className="h-1.5 rounded-full bg-gradient-to-r from-helix-teal via-sky-400 to-helix-gold"
              style={{ width: `${Math.max(18, 35 + index * 14)}%` }}
            />
          </div>
          <p className="mt-3 text-sm text-slate-400">
            {metric.delta !== undefined && metric.delta !== null
              ? `${metric.delta}% versus prior observation window`
              : "Live operational metric surfaced from the monitoring backend"}
          </p>
        </article>
      ))}
    </div>
  );
}
