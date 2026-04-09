import { LoginForm } from "@/components/auth/login-form";

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-[radial-gradient(circle_at_top,_rgba(52,215,195,0.2),_transparent_24%),radial-gradient(circle_at_bottom_right,_rgba(246,185,79,0.14),_transparent_20%),linear-gradient(180deg,_#04111d,_#07121f)] px-6 py-10">
      <div className="grid w-full max-w-6xl gap-10 overflow-hidden rounded-[2rem] border border-white/10 bg-white/[0.05] p-6 shadow-panel backdrop-blur-xl lg:grid-cols-[1.15fr_0.85fr] lg:p-10">
        <section className="relative overflow-hidden rounded-[1.75rem] border border-white/10 bg-[linear-gradient(180deg,rgba(9,27,40,0.95),rgba(5,15,24,0.82))] p-8">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(52,215,195,0.15),_transparent_32%),radial-gradient(circle_at_bottom_right,_rgba(246,185,79,0.12),_transparent_28%)]" />
          <div className="relative">
            <p className="text-xs uppercase tracking-[0.28em] text-helix-teal">Helix FraudOps</p>
            <h1 className="mt-4 max-w-2xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
              Enterprise control for mobile money fraud operations.
            </h1>
            <p className="mt-6 max-w-2xl text-base leading-8 text-slate-300 sm:text-lg">
              Monitor transaction ingestion, detect suspicious behavior, investigate linked alerts,
              and maintain a full audit trail across every analyst workflow.
            </p>

            <div className="mt-10 grid gap-4 sm:grid-cols-2">
              <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.04] p-5">
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Core Modules</p>
                <p className="mt-3 text-sm leading-7 text-slate-200">
                  Transactions, fraud scoring, alerts, investigations, analytics, and governed admin controls.
                </p>
              </div>
              <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.04] p-5">
                <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Operational Model</p>
                <p className="mt-3 text-sm leading-7 text-slate-200">
                  Built for analysts, investigators, and administrators handling high-volume, high-risk payment activity.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="rounded-[1.75rem] border border-white/10 bg-slate-950/45 p-6 sm:p-8">
          <h2 className="text-2xl font-semibold text-white">Sign in</h2>
          <p className="mt-2 text-sm leading-6 text-slate-400">
            Seeded local credentials are prefilled to speed up validation and UI testing.
          </p>
          <div className="mt-8">
            <LoginForm />
          </div>
        </section>
      </div>
    </main>
  );
}
