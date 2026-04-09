import { ReactNode } from "react";
import { SearchX } from "lucide-react";

export function EmptyState({
  title,
  description,
  eyebrow = "No Results",
  icon,
  action
}: {
  title: string;
  description: string;
  eyebrow?: string;
  icon?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="panel-sheen relative overflow-hidden rounded-[1.6rem] border border-dashed border-white/15 bg-[linear-gradient(180deg,rgba(15,23,42,0.42)_0%,rgba(2,6,23,0.48)_100%)] px-6 py-12 text-center">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_center,rgba(52,215,195,0.08),transparent_32%)]"
      />
      <div className="relative mx-auto max-w-xl">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.045] text-slate-300 shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]">
          {icon ?? <SearchX className="h-6 w-6" />}
        </div>
        <p className="mt-5 text-[11px] font-semibold uppercase tracking-[0.28em] text-slate-500">{eyebrow}</p>
        <h3 className="mt-3 text-xl font-semibold tracking-[-0.03em] text-white">{title}</h3>
        <p className="mt-3 text-sm leading-7 text-slate-400">{description}</p>
        {action ? <div className="mt-6">{action}</div> : null}
      </div>
    </div>
  );
}
