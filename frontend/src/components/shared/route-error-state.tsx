"use client";

type RouteErrorStateProps = {
  title?: string;
  description?: string;
  onRetry?: () => void;
};

export function RouteErrorState({
  title = "Unable to load this workspace",
  description = "The request did not complete successfully. Try again or return after the backend session is restored.",
  onRetry
}: RouteErrorStateProps) {
  return (
    <div className="flex min-h-[60vh] items-center justify-center px-6 py-10">
      <div className="panel-sheen w-full max-w-2xl overflow-hidden rounded-[2rem] border border-rose-400/20 bg-[linear-gradient(180deg,rgba(127,29,29,0.25)_0%,rgba(15,23,42,0.76)_100%)] p-8 text-center shadow-panel backdrop-blur-xl">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-rose-300/20 bg-rose-500/12 text-rose-100">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-300 shadow-[0_0_18px_rgba(253,164,175,0.45)]" />
        </div>
        <p className="mt-5 text-xs uppercase tracking-[0.28em] text-rose-200/80">Workspace Error</p>
        <h1 className="mt-4 text-3xl font-semibold tracking-[-0.04em] text-white">{title}</h1>
        <p className="mt-4 text-sm leading-7 text-rose-50/80">{description}</p>
        {onRetry ? (
          <button
            type="button"
            onClick={onRetry}
            className="mt-6 rounded-2xl border border-white/10 bg-white/10 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/15"
          >
            Retry
          </button>
        ) : null}
      </div>
    </div>
  );
}
