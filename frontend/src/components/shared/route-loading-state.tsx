export function RouteLoadingState({
  title = "Loading analyst workspace",
  description = "Connecting to fraud telemetry, alert queues, and investigation services."
}: {
  title?: string;
  description?: string;
}) {
  return (
    <div className="flex min-h-[60vh] items-center justify-center px-6 py-10">
      <div className="panel-sheen w-full max-w-4xl overflow-hidden rounded-[2rem] border border-white/10 bg-[linear-gradient(180deg,rgba(15,23,42,0.66)_0%,rgba(2,6,23,0.72)_100%)] p-8 shadow-panel backdrop-blur-xl">
        <div className="animate-pulse">
          <div className="h-2 w-32 rounded-full bg-white/10" />
          <div className="mt-6 h-10 w-80 rounded-full bg-white/10" />
          <div className="mt-4 h-5 w-full max-w-2xl rounded-full bg-white/5" />
          <div className="mt-2 h-5 w-full max-w-xl rounded-full bg-white/5" />

          <div className="mt-10 grid gap-4 md:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <div
                key={index}
                className="rounded-[1.6rem] border border-white/10 bg-white/[0.03] p-5"
              >
                <div className="h-4 w-24 rounded-full bg-white/10" />
                <div className="mt-5 h-10 w-20 rounded-full bg-white/10" />
                <div className="mt-4 h-4 w-full rounded-full bg-white/5" />
              </div>
            ))}
          </div>

          <div className="mt-8 grid gap-4 lg:grid-cols-[1.4fr_0.6fr]">
            <div className="rounded-[1.6rem] border border-white/10 bg-white/[0.025] p-5">
              <div className="h-4 w-28 rounded-full bg-white/10" />
              <div className="mt-5 space-y-3">
                {Array.from({ length: 4 }).map((_, index) => (
                  <div key={index} className="h-11 rounded-2xl bg-white/[0.04]" />
                ))}
              </div>
            </div>
            <div className="rounded-[1.6rem] border border-white/10 bg-white/[0.025] p-5">
              <div className="h-4 w-24 rounded-full bg-white/10" />
              <div className="mt-5 h-40 rounded-[1.4rem] bg-white/[0.04]" />
            </div>
          </div>
        </div>

        <div className="mt-8">
          <p className="text-sm font-medium text-white">{title}</p>
          <p className="mt-2 text-sm leading-7 text-slate-400">{description}</p>
        </div>
      </div>
    </div>
  );
}
