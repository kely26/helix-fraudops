"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";

export function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("analyst@helix.example.com");
  const [password, setPassword] = useState("ChangeMe123!");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);

    const response = await fetch("/api/session/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ email, password })
    });

    setLoading(false);
    if (!response.ok) {
      setError("Authentication failed. Verify the seeded credentials and backend availability.");
      return;
    }

    router.push("/");
    router.refresh();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.04] p-4">
        <div className="flex items-center gap-3">
          <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-2 text-helix-teal">
            <ShieldCheck className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold text-white">Local demo access</p>
            <p className="text-xs leading-5 text-slate-400">
              Sign in with the seeded analyst account, then switch roles from admin-managed users if needed.
            </p>
          </div>
        </div>
        <div className="mt-4 rounded-2xl border border-emerald-400/10 bg-emerald-400/[0.04] px-4 py-3 text-xs text-slate-300">
          <p className="font-semibold uppercase tracking-[0.18em] text-emerald-200">Demo Credentials</p>
          <p className="mt-2">
            Email: <span className="font-medium text-white">analyst@helix.example.com</span>
          </p>
          <p className="mt-1">
            Password: <span className="font-medium text-white">ChangeMe123!</span>
          </p>
        </div>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium text-slate-200">Email</label>
        <input
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          className="w-full rounded-2xl border border-white/10 bg-slate-950/40 px-4 py-3 text-white outline-none transition focus:border-helix-teal/70"
          type="email"
          autoComplete="email"
        />
      </div>
      <div>
        <label className="mb-2 block text-sm font-medium text-slate-200">Password</label>
        <input
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          className="w-full rounded-2xl border border-white/10 bg-slate-950/40 px-4 py-3 text-white outline-none transition focus:border-helix-teal/70"
          type="password"
          autoComplete="current-password"
        />
      </div>
      {error && <p className="text-sm text-rose-300">{error}</p>}
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-2xl bg-helix-teal px-4 py-3 font-semibold text-slate-950 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
      >
        {loading ? "Signing in..." : "Enter Analyst Workspace"}
      </button>
    </form>
  );
}
