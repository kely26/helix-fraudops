import { ReactNode } from "react";

export function PageHeader({
  eyebrow,
  title,
  description,
  actions
}: {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
      <div className="max-w-4xl">
        <div className="inline-flex items-center gap-2 rounded-full border border-helix-teal/15 bg-helix-teal/8 px-3 py-1.5">
          <span className="h-2 w-2 rounded-full bg-helix-teal shadow-[0_0_16px_rgba(52,215,195,0.5)]" />
          <p className="text-[11px] font-semibold uppercase tracking-[0.3em] text-helix-teal">{eyebrow}</p>
        </div>
        <h1 className="mt-4 max-w-4xl text-3xl font-semibold tracking-[-0.04em] text-white sm:text-[2.7rem]">
          {title}
        </h1>
        <p className="mt-4 max-w-3xl text-sm leading-7 text-slate-300 sm:text-[0.98rem]">{description}</p>
      </div>
      {actions ? <div className="shrink-0">{actions}</div> : null}
    </div>
  );
}
