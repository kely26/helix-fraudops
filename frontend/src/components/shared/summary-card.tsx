import { ReactNode } from "react";

import clsx from "clsx";

export function SummaryCard({
  label,
  value,
  helper,
  accent = "teal",
  icon
}: {
  label: string;
  value: string;
  helper?: string;
  accent?: "teal" | "gold" | "rose" | "sky";
  icon?: ReactNode;
}) {
  const accentClass =
    {
      teal: "from-helix-teal/20 to-transparent",
      gold: "from-helix-gold/20 to-transparent",
      rose: "from-helix-rose/20 to-transparent",
      sky: "from-sky-500/20 to-transparent"
    }[accent] ?? "from-helix-teal/20 to-transparent";

  return (
    <div
      className={clsx(
        "panel-sheen relative overflow-hidden rounded-[1.6rem] border border-white/10 bg-gradient-to-br p-5 shadow-panel",
        accentClass
      )}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(255,255,255,0.08),transparent_26%)]"
      />
      <div className="relative flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.24em] text-slate-400">{label}</p>
          <p className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-white">{value}</p>
        </div>
        {icon ? (
          <div className="rounded-2xl border border-white/10 bg-white/[0.055] p-2.5 shadow-[inset_0_1px_0_rgba(255,255,255,0.06)]">
            {icon}
          </div>
        ) : null}
      </div>
      {helper ? <p className="relative mt-4 text-sm leading-6 text-slate-300">{helper}</p> : null}
    </div>
  );
}
