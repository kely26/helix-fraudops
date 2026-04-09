"use client";

import { useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Bell, Menu, Search, ShieldCheck } from "lucide-react";

import type { UserProfile } from "@/types";

import { useCurrentUserProfile } from "@/hooks/use-monitoring-data";
import { csrfHeaderName, getBrowserCsrfToken } from "@/lib/csrf";
import { titleCase } from "@/lib/format";

const pageTitles: Record<string, { eyebrow: string; title: string }> = {
  "/": { eyebrow: "Fraud Monitoring System", title: "Mobile Money Command Center" },
  "/transactions": { eyebrow: "Operations", title: "Transaction Monitoring" },
  "/alerts": { eyebrow: "Triage", title: "Alert Workbench" },
  "/cases": { eyebrow: "Investigations", title: "Case Desk" },
  "/analytics": { eyebrow: "Leadership View", title: "Fraud Analytics" },
  "/reports": { eyebrow: "Reporting", title: "Generated Reports" },
  "/intelligence": { eyebrow: "Advanced Operations", title: "Intelligence Lab" },
  "/admin": { eyebrow: "Governance", title: "Administration & Controls" }
};

export function Topbar({ initialCurrentUser }: { initialCurrentUser?: UserProfile }) {
  const pathname = usePathname();
  const router = useRouter();
  const { data: profile } = useCurrentUserProfile(initialCurrentUser);
  const [isSigningOut, setIsSigningOut] = useState(false);
  const pageMeta = pathname.startsWith("/cases/")
    ? { eyebrow: "Investigations", title: "Case Investigation Workspace" }
    : pageTitles[pathname] ?? pageTitles["/"];

  async function handleSignOut() {
    setIsSigningOut(true);
    try {
      await fetch("/api/session/logout", {
        method: "POST",
        credentials: "include",
        cache: "no-store",
        headers: {
          [csrfHeaderName]: getBrowserCsrfToken() ?? ""
        }
      });
    } finally {
      router.push("/login");
      router.refresh();
      setIsSigningOut(false);
    }
  }

  return (
    <header className="panel-sheen relative mb-7 overflow-hidden rounded-[2rem] border border-white/10 bg-[linear-gradient(180deg,rgba(15,23,42,0.7)_0%,rgba(2,6,23,0.74)_100%)] px-4 py-4 shadow-panel backdrop-blur-xl sm:px-6">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(52,215,195,0.09),transparent_24%),radial-gradient(circle_at_82%_30%,rgba(246,185,79,0.07),transparent_20%)]"
      />
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div className="relative flex items-start gap-3">
          <div className="mt-1 rounded-2xl border border-white/10 bg-white/5 p-2 text-slate-300 lg:hidden">
            <Menu className="h-4 w-4" />
          </div>
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.28em] text-slate-400">{pageMeta.eyebrow}</p>
            <h2 className="mt-2 text-2xl font-semibold tracking-[-0.04em] text-white sm:text-3xl">{pageMeta.title}</h2>
          </div>
        </div>

        <div className="relative flex flex-col gap-3 md:flex-row md:items-center">
          <div className="flex min-w-[20rem] items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3 text-sm text-slate-300 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]">
            <Search className="h-4 w-4 text-slate-400" />
            <span className="truncate">Search alerts, wallets, devices, and case references</span>
            <span className="ml-auto hidden rounded-lg border border-white/10 bg-white/[0.04] px-2 py-1 text-[10px] uppercase tracking-[0.2em] text-slate-400 sm:inline-flex">
              /
            </span>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.045] px-3 py-2 text-sm text-slate-200 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)] sm:flex">
              <Bell className="h-4 w-4 text-helix-gold" />
              <span>Queues synced</span>
            </div>

            <div className="flex items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]">
              <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-sky-500 to-helix-teal text-slate-950">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-white">
                  {profile?.full_name ?? "Workspace User"}
                </p>
                <p className="truncate text-xs text-slate-400">
                  {profile?.role ? titleCase(profile.role) : "Authenticated session"}
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={() => void handleSignOut()}
              disabled={isSigningOut}
              className="rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3 text-sm font-medium text-slate-100 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSigningOut ? "Signing out..." : "Sign out"}
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
