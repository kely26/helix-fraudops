"use client";

import { Activity, BellRing, RadioTower, ShieldAlert } from "lucide-react";

import { useLiveAlertStream } from "@/hooks/use-live-alert-stream";
import { formatRelativeTime, titleCase } from "@/lib/format";
import { Panel } from "@/components/shared/panel";
import { StatusPill } from "@/components/shared/status-pill";

function statusLabel(status: "connecting" | "connected" | "reconnecting" | "disconnected") {
  switch (status) {
    case "connected":
      return "Live";
    case "reconnecting":
      return "Recovering";
    case "disconnected":
      return "Offline";
    default:
      return "Connecting";
  }
}

export function LiveAlertStreamPanel() {
  const { snapshot, status, error } = useLiveAlertStream();

  return (
    <Panel
      title="Live alert pulse"
      subtitle="Realtime operations feed for newly raised, escalated, and queue-shifting alerts."
      action={
        <div className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-xs uppercase tracking-[0.22em] text-slate-200">
          <RadioTower className="h-3.5 w-3.5 text-helix-teal" />
          {statusLabel(status)}
        </div>
      }
    >
      <div className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Open queue</p>
            <p className="mt-3 text-3xl font-semibold text-white">
              {snapshot?.summary.total_open ?? "—"}
            </p>
          </div>
          <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Critical open</p>
            <p className="mt-3 text-3xl font-semibold text-rose-100">
              {snapshot?.summary.critical_open_count ?? "—"}
            </p>
          </div>
          <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Escalated</p>
            <p className="mt-3 text-3xl font-semibold text-amber-100">
              {snapshot?.summary.escalated_count ?? "—"}
            </p>
          </div>
          <div className="rounded-[1.35rem] border border-white/10 bg-white/[0.03] p-4">
            <p className="text-[11px] uppercase tracking-[0.22em] text-slate-400">Unassigned</p>
            <p className="mt-3 text-3xl font-semibold text-white">
              {snapshot?.summary.unassigned_count ?? "—"}
            </p>
          </div>
        </div>

        {error ? (
          <div className="rounded-[1.35rem] border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-100">
            {error}
          </div>
        ) : null}

        <div className="space-y-3">
          {snapshot?.recent_alerts.length ? (
            snapshot.recent_alerts.map((alert) => (
              <div
                key={alert.id}
                className="rounded-[1.35rem] border border-white/10 bg-slate-950/60 px-4 py-4"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="inline-flex h-2.5 w-2.5 rounded-full bg-helix-teal shadow-[0_0_18px_rgba(52,215,195,0.9)]" />
                      <p className="truncate text-sm font-semibold text-white">{alert.title}</p>
                    </div>
                    <p className="mt-2 text-xs uppercase tracking-[0.22em] text-slate-500">
                      {titleCase(alert.rule_code)}
                    </p>
                  </div>
                  <StatusPill value={alert.severity} />
                </div>
                <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-slate-300">
                  <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-300" />
                    score {alert.score.toFixed(0)}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                    <BellRing className="h-3.5 w-3.5 text-amber-200" />
                    {titleCase(alert.status)}
                  </span>
                  <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1">
                    <Activity className="h-3.5 w-3.5 text-sky-300" />
                    {formatRelativeTime(alert.detected_at)}
                  </span>
                </div>
              </div>
            ))
          ) : (
            <div className="rounded-[1.35rem] border border-dashed border-white/10 bg-white/[0.02] px-4 py-8 text-center text-sm text-slate-400">
              Waiting for live alerts to arrive.
            </div>
          )}
        </div>
      </div>
    </Panel>
  );
}
