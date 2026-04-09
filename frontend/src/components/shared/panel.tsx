import { ReactNode } from "react";

import clsx from "clsx";

export function Panel({
  title,
  subtitle,
  children,
  action,
  className
}: {
  title?: string;
  subtitle?: string;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={clsx(
        "panel-sheen relative overflow-hidden rounded-[2rem] border border-white/10 bg-[linear-gradient(180deg,rgba(15,23,42,0.74)_0%,rgba(2,6,23,0.72)_100%)] p-5 shadow-panel backdrop-blur-xl sm:p-6",
        className
      )}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(52,215,195,0.08),transparent_24%),radial-gradient(circle_at_bottom_left,rgba(246,185,79,0.06),transparent_26%)]"
      />
      {(title || subtitle || action) && (
        <div className="relative mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="max-w-3xl">
            {title && <h2 className="text-lg font-semibold tracking-[-0.03em] text-white sm:text-[1.35rem]">{title}</h2>}
            {subtitle && <p className="mt-2 text-sm leading-6 text-slate-300/90">{subtitle}</p>}
          </div>
          {action ? <div className="shrink-0">{action}</div> : null}
        </div>
      )}
      <div className="relative">{children}</div>
    </section>
  );
}
