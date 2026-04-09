import Link from "next/link";

export default function AccessDeniedPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-[radial-gradient(circle_at_top,_rgba(52,215,195,0.12),_transparent_24%),linear-gradient(180deg,_#04111d,_#07121f)] px-6 py-10">
      <div className="w-full max-w-2xl rounded-[2rem] border border-white/10 bg-white/[0.05] p-10 text-center shadow-panel backdrop-blur-xl">
        <p className="text-xs uppercase tracking-[0.28em] text-helix-gold">Restricted</p>
        <h1 className="mt-4 text-4xl font-semibold text-white">Access denied</h1>
        <p className="mt-5 text-base leading-8 text-slate-300">
          Your current role does not have permission to access this workspace route. Contact an administrator if you need additional access.
        </p>
        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Link
            href="/"
            className="rounded-2xl bg-helix-teal px-5 py-3 font-semibold text-slate-950 transition hover:brightness-110"
          >
            Return to dashboard
          </Link>
          <Link
            href="/login"
            className="rounded-2xl border border-white/10 bg-white/[0.04] px-5 py-3 font-semibold text-white transition hover:bg-white/[0.08]"
          >
            Switch account
          </Link>
        </div>
      </div>
    </main>
  );
}
