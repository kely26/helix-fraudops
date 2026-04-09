"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BellRing,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  FileSpreadsheet,
  LayoutDashboard,
  Radar,
  Settings2,
  ShieldAlert,
  WalletCards
} from "lucide-react";
import clsx from "clsx";

import type { UserProfile } from "@/types";

const items = [
  { href: "/", label: "Command Center", icon: LayoutDashboard },
  { href: "/transactions", label: "Transactions", icon: WalletCards },
  { href: "/alerts", label: "Alerts", icon: BellRing },
  { href: "/cases", label: "Cases", icon: BriefcaseBusiness },
  { href: "/analytics", label: "Analytics", icon: ChartNoAxesCombined },
  { href: "/reports", label: "Reports", icon: FileSpreadsheet },
  { href: "/intelligence", label: "Intelligence Lab", icon: Radar },
  { href: "/admin", label: "Admin Settings", icon: Settings2 }
];

export function Sidebar({ currentUser }: { currentUser?: UserProfile }) {
  const pathname = usePathname();
  const visibleItems =
    currentUser?.role === "admin" ? items : items.filter((item) => item.href !== "/admin");

  return (
    <aside className="hidden w-80 shrink-0 border-r border-white/10 bg-[linear-gradient(180deg,rgba(15,23,42,0.66)_0%,rgba(2,6,23,0.7)_100%)] px-6 py-8 backdrop-blur-2xl lg:flex lg:flex-col">
      <div className="panel-sheen relative overflow-hidden rounded-[2rem] border border-white/10 bg-white/[0.045] p-6">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(52,215,195,0.1),transparent_28%)]"
        />
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-helix-teal to-sky-500 text-slate-950">
            <ShieldAlert className="h-7 w-7" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.26em] text-helix-teal">Helix FraudOps</p>
            <h1 className="mt-2 text-2xl font-semibold tracking-[-0.04em] text-white">Risk Control Hub</h1>
          </div>
        </div>
        <p className="relative mt-4 text-sm leading-6 text-slate-300">
          Mobile money fraud monitoring for analysts, investigators, and administrators.
        </p>
      </div>

      <div className="mt-8">
        <p className="mb-3 px-2 text-[11px] font-semibold uppercase tracking-[0.28em] text-slate-500">
          Workspaces
        </p>
      </div>
      <nav className="space-y-2">
        {visibleItems.map((item) => {
          const isActive = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={clsx(
                "group flex items-center gap-3 rounded-2xl border px-4 py-3.5 text-sm font-medium transition",
                isActive
                  ? "border-helix-teal/30 bg-[linear-gradient(90deg,rgba(52,215,195,0.14)_0%,rgba(52,215,195,0.06)_100%)] text-white shadow-[0_0_0_1px_rgba(52,215,195,0.14)]"
                  : "border-transparent bg-transparent text-slate-300 hover:border-white/10 hover:bg-white/5 hover:text-white"
              )}
            >
              <span
                className={clsx(
                  "h-8 w-1 rounded-full transition",
                  isActive ? "bg-helix-teal/70" : "bg-transparent group-hover:bg-white/10"
                )}
              />
              <Icon
                className={clsx(
                  "h-4 w-4 transition",
                  isActive ? "text-helix-teal" : "text-slate-400 group-hover:text-slate-200"
                )}
              />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto rounded-[2rem] border border-helix-gold/20 bg-gradient-to-br from-helix-gold/15 to-transparent p-5">
        <p className="text-xs font-semibold uppercase tracking-[0.24em] text-amber-100/80">Operations Posture</p>
        <h2 className="mt-3 text-lg font-semibold tracking-[-0.03em] text-amber-50">Fraud pressure elevated</h2>
        <p className="mt-2 text-sm leading-6 text-amber-50/75">
          This workspace is tuned for rapid triage, cross-signal review, and clean escalation into
          investigations.
        </p>
      </div>
    </aside>
  );
}
