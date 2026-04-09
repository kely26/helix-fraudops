import clsx from "clsx";

import { titleCase } from "@/lib/format";

const toneMap: Record<string, { wrapper: string; dot: string }> = {
  low: {
    wrapper: "border-emerald-400/18 bg-emerald-500/12 text-emerald-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-emerald-300"
  },
  medium: {
    wrapper: "border-amber-400/18 bg-amber-500/12 text-amber-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-amber-300"
  },
  high: {
    wrapper: "border-orange-400/18 bg-orange-500/12 text-orange-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-orange-300"
  },
  critical: {
    wrapper: "border-rose-400/22 bg-rose-500/14 text-rose-50 shadow-[0_0_18px_rgba(244,63,94,0.16)]",
    dot: "bg-rose-300"
  },
  open: {
    wrapper: "border-sky-400/18 bg-sky-500/12 text-sky-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-sky-300"
  },
  under_review: {
    wrapper: "border-indigo-400/18 bg-indigo-500/12 text-indigo-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-indigo-300"
  },
  escalated: {
    wrapper: "border-fuchsia-400/18 bg-fuchsia-500/12 text-fuchsia-50 shadow-[0_0_16px_rgba(217,70,239,0.14)]",
    dot: "bg-fuchsia-300"
  },
  false_positive: {
    wrapper: "border-slate-300/14 bg-slate-400/10 text-slate-100 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]",
    dot: "bg-slate-300"
  },
  confirmed_fraud: {
    wrapper: "border-rose-400/22 bg-rose-500/14 text-rose-50 shadow-[0_0_18px_rgba(244,63,94,0.16)]",
    dot: "bg-rose-300"
  },
  resolved: {
    wrapper: "border-emerald-400/18 bg-emerald-500/12 text-emerald-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-emerald-300"
  },
  new: {
    wrapper: "border-sky-400/18 bg-sky-500/12 text-sky-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-sky-300"
  },
  active: {
    wrapper: "border-indigo-400/18 bg-indigo-500/12 text-indigo-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-indigo-300"
  },
  pending_external_info: {
    wrapper: "border-amber-400/18 bg-amber-500/12 text-amber-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-amber-300"
  },
  closed: {
    wrapper: "border-emerald-400/18 bg-emerald-500/12 text-emerald-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-emerald-300"
  },
  internal: {
    wrapper: "border-cyan-400/18 bg-cyan-500/12 text-cyan-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-cyan-300"
  },
  external: {
    wrapper: "border-slate-300/14 bg-slate-400/10 text-slate-100 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]",
    dot: "bg-slate-300"
  },
  fraud_analyst: {
    wrapper: "border-cyan-400/18 bg-cyan-500/12 text-cyan-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-cyan-300"
  },
  investigator: {
    wrapper: "border-violet-400/18 bg-violet-500/12 text-violet-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-violet-300"
  },
  admin: {
    wrapper: "border-rose-400/18 bg-rose-500/12 text-rose-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-rose-300"
  },
  viewer: {
    wrapper: "border-slate-300/14 bg-slate-400/10 text-slate-100 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]",
    dot: "bg-slate-300"
  },
  active_status: {
    wrapper: "border-emerald-400/18 bg-emerald-500/12 text-emerald-50 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-emerald-300"
  },
  disabled: {
    wrapper: "border-slate-300/14 bg-slate-400/10 text-slate-100 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]",
    dot: "bg-slate-300"
  }
};

export function StatusPill({ value }: { value: string }) {
  const tone = toneMap[value] ?? {
    wrapper: "border-white/10 bg-white/8 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]",
    dot: "bg-white/60"
  };

  return (
    <span
      className={clsx(
        "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-[10px] font-semibold uppercase tracking-[0.2em]",
        tone.wrapper
      )}
    >
      <span className={clsx("h-1.5 w-1.5 rounded-full", tone.dot)} />
      {titleCase(value)}
    </span>
  );
}
